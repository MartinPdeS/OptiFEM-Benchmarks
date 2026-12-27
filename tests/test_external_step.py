"""Audit preserved outcomes from FreeCAD's IDF component library."""

import json
from pathlib import Path


def load(key):
    path = Path(__file__).resolve().parents[1] / "results" / "external-step" / (key + ".jsonl")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    result = {row["name"]: row for row in rows}
    assert len(result) == len(rows)
    return result


def test_preflight():
    first = load("before")
    last = load("after")
    assert len(first) == 28 and first.keys() == last.keys()
    for source in (last, load("mesh"), load("fit"), load("trim"), load("assemblies")):
        assert all(first[name]["sha256"] == row["sha256"] for name, row in source.items())
    changed = {name for name in last if last[name]["stage"] != first[name]["stage"]}
    assert changed == {n + "_SMD.stp" for n in ("0805", "1206", "1812", "2512")}
    for name in changed:
        assert last[name]["stage"] == "accepted" and last[name]["poles"] > 0
    assert {name for name, row in last.items() if row["stage"] == "import"} == {
        "SOD_323.stp",
        "SOT23.stp",
        "SOT404.stp",
    }


def test_cad_fit_history():
    assert sum(r["stage"] == "verified" for r in load("mesh").values()) == 9
    for study, replay in [
        ("fit", "solve"),
        ("trim", "trim-solve"),
        ("quality", "quality-solve"),
        ("fine", "fine-solve"),
    ]:
        fits = load(study)
        accepted = {name for name, row in fits.items() if row["stage"] == "verified"}
        assert accepted == load(replay).keys()
        for name in accepted:
            row = fits[name]
            assert 0 < row["minimum_ratio"] <= 1
            assert len(row["history"]) == len(row["resolutions"])
            part = row["history"][-1]
            assert 0 < part["tetrahedra"] <= 500000
            assert abs(part["mesh_volume"] / part["cad_volume"] - 1) <= 0.01
            assert part["worst_face_area_error"] <= 0.02 and part["sampled_deviation"] <= row["spacing_m"] / 4
            if study in {"trim", "quality"}:
                assert row["trim_intervals"] == 5 and row["resolutions"] == [22]


def test_power_and_voltage():
    groups = [load(k) for k in ("solve", "trim-solve", "quality-solve", "fine-solve", "assemblies")]
    expected = {name for name, r in load("after").items() if r["stage"] == "accepted"}
    assert set().union(*groups) == expected and len(expected) == 25
    for group in groups:
        for record in group.values():
            assert record["stage"] == "solved" and record["free"] > 0
            assert record["exact_W"] > 0 and abs(record["power_W"] / record["exact_W"] - 1) < 0.01
            assert record["max_voltage_error_V"] < 1e-9 and record["normalized_imbalance"] < 1e-9
    for row in groups[-1].values():
        assert min(row["gaps_m"]) > 0
