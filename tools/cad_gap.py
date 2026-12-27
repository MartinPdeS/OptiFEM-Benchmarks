"""CG01: paired curved solids with an analytically known narrow gap."""

import argparse
import json
import math
import numpy as np
import OptiFEM as fem
import os
import subprocess
import sys
from itertools import combinations
from optifem_benchmarks.meshing import measures, metadata
from pathlib import Path
from time import perf_counter

LEVELS = (0, 1, 2, 3)
NAMES = ("host", "left", "right")
CENTERS = np.array([[600, 1000, 1000], [1400, 1000, 1000]])
RADIUS = 350
GAP = 100
TOL = 0.001


def axial_gap(points, cells, labels):
    """Clip the centre line to tetrahedra in nm via nonnegative barycentric coordinates."""
    vertices = points[cells]
    selected = ((vertices.min(axis=1) <= 1000)[:, 1:] & (vertices.max(axis=1) >= 1000)[:, 1:]).all(axis=1)
    v = vertices[selected]
    labels = labels[selected]
    inverse = np.linalg.inv(v[:, 1:] - v[:, :1])
    offset = np.einsum("ni,nij->nj", 1000 - v[:, 0], inverse)
    slope = inverse[:, 0]
    offset = np.column_stack([offset, 1 - offset.sum(axis=1)])
    slope = np.column_stack([slope, -slope.sum(axis=1)])
    with np.errstate(divide="ignore", invalid="ignore"):
        cuts = -offset / slope
    lo = np.where(slope > 0, cuts, -np.inf).max(axis=1)
    hi = np.where(slope < 0, cuts, np.inf).min(axis=1)
    valid = (hi > lo + 1e-8) & ~((slope == 0) & (offset < 0)).any(axis=1)
    if not all(np.any(valid & (labels == i)) for i in range(3)):
        raise ValueError("Missing material along the centre line")
    left = float(max(hi[valid & (labels == 1)]))
    right = float(min(lo[valid & (labels == 2)]))
    lo = np.maximum(lo, left)
    hi = np.minimum(hi, right)
    host = valid & (labels == 0) & (hi > lo + 1e-8)
    if right <= left or not host.any():
        raise ValueError("No host gap between the two spheres")
    order = np.argsort(lo[host])
    start = lo[host][order]
    end = hi[host][order]
    holes = np.r_[start, right] - np.r_[left, np.maximum.accumulate(end)]
    return {
        "gap_nm": right - left,
        "uncovered_nm": float(max(0, holes.max())),
        "max_chord_nm": float(max(end - start)),
        "host_intersections": int(host.sum()),
    }


