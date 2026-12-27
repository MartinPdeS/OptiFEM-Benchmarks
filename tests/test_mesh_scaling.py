"""Reconcile fixed-metric draws and independently integrate the harmonic field."""

import json
import numpy as np
from itertools import product
from pathlib import Path
from tools.mesh_scaling import cube
from tools.tilted_field import exact, hessian

RESULTS = Path(__file__).parents[1] / "results" / "mesh-scaling"


def read(name):
    return [json.loads(line) for line in (RESULTS / name).read_text().splitlines()]


def test_pairs():
    data = read("measurements.jsonl")
    assert len(data) == 18
    assert len({r["model"] for r in data}) == 2
    for arm in (0, 1):
        assert len({r["model"] for r in data if r["arm"] == arm}) == 1
    for n in (16, 32, 48):
        rows = [r for r in data if r["n"] == n]
        assert {(r["arm"], r["repeat"]) for r in rows} == set(product(range(2), range(3)))
        assert len({r["digest"] for r in rows}) == 1
        for r in rows:
            assert r["input"] == 6 * n**3 < r["output"]
            assert r["seconds"] > 0 and r["peak_bytes"] > 0
            np.testing.assert_allclose(r["volumes"], [0.5, 0.5], atol=1e-10, rtol=0)
    x, c = cube(4)
    v = x[c]
    np.testing.assert_allclose(np.linalg.det(v[:, 1:] - v[:, :1]), 1 / 64)


def test_harmonic_reference():
    t, w = np.polynomial.legendre.leggauss(3)
    x = np.array(list(product((t + 1) / 2, repeat=3)))
    weights = np.prod(list(product(w / 2, repeat=3)), axis=1)
    np.testing.assert_allclose(np.trace(hessian(x, None), axis1=1, axis2=2), 0)
    grad = np.stack([(exact(x + e) - exact(x - e)) / 2e-5 for e in np.eye(3) * 1e-5], axis=1)
    np.testing.assert_allclose(weights @ np.sum(grad**2, axis=1), 3.1, rtol=1e-8)
    for kind in ("uniform", "metric"):
        rows = [r for r in read("field.jsonl") if r["kind"] == kind]
        assert len(rows) == 4
        for row in rows:
            assert row["free"] > 0 and row["minimum_ratio"] > 0
            np.testing.assert_allclose(row["relative_power_error"], abs(row["power_W"] / 3.1 - 1))
        assert np.all(np.diff([r["relative_power_error"] for r in rows]) < 0)
