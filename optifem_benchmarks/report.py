"""Offline, interactive benchmark reports."""

import csv
import json
from collections import Counter
from html import escape
from pathlib import Path
from statistics import median


def percent(value):
    """Format relative differences, including unavailable results."""
    return "—" if value is None else f"{100 * value:.4g}%"


STATUS = {"PASS": "✅ Pass", "FAIL": "❌ Fail", "ERROR": "❌ Error"}


def validation_list(*, report):
    """Export the recorded decisions so trend failures survive display rounding."""
    results = report["results"]
    counts = Counter(item["status"] for item in results.values())
    summary = [f"**{len(results)} studies**", f"✅ {counts['PASS']} passed"]
    if counts["FAIL"]:
        summary.append(f"❌ {counts['FAIL']} failed")
    if counts["ERROR"]:
        summary.append(f"❌ {counts['ERROR']} execution errors")
    repetitions = "evaluation" if report["repeats"] == 1 else "evaluations"
    lines = [
        "# Validation results",
        "",
        f"**OptiFEM {report['engine']}** · {report['date'][:10]} UTC · {report['platform']}",
        "",
        " · ".join(summary),
        "",
        f"The run used {report['repeats']} {repetitions} per level. Only selected studies appear below.",
        "",
        "Each row covers one study across all its requested levels. The final error is the largest "
        "relative error on the last level. A study can fail a refinement check even when its final "
        "error meets the limit. An error means the run did not complete successfully.",
        "",
    ]
    groups = {}
    for code, item in sorted(results.items()):
        groups.setdefault(item["category"], []).append((code, item))
    for category, items in groups.items():
        passed = sum(item["status"] == "PASS" for _, item in items)
        lines.extend(
            [
                f"## {category} · {passed}/{len(items)} passed",
                "",
                "| Result | ID | Study | Final error | Limit |",
                "|---|---|---|---:|---:|",
            ]
        )
        for code, item in items:
            title = escape(item["title"], quote=False).replace("|", "&#124;")
            error = percent(item["rows"][-1].get("error"))
            lines.append(f"| {STATUS[item['status']]} | {code} | {title} | {error} | {percent(item['limit'])} |")
        lines.append("")
    return "\n".join(lines)


def dependency_drift(report):
    """Compare imported worker versions with installed distribution records."""
    versions = report.get("distribution_versions", {})
    seen = {}
    for code, item in report["results"].items():
        for row in item["rows"]:
            for name, runtime in row.get("runtime_versions", {}).items():
                if runtime and runtime != versions.get(name):
                    seen.setdefault((name, runtime), set()).add(code)
    return [
        {"package": name, "installed": versions.get(name), "runtime": runtime, "studies": sorted(codes)}
        for (name, runtime), codes in sorted(seen.items())
    ]


def performance(report):
    """Rank measured evaluation time. Keep incomplete levels visible, without assigning zero cost."""
    levels = []
    for code, item in report["results"].items():
        for row in item["rows"]:
            times = [s["seconds"] for s in row.get("samples", [])]
            levels.append(
                {
                    "code": code,
                    "title": item["title"],
                    "status": item["status"],
                    "level": row["level"],
                    "samples": len(times),
                    "first_s": times[0] if times else None,
                    "median_s": median(times) if times else None,
                    "min_s": min(times, default=None),
                    "max_s": max(times, default=None),
                    "total_s": sum(times) if times else None,
                    "peak_bytes": row.get("peak_bytes"),
                    "error": row.get("error"),
                }
            )
    return sorted(levels, key=lambda row: row["total_s"] or 0, reverse=True)


