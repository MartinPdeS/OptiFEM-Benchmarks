"""Recompute CI04 gates from the archived import diagnostics."""

import json
import math
from pathlib import Path


def test_checked_import_results():
    rows = json.loads((Path(__file__).resolve().parents[1] / "results/cad-import/verified.json").read_text())
    areas = {"CI01": 12 - math.pi * 0.55**2, "CI02": math.pi * 0.19, "CI03": 2.5}
    assert [(r["case"], r["format"]) for r in rows] == [(case, fmt) for case in areas for fmt in ("step", "brep")]
    for r in rows:
        number = 2 if r["case"] == "CI03" else 1
        assert r["components"] == r["parts"] == number
        assert r["chi"] == (4 if number == 2 else 0)
        assert r["nonpositive"] == 0 and 0 < r["minimum_ratio"] <= 1
        assert r["imbalance_A"] < 1e-9
        target = areas[r["case"]] * 1e-3
        assert math.isclose(r["reference_W"], target)
        assert abs(r["power_W"] / target - 1) <= 0.01
        assert 1 <= len(r["history"]) <= 4
        for i, parts in enumerate(r["history"]):
            assert len(parts) == number
            assert 0 < sum(part["tetrahedra"] for part in parts.values()) <= 100000
            assert math.isclose(sum(part["cad_volume"] for part in parts.values()), target * 1e-6, rel_tol=1e-8)
            for part in parts.values():
                assert math.isclose(
                    abs(part["mesh_volume"] / part["cad_volume"] - 1), part["relative_error"], abs_tol=1e-12
                )
            accepted = all(
                part["relative_error"] <= 0.01
                and part["worst_face_area_error"] <= 0.01
                and part["sampled_deviation"] <= 5e-6
                for part in parts.values()
            )
            assert accepted == (i == len(r["history"]) - 1)
        assert sum(part["tetrahedra"] for part in r["history"][-1].values()) == r["cells"]


def test_contact_matrix():
    rows = json.loads((Path(__file__).resolve().parents[1] / "results/cad-import/contacts.json").read_text())
    areas = {"full": 1.0, "half": 0.5, "clear": 0.0}
    errors = {
        "unintended": "Unexpected",
        "missing": "missing",
        "edge": "Point or edge",
        "corner": "Point or edge",
        "overlap": "overlap",
    }
    assert len(rows) == 120
    assert {(r["angle"], r["size"], r["case"]) for r in rows} == {
        (a, s, c) for a in (0, 17, 45, 83, 137) for s in (0.1, 1, 10) for c in (areas | errors)
    }
    for row in rows:
        assert row["passed"]
        case = row["case"]
        if case in areas:
            assert math.isclose(row["area"], areas[case], rel_tol=1e-7)
            assert math.isclose(row["volume"], 2, rel_tol=1e-7)
        else:
            assert errors[case] in row["error"]
