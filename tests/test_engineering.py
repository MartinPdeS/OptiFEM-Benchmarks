"""Verification of engineering observables and independent references."""

import numpy as np
import OptiFEM as fem
import pytest
from optifem_benchmarks import worker
from optifem_benchmarks.__main__ import assess
from optifem_benchmarks.cases import CASES, evaluate
from optifem_benchmarks.flagships import vector_reference


def test_empty_vector_guide():
    """Recover the doubly degenerate TE10 and TE01 in a uniform PEC square."""
    side = 2e-6
    wavelength = 1.55e-6
    exact = np.sqrt(1 - (wavelength / (2 * side)) ** 2)
    errors = []
    for n in (16, 32, 64):
        indices = vector_reference(n=n, side=side, wavelength=wavelength, centers=[], radii=[], indices=np.ones(1))
        assert abs(indices[1] - indices[0]) < 1e-8
        discrete = np.sqrt(1 - (wavelength * n * np.sin(np.pi / (2 * n)) / (np.pi * side)) ** 2)
        np.testing.assert_allclose(indices, discrete, atol=1e-9, rtol=0)
        errors.append(np.max(abs(indices - exact)))
    assert errors[-1] < 3e-5 and errors[0] / errors[-1] > 15


@pytest.mark.parametrize("code", ["F01", "F02", "F03", "F04", "F05"])
def test_engineering(*, code):
    """Check all levels, physical signs and the convergence of the reported observables."""
    if code == "F04":
        pytest.importorskip("gmsh")
    if code == "F05" and not hasattr(fem, "inclusion_mesh"):
        pytest.skip("Requires the fitted mesh API in 0.32")
    case = CASES[code]
    rows = [worker.measure(code=code, level=level, repeats=1) for level in case.levels]
    assert assess(case=case, rows=rows) == "PASS"
    assert rows[-1]["error"] < rows[0]["error"]
    result = np.array([row["samples"][0]["value"] for row in rows])
    assert np.all(result > 0)
    assert np.max(abs(result[-1] / result[-2] - 1)) < 0.03
    spatial = rows[-1]["spatial"]
    if code == "F05":
        assert len(spatial["field"]) == len(spatial["cells"])
        assert result[-1, 0] > result[-1, 1]
    else:
        assert len(spatial["x"]) == len(spatial["y"])
    if code == "F03":
        assert result[-1, 1] < 0.5 * 50e-6
        assert result[-1, 0] == pytest.approx(6e-12, rel=1e-6, abs=0)


def test_invalid_level():
    """Prevent accidental indexing of a different flow mesh."""
    with pytest.raises(ValueError, match="level"):
        evaluate(code="F03", level=0)


def test_engineering_export(tmp_path):
    """Export all repeats of single and multiple observables in the same report."""
    import csv
    from dataclasses import asdict
    from optifem_benchmarks.report import publish

    results = {}
    for code in ("F01", "F02"):
        case = CASES[code]
        rows = [worker.measure(code=code, level=level, repeats=2) for level in case.levels]
        results[code] = dict(
            **asdict(case),
            code=code,
            category="Engineering",
            rows=rows,
            status=assess(case=case, rows=rows),
            setup_minutes=None,
        )
    publish(
        report={
            "engine": fem.__version__,
            "python": "test",
            "date": "",
            "platform": "",
            "results": results,
            "repeats": 2,
        },
        directory=tmp_path,
    )
    assert "from level 4 to 5" in (tmp_path / "index.html").read_text(encoding="utf-8")
    with (tmp_path / "engineering.csv").open(encoding="utf-8") as stream:
        samples = list(csv.DictReader(stream))
    assert len(samples) == 2 * (len(CASES["F01"].levels) + 2 * len(CASES["F02"].levels))
    assert {(item["case"], item["observable"], item["unit"]) for item in samples} == {
        ("F01", "wavelength", "m"),
        ("F02", "rise", "K"),
        ("F02", "shift", "m"),
    }


@pytest.mark.parametrize("code", ["F06", "F07", "F08", "F09", "F10"])
def test_devices(*, code):
    """Check all grids, including the uniform-current patch test."""
    if code in ("F06", "F07"):
        pytest.importorskip("gmsh")
        pytest.importorskip("OptiFEM.contact")
    case = CASES[code]
    rows = [worker.measure(code=code, level=level, repeats=1) for level in case.levels]
    assert assess(case=case, rows=rows) == "PASS"
    assert all(row["samples"][0]["value"][0] > 0 for row in rows)
