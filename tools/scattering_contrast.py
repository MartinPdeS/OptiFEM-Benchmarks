"""Cross-check complex scattering fields for two shapes and three grid sizes."""

import csv
import numpy as np
import OptiFEM as fem
import sys

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(
    (
        "nodes_per_axis",
        "geometry",
        "real_index",
        "unknowns",
        "solver",
        "iterations",
        "relative_field_difference",
        "residual",
    )
)
for n in (10, 12, 14):
    mesh = fem.box_mesh(size=[2e-6] * 3, shape=[n] * 3)
    p = mesh.points[mesh.cells].mean(1) - 1e-6
    for name, index in (("sphere", 1.45), ("slab", 2.4), ("sphere", 3.5)):
        if name == "sphere":
            inside = np.linalg.norm(p, axis=1) < 0.27e-6
        else:
            inside = np.max(abs(p) / [0.215e-6, 0.15e-6, 0.10e-6], axis=1) < 1
        settings = {
            "mesh": mesh,
            "wavelength": 1.5e-6,
            "pml_depth": 2e-6 / 3,
            "permittivity": np.where(inside, (index + 0.01j) ** 2, 1),
            "angular_order": 6,
            "rtol": 1e-8,
            "workers": 1,
        }
        direct = fem.solve_scattering_3d(**settings, solver="direct")
        # Released engines predating the new policy can test FGMRES explicitly.
        method = "auto" if hasattr(fem, "plan_scattering_solver") else "fgmres"
        trial = fem.solve_scattering_3d(**settings, solver=method)
        relative = np.linalg.norm(direct.scattered - trial.scattered) / np.linalg.norm(direct.scattered)
        out.writerow((n, name, index, trial.unknowns, trial.solver, trial.iterations, relative, trial.residual))
        if trial.solver != "fgmres" or not (trial.residual <= 1e-8 and relative < 1e-5):
            raise RuntimeError(f"Check {n} nodes per axis, {name}, n={index}")
