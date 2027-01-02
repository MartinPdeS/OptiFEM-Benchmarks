"""Require comparable builds without suppressing numerical failures."""

import json
import pytest
from optifem_benchmarks.cases import CASES
from optifem_benchmarks.report import dependency_drift, performance
from tools.check_publication import check_publication


def test_performance_keeps_missing_measurements():
    rows = [
        {"level": 1, "failure": "timeout"},
        {"level": 2, "samples": [{"seconds": v} for v in (4, 1, 2)], "peak_bytes": 100},
    ]
    report = {"results": {"A01": {"title": "case", "status": "ERROR", "rows": rows}}}
    measured, failed = performance(report)
    assert (measured["first_s"], measured["min_s"], measured["median_s"], measured["max_s"], measured["total_s"]) == (
        4,
        1,
        2,
        4,
        7,
    )
    assert measured["status"] == "ERROR" and measured["peak_bytes"] == 100
    assert failed["total_s"] is None and failed["samples"] == 0


def test_publication(tmp_path):
    for folder, groups in [(tmp_path, "AEMXC"), (tmp_path / "engineering", "F")]:
        folder.mkdir(exist_ok=True)
        data = {
            "engine": "1",
            "distribution_versions": {"OptiFEM": "1"},
            "engine_sha256": "hash",
            "protocol": "p",
            "python": "3.13",
            "platform": "test",
            "threads": {"OMP_NUM_THREADS": "1"},
            "numpy": "2",
            "repeats": 3,
            "results": {
                code: {"status": "ERROR", "rows": [{"level": n, "failure": "timeout"} for n in case.levels]}
                for code, case in CASES.items()
                if code[0] in groups and code != "X11"
            },
        }
        path = folder / "report.json"
        path.write_text(json.dumps(data))
    check_publication(tmp_path, "1")
    with pytest.raises(ValueError, match="engine version"):
        check_publication(tmp_path, "2")
    path.write_text(json.dumps(dict(data, engine_sha256="different")))
    with pytest.raises(ValueError, match="engine_sha256"):
        check_publication(tmp_path, "1")
    rows = data["results"]["F01"]["rows"]
    rows[0] = {"level": rows[0]["level"], "runtime_versions": {"OptiFEM": "0"}, "samples": [{}] * 3}
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Worker engine"):
        check_publication(tmp_path, "1")
    rows[0]["samples"].pop()
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="repetitions"):
        check_publication(tmp_path, "1")
    data["results"]["F01"]["rows"].pop()
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="schedule"):
        check_publication(tmp_path, "1")


def test_dependency_drift():
    row = {"runtime_versions": {"OptiFEM": "1", "other": "2", "unknown": None}}
    report = {
        "distribution_versions": {"OptiFEM": "1", "other": "1"},
        "results": {code: {"rows": [row, row]} for code in ("X02", "X01")},
    }
    assert dependency_drift(report) == [
        {"package": "other", "installed": "1", "runtime": "2", "studies": ["X01", "X02"]}
    ]
