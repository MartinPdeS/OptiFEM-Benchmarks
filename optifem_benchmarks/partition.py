"""Experimental test of a rigid slit and an independent spectral reference."""

import numpy as np
import OptiFEM as fem
from scipy.sparse.linalg import eigsh


def partition_modes(*, n, capture=None):
    """First five nonzero acoustic frequencies (Hz) in the Petyt cavity."""
    mesh = fem.rectangle_mesh(size=(0.236, 0.113), shape=(2 * n, n))
    # Duplicate pressure nodes along the baffle, keeping its tip connected.
    x, y = mesh.points.T
    split = np.flatnonzero(np.isclose(x, 0.118, rtol=0, atol=1e-12) & (y < 0.0565 - 1e-12))
    if len(split) != n // 2 or n % 2:
        raise ValueError("An even grid must resolve the partition and its tip.")
    right = x[mesh.cells].mean(1) > 0.118
    mapping = np.arange(len(x))
    mapping[split] = len(x) + np.arange(len(split))
    cells = mesh.cells.copy()
    cells[right] = mapping[cells[right]]
    space = fem.FunctionSpace(points=np.vstack([mesh.points, mesh.points[split]]), cells=cells)
    eigen, fields = eigsh(
        space.stiffness().to_scipy(),
        M=space.mass().to_scipy(),
        k=6,
        sigma=-1.0,
        v0=np.random.default_rng(42).normal(size=len(space.points)),
    )
    order = np.argsort(eigen)
    if capture is not None:
        capture.update(points=space.points * 1e3, cells=cells, field=fields[:, order[1]], unit="mm")
    return np.sqrt(eigen[order[1:]] * 118300) / (2 * np.pi)
