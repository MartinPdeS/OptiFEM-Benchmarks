"""Run isolated studies and save a report even if a solver fails."""

import argparse
import hashlib
import itertools
import json
import numpy as np
import OptiFEM as fem
import os
import platform
import subprocess
import sys
from .cases import CASES, CATEGORIES
from .report import publish
from dataclasses import asdict
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory


def engine_fingerprint():
    """Return a content digest of the installed engine Python and native modules."""
    root = Path(fem.__file__).resolve().parent
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.suffix in {".py", ".so", ".pyd", ".json"} and path.is_file():
            digest.update(path.relative_to(root).as_posix().encode())
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def assess(*, case, rows):
    """Check completeness, worst final error and declared refinement requirements."""
    if any("failure" in row for row in rows) or tuple(row["level"] for row in rows) != case.levels:
        return "ERROR"
    if rows[-1]["error"] > case.limit:
        return "FAIL"
    if case.trend and any(b["error"] >= a["error"] for a, b in itertools.pairwise(rows)):
        return "FAIL"
    if (
        case.title.startswith("Acoustic tube")
        and len(rows) > 1
        and abs(rows[-2]["samples"][0]["value"][0] / rows[-1]["samples"][0]["value"][0] - 1) > 0.002
    ):
        return "FAIL"
    return "PASS"


def main():
    """Execute the requested cases and return a nonzero status on failures."""
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--photonics", action="store_true", help="Precision optical checks on a development engine")
    selection.add_argument("--flagships", action="store_true", help="Run the ten engineering comparisons")
    selection.add_argument(
        "--library", action="store_true", help="Run the original 70 studies for historical comparisons"
    )
    selection.add_argument("--case", choices=CASES, action="append")
    selection.add_argument("--all", action="store_true", help="Include optional CAD and solver comparisons")
    parser.add_argument("--output", type=Path, default=Path("build/report"))
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--history", type=Path, help="Previous published report, retained across protocol changes")
    parser.add_argument("--effort", type=Path, help="JSON mapping case IDs to measured hands-on setup minutes")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()
    if min(args.repeats, args.timeout) < 1:
        parser.error("Use positive limits.")
    effort = json.loads(args.effort.read_text()) if args.effort else {}
    if not isinstance(effort, dict) or any(
        code not in CASES or type(minutes) not in (int, float) or not 0 <= minutes < float("inf")
        for code, minutes in effort.items()
    ):
        parser.error("Provide finite nonnegative setup minutes for known cases.")
    groups = (
        "P"
        if args.photonics
        else "F"
        if args.flagships
        else "AEMXC"
        if args.library
        else "AEMXCFPB"
        if args.all
        else "AEM"
    )
    codes = list(
        dict.fromkeys(
            args.case or [code for code in CASES if code[0] in groups and not (args.library and code == "X11")]
        )
    )
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).parent
    digest = hashlib.sha256()
    for file in sorted(
        [*(p for p in root.glob("*.py") if p.name != "report.py"), *root.glob("*.step"), *root.glob("*.json")]
    ):
        digest.update(file.read_bytes())
    threads = {
        key: "1"
        for key in (
            "OMP_NUM_THREADS",
            "OPENBLAS_NUM_THREADS",
            "MKL_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS",
        )
    }
    optional = {}
    for package in ("OptiFEM", "gmsh", "PyFiberModes", "PyMieSim", "MomentRT", "scipy"):
        try:
            optional[package] = version(package)
        except PackageNotFoundError:
            optional[package] = None
    report = {
        "schema": 1,
        "protocol": digest.hexdigest(),
        "date": datetime.now(UTC).isoformat(),
        "engine": fem.__version__,
        "engine_sha256": engine_fingerprint(),
        "numpy": np.__version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu": platform.processor(),
        "cores": os.cpu_count(),
        "threads": threads,
        "distribution_versions": optional,
        "repeats": args.repeats,
        "results": {},
    }
    if args.library and (args.output / "engineering/index.html").exists():
        report["engineering_link"] = True
    baseline = {}
    if args.history and args.baseline:
        parser.error("Choose either --history or --baseline.")
    if args.history or args.baseline:
        previous = json.loads((args.history or args.baseline).read_text(encoding="utf-8"))
        if args.history:
            prior = list(previous["results"].values())
            final = [item["rows"][-1] for item in prior if "samples" in item["rows"][-1]]
            history = previous.get("history", [])[-29:]
            history.append(
                {
                    "engine": previous["engine"],
                    "date": previous["date"][:10],
                    "passed": f"{sum(item['status'] == 'PASS' for item in prior)}/{len(prior)}",
                    "seconds": round(sum(median(s["seconds"] for s in row["samples"]) for row in final), 4),
                    "memory": round(max((row.get("peak_bytes") or 0 for row in final), default=0) / 2**20, 2),
                    "protocol": previous["protocol"],
                }
            )
            report["history"] = history
    if args.baseline or (args.history and previous["protocol"] == report["protocol"]):
        if previous["protocol"] != report["protocol"] or previous["schema"] != report["schema"]:
            parser.error("Baseline uses a different benchmark protocol.")
        baseline = previous["results"]
        report["baseline_engine"] = previous["engine"]
        report["matching_environment"] = all(
            previous.get(k) == report[k] for k in ("platform", "python", "numpy", "cpu", "cores", "threads", "repeats")
        )
        report["omitted"] = sorted(set(baseline) - set(codes))
    for code in codes:
        case = CASES[code]
        rows = []
        for level in case.levels:
            with TemporaryDirectory() as work:
                output = Path(work) / "result.json"
                command = [
                    sys.executable,
                    "-m",
                    "optifem_benchmarks.worker",
                    code,
                    str(level),
                    str(args.repeats),
                    str(output),
                ]
                try:
                    run = subprocess.run(
                        command,
                        capture_output=True,
                        text=True,
                        errors="replace",
                        env={**os.environ, **threads},
                        timeout=args.timeout,
                    )
                    if run.returncode:
                        raise RuntimeError(f"Worker exit {run.returncode} · {(run.stderr or run.stdout)[-1500:]}")
                    row = json.loads(output.read_text())
                    if run.stderr:
                        row["warnings"] = run.stderr[-1500:]
                except (
                    RuntimeError,
                    ValueError,
                    OSError,
                    subprocess.TimeoutExpired,
                ) as exc:
                    row = {"level": level, "failure": str(exc)}
                rows.append(row)
        status = assess(case=case, rows=rows)
        record = dict(
            code=code,
            setup_minutes=effort.get(code),
            category="Material holdout" if code.startswith("E") and code >= "E03" else CATEGORIES[code[0]],
            **asdict(case),
            rows=rows,
            status=status,
        )
        if code in baseline:
            before = baseline[code]
            record["previous_status"] = before["status"]
            record["previous_error"] = before["rows"][-1].get("error")
            if report["matching_environment"] and all("samples" in row for row in (rows[-1], before["rows"][-1])):
                current = rows[-1]
                prior = before["rows"][-1]
                record["runtime_change"] = (
                    median(s["seconds"] for s in current["samples"]) / median(s["seconds"] for s in prior["samples"])
                    - 1
                )
                if current["peak_bytes"] and prior["peak_bytes"]:
                    record["memory_change"] = current["peak_bytes"] / prior["peak_bytes"] - 1
        report["results"][code] = record
        print(code, status, case.title, flush=True)
        (args.output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    publish(report=report, directory=args.output)
    return int(any(r["status"] != "PASS" for r in report["results"].values()))


if __name__ == "__main__":
    sys.exit(main())
