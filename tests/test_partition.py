"""Acoustic baffle measured and cross-method references."""

import pytest
from optifem_benchmarks import worker
from optifem_benchmarks.__main__ import assess
from optifem_benchmarks.cases import CASES


@pytest.mark.parametrize("code", ["B01", "X11"])
def test_partition(code):
    case = CASES[code]
    rows = [worker.measure(code=code, level=n, repeats=1) for n in case.levels]
    frequencies = rows[-1]["samples"][0]["value"]
    assert frequencies == sorted(frequencies) and len(frequencies) == 5
    assert assess(case=case, rows=rows) == "PASS"
