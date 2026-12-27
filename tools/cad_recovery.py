"""Recheck original IC02 fit misses with bounded resolution increases and independent replay."""

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter
from tools.kicad_corpus import agreement


def settings(mesh):
    """Choose a single follow-up from the recorded errors, retaining every gate."""
    if mesh["stage"] == "timeout":
        return 24
    miss = max(mesh["volume_error"] / 0.01, mesh["area_error"] / 0.02, 4 * mesh["deviation_m"] / mesh["spacing_m"])
    return min(56, max(32, math.ceil(24 * math.sqrt(1.35 * miss))))


def next_grid(row):
    """Choose one alternate grid, keeping all primary validation tolerances."""
    mesh = row["mesh"]
    if "trial" in row:
        return row["trial"]["curvature"], row["trial"]["scale"]
    if not row.get("balanced"):
        return settings(mesh), 1.0
    if mesh["stage"] == "no_interior":
        return 30, 0.5
    if mesh["stage"] == "worker_failure":
        return 32, 0.32
    if mesh["stage"] == "timeout":
        return 20, 1.0
    if mesh["volume_error"] > 0.01:
        return 24, 1 / min(4.0, max(2.0, 1.8 * math.sqrt(mesh["volume_error"] / 0.01)))
    if mesh["area_error"] > 0.02:
        return min(40, settings(mesh)), 0.75
    return 24, 0.65


def replay(root, row):
    from OptiFEM.cad_import import checked_import
    from OptiFEM.cad_verification import FitRejected, checked_cad_mesh
    from tools.industrial_cad import patch

    path = (root / row["path"]).resolve()
    if not path.is_relative_to(root.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Source changed")
    with checked_import(path=path) as model:
        boxes = [p["bounds_m"] for p in model.after]
        h = math.sqrt(sum((max(b[i + 3] for b in boxes) - min(b[i] for b in boxes)) ** 2 for i in range(3))) / 12
        if not math.isclose(h, row["mesh"].get("spacing_m", h), rel_tol=1e-10):
            raise ValueError("Geometry changed")
        curvature, scale = next_grid(row)
        options = {}
        if row.get("trial", {}).get("package"):
            from tools.profile_package import package_size

            options["face_size"] = lambda tag: package_size(model.cad, tag)
        regions = {f"part-{i}": [tag] for i, tag in enumerate(model.tags)}
        try:
            checked = checked_cad_mesh(
                cad=model.cad,
                regions=regions,
                spacing=h * scale / model.cad.unit,
                volume_rtol=0.01,
                face_rtol=0.02,
                max_deviation=h / 4,
                curvature=curvature,
                trim_intervals=row.get("trial", {}).get("trim", 4),
                profile_intervals=row.get("trial", {}).get("profile"),
                rim_ratio=row.get("trial", {}).get("rim_ratio"),
                minimum_ratio=row.get("trial", {}).get("minimum_ratio", 0.0),
                max_cells=500000,
                **options,
            )
        except FitRejected as exc:
            return {"stage": "fit_rejected", "error": str(exc)[:240]}
    return {
        **patch(checked),
        "cells": len(checked.space.cells),
        "minimum_ratio": float(checked.minimum_ratio),
        "spacing_m": h * scale,
        "deviation_limit_m": h / 4,
        "volume_error": max(p.relative_error for p in checked.parts.values()),
        "area_error": max(p.worst_face_area_error for p in checked.parts.values()),
        "deviation_m": max(p.sampled_deviation for p in checked.parts.values()),
    }


def isolated(root, row, timeout):
    start = perf_counter()
    count, scale = next_grid(row)
    report = {
        "sha256": row["sha256"],
        "primary": row["mesh"]["stage"],
        "curvature": count,
        "scale": scale,
        "balanced": row.get("balanced", False),
        "timeout_s": timeout,
    }
    try:
        job = subprocess.run(
            [sys.executable, "-m", "tools.cad_recovery", str(root), "--worker"],
            text=True,
            input=json.dumps(row),
            capture_output=True,
            timeout=timeout,
            env=dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1"),
        )
        if job.returncode:
            report.update(stage="worker_failure", returncode=job.returncode)
        else:
            report.update(json.loads(job.stdout.splitlines()[-1]))
    except subprocess.TimeoutExpired:
        report.update(stage="timeout")
    return report | {"seconds": perf_counter() - start}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--prior", type=Path, default=Path("results/kicad-step/analytic.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("build/recovery.jsonl"))
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--balanced", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.worker:
        try:
            outcome = replay(args.root, json.load(sys.stdin))
        except (RuntimeError, ValueError) as error:
            outcome = {"stage": "rejected", "error": str(error).replace(str(args.root.resolve()), "<root>")[:240]}
        print(json.dumps(outcome, allow_nan=False))
        return
    if args.timeout < 1 or args.jobs < 1:
        parser.error("Use positive limits")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    rows = [json.loads(line) for line in args.prior.read_text().splitlines()]
    stages = (
        ("timeout", "fit_rejected")
        if not args.balanced
        else ("fit_rejected", "no_interior", "worker_failure", "timeout")
    )
    targets = [r | {"balanced": args.balanced} for r in rows if agreement(r) and r["mesh"]["stage"] in stages][
        : args.limit
    ]
    if args.output.exists():
        prior = [json.loads(line) for line in args.output.read_text().splitlines()]
        if [r["sha256"] for r in prior] != [r["sha256"] for r in targets[: len(prior)]] or any(
            r["timeout_s"] != args.timeout or r.get("balanced", False) != args.balanced for r in prior
        ):
            raise ValueError("Replay history changed")
        targets = targets[len(prior) :]
    with ThreadPoolExecutor(args.jobs) as pool, args.output.open("a", encoding="utf-8") as out:
        for report in pool.map(lambda row: isolated(args.root, row, args.timeout), targets):
            print(json.dumps(report, allow_nan=False), file=out, flush=True)
            print(report["sha256"][:8], report["stage"], round(report["seconds"], 2), flush=True)


if __name__ == "__main__":
    main()