def render(*, report):
    """Show every refinement, including failures and solver warnings."""
    results = report["results"]
    passed = sum(item["status"] == "PASS" for item in results.values())
    root = Path(__file__).parent
    samples = sum(len(row.get("samples", [])) for item in results.values() for row in item["rows"])
    controls = "".join(
        f'<button aria-pressed="{str(name == "All").lower()}">{name}</button>'
        for name in ["All", *sorted({item["category"] for item in results.values()}), "Issues"]
    )
    engineering = any(code.startswith("F") for code in results)
    description = (
        "Analytical and numerical checks on reduced models. Open each study for the assumptions and mesh sensitivity."
        if all(code.startswith("F") for code in results)
        else "Charts show worst relative error by refinement level on independent scales. Material holdouts test interpolation only."
    )
    parts = [
        '<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>OptiFEM · Benchmarks</title><style>',
        (root / "gallery.css").read_text(encoding="utf-8"),
        '</style><body><header><strong>◈ Opti<b>FEM</b></strong><div class="tools"><a href="https://github.com/MartinPdeS/OptiFEM-Benchmarks/tree/main/external">Solver comparisons ↗</a><a href="report.json">Raw data ↓</a><a href="https://github.com/MartinPdeS/OptiFEM-Benchmarks">GitHub ↗</a></div></header>',
        f'<section class="hero"><span class="eyebrow">VERIFICATION LIBRARY　 /　 ENGINE {escape(report["engine"])}</span><h1>{passed} of {len(results)} selected studies passed</h1>',
        f"<p>{samples} evaluations · {escape(report['platform'])} · {escape(report['date'][:10])}</p>",
        f"<small>{description} Times include reference evaluation. Peak memory includes the interpreter.</small></section>",
        f'<nav>{controls}<input type="search" aria-label="Find a study" placeholder="Find a study…"></nav><div id="count"></div>',
    ]
    parts.append(
        '<details id="validation"><summary>Validation checklist</summary>'
        '<div class="scroll"><table><thead><tr><th>Result</th><th>Study</th><th>Final error</th>'
        "<th>Limit</th></tr></thead><tbody>"
    )
    for code, item in sorted(results.items()):
        parts.append(
            f'<tr id="check-{code}"><td>{STATUS[item["status"]]}</td>'
            f'<td><a href="#{code}">{code} · {escape(item["title"])}</a></td>'
            f"<td>{percent(item['rows'][-1].get('error'))}</td><td>{percent(item['limit'])}</td></tr>"
        )
    parts.append("</tbody></table></div></details>")
    levels = performance(report)
    total = sum(row["total_s"] or 0 for row in levels)
    parts.append(
        '<details id="performance"><summary>Most expensive refinement levels</summary>'
        "<p>Ranked by total evaluation time including reference calculations. Interpreter startup is excluded. "
        "Memory includes the interpreter. Missing times are excluded from shares. "
        '<a href="performance.csv">Download all levels ↓</a></p>'
        '<div class="scroll"><table><thead><tr><th>Study</th><th>Level</th><th>Median (s)</th>'
        "<th>Min – max (s)</th><th>Share</th><th>Peak (MiB)</th><th>Study result</th></tr></thead><tbody>"
    )
    for row in levels[:10]:
        if not row["total_s"]:
            continue
        memory = f"{row['peak_bytes'] / 2**20:.1f}" if row["peak_bytes"] else "—"
        parts.append(
            f'<tr><td><a href="#{row["code"]}">{row["code"]} · {escape(row["title"])}</a></td>'
            f"<td>{row['level']}</td><td>{row['median_s']:.4g}</td>"
            f"<td>{row['min_s']:.4g} – {row['max_s']:.4g}</td><td>{row['total_s'] / total:.1%}</td>"
            f"<td>{memory}</td><td>{STATUS[row['status']]}</td></tr>"
        )
    parts.append("</tbody></table></div></details>")
    close = sorted(
        (
            (item["rows"][-1]["error"] / item["limit"], code)
            for code, item in results.items()
            if item["status"] == "PASS" and item["limit"] > 0 and item["rows"][-1]["error"] >= 0.9 * item["limit"]
        ),
        reverse=True,
    )
    if close:
        parts.append(
            '<details id="margins"><summary>Passed within 10% of the error limit</summary>'
            "<p>Final relative error divided by the declared limit. Recheck these cases across platforms. "
            "This diagnostic does not change any acceptance criterion.</p><ul>"
        )
        for ratio, code in close:
            parts.append(
                f'<li><a href="#{code}">{code} · {escape(results[code]["title"])}</a> · {ratio:.2%} of limit</li>'
            )
        parts.append("</ul></details>")
    drift = dependency_drift(report)
    if drift:
        parts.append(
            "<details open><summary>Environment differences</summary>"
            "<p>Workers imported different versions from the installed distribution records. "
            "Check editable checkouts before reproducing this run.</p><ul>"
        )
        for item in drift:
            parts.append(
                f"<li>{escape(item['package'])} · imported {escape(item['runtime'])} · "
                f"installed {escape(item['installed'] or 'unrecorded')} · {len(item['studies'])} studies</li>"
            )
        parts.append("</ul></details>")
    if engineering:
        parts.append(
            '<p><a href="engineering.csv">Engineering results CSV ↓</a> · <a href="https://github.com/MartinPdeS/OptiFEM-Benchmarks/blob/main/ENGINEERING.rst">Models, assumptions and reproduction ↗</a></p>'
        )
    if any(code.startswith("P") for code in results):
        parts.append(
            '<p><a href="photonics.csv">Optical precision CSV ↓</a> · Development engine with cubic vector modes</p>'
        )
    parts.append(
        '<p><a href="https://github.com/MartinPdeS/OptiFEM-Benchmarks/blob/main/STATUS.md">'
        "Full validation checklist ↗</a> · "
        '<a href="https://github.com/MartinPdeS/OptiFEM-Benchmarks/tree/main/results/optics-0.34.0">'
        "OptiFEM 0.34.0 · SuPyMode, PyMieSim and Maxwell solver performance ↗</a></p>"
    )
    if report.get("engineering_link"):
        parts.append('<p><a href="engineering/">Engineering comparisons →</a></p>')
    if report.get("history"):
        parts.append(
            '<details id="history"><summary>Previous runs · accuracy, runtime and memory</summary><div class="scroll"><table><tr><th>Engine</th><th>Date</th><th>Passed</th><th>Sum of final medians (s)</th><th>Max RSS (MiB)</th></tr>'
        )
        for run in report["history"]:
            parts.append(
                "<tr>"
                + "".join(
                    f"<td>{escape(str(run[key]))}</td>" for key in ("engine", "date", "passed", "seconds", "memory")
                )
                + "</tr>"
            )
        parts.append("</table></div></details>")
    if "baseline_engine" in report:
        parts.append(
            f"<p>Baseline {escape(report['baseline_engine'])} · Cases omitted from this run: {escape(', '.join(report['omitted']) or 'none')}</p>"
        )
    parts.append("<main>")
    featured = ["F01", "F02", "F03", "F04", "F05", "A12", "C07", "A16"]
    for code in dict.fromkeys([*(key for key in featured if key in results), *sorted(results)]):
        item = results[code]
        category = item["category"]
        status = item["status"]
        rows = item["rows"]
        measured = sum(bool(row.get("samples")) for row in rows)
        coverage = (
            f"{measured} of {len(rows)} levels"
            if measured != len(rows)
            else f"{measured} level" + ("s" if measured != 1 else "")
        )
        parts.append(
            f'<details id="{code}"><summary><div class="row"><small>{code}　/　{category} · {coverage}</small><b class="{status}">{STATUS[status]}</b></div><strong>{escape(item["title"])}</strong><div class="mini"></div><div class="row"><span>Final error　{percent(rows[-1].get("error"))}</span><b>Details ＋</b></div></summary><div class="more">'
        )
        parts.append(
            f'<div class="charts"><figure><select aria-label="Plot metric" class="metric"><option>Error (%)</option><option>Time (ms)</option><option>Memory (MiB)</option></select><div class="chart"></div><figcaption>Horizontal axis · {escape(item["axis"])}</figcaption></figure>'
        )
        spatial = rows[-1].get("spatial")
        if spatial and "x" in spatial:
            parts.append(
                f'<figure><div class="profile"></div><figcaption>{escape(spatial["label"])} · {escape(spatial["axis"])}</figcaption></figure>'
            )
        elif spatial:
            options = (
                "<option>Field</option><option>Reference</option><option>Error</option>"
                if "exact" in spatial
                else "<option>Field</option>"
                if "field" in spatial
                else ""
            )
            parts.append(
                f'<figure><select class="view" aria-label="Spatial view">{options}<option>Mesh</option></select><canvas></canvas><figcaption></figcaption></figure>'
            )
        parts.append("</div>")
        parts.append(f"<p>{escape(item['method'])} Limit {percent(item['limit'])} on the final level.</p>")
        if code.startswith(("F", "P")) and len(rows) > 1 and all(row.get("samples") for row in rows):
            change = max(
                abs(new / old - 1) for new, old in zip(rows[-1]["samples"][0]["value"], rows[-2]["samples"][0]["value"])
            )
            parts.append(
                f"<p>Largest change from level {rows[-2]['level']} to {rows[-1]['level']} across outputs · {percent(change)}. This measures sensitivity to refinement and does not bound physical error.</p>"
            )
        if item["setup_minutes"] is not None:
            parts.append(f"<p>Hands-on setup {item['setup_minutes']} min</p>")
        if item["trend"]:
            parts.append("Error must decrease at every refinement.")
        if code == "E02":
            parts.append("Last two predictions must agree within 0.2%.")
        if item["source"]:
            parts.append(f' <a href="{escape(item["source"])}">Experimental source ↗</a>')
        if "previous_status" in item:
            parts.append(f"<p>Previous {escape(item['previous_status'])} · {percent(item['previous_error'])}</p>")
        if "runtime_change" in item:
            parts.append(
                f"<p>Final median time change {percent(item['runtime_change'])} · Peak RSS change {percent(item.get('memory_change'))}</p>"
            )
        parts.append(
            '<div class="scroll"><table><tr><th>'
            + f"{item['axis']}</th><th>First result ({item['unit']})</th><th>Reference</th><th>Error</th><th>Median ms [min–max]</th><th>Peak MiB</th></tr>"
        )
        for row in rows:
            if "failure" in row:
                parts.append(f"<tr><td>{row['level']}</td><td colspan=5><pre>{escape(row['failure'])}</pre></td></tr>")
                continue
            sample = row["samples"][0]
            times = [s["seconds"] * 1000 for s in row["samples"]]
            value = ", ".join(
                f"{complex(a, b):.8g}" if b else f"{a:.9g}" for a, b in zip(sample["value"], sample["imaginary"])
            )
            reference = ", ".join(
                f"{complex(a, b):.8g}" if b else f"{a:.9g}"
                for a, b in zip(sample["reference"], sample["reference_imaginary"])
            )
            peak = f"{row['peak_bytes'] / 2**20:.1f}" if row["peak_bytes"] else "—"
            parts.append(
                f"<tr><td>{row['level']}</td><td>{value}</td><td>{reference}</td><td>{percent(row['error'])}</td><td>{median(times):.3g} [{min(times):.3g}–{max(times):.3g}]</td><td>{peak}</td></tr>"
            )
            if row.get("warnings"):
                parts.append(f"<tr><td colspan=6><pre>{escape(row['warnings'])}</pre></td></tr>")
        parts.append(
            f"</table></div><pre>python -m optifem_benchmarks --case {code} --repeats {report['repeats']}</pre><div class=tools><button class=save>Case JSON ↓</button><a href=source.zip>Reproduction files ↓</a><a href=#{code}>Permalink</a></div></div></details>"
        )
    # Partition captures store coordinates in mm and a mass-normalized eigenvector.
    # Label them separately in the viewer, preserving raw report data.
    display = dict(results)
    for code in ("B01", "X11"):
        if code in results:
            rows = results[code]["rows"]
            spatial = rows[-1].get("spatial")
            if spatial and "field" in spatial:
                field = {**spatial, "coordinateUnit": spatial["unit"], "unit": "mode shape (arbitrary units)"}
                display[code] = {**results[code], "rows": [*rows[:-1], {**rows[-1], "spatial": field}]}
    payload = json.dumps(display, allow_nan=False).replace("<", r"\u003c")
    parts.extend(
        [
            "</main>",
            "<footer>Reference data and assumptions are included per study. Human setup time is shown when supplied. Source files include STEP fixtures and measurement tables.</footer>",
            f'<script type="application/json" id="data">{payload}</script>',
            "<script>",
            (root / "gallery.js").read_text(encoding="utf-8"),
            "</script></body></html>",
        ]
    )
    return "\n".join(parts)


