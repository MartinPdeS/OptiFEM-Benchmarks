"""Re-run the three IC01 geometric fit rejections with measured curvature retries."""

import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from time import perf_counter


def followup(only=None, timeout=270):
    from OptiFEM.cad_verification import FitRejected, fit_imported_cad
    from tools.industrial_cad import patch

    rows = []
    for row in json.loads(Path("results/industrial-cad/run.json").read_text())["rows"]:
        if row["stage"] != "fit_rejected" or row["category"] != "component":
            continue
        name = row["name"]
        if only is None:
            try:
                worker = subprocess.run(
                    [sys.executable, "-m", "tools.fit_followup", name],
                    timeout=timeout,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                entry = json.loads(worker.stdout.splitlines()[-1])
            except subprocess.TimeoutExpired:
                entry = {"name": name, "stage": "timeout", "limit_s": timeout}
            rows.append(entry)
            print(entry, flush=True)
            continue
        if only != name:
            continue
        path = Path("/usr/share/opencascade/data") / ("occ" if name.endswith(".brep") else "step") / name
        if sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError("File differs from IC01")
        h = row["spacing_m"]
        start = perf_counter()
        out = {"name": name}
        try:
            fit = fit_imported_cad(
                path=path,
                part_names=[f"part-{i}" for i in range(row["solids"])],
                spacing=h,
                curvature=24,
                trim_intervals=4,
                max_passes=4,
                retry="measured",
                volume_rtol=0.01,
                face_rtol=0.02,
                max_deviation=h / 4,
                max_cells=500000,
            )
            result = fit.result
            out.update(
                curvature=fit.curvature_history,
                cells=len(result.space.cells),
                minimum_ratio=float(result.minimum_ratio),
                **patch(result),
            )
        except (FitRejected, ValueError, RuntimeError) as exc:
            out.update(stage="rejected", reason=str(exc)[:280])
        out["seconds"] = perf_counter() - start
        rows.append(out)
        print(json.dumps(out, allow_nan=False), flush=True)
    return rows


if __name__ == "__main__":
    if len(sys.argv) > 1:
        followup(sys.argv[1])
        sys.exit(0)
    Path("results/physics-goals/fit.json").write_text(json.dumps(followup(), allow_nan=False, indent=2) + "\n")
