"""Reproduce the two additional resolution-only IC02 quality trials."""

import json
import sys
from pathlib import Path
from tools.profile_trials import isolated, low_quality

if __name__ == "__main__":
    archived = Path("results/profile-trials/quality-extra.jsonl")
    keys = {json.loads(line)["sha256"] for line in archived.read_text().splitlines()}
    plan = {"curvature": 32, "scale": 0.5, "trim": 4, "minimum_ratio": 0.01}
    for row in low_quality():
        if row["sha256"] in keys:
            report = isolated(Path(sys.argv[1]), row | {"trial": plan}, 100)
            print(json.dumps(report | {"trial": plan}, allow_nan=False), flush=True)
