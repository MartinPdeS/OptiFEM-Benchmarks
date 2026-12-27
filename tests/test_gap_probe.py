"""Archived independent chord checks for CG02."""

import json
from pathlib import Path


def test_cad_probe_coverage():
    data = json.loads((Path(__file__).resolve().parents[1] / "results/cad-gap/probe.json").read_text())
    a, b = data["before"], data["after"]
    assert a["cells"] < b["cells"] <= 90000
    assert b["nonpositive"] == 0 and b["cube_error"] < 1e-10
    assert b["quality"][0] > 0.3
    assert len(data["steps"]) == 9
    assert {tuple(s["shift_nm"]) for s in data["steps"]} == {(i, j) for i in (-50, 0, 50) for j in (-50, 0, 50)}
    assert max(x["max_chord_nm"] for x in data["initial_lines"]) > 100 / 3
    for step, initial, final in zip(data["steps"], data["initial_lines"], data["final_lines"], strict=True):
        assert step["status"] == "satisfied"
        assert final["uncovered_nm"] < 1e-8
        assert abs(initial["gap_nm"] - final["gap_nm"]) < 1e-8
        assert final["max_chord_nm"] <= step["history_m"][-1] * 1e9 + 1e-8
        assert final["max_chord_nm"] <= 100 / 3
