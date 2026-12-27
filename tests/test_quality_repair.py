"""Recheck the archived paired draws and exact error integration."""

import json
import numpy as np
import pytest
from pathlib import Path
from tools.quality_repair import continuum_rms


def test_continuum_error():
    x = np.array([[0, 1, 0, 0]], dtype=float)
    # A zero P1 solution has squared error x²(1-x)². Integrate
    # against the marginal density 3(1-x)² in a unit simplex.
    assert continuum_rms(np.zeros_like(x), x, np.ones(1)) ** 2 == pytest.approx(1 / 35)
    assert continuum_rms(np.full_like(x, 2), np.zeros_like(x), np.ones(1)) == pytest.approx(2)


def test_paired_repairs():
    root = Path(__file__).resolve().parents[1] / "results"
    base = {
        row["name"]: row
        for row in map(json.loads, (root / "external-step/fit.jsonl").read_text().splitlines())
        if row.get("minimum_ratio", 1) < 0.01
    }
    draws = list(map(json.loads, (root / "quality-repair/draws.jsonl").read_text().splitlines()))
    assert len(draws) == len(base) == 4
    assert {row["name"] for row in draws} == base.keys()
    for row in draws:
        original = base[row["name"]]
        assert row["sha256"] == original["sha256"]
        assert row["curvature"] == original["resolutions"][-1]
        assert row["spacing_m"] == original["spacing_m"]
        assert row["before"]["minimum"] == pytest.approx(original["minimum_ratio"])
        assert row["before"]["below"] > 0
        assert row["after"]["below"] == 0 and row["after"]["minimum"] >= 0.01
        assert 1 < len(row["retries"]) + 1 <= row["passes"] <= 4
        for retry in row["retries"]:
            assert retry["minimum"] < 0.01 and 0 < retry["fields"] <= min(retry["below"], 16)
        for stage in ("before", "after"):
            data = row[stage]
            assert data["volume_error"] <= 0.01 and data["face_error"] <= 0.02
            assert data["deviation_m"] <= row["spacing_m"] / 4
            assert data["free_nodes"] > 0 and data["tetrahedra"] <= 500000
            assert data["voltage_error_V"] < 1e-9 and data["power_error"] < 0.01
            assert 0 < data["quadratic_continuum_rms_V"] < 0.01