def interfaces(points, cells, labels):
    """Pair sorted facets with their owners and check closed material surfaces."""
    faces = np.sort(cells[:, list(combinations(range(4), 3))].reshape(-1, 3), axis=1)
    order = np.lexsort(faces.T)
    ordered = faces[order]
    first = np.flatnonzero(np.r_[True, np.any(ordered[1:] != ordered[:-1], axis=1)])
    counts = np.diff(np.r_[first, len(order)])
    if max(counts) > 2:
        raise ValueError("Nonmanifold tetrahedral face")
    exterior = first[counts == 1]
    boundary = points[ordered[exterior]]
    walls = ((abs(boundary) < TOL).all(axis=1) | (abs(boundary - 2000) < TOL).all(axis=1)).any(axis=1)
    if not walls.all() or labels[order[exterior] // 4].any():
        raise ValueError("Internal crack or exposed sphere")
    shared = first[counts == 2]
    # Lexicographic face combinations omit local vertices 3, 2, 1, 0.
    # Both opposite vertices must lie strictly on different sides.
    x, y, z = points[ordered[shared]].transpose(1, 0, 2)
    normals = np.cross(y - x, z - x)
    signs = []
    for owner in (order[shared], order[shared + 1]):
        opposite = points[cells[owner // 4, 3 - owner % 4]]
        signs.append(np.sign(np.einsum("ni,ni->n", normals, opposite - x)))
    if np.any(signs[0] * signs[1] != -1):
        raise ValueError("Folded or duplicated tetrahedron at a shared face")
    a, b = labels[order[shared] // 4], labels[order[shared + 1] // 4]
    if np.any((a != b) & (a != 0) & (b != 0)):
        raise ValueError("Spheres share a facet")
    result = {}
    for i, center in enumerate(CENTERS, 1):
        surface = ordered[shared[(a != b) & ((a == i) | (b == i))]]
        if not len(surface):
            raise ValueError("Missing spherical interface")
        edges = surface[:, [[0, 1], [0, 2], [1, 2]]].reshape(-1, 2)
        if not np.all(np.unique(edges, axis=0, return_counts=True)[1] == 2):
            raise ValueError("Open or nonmanifold sphere interface")
        radius = np.linalg.norm(points[np.unique(surface)] - center, axis=1)
        result[NAMES[i]] = {"facets": len(surface), "vertex_error_nm": float(max(abs(radius - RADIUS)))}
    return result


def inspect(mesh):
    points, cells = mesh.points * 1e9, mesh.cells
    labels = np.full(len(cells), -1)
    for i, name in enumerate(NAMES):
        labels[mesh.cell_labels == mesh.region_names.index(name)] = i
    if set(np.unique(labels)) != {0, 1, 2}:
        raise ValueError("Unexpected or missing material")
    signed = measures(points, cells)
    volumes = np.bincount(labels, weights=abs(signed))
    lengths = sum(
        np.sum((points[cells[:, i]] - points[cells[:, j]]) ** 2, axis=1) for i, j in combinations(range(4), 2)
    )
    quality = 12 * (3 * abs(signed)) ** (2 / 3) / lengths
    surfaces = interfaces(points, cells, labels)
    for i in (1, 2):
        surfaces[NAMES[i]]["volume_error"] = float(abs(volumes[i] / (4 * math.pi * RADIUS**3 / 3) - 1))
    return {
        "nodes": len(points),
        "cells": len(cells),
        "nonpositive": int((signed <= 0).sum()),
        "cube_error": float(abs(volumes.sum() / 2000**3 - 1)),
        "quality": np.percentile(quality, [0, 1, 5, 50]).tolist(),
        **surfaces,
        **axial_gap(points, cells, labels),
    }


def draw(level):
    start = perf_counter()
    with fem.CAD(unit=1e-6) as cad:
        regions = {"host": [cad.occ.addBox(0, 0, 0, 2, 2, 2)]}
        for center, name in zip(CENTERS, NAMES[1:], strict=True):
            regions[name] = [cad.occ.addSphere(*(center / 1000), RADIUS / 1000)]
        mesh = cad.mesh(regions=regions, spacing=0.24, curvature=12, gap_intervals=level or None)
        detected = [distance * 1000 for a, b, distance in cad.detected_gaps if {a, b} == {"left", "right"}]
    elapsed = perf_counter() - start
    result = inspect(mesh)
    peak = None
    if sys.platform in ("linux", "darwin"):
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1024 if sys.platform == "linux" else 1)
    return {
        "intervals": level,
        "detected_nm": detected,
        "generation_s": elapsed,
        "audit_s": perf_counter() - start - elapsed,
        "peak_bytes": peak,
        **result,
    }


def checks(rows):
    if tuple(r["intervals"] for r in rows) != LEVELS:
        raise ValueError("Expected complete CG01 sequence")
    fine = rows[-1]
    return {
        "positive": all(r["nonpositive"] == 0 for r in rows),
        "cube": all(r["cube_error"] <= 1e-10 for r in rows),
        "interfaces": all(r[k]["vertex_error_nm"] <= 0.01 and r[k]["facets"] > 0 for k in NAMES[1:] for r in rows),
        "detected": all(len(r["detected_nm"]) == 1 and abs(r["detected_nm"][0] - GAP) <= 0.01 for r in rows[1:]),
        "coverage": all(r["uncovered_nm"] <= TOL for r in rows),
        "volumes": all(fine[k]["volume_error"] <= 0.01 for k in NAMES[1:]),
        "gap": abs(fine["gap_nm"] - GAP) <= 3,
        "chord": fine["max_chord_nm"] <= 50,
    }


def run(output):
    import gmsh

    rows = []
    for level in LEVELS:
        cmd = [sys.executable, "-m", "tools.cad_gap", "--draw", str(level)]
        rows.append(
            json.loads(
                subprocess.check_output(
                    cmd, env=dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
                )
            )
        )
    report = {
        "protocol": "CG01",
        "environment": metadata(os.getenv("CXX", "g++")),
        "gmsh": gmsh.__version__,
        "rows": rows,
        "checks": checks(rows),
    }
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["checks"])
    if not all(report["checks"].values()):
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draw", type=int, choices=LEVELS, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path, default=Path("build/cad-gap.json"))
    args = parser.parse_args()
    if args.draw is not None:
        print(json.dumps(draw(args.draw), allow_nan=False))
    else:
        run(args.output)
