"""Reproducible linear-simplex studies. See results/meshing-v1 for the protocol."""

import argparse
import json
import math
import numpy as np
import OptiFEM as fem
import os
import platform
import subprocess
import sys
from itertools import combinations
from pathlib import Path
from time import perf_counter

LEVELS = {"M01": (8, 16, 32, 64), "M02": (4, 6, 8, 12), "M03": (4, 6, 8, 12)}
CENTER = (0.46, 0.53, 0.52)
RADIUS = 0.24


def measures(points, cells):
    vertices = points[cells]
    return np.linalg.det(vertices[:, 1:] - vertices[:, :1]) / math.factorial(points.shape[1])


def audit(points, cells, labels, sphere=False):
    """Check unit domains without consulting the engine's measure or topology helpers."""
    dim = points.shape[1]
    signed = measures(points, cells)
    sizes = abs(signed)
    edges = sum(
        np.sum((points[cells[:, i]] - points[cells[:, j]]) ** 2, axis=1) for i, j in combinations(range(dim + 1), 2)
    )
    ratio = (4 * math.sqrt(3) * sizes if dim == 2 else 12 * (3 * sizes) ** (2 / 3)) / edges
    faces = np.vstack([np.delete(cells, i, axis=1) for i in range(dim + 1)])
    faces.sort(axis=1)
    unique, index, counts = np.unique(faces, axis=0, return_inverse=True, return_counts=True)
    exterior = points[unique[counts == 1]]
    on_wall = ((exterior == 0).all(axis=1) | (exterior == 1).all(axis=1)).any(axis=1)
    result = {
        "nodes": len(points),
        "elements": len(cells),
        "invalid": int((signed <= 0).sum()),
        "degenerate": int((signed == 0).sum()),
        "duplicates": len(cells) - len(np.unique(np.sort(cells, axis=1), axis=0)),
        "nonmanifold": int((counts > 2).sum()),
        "interior_free": int((~on_wall).sum()),
        "measure_error": float(abs(sizes.sum() - 1)),
        "quality": np.percentile(ratio, [0, 1, 5, 50]).tolist(),
    }
    if sphere:
        owners = np.bincount(index.ravel(), weights=np.tile(labels, dim + 1))
        interface = unique[(counts == 2) & (owners == 1)]
        centers = points[interface].mean(axis=1)
        deviation = abs(np.linalg.norm(centers - CENTER, axis=1) - RADIUS)
        volume = sizes[labels == 1].sum()
        result.update(
            volume_m3=float(volume),
            relative_volume_error=float(abs(volume / (4 * math.pi * RADIUS**3 / 3) - 1)),
            centroid_error_m=float(deviation.max()) if len(interface) else None,
        )
    return result


def material_measures(mesh):
    return np.bincount(
        mesh.cell_labels, weights=abs(measures(mesh.points, mesh.cells)), minlength=len(mesh.region_names)
    )


def sample(case, n):
    """Measure separate API calls on a common original mesh."""
    timings = {}
    start = perf_counter()
    if case == "M01":
        size = (1, 1)
        shape = (n, n)
    else:
        model = fem.Sample(size=(1, 1, 1))
        if case == "M03":
            model.add_sphere(name="insert", center=CENTER, radius=RADIUS)
    timings["geometry"] = perf_counter() - start
    start = perf_counter()
    mesh = fem.rectangle_mesh(size=size, shape=shape) if case == "M01" else model.mesh(resolution=1 / n)
    timings["mesh"] = perf_counter() - start
    start = perf_counter()
    result = audit(mesh.points, mesh.cells, mesh.cell_labels, sphere=case == "M03")
    timings["audit"] = perf_counter() - start

    original = material_measures(mesh)
    marked = mesh.points[mesh.cells, 0].mean(axis=1) < 0.25
    start = perf_counter()
    refined = mesh.refine(marked=marked)
    timings["refine"] = perf_counter() - start
    start = perf_counter()
    optimized = mesh.optimized(passes=1)
    timings["optimize"] = perf_counter() - start
    result["material_drift"] = max(
        float(abs(material_measures(other) - original).max()) for other in (refined, optimized)
    )

    exact = np.cos(math.pi * mesh.points[:, 0])
    start = perf_counter()
    mass = mesh.mass()
    system = mesh.stiffness() + mass
    rhs = mass @ ((1 + math.pi**2) * exact)
    timings["assembly"] = perf_counter() - start
    start = perf_counter()
    field = system.solve(rhs=rhs)
    timings["solve"] = perf_counter() - start
    result["rms_K"] = float(np.sqrt(np.mean((field - exact) ** 2)))
    result["relative_rms"] = float(np.linalg.norm(field - exact) / np.linalg.norm(exact))
    return result, timings


