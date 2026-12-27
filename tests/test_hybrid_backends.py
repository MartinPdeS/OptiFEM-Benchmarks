"""Hybrid backend qualification and error reporting."""

import json
import pytest
from pathlib import Path
from tools import hybrid_backends as hb


def archive():
    folder = Path(__file__).resolve().parents[1] / "results" / "hybrid-backends"
    return json.loads((folder / "run.json").read_text(encoding="utf-8"))


def test_archived_profiles():
    report = archive()
    assert report["available"] == ["cpu"]
    for grid in report["grids"]:
        assert grid["min_measure_m3"] > 0
        assert grid["volume_error_m3"] <= 1e-10
        assert set(grid["blocks"]) == {"hex", "pyramid", "tet", "prism"}
    for key, profile in report["profiles"].items():
        backend, precision = key.split("-")
        if backend == "cpu":
            assert profile["status"] == "passed"
            assert hb.checks(profile["rows"], precision) == profile["checks"]
            assert all(profile["checks"].values())
            for row in profile["rows"]:
                assert row["backend"] == backend and row["precision"] == precision
                for draw in row["draws"]:
                    assert draw["iterations"] > 0 and draw["solve_ns"] > 0
                    assert draw["heat_error_W"] == pytest.approx(max(abs(v - 1) for v in draw["heat_W"]))
        else:
            assert profile["status"] == ("unsupported" if key == "metal-float64" else "unavailable")
            assert "rows" not in profile


def test_single_bad_draw():
    rows = archive()["profiles"]["cpu-mixed"]["rows"]
    with pytest.raises(ValueError, match="Missing"):
        hb.checks(rows[:-1], "mixed")
    rows[0]["draws"][0]["relative_residual"] = 0.1
    assert not hb.checks(rows, "mixed")["residual"]


def test_cpu_and_absent_runtime(monkeypatch):
    pytest.importorskip("OptiFEM.hybrid")
    monkeypatch.setattr(hb.fem, "available_backends", lambda: ("cpu",))
    report = hb.qualify()
    for precision in hb.PROFILES:
        assert report["profiles"]["cpu-" + precision]["status"] == "passed"
        assert report["profiles"]["cuda-" + precision]["status"] == "unavailable"


def test_reject_substitution(monkeypatch):
    pytest.importorskip("OptiFEM.hybrid")
    _, problem = hb.prepare(4)
    native = hb.fem.SparseMatrix.factorize

    def fallback(matrix, **options):
        options["backend"] = "cpu"
        return native(matrix, **options)

    monkeypatch.setattr(hb.fem.SparseMatrix, "factorize", fallback)
    with pytest.raises(RuntimeError, match="substitution"):
        hb.measure(problem, "cuda", "mixed")
