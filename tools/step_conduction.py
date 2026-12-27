"""Rebuild accepted single bodies, impose an affine voltage and test electrical power."""

import hashlib
import json
import numpy as np
import sys
from OptiFEM.cad_verification import fit_imported_cad
from OptiFEM.mixed import ConstrainedSystem
from pathlib import Path


def solve(path, record):
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError(f"Different source file for {path.name}")
    h = record["spacing_m"]
    fit = fit_imported_cad(
        path=path,
        part_names=["body"],
        spacing=h,
        volume_rtol=0.01,
        face_rtol=0.02,
        max_deviation=h / 4,
        curvature=record["resolutions"][-1],
        max_cells=500000,
        max_passes=1,
        trim_intervals=record.get("trim_intervals"),
    )
    mesh = fit.result.space
    if len(mesh.cells) != record["history"][-1]["tetrahedra"]:
        raise ValueError("Meshing changed on replay")
    ids = np.unique(mesh.boundary_facets)
    x = mesh.points[:, 0]
    length = float(np.ptp(x))
    voltage = (x - x.min()) / length
    free = len(x) - len(ids)
    if not free:
        return {"stage": "boundary_only", "free": 0}
    matrix = mesh.stiffness()
    system = ConstrainedSystem(matrix=matrix, dofs=ids, values=voltage[ids])
    field = system.solve(rhs=np.zeros(len(voltage)))
    power = float(field.values @ field.residual)
    exact = fit.result.parts["body"].cad_volume / length**2
    return {
        "stage": "solved",
        "free": free,
        "power_W": power,
        "exact_W": exact,
        "power_error": abs(power / exact - 1),
        "max_voltage_error_V": float(abs(field.values - voltage).max()),
        "normalized_imbalance": float(abs(field.residual[ids].sum()) / exact),
    }


if __name__ == "__main__":
    for line in Path(sys.argv[2]).read_text().splitlines():
        record = json.loads(line)
        if record["stage"] == "verified":
            path = Path(sys.argv[1]) / record["name"]
            try:
                result = solve(path, record)
            except (RuntimeError, ValueError) as error:
                result = {"stage": "failed", "error": str(error)}
            print(json.dumps({"name": path.name, **result}, allow_nan=False), flush=True)
