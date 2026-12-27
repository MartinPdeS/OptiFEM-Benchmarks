"""Check actual CAD transfers and the archived geometry and conduction measurements."""

import json
import numpy as np
import pytest
from pathlib import Path
from tools.cad_import import CASES, FORMATS, LEVELS, checks, evaluate, export, topology


def test_topology():
    points = np.vstack([np.zeros(3), np.eye(3)]) * 1e-3
    cells = np.arange(4)[None, :]
    report = topology(points, cells)
    assert report["chi"] == 2
    assert report["components"] == 1
    assert report["mesh_volume_mm3"] == pytest.approx(1 / 6)
    assert report["mesh_area_mm2"] == pytest.approx((3 + np.sqrt(3)) / 2)
    assert topology(points, cells[:, [1, 0, 2, 3]])["nonpositive"] == 1
    with pytest.raises(ValueError, match="Duplicate"):
        topology(points, np.vstack([cells, cells]))


@pytest.mark.parametrize("case", CASES)
def test_exchange(tmp_path, case):
    pytest.importorskip("gmsh")
    source = export(case, tmp_path)
    for fmt in FORMATS:
        row = evaluate(tmp_path / f"{case}.{fmt}", case, *LEVELS[0])
        assert row["cad"]["solids"] == source["solids"] == CASES[case][2]
        assert row["chi"] == CASES[case][3]
        assert row["components"] == source["solids"]
        assert row["cad_volume_error"] < 1e-8
        assert row["imbalance_A"] <= 1e-9
        assert row["power_W"] > 0
        np.testing.assert_allclose(row["cad"]["centroids_mm"], source["centroids_mm"], atol=1e-8, rtol=0)


def test_archive():
    path = Path(__file__).resolve().parents[1] / "results" / "cad-import" / "run.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    rows = report["rows"]
    assert report["checks"] == checks(report["original"], rows)
    assert all(all(group.values()) for group in report["checks"].values())
    for row in rows:
        np.testing.assert_allclose(
            row["cad"]["centroids_mm"], report["original"][row["case"]]["centroids_mm"], atol=1e-8, rtol=0
        )
        assert row["power_error"] == pytest.approx(abs(row["power_W"] / row["reference_W"] - 1))
        if row["case"] == "CI02":
            assert row["mesh_volume_mm3"] == pytest.approx(row["outer_mm3"] - row["inner_mm3"], abs=1e-9)
    with pytest.raises(ValueError, match="complete"):
        checks(report["original"], rows[:-1])
    rows[-1]["power_error"] = 0.05
    assert not checks(report["original"], rows)["CI03-brep"]["conduction"]
