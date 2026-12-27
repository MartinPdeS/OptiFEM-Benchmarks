"""Small independent checks and archive verification for the S01 study."""

import json
import numpy as np
import pytest
from pathlib import Path
from tools.scale_mesh import audit, checks


def test_regular_cell_and_reversed_winding():
    points = np.vstack([np.zeros(3), np.linalg.cholesky((np.eye(3) + 1) / 2)])
    cells = np.array([[0, 1, 2, 3], [1, 0, 2, 3]])
    labels = np.array([1, 0])
    result = audit(points, cells, labels, batch=1)
    assert result["nonpositive"] == 1
    assert result["mean_ratio_min_p1_p5_p50"] == pytest.approx([1] * 4)
    assert result["sphere_m3"] == pytest.approx(np.sqrt(2) / 12)
    assert result["sha256"] == audit(points, cells, labels)["sha256"]
    assert result["sha256"] != audit(points, cells, 1 - labels)["sha256"]
    with pytest.raises(ValueError, match="binary"):
        audit(points, cells, np.array([1, 2]))


def test_generation_archive():
    directory = Path(__file__).resolve().parents[1] / "results" / "scale-mesh"
    report = json.loads((directory / "run.json").read_text(encoding="utf-8"))
    rows = report["rows"]
    assert report["checks"] == checks(rows)
    assert all(report["checks"].values())
    for row in rows:
        assert row["cells_per_s"] == pytest.approx(1e9 * row["cells"] / row["wall_ns"])
        assert min(row[k] for k in ("cpu_ns", "audit_ns", "wall_ns", "peak_bytes")) > 0
        q = row["mean_ratio_min_p1_p5_p50"]
        assert q == sorted(q)
        assert 0 < q[0] <= q[-1] <= 1 + 1e-14
    with pytest.raises(ValueError, match="Missing"):
        checks(rows[:-1])
    rows[-1]["sha256"] = "changed"
    assert not checks(rows)["deterministic"]
    rows[-1]["cells"] = 999999
    assert not checks(rows)["million"]
