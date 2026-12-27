"""Recompute analytical references independently of the FEM installation."""

import json
import numpy as np
import pytest
from pathlib import Path
from tools.physics_goals import reference_nm


def load(name):
    return json.loads((Path(__file__).parents[1] / "results" / "physics-goals" / name).read_text())


def test_discrete_resonances():
    data = load("rings.json")
    rows = data["rows"]
    assert len({tuple(row[k] for k in ("inner_um", "outer_um", "m", "index", "radial")) for row in rows}) == 144
    assert sum(r["converged"] for r in rows) == data["accepted"] == 142
    assert data["false_acceptances"] == 0
    for row in rows:
        exact = reference_nm(row["inner_um"], row["outer_um"], row["m"], row["index"], row["radial"])
        assert exact == pytest.approx(row["reference_nm"], abs=1e-8)
        entry = row if row["converged"] else row["followup"]
        assert entry["status"] == "converged"
        assert abs(entry["computed_nm"] - exact) < data["tolerance_nm"] == 0.01
        assert entry["error_nm"] == pytest.approx(abs(entry["computed_nm"] - exact), abs=1e-8)


@pytest.mark.parametrize("d", [2, 3])
def test_heat_convergence(d):
    rows = [r for r in load("absorption.json") if r["dim"] == d]
    assert len(rows) == 4
    assert np.all(np.diff([r["max_error"] for r in rows]) < 0)
    for r in rows:
        np.testing.assert_allclose([r["power"], r["outflow"]], [10.0, 10.0], rtol=1e-10)
        np.testing.assert_allclose(r["moment"], [6] + [5] * (d - 1), rtol=1e-10)
        assert abs(r["peak"] - 6) <= r["max_error"] + 1e-12
