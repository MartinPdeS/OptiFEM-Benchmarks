"""Numerical cross-checks for the M01–M03 study."""

import numpy as np
import pytest
from optifem_benchmarks.meshing import LEVELS, audit, checks, sample


@pytest.mark.parametrize("dim", [2, 3])
def test_regular_simplex_and_inversion(dim):
    points = np.array([[0, 0, 0], [1, 0, 0], [0.5, np.sqrt(3) / 2, 0], [0.5, np.sqrt(3) / 6, np.sqrt(2 / 3)]])[
        : dim + 1, :dim
    ]
    cells = np.arange(dim + 1)[None, :]
    regular = audit(points, cells, np.zeros(1))
    assert regular["quality"] == pytest.approx([1] * 4)
    assert regular["invalid"] == 0
    assert regular["interior_free"] > 0
    cells[:, [0, 1]] = cells[:, [1, 0]]
    assert audit(points, cells, np.zeros(1))["invalid"] == 1
    repeated = audit(points, np.repeat(cells, 3, axis=0), np.zeros(3))
    assert repeated["duplicates"] == 2
    assert repeated["nonmanifold"] == dim + 1


@pytest.mark.parametrize("case", LEVELS)
def test_mesh_sample(case):
    result, times = sample(case, LEVELS[case][0])
    assert result["measure_error"] < 1e-10
    assert result["degenerate"] == result["duplicates"] == result["nonmanifold"] == result["interior_free"] == 0
    assert result["material_drift"] <= 1e-10
    assert 0 < result["relative_rms"] < 1
    assert result["quality"] == sorted(result["quality"])
    assert all(value >= 0 for value in times.values())
    if case == "M03":
        assert 0 < result["volume_m3"] < 1
        assert result["centroid_error_m"] > 0


def test_protocol_rejects_bad_sequences():
    with pytest.raises(ValueError, match="ordered"):
        checks([{"case": "M01", "n": 8}])
    rows = [
        {
            "case": "M03",
            "n": n,
            "invalid": 0,
            "duplicates": 0,
            "nonmanifold": 0,
            "interior_free": 0,
            "measure_error": 0,
            "material_drift": 0,
            "repeatable": True,
            "relative_rms": 0.1 / n,
            "relative_volume_error": 0,
            "centroid_error_m": 0,
        }
        for n in LEVELS["M03"]
    ]
    assert all(checks(rows).values())
    rows[0]["invalid"] = 1
    rows[-1]["relative_rms"] = 1
    rows[-1]["centroid_error_m"] = None
    assert {key for key, ok in checks(rows).items() if not ok} == {"orientation", "solution", "sampled_radius"}
