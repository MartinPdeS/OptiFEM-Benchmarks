"""Recheck archived measurements without imposing machine-specific speed limits."""

import json
import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"


@pytest.mark.parametrize("n,count", [(56, 1073760), (95, 5200372), (119, 10202351)])
def test_large_draws(n, count):
    draws = [
        json.loads((ROOT / "scale-large" / f"{build}-{n}-{i}.json").read_text())
        for build in ("old", "new")
        for i in range(1, 4)
    ]
    assert len({d["sha256"] for d in draws}) == 1
    for d in draws:
        assert d["n"] == n and d["cells"] == count and d["nonpositive"] == 0
        assert d["cube_error_m3"] < 1e-10 and d["sphere_error"] < 0.003
        assert d["mean_ratio_min_p1_p5_p50"][0] > 0
        assert d["generation_s"] > 0 and d["audit_s"] > 0
        assert d["rss_per_cell"] == pytest.approx(d["generation_peak_rss"] / count)


def test_hybrid_reference():
    rows = json.loads((ROOT / "hybrid" / "measurements.json").read_text())
    assert [r["n"] for r in rows] == [4, 8, 16]
    for r in rows:
        assert set(r["blocks"]) == {"hex", "prism", "pyramid", "tet"}
        assert r["heat_out_W"] == pytest.approx([1, 1], abs=1e-10)
    for key in ("relative_error", "temperature_max_error_K"):
        a, b, c = (row[key] for row in rows)
        assert 0 < c < b / 3 < a / 9
        assert c < 0.001
