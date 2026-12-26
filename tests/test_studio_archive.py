"""Audit the archived numbers without requiring a Studio installation."""

import csv
import json
import pytest
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1] / "results" / "studio-flagships"


@pytest.mark.parametrize("name", ["phase", "router", "taper", "particle", "flow", "strict-flow"])
def test_device_report(name):
    report = json.loads((ARCHIVE / f"{name}.json").read_text(encoding="utf-8"))
    levels = report["levels"]
    assert len(levels) >= 3
    changes = []
    for i, level in enumerate(levels[1:], 1):
        if name == "router":
            channels = report["channels"]
            change = max(abs(a - b) for a, b in zip(channels[i], channels[i - 1], strict=True))
        else:
            change = 100 * abs(level["value"] - levels[i - 1]["value"]) / abs(level["value"])
        assert level["change"] == pytest.approx(change)
        changes.append(change)
    checks = report["checks"]
    assert checks[-1]["error"] == pytest.approx(max(changes[-2:]))
    assert checks[-1]["limit"] == report["target"]
    for check in checks:
        assert check["passed"] == (0 <= check["error"] <= check["limit"])
    assert report["passed"] == all(c["passed"] for c in checks)
    if name == "strict-flow":
        assert report["target"] == 1
        assert [c["label"] for c in checks if not c["passed"]] == ["Last two grid changes"]
        return
    assert report["passed"]
    trials = json.loads((ARCHIVE / "trials.json").read_text(encoding="utf-8"))
    subset = [t for t in trials if t["study"] == name]
    assert [t["repeat"] for t in subset] == [1, 2, 3]
    for trial in subset:
        assert trial["passed"] and trial["seconds"] > 0
        assert trial["value"] == pytest.approx(levels[-1]["value"])
        assert len(trial["checks"]) == len(checks)
        assert all(c["passed"] and 0 <= c["error"] <= c["limit"] for c in trial["checks"])
    with (ARCHIVE / f"{name}.csv").open(encoding="utf-8") as file:
        rows = list(csv.reader(file))[1:]
    assert [float(row[2]) for row in rows] == pytest.approx([level["value"] for level in levels])


def test_capacity_trials():
    lines = (ARCHIVE / "million.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    for line in lines:
        trial = json.loads(line)
        assert trial["cells"] == 1022208 and trial["nodes"] == 180225
        assert all(trial[key] > 0 for key in ["mesh_s", "dc_amg_s", "heat_matrix_free_s", "peak_bytes"])
        assert trial["power_W"] == pytest.approx(0.5, rel=1e-6)
        assert trial["removed_W"] == pytest.approx(0.5, rel=1e-6)
        assert 0 <= trial["max_temperature_error_K"] < 1e-3


def test_solver_timing_breakdown():
    lines = (ARCHIVE / "profile.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    for line in lines:
        trial = json.loads(line)
        assert trial["transfer_s"] > 0
        for name in ("dc", "heat"):
            timing = trial[name]
            parts = [timing[key] for key in ("outside_callback_s", "callback_setup_s", "linear_solve_s")]
            assert min(parts) > 0
            assert sum(parts) == pytest.approx(timing["total_s"])
