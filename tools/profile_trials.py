"""Follow-up to IC02 on all outstanding files. Preserve previous denominators."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tools.cad_recovery import isolated
from tools.kicad_corpus import read_rows


def remaining():
    base = Path("results/cad-integration")
    won = {
        r["sha256"]
        for name in ("balanced", "recovery")
        for r in read_rows(base / (name + ".jsonl"))
        if r["stage"] == "passed"
    }
    return [
        r
        for r in read_rows(Path("results/kicad-step/analytic.jsonl"))
        if r["mesh"]["stage"] != "passed" and r["sha256"] not in won
    ]


def trial(data, primary):
    if b"CONICAL_SURFACE" in data and b"SURFACE_OF_REVOLUTION" in data:
        if b"SPHERICAL_SURFACE" in data:
            return {"curvature": 22, "scale": 0.18, "trim": 5, "profile": 3}
        return {"curvature": 21, "scale": 0.24, "trim": 5, "profile": 3}
    if primary.get("deviation_m", 0) > primary.get("spacing_m", 0) / 4:
        return {"curvature": 24, "scale": 1, "trim": 4}
    if primary["stage"] == "worker_failure":
        return {"curvature": 18, "scale": 0.65, "trim": 3}
    return {"curvature": 32, "scale": 1, "trim": 4}


def low_quality():
    rows = read_rows(Path("results/kicad-step/analytic.jsonl"))
    return [r for r in rows if r["mesh"]["stage"] == "passed" and r["mesh"]["minimum_ratio"] < 0.01]


def next_trial(data, case):
    if case["primary"] == "passed":
        return {"curvature": 24, "scale": 0.8, "trim": 4, "rim_ratio": 16, "minimum_ratio": 0.01}
    if b"SURFACE_OF_REVOLUTION" in data and b"TOROIDAL_SURFACE" not in data:
        return {"curvature": 21, "scale": 0.24, "trim": 6, "profile": 3}
    if case["stage"] == "timeout":
        return {"curvature": 12, "scale": 0.24, "trim": 2}
    return {"curvature": 29, "scale": 0.4, "trim": 5}


def followup(rows, source):
    batch = read_rows(source)
    if [r["sha256"] for r in batch] != [r["sha256"] for r in rows[: len(batch)]]:
        raise ValueError("Changed source order")
    return [
        row | {"follow": case} for row, case in zip(rows[: len(batch)], batch, strict=True) if case["stage"] != "passed"
    ]


def run(root, row):
    path = (root / row["path"]).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Invalid source path")
    plan = trial(path.read_bytes(), row["mesh"])
    if row["mesh"]["stage"] == "passed":
        plan = {"curvature": 24, "scale": 1, "trim": 4, "rim_ratio": 28, "minimum_ratio": 0.01}
    if "follow" in row:
        plan = next_trial(path.read_bytes(), row["follow"])
    return isolated(root, row | {"trial": plan}, 60) | {"trial": plan}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--quality", action="store_true")
    parser.add_argument("--follow", type=Path)
    args = parser.parse_args()
    rows = low_quality() if args.quality else remaining()
    if args.follow:
        rows = followup(rows, args.follow)
    if args.output.exists():
        saved = read_rows(args.output)
        if [r["sha256"] for r in saved] != [r["sha256"] for r in rows[: len(saved)]]:
            raise ValueError("Unexpected history")
        rows = rows[len(saved) :]
    with args.output.open("a") as stream, ThreadPoolExecutor(args.jobs) as pool:
        for record in pool.map(lambda row: run(args.root, row), rows):
            print(json.dumps(record, allow_nan=False), file=stream, flush=True)
            print(record["sha256"][:8], record["stage"], round(record["seconds"], 1), flush=True)
