"""Public solver checks and regression tests for failure reporting."""

import json
import pytest
import subprocess
import sys
from optifem_benchmarks import worker
from optifem_benchmarks.__main__ import assess
from optifem_benchmarks.cases import CASES
from pathlib import Path


@pytest.mark.parametrize("code", ["A03", "A04", "A09", "A12", "A13", "A15", "A20", "M01"])
def test_convergence(code):
    """Check that the final resolution beats the coarse error by a factor of ten."""
    case = CASES[code]
    rows = [worker.measure(code=code, level=level, repeats=1) for level in case.levels]
    assert assess(case=case, rows=rows) == "PASS"
    assert rows[-1]["error"] < rows[0]["error"] / 10


def test_refinement_schedules():
    """Each point must be a distinct setting, including the original default grids."""
    for code, case in CASES.items():
        assert case.levels == tuple(sorted(set(case.levels))), code
        if code not in {"E01", "X08", "A16", "F03"}:
            assert len(case.levels) >= 5, code
    assert CASES["A12"].levels == (8, 12, 16, 20, 24, 28, 32)
    assert CASES["A16"].levels == CASES["F03"].levels == (1, 2, 3)
    assert CASES["E01"].levels == CASES["X08"].levels == (1,)


def test_holdouts():
    """Both held-out devices count toward one worst-case score."""
    row = worker.measure(code="E01", level=1, repeats=1)
    assert row["samples"][0]["reference"] == [9.8, 5.8]
    assert row["error"] == pytest.approx(5.84 / 5.8 - 1)


def test_nonfinite(monkeypatch):
    """Reject invalid computations before writing JSON."""
    monkeypatch.setattr(worker, "evaluate", lambda **kwargs: (float("nan"), 1))
    with pytest.raises(ValueError):
        worker.measure(code="A01", level=8, repeats=1)


def test_policy():
    """A missing level or a stalled convergence check cannot pass."""
    case = CASES["A03"]
    rows = [{"level": n, "error": 0.001} for n in case.levels]
    assert assess(case=case, rows=rows) == "FAIL"
    assert assess(case=case, rows=rows[:-1]) == "ERROR"
    rows[0]["failure"] = "crash"
    assert assess(case=case, rows=rows) == "ERROR"


def test_cli(tmp_path):
    """Exercise the command line and a baseline comparison from disk."""
    effort = tmp_path / "effort.json"
    effort.write_text('{"A03": 4.5}')
    command = [
        sys.executable,
        "-m",
        "optifem_benchmarks",
        "--case",
        "A03",
        "--output",
        str(tmp_path),
        "--effort",
        str(effort),
    ]
    path = tmp_path / "report.json"
    subprocess.run(command, check=True)
    subprocess.run([*command, "--baseline", str(path)], check=True)
    record = json.loads(path.read_text())["results"]["A03"]
    assert "7 levels" in (tmp_path / "index.html").read_text(encoding="utf-8")
    assert record["previous_status"] == record["status"] == "PASS"
    assert record["runtime_change"] > -1
    assert "Hands-on setup 4.5 min" in (tmp_path / "index.html").read_text(encoding="utf-8")


def test_step_fixture():
    """The packaged fixture contains two separately imported solids."""
    from optifem_benchmarks import cases

    assert Path(cases.__file__).with_name("bored.step").read_text().count("MANIFOLD_SOLID_BREP") == 2


