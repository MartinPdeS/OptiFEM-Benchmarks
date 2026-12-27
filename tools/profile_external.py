"""Replay both IC03 face-area misses using the public file-based recovery API."""

import hashlib
import json
import sys
from pathlib import Path
from tools.kicad_corpus import read_rows


def retry(root, row):
    from OptiFEM.cad_verification import FitRejected, fit_imported_cad
    from tools.industrial_cad import patch

    path = root / row["name"]
    if (
        not path.resolve().is_relative_to(root.resolve())
        or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]
    ):
        raise ValueError("Source changed")
    h = row["mesh"]["spacing_m"]
    try:
        fit = fit_imported_cad(
            path=path,
            part_names=["part-0"],
            spacing=h,
            volume_rtol=0.01,
            face_rtol=0.02,
            max_deviation=h / 4,
            curvature=24,
            trim_intervals=4,
            max_passes=3,
            retry="profile",
            max_cells=500000,
        )
    except FitRejected as error:
        return {
            "stage": "fit_rejected",
            "error": str(error),
            "area_history": [x["part-0"].worst_face_area_error for x in error.history],
        }
    mesh = fit.result
    part = mesh.parts["part-0"]
    return dict(
        **patch(mesh),
        cells=len(mesh.space.cells),
        minimum_ratio=mesh.minimum_ratio,
        spacing_m=h,
        spacing_history=fit.spacing_history_m,
        curvature=fit.curvature_history,
        volume_error=part.relative_error,
        area_error=part.worst_face_area_error,
        deviation_m=part.sampled_deviation,
        area_history=[x["part-0"].worst_face_area_error for x in fit.history],
    )


if __name__ == "__main__":
    for row in read_rows(Path("results/assembly-corpus/checks.jsonl")):
        if row["mesh"]["stage"] == "fit_rejected":
            print(
                json.dumps(
                    dict(name=row["name"], sha256=row["sha256"], **retry(Path(sys.argv[1]), row)), allow_nan=False
                ),
                flush=True,
            )
