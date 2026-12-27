"""One isolated process per local trusted STEP input, no repair or inferred bonds."""

import hashlib
import json
import subprocess
import sys
from dataclasses import asdict
from math import dist
from OptiFEM.cad_import import checked_import
from OptiFEM.cad_verification import FitRejected, checked_cad_mesh, fit_imported_cad
from pathlib import Path


def inspect(path, preflight):
    report = {"stage": "import"}
    try:
        with checked_import(path=path) as model:
            report.update(
                parts=len(model.after),
                faces=sum(len(p["faces"]) for p in model.after),
                volume_m3=sum(p["volume_m3"] for p in model.after),
            )
            if preflight:
                return report | {"stage": "accepted", "poles": sum(len(p["pole_edges"]) for p in model.after)}
            if len(model.after) > 1:
                return report | {"stage": "assembly"}
            report["stage"] = "mesh"
            box = model.after[0]["bounds_m"]
            h = dist(box[:3], box[3:]) / 12
            result = checked_cad_mesh(
                cad=model.cad,
                regions={"body": list(model.tags)},
                spacing=h * 1000,
                volume_rtol=0.01,
                face_rtol=0.02,
                max_deviation=h / 4,
                curvature=16,
                max_cells=500000,
            )
            report.update(stage="verified", cells=len(result.space.cells), minimum_ratio=float(result.minimum_ratio))
    except (ValueError, RuntimeError) as exc:
        report["error"] = str(exc).replace(str(path), path.name)[:300]
    return report


def fit(path, trim, fine):
    try:
        with checked_import(path=path) as model:
            if len(model.after) != 1:
                return {"stage": "assembly"}
            box = model.after[0]["bounds_m"]
            h = dist(box[:3], box[3:]) / 12
        if fine:
            h /= 4
        run = fit_imported_cad(
            path=path,
            part_names=["body"],
            spacing=h,
            volume_rtol=0.01,
            face_rtol=0.02,
            max_deviation=h / 4,
            curvature=22 if trim or fine else 16,
            trim_intervals=5 if trim else None,
            max_cells=500000,
            max_passes=3,
            retry="measured",
        )
        return {
            "stage": "verified",
            "resolutions": run.curvature_history,
            **({"trim_intervals": 5} if trim else {}),
            "minimum_ratio": run.result.minimum_ratio,
            "spacing_m": h,
            "history": [asdict(row["body"]) for row in run.history],
        }
    except FitRejected as e:
        return {"stage": "rejected", "error": str(e), "history": [asdict(row["body"]) for row in e.history]}
    except (ValueError, RuntimeError) as e:
        return {"stage": "rejected", "error": str(e).replace(str(path), path.name)[:300]}


def suite(folder):
    for path in sorted(folder.glob("*")):
        if path.suffix.lower() not in {".step", ".stp"}:
            continue
        row = {"name": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        try:
            run = subprocess.run(
                [sys.executable, "-m", "tools.external_step", str(path), *sys.argv[2:]],
                capture_output=True,
                timeout=90 if "--fit" in sys.argv else 60 if "--preflight" in sys.argv else 20,
                check=True,
            )
            row.update(json.loads(run.stdout.splitlines()[-1]))
        except subprocess.TimeoutExpired:
            row["stage"] = "timeout"
        except subprocess.CalledProcessError as e:
            row.update(stage="worker_failure", code=e.returncode)
        print(json.dumps(row, allow_nan=False), flush=True)


if __name__ == "__main__":
    target = Path(sys.argv[1])
    if target.is_dir():
        suite(target)
    else:
        print(
            json.dumps(
                fit(target, "--trim" in sys.argv, "--fine" in sys.argv)
                if "--fit" in sys.argv
                else inspect(target, "--preflight" in sys.argv),
                allow_nan=False,
            )
        )
