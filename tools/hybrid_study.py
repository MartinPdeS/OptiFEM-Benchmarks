"""Measure radial conductance and heating with analytical reference fields."""

import json
import numpy as np
from OptiFEM.hybrid import mapped_mesh, solve_diffusion


def study():
    records = []
    for n in (4, 8, 16):
        grid = np.linspace(0, 1, n + 1)
        ring = mapped_mesh(x=1 + grid, y=None, sectors=4 * n)
        a = solve_diffusion(mesh=ring, rtol=1e-12)
        current = a.residual[ring.end].sum()
        cube = mapped_mesh(x=grid, y=grid, z=grid, transition=n // 2)
        b = solve_diffusion(mesh=cube, source=2, end=0, rtol=1e-12)
        z = cube.points[:, 2]
        records.append(
            {
                "n": n,
                "quads": ring.cell_count,
                "conductance_S_per_m": float(current),
                "relative_error": float(abs(current * np.log(2) / (2 * np.pi) - 1)),
                "blocks": {block.kind: len(block.cells) for block in cube.blocks},
                "temperature_max_error_K": float(np.max(abs(b.values - z * (1 - z)))),
                "heat_out_W": [float(-b.residual[ids].sum()) for ids in (cube.start, cube.end)],
            }
        )
    return records


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
