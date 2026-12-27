"""Verify all archived TH01 mesh budgets, solves and error trends."""

import json
from pathlib import Path


def test_thermal_archive():
    rows = json.loads((Path(__file__).resolve().parents[1] / "results/thermal-adapt/study.json").read_text())
    assert len(rows) == 9
    for i, n in enumerate((8, 12, 16)):
        group = rows[3 * i : 3 * i + 3]
        assert [r["mode"] for r in group] == ["uniform", "adaptive", "optimized"]
        for r in group:
            assert r["n"] == n and 0.98 * 6 * n**3 <= r["elements"] <= 6 * n**3
            assert all(r[k] == 0 for k in ("invalid", "degenerate", "duplicates", "nonmanifold", "interior_free"))
            assert r["quality"][0] > 0 and abs(r["measure_error"]) < 1e-10
            assert 0 <= r["residual"] < 1e-8 and r["seconds"] > 0
            assert 0 < r["gradient_error"] < 1
        assert group[1]["gradient_error"] < group[0]["gradient_error"]
        assert group[2]["gradient_error"] < group[0]["gradient_error"]
    for i in range(3):
        a, b, c = rows[i::3]
        assert a["gradient_error"] > b["gradient_error"] > c["gradient_error"]
