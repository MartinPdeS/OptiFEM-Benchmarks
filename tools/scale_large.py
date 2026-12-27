"""One fresh process per S02 fitted sphere, reporting generation and audit separately."""

import json
import OptiFEM as fem
import resource
import sys
from time import perf_counter
from tools.scale_mesh import CENTER, RADIUS, audit


def run(n):
    model = fem.Sample(size=(1, 1, 1))
    model.add_sphere(name="insert", center=CENTER, radius=RADIUS)
    start = perf_counter()
    mesh = model.mesh(resolution=1 / n, workers=2, max_cells=11500000)
    wall = perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    start = perf_counter()
    report = audit(mesh.points, mesh.cells, mesh.cell_labels)
    return {
        "n": n,
        "generation_s": wall,
        "generation_peak_rss": peak,
        "rss_per_cell": peak / len(mesh.cells),
        "audit_s": perf_counter() - start,
        **report,
    }


if __name__ == "__main__":
    print(json.dumps(run(int(sys.argv[1])), indent=2, allow_nan=False))
