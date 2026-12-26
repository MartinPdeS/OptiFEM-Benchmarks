"""Run isolated studies and save a report even if a solver fails."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version, PackageNotFoundError
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
import OptiFEM as fem
from .cases import CASES, CATEGORIES
from .report import render


def assess(*, case, rows):
    """Check completeness, worst final error and declared refinement requirements."""
    if any("failure" in row for row in rows) or tuple(row["level"] for row in rows) != case.levels:
        return "ERROR"
    if rows[-1]["error"] > case.limit:
        return "FAIL"
    if case.trend and any(b["error"] >= a["error"] for a, b in zip(rows, rows[1:])):
        return "FAIL"
    if (
        case.source
        and len(rows) > 1
        and abs(rows[-2]["samples"][0]["value"][0] / rows[-1]["samples"][0]["value"][0] - 1) > 0.002
    ):
        return "FAIL"
    return "PASS"


def main():
    """Execute the requested cases and return a nonzero status on failures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, action="append")
    parser.add_argument("--all", action="store_true", help="Include optional CAD and solver comparisons")
    parser.add_argument("--output", type=Path, default=Path("build/report"))
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--effort", type=Path, help="JSON mapping case IDs to measured hands-on setup minutes")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    if min(args.repeats, args.timeout) < 1 or (args.case and args.all):
        parser.error("Use positive limits and choose either --case or --all.")
    effort = json.loads(args.effort.read_text()) if args.effort else {}
    if not isinstance(effort, dict) or any(
        code not in CASES or type(minutes) not in (int, float) or not 0 <= minutes < float("inf")
        for code, minutes in effort.items()
    ):
        parser.error("Provide finite nonnegative setup minutes for known cases.")
    codes = list(dict.fromkeys(args.case or [code for code in CASES if args.all or code[0] not in "CX"]))
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).parent
    digest = hashlib.sha256()
    for file in sorted([*root.glob("*.py"), *root.glob("*.step")]):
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
    for package in ("OptiFEM", "gmsh", "PyFiberModes"):
        try:
            optional[package] = version(package)
        except PackageNotFoundError:
            optional[package] = None
    report = dict(
        schema=1,
        protocol=digest.hexdigest(),
        date=datetime.now(timezone.utc).isoformat(),
        engine=fem.__version__,
        numpy=np.__version__,
        python=platform.python_version(),
        platform=platform.platform(),
        cpu=platform.processor(),
        cores=os.cpu_count(),
        threads=threads,
        distribution_versions=optional,
        repeats=args.repeats,
        results={},
    )
    baseline = {}
    if args.baseline:
        previous = json.loads(args.baseline.read_text())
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
                    row = dict(level=level, failure=str(exc))
                rows.append(row)
        status = assess(case=case, rows=rows)
        record = dict(
            code=code,
            setup_minutes=effort.get(code),
            category=CATEGORIES[code[0]],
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
    (args.output / "index.html").write_text(render(report=report), encoding="utf-8")
    return int(any(r["status"] != "PASS" for r in report["results"].values()))


if __name__ == "__main__":
    sys.exit(main())
