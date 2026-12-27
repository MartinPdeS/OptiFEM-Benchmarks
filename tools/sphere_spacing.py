"""Measure the actual interface grid behind the nonmonotone M03 volume errors."""

import csv
import numpy as np
import OptiFEM as fem
import sys
from itertools import combinations
from optifem_benchmarks.meshing import CENTER, LEVELS, RADIUS, audit


def sensitivity(n, spacing):
    model = fem.Sample(size=(1, 1, 1))
    model.add_sphere(name="insert", center=CENTER, radius=RADIUS)
    if spacing is not None:
        model.refine_interface(name="insert", resolution=spacing)
    mesh = model.mesh(resolution=1 / n)
    result = audit(mesh.points, mesh.cells, mesh.cell_labels, sphere=True)
    interior = mesh.cells[mesh.cell_labels == 1]
    faces = np.vstack([np.delete(interior, i, axis=1) for i in range(4)])
    unique, counts = np.unique(np.sort(faces, axis=1), axis=0, return_counts=True)
    surface = unique[counts == 1]
    edges = np.unique(np.vstack([surface[:, pair] for pair in combinations(range(3), 2)]), axis=0)
    lengths = np.linalg.norm(mesh.points[edges[:, 1]] - mesh.points[edges[:, 0]], axis=1)
    return (
        n,
        spacing or "automatic",
        len(mesh.cells),
        len(surface),
        *np.percentile(lengths, [50, 95]),
        result["relative_volume_error"],
        result["centroid_error_m"],
    )


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "n",
            "interface_target_m",
            "cells",
            "facets",
            "edge_p50_m",
            "edge_p95_m",
            "relative_volume_error",
            "centroid_error_m",
        ]
    )
    for n in LEVELS["M03"]:
        for target in (None, 0.04):
            writer.writerow(sensitivity(n, target))
