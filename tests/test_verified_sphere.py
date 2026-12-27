"""Cross-check the archived manufactured inclusion study independently."""

import json
import math
from pathlib import Path


def test_material_contrast_archive():
    path = Path(__file__).resolve().parents[1] / "results" / "verified-sphere" / "study.json"
    runs = json.loads(path.read_text(encoding="utf-8"))
    assert [row["n"] for row in runs] == [4, 6, 8, 12]
    for row in runs:
        first, last = row["before"], row["after"]
        steps = row["history"]
        assert steps[0]["cells"] == first["elements"]
        assert steps[-1]["cells"] == last["elements"] <= 350000
        assert steps[-1]["regions"][0]["max_deviation"] <= 0.0003
        assert abs(last["volume_m3"] / (4 * math.pi * 0.24**3 / 3) - 1) <= 0.001
        assert all(last[k] == 0 for k in ("invalid", "duplicates", "nonmanifold", "interior_free"))
        for output in (first, last):
            assert math.isclose(output["relative_gradient_error"], abs(output["gradient_K_per_m"] * 7 / 3 - 1))
            assert 0 <= output["residual"] <= 1e-8
        assert last["relative_gradient_error"] < first["relative_gradient_error"]
        assert len(row["checks"]) == 5 and all(row["checks"].values())
    assert runs[-1]["after"]["relative_gradient_error"] < 0.01


def test_budget_comparison():
    directory = Path(__file__).resolve().parents[1] / "results" / "verified-sphere"
    rows = json.loads((directory / "budget.json").read_text(encoding="utf-8"))
    assert [row["fitted"] for row in rows] == [False, True, False]
    low, fitted, high = (row["result"] for row in rows)
    assert fitted == json.loads((directory / "study.json").read_text(encoding="utf-8"))[-1]["after"]
    for key in ("nodes", "elements"):
        assert 0.94 * fitted[key] < low[key] < fitted[key] < high[key] < 1.06 * fitted[key]
    for row in rows:
        result = row["result"]
        assert len(row["generation_s"]) == 3 and all(0 < t < math.inf for t in row["generation_s"])
        assert 0 <= result["residual"] <= 1e-8
        assert all(result[k] == 0 for k in ("invalid", "duplicates", "nonmanifold", "interior_free"))
        assert math.isclose(result["relative_gradient_error"], abs(result["gradient_K_per_m"] * 7 / 3 - 1))
        if not row["fitted"]:
            assert result["relative_volume_error"] > 0.001
            assert result["relative_gradient_error"] < fitted["relative_gradient_error"]
