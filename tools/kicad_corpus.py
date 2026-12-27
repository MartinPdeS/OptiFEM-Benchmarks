"""IC02. Two readers on one deterministic, local KiCad STEP sample."""

import argparse
import hashlib
import json
import math
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from itertools import combinations
from pathlib import Path
from statistics import median
from time import perf_counter


def sample(root, count):
    paths = sorted(root.rglob("*.step"), key=lambda p: (p.stat().st_size, p))
    seen = set()
    rows = []
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in seen:
            continue
        rows.append({"path": path.relative_to(root).as_posix(), "sha256": digest, "size": path.stat().st_size})
        seen.add(digest)
        if len(rows) == count:
            return rows
    raise ValueError(f"Only {len(rows)} distinct STEP files")


def read_reference(path):
    import FreeCAD  # noqa: F401
    import Part

    shape = Part.read(str(path))
    solids = shape.Solids
    volumes = sorted(s.Volume * 1e-9 for s in solids)
    valid = (
        bool(solids)
        and shape.isValid()
        and all(s.isClosed() for s in solids)
        and all(math.isfinite(v) and v > 0 for v in volumes)
    )
    overlap = max((a.common(b).Volume * 1e-9 for a, b in combinations(solids, 2)), default=0.0)
    result = {"valid": valid, "volumes": volumes, "faces": len(shape.Faces), "maximum_overlap_m3": overlap}
    if not valid:
        try:
            shape.check()
        except Exception as exc:
            result["diagnostic"] = str(exc).strip().splitlines()[0]
    return result


def read_engine(path):
    from OptiFEM.cad_import import checked_import

    with checked_import(path=path) as model:
        return {
            "volumes": sorted(s["volume_m3"] for s in model.after),
            "faces": sum(len(s["faces"]) for s in model.after),
        }


def check(task):
    path, row, mode = task
    start = perf_counter()
    if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Source changed")
    try:
        if mode == "mesh":
            from tools.industrial_cad import isolated

            data = isolated(("KiCad-5.1.7", path, "component"), timeout=15)
        else:
            data = read_reference(path) if mode == "reference" else read_engine(path)
    except Exception as exc:
        data = {"exception": type(exc).__name__, "error": str(exc).replace(str(path), path.name)[:300]}
    return {**row, mode: data | {"seconds": round(perf_counter() - start, 6)}}


def agreement(row):
    ref = row["reference"]
    engine = row["engine"]
    if not ref.get("valid") or ref.get("maximum_overlap_m3") != 0 or "volumes" not in engine:
        return False
    expected, actual = ref["volumes"], engine["volumes"]
    return (
        len(expected) == len(actual) > 0
        and ref["faces"] == engine["faces"]
        and all(a > 0 and math.isfinite(a) and math.isclose(a, b, rel_tol=1e-5) for a, b in zip(expected, actual))
    )


def eligible(rows):
    if len({r["sha256"] for r in rows}) != len(rows):
        raise ValueError("Duplicate input digest")
    return sorted((r for r in rows if agreement(r)), key=lambda r: r["sha256"])


def report(imports, meshes):
    """Count complete and partial runs with the original denominators."""
    candidates = eligible(imports)
    expected = [r["sha256"] for r in candidates[: len(meshes)]]
    if [r["sha256"] for r in meshes] != expected:
        raise ValueError("Mesh sample differs from eligible digest order")
    outcomes = [r["mesh"] for r in meshes]
    passed = [m for m in outcomes if m.get("stage") == "passed"]
    summary = {
        "files": len(imports),
        "freecad_valid": sum(bool(r["reference"].get("valid")) for r in imports),
        "overlap": sum(r["reference"].get("maximum_overlap_m3", 0) > 0 for r in imports),
        "accepted_import": sum("volumes" in r["engine"] for r in imports),
        "agreement": len(candidates),
        "eligible_untested": len(candidates) - len(meshes),
        "attempts": len(meshes),
        "timeouts_by_stage": dict(Counter(m["stopped_at"] for m in outcomes if m.get("stage") == "timeout")),
        "outcomes": dict(Counter(m.get("stage", "exception") for m in outcomes)),
    }
    if passed:
        summary["passed"] = {
            "cells": sum(m["cells"] for m in passed),
            "min_ratio": min(m["minimum_ratio"] for m in passed),
            "models_below_minimum_ratio": {
                str(threshold): sum(m["minimum_ratio"] < threshold for m in passed)
                for threshold in (0.001, 0.01, 0.05, 0.1)
            },
            "max_volume_error": max(m["volume_error"] for m in passed),
            "max_face_area_error": max(m["area_error"] for m in passed),
            "max_voltage_error_V": max(m["error_V"] for m in passed),
            "max_imbalance": max(m["imbalance"] for m in passed),
            "max_power_error": max(m["power_error"] for m in passed),
            "median_seconds": median(m["seconds"] for m in passed),
        }
    return summary


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["reference", "engine", "mesh", "report"])
    parser.add_argument("root", type=Path, help="Local STEP root, or imports.jsonl for report")
    parser.add_argument("output", type=Path, help="Fresh output path, or mesh results to read for report")
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--count", type=int, default=1000)
    args = parser.parse_args()
    if args.mode == "report":
        print(json.dumps(report(read_rows(args.root), read_rows(args.output)), indent=2))
        return
    if args.count < 1:
        parser.error("Expected positive --count")
    if args.mode == "reference":
        rows = sample(args.root, args.count)
    elif args.prior:
        rows = read_rows(args.prior)
        if args.mode == "mesh":
            rows = eligible(rows)[: args.count]
    else:
        parser.error("Expected --prior for engine or mesh")
    tasks = [((args.root / r["path"]).resolve(), r, args.mode) for r in rows]
    if any(not path.is_relative_to(args.root.resolve()) for path, _, _ in tasks):
        parser.error("Path outside STEP root")
    executor = ThreadPoolExecutor if args.mode == "mesh" else ProcessPoolExecutor
    with executor(max_workers=args.jobs) as pool, args.output.open("x") as stream:
        for record in pool.map(check, tasks):
            print(json.dumps(record, allow_nan=False), file=stream, flush=True)


if __name__ == "__main__":
    main()
