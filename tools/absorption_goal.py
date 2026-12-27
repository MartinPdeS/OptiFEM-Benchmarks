"""Nonmatching-grid heat transfer against an independent manufactured field."""

import json
import numpy as np
from pathlib import Path


def study():
    from OptiFEM.absorption import absorption_load
    from OptiFEM.meshes import box_mesh, rectangle_mesh
    from OptiFEM.mixed import ConstrainedSystem

    rows = []
    for d, levels in ((2, [4, 8, 16, 32]), (3, [3, 5, 7, 9])):
        for n in levels:

            def grid(count, d=d):
                if d == 2:
                    return rectangle_mesh(size=(1, 1), shape=(count, count + 1))
                return box_mesh(size=(1, 1, 1), shape=(count + 1, count + 2, count + 1))

            source = grid(2 * n + 1)
            target = grid(n)
            u = source.points[:, 0]
            rhs = absorption_load(optical=source, thermal=target, field=np.column_stack([u + 1j, 1j * u]), loss=6)
            x = target.points[:, 0]
            fixed = np.flatnonzero(x == 0)
            sol = ConstrainedSystem(
                matrix=target.stiffness(coefficient=1), dofs=fixed, values=np.zeros(len(fixed))
            ).solve(rhs=rhs)
            exact = 10 * x - 3 * x**2 - x**4
            rows.append(
                {
                    "dim": d,
                    "source_cells": len(source.cells),
                    "target_cells": len(target.cells),
                    "power": float(rhs.sum()),
                    "moment": (rhs @ target.points).tolist(),
                    "outflow": float(-sol.residual[fixed].sum()),
                    "peak": float(sol.values.max()),
                    "max_error": float(abs(exact - sol.values).max()),
                }
            )
    return rows


if __name__ == "__main__":
    Path("results/physics-goals/absorption.json").write_text(json.dumps(study(), allow_nan=False, indent=2) + "\n")
