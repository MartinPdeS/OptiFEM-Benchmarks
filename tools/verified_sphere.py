"""Measure geometry and the temperature response of a conducting sphere."""

import json
import numpy as np
import OptiFEM as fem
from dataclasses import asdict
from OptiFEM.fitted_spheres import fitted_sphere_mesh
from optifem_benchmarks.meshing import CENTER, LEVELS, RADIUS, audit


def response(mesh):
    wall = np.unique(mesh.boundary_facets)
    p = mesh.points[wall] - CENTER
    exact = p[:, 0] * (1 - (4 / 7) * (RADIUS / np.linalg.norm(p, axis=1)) ** 3)
    inside = mesh.cell_labels == 1
    matrix = mesh.stiffness(coefficient=np.where(inside, 5.0, 1.0))
    system = fem.ConstrainedSystem(
        matrix=matrix, dofs=wall, values=exact, method="cg", preconditioner="jacobi", rtol=1e-10
    )
    result = system.solve(rhs=np.zeros(len(mesh.points)))
    c = mesh.cells[inside]
    nodes = mesh.points[c]
    temp = result.values[c]
    edges = nodes[:, 1:] - nodes[:, :1]
    gradient = np.linalg.solve(edges, (temp[:, 1:] - temp[:, :1])[..., None])[:, 0, 0]
    value = float(np.average(gradient, weights=np.linalg.det(edges)))
    metrics = audit(mesh.points, mesh.cells, mesh.cell_labels, sphere=True)
    metrics.update(
        gradient_K_per_m=value,
        relative_gradient_error=abs(value / (3 / 7) - 1),
        residual=float(result.relative_residual[0]),
    )
    return metrics


def study(n):
    model = fem.Sample(size=(1, 1, 1))
    model.add_sphere(name="insert", center=CENTER, radius=RADIUS)
    before = response(model.mesh(resolution=1 / n))
    fit = fitted_sphere_mesh(
        size=(1, 1, 1),
        spheres={"insert": (CENTER, RADIUS)},
        resolution=1 / n,
        relative_volume_error=0.001,
        max_deviation=0.0003,
        max_cells=350000,
    )
    after = response(fit.space)
    checks = {
        "volume": after["relative_volume_error"] <= 0.001,
        "deviation": fit.history[-1].regions[0].max_deviation <= 0.0003,
        "topology": all(after[k] == 0 for k in ("invalid", "duplicates", "nonmanifold", "interior_free")),
        "residual": max(before["residual"], after["residual"]) <= 1e-8,
        "field": after["relative_gradient_error"] < before["relative_gradient_error"]
        and (n != 12 or after["relative_gradient_error"] < 0.01),
    }
    return {
        "n": n,
        "before": before,
        "after": after,
        "history": [asdict(step) for step in fit.history],
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps([study(n) for n in LEVELS["M03"]], indent=2, allow_nan=False))
