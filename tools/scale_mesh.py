"""Measure standalone fitted tetrahedral generation and independent quality checks."""

import argparse
import hashlib
import json
import math
import numpy as np
import OptiFEM as fem
import os
import subprocess
import sys
from itertools import combinations
from optifem_benchmarks.meshing import CENTER, RADIUS, metadata
from pathlib import Path
from time import perf_counter_ns, process_time_ns

LEVELS = (12, 26, 56)
WORKERS = (1, 2, 4)
LIMIT = 1_500_000


def audit(points, cells, labels, batch=32768):
    """Chunked determinant, volume and unsigned mean ratio without engine metrics."""
    if len(cells) != len(labels) or not np.isin(labels, (0, 1)).all():
        raise ValueError("Expected one binary material label per cell")
    cube = sphere = 0.0
    invalid = 0
    quality = np.empty(len(cells))
    for start in range(0, len(cells), batch):
        sl = slice(start, start + batch)
        vertices = points[cells[sl]]
        a, b, c = (vertices[:, i] - vertices[:, 0] for i in (1, 2, 3))
        signed = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
        if not np.isfinite(signed).all():
            raise ValueError("Nonfinite volume")
        invalid += int(np.sum(signed <= 0))
        volumes = abs(signed)
        cube += float(volumes.sum())
        sphere += float(volumes[labels[sl] == 1].sum())
        lengths = sum(np.sum((vertices[:, i] - vertices[:, j]) ** 2, axis=1) for i, j in combinations(range(4), 2))
        quality[sl] = 12 * (3 * volumes) ** (2 / 3) / lengths
    digest = hashlib.sha256()
    for values in (points, cells, labels):
        digest.update(np.ascontiguousarray(values))
    return {
        "nodes": len(points),
        "cells": len(cells),
        "nonpositive": invalid,
        "cube_error_m3": abs(cube - 1),
        "sphere_m3": sphere,
        "sphere_error": abs(sphere / (4 * math.pi * RADIUS**3 / 3) - 1),
        "mean_ratio_min_p1_p5_p50": np.percentile(quality, [0, 1, 5, 50]).tolist(),
        "sha256": digest.hexdigest(),
    }


def draw(n, workers):
    model = fem.Sample(size=(1, 1, 1))
    model.add_sphere(name="insert", center=CENTER, radius=RADIUS)
    wall = perf_counter_ns()
    cpu = process_time_ns()
    mesh = model.mesh(resolution=1 / n, workers=workers, max_cells=LIMIT)
    cost = process_time_ns() - cpu
    elapsed = perf_counter_ns() - wall
    start = perf_counter_ns()
    stats = audit(mesh.points, mesh.cells, mesh.cell_labels)
    check = perf_counter_ns() - start
    peak = None
    if sys.platform in ("linux", "darwin"):
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1024 if sys.platform == "linux" else 1)
    return {
        "n": n,
        "workers": workers,
        "wall_ns": elapsed,
        "cpu_ns": cost,
        "audit_ns": check,
        "cells_per_s": len(mesh.cells) * 1e9 / elapsed,
        "peak_bytes": peak,
        **stats,
    }


def checks(rows):
    expected = sorted((n, w, k) for n in LEVELS for w in WORKERS for k in (1, 2, 3))
    if sorted((r["n"], r["workers"], r["round"]) for r in rows) != expected:
        raise ValueError("Missing or repeated S01 draw")
    finest = [r for r in rows if r["n"] == LEVELS[-1]]
    return {
        "orientation": all(r["nonpositive"] == 0 for r in rows),
        "cube": all(r["cube_error_m3"] <= 1e-10 for r in rows),
        "sphere": all(r["sphere_error"] <= 0.05 for r in rows),
        "fine_sphere": all(r["sphere_error"] <= 0.005 for r in finest),
        "million": all(1_000_000 <= r["cells"] <= LIMIT for r in finest),
        "deterministic": all(len({r["sha256"] for r in rows if r["n"] == n}) == 1 for n in LEVELS),
    }


def run(output):
    rows = []
    report = {"protocol": "S01", "environment": metadata(os.getenv("CXX", "g++")), "rows": rows}
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
    for n in LEVELS:
        for i in range(3):
            for workers in WORKERS[i:] + WORKERS[:i]:
                cmd = [sys.executable, "-m", "tools.scale_mesh", "--draw", str(n), str(workers)]
                row = json.loads(subprocess.check_output(cmd, env=env))
                rows.append({"round": i + 1, **row})
                print(n, workers, row["cells"], row["wall_ns"] / 1e9, flush=True)
    report["checks"] = checks(rows)
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["checks"])
    if not all(report["checks"].values()):
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draw", nargs=2, type=int, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path, default=Path("build/scale-mesh.json"))
    args = parser.parse_args()
    if args.draw:
        print(json.dumps(draw(*args.draw), allow_nan=False))
    else:
        run(args.output)
