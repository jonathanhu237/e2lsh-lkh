"""Draw Figures 3 and 4 of the paper from the CSV files in results/.

  python scripts/figures.py

writes accuracy_time and window_size as PDF and PNG files to results/figures/.
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from protocol import ROOT
from tables import NAMES

OUT = ROOT / "results" / "figures"
STYLE = {"e2": dict(color="#1f77b4", marker="o", ls="-", label="E2LSH4C"),
         "qt": dict(color="#d62728", marker="s", ls="--", label="QT-LAYER")}
plt.rcParams.update({"font.family": "serif", "font.serif": ["Libertinus Serif", "Linux Libertine O", "STIXGeneral"],
                     "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 8, "axes.linewidth": .6,
                     "lines.linewidth": 1.1, "lines.markersize": 3.6, "pdf.fonttype": 42, "axes.grid": True,
                     "grid.linewidth": .35, "grid.color": "#d0d0d0"})


def panel(ax, title, xlabel):
    ax.set_title(title, pad=3)
    ax.set_xlabel(xlabel, labelpad=1.5)
    ax.tick_params(length=2, pad=2)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
    fig.savefig(OUT / f"{name}.png", dpi=200)
    plt.close(fig)


def accuracy_time(path):
    curves = defaultdict(list)
    with path.open() as f:
        for r in csv.DictReader(f):
            curves[r["ds"], r["method"]].append((float(r["query_ms"]), float(r["mare_pct"])))
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 1.45))
    for ax, ds in zip(axes, NAMES):
        for m, style in STYLE.items():
            ax.plot(*zip(*curves[ds, m]), **style)
        panel(ax, NAMES[ds], "Query time (ms)")
        ax.set_ylim(bottom=0)
        ax.set_xlim(left=0)
    axes[0].set_ylabel("MARE (%)", labelpad=2)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False,
               bbox_to_anchor=(.5, 1.03), handlelength=2.4, columnspacing=1.6)
    fig.subplots_adjust(left=.055, right=.995, bottom=.235, top=.79, wspace=.22)
    save(fig, "accuracy_time")


def window_size(path):
    data = defaultdict(list)
    with path.open() as f:
        for r in csv.DictReader(f):
            data[r["ds"], r["method"]].append(r)
    sets = [ds for ds in NAMES if (ds, "e2") in data]
    metrics = (("init_ms", "Initialization (ms)"), ("peak_mib", "Peak memory (MiB)"),
               ("update_us_mean", "Update ($\\mu$s/step)"), ("query_ms", "Query (ms)"), ("mare_pct", "MARE (%)"))
    colors = dict(zip(sets, ("#2ca02c", "#1f77b4", "#d62728")))
    marks = dict(zip(sets, "^os"))
    fig, axes = plt.subplots(1, 5, figsize=(7.0, 1.55))
    for ax, (key, title) in zip(axes, metrics):
        for ds in sets:
            for m, ls, fill in (("e2", "-", colors[ds]), ("qt", "--", "white")):
                rows = data[ds, m]
                ax.plot([int(r["w"]) for r in rows], [float(r[key]) for r in rows], color=colors[ds],
                        marker=marks[ds], ls=ls, mfc=fill)
        panel(ax, title, "Window size $w$")
        ax.set_xscale("log")
        if key in ("init_ms", "peak_mib", "query_ms"):
            ax.set_yscale("log")
            ax.minorticks_off()
        else:
            ax.set_ylim(bottom=0)
    axes[1].set_yticks((200, 500, 1000, 2000, 4000), ("200", "500", "1000", "2000", "4000"))
    handles = [Line2D([], [], color=colors[ds], marker=marks[ds], ls="none", label=NAMES[ds]) for ds in sets]
    handles += [Line2D([], [], color="black", marker="D", ls="-", label="E2LSH4C"),
                Line2D([], [], color="black", marker="D", mfc="white", ls="--", label="QT-LAYER")]
    fig.legend(handles=handles, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(.5, 1.03),
               handlelength=2.4, columnspacing=1.6)
    fig.subplots_adjust(left=.04, right=.995, bottom=.225, top=.79, wspace=.27)
    save(fig, "window_size")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    accuracy_time(ROOT / "results/accuracy_time/points.csv")
    window_size(ROOT / "results/window_size/summary.csv")
