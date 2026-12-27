"""Convergence and false acceptance against exact scalar annulus eigenvalues."""

import json
import numpy as np
from itertools import product
from pathlib import Path
from scipy.optimize import brentq
from scipy.special import jv, yv
from time import perf_counter


def reference_nm(a_um, b_um, m, index, radial):
    # Dimensionless x = k*b. The Rayleigh quotient bounds x from below by m.
    def determinant(x):
        y = x * a_um / b_um
        return jv(m, y) * yv(m, x) - jv(m, x) * yv(m, y)

    grid = np.linspace(m, m + (radial + 4) * np.pi * b_um / (b_um - a_um), 1025)
    values = determinant(grid)
    changes = np.flatnonzero(np.signbit(values[1:]) != np.signbit(values[:-1]))
    i = changes[radial - 1]
    root = brentq(determinant, grid[i], grid[i + 1], xtol=1e-13)
    return 2000 * np.pi * index * b_um / root


def study():
    from OptiFEM.ring_adaptation import solve_ring_adaptive

    rows = []
    for a, width, m, index, radial in product((2.5, 4.5, 9.0), (0.35, 1.0, 2.0), (8, 24, 40, 64), (1.45, 2.1), (1, 2)):
        b = a + width
        exact = reference_nm(a, b, m, index, radial)
        start = perf_counter()
        result = solve_ring_adaptive(
            radii=[a * 1e-6, b * 1e-6], indices=[index], azimuthal_order=m, radial_order=radial, tolerance_nm=0.01
        )
        if result.status == "mode_unresolved":
            retry = solve_ring_adaptive(
                radii=[a * 1e-6, b * 1e-6],
                indices=[index],
                azimuthal_order=m,
                radial_order=radial,
                tolerance_nm=0.01,
                initial_intervals=8,
            )
            followup = {
                "status": retry.status,
                "dofs": retry.history[-1].dofs,
                "error_nm": abs(retry.wavelength_nm - exact),
                "computed_nm": retry.wavelength_nm,
            }
        else:
            followup = None
        last = result.history[-1]
        rows.append(
            {
                "followup": followup,
                "inner_um": a,
                "outer_um": b,
                "m": m,
                "index": index,
                "radial": radial,
                "reference_nm": exact,
                "computed_nm": result.wavelength_nm,
                "error_nm": abs(result.wavelength_nm - exact),
                "status": result.status,
                "converged": result.converged,
                "passes": len(result.history),
                "dofs": last.dofs,
                "residual": last.residual,
                "seconds": perf_counter() - start,
            }
        )
    return {
        "tolerance_nm": 0.01,
        "cases": len(rows),
        "accepted": sum(r["converged"] for r in rows),
        "false_acceptances": sum(bool(r["converged"] and r["error_nm"] > 0.01) for r in rows),
        "worst_nm": max(r["error_nm"] for r in rows),
        "rows": rows,
    }


if __name__ == "__main__":
    data = study()
    Path("results/physics-goals/rings.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print({k: v for k, v in data.items() if k != "rows"})
