"""Equivalence and allocation gates for TH02."""

import json
from pathlib import Path


def test_paired_constructions():
    rows = json.loads((Path(__file__).resolve().parents[1] / "results/refinement-cost/run.json").read_text())
    assert len(rows) == 24
    for n in (8, 12, 16):
        data = [row for row in rows if row["n"] == n]
        assert [r["planned"] for r in data] == [False, True, True, False] * 2
        assert len({r["digest"] for r in data}) == 1
        for row in data:
            assert 0 < row["seconds"] and row["residual"] < 1e-8
            assert row["elements"] <= 6 * n**3
            assert all(row[k] == 0 for k in ("invalid", "interior_free", "nonmanifold", "duplicates"))
            assert abs(row["gradient_error"] - data[0]["gradient_error"]) <= 1e-12
            if row["planned"]:
                assert row["constructions"] == row["rounds"]
                assert row["largest"] == row["elements"]
            else:
                assert row["constructions"] > row["rounds"]
