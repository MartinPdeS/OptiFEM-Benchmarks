"""Reproduce the short-edge LED repair from the independent KiCad corpus."""

import argparse
import hashlib
import json
from pathlib import Path
from tools.industrial_cad import patch
from tools.kicad_corpus import read_rows


def evaluate(root):
    from OptiFEM.cad_repair import repair_cad
    from OptiFEM.cad_verification import checked_cad_mesh

    entry = next(
        r
        for r in read_rows(Path("results/kicad-step/analytic.jsonl"))
        if r["path"] == "LED_THT.3dshapes/LED_D5.0mm_FlatTop.step"
    )
    path = root / entry["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError("Source differs from IC02")
    h = entry["mesh"]["spacing_m"]
    rows = []
    for threshold in (None, 1e-9):
        with repair_cad(path=path, feature_size=1e-5, collapse_tolerance=threshold) as study:
            result = checked_cad_mesh(
                cad=study.cad,
                regions={"part-0": list(study.tags)},
                spacing=h / study.cad.unit,
                trim_intervals=4,
                max_deviation=h / 4,
                curvature=24,
                volume_rtol=0.01,
                face_rtol=0.02,
                max_cells=500000,
                minimum_ratio=0.01 if threshold else 0,
            )
            part = result.parts["part-0"]
            rows.append(
                {
                    "collapse_tolerance_m": threshold,
                    "collapsed": study.collapsed_edges,
                    "cad_before_m3": study.before[0]["volume_m3"],
                    "cad_after_m3": study.after[0]["volume_m3"],
                    "shortest_edge_m": min(study.after[0]["edge_lengths_m"]),
                    "faces": len(study.after[0]["faces"]),
                    "cells": len(result.space.cells),
                    "spacing_m": h,
                    "minimum_ratio": result.minimum_ratio,
                    "below_0_01": int((result.space.cell_quality < 0.01).sum()),
                    "volume_error": part.relative_error,
                    "area_error": part.worst_face_area_error,
                    "deviation_m": part.sampled_deviation,
                    **patch(result),
                }
            )
    return {"path": entry["path"], "sha256": entry["sha256"], "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(evaluate(parser.parse_args().root), allow_nan=False, indent=2))
