"""Protect the external KiCad qualification denominators without downloading CAD."""

import json
import pytest
from pathlib import Path
from tools.kicad_corpus import agreement, check, eligible, read_rows, report, sample

ROOT = Path(__file__).resolve().parents[1] / "results" / "kicad-step"


def test_selection_and_tamper(tmp_path):
    for name, contents in [("a.step", "bb"), ("b.step", "a"), ("c.step", "bb"), ("d.txt", "a")]:
        (tmp_path / name).write_text(contents)
    rows = sample(tmp_path, 2)
    assert [r["path"] for r in rows] == ["b.step", "a.step"]
    with pytest.raises(ValueError, match="distinct"):
        sample(tmp_path, 3)
    path = tmp_path / "b.step"
    path.write_text("changed")
    with pytest.raises(ValueError, match="changed"):
        check((path, rows[0], "engine"))


def test_reject_mismatch():
    ref = {"valid": True, "volumes": [1.0, 2.0], "faces": 10, "maximum_overlap_m3": 0}
    engine = {"volumes": [1.0, 2.00001], "faces": 10}
    assert agreement({"reference": ref, "engine": engine})
    for change in (
        {"valid": False},
        {"maximum_overlap_m3": 1e-12},
        {"volumes": [1.0]},
        {"faces": 9},
        {"volumes": [1.0, 2.1]},
    ):
        assert not agreement({"reference": ref | change, "engine": engine})
    assert not agreement({"reference": ref, "engine": {"exception": "ValueError"}})


def test_archive_imports():
    rows = read_rows(ROOT / "imports.jsonl")
    assert len(rows) == len({r["sha256"] for r in rows}) == 1000
    assert len(eligible(rows)) == 989
    with pytest.raises(ValueError, match="Duplicate"):
        eligible([rows[0], rows[0]])
    invalid = [r for r in rows if not r["reference"]["valid"]]
    assert len(invalid) == 10
    assert all(r["reference"]["diagnostic"] == "Unorientable shape" and "volumes" in r["engine"] for r in invalid)
    (overlap,) = [r for r in rows if r["reference"]["maximum_overlap_m3"] > 0]
    assert "overlap" in overlap["engine"]["error"]
    with pytest.raises(ValueError, match="digest order"):
        report(rows, [overlap])


@pytest.mark.parametrize("filename", ["meshes.jsonl", "analytic.jsonl"])
def test_archive_attempts(filename):
    imports = read_rows(ROOT / "imports.jsonl")
    meshes = read_rows(ROOT / filename)
    summary = report(imports, meshes)
    assert summary["attempts"] == (128 if filename == "meshes.jsonl" else 989)
    if filename == "analytic.jsonl":
        assert summary["outcomes"] == {
            "passed": 855,
            "fit_rejected": 76,
            "timeout": 50,
            "worker_failure": 5,
            "no_interior": 2,
            "mesh_rejected": 1,
        }
        assert summary["passed"]["cells"] == 11535226
        assert summary["passed"]["models_below_minimum_ratio"]["0.01"] == 47
    assert summary["eligible_untested"] + sum(summary["outcomes"].values()) == 989
    for row in meshes:
        mesh = row["mesh"]
        assert mesh["sha256"] == row["sha256"]
        if mesh["stage"] != "passed":
            continue
        assert mesh["cells"] > 0 and mesh["free"] > 0 and mesh["minimum_ratio"] > 0
        assert mesh["volume_error"] <= 0.01 and mesh["area_error"] <= 0.02
        assert mesh["deviation_m"] <= mesh["spacing_m"] / 4
        assert mesh["power_error"] <= 0.01 and mesh["error_V"] <= 1e-8 and mesh["imbalance"] <= 1e-8


def test_matched_trim_recoveries():
    from tools.kicad_trim import recoveries

    original = read_rows(ROOT / "meshes.jsonl")
    revised = read_rows(ROOT / "analytic.jsonl")
    changed = recoveries(original, revised)
    assert len(original) == 128 and len(changed) == 2
    with pytest.raises(ValueError, match="Unpaired"):
        recoveries(original, revised[1:])
    trimmed = json.loads((ROOT / "trimmed.json").read_text())
    assert [r["sha256"] for r in trimmed] == [r["sha256"] for r in changed]
    for audit, row in zip(trimmed, changed):
        assert audit["faces"] == row["mesh"]["faces"]
        assert audit["points"] > 0 and audit["passed"]
        assert audit["trimmed_m"] <= audit["limit_m"] == row["mesh"]["spacing_m"] / 4
        assert audit["trimmed_m"] == pytest.approx(row["mesh"]["deviation_m"], rel=1e-8, abs=0)
