"""Public solver checks and regression tests for failure reporting."""

import json
from pathlib import Path
import subprocess
import sys
import pytest
from optifem_benchmarks import worker
from optifem_benchmarks.__main__ import assess
from optifem_benchmarks.cases import CASES


@pytest.mark.parametrize("code", ["A03", "A04", "A09", "A12", "A13", "A15", "A20", "M01"])
def test_convergence(code):
    """Check that the final resolution beats the coarse error by a factor of ten."""
    case = CASES[code]
    rows = [worker.measure(code=code, level=level, repeats=1) for level in case.levels]
    assert assess(case=case, rows=rows) == "PASS"
    assert rows[-1]["error"] < rows[0]["error"] / 10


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
    rows = [dict(level=n, error=0.001) for n in case.levels]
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
    assert record["previous_status"] == record["status"] == "PASS"
    assert record["runtime_change"] > -1
    assert "Hands-on setup 4.5 min" in (tmp_path / "index.html").read_text()


def test_step_fixture():
    """The packaged fixture contains two separately imported solids."""
    from optifem_benchmarks import cases

    assert Path(cases.__file__).with_name("bored.step").read_text().count("MANIFOLD_SOLID_BREP") == 2
