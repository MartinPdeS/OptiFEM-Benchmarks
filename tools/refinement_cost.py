"""One isolated process per TH02 measurement, two matching engine installations."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


def sample(n, planned):
    from tools import thermal_adapt as th

    original = th.fem.FunctionSpace.refine
    audit = th.audit
    calls = []
    digest = hashlib.sha256()
    if hasattr(th.grid(2)._space, "refinement_prefix") != planned:
        raise RuntimeError("The engine build does not match the requested arm")

    def refine(self, *, marked):
        child = original(self, marked=marked)
        calls.append(len(child.cells))
        return child

    def observed(points, cells, labels):
        digest.update(points.tobytes())
        digest.update(cells.tobytes())
        return audit(points, cells, labels)

    th.fem.FunctionSpace.refine = refine
    th.audit = observed
    try:
        row = th.run(n, "adaptive")
        return dict(row, planned=planned, constructions=len(calls), largest=max(calls), digest=digest.hexdigest())
    finally:
        th.fem.FunctionSpace.refine = original
        th.audit = audit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--draw", type=int)
    parser.add_argument("--planned", action="store_true")
    args = parser.parse_args()
    if args.draw:
        print(json.dumps(sample(args.draw, args.planned), allow_nan=False))
        return
    if not (args.baseline and args.candidate):
        parser.error("Pass both engine checkout roots, each with a compiled extension")
    rows = []
    for i in range(4):
        for n in (8, 12, 16):
            for planned in (bool(i % 2), not bool(i % 2)):
                cmd = [sys.executable, "-m", "tools.refinement_cost", "--draw", str(n)]
                if planned:
                    cmd.append("--planned")
                path = args.candidate if planned else args.baseline
                env = dict(os.environ, PYTHONPATH=str(path.resolve()), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
                rows.append(json.loads(subprocess.check_output(cmd, env=env)))
    print(json.dumps(rows, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
