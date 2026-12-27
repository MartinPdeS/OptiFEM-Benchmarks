"""Interleave warmed, single-thread generation calls in two isolated interpreters."""

import argparse
import csv
import json
import os
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter_ns, process_time_ns


def worker():
    import OptiFEM as fem
    from optifem_benchmarks.meshing import CENTER, LEVELS, RADIUS

    engine = Path(fem.__file__).resolve().parent.parent
    print(subprocess.check_output(["git", "-C", str(engine), "rev-parse", "HEAD"], text=True).strip(), flush=True)
    cube = fem.Sample(size=(1, 1, 1))
    sphere = fem.Sample(size=(1, 1, 1))
    sphere.add_sphere(name="insert", center=CENTER, radius=RADIUS)
    models = {"M02": cube, "M03": sphere}
    checks = {}
    for line in sys.stdin:
        case = line.strip()
        if case in ("triangle", "tetrahedron"):
            from OptiFEM.mesh_checks import validate_mesh

            if case not in checks:
                checks[case] = (
                    fem.rectangle_mesh(size=(1, 1), shape=(32, 32))
                    if case == "triangle"
                    else fem.box_mesh(size=(1, 1, 1), shape=(6, 6, 6))
                )
            mesh = checks[case]
        else:
            n = LEVELS[case][-1]
        start = perf_counter_ns()
        cpu = process_time_ns()
        if case in checks:
            report = validate_mesh(points=mesh.points, cells=mesh.cells, expected_measure=1, require_positive=True)
            if not report["intersections_checked"]:
                raise RuntimeError("Comparison requires global validation")
        else:
            mesh = (
                fem.rectangle_mesh(size=(1, 1), shape=(n, n)) if case == "M01" else models[case].mesh(resolution=1 / n)
            )
        cost = process_time_ns() - cpu
        wall = perf_counter_ns() - start
        print(json.dumps([len(mesh.points), len(mesh.cells), cost, wall]), flush=True)
        del mesh


def compare(paths, output, validation=False):
    with ExitStack() as stack:
        workers = []
        for path in paths:
            env = dict(
                os.environ,
                PYTHONPATH=str(path.resolve()),
                OPENBLAS_NUM_THREADS="1",
                MKL_NUM_THREADS="1",
                OMP_NUM_THREADS="1",
            )
            proc = stack.enter_context(
                subprocess.Popen(
                    [sys.executable, "-m", "tools.mesh_timing", "--worker"],
                    env=env,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    text=True,
                )
            )
            revision = proc.stdout.readline().strip()
            expected = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
            if revision != expected:
                raise RuntimeError(f"Worker loaded revision {revision}, expected {expected}")
            workers.append((proc, revision))
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["case", "round", "revision", "nodes", "elements", "cpu_ns", "wall_ns"])
        cases = ("triangle", "tetrahedron") if validation else ("M01", "M02", "M03")
        for case in cases:
            for draw in range(10):
                for proc, revision in workers[:: 1 if draw % 2 == 0 else -1]:
                    proc.stdin.write(case + "\n")
                    proc.stdin.flush()
                    values = json.loads(proc.stdout.readline())
                    if draw >= 2:
                        writer.writerow([case, draw - 1, revision, *values])
                        output.flush()
        for proc, _ in workers:
            proc.stdin.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validation", action="store_true", help="Time strict validation on fixed meshes instead of generation"
    )
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("engines", nargs="*", type=Path)
    args = parser.parse_args()
    if args.worker:
        worker()
    elif len(args.engines) == 2:
        compare(args.engines, sys.stdout, args.validation)
    else:
        parser.error("Provide the paths to two built engine checkouts")
