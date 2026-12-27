"""Reconcile each recovery with the immutable IC02 cohort and acceptance gates."""

import json
import math
from collections import Counter
from pathlib import Path
from tools.cad_audit import audit, validate_pass
from tools.kicad_corpus import read_rows
from tools.profile_trials import low_quality, remaining

RESULTS = Path("results/profile-trials")


def verify(rows, first, second, *, quality):
    pending = rows
    passed = {}
    for records in (first, second):
        if [r["sha256"] for r in records] != [r["sha256"] for r in pending]:
            raise ValueError("Incomplete, reordered or duplicate trials")
        failures = []
        for original, case in zip(pending, records, strict=True):
            mesh = original["mesh"]
            key = case["sha256"]
            settings = case["trial"]
            if (
                case["primary"] != mesh["stage"]
                or case["timeout_s"] != 60
                or case["curvature"] != settings["curvature"]
                or case["scale"] != settings["scale"]
            ):
                raise ValueError("Trial setup changed")
            if case["stage"] != "passed":
                failures.append(original)
                continue
            validate_pass(case)
            if "spacing_m" in mesh and not math.isclose(case["spacing_m"], mesh["spacing_m"] * case["scale"]):
                raise ValueError("Changed original spacing")
            if quality and (settings.get("minimum_ratio") != 0.01 or case["minimum_ratio"] < 0.01):
                raise ValueError("Missing or violated quality floor")
            passed[key] = case
        pending = failures
    return passed, [row["path"] for row in pending]


def summary():
    base = Path("results/kicad-step")
    integration = Path("results/cad-integration")
    original = [read_rows(integration / (name + ".jsonl")) for name in ("balanced", "recovery")]
    study = audit(
        read_rows(base / "imports.jsonl"),
        read_rows(integration / "preflight.jsonl"),
        read_rows(base / "analytic.jsonl"),
        original,
    )
    previous = study["outcomes"]["passed"] + study["additional_distinct_passes"]
    output = {"eligible": study["eligible"], "primary": study["outcomes"]["passed"], "previous": previous}
    for name, rows in [("trials", remaining()), ("quality", low_quality())]:
        first, second = [read_rows(RESULTS / (name + suffix + ".jsonl")) for suffix in ("", "-follow")]
        wins, still = verify(rows, first, second, quality=name == "quality")
        output[name] = {
            "cohort": len(rows),
            "first": dict(Counter(r["stage"] for r in first)),
            "second": dict(Counter(r["stage"] for r in second)),
            "passes": len(wins),
            "below_floor": sum(r["minimum_ratio"] < 0.01 for r in wins.values()),
            "remaining": still,
        }
        if name == "quality":
            output[name].update(
                original_cells=sum(r["mesh"]["cells"] for r in rows if r["sha256"] in wins),
                final_cells=sum(r["cells"] for r in wins.values()),
            )
    quality = output["quality"]
    outstanding = {r["sha256"]: r for r in low_quality() if r["path"] in quality["remaining"]}
    led = json.loads((integration / "led.json").read_text())
    extra = read_rows(RESULTS / "quality-extra.jsonl") + [led["rows"][-1] | {"sha256": led["sha256"]}]
    for item in extra:
        validate_pass(item)
        row = outstanding.pop(item["sha256"])
        if (
            item["stage"] != "passed"
            or item["minimum_ratio"] < 0.01
            or not math.isclose(item["spacing_m"], row["mesh"]["spacing_m"] * item.get("scale", 1.0))
        ):
            raise ValueError("Invalid quality follow-up")
        quality["original_cells"] += row["mesh"]["cells"]
        quality["final_cells"] += item["cells"]
    quality["extra"] = len(extra)
    quality["remaining"] = [r["path"] for r in outstanding.values()]
    (package,) = read_rows(RESULTS / "package.jsonl")
    (prior,) = read_rows(RESULTS / "package-first.jsonl")
    if prior["sha256"] != package["sha256"] or prior["stage"] != "timeout":
        raise ValueError("Missing package timeout")
    validate_pass(package)
    paths = {r["sha256"]: r["path"] for r in remaining()}
    if package["stage"] != "passed" or package["minimum_ratio"] < 0.01 or not package["trial"].get("package"):
        raise ValueError("Invalid package trial")
    output["trials"]["remaining"].remove(paths[package["sha256"]])
    output["trials"]["package_extra"] = 1
    output["ever_passed"] = previous + output["trials"]["passes"] + 1
    # Compare distinct SHA sets after all budget checks. Count only passes
    # whose own quality metric clears the floor.
    primary = read_rows(base / "analytic.jsonl")
    accepted = {r["sha256"] for r in primary if r["mesh"]["stage"] == "passed" and r["mesh"]["minimum_ratio"] >= 0.01}
    eligible = {r["sha256"] for r in primary}
    for batch in [*original, extra, [package]] + [
        read_rows(RESULTS / (n + ".jsonl"))
        for n in ("trials", "trials-follow", "quality", "quality-follow", "tail", "tail-follow")
    ]:
        for case in batch:
            validate_pass(case)
            if case["stage"] == "passed" and case["minimum_ratio"] >= 0.01:
                accepted.add(case["sha256"])
    if not accepted <= eligible or accepted != {
        r["sha256"] for r in primary if r["path"] not in output["trials"]["remaining"]
    }:
        raise ValueError("Quality pass set differs from eligible recovery set")
    output["ever_passed_with_floor"] = len(accepted)
    return output


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2, allow_nan=False))
