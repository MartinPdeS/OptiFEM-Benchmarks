"""Audit IC02 records with independent eligibility and deliberate tampering."""

import pytest
from pathlib import Path
from tools.cad_audit import audit, validate_pass
from tools.cad_recovery import next_grid
from tools.kicad_corpus import read_rows

D = Path(__file__).parents[1] / "results" / "cad-integration"
K = D.parent / "kicad-step"


def test_replay_audit():
    rows = read_rows(K / "imports.jsonl")
    current = read_rows(D / "preflight.jsonl")
    primary = read_rows(K / "analytic.jsonl")
    follow = [read_rows(D / name) for name in ("recovery.jsonl", "balanced.jsonl")]
    result = audit(rows, current, primary, follow)
    assert result["files"] == 1000
    assert result["eligible"] == result["import_matches"] == 989
    assert result["ineligible_accepted"] == 0
    assert result["minimum_passes_over_99_percent"] == 980
    assert result["pending"] == 0
    assert result["outcomes"]["passed"] == 855
    assert result["primary_quality_below_0_01"] == 47
    assert result["additional_distinct_passes"] == 74
    assert [len(batch) for batch in follow] == [28, 133]
    assert [sum(row["stage"] == "passed" for row in batch) for batch in follow] == [18, 71]
    assert sum(result["outcomes"].values()) == 989
    with pytest.raises(ValueError, match="Duplicate"):
        audit(rows, current, primary + primary[:1], follow)
    with pytest.raises(ValueError, match="replay"):
        audit(rows, current, primary, [follow[0] + follow[0][:1]])
    with pytest.raises(ValueError, match="denominator"):
        audit(rows, [current[0] | {"expected": not current[0]["expected"]}, *current[1:]], primary, follow)


@pytest.mark.parametrize(
    "key,bad",
    [
        ("minimum_ratio", 0),
        ("deviation_limit_m", 1.0),
        ("scale", 0),
        ("spacing_m", float("inf")),
        ("power_W", 0),
        ("error_V", 1e-4),
        ("area_error", 0.021),
        ("volume_error", float("nan")),
        ("power_error", 0.5),
        ("deviation_m", 1.0),
    ],
)
def test_bad_pass(key, bad):
    record = next(r["mesh"] for r in read_rows(K / "analytic.jsonl") if r["mesh"]["stage"] == "passed")
    with pytest.raises(ValueError):
        validate_pass(record | {key: bad})


def test_recovery_selection():
    case = {"stage": "fit_rejected", "volume_error": 0.04, "area_error": 0.005, "deviation_m": 0.0, "spacing_m": 1.0}
    assert next_grid({"mesh": case, "balanced": True}) == pytest.approx((24, 1 / 3.6))
    assert next_grid({"mesh": case}) == (56, 1.0)
    assert next_grid({"mesh": {"stage": "timeout"}, "balanced": True}) == (20, 1.0)


def test_led_preservation():
    import json

    case = json.loads((D / "led.json").read_text())
    first, last = case["rows"]
    for row in (first, last):
        validate_pass(row)
        assert row["stage"] == "passed"
    assert first["below_0_01"] == 2
    assert len(last["collapsed"]) == 2 and last["below_0_01"] == 0
    assert first["faces"] == last["faces"] == 16
    assert first["minimum_ratio"] < 1e-5 and last["minimum_ratio"] > 0.25
    assert abs(last["cad_after_m3"] / first["cad_before_m3"] - 1) < 1e-8


def test_pump_cover():
    import json

    for name in ("pump-cover.json", "pump-spline.json"):
        row = json.loads((D / name).read_text())
        assert row["curvature"] == [24, 30, 38]
        assert row["stage"] == "passed" and row["power_error"] < 0.01 and row["error_V"] < 1e-8
        assert row["imbalance"] < 1e-8 and row["minimum_ratio"] > 0.05
