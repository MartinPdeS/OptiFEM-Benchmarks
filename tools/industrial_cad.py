"""IC01. Check trusted local STEP/BREP files without redistributing geometry."""

import argparse
import hashlib
import json
import math
import numpy as np
import OptiFEM as fem
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from optifem_benchmarks.meshing import metadata
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

CONTROLS = {"Ball", "MAT", "edge", "face", "face1", "face2", "shell1", "solid", "terrain", "wedge_ok"}
SUFFIXES = {".step", ".stp", ".brep"}


# Hypothetical engineering assignments for an isolated follow-up study.
BONDS = {
    "MODERN_Cooker_1_opened.brep": (
        "ca827c4e184f827564a31f4576c86c0004b712d2b95cef2f3f77c4f9951a6be3",
        [("part-0", "part-1")],
    ),
    "MODERN_Exhaust_1.brep": (
        "ed2ce087aaef8e5ae6dea19cc0ddee072a8c6036ed9800a118487f49862ee02b",
        [("part-0", "part-1"), ("part-1", "part-2")],
    ),
    "MODERN_Refrigerator_1.brep": (
        "35071db6ad3e445916dd032dc64447d7c7f6bc3ff79bf678423e51c1476f4f72",
        [("part-0", "part-1")],
    ),
}


def bonds(path):
    digest, contacts = BONDS[path.name]
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Source changed. Review all contact declarations.")
    return contacts


def corpus():
    root = Path("/usr/share/opencascade/data")
    files = sorted((root / "occ").glob("*.brep")) + sorted((root / "step").glob("*.step"))
    if len(files) != 39:
        raise ValueError("Install the matching occt-misc dataset or provide local paths")
    entries = [("occt-misc", p, "control" if p.stem in CONTROLS else "component") for p in files]
    entries.extend(
        [
            ("freecad-common", Path("/usr/share/freecad/examples/examples/Schenkel.stp"), "component"),
            (
                "kicad-templates",
                Path(
                    "/usr/share/kicad/template/Edgeberry_Cartridge/faceplate/Edgeberry_Hardware_Cartridge_faceplate.step"
                ),
                "component",
            ),
        ]
    )
    return entries


def patch(result):
    mesh = result.space
    nodes = np.unique(mesh.boundary_facets)
    free = len(mesh.points) - len(nodes)
    if not free:
        return {"stage": "no_interior", "free": 0}
    x = mesh.points[:, 0]
    span = np.ptp(x)
    exact = (x - x.min()) / span
    reference = sum(p.cad_volume for p in result.parts.values()) / span**2
    dc = fem.CurrentSolver(mesh=mesh, conductivity=1)
    dc.set_fixed_nodes(nodes=nodes, value=exact[nodes])
    field = dc.solve()
    error = float(max(abs(field.values - exact)))
    power = float(field.dissipated_power)
    balance = float(abs(field.reactions.sum()) / reference)
    relative = float(abs(power / reference - 1))
    passed = error <= 1e-8 and relative <= 0.01 and balance <= 1e-8
    return {
        "stage": "passed" if passed else "patch_failed",
        "free": free,
        "power_W": power,
        "reference_W": float(reference),
        "power_error": relative,
        "imbalance": balance,
        "error_V": error,
    }


