"""Offline, interactive benchmark reports."""

import json
from html import escape
from pathlib import Path
from statistics import median


def percent(value):
    """Format relative differences, including unavailable results."""
    return "—" if value is None else f"{100 * value:.4g}%"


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
    parts = [
        '<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>OptiFEM · Benchmarks</title><style>',
        (root / "gallery.css").read_text(encoding="utf-8"),
        '</style><body><header><strong>◈ Opti<b>FEM</b></strong><div class="tools"><a href="report.json">Raw data ↓</a><a href="https://github.com/MartinPdeS/OptiFEM-Benchmarks">GitHub ↗</a></div></header>',
        f'<section class="hero"><span class="eyebrow">VERIFICATION LIBRARY　 /　 ENGINE {escape(report["engine"])}</span><h1>{passed} of {len(results)} selected studies passed</h1>',
        f"<p>{samples} evaluations · {escape(report['platform'])} · {escape(report['date'][:10])}</p>",
        "<small>Charts show worst relative error by refinement level. Material holdouts test interpolation only. Times include reference evaluation. Peak memory includes the interpreter.</small></section>",
        f'<nav>{controls}<input type="search" aria-label="Find a study" placeholder="Find a study…"></nav><div id="count"></div>',
    ]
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
    for category in dict.fromkeys(item["category"] for item in results.values()):
        for code, item in results.items():
            if item["category"] != category:
                continue
            status = item["status"]
            rows = item["rows"]
            parts.append(
                f'<details id="{code}"><summary><div class="row"><small>{code}　/　{category}</small><b class="{status}">{status}</b></div><strong>{escape(item["title"])}</strong><div class="mini"></div><div class="row"><span>Final error　{percent(rows[-1].get("error"))}</span><b>Details ＋</b></div></summary><div class="more">'
            )
            parts.append(
                f'<div class="charts"><figure><select aria-label="Plot metric" class="metric"><option>Error (%)</option><option>Time (ms)</option><option>Memory (MiB)</option></select><div class="chart"></div><figcaption>Horizontal axis · {escape(item["axis"])}</figcaption></figure>'
            )
            spatial = rows[-1].get("spatial")
            if spatial:
                options = (
                    "<option>Field</option><option>Reference</option><option>Error</option>"
                    if "field" in spatial
                    else ""
                )
                parts.append(
                    f'<figure><select class="view" aria-label="Spatial view">{options}<option>Mesh</option></select><canvas></canvas><figcaption></figcaption></figure>'
                )
            parts.append("</div>")
            parts.append(f"<p>{escape(item['method'])} Limit {percent(item['limit'])} on the final level.</p>")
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
                    parts.append(
                        f"<tr><td>{row['level']}</td><td colspan=5><pre>{escape(row['failure'])}</pre></td></tr>"
                    )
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
    payload = json.dumps(results, allow_nan=False).replace("<", r"\u003c")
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
    with ZipFile(directory / "source.zip", "w", compression=ZIP_DEFLATED) as bundle:
        for path in sorted(root.iterdir()):
            if path.suffix in {".py", ".css", ".js", ".step", ".json"}:
                bundle.write(path, f"optifem_benchmarks/{path.name}")
        for name in ("README.rst", "pyproject.toml", "LICENSE"):
            if (root.parent / name).is_file() and (root.parent / "pyproject.toml").is_file():
                bundle.write(root.parent / name, name)
        bundle.writestr(
            "REPRODUCE.txt",
            f"Engine OptiFEM=={report['engine']}\nPython {report['python']}\nFrom this directory run python -m optifem_benchmarks --case A03 or replace A03 with the study ID. See report.json for optional package versions.",
        )
    (directory / "index.html").write_text(render(report=report), encoding="utf-8")
    (directory / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
