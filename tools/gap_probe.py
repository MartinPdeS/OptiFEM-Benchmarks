"""Verify CG01 local refinement against the independent axial audit."""

import json
import numpy as np
from OptiFEM.probe_refinement import refine_probe
from tools.cad_gap import CENTERS, NAMES, RADIUS, axial_gap, fem, inspect


def run():
    with fem.CAD(unit=1e-6) as cad:
        regions = {"host": [cad.occ.addBox(0, 0, 0, 2, 2, 2)]}
        for center, name in zip(CENTERS, NAMES[1:], strict=True):
            regions[name] = [cad.occ.addSphere(*(center / 1000), RADIUS / 1000)]
        mesh = cad.mesh(regions=regions, spacing=0.24, curvature=12, gap_intervals=3)
    shifts = [(0, 0)] + [(y, z) for y in (-50, 0, 50) for z in (-50, 0, 50) if y or z]

    def measurements(space):
        labels = np.array([NAMES.index(space.region_names[i]) for i in space.cell_labels])
        return [axial_gap(space.points * 1e9 - [0, y, z], space.cells, labels) for y, z in shifts]

    before = measurements(mesh)
    current = mesh
    steps = []
    for y, z in shifts:
        a, b = (CENTERS + [0, y, z]) * 1e-9
        result = refine_probe(mesh=current, start=a, end=b, region="host", max_chord=1e-7 / 3, max_cells=90000)
        current = result.space
        steps.append(
            {"shift_nm": [y, z], "cells": len(current.cells), "status": result.status, "history_m": result.maxima}
        )
    return {
        "before": inspect(mesh),
        "after": inspect(current),
        "steps": steps,
        "initial_lines": before,
        "final_lines": measurements(current),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
