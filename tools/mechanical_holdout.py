"""IC04. Execute a single fixed policy against the preregistered STEP manifest."""

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from tools.kicad_corpus import agreement, read_reference
from tools.mechanical_sources import PROTOCOL, STUDY


def imported(path):
    from OptiFEM.cad_import import checked_import

    with checked_import(path=path) as model:
        boxes = [s["bounds_m"] for s in model.after]
        diagonal = math.dist(
            [min(b[i] for b in boxes) for i in range(3)], [max(b[i] for b in boxes) for i in range(3, 6)]
        )
        return {
            "faces": sum(len(s["faces"]) for s in model.after),
            "volumes": sorted(s["volume_m3"] for s in model.after),
            "diagonal_m": diagonal,
        }


def worker(mode, path, target, row):
    try:
        if mode == "fit":
            data = fit(path, row)
        else:
            data = (read_reference if mode == "reference" else imported)(path)
    except Exception as exc:
        data = {"exception": type(exc).__name__, "detail": str(exc).replace(str(path), path.name)[:400]}
    target.write_text(json.dumps(data, allow_nan=False))


def isolated(mode, path, row):
    budget = PROTOCOL["fit_and_patch_seconds" if mode == "fit" else "reader_seconds"]
    start = perf_counter()
    with TemporaryDirectory() as work:
        state = Path(work) / "state.json"
        try:
            run = subprocess.run(
                [sys.executable, "-m", "tools.mechanical_holdout", mode, str(path), str(state), "--worker"],
                input=json.dumps(row),
                text=True,
                capture_output=True,
                timeout=budget,
                env=dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1"),
            )
            data = (
                json.loads(state.read_text())
                if run.returncode == 0
                else {"exception": "worker_failure", "code": run.returncode, "detail": run.stderr[-200:]}
            )
        except subprocess.TimeoutExpired:
            data = {"exception": "timeout"}
    return data | {"seconds": round(perf_counter() - start, 6)}


def process(task):
    mode, root, row = task
    path = (root / row["path"]).resolve()
    if not path.is_relative_to(root.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Unexpected STEP input")
    if mode == "fit" and not agreement(row):
        return row | {"fit": {"stage": "not_admitted"}}
    return row | {mode: isolated(mode, path, row)}


def independent(points, cells, volume):
    """Use oriented triple products and all six squared lengths, not engine quality metrics."""
    import numpy as np
    from itertools import combinations

    xyz = np.asarray(points)[cells]
    a, b, c = (xyz[:, i] - xyz[:, 0] for i in (1, 2, 3))
    volumes = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    edges2 = sum(np.sum((xyz[:, i] - xyz[:, j]) ** 2, axis=1) for i, j in combinations(range(4), 2))
    if (
        not len(volumes)
        or not np.all(np.isfinite(volumes) & (volumes > 0))
        or not np.all(np.isfinite(edges2) & (edges2 > 0))
    ):
        raise ValueError("Invalid signed cell volume or edge length")
    quality = 12 * (3 * volumes) ** (2 / 3) / edges2
    return {
        "minimum_ratio": float(quality.min()),
        "volume_error": float(abs(volumes.sum() / volume - 1)),
        "min_volume_m3": float(volumes.min()),
    }


def metrics(parts):
    return {
        "cells": sum(p.tetrahedra for p in parts.values()),
        "region_error": max(p.relative_error for p in parts.values()),
        "face_error": max(p.worst_face_area_error for p in parts.values()),
        "deviation_m": max(p.sampled_deviation for p in parts.values()),
    }


def fit(path, row):
    import numpy as np
    from OptiFEM.cad_verification import FitRejected, fit_imported_cad
    from tools.industrial_cad import patch

    h = row["engine"]["diagonal_m"] / PROTOCOL["spacing_divisor"]
    limit = h / PROTOCOL["deviation_divisor"]
    names = [f"part-{i}" for i in range(len(row["engine"]["volumes"]))]
    policy = PROTOCOL["fit"]
    out = {"spacing_m": h, "limit_m": limit}
    try:
        fitted = fit_imported_cad(path=path, spacing=h, part_names=names, max_deviation=limit, **policy)
    except FitRejected as exc:
        return out | {
            "stage": "fit_rejected",
            "detail": str(exc)[:300],
            "history": [metrics(p) for p in exc.history],
            "quality_retries": len(exc.quality_retries),
        }
    except (ValueError, RuntimeError) as exc:
        return out | {"stage": "mesh_rejected", "detail": str(exc)[:300]}
    result = fitted.result
    out.update(
        history=[metrics(p) for p in fitted.history],
        quality_retries=len(fitted.quality_retries),
        spacing_history_m=fitted.spacing_history_m,
        curvatures=fitted.curvature_history,
        generation_failures=fitted.generation_failures,
        engine_ratio=float(result.minimum_ratio),
    )
    ref = sum(row["reference"]["volumes"])
    mesh = result.space
    audit = independent(mesh.points, mesh.cells, ref)
    out.update(audit)
    if audit["minimum_ratio"] < policy["minimum_ratio"] or audit["volume_error"] > policy["volume_rtol"]:
        return out | {"stage": "independent_rejection"}
    out.update(patch(result))
    if "power_W" in out:
        out["freecad_power_W"] = float(ref / np.ptp(mesh.points[:, 0]) ** 2)
        out["freecad_power_error"] = abs(out["power_W"] / out["freecad_power_W"] - 1)
        if not out["freecad_power_error"] <= policy["volume_rtol"]:
            out["stage"] = "power_rejected"
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("reference", "engine", "fit"))
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args.mode, args.root, args.output, json.load(sys.stdin))
        return
    manifest = json.loads((STUDY / "manifest.json").read_text())
    rows = manifest
    if args.mode != "reference":
        if not args.prior:
            parser.error("Provide --prior")
        rows = [json.loads(line) for line in args.prior.read_text().splitlines()]
        if [{k: r[k] for k in manifest[0]} for r in rows] != manifest:
            raise ValueError("Changed manifest")
    tasks = [(args.mode, args.root, row) for row in rows]
    with args.output.open("x") as stream, ThreadPoolExecutor(PROTOCOL["jobs"]) as pool:
        for record in pool.map(process, tasks):
            print(json.dumps(record, allow_nan=False), file=stream, flush=True)


if __name__ == "__main__":
    main()
