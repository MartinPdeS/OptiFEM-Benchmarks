"""Reproduce the four worst FreeCAD fits and challenge the quality gate."""

import hashlib
import json
import numpy as np
import sys
from itertools import combinations
from math import factorial, prod
from pathlib import Path

TARGET = 0.01
INPUTS = Path(__file__).resolve().parents[1] / "results" / "external-step" / "fit.jsonl"


def continuum_rms(delta, x, det):
    """Integrate the full squared error, including interpolation of x(1-x)."""
    # On a tet the exact error is sum(delta_i lambda_i) minus
    # sum_{i<j} (x_i-x_j)^2 lambda_i lambda_j. Integrate every product
    # with the normalized simplex moment 3! prod(alpha_i!)/(3+|alpha|)!.
    edges = list(combinations(range(4), 2))
    basis = [(i,) for i in range(4)] + edges

    def moment(powers):
        return 6 * prod(factorial(powers.count(i)) for i in range(4)) / factorial(3 + len(powers))

    gram = np.array([[moment(a + b) for a in basis] for b in basis])
    coefs = np.column_stack([delta] + [-((x[:, i] - x[:, j]) ** 2) for i, j in edges])
    return float(np.sqrt(np.average(((coefs @ gram) * coefs).sum(axis=1), weights=det)))


def measure(fit):
    from OptiFEM.mixed import ConstrainedSystem

    space = fit.result.space
    nodes = space.points
    xyz = nodes[space.cells]
    det = np.linalg.det(xyz[:, 1:] - xyz[:, 0, None])
    if not np.all(np.isfinite(det) & (det > 0)):
        raise ValueError("Invalid signed cell volume")
    lengths = sum(((xyz[:, i] - xyz[:, j]) ** 2).sum(axis=1) for i, j in combinations(range(4), 2))
    q = 12 * (det / 2) ** (2 / 3) / lengths
    np.testing.assert_allclose(q.min(), fit.result.minimum_ratio, rtol=1e-8)
    ids = np.unique(space.boundary_facets)
    x = nodes[:, 0]
    span = float(np.ptp(x))
    v = (x - x.min()) / span
    matrix = space.stiffness()
    current = ConstrainedSystem(matrix=matrix, dofs=ids, values=v[ids]).solve(rhs=np.zeros(len(v)))
    part = fit.result.parts["body"]
    exact = part.cad_volume / span**2
    power = float(current.values @ current.residual)
    # Independent quadratic reference field on the actual polyhedral domain.
    # Integral of the P1 interpolant squared via tetrahedral consistent mass.
    reference = v * (1 - v)
    field = ConstrainedSystem(matrix=matrix, dofs=ids, values=reference[ids]).solve(
        rhs=space.integral_weights(coefficient=2 / span**2)
    )
    delta = (field.values - reference)[space.cells]
    rms = np.sqrt(np.average((delta.sum(axis=1) ** 2 + (delta**2).sum(axis=1)) / 20, weights=det))
    return {
        "tetrahedra": len(det),
        "free_nodes": len(v) - len(ids),
        "minimum": float(q.min()),
        "p01": float(np.percentile(q, 1)),
        "below": int((q < TARGET).sum()),
        "volume_error": part.relative_error,
        "face_error": part.worst_face_area_error,
        "deviation_m": part.sampled_deviation,
        "voltage_error_V": float(abs(current.values - v).max()),
        "power_error": abs(power / exact - 1),
        "quadratic_nodal_rms_V": float(rms),
        "quadratic_continuum_rms_V": continuum_rms(delta, v[space.cells], det),
    }


def run(folder, row):
    from OptiFEM.cad_verification import FitRejected, fit_imported_cad

    path = folder / row["name"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Source file changed")
    h = row["spacing_m"]
    options = {
        "path": path,
        "part_names": ["body"],
        "spacing": h,
        "face_rtol": 0.02,
        "volume_rtol": 0.01,
        "max_deviation": h / 4,
        "curvature": row["resolutions"][-1],
        "max_cells": 500000,
    }
    initial = measure(fit_imported_cad(**options, max_passes=1))
    result = {
        "name": row["name"],
        "sha256": row["sha256"],
        "spacing_m": h,
        "curvature": options["curvature"],
        "before": initial,
    }
    try:
        fit = fit_imported_cad(**options, max_passes=4, minimum_ratio=TARGET, repair_quality=True, retry="measured")
    except FitRejected as e:
        return result | {"error": str(e)}
    return result | {
        "after": measure(fit),
        "passes": len(fit.history),
        "retries": [
            {"number": s.pass_number, "minimum": s.minimum_ratio, "below": s.failed_cells, "fields": len(s.sizes_m)}
            for s in fit.quality_retries
        ],
    }


if __name__ == "__main__":
    for line in INPUTS.read_text().splitlines():
        row = json.loads(line)
        if row.get("minimum_ratio", 1) < TARGET:
            print(json.dumps(run(Path(sys.argv[1]), row), allow_nan=False), flush=True)
