"""Bracket the fitted n=12 mesh with ordinary grids by cell and node counts."""

import json
import time
from .verified_sphere import CENTER, RADIUS, fem, fitted_sphere_mesh, response


def generate(n):
    if n == 12:
        return fitted_sphere_mesh(
            size=(1, 1, 1),
            spheres={"insert": (CENTER, RADIUS)},
            resolution=1 / n,
            relative_volume_error=0.001,
            max_deviation=0.0003,
            max_cells=350000,
        ).space
    model = fem.Sample(size=(1, 1, 1))
    model.add_sphere(name="insert", center=CENTER, radius=RADIUS)
    return model.mesh(resolution=1 / n, max_cells=350000)


def compare():
    rows = {n: {"n": n, "fitted": n == 12, "generation_s": []} for n in (34, 12, 35)}
    for order in [(34, 12, 35), (12, 35, 34), (35, 34, 12)]:
        for n in order:
            start = time.perf_counter()
            mesh = generate(n)
            rows[n]["generation_s"].append(time.perf_counter() - start)
            if "result" not in rows[n]:
                rows[n]["result"] = response(mesh)
            del mesh
    return list(rows.values())


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, allow_nan=False))