def test_spectral_holdouts():
    """Recover the withheld complex datum and keep both components in JSON."""
    import numpy as np
    from optifem_benchmarks.cases import SPECTRA

    assert len(SPECTRA) == 18
    for index, data in enumerate(SPECTRA, 3):
        table = np.asarray(data["rows"])
        assert (np.diff(table[:, 0]) > 0).all()
        center = np.clip(np.argmin(abs(table[:, 0] - 0.6)), 4, len(table) - 5)
        code = f"E{index:02}"
        for level, (left, right) in zip(
            CASES[code].levels, [(4, 4), (3, 4), (3, 3), (2, 3), (2, 2), (1, 2), (1, 1)], strict=True
        ):
            sample = worker.measure(code=code, level=level, repeats=1)["samples"][0]
            a, b = table[center - left], table[center + right]
            fraction = (table[center, 0] - a[0]) / (b[0] - a[0])
            prediction = complex(*a[1:]) + fraction * (complex(*b[1:]) - complex(*a[1:]))
            assert complex(sample["value"][0], sample["imaginary"][0]) == pytest.approx(prediction)
        exact = complex(*table[center, 1:])
        assert complex(sample["reference"][0], sample["reference_imaginary"][0]) == exact
        assert sample["error"] < CASES[code].limit


@pytest.mark.parametrize("code", [f"M{i:02}" for i in range(3, 11)])
def test_coupled(code):
    """Check all additional coupled observables against the specified limits."""
    case = CASES[code]
    assert assess(case=case, rows=[worker.measure(code=code, level=n, repeats=1) for n in case.levels]) == "PASS"


def test_spatial_error():
    """Compare the computed source-driven voltage and exact centroid field."""
    import numpy as np

    spatial = worker.measure(code="A09", level=32, repeats=1)["spatial"]
    assert len(spatial["cells"]) == len(spatial["field"])
    np.testing.assert_allclose(spatial["exact"], spatial["field"], rtol=0, atol=0.00025)


def test_failed_report(tmp_path):
    """Retain a failed measurement and escape its diagnostics in the offline HTML."""
    from optifem_benchmarks.report import publish
    from zipfile import ZipFile

    entry = {
        "code": "A01",
        "title": "Failure",
        "category": "Test",
        "status": "ERROR",
        "rows": [{"failure": "</script><script>bad()", "level": 8}],
        "source": "",
        "method": "test",
        "axis": "grid",
        "unit": "K",
        "setup_minutes": None,
        "limit": 1e-4,
        "trend": False,
    }
    publish(
        report={
            "engine": "test",
            "python": "test",
            "date": "",
            "platform": "",
            "results": {"A01": entry},
            "repeats": 1,
        },
        directory=tmp_path,
    )
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "❌ Error" in html
    assert "| ❌ Error | A01 | Failure | — | 0.01% |" in (tmp_path / "STATUS.md").read_text(encoding="utf-8")
    assert "0 of 1" in html and "<script>bad()" not in html
    with ZipFile(tmp_path / "source.zip") as archive:
        assert "optifem_benchmarks/gallery.js" in archive.namelist()


def test_engine_fingerprint(monkeypatch, tmp_path):
    """Distinguish two development builds even when their version strings match."""
    from optifem_benchmarks import __main__ as cli

    source = tmp_path / "__init__.py"
    source.write_text("version = '1'")
    monkeypatch.setattr(cli.fem, "__file__", str(source))
    original = cli.engine_fingerprint()
    (tmp_path / "ignored.pyc").write_bytes(b"cache")
    assert cli.engine_fingerprint() == original
    (tmp_path / "native.pyd").write_bytes(b"compiled")
    assert cli.engine_fingerprint() != original


def test_validation_list():
    """A missed trend can fail even with a small final error."""
    from optifem_benchmarks.report import validation_list

    item = {"category": "Analytical", "title": "A | B", "limit": 0.01, "rows": [{"error": 0.005}]}
    text = validation_list(
        report={
            "engine": "test",
            "date": "2026-12-26",
            "platform": "test",
            "repeats": 1,
            "results": {"A02": {**item, "status": "FAIL"}, "A01": {**item, "status": "PASS"}},
        }
    )
    assert "Analytical · 1/2 passed" in text
    assert "| ❌ Fail | A02 | A &#124; B | 0.5% | 1% |" in text
    assert text.index("✅ Pass | A01") < text.index("❌ Fail | A02")
