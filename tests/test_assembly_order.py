"""Verify retained reference values without a CAD dependency."""

import json
import pytest
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parents[1] / "results/assembly-order/draws.json").read_text())


def test_foil():
    initial, repaired = DATA["foil"]
    assert initial["minimum"] < 0.015 <= repaired["minimum"]
    assert repaired["passes"] > 1
    for row in (initial, repaired):
        assert row["area_m2"] == pytest.approx(1e-6, abs=1e-15)
        assert row["power_W"] == pytest.approx(1 / 101, rel=1e-8)
        assert row["error_V"] < 1e-9


def test_partial_contact():
    errors = [row["area_error"] for row in DATA["post"]]
    assert errors[0] > errors[1] > errors[2] > 0 and errors[2] < 0.01


def test_quadratic_comparison():
    rows = DATA["order"]
    assert len(rows) == 6
    for i, n in enumerate([4, 8, 12]):
        low, high = rows[2 * i : 2 * i + 2]
        assert low["n"] == high["n"] == n
        assert high["error_K"] < 1e-10 < low["error_K"]
        assert high["conductance_error"] < low["conductance_error"]
        for row in (low, high):
            assert row["out_W"] == pytest.approx([1.0, 1.0], abs=1e-10)
    assert rows[-1]["conductance_error"] < 1e-4
