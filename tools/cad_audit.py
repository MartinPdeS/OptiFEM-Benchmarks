"""Audit IC02 records with independent primary, import and recovery denominators."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from tools.kicad_corpus import read_rows


def validate_pass(data):
    """Reject archived passes with missing, nonphysical or out-of-budget metrics."""
    if data["stage"] != "passed":
        return
    if not (0 < data["cells"] <= 500000 and data["free"] > 0 and 0 < data["minimum_ratio"] <= 1 + 1e-12):
        raise ValueError("Invalid cells, quality or free count")
    spacing = data["spacing_m"]
    scale = data.get("scale", 1.0)
    if not (0 < spacing < math.inf and 0 < scale <= 1):
        raise ValueError("Invalid grid spacing or scale")
    limit = spacing / (4 * scale)
    if not math.isclose(data.get("deviation_limit_m", limit), limit, rel_tol=1e-12):
        raise ValueError("Changed deviation budget")
    if not (0 < limit < math.inf and 0 < data["reference_W"] < math.inf and 0 < data["power_W"] < math.inf):
        raise ValueError("Invalid geometry or reference power")
    if not math.isclose(abs(data["power_W"] / data["reference_W"] - 1), data["power_error"], abs_tol=1e-13):
        raise ValueError("Inconsistent power balance")
    for key, bound in (
        ("volume_error", 0.01),
        ("area_error", 0.02),
        ("deviation_m", limit),
        ("power_error", 0.01),
        ("imbalance", 1e-8),
        ("error_V", 1e-8),
    ):
        if not 0 <= data[key] <= bound:
            raise ValueError(f"{key} misses acceptance limit")


def reference_ok(row):
    ref = row["reference"]
    return bool(ref["valid"] and ref["maximum_overlap_m3"] == 0)


def audit(imports, preflight, meshes, replays):
    original = {r["sha256"]: r for r in imports}
    if not original or len(original) != len(imports):
        raise ValueError("Expected distinct source hashes")
    eligible = {key for key, row in original.items() if reference_ok(row)}
    current = {r["sha256"]: r for r in preflight}
    if len(current) != len(preflight) or current.keys() != original.keys():
        raise ValueError("The preflight corpus changed")
    for key, row in current.items():
        if row["expected"] != (key in eligible):
            raise ValueError("Independent denominator changed")
    primary = {r["sha256"]: r["mesh"] for r in meshes}
    if len(primary) != len(meshes) or not primary.keys() <= eligible:
        raise ValueError("Duplicate or ineligible mesh")
    for key, case in primary.items():
        if case["sha256"] != key:
            raise ValueError("Mismatched geometry")
        validate_pass(case)
    recovered = set()
    for records in replays:
        seen = set()
        for row in records:
            key = row["sha256"]
            if (
                key in seen
                or key not in primary
                or primary[key]["stage"] != row["primary"]
                or row["primary"] == "passed"
            ):
                raise ValueError("Invalid replay identity")
            if row["stage"] == "passed" and "spacing_m" in primary[key]:
                if not math.isclose(row["spacing_m"], primary[key]["spacing_m"] * row.get("scale", 1.0)):
                    raise ValueError("Changed primary spacing")
            seen.add(key)
            validate_pass(row)
            if row["stage"] == "passed":
                recovered.add(key)
    passed = [v for v in primary.values() if v["stage"] == "passed"]
    return {
        "files": len(original),
        "eligible": len(eligible),
        "import_matches": sum(bool(current[key]["agreement"] and current[key]["accepted"]) for key in eligible),
        "ineligible_accepted": sum(bool(current[key]["accepted"]) for key in original.keys() - eligible),
        "pending": len(eligible) - len(primary),
        "outcomes": dict(Counter(v["stage"] for v in primary.values())),
        "primary_quality_below_0_01": sum(v["minimum_ratio"] < 0.01 for v in passed),
        "additional_distinct_passes": len(recovered),
        "minimum_passes_over_99_percent": 99 * len(eligible) // 100 + 1,
    }


def run(root, output):
    from tools.kicad_corpus import agreement, check

    with output.open("x", encoding="utf-8") as stream:
        for row in read_rows(Path("results/kicad-step/imports.jsonl")):
            path = (root / row["path"]).resolve()
            if not path.is_relative_to(root.resolve()):
                raise ValueError("Invalid STEP location")
            result = check((path, row, "engine"))
            data = {
                "sha256": row["sha256"],
                "expected": reference_ok(row),
                "accepted": "volumes" in result["engine"],
                "error": result["engine"].get("error"),
                "agreement": bool(agreement(result)),
            }
            print(json.dumps(data, allow_nan=False), file=stream, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="KiCad data root to rerun preflight")
    parser.add_argument("--output", type=Path, default=Path("build/preflight.jsonl"))
    args = parser.parse_args()
    if args.root:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        run(args.root, args.output)
    else:
        folder = Path("results/cad-integration")
        study = Path("results/kicad-step")
        print(
            json.dumps(
                audit(
                    read_rows(study / "imports.jsonl"),
                    read_rows(folder / "preflight.jsonl"),
                    read_rows(study / "analytic.jsonl"),
                    [read_rows(folder / f) for f in ("recovery.jsonl", "balanced.jsonl")],
                ),
                indent=2,
            )
        )
