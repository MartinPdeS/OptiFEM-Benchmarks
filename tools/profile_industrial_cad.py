"""Sample IC01 workers without changing their geometry or electrical gates.

Run python -m tools.profile_industrial_cad from the benchmark root.
This is a diagnostic replay. Keep the primary IC01 report unchanged.
"""

import argparse
import faulthandler
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

ARCHIVE = Path(__file__).resolve().parents[1] / "results" / "industrial-cad" / "run.json"
FRAME = re.compile(r'^\s*File "([^"]+)", line (\d+) in (.+)$')


def samples(trace):
    """Count sampled worker call paths without recording absolute paths."""
    counts = Counter()
    for block in trace.split("Timeout (")[1:]:
        if "most recent call first" not in block:
            continue
        stack = []
        active = False
        for line in block.splitlines():
            if "most recent call first" in line:
                stack = []
                active = True
                continue
            match = FRAME.match(line)
            if active and match:
                file, number, name = match.groups()
                stack.append(f"{Path(file).name}:{number} {name}")
        if stack:
            counts[" <- ".join(stack[:8])] += 1
    return dict(counts.most_common())


def replay(path, record, timeout, interval):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != record["sha256"]:
        raise ValueError(f"{path.name} differs from IC01")
    row = {"name": path.name, "sha256": digest, "original_stage": record["stage"]}
    with TemporaryDirectory() as folder:
        state = Path(folder) / "state.json"
        trace = Path(folder) / "trace.txt"
        command = [
            sys.executable,
            "-m",
            "tools.profile_industrial_cad",
            "--worker",
            str(path.resolve()),
            str(state),
            str(trace),
            "--timeout",
            str(timeout),
            "--interval",
            str(interval),
        ]
        start = perf_counter()
        status = None
        try:
            run = subprocess.run(
                command,
                timeout=timeout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1"),
            )
            if run.returncode:
                status = "worker_failure"
                row["returncode"] = run.returncode
        except subprocess.TimeoutExpired:
            status = "timeout"
        row["seconds"] = perf_counter() - start
        if state.exists():
            row.update(json.loads(state.read_text(encoding="utf-8")))
        if status:
            row.update(stopped_at=row.get("stage", "startup"), stage=status)
        elif row.get("stage") in (None, "import", "mesh", "patch"):
            row.update(stopped_at=row.get("stage", "startup"), stage="incomplete")
        row["stacks"] = samples(trace.read_text(errors="replace")) if trace.exists() else {}
    return row


def worker(path, state, trace, interval):
    with trace.open("wb") as stream:
        faulthandler.dump_traceback_later(interval, repeat=True, file=stream)
        try:
            from tools.industrial_cad import inspect

            inspect(path, state)
        finally:
            faulthandler.cancel_dump_traceback_later()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="IC01 filenames. Defaults to all non-passes.")
    parser.add_argument("--timeout", type=int, default=20)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--worker", type=Path, nargs=3, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.timeout < 1 or not 0.1 <= args.interval <= args.timeout:
        parser.error("Use a positive timeout and an interval from 0.1 seconds to the timeout")
    if args.worker:
        worker(*args.worker, args.interval)
        return
    from tools.industrial_cad import corpus

    rows = json.loads(ARCHIVE.read_text(encoding="utf-8"))["rows"]
    known = {r["name"]: r for r in rows if r["category"] == "component"}
    names = args.names or [name for name, row in known.items() if row["stage"] != "passed"]
    if len(set(names)) != len(names) or set(names) - known.keys():
        parser.error("Supply unique component filenames in the IC01 archive")
    paths = {path.name: path for _, path, _ in corpus()}
    for name in names:
        row = replay(paths[name], known[name], args.timeout, args.interval)
        row.update(protocol="IC01-diagnostic", interval_s=args.interval, timeout_s=args.timeout)
        print(json.dumps(row, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
