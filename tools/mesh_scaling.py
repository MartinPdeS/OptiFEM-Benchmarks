"""Reproduce the tetrahedral metric adaptation comparison on two model.py files."""

import argparse
import hashlib
import importlib.util
import itertools
import json
import numpy as np
import os
import resource
import subprocess
import sys
import time
from pathlib import Path


def cube(n):
    points = np.indices((n + 1,) * 3).reshape(3, -1).T / n
    offsets = np.array([(n + 1) ** 2, n + 1, 1])
    origin = np.indices((n,) * 3).reshape(3, -1).T @ offsets
    parts = []
    for perm in itertools.permutations(offsets):
        cells = origin[:, None] + np.cumsum([0, *perm])[None, :]
        p = points[cells[0]]
        if np.linalg.det(p[1:] - p[0]) < 0:
            cells[:, [1, 2]] = cells[:, [2, 1]]
        parts.append(cells)
    return points, np.vstack(parts)


def draw(path, n):
    spec = importlib.util.spec_from_file_location("mesh_model", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    points, cells = cube(n)
    labels = (points[cells[:, 0], 0] >= 0.5).astype(np.int32)
    mesh = module.TetrahedralMesh(points=points, cells=cells, labels=labels, names=("a", "b"))
    direction = np.array([1.0, -1.0, 0.0]) / np.sqrt(2)
    metric = np.broadcast_to(
        n * n * (np.eye(3) * 0.36 + 1.6 * np.outer(direction, direction)), (len(cells), 3, 3)
    ).copy()
    metric[labels == 1] = np.eye(3) * n * n * 0.25
    start = time.perf_counter()
    fine, parent = mesh.adapt(metric=metric, max_cells=10 * len(cells), rounds=3)
    seconds = time.perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    digest = hashlib.sha256()
    for a in (fine.points, fine.cells, fine.labels, parent):
        digest.update(a)
    volume = np.zeros(2)
    for start in range(0, len(parent), 16384):
        sl = slice(start, start + 16384)
        p = fine.points[fine.cells[sl]]
        v = np.linalg.det(p[:, 1:] - p[:, :1]) / 6
        if not np.all(v > 0):
            raise ValueError("Invalid signed volume")
        volume += np.bincount(fine.labels[sl], weights=v, minlength=2)
    if not np.allclose(volume, 0.5, atol=1e-10, rtol=0) or not np.array_equal(fine.labels, labels[parent]):
        raise ValueError("Invalid material transfer")
    return {
        "n": n,
        "input": len(cells),
        "output": len(parent),
        "seconds": seconds,
        "peak_bytes": peak,
        "digest": digest.hexdigest(),
        "model": hashlib.sha256(path.read_bytes()).hexdigest(),
        "volumes": volume.tolist(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path, nargs="+")
    parser.add_argument("--worker", type=int)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(draw(args.models[0], args.worker), allow_nan=False))
    else:
        for n in (16, 32, 48):
            digests = set()
            for rep in range(3):
                for i in list(range(len(args.models)))[:: 1 if rep % 2 == 0 else -1]:
                    cmd = [sys.executable, __file__, str(args.models[i]), "--worker", str(n)]
                    result = json.loads(
                        subprocess.check_output(
                            cmd, env=dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
                        )
                    )
                    digests.add(result["digest"])
                    print(json.dumps(result | {"arm": i, "repeat": rep}), flush=True)
            if len(digests) != 1:
                raise ValueError("Mesh or parent mismatch")
