"""Cross-check report figures against the archived measurements without optional solvers."""

import json
import pytest
from pathlib import Path

folder = Path(__file__).resolve().parents[1] / "results/optics-0.34.0"


def test_optical_archive():
    metadata, *rows = [json.loads(line) for line in (folder / "optics.jsonl").read_text().splitlines()]
    assert metadata["engine_source"] == "0.34.0"
    assert len(rows) == 26
    for index, res, maximum in [(1.45, 61, 3.45e-5), (1.45, 121, 1.87e-5), (1.47, 61, 1.33e-4), (1.47, 121, 2.79e-5)]:
        group = [r for r in rows if r["index"] == index and r["resolution"] == res]
        assert sorted(r["ratio"] for r in group) == pytest.approx([0.8, 0.85, 0.9, 0.95, 1])
        assert all(1.444 < r[k] < index for r in group for k in ("fem", "supymode"))
        assert max(abs(r["fem"] - r["supymode"]) for r in group) == pytest.approx(maximum, rel=0.005)
    for radius, expected in [(120, [0.46, 0.82]), (200, [4.47, 1.08]), (300, [3.33, 3.63])]:
        pair = sorted((r for r in rows if r.get("radius_nm") == radius), key=lambda r: r["cells"])
        assert [r["spacing_nm"] for r in pair] == [240, 200]
        assert all(0 <= r["residual"] <= 1e-6 for r in pair)
        assert [100 * abs(r["fem_m2"][0] / r["mie_m2"][0] - 1) for r in pair] == pytest.approx(expected, abs=0.005)


def test_solver_archive():
    rows = [json.loads(line) for line in (folder / "performance.jsonl").read_text().splitlines()]
    assert len(rows) == 6
    for size in (1206, 4401, 10836):
        pair = {r["solver"]: r for r in rows if r["unknowns"] == size}
        direct, flex = pair["direct"], pair["fgmres"]
        assert flex["scattering_m2"] == pytest.approx(direct["scattering_m2"], rel=1e-5, abs=0)
        for r in pair.values():
            assert 0 < r["assembly_ms"] < r["solve_ms"] < r["total_ms"]
        if size == 10836:
            assert direct["total_ms"] / flex["total_ms"] == pytest.approx(5.9, abs=0.05)
            assert 1 - flex["peak_mib"] / direct["peak_mib"] == pytest.approx(0.65, abs=0.005)
