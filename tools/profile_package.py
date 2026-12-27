"""Last package retry using face-specific spacing on the imported STEP model."""

import json
import sys
from pathlib import Path
from tools.profile_trials import isolated, remaining


def package_size(cad, tag):
    m = cad.model
    kind = m.getType(2, tag)
    if kind == "Cylinder":
        lo, hi = m.getParametrizationBounds(2, tag)
        k = m.getCurvature(2, tag, (lo + hi) / 2)[0]
        return min(0.4, 6.28 / (k * 24))
    if kind == "Surface of Revolution":
        return 0.16 if cad.occ.getMass(2, tag) > 10 else 0.013
    return None


if __name__ == "__main__":
    row = next(r for r in remaining() if Path(r["path"]).name == "TO-8-2.step")
    plan = {"curvature": 4, "scale": 0.24, "trim": 6, "package": True, "minimum_ratio": 0.01}
    print(json.dumps(isolated(Path(sys.argv[1]), row | {"trial": plan}, 120) | {"trial": plan}, allow_nan=False))
