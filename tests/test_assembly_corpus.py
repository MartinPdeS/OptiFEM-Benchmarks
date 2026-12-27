"""Audit IC03 without fetching third-party STEP geometry."""

import json
import pytest
from tools.assembly_corpus import ARCHIVE, eligibility, entries


def test_independent_gate():
    reference = {"valid": True, "faces": 10, "volumes_m3": [1.0, 3.0]}
    data = {"faces": 10, "volumes_m3": [1.000001, 3.0]}
    assert eligibility({"reference": reference, "engine": data}) == "eligible"
    assert eligibility({"reference": {"exception": "timeout"}, "engine": data}) == "reference_unverified"
    for change, expected in [
        ({"exception": "ValueError"}, "import_unverified"),
        (data | {"faces": 11}, "topology_mismatch"),
        (data | {"volumes_m3": [4.0]}, "topology_mismatch"),
        (data | {"volumes_m3": [1.1, 2.9]}, "volume_mismatch"),
    ]:
        assert eligibility({"reference": reference, "engine": change}) == expected


def test_digest_check(tmp_path):
    entry = json.loads((ARCHIVE / "manifest.json").read_text())[0]
    (tmp_path / entry["name"]).write_text("different STEP")
    with pytest.raises(ValueError, match="Content changed"):
        next(entries(tmp_path))


def test_external_archive():
    manifest = json.loads((ARCHIVE / "manifest.json").read_text())
    rows = [json.loads(line) for line in (ARCHIVE / "checks.jsonl").read_text().splitlines()]
    assert len({r["sha256"] for r in rows}) == len(rows) == len(manifest) == 19
    for row, entry in zip(rows, manifest):
        assert {k: row[k] for k in entry} == entry
        mesh = row["mesh"]
        if eligibility(row) != "eligible":
            assert mesh == {"stage": eligibility(row)}
            continue
        assert mesh["category"] == ("assembly" if len(row["engine"]["volumes_m3"]) > 1 else "single")
        if mesh["stage"] == "passed":
            assert mesh["cells"] > 0 and mesh["free"] > 0
            assert mesh["volume_error"] <= 0.01 and mesh["area_error"] <= 0.02
            assert mesh["deviation_m"] <= mesh["spacing_m"] / 4
            assert mesh["error_V"] <= 1e-8 and mesh["imbalance"] <= 1e-8 and mesh["power_error"] <= 0.01


def test_hypothetical_bonded_door():
    rows = [json.loads(line) for line in (ARCHIVE / "bonded.jsonl").read_text().splitlines()]
    assert len(rows) == 2
    assert rows[0]["bonded"]["exception"] == "timeout"
    refined = json.loads((ARCHIVE / "refined.jsonl").read_text())
    assert rows[1]["sha256"] == refined["sha256"]
    coarse, fine = rows[1]["bonded"], refined["refine"]
    for result in (coarse, fine):
        faces = {"/".join(p["parts"]): p["area_m2"] for p in result["contacts"] if p["kind"] == "face"}
        assert len(faces) == 3
        assert result["mesh_areas_m2"] == pytest.approx(faces, rel=1e-8, abs=0)
        gaps = sorted(p["distance_m"] for p in result["contacts"] if p["kind"] == "clearance")
        assert gaps == pytest.approx([0.004, 0.007, 0.014])
        assert result["stage"] == "passed" and result["free"] > 0
        assert result["error_V"] <= 1e-8 and result["imbalance"] <= 1e-8 and result["power_error"] <= 0.01
    assert fine["spacing_m"] == pytest.approx(coarse["spacing_m"] / 5)
    assert fine["free"] > coarse["free"] and fine["cells"] > coarse["cells"]
