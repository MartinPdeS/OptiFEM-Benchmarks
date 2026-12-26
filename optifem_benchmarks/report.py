"""Offline, script-free benchmark reports."""

from html import escape
from statistics import median


def percent(value):
    """Format relative differences, including unavailable results."""
    return "—" if value is None else f"{100 * value:.4g}%"


def render(*, report):
    """Show every refinement, including failures and solver warnings."""
    results = report["results"]
    passed = sum(item["status"] == "PASS" for item in results.values())
    parts = [
        """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>OptiFEM · Benchmarks</title><style>
body{background:#0e1520;color:#e3edf8;font:15px/1.6 system-ui;max-width:1080px;margin:auto;padding:3vw}
h1{font-size:36px;margin:6px 0}h2{font-size:18px;color:#a6bad2;margin-top:30px}
a,b,.PASS{color:#62debf}.FAIL,.ERROR{color:#ffac80}small,p{color:#afc2d7}
details{border-bottom:1px solid #324159;background:#152130;padding:14px;overflow:auto}
summary{cursor:pointer;display:grid;grid-template-columns:55px 1fr auto auto;gap:14px}
table{width:100%;text-align:right;font-size:14px;border-spacing:10px;font-variant-numeric:tabular-nums}
pre{white-space:pre-wrap}summary:hover{color:#8ed6ff}
</style><body><b>OPTIFEM　/　BENCHMARKS</b>""",
        f"<h1>{passed} of {len(results)} selected studies passed</h1>",
        f"<small>Engine {escape(report['engine'])} · {escape(report['platform'])} · {escape(report['date'])} · {report['repeats']} samples per level</small>",
        "<p>Select a study for its reference, tolerance and refinement history. Percentages show worst relative error. Times include model construction and reference evaluation. Peak RSS includes the interpreter. Human setup time is shown only when supplied.</p>",
    ]
    if "baseline_engine" in report:
        parts.append(
            f"<p>Baseline {escape(report['baseline_engine'])} · Cases omitted from this run: {escape(', '.join(report['omitted']) or 'none')}</p>"
        )
    for category in dict.fromkeys(item["category"] for item in results.values()):
        parts.append(f"<h2>{category}</h2>")
        for code, item in results.items():
            if item["category"] != category:
                continue
            status = item["status"]
            rows = item["rows"]
            parts.append(
                f'<details><summary><b>{code}</b><span>{item["title"]}</span><span>{percent(rows[-1].get("error"))}</span><strong class="{status}">{status}</strong></summary>'
            )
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
                f"<table><tr><th>{item['axis']}</th><th>First result ({item['unit']})</th><th>Reference</th><th>Error</th><th>Median ms [min–max]</th><th>Peak MiB</th></tr>"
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
                reference = ", ".join(f"{x:.9g}" for x in sample["reference"])
                peak = f"{row['peak_bytes'] / 2**20:.1f}" if row["peak_bytes"] else "—"
                parts.append(
                    f"<tr><td>{row['level']}</td><td>{value}</td><td>{reference}</td><td>{percent(row['error'])}</td><td>{median(times):.3g} [{min(times):.3g}–{max(times):.3g}]</td><td>{peak}</td></tr>"
                )
                if row.get("warnings"):
                    parts.append(f"<tr><td colspan=6><pre>{escape(row['warnings'])}</pre></td></tr>")
            parts.append(
                f"</table><pre>python -m optifem_benchmarks --case {code} --repeats {report['repeats']}</pre></details>"
            )
    parts.append('<p><a href="report.json">Raw data and environment</a></p></body></html>')
    return "\n".join(parts)
