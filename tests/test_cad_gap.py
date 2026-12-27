"""Analytical line cuts, optional CAD integration and archived evidence for CG01."""

import json
import numpy as np
import pytest
from pathlib import Path
from tools.cad_gap import axial_gap, checks, draw, interfaces


def test_axial_chords_and_gaps():
    blocks = [(600, 950), (950, 990), (995, 1050), (1050, 1400)]
    points = np.array(
        [[[a, 990, 990], [a, 1010, 990], [a, 1000, 1010], [b, 1000, 1000]] for a, b in blocks], dtype=float
    ).reshape(-1, 3)
    cells = np.arange(len(points)).reshape(-1, 4)
    labels = np.array([1, 0, 0, 2])
    report = axial_gap(points, cells, labels)
    assert report["gap_nm"] == pytest.approx(100)
    assert report["max_chord_nm"] == pytest.approx(55)
    assert report["uncovered_nm"] == pytest.approx(5)
    assert report["host_intersections"] == 2
    with pytest.raises(ValueError, match="Missing"):
        axial_gap(points, cells[:-1], labels[:-1])


def test_exposed_internal_face():
    points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    with pytest.raises(ValueError, match="crack"):
        interfaces(points, np.array([[0, 1, 2, 3]]), np.array([0]))


def test_duplicate_cell():
    points = np.vstack([np.zeros(3), np.eye(3)])
    with pytest.raises(ValueError, match="duplicated"):
        interfaces(points, np.array([[0, 1, 2, 3], [0, 1, 2, 3]]), np.array([0, 0]))


def test_cad_build():
    pytest.importorskip("gmsh")
    row = draw(1)
    assert row["nonpositive"] == 0
    assert row["cube_error"] < 1e-10
    assert row["detected_nm"] == pytest.approx([100], abs=0.01)
    assert row["gap_nm"] >= 100 - 0.01
    assert row["uncovered_nm"] <= 0.001


def test_cg01_archive():
    directory = Path(__file__).resolve().parents[1] / "results" / "cad-gap"
    report = json.loads((directory / "run.json").read_text(encoding="utf-8"))
    rows = report["rows"]
    assert report["checks"] == checks(rows)
    assert all(report["checks"].values())
    for row in rows:
        assert min(row[key] for key in ("generation_s", "audit_s", "peak_bytes", "nodes", "cells")) > 0
        assert row["quality"] == sorted(row["quality"])
    with pytest.raises(ValueError, match="complete"):
        checks(rows[:-1])
    rows[-1]["max_chord_nm"] = 51
    assert not checks(rows)["chord"]
