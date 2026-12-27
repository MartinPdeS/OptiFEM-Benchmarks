"""Audit IC02 profile outcomes and guard separation of trials."""

import pytest
from pathlib import Path
from tools.cad_audit import validate_pass
from tools.profile_audit import RESULTS, summary, verify
from tools.profile_tail import tail_rows
from tools.profile_trials import followup, low_quality, read_rows, remaining


def test_audited_cohorts():
    report = summary()
    assert report["ever_passed_with_floor"] == report["ever_passed"] == 980
    assert len(report["trials"]["remaining"]) == 9
    assert report["previous"] == 929
    assert report["primary"] == 855
    assert report["eligible"] == 989
    assert report["trials"]["cohort"] == 60
    assert report["trials"]["passes"] == 50
    assert report["quality"]["cohort"] == 47
    assert report["quality"]["passes"] == 44
    assert report["quality"]["extra"] == 3
    assert report["quality"]["remaining"] == []
    assert report["quality"]["original_cells"] == 924200
    assert report["quality"]["final_cells"] == 1269534


def test_integrity():
    rows = low_quality()
    first = read_rows(RESULTS / "quality.jsonl")
    next_cases = read_rows(RESULTS / "quality-follow.jsonl")
    with pytest.raises(ValueError, match="Incomplete"):
        verify(rows, first, next_cases[:-1], quality=True)
    with pytest.raises(ValueError, match="quality floor"):
        verify(rows, [first[0] | {"minimum_ratio": 1e-4}, *first[1:]], next_cases, quality=True)
    with pytest.raises(ValueError, match="source order"):
        followup(remaining(), RESULTS / "quality.jsonl")


def test_secondary_quality():
    cohort = tail_rows()
    trials = read_rows(RESULTS / "tail.jsonl")
    follow = read_rows(RESULTS / "tail-follow.jsonl")
    assert len(trials) == 5
    assert [r["sha256"] for r in trials] == [r["sha256"] for r, _ in cohort]
    assert [r["sha256"] for r in follow] == [r["sha256"] for r in trials if r["stage"] == "rejected"]
    for row in trials + follow:
        if row["stage"] == "passed":
            validate_pass(row)
            assert row["before_ratio"] < 0.01 <= row["minimum_ratio"]
            if "collapsed" in row:
                assert len(row["collapsed"]) == 2
                assert abs(row["cad_after_m3"] / row["cad_before_m3"] - 1) < 1e-8
    assert len({r["sha256"] for r in trials + follow if r["stage"] == "passed"}) == 5


def test_external():
    rows = read_rows(RESULTS / "external.jsonl")
    source = read_rows(Path("results/assembly-corpus/checks.jsonl"))
    assert [r["sha256"] for r in rows] == [r["sha256"] for r in source if r["mesh"]["stage"] == "fit_rejected"]
    for r in rows:
        validate_pass(r)
        assert r["stage"] == "passed" and r["area_history"][0] > 0.02 >= r["area_history"][-1]
