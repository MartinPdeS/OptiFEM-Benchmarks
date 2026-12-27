"""Numerical cross-checks for the M01–M03 study."""

import csv
import json
import numpy as np
import OptiFEM as fem
import pytest
from optifem_benchmarks.meshing import LEVELS, audit, checks, measures, sample
from pathlib import Path
from tools.mesh_comparison import summary


@pytest.mark.parametrize("dim", [2, 3])
def test_regular_simplex_and_inversion(dim):
    points = np.array([[0, 0, 0], [1, 0, 0], [0.5, np.sqrt(3) / 2, 0], [0.5, np.sqrt(3) / 6, np.sqrt(2 / 3)]])[
        : dim + 1, :dim
    ]
    cells = np.arange(dim + 1)[None, :]
    regular = audit(points, cells, np.zeros(1))
    assert regular["quality"] == pytest.approx([1] * 4)
    assert regular["invalid"] == 0
    assert regular["interior_free"] > 0
    cells[:, [0, 1]] = cells[:, [1, 0]]
    assert audit(points, cells, np.zeros(1))["invalid"] == 1
    repeated = audit(points, np.repeat(cells, 3, axis=0), np.zeros(3))
    assert repeated["duplicates"] == 2
    assert repeated["nonmanifold"] == dim + 1


@pytest.mark.parametrize("case", LEVELS)
def test_mesh_sample(case):
    result, times = sample(case, LEVELS[case][0])
    assert result["measure_error"] < 1e-10
    assert result["degenerate"] == result["duplicates"] == result["nonmanifold"] == result["interior_free"] == 0
    assert result["material_drift"] <= 1e-10
    assert 0 < result["relative_rms"] < 1
    assert result["quality"] == sorted(result["quality"])
    assert all(value >= 0 for value in times.values())
    if case == "M03":
        assert 0 < result["volume_m3"] < 1
        assert result["centroid_error_m"] > 0


def test_protocol_rejects_bad_sequences():
    with pytest.raises(ValueError, match="ordered"):
        checks([{"case": "M01", "n": 8}])
    rows = [
        {
            "case": "M03",
            "n": n,
            "invalid": 0,
            "duplicates": 0,
            "nonmanifold": 0,
            "interior_free": 0,
            "measure_error": 0,
            "material_drift": 0,
            "repeatable": True,
            "relative_rms": 0.1 / n,
            "relative_volume_error": 0,
            "centroid_error_m": 0,
        }
        for n in LEVELS["M03"]
    ]
    assert all(checks(rows).values())
    rows[0]["invalid"] = 1
    rows[-1]["relative_rms"] = 1
    rows[-1]["centroid_error_m"] = None
    assert {key for key, ok in checks(rows).items() if not ok} == {"orientation", "solution", "sampled_radius"}


def test_paired_archive():
    directory = Path(__file__).resolve().parents[1] / "results" / "meshing-v1"
    before, after = [
        json.loads((directory / f"{name}.json").read_text(encoding="utf-8")) for name in ("baseline", "candidate")
    ]
    assert summary(before, after) == (directory / "STATUS.md").read_text(encoding="utf-8")
    after["rows"].pop()
    with pytest.raises(ValueError, match="Missing"):
        summary(before, after)


@pytest.mark.parametrize("scale", [1e-9, 1e-6, 1.0])
@pytest.mark.parametrize("seed", [175, 521])
def test_layer_translation_and_label_transfer(seed, scale):
    """Check thin-film volume against an exact result across size and position."""
    rng = np.random.default_rng(seed)
    size = scale * rng.uniform(0.9, 1.1, size=3)
    origin = scale * rng.uniform(-5, 5, size=3)
    depth = scale * rng.uniform(0.01, 0.02)
    model = fem.Sample(size=size, origin=origin)
    model.add_layer(name="film", thickness=depth)
    original = model.mesh(resolution=scale / 4)
    rebuilt = model.mesh(resolution=scale / 4)
    np.testing.assert_array_equal(original.cells, rebuilt.cells)
    np.testing.assert_array_equal(original.points, rebuilt.points)
    refined = original.refine(marked=original.cell_labels == original.region_names.index("film"))
    for mesh in (original, rebuilt, refined):
        volumes = abs(measures(mesh.points, mesh.cells))
        assert np.all(volumes > 0)
        assert np.sum(volumes) == pytest.approx(np.prod(size), rel=1e-11, abs=0)
        film = mesh.cell_labels == mesh.region_names.index("film")
        assert np.sum(volumes[film]) == pytest.approx(np.prod(size[:2]) * depth, rel=1e-11, abs=0)


def test_interleaved_archive():
    directory = Path(__file__).resolve().parents[1] / "results" / "meshing-v1"
    with (directory / "interleaved.csv").open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 48
    for name in ("baseline", "candidate"):
        report = json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))
        for case, levels in LEVELS.items():
            ref = next(r for r in report["rows"] if r["case"] == case and r["n"] == levels[-1])
            data = [r for r in rows if r["case"] == case and r["revision"] == report["environment"]["engine_commit"]]
            assert [int(r["round"]) for r in data] == list(range(1, 9))
            for row in data:
                assert (int(row["nodes"]), int(row["elements"])) == (ref["nodes"], ref["elements"])
                assert min(int(row["cpu_ns"]), int(row["wall_ns"])) > 0


def test_strict_validation_and_sphere_archives():
    directory = Path(__file__).resolve().parents[1] / "results" / "meshing-v1"
    with (directory / "validation.csv").open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 32
    for case, size in (("triangle", 2048), ("tetrahedron", 750)):
        for rev in ("4c8e069", "1bfbb8f"):
            samples = [r for r in rows if r["case"] == case and r["revision"].startswith(rev)]
            assert [int(r["round"]) for r in samples] == list(range(1, 9))
            assert all(int(r["elements"]) == size and min(int(r["cpu_ns"]), int(r["wall_ns"])) > 0 for r in samples)
    with (directory / "sphere-convergence.csv").open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    assert [float(r["target_m"]) for r in rows] == [0.06, 0.04, 0.025, 0.018, 0.013]
    for r in rows:
        assert all(int(r[k]) == 0 for k in ("invalid", "duplicates", "nonmanifold", "interior_free"))
        assert float(r["measure_error"]) <= 1e-10
    assert float(rows[-1]["relative_volume_error"]) < 1e-3


def test_staged_timing_archive():
    directory = Path(__file__).resolve().parents[1] / "results" / "meshing-v1"
    with (directory / "native-stages.csv").open(newline="", encoding="utf-8") as source:
        samples = list(csv.DictReader(source))
    assert len(samples) == 40
    reports = {
        key: json.loads((directory / f"{key}.json").read_text(encoding="utf-8"))
        for key in ("baseline", "candidate", "verified")
    }
    for key in ("baseline", "verified"):
        report = reports[key]
        for row in report["rows"]:
            if row["case"] != "M03":
                continue
            draws = [
                r
                for r in samples
                if r["revision"] == report["environment"]["engine_commit"] and int(r["n"]) == row["n"]
            ]
            assert [int(r["draw"]) for r in draws] == list(range(1, 6))
            for draw in draws:
                assert int(draw["elements"]) == row["elements"]
                assert all(int(v) > 0 for k, v in draw.items() if k.endswith("_ns"))
    for first, second in zip(reports["candidate"]["rows"], reports["verified"]["rows"], strict=True):
        assert all(first[k] == second[k] for k in first if k not in ("seconds", "peak_bytes"))
