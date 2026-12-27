"""Fixed background, progressively finer M03 surface controls. Geometry only."""

import csv
import OptiFEM as fem
import sys
from optifem_benchmarks.meshing import CENTER, RADIUS, audit


def study():
    for spacing in (0.06, 0.04, 0.025, 0.018, 0.013):
        model = fem.Sample(size=(1, 1, 1))
        model.add_sphere(name="insert", center=CENTER, radius=RADIUS)
        model.refine_interface(name="insert", resolution=spacing)
        mesh = model.mesh(resolution=1 / 12)
        result = audit(mesh.points, mesh.cells, mesh.cell_labels, sphere=True)
        yield {
            "target_m": spacing,
            **{
                name: result[name]
                for name in (
                    "nodes",
                    "elements",
                    "invalid",
                    "duplicates",
                    "nonmanifold",
                    "interior_free",
                    "measure_error",
                    "relative_volume_error",
                    "centroid_error_m",
                )
            },
            **dict(zip(("minimum", "p1", "p5", "median"), result["quality"], strict=True)),
        }


if __name__ == "__main__":
    for i, row in enumerate(study()):
        if not i:
            writer = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator="\n")
            writer.writeheader()
        writer.writerow(row)
        sys.stdout.flush()
