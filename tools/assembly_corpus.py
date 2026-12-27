"""IC03. External assembly import, geometry comparison and one-shot linear checks."""

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.request import urlopen

ARCHIVE = Path(__file__).resolve().parents[1] / "results" / "assembly-corpus"


def fetch(root):
    """Populate an empty study directory. Check all digests before processing."""
    root.mkdir(parents=True, exist_ok=False)
    for row in json.loads((ARCHIVE / "manifest.json").read_text()):
        url = row["source"]
        if url.startswith("https://raw.githubusercontent.com/"):
            with urlopen(url, timeout=60) as response:
                data = response.read()
        elif url.startswith("gmsh-4.15.2/"):
            data = (Path(sys.prefix) / url.split("/", 1)[1]).read_bytes()
        else:
            raise ValueError("Unexpected source")
        if hashlib.sha256(data).hexdigest() != row["sha256"] or Path(row["name"]).name != row["name"]:
            raise ValueError("Source changed")
        (root / row["name"]).write_bytes(data)


def entries(root):
    for row in json.loads((ARCHIVE / "manifest.json").read_text()):
        path = root / row["name"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Content changed for {path.name}")
        yield path, row


def reference(path):
    import FreeCAD  # noqa: F401
    import Part

    shape = Part.read(str(path))
    solids = shape.Solids
    volumes = sorted(s.Volume * 1e-9 for s in solids)
    return {
        "volumes_m3": volumes,
        "faces": len(shape.Faces),
        "valid": bool(volumes)
        and shape.isValid()
        and all(s.isClosed() for s in solids)
        and all(math.isfinite(v) and v > 0 for v in volumes),
    }


def engine(path):
    from OptiFEM.cad_import import checked_import

    with checked_import(path=path) as model:
        return {
            "volumes_m3": sorted(p["volume_m3"] for p in model.after),
            "faces": sum(len(p["faces"]) for p in model.after),
        }


def bonded_trial(path, divisions=12):
    """Separate what-if study for small assemblies with perfectly bonded interfaces."""
    from dataclasses import asdict
    from OptiFEM.cad_contacts import classify_contacts
    from OptiFEM.cad_import import checked_import
    from OptiFEM.cad_verification import checked_cad_mesh
    from tools.industrial_cad import patch

    with checked_import(path=path) as model:
        names = {f"part-{i}": tag for i, tag in enumerate(model.tags)}
        pairs = classify_contacts(cad=model.cad, parts=names)
        bounds = [part["bounds_m"] for part in model.after]
        h = (
            math.dist([min(b[i] for b in bounds) for i in range(3)], [max(b[i] for b in bounds) for i in range(3, 6)])
            / divisions
        )
    data = {"contacts": [asdict(pair) for pair in pairs], "spacing_m": h}
    bonds = [p.parts for p in pairs if p.kind == "face" and p.area_m2 > 0]
    try:
        with checked_import(path=path) as model:
            if model.tags != tuple(names.values()):
                raise ValueError("Solid order changed on replay")
            mesh = checked_cad_mesh(
                cad=model.cad,
                regions={n: [tag] for n, tag in names.items()},
                contacts=bonds,
                spacing=h * 1000,
                curvature=24,
                volume_rtol=0.01,
                face_rtol=0.02,
                max_deviation=h / 4,
                max_cells=500000,
            )
        data.update(
            cells=len(mesh.space.cells),
            minimum_ratio=float(mesh.minimum_ratio),
            volume_error=max(p.relative_error for p in mesh.parts.values()),
            area_error=max(p.worst_face_area_error for p in mesh.parts.values()),
            deviation_m=max(p.sampled_deviation for p in mesh.parts.values()),
            mesh_areas_m2={"/".join(k): v for k, v in mesh.contact_areas.items()},
        )
        data.update(patch(mesh))
    except (ValueError, RuntimeError) as exc:
        data.update(stage="rejected", detail=str(exc)[:300])
    return data


def worker(mode, path, target):
    try:
        result = {
            "reference": reference,
            "engine": engine,
            "bonded": bonded_trial,
            "refine": lambda p: bonded_trial(p, 60),
        }[mode](path)
    except Exception as exc:
        result = {"exception": type(exc).__name__, "detail": str(exc).replace(str(path), path.name)[:300]}
    target.write_text(json.dumps(result, allow_nan=False))


def isolated(mode, path, budget):
    start = perf_counter()
    with TemporaryDirectory() as work:
        state = Path(work) / "state.json"
        try:
            run = subprocess.run(
                [sys.executable, "-m", "tools.assembly_corpus", mode, str(path), str(state), "--worker"],
                capture_output=True,
                timeout=budget,
                env=dict(os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1"),
            )
            data = (
                json.loads(state.read_text())
                if run.returncode == 0
                else {"exception": "worker_failure", "code": run.returncode}
            )
        except subprocess.TimeoutExpired:
            data = {"exception": "timeout"}
    return data | {"seconds": round(perf_counter() - start, 6)}


def eligibility(row):
    ref = row["reference"]
    measured = row["engine"]
    if not ref.get("valid"):
        return "reference_unverified"
    if "volumes_m3" not in measured:
        return "import_unverified"
    expected, actual = ref["volumes_m3"], measured["volumes_m3"]
    if len(expected) != len(actual) or not expected or ref["faces"] != measured["faces"]:
        return "topology_mismatch"
    if not all(math.isclose(a, b, rel_tol=1e-5) for a, b in zip(expected, actual)):
        return "volume_mismatch"
    return "eligible"


def attempt(path, row):
    reason = eligibility(row)
    if reason != "eligible":
        return {"stage": reason}
    from tools.industrial_cad import isolated

    result = isolated(("IC03", path, "assembly" if len(row["engine"]["volumes_m3"]) > 1 else "single"), 15)
    return {k: v for k, v in result.items() if k not in ("name", "sha256", "source")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("reference", "engine", "mesh", "fetch", "bonded", "refine"))
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--prior", type=Path)
    args = parser.parse_args()
    if args.mode == "fetch":
        fetch(args.root)
        return
    if not args.output:
        parser.error("Provide an output path")
    if args.worker:
        worker(args.mode, args.root, args.output)
        return
    if args.mode != "reference" and not args.prior:
        parser.error("Provide --prior")
    prior = {r["sha256"]: r for r in map(json.loads, args.prior.read_text().splitlines())} if args.prior else {}
    with args.output.open("x") as stream:
        for path, entry in entries(args.root):
            row = prior[entry["sha256"]] if args.mode != "reference" else entry
            if args.mode in ("bonded", "refine"):
                if args.mode == "refine" and entry["name"] != "Simple door.step":
                    continue
                if eligibility(row) != "eligible" or not 2 <= len(row["engine"]["volumes_m3"]) <= 4:
                    continue
                data = isolated(args.mode, path, 30)
                row = entry
            elif args.mode == "mesh":
                data = attempt(path, row)
            else:
                data = isolated(args.mode, path, 18)
            print(json.dumps(row | {args.mode: data}, allow_nan=False), file=stream, flush=True)


if __name__ == "__main__":
    main()
