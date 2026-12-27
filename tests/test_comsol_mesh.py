"""Synthetic MPHTXT parser fixtures. No measurements from a COMSOL installation."""

import hashlib
import json
import numpy as np
import pytest
import subprocess
import sys
from optifem_benchmarks.comsol_mesh import compare, read_mphtxt
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures" / "mphtxt"


@pytest.mark.parametrize(
    "filename,dim,scale,count,entity", [("square.mphtxt", 2, 1e-3, 2, 7), ("cube.mphtxt", 3, 1, 6, 1)]
)
def test_synthetic_mphtxt(filename, dim, scale, count, entity):
    data = (FIXTURES / filename).read_bytes()
    points, cells, labels = read_mphtxt(data, scale)
    assert points.shape == (2**dim, dim)
    assert np.array_equal(points.min(axis=0), np.zeros(dim))
    assert np.array_equal(points.max(axis=0), np.ones(dim))
    assert (cells.min(), cells.max()) == (0, len(points) - 1)
    assert cells.shape == (count, dim + 1)
    assert labels == [entity] * count


@pytest.mark.parametrize("filename,dim,scale", [("square.mphtxt", 2, 1e-3), ("cube.mphtxt", 3, 1)])
def test_identical_mesh_and_refinement(filename, dim, scale):
    pytest.importorskip("OptiFEM.mesh_checks")
    path = FIXTURES / filename
    same = compare(path, dim=dim, n=1, scale=scale)
    assert same["status"] == "measured"
    assert same["optifem_minus_reference"]["nodes"] == 0
    assert abs(same["optifem_minus_reference"]["relative_l2"]) < 1e-6
    assert same["reference"]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    for key in ("quality", "rms_K", "relative_rms", "relative_l2", "nodes", "elements"):
        assert same["reference"][key] == pytest.approx(same["optifem"][key], rel=2e-6)
    assert same["reference"]["boundary_measure_error"] < 1e-12
    assert same["reference"]["measure_error"] < 1e-12
    error = same["reference"]["relative_l2"]
    assert 0 < error < 1
    assert compare(path, dim=dim, n=4, scale=scale)["optifem"]["relative_l2"] < error / 3


@pytest.mark.parametrize(
    "old,new,reason",
    [
        ("3 tri", "4 quad", "Unsupported"),
        ("1 2 3", "1 2 5", "Out-of-range"),
        ("1000 1000", "nan 1000", "Nonfinite"),
        ("2 # number of geometric", "1 # number of geometric", "Inconsistent"),
        ("4 # version", "5 # version", "version"),
    ],
)
def test_bad_export(old, new, reason):
    data = (FIXTURES / "square.mphtxt").read_text().replace(old, new)
    with pytest.raises(ValueError, match=reason):
        read_mphtxt(data.encode(), 1e-3)


def test_wrong_geometry(tmp_path):
    pytest.importorskip("OptiFEM.mesh_checks")
    path = FIXTURES / "square.mphtxt"
    with pytest.raises(ValueError, match="scale"):
        compare(path, dim=2, n=1)
    with pytest.raises(ValueError, match="dimension"):
        compare(path, dim=3, n=1, scale=0.001)
    inverted = tmp_path / "reversed.mphtxt"
    inverted.write_text(path.read_text().replace("1 2 3", "2 1 3"))
    with pytest.raises(ValueError, match="Negative"):
        compare(inverted, dim=2, n=1, scale=0.001)


def test_missing_reference(tmp_path):
    cmd = [
        sys.executable,
        "-m",
        "optifem_benchmarks.comsol_mesh",
        "--dimension",
        "2",
        "--subdivisions",
        "4",
        "--reference",
        str(tmp_path / "missing.mphtxt"),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 2
    report = json.loads(result.stdout)
    assert report["status"] == "inconclusive" and "reference" not in report
