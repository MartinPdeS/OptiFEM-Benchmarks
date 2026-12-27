"""Qualify assembled hybrid diffusion on devices explicitly exposed by OptiFEM."""

import argparse
import json
import numpy as np
import OptiFEM as fem
import os
from optifem_benchmarks.meshing import metadata
from pathlib import Path
from time import perf_counter_ns

LEVELS = (4, 8, 16)
PROFILES = {
    "float64": (1e-10, 1e-9, 1e-8, 1e-8),
    "mixed": (1e-10, 1e-9, 1e-8, 1e-8),
    "float32": (1e-4, 2e-4, 1e-4, 1e-3),
}


def prepare(n):
    from OptiFEM.hybrid import assemble_diffusion, mapped_mesh, solve_diffusion

    start = perf_counter_ns()
    axis = np.linspace(0, 1, n + 1)
    mesh = mapped_mesh(x=axis, y=axis, z=axis, transition=n // 2)
    matrix, load, volumes = assemble_diffusion(mesh=mesh, source=2)
    if not np.all(volumes > 0) or abs(volumes.sum() - 1) > 1e-10:
        raise ValueError("Invalid hybrid cell measures")
    free = np.setdiff1d(np.arange(len(mesh.points)), np.r_[mesh.start, mesh.end])
    coo = matrix.to_scipy()[free, :][:, free].tocoo()
    reduced = fem.SparseMatrix.from_coo(size=len(free), rows=coo.row, columns=coo.col, values=coo.data)
    setup = perf_counter_ns() - start
    reference = solve_diffusion(mesh=mesh, source=2, end=0, rtol=1e-12, backend="cpu", precision="float64")
    z = mesh.points[:, 2]
    grid = {
        "n": n,
        "nodes": len(z),
        "unknowns": len(free),
        "blocks": {b.kind: len(b.cells) for b in mesh.blocks},
        "min_measure_m3": float(min(volumes)),
        "volume_error_m3": float(abs(volumes.sum() - 1)),
        "setup_ns": setup,
    }
    return grid, (mesh, matrix, load, reduced, free, reference.values, z * (1 - z))


def measure(problem, backend, precision):
    mesh, matrix, load, reduced, free, reference, exact = problem
    rtol, *_ = PROFILES[precision]
    start = perf_counter_ns()
    solver = reduced.factorize(method="cg", preconditioner="jacobi", backend=backend, precision=precision, rtol=rtol)
    setup = perf_counter_ns() - start
    if solver.backend != backend or solver.precision != precision:
        raise RuntimeError("Backend or precision substitution detected")
    rhs = load[free]
    solver.solve(rhs=rhs)
    draws = []
    for _ in range(3):
        start = perf_counter_ns()
        solution = solver.solve(rhs=rhs)
        elapsed = perf_counter_ns() - start
        values = np.zeros(len(reference))
        values[free] = solution
        residual = matrix @ values - load
        heat = [float(-residual[ids].sum()) for ids in (mesh.start, mesh.end)]
        metrics = {
            "relative_residual": float(np.linalg.norm(residual[free]) / np.linalg.norm(rhs)),
            "temperature_error_K": float(max(abs(values - exact))),
            "difference_K": float(max(abs(values - reference))),
            "heat_error_W": max(abs(v - 1) for v in heat),
        }
        if not np.isfinite(list(metrics.values())).all() or not np.isfinite(heat).all():
            raise ValueError("Nonfinite field diagnostics")
        draws.append({"solve_ns": elapsed, "iterations": int(solver.iterations[0]), "heat_W": heat, **metrics})
    return {"backend": solver.backend, "precision": solver.precision, "solver_setup_ns": setup, "draws": draws}


def checks(rows, precision):
    if [r["n"] for r in rows] != list(LEVELS) or any(len(r["draws"]) != 3 for r in rows):
        raise ValueError("Missing hybrid grid or draw")
    _, residual, field, heat = PROFILES[precision]
    draws = [d for row in rows for d in row["draws"]]
    errors = [max(d["temperature_error_K"] for d in row["draws"]) for row in rows]
    return {
        "residual": all(d["relative_residual"] <= residual for d in draws),
        "field": all(d["difference_K"] <= field for d in draws),
        "heat": all(d["heat_error_W"] <= heat for d in draws),
        "convergence": errors[0] > errors[1] > errors[2] and errors[2] <= 1e-3,
    }


def qualify():
    available = fem.available_backends()
    report = {
        "protocol": "HB01",
        "environment": metadata(os.getenv("CXX", "g++")),
        "available": list(available),
        "grids": [],
        "profiles": {},
    }
    profiles = report["profiles"]
    for backend in ("cpu", "cuda", "metal"):
        for precision in PROFILES:
            key = f"{backend}-{precision}"
            if backend == "metal" and precision == "float64":
                profiles[key] = {"status": "unsupported"}
            elif backend not in available:
                profiles[key] = {"status": "unavailable"}
            else:
                profiles[key] = {"status": "pending", "rows": []}
    for n in LEVELS:
        grid, problem = prepare(n)
        report["grids"].append(grid)
        for key, profile in profiles.items():
            if profile["status"] != "pending":
                continue
            backend, precision = key.split("-")
            try:
                profile["rows"].append({"n": n, **measure(problem, backend, precision)})
            except (RuntimeError, ValueError, ImportError, OSError) as exc:
                profile.update(status="failed", failed_level=n, error=f"{type(exc).__name__}: {exc}")
    for key, profile in profiles.items():
        if profile["status"] == "pending":
            profile["checks"] = checks(profile["rows"], key.split("-")[1])
            profile["status"] = "passed" if all(profile["checks"].values()) else "failed"
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("build/hybrid-backends.json"))
    parser.add_argument(
        "--require-gpu", action="store_true", help="Return 2 if neither CUDA nor Metal can be measured."
    )
    args = parser.parse_args()
    output = args.output
    report = qualify()
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    statuses = {key: v["status"] for key, v in report["profiles"].items()}
    print(statuses)
    if "failed" in statuses.values():
        raise SystemExit(1)
    if args.require_gpu and not {"cuda", "metal"}.intersection(report["available"]):
        raise SystemExit(2)
