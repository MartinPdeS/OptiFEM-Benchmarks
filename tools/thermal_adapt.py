"""Reproduce TH01 localized conduction measurements."""

import json
import numpy as np
import OptiFEM as fem
from OptiFEM.constrained_quality import optimize_constrained
from OptiFEM.thermal_refinement import refine_thermal
from optifem_benchmarks.meshing import CENTER, audit
from time import perf_counter

S = 0.06


def temperature(p):
    return S / np.sqrt(S**2 + np.sum((p - CENTER) ** 2, axis=-1))


def solve(m):
    c, p = m.cells, m.points
    b = (5 - np.sqrt(5)) / 20
    basis = b + np.eye(4) / np.sqrt(5)
    source = 3 * temperature(basis @ p[c]) ** 5 / S**2
    loads = (source @ basis) * m.measures[:, None] / 4
    rhs = np.bincount(c.ravel(), weights=loads.ravel(), minlength=len(p))
    wall = np.unique(m.boundary_facets)
    system = fem.ConstrainedSystem(
        matrix=m.stiffness(), dofs=wall, values=temperature(p[wall]), method="cg", preconditioner="jacobi", rtol=1e-10
    )
    r = system.solve(rhs=rhs)
    return r.values, float(r.relative_residual[0]), np.sqrt(np.mean(source**2, axis=1))


def error(m, t, order=4):
    x, w = np.polynomial.legendre.leggauss(order)
    a, b, c = np.array(np.meshgrid(*([(x + 1) / 2] * 3))).reshape(3, -1)
    weights = np.prod(np.meshgrid(*([w / 2] * 3)), axis=0).ravel() * 6 * (1 - a) ** 2 * (1 - b)
    basis = np.stack([a, (1 - a) * b, (1 - a) * (1 - b) * c, (1 - a) * (1 - b) * (1 - c)], axis=1)
    num = den = 0.0
    for i in range(0, len(m.cells), 512):
        cells = m.cells[i : i + 512]
        v = m.points[cells]
        delta = t[cells[:, 1:]] - t[cells[:, :1]]
        g = np.linalg.solve(v[:, 1:] - v[:, :1], delta[..., None])[..., 0]
        q = basis @ v
        exact = -(q - CENTER) * temperature(q)[..., None] ** 3 / S**2
        for_grad = np.sum((exact - g[:, None]) ** 2, axis=2)
        volume = m.measures[i : i + 512]
        num += volume @ (for_grad @ weights)
        den += volume @ (np.sum(exact**2, axis=2) @ weights)
    return float(np.sqrt(num / den))


def grid(n):
    return fem.box_mesh(size=(1, 1, 1), shape=(n + 1,) * 3)


def run(n, mode):
    start = perf_counter()
    m = grid(n if mode == "uniform" else 6)
    count = 0
    budget = 6 * n**3
    if mode == "optimized":
        budget = 99 * budget // 100
    if mode != "uniform":
        while len(m.cells) < budget and count < 30:
            t, res, f = solve(m)
            if res > 1e-8:
                raise RuntimeError("Intermediate solve failed")
            step = refine_thermal(mesh=m, temperature=t, source=f, fraction=0.55, max_cells=budget)
            if not len(step.marked):
                break
            m = step.space
            count += 1
        if mode == "optimized":
            m = optimize_constrained(mesh=m, max_cells=6 * n**3)
    t, res, _ = solve(m)
    elapsed = perf_counter() - start
    return dict(
        n=n,
        mode=mode,
        rounds=count,
        seconds=elapsed,
        residual=res,
        gradient_error=error(m, t),
        **audit(m.points, m.cells, None),
    )


if __name__ == "__main__":
    print(
        json.dumps(
            [run(n, mode) for n in (8, 12, 16) for mode in ("uniform", "adaptive", "optimized")],
            indent=2,
            allow_nan=False,
        )
    )