def publish(*, report, directory):
    """Write the machine report, standalone page and an executable source snapshot."""
    from zipfile import ZIP_DEFLATED, ZipFile

    root = Path(__file__).parent
    command = (
        "--flagships"
        if set(report["results"]) == {f"F{i:02}" for i in range(1, 11)}
        else " ".join("--case " + code for code in report["results"])
    )
    setup = (
        "Use the OptiFEM development checkout with cubic MaxwellSolver.supported_orders."
        if any(code.startswith("P") for code in report["results"])
        else "Use the engine version recorded here. ENGINEERING.rst also describes the historical baseline."
    )
    with ZipFile(directory / "source.zip", "w", compression=ZIP_DEFLATED) as bundle:
        for path in sorted(root.iterdir()):
            if path.suffix in {".py", ".css", ".js", ".step", ".json"}:
                bundle.write(path, f"optifem_benchmarks/{path.name}")
        for name in ("README.rst", "ENGINEERING.rst", "pyproject.toml", "LICENSE"):
            if (root.parent / name).is_file() and (root.parent / "pyproject.toml").is_file():
                bundle.write(root.parent / name, name)
        bundle.writestr(
            "REPRODUCE.txt",
            f"Engine OptiFEM=={report['engine']}\nPython {report['python']}\n{setup} From this directory run python -m optifem_benchmarks {command} --repeats {report['repeats']}. See report.json for optional package versions.",
        )
    levels = performance(report)
    if levels:
        with (directory / "performance.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(levels[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(levels)
    for prefix, filename in (("F", "engineering.csv"), ("P", "photonics.csv")):
        if not any(code.startswith(prefix) for code in report["results"]):
            continue
        with (directory / filename).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(
                [
                    "case",
                    "status",
                    "level",
                    "repeat",
                    "observable",
                    "unit",
                    "prediction",
                    "reference",
                    "relative_error",
                    "seconds_including_reference",
                    "peak_bytes",
                ]
            )
            for code, item in report["results"].items():
                if not code.startswith(prefix):
                    continue
                names = {
                    "F06": ["reaction_current"],
                    "F07": ["contact_force"],
                    "F08": ["amplitude"],
                    "F09": ["end_pressure_ratio"],
                    "F10": ["mean_rise"],
                    "P05": ["retardation"],
                    "P06": ["bend_index"],
                    "P07": ["absorption"],
                    "P08": ["area"],
                    "P09": ["reflectance"],
                    "P10": ["cutoff_index"],
                    "P01": ["quadratic_splitting", "cubic_splitting"],
                    "P02": ["attenuation"],
                    "P03": ["group_velocity", "chromatic_dispersion"],
                    "P04": ["linewidth"],
                    "F01": ["wavelength"],
                    "F02": ["rise", "shift"],
                    "F03": ["flow", "span", "arrival"],
                    "F04": ["rise", "flow", "resistance"],
                    "F05": ["index_excess_1", "index_excess_2"],
                }[code]
                units = item["unit"].split(", ")
                if len(units) == 1:
                    units *= len(names)
                for row in item["rows"]:
                    for repeat, sample in enumerate(row.get("samples", []), 1):
                        for name, unit, value, reference in zip(
                            names, units, sample["value"], sample["reference"], strict=True
                        ):
                            writer.writerow(
                                [
                                    code,
                                    item["status"],
                                    row["level"],
                                    repeat,
                                    name,
                                    unit,
                                    value,
                                    reference,
                                    abs(value / reference - 1),
                                    sample["seconds"],
                                    row["peak_bytes"],
                                ]
                            )
    (directory / "STATUS.md").write_text(validation_list(report=report), encoding="utf-8")
    (directory / "index.html").write_text(render(report=report), encoding="utf-8")
    (directory / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
