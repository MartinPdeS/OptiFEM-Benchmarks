"""Public solver reruns and independent checks of archived optical measurements."""

import json
import numpy as np
import pytest
from pathlib import Path
from tools.photonics_mesh import CASES, LIMITS, check, sample


def archive():
    folder = Path(__file__).resolve().parents[1] / "results" / "photonics-mesh"
    return json.loads((folder / "run.json").read_text(encoding="utf-8"))["studies"]


@pytest.mark.parametrize("case", CASES)
def test_coarse_solve(case):
    actual = sample(case, 1)
    first = archive()[case]["rows"][0]
    assert actual["nonpositive"] == 0
    assert actual["cells"] == first["cells"]
    assert actual["value"] == pytest.approx(first["value"], rel=2e-6, abs=0)
    assert actual["reference"] == pytest.approx(first["reference"], rel=1e-10, abs=0)


def test_archive():
    studies = archive()
    assert set(studies) == set(CASES) == set(LIMITS)
    for case, data in studies.items():
        rows = data["rows"]
        assert data["limits"] == LIMITS[case]
        assert data["checks"] == check(case, rows)
        assert all(data["checks"].values())
        assert data["raw_positive_orientation"] == all(
            row["reordered"] == 0 and row["nonpositive"] == 0 for row in rows
        )
        assert np.all(np.diff([r["cells"] for r in rows]) > 0)
        for row in rows:
            assert row["seconds"] > 0
            quality = row["quality_min_p5_p50"]
            assert 0 < quality[0] <= quality[1] <= quality[2] <= 1 + 1e-12


def test_reject_incomplete_or_inconsistent_study():
    rows = archive()["PM05"]["rows"]
    with pytest.raises(ValueError, match="Missing"):
        check("PM05", rows[:-1])
    rows[-1]["relative_error"][0] = 0
    with pytest.raises(ValueError, match="archived"):
        check("PM05", rows)


def test_nonmonotonic_and_inaccurate_are_distinct():
    rows = archive()["PM01"]["rows"]
    rows[1]["value"] = rows[0]["value"]
    rows[1]["relative_error"] = rows[0]["relative_error"]
    assert not check("PM01", rows)["decreasing"]
    assert check("PM01", rows)["accuracy"]
    rows[-1]["value"] = [2 * rows[-1]["reference"][0]]
    rows[-1]["relative_error"] = [1]
    assert not check("PM01", rows)["accuracy"]


def test_corrected_winding_archive():
    folder = Path(__file__).resolve().parents[1] / "results" / "photonics-mesh"
    corrected = json.loads((folder / "corrected.json").read_text(encoding="utf-8"))["studies"]
    baseline = archive()
    assert not baseline["PM06"]["raw_positive_orientation"]
    assert [r["reordered"] for r in baseline["PM06"]["rows"]] == [240, 1536, 10752]
    for case in CASES:
        data = corrected[case]
        assert data["raw_positive_orientation"]
        assert data["checks"] == check(case, data["rows"])
        assert all(data["checks"].values())
        for old, row in zip(baseline[case]["rows"], data["rows"], strict=True):
            assert row["reordered"] == 0 and row["cells"] == old["cells"]
            assert row["value"] == pytest.approx(old["value"], rel=1e-10, abs=0)
