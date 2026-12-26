"""Measure one refinement in a fresh interpreter."""

import json
import numpy as np
import sys
from .cases import CASES, evaluate
from pathlib import Path
from time import perf_counter


def measure(*, code, level, repeats):
    """Time complete evaluations in seconds and retain the worst relative error."""
    samples = []
    capture = {}
    for iteration in range(repeats):
        start = perf_counter()
        value, reference = evaluate(
            code=code,
            level=level,
            capture=capture if iteration == repeats - 1 and level == CASES[code].levels[-1] else None,
        )
        seconds = perf_counter() - start
        values = np.atleast_1d(value)
        targets = np.atleast_1d(reference)
        if (
            values.shape != targets.shape
            or not np.isfinite(values).all()
            or not np.isfinite(targets).all()
            or (targets == 0).any()
        ):
            raise ValueError("Invalid benchmark values or targets")
        samples.append(
            {
                "seconds": seconds,
                "value": values.real.tolist(),
                "imaginary": values.imag.tolist(),
                "reference": targets.real.tolist(),
                "reference_imaginary": targets.imag.tolist(),
                "error": float(np.max(abs(values / targets - 1))),
            }
        )
    peak = None
    if sys.platform in ("darwin", "linux"):
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    return {
        "level": level,
        "spatial": {key: value.tolist() if isinstance(value, np.ndarray) else value for key, value in capture.items()},
        "runtime_versions": {
            name: getattr(sys.modules[name], "__version__", None)
            for name in ("OptiFEM", "gmsh", "PyFiberModes", "PyMieSim", "MomentRT", "scipy")
            if name in sys.modules
        },
        "samples": samples,
        "peak_bytes": peak,
        "error": max(s["error"] for s in samples),
    }


if __name__ == "__main__":
    _, code, level, repeats, path = sys.argv
    Path(path).write_text(json.dumps(measure(code=code, level=int(level), repeats=int(repeats)), allow_nan=False))
