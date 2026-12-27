"""Audit low ratios among IC02 recovery successes independently of primary quality."""

import hashlib
import json
import sys
from pathlib import Path
from tools.industrial_cad import patch
from tools.profile_trials import isolated, read_rows


def tail_rows():
    results = Path("results")
    wins = {}
    for name in (
        "cad-integration/recovery",
        "cad-integration/balanced",
        "profile-trials/trials",
        "profile-trials/trials-follow",
    ):
        for case in read_rows(results / (name + ".jsonl")):
            key = case["sha256"]
            if case["stage"] == "passed" and case["minimum_ratio"] > wins.get(key, {}).get("minimum_ratio", 0):
                wins[key] = case
    return [
        (row, wins[row["sha256"]])
        for row in read_rows(results / "kicad-step/analytic.jsonl")
        if wins.get(row["sha256"], {}).get("minimum_ratio", 1) < 0.01
    ]


def repair(root, row, case, tolerance):
    from OptiFEM.cad_repair import repair_cad
    from OptiFEM.cad_verification import checked_cad_mesh

    path = (root / row["path"]).resolve()
    if not path.is_relative_to(root.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Source changed")
    if b"SPHERICAL_SURFACE" not in path.read_bytes():
        plan = {"curvature": 32, "scale": 0.5, "trim": 4, "minimum_ratio": 0.01}
        return isolated(root, row | {"trial": plan}, 100) | {"trial": plan}
    h = case["spacing_m"] / case.get("scale", 1.0)
    with repair_cad(path=path, feature_size=1e-5, collapse_tolerance=tolerance) as study:
        mesh = checked_cad_mesh(
            cad=study.cad,
            regions={"part-0": list(study.tags)},
            spacing=h / study.cad.unit,
            curvature=32,
            trim_intervals=4,
            max_deviation=h / 4,
            volume_rtol=0.01,
            face_rtol=0.02,
            max_cells=500000,
            minimum_ratio=0.01,
        )
        part = mesh.parts["part-0"]
        return dict(
            **patch(mesh),
            cells=len(mesh.space.cells),
            minimum_ratio=mesh.minimum_ratio,
            spacing_m=h,
            volume_error=part.relative_error,
            area_error=part.worst_face_area_error,
            deviation_m=part.sampled_deviation,
            collapsed=study.collapsed_edges,
            cad_before_m3=study.before[0]["volume_m3"],
            cad_after_m3=study.after[0]["volume_m3"],
        )


if __name__ == "__main__":
    previous = set()
    if len(sys.argv) > 2:
        previous = {r["sha256"] for r in read_rows(Path(sys.argv[2])) if r["stage"] == "passed"}
    for row, case in tail_rows():
        if row["sha256"] in previous:
            continue
        try:
            outcome = repair(Path(sys.argv[1]), row, case, 2e-10 if previous else 1e-9)
        except (ValueError, RuntimeError) as error:
            outcome = {"stage": "rejected", "error": str(error)}
        print(
            json.dumps(outcome | {"sha256": row["sha256"], "before_ratio": case["minimum_ratio"]}, allow_nan=False),
            flush=True,
        )
