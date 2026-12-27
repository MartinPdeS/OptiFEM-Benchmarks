"""Model disconnected conductors in two unmodified FreeCAD exchange files."""

import hashlib
import json
import numpy as np
import sys
from itertools import combinations
from math import dist
from OptiFEM.cad_import import checked_import
from OptiFEM.cad_verification import fit_imported_cad
from OptiFEM.mixed import ConstrainedSystem
from pathlib import Path


def run(path, count):
    with checked_import(path=path) as model:
        if len(model.tags) != count:
            raise ValueError("Unexpected component count")
        gaps = [model.cad.occ.getDistance(3, a, 3, b)[0] * model.cad.unit for a, b in combinations(model.tags, 2)]
        if min(gaps) <= 0:
            raise ValueError("Expected electrically separated parts")
        h = min(dist(r["bounds_m"][:3], r["bounds_m"][3:]) for r in model.after) / 12
    names = [f"body{i}" for i in range(count)]
    fit = fit_imported_cad(
        path=path,
        part_names=names,
        contacts=[],
        spacing=h,
        volume_rtol=0.01,
        face_rtol=0.02,
        max_deviation=h / 4,
        curvature=16,
        max_cells=500000,
        max_passes=3,
        retry="measured",
    )
    mesh = fit.result.space
    ids = np.unique(mesh.boundary_facets)
    voltage = np.full(len(mesh.points), np.nan)
    expected = 0
    for i, name in enumerate(names):
        nodes = np.unique(mesh.cells[mesh.cell_labels == mesh.region_names.index(name)])
        if np.any(np.isfinite(voltage[nodes])):
            raise ValueError("Shared electrical node")
        x = mesh.points[nodes, 0]
        voltage[nodes] = 2 * i + (x - x.min()) / np.ptp(x)
        expected += fit.result.parts[name].cad_volume / np.ptp(x) ** 2
    if not np.all(np.isfinite(voltage)):
        raise ValueError("Missing voltage reference")
    field = ConstrainedSystem(matrix=mesh.stiffness(), dofs=ids, values=voltage[ids]).solve(rhs=np.zeros(len(voltage)))
    power = float(field.values @ field.residual)
    return {
        "gaps_m": gaps,
        "curvature": fit.curvature_history,
        "parts": count,
        "cells": len(mesh.cells),
        "free": len(voltage) - len(ids),
        "power_W": power,
        "exact_W": float(expected),
        "power_error": float(abs(power / expected - 1)),
        "max_voltage_error_V": float(abs(field.values - voltage).max()),
        "normalized_imbalance": float(abs(field.residual[ids].sum()) / expected),
        "stage": "solved",
    }


if __name__ == "__main__":
    for name, count in [("I22_2_5_16withEPL22_6_16.stp", 2), ("RLF_12545.stp", 3)]:
        path = Path(sys.argv[1]) / name
        try:
            result = run(path, count)
        except (ValueError, RuntimeError) as error:
            result = {"stage": "failed", "error": str(error)}
        print(
            json.dumps(
                {"name": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), **result}, allow_nan=False
            ),
            flush=True,
        )
