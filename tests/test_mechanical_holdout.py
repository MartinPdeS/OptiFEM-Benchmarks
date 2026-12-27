"""Audit IC04 without external downloads, Gmsh or an installed FreeCAD."""

import hashlib
import json
import math
import numpy as np
import pytest
from collections import Counter
from tools.kicad_corpus import agreement
from tools.mechanical_holdout import independent, process
from tools.mechanical_sources import PROTOCOL, STUDY, select


def test_source_selection():
    category = "Mechanical Parts/Bearings"
    names = ["one.step", "two.STP", "exclude.step", "oversize.stp", "wrong.csv"]
    tree = [{"path": f"{category}/{name}", "size": 100} for name in names]
    tree[-2]["size"] = PROTOCOL["max_bytes"] + 1
    tree.append({"path": "other/one.step", "size": 1})
    selected = select(tree, category, {tree[2]["path"]})
    assert selected == select(list(reversed(tree)), category, {tree[2]["path"]})
    assert {r["path"] for r in selected} == {tree[0]["path"], tree[1]["path"]}


def test_tampering(tmp_path):
    (tmp_path / "a.step").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Unexpected"):
        process(("engine", tmp_path, {"path": "a.step", "sha256": hashlib.sha256(b"original").hexdigest()}))


def test_independent_signed_quality():
    points = np.array([[0, 0, 0], [1, 0, 0], [0.5, math.sqrt(3) / 2, 0], [0.5, math.sqrt(3) / 6, math.sqrt(2 / 3)]])
    volume = math.sqrt(2) / 12
    for scale in [1.0, 1e-4, 10.0]:
        metrics = independent(points * scale, np.array([[0, 1, 2, 3]]), volume * scale**3)
        assert metrics["minimum_ratio"] == pytest.approx(1.0)
        assert metrics["volume_error"] < 1e-14
    for order in [[0, 2, 1, 3], [0, 1, 2, 2]]:
        with pytest.raises(ValueError, match="Invalid signed"):
            independent(points, np.array([order]), volume)


def test_manifest_and_admission():
    rows = list(map(json.loads, (STUDY / "results.jsonl").read_text().splitlines()))
    manifest = json.loads((STUDY / "manifest.json").read_text())
    assert len(rows) == len({r["sha256"] for r in rows}) == 24
    assert [{k: r[k] for k in manifest[0]} for r in rows] == manifest
    assert Counter("/".join(r["path"].split("/")[:2]) for r in rows) == {c: 3 for c in PROTOCOL["categories"]}
    prior = json.loads((STUDY.parent / "assembly-corpus" / "manifest.json").read_text())
    assert {r["sha256"] for r in prior}.isdisjoint(r["sha256"] for r in rows)
    assert sum(agreement(r) for r in rows) == 21
    assert Counter(r["fit"].get("stage", r["fit"].get("exception")) for r in rows) == {
        "passed": 15,
        "timeout": 4,
        "not_admitted": 3,
        "mesh_rejected": 2,
    }
    passed = [r["fit"] for r in rows if r["fit"].get("stage") == "passed"]
    assert sum(f["history"][-1]["cells"] for f in passed) == 111628
    assert all(f["curvatures"] == [24] for f in passed)
    for row in rows:
        f = row["fit"]
        assert agreement(row) == (f.get("stage") != "not_admitted")
        if not agreement(row):
            assert row["reference"]["maximum_overlap_m3"] > 0
            assert "overlap" in row["engine"]["detail"]
        if f.get("stage") != "passed":
            continue
        assert f["spacing_m"] == row["engine"]["diagonal_m"] / 12
        assert f["limit_m"] == f["spacing_m"] / 4
        assert len(f["curvatures"]) == len(f["spacing_history_m"]) <= 3
        assert f["curvatures"][0] == 24
        assert f["volume_error"] <= 0.01 and f["min_volume_m3"] > 0
        assert f["minimum_ratio"] >= 0.01 and f["minimum_ratio"] == pytest.approx(f["engine_ratio"], rel=1e-8, abs=0)
        assert f["free"] > 0 and f["error_V"] <= 1e-8 and f["imbalance"] <= 1e-8
        assert max(f["power_error"], f["freecad_power_error"]) <= 0.01
        last = f["history"][-1]
        assert 0 < last["cells"] <= 500000
        assert last["region_error"] <= 0.01 and last["face_error"] <= 0.02 and last["deviation_m"] <= f["limit_m"]
