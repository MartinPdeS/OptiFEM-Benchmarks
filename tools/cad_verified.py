"""CI04 automated acceptance against the CI01–03 geometry and power references."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from tools.cad_import import CASES, FORMATS, export, fem, topology


def run(folder):
    from OptiFEM.cad_verification import fit_imported_cad

    folder.mkdir(exist_ok=True, parents=True)
    rows = []
    for case, (area, _, count, chi) in CASES.items():
        export(case, folder)
        for fmt in FORMATS:
            fit = fit_imported_cad(
                path=folder / f"{case}.{fmt}",
                part_names=[f"part-{i}" for i in range(count)],
                spacing=0.45e-3,
                volume_rtol=0.01,
                face_rtol=0.01,
                max_deviation=5e-6,
                curvature=12,
                max_passes=4,
                max_cells=100000,
            )
            m = fit.result.space
            stats = topology(m.points, m.cells)
            dc = fem.CurrentSolver(mesh=m, conductivity=1)
            dc.set_voltage(boundary="z_min", voltage=0)
            dc.set_voltage(boundary="z_max", voltage=1)
            field = dc.solve()
            power = float(field.dissipated_power)
            rows.append(
                {
                    "case": case,
                    "format": fmt,
                    "expected_chi": chi,
                    "parts": count,
                    "history": [{k: asdict(v) for k, v in level.items()} for level in fit.history],
                    "curvature": fit.curvature,
                    "cells": len(m.cells),
                    "minimum_ratio": fit.result.minimum_ratio,
                    "power_W": power,
                    "reference_W": area * 1e-3,
                    "imbalance_A": float(abs(field.reactions.sum())),
                    **stats,
                }
            )
    (folder / "verified.json").write_text(json.dumps(rows, allow_nan=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=Path("build/verified"))
    run(parser.parse_args().folder)
