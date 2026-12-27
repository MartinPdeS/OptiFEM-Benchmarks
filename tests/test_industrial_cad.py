"""Audit IC01 archives without requiring external geometry or installed Gmsh."""

import json
import pytest
from collections import Counter
from pathlib import Path
from tools.industrial_cad import BONDS, CONTROLS, bonds, isolated


def archive(name):
    directory = Path(__file__).resolve().parents[1] / "results" / "industrial-cad"
    return json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))["rows"]


def test_frozen_corpus():
    rows = archive("run")
    assert len({r["name"] for r in rows}) == len(rows) == 41
    assert {Path(r["name"]).stem for r in rows if r["category"] == "control"} == CONTROLS
    assert Counter(r["stage"] for r in rows if r["category"] == "component") == {
        "import_rejected": 11,
        "timeout": 7,
        "fit_rejected": 3,
        "mesh_rejected": 3,
        "passed": 7,
    }
    for r in rows:
        assert len(bytes.fromhex(r["sha256"])) == 32
        if r["stage"] == "timeout":
            assert r["stopped_at"] == "mesh"
        if r["stage"] == "fit_rejected":
            assert r["area_error"] > 0.02 or r["volume_error"] > 0.01 or r["deviation_m"] > r["spacing_m"] / 4


@pytest.mark.parametrize("name", ["run", "bonds", "extended"])
def test_acceptance(name):
    base = {r["sha256"]: r for r in archive("run")}
    for row in archive(name):
        original = base[row["sha256"]]
        assert original["name"] == row["name"]
        if name == "bonds":
            assert original["stage"] == "mesh_rejected"
            digest, links = BONDS[row["name"]]
            assert digest == row["sha256"]
            assert set(row["contact_areas_m2"]) == {" / ".join(pair) for pair in links}
            assert min(row["contact_areas_m2"].values()) > 0
        if name == "extended":
            assert original["stage"] == "timeout" and original["solids"] == 1
        if row["stage"] == "passed":
            assert 0 < row["cells"] <= 500000
            assert row["free"] > 0 and row["minimum_ratio"] > 0
            assert row["volume_error"] <= 0.01 and row["area_error"] <= 0.02
            assert row["deviation_m"] <= row["spacing_m"] / 4
            assert row["power_error"] == pytest.approx(abs(row["power_W"] / row["reference_W"] - 1))
            assert row["power_error"] <= 0.01
            assert max(row["imbalance"], row["error_V"]) <= 1e-8


def test_contact_replay_rejects_changed_input(tmp_path):
    changed = tmp_path / next(iter(BONDS))
    changed.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Source changed"):
        bonds(changed)


def test_empty_exchange_rejected(tmp_path):
    pytest.importorskip("OptiFEM.cad_import")
    path = tmp_path / "empty.step"
    path.touch()
    row = isolated(("local", path, "local"), 20)
    assert row["stage"] == "import_rejected"
    assert "nonempty" in row["error"]
