"""Render the archived optical comparisons and solver measurements with Matplotlib."""

import json
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

folder = Path(__file__).resolve().parents[1] / "results/optics-0.34.0"
metadata, *rows = [json.loads(line) for line in (folder / "optics.jsonl").read_text().splitlines()]
timings = [json.loads(line) for line in (folder / "performance.jsonl").read_text().splitlines()]
ink, muted, blue, amber = "#102C42", "#415B70", "#006C85", "#BD521E"
plt.rcParams.update(
    {
        "font.size": 12,
        "text.color": ink,
        "axes.labelcolor": muted,
        "xtick.color": muted,
        "ytick.color": muted,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "axes.axisbelow": True,
        "grid.color": "#D7E3EB",
        "axes.titleweight": "bold",
        "axes.titlecolor": ink,
        "axes.titlepad": 14,
        "axes.facecolor": "#F5F9FC",
        "figure.facecolor": "#F5F9FC",
    }
)

for name, title, subtitle, labels in [
    (
        "fiber",
        "How closely do the two mode solvers agree?",
        "OptiFEM − SuPyMode   /   Signed effective-index difference × 10⁶",
        ["61 per axis", "121 per axis"],
    ),
    (
        "sphere",
        "Only the 200 nm sphere improves on the finer mesh",
        "Absolute relative difference from PyMieSim   /   %",
        ["240 nm spacing", "200 nm spacing"],
    ),
    (
        "solver",
        "The solver gap widens with system size",
        "One worker   /   Three timed solves after one warm-up",
        ["Direct LU", "Flexible GMRES"],
    ),
]:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.9))
    fig.subplots_adjust(left=0.085, right=0.97, top=0.67, bottom=0.18, wspace=0.26)
    fig.text(0.045, 0.89, title, fontsize=20, weight="bold")
    fig.text(0.045, 0.815, subtitle, color=muted, fontsize=12)
    for panel, ax in enumerate(axes):
        ax.grid(axis="y")
        if name == "fiber":
            core = [1.45, 1.47][panel]
            ax.set_title(f"Core index {core}", loc="left")
            ax.axhline(0, color=muted, lw=1)
            ax.set(
                xticks=[80, 85, 90, 95, 100],
                xlabel="Section scale (%)",
                ylim=(-145, 50),
                yticks=[-125, -100, -75, -50, -25, 0, 25],
            )
            for i, res in enumerate([61, 121]):
                points = sorted(
                    (r["ratio"] * 100, (r["fem"] - r["supymode"]) * 1e6)
                    for r in rows
                    if r["index"] == core and r["resolution"] == res
                )
                ax.plot(
                    *zip(*points),
                    marker=["o", "s"][i],
                    ls=["--", "-"][i],
                    lw=2.4,
                    ms=7,
                    color=[amber, blue][i],
                    label=labels[i],
                )
        else:
            if name == "sphere":
                ax.set_title(["Scattering", "Absorption"][panel], loc="left")
                categories = [120, 200, 300] if panel == 0 else [200, 300]
                ax.set(ylim=(0, 5.25), xlabel="Sphere radius (nm)")
            else:
                ax.set_title(["Total wall time (ms)", "Peak process memory (MiB)"][panel], loc="left")
                categories = sorted({r["unknowns"] for r in timings})
                ax.set(xlabel="Free unknowns", ylim=(0, 4750 if panel == 0 else 500))
            ticks = np.arange(len(categories))
            ax.set_xticks(ticks, [f"{x:,}" for x in categories])
            for i, label in enumerate(labels):
                if name == "sphere":
                    data = sorted(
                        (r["radius_nm"], 100 * abs(r["fem_m2"][panel] / r["mie_m2"][panel] - 1))
                        for r in rows
                        if r.get("radius_nm") in categories and r["spacing_nm"] == [240, 200][i]
                    )
                else:
                    data = sorted(
                        (r["unknowns"], r[["total_ms", "peak_mib"][panel]])
                        for r in timings
                        if r["solver"] == ["direct", "fgmres"][i]
                    )
                bars = ax.bar(
                    ticks + (i - 0.5) * 0.39, [v for _, v in data], width=0.35, color=[amber, blue][i], label=label
                )
                ax.bar_label(
                    bars,
                    labels=[f"{v:.2f}" if name == "sphere" else f"{v:,.0f}" for _, v in data],
                    padding=4,
                    fontsize=11,
                    weight="bold",
                )
        ax.tick_params(pad=7)
        ax.xaxis.labelpad = 10
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper center",
        bbox_to_anchor=(0.80, 0.875),
        ncol=2,
        frameon=False,
        fontsize=11,
        columnspacing=1.1,
        handlelength=1.8,
    )
    fig.savefig(folder / f"{name}.png", dpi=180)
    plt.close(fig)