def worker(case, n, repeats):
    draws = [sample(case, n) for _ in range(repeats)]
    peak = None
    if sys.platform in ("linux", "darwin"):
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1024 if sys.platform == "linux" else 1)
    return {
        "case": case,
        "n": n,
        "peak_bytes": peak,
        "repeatable": all(item[0] == draws[0][0] for item in draws),
        **draws[0][0],
        "seconds": [item[1] for item in draws],
    }


def checks(rows):
    """Apply the published study gates to one complete refinement sequence."""
    case = rows[0]["case"]
    if tuple(row["n"] for row in rows) != LEVELS[case] or any(row["case"] != case for row in rows):
        raise ValueError(f"Expected ordered {case} levels {LEVELS[case]}")
    fine = rows[-1]
    result = {
        "orientation": all(row["invalid"] == 0 for row in rows),
        "incidence": all(row["duplicates"] == row["nonmanifold"] == row["interior_free"] == 0 for row in rows),
        "measure": max(row["measure_error"] for row in rows) <= 1e-10,
        "transfer": max(row["material_drift"] for row in rows) <= 1e-10,
        "repeatability": all(row["repeatable"] for row in rows),
        "solution": fine["relative_rms"] <= 0.03 and fine["relative_rms"] < rows[0]["relative_rms"],
    }
    if case == "M03":
        result["sphere_volume"] = fine["relative_volume_error"] <= 0.05
        result["sampled_radius"] = fine["centroid_error_m"] is not None and fine["centroid_error_m"] <= 0.012
    return result


def metadata(compiler):
    def describe(command):
        try:
            return subprocess.check_output(command, stderr=subprocess.DEVNULL, text=True).splitlines()[0]
        except (OSError, subprocess.CalledProcessError, IndexError):
            return None

    engine = Path(fem.__file__).resolve().parent.parent
    cpu = platform.processor()
    if sys.platform == "linux" and Path("/proc/cpuinfo").exists():
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.partition(":")[2].strip()
                break
    return {
        "os": platform.platform(),
        "cpu": cpu,
        "logical_cpus": os.cpu_count(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "engine_version": fem.__version__,
        "engine_commit": describe(["git", "-C", str(engine), "rev-parse", "HEAD"])
        if (engine / ".git").exists()
        else None,
        "benchmarks_commit": describe(["git", "rev-parse", "HEAD"]),
        "compiler": describe([compiler, "--version"]) if compiler else None,
    }


def run(output, compiler=None, repeats=3):
    """Run each level in isolation and archive all timings, in seconds."""
    if repeats < 2:
        raise ValueError("At least two repeats required")
    report = {"protocol": 1, "environment": metadata(compiler), "rows": [], "checks": {}}
    for case, levels in LEVELS.items():
        rows = []
        for n in levels:
            worker_cmd = [sys.executable, "-m", "optifem_benchmarks.meshing", "--worker", case, str(n), str(repeats)]
            env = dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
            row = json.loads(subprocess.check_output(worker_cmd, env=env))
            rows.append(row)
        report["rows"].extend(rows)
        report["checks"][case] = checks(rows)
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report["checks"], indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=3, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path, default=Path("build/meshing.json"))
    parser.add_argument("--compiler", help="C++ compiler executable used to build the engine")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.worker:
        case, n, repeats = args.worker
        print(json.dumps(worker(case, int(n), int(repeats)), allow_nan=False))
    else:
        run(args.output, args.compiler, args.repeats)
