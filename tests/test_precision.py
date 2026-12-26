"""Regression tests for the photonics observables."""

import OptiFEM as fem
import pytest
from optifem_benchmarks import worker
from optifem_benchmarks.__main__ import assess
from optifem_benchmarks.cases import CASES


@pytest.mark.parametrize("code", [f"P{i:02}" for i in range(1, 11)])
def test_precision(*, code):
    """Check all levels against the independent acceptance targets."""
    if 3 not in getattr(fem.MaxwellSolver, "supported_orders", ()):
        pytest.skip("Requires the precision build of OptiFEM")
    case = CASES[code]
    rows = [worker.measure(code=code, level=level, repeats=1) for level in case.levels]
    assert assess(case=case, rows=rows) == "PASS"
    assert rows[-1]["error"] < rows[0]["error"]
    if code == "P01":
        quadratic, cubic = rows[-1]["samples"][0]["value"]
        assert abs(quadratic / cubic - 1) < 0.001
