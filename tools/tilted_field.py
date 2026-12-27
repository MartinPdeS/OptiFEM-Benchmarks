"""Independent harmonic cubic on a Gmsh seed with and without metric adaptation."""

import json
import numpy as np
from time import perf_counter


def exact(x):
    d = x[..., 0] - x[..., 1]
    z = x[..., 2] - 0.5
    return d**3 - 6 * d * z * z


def hessian(x, labels):
    d = x[:, 0] - x[:, 1]
    z = x[:, 2] - 0.5
    return np.array([[6 * d, -6 * d, -12 * z], [-6 * d, 6 * d, 12 * z], [-12 * z, 12 * z, -12 * d]]).transpose(2, 0, 1)


def seed(h):
    import OptiFEM as fem
    from OptiFEM.meshes import from_gmsh

    with fem.CAD(unit=1.0) as cad:
        cad.occ.addBox(0, 0, 0, 1, 1, 1)
        cad.occ.synchronize()
        cad.gmsh.option.setNumber("General.NumThreads", 1)
        cad.gmsh.option.setNumber("Mesh.MeshSizeMax", h)
        cad.gmsh.option.setNumber("Mesh.MeshSizeMin", h)
        cad.model.mesh.generate(3)
        return from_gmsh(model=cad.model, scale=1.0)


def measure(mesh):
    import OptiFEM as fem

    nodes = np.unique(mesh.boundary_facets)
    dc = fem.CurrentSolver(mesh=mesh, conductivity=1)
    dc.set_fixed_nodes(nodes=nodes, value=exact(mesh.points[nodes]))
    solution = dc.solve()
    p = mesh.points[mesh.cells]
    v = solution.values[mesh.cells]
    edges = p[:, 1:] - p[:, :1]
    vol = np.linalg.det(edges) / 6
    grad = np.linalg.solve(edges, (v[:, 1:] - v[:, :1])[..., None])[..., 0]
    power = float(vol @ np.sum(grad**2, axis=1))
    center = p.mean(axis=1)
    error = float(np.sqrt(vol @ ((v.mean(axis=1) - exact(center)) ** 2)))
    if (
        not np.all(vol > 0)
        or not np.isclose(vol.sum(), 1, atol=1e-10, rtol=0)
        or not np.isclose(power, solution.dissipated_power, rtol=1e-9, atol=0)
    ):
        raise ValueError("Invalid signed volumes or inconsistent power")
    return {
        "cells": len(vol),
        "nodes": len(mesh.points),
        "free": len(mesh.points) - len(nodes),
        "minimum_ratio": float(mesh.cell_quality.min()),
        "power_W": power,
        "relative_power_error": abs(power / 3.1 - 1),
        "centroid_rms_V": error,
    }


if __name__ == "__main__":
    from OptiFEM.spatial_metric import hessian_metric, refine_spatial

    for kind, levels in [("uniform", [0.32, 0.2, 0.125, 0.08]), ("metric", [0.18, 0.09, 0.045, 0.0225])]:
        for level in levels:
            start = perf_counter()
            m = seed(level if kind == "uniform" else 0.32)
            if kind == "metric":
                field = hessian_metric(hessian=hessian, atol=level, max_spacing=0.5)
                m = refine_spatial(mesh=m, field=field, intersections=False, max_cells=150000, rounds=20).space
            elapsed = perf_counter() - start
            print(
                json.dumps({"kind": kind, "level": level, "mesh_seconds": elapsed, **measure(m)}, allow_nan=False),
                flush=True,
            )