def inspect(path, state, bonded=False):
    from OptiFEM.cad_import import checked_import
    from OptiFEM.cad_verification import FitRejected, checked_cad_mesh

    row = {"stage": "import"}

    def save():
        temp = state.with_suffix(".tmp")
        temp.write_text(json.dumps(row, allow_nan=False), encoding="utf-8")
        temp.replace(state)

    save()
    try:
        with checked_import(path=path) as model:
            boxes = np.array([p["bounds_m"] for p in model.after])
            h = math.dist(boxes[:, :3].min(axis=0), boxes[:, 3:].max(axis=0)) / 12
            row.update(
                stage="mesh", solids=len(model.tags), faces=sum(len(p["faces"]) for p in model.after), spacing_m=h
            )
            save()
            regions = {f"part-{i}": [tag] for i, tag in enumerate(model.tags)}
            contacts = bonds(path) if bonded else []
            checked = checked_cad_mesh(
                contacts=contacts,
                cad=model.cad,
                regions=regions,
                spacing=h * 1000,
                volume_rtol=0.01,
                face_rtol=0.02,
                max_deviation=h / 4,
                curvature=24,
                trim_intervals=4,
                max_cells=500000,
            )
            row.update(stage="patch", cells=len(checked.space.cells), minimum_ratio=float(checked.minimum_ratio))
            if bonded:
                row["contact_areas_m2"] = {" / ".join(k): v for k, v in checked.contact_areas.items()}
            parts = checked.parts.values()
            save()
        row.update(patch(checked))
    except FitRejected as exc:
        parts = exc.history[-1].values()
        row.update(stage="fit_rejected", error=str(exc)[:240])
    except (ValueError, RuntimeError, OverflowError) as exc:
        row.update(stage=row["stage"] + "_rejected", error=str(exc).replace(str(path), path.name)[:240])
        save()
        return
    row.update(
        cells=sum(p.tetrahedra for p in parts),
        volume_error=max(p.relative_error for p in parts),
        area_error=max(p.worst_face_area_error for p in parts),
        deviation_m=max(p.sampled_deviation for p in parts),
    )
    save()


def isolated(entry, timeout, bonded=False):
    package, path, category = entry
    row = {
        "source": package,
        "name": path.name,
        "category": category,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    start = perf_counter()
    with TemporaryDirectory() as folder:
        state = Path(folder) / "state.json"
        cmd = [sys.executable, "-m", "tools.industrial_cad", "--worker", str(path.resolve()), str(state)]
        if bonded:
            cmd.append("--bonded-replay")
        try:
            run = subprocess.run(
                cmd,
                capture_output=True,
                timeout=timeout,
                env=dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1"),
            )
            outcome = None if run.returncode == 0 else "worker_failure"
            if outcome:
                row["code"] = run.returncode
                row["error"] = (
                    run.stderr.decode(errors="replace").strip().replace(str(path.resolve()), path.name)[-240:]
                )
        except subprocess.TimeoutExpired:
            outcome = "timeout"
        if state.exists():
            row.update(json.loads(state.read_text(encoding="utf-8")))
        if outcome:
            row.update(stopped_at=row.get("stage", "startup"), stage=outcome)
        row["seconds"] = perf_counter() - start
        return row


def run(entries, output, jobs, timeout, bonded=False):
    import gmsh

    if not entries or not all(p.is_file() and p.suffix.lower() in SUFFIXES for _, p, _ in entries):
        raise ValueError("Supply existing STEP or BREP files")
    if jobs < 1 or timeout < 1:
        raise ValueError("Use positive job and timeout counts")
    if output.exists() and any(output.samefile(p) for _, p, _ in entries):
        raise ValueError("Use a report path distinct from the source geometry")
    report = {
        "protocol": "IC01-bonds" if bonded else "IC01",
        "environment": metadata(os.getenv("CXX", "g++")),
        "gmsh": gmsh.__version__,
        "jobs": jobs,
        "timeout_s": timeout,
        "rows": [],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(lambda entry: isolated(entry, timeout, bonded), entries):
            report["rows"].append(row)
            print(row["name"], row["stage"], round(row["seconds"], 2), flush=True)
            output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--worker", nargs=2, type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--bonded-replay", action="store_true", help="Run the fixed contact sensitivity subset only.")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=20)
    parser.add_argument("--output", type=Path, default=Path("build/industrial-cad.json"))
    args = parser.parse_args()
    if args.worker:
        inspect(*args.worker, bonded=args.bonded_replay)
    else:
        entries = [("local", p, "local") for p in args.paths] if args.paths else corpus()
        if args.bonded_replay:
            if args.paths and any(p.name not in BONDS for p in args.paths):
                parser.error("No verified contact declarations for these paths")
            entries = [e for e in entries if e[1].name in BONDS]
            for _, p, _ in entries:
                bonds(p)
        run(entries, args.output, args.jobs, args.timeout, args.bonded_replay)
