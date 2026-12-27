"""Generate Markdown from a pair of archived M01–M03 runs."""

import json
import math
import sys
from optifem_benchmarks.meshing import LEVELS, checks
from pathlib import Path
from statistics import median


def observations(rows):
    """Report worst counts over all grids and errors at the declared resolution."""
    fine = rows[-1]
    units = "m²" if fine["case"] == "M01" else "m³"
    data = {
        "orientation": (str(max(r["invalid"] for r in rows)), "0 nonpositive cells"),
        "incidence": (str(max(r["duplicates"] + r["nonmanifold"] + r["interior_free"] for r in rows)), "0 defects"),
        "measure": (f"{max(r['measure_error'] for r in rows):.3g}", f"≤ 1e-10 {units}"),
        "transfer": (f"{max(r['material_drift'] for r in rows):.3g}", f"≤ 1e-10 {units}"),
        "repeatability": (str(sum(not r["repeatable"] for r in rows)), "0 inconsistent levels"),
        "solution": (f"{rows[0]['relative_rms']:.3%} → {fine['relative_rms']:.3%}", "decreases to ≤ 3%"),
    }
    if fine["case"] == "M03":
        data["sphere_volume"] = (f"{fine['relative_volume_error']:.3%}", "≤ 5%")
        error = fine["centroid_error_m"]
        data["sampled_radius"] = ("missing" if error is None else f"{error:.5g}", "≤ 0.012 m")
    return data


def summary(before, after):
    """Report exactly matched levels, retaining orientation and accuracy failures."""
    if before["protocol"] != 1 or after["protocol"] != 1:
        raise ValueError("Both runs must use protocol 1")
    reports = before, after
    expected = [(case, n) for case, levels in LEVELS.items() for n in levels]
    for report in reports:
        if [(row["case"], row["n"]) for row in report["rows"]] != expected:
            raise ValueError("Missing or reordered mesh levels")
        for case in LEVELS:
            if checks([row for row in report["rows"] if row["case"] == case]) != report["checks"][case]:
                raise ValueError(f"{case} checklist is inconsistent with its data")
    lines = ["# Mesh study · paired results", "", "[Study protocol and reproduction](README.md)", ""]
    for title, report in zip(("Baseline", "Candidate"), reports, strict=True):
        env = report["environment"]
        lines.append(f"* {title} uses OptiFEM {env['engine_version']} at `{env['engine_commit']}`.")
    lines += [
        "",
        "## Validation",
        "",
        "Counts and absolute measure errors show the worst grid. Solution errors compare the coarsest and finest grids. Sphere errors use the finest background grid.",
        "",
        "| Case | Gate | Target | Before | After |",
        "|---|---|---|---:|---:|",
    ]
    marks = ["❌", "✅"]
    passed = regressions = total = 0
    for case in LEVELS:
        baseline, candidate = [observations([r for r in report["rows"] if r["case"] == case]) for report in reports]
        for gate, first in before["checks"][case].items():
            last = after["checks"][case][gate]
            current, target = candidate[gate]
            lines.append(
                f"| {case} | {gate.replace('_', ' ')} | {target} | {marks[first]} {baseline[gate][0]} | {marks[last]} {current} |"
            )
            total += 1
            passed += last
            regressions += first and not last
    lines += [
        "",
        f"Of {total} gates, {passed} passed and {total - passed} failed on the candidate. "
        f"{regressions} changed from pass to fail. No inconclusive gates.",
        "",
        "See the [native stage profile](README.md#native-stage-profile-and-final-rerun) for fitting and labeling costs. ⚪ Direct COMSOL comparison remains untested.",
        "",
        "## Finest grids",
        "",
        "Mesh generation in ms shows the median [min, max]. RSS in MiB covers the entire worker.",
        "",
        "| Case | Run | Nodes | Cells | Nonpositive | q min | q p1 | q p5 | q p50 | Mesh ms | RSS | RMS error |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    finest = [
        (run, row)
        for pair in zip(before["rows"], after["rows"], strict=True)
        if pair[0]["n"] == LEVELS[pair[0]["case"]][-1]
        for run, row in zip(("Before", "After"), pair, strict=True)
    ]
    for run, row in finest:
        times = [draw["mesh"] * 1000 for draw in row["seconds"]]
        rss = f"{row['peak_bytes'] / 2**20:.1f}" if row["peak_bytes"] is not None else "—"
        quality = " | ".join(f"{q:.4g}" for q in row["quality"])
        lines.append(
            f"| {row['case']} | {run} | {row['nodes']} | {row['elements']} | {row['invalid']} | "
            f"{quality} | {median(times):.3f} [{min(times):.3f}, {max(times):.3f}] | {rss} | {row['relative_rms']:.4%} |"
        )
    lines += [
        "",
        "## Stage medians at the finest grids",
        "",
        "Each column uses milliseconds. Geometry setup is separate from mesh generation. "
        "On M03 the mesh timer includes fitting. The shared machine had variable background load, "
        "so timing differences cannot establish a speedup.",
        "",
        "| Case | Run | Setup | Mesh | Audit | Refine | Optimize | Assembly | Solve |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for run, row in finest:
        stages = ("geometry", "mesh", "audit", "refine", "optimize", "assembly", "solve")
        medians = (median(draw[key] for draw in row["seconds"]) for key in stages)
        columns = " | ".join(f"{1000 * value:.4g}" for value in medians)
        lines.append(f"| {row['case']} | {run} | {columns} |")
    lines.extend(
        [
            "",
            "## Candidate convergence",
            "",
            "Observed rate uses requested spacing h = 1/n and relative nodal RMS. Local sphere sizing can change the actual spacing.",
            "",
            "| Case | n | Cells | RMS (K) | Relative RMS | Rate | Sphere volume error | Radius error (m) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    previous = None
    for row in after["rows"]:
        case = row["case"]
        rate = volume = radius = "—"
        if previous and previous["case"] == case and previous["relative_rms"] and row["relative_rms"]:
            rate = (
                f"{math.log(previous['relative_rms'] / row['relative_rms']) / math.log(row['n'] / previous['n']):.2f}"
            )
        if case == "M03":
            volume = f"{row['relative_volume_error']:.3%}"
            radius = f"{row['centroid_error_m']:.5g}" if row["centroid_error_m"] is not None else "missing"
        lines.append(
            f"| {case} | {row['n']} | {row['elements']} | {row['rms_K']:.4g} | {row['relative_rms']:.4%} | {rate} | {volume} | {radius} |"
        )
        previous = row
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(summary(*(json.loads(Path(arg).read_text(encoding="utf-8")) for arg in sys.argv[1:])), end="")
