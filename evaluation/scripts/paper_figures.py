#!/usr/bin/env python3
"""Render the paper's discovery, class/code association and ablation plots.

Usage: python scripts/paper_figures.py DECISION.json OUTPUT_DIR RQ2-peach.json
The ablation plot uses cached per-input coverage beside DECISION.json.
"""
import json
import base64
import gzip
import statistics
import struct
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FixedLocator, LogLocator, NullFormatter, NullLocator  # noqa: E402

ARMS = ("tablao", "tablao-noturns", "tablao-nopartition", "fandango")
COLOURS = {"tablao": "#2a78d6", "tablao-noturns": "#eb6834", "tablao-nopartition": "#a040a0",
           "fandango": "#1baf7a", "peach": "#4a4a46"}
MARKERS = {"tablao": "o", "tablao-noturns": "s", "tablao-nopartition": "D", "fandango": "^",
           "peach": "x"}
NAMES = {"tablao": "Tablao", "tablao-noturns": "NoTurns", "tablao-nopartition": "NoPart",
         "fandango": "Fandango", "peach": "Peach"}  # the generators' names in the paper
FORMATS = ("png_large", "bmp_large", "tga_large", "wave_large", "tar_large", "cbor_large",
           "json_large", "xml_large")
TEXT, MUTED, GRID = "#1f1f1e", "#6b6a63", "#e4e3dd"
EVERY = [0, 9, 29, 99]  # markers at inputs 1, 10, 30 and 100

plt.rcParams.update({
    "font.size": 7, "axes.titlesize": 7, "axes.labelsize": 7, "legend.fontsize": 6.5,
    "xtick.labelsize": 6, "ytick.labelsize": 6, "axes.edgecolor": MUTED, "axes.labelcolor": TEXT,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5,
    "pdf.fonttype": 42, "figure.dpi": 150})


def legend(figure, arms, prefix="", ncol=4, names=None, linestyles=None):
    names = names or NAMES
    linestyles = linestyles or {}
    handles = [plt.Line2D([], [], color=COLOURS[a], marker=MARKERS[a], markersize=3.2,
                          linestyle=linestyles.get(a, "-"),
                          linewidth=1.5 if a == "tablao" else 1.0, label=prefix + names[a]) for a in arms]
    figure.legend(handles=handles, loc="lower center", ncol=ncol, frameon=False,
                  bbox_to_anchor=(0.5, 0.0), handlelength=1.6, columnspacing=1.0)


def save(figure, output, stem):
    figure.savefig(output / f"{stem}.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(figure)


def discovery(decision, output, *, arms, formats, stem, size, peach=None, predicted=False,
              x_max=1e5, linestyles=None):
    curves = decision["rq3"]["curves"]
    linestyles = linestyles or {}
    rows, cols = {8: (2, 4), 4: (2, 2), 2: (1, 2)}[len(formats)]
    figure, grid = plt.subplots(rows, cols, figsize=size, sharex=True, sharey=True)
    for index, (axis, name) in enumerate(zip(grid.flat, formats)):
        entry = curves[name]
        k = entry["k"]
        for arm in sorted(arms, key=lambda a: a == "tablao"):
            data = entry["arms"].get(arm)
            if not data or not data["observed"] or not any(v for _, v in data["observed"]):
                continue  # no valid input in the median run: no curve, named in the caption
            xs = [n for n, _ in data["observed"]]
            # a marker at the point nearest each power of ten, as in the legend
            marks = sorted({min(range(len(xs)), key=lambda i: abs(xs[i] - 10 ** e))
                            for e in range(0, 6) if xs[0] <= 10 ** e <= xs[-1]})
            axis.plot(xs, [100 * v / k for _, v in data["observed"]], color=COLOURS[arm],
                      linewidth=1.5 if arm == "tablao" else 1.0, marker=MARKERS[arm],
                      linestyle=linestyles.get(arm, "-"), markersize=2.6,
                      markevery=marks, zorder=3 if arm == "tablao" else 2)
            if predicted and data["predicted"] and arm != "tablao":
                axis.plot(xs, [100 * v / k for _, v in data["predicted"]], color=COLOURS[arm],
                          linestyle=(0, (3, 1.5)), linewidth=0.9)
        curve = (peach or {}).get(name, {}).get("curve")
        if curve and curve["observed"]:
            xs = [n for n, _ in curve["observed"]]
            marks = sorted({min(range(len(xs)), key=lambda i: abs(xs[i] - 10 ** e))
                            for e in range(0, 6) if xs[0] <= 10 ** e <= xs[-1]})
            axis.plot(xs, [100 * v / k for _, v in curve["observed"]], color=COLOURS["peach"],
                      linewidth=1.0, marker=MARKERS["peach"], markersize=2.6, markevery=marks)
            if predicted:
                axis.plot([n for n, _ in curve["predicted"]],
                          [100 * v / k for _, v in curve["predicted"]], color=COLOURS["peach"],
                          linestyle=(0, (3, 1.5)), linewidth=0.9)
        axis.axhline(100, color=MUTED, linewidth=0.6, linestyle=":")
        axis.axvline(k, color=MUTED, linewidth=0.6, linestyle=":")
        axis.set_xscale("log")
        axis.set_xlim(1, x_max)
        if x_max == 300:
            axis.set_xticks([1, 10, 100], labels=["1", "10", "100"])
            axis.xaxis.set_minor_locator(NullLocator())
        else:
            axis.xaxis.set_major_locator(LogLocator(base=100.0))
            axis.xaxis.set_minor_locator(LogLocator(base=10.0, subs=(1.0,), numticks=10))
        axis.xaxis.set_minor_formatter(NullFormatter())
        axis.tick_params(labelsize=7)
        axis.set_ylim(0, 105)
        axis.yaxis.set_major_locator(FixedLocator([0, 50, 100]))
        axis.set_title(f"{name.removesuffix('_large').upper()} ($k$ = {k})", color=TEXT, pad=2)
        if index % cols == 0:
            axis.set_ylabel("classes, % of $k$")
    shown = arms + (("peach",) if peach else ())
    names = {**NAMES, "tablao": "Tablao"} if peach else NAMES
    legend(figure, shown, ncol=len(shown), names=names, linestyles=linestyles)
    if len(formats) == 8:
        figure.subplots_adjust(left=0.065, right=0.99, top=0.93, bottom=0.23, wspace=0.08, hspace=0.42)
        figure.text(0.53, 0.125, "valid inputs", ha="center", va="center", fontsize=7, color=TEXT)
    elif len(formats) == 4:
        figure.subplots_adjust(left=0.14, right=0.99, top=0.92, bottom=0.18,
                               wspace=0.14, hspace=0.35)
        figure.text(0.55, 0.09, "valid inputs", ha="center", va="center", fontsize=7, color=TEXT)
    else:
        figure.subplots_adjust(left=0.13, right=0.99, top=0.86, bottom=0.32, wspace=0.12)
        figure.text(0.55, 0.17, "valid inputs", ha="center", va="center", fontsize=7, color=TEXT)
    save(figure, output, stem)


def coverage_ablation(decision, output, sides_dir):
    """Side-bucket gains at 30 inputs, including zero-productive seeds in each median."""
    arms = ("tablao-nopartition", "tablao-noturns", "tablao")
    values = {name: {} for name in FORMATS}
    for name in FORMATS:
        with gzip.open(sides_dir / f"{name}.json.gz", "rt") as source:
            data = json.load(source)
        budget = 30
        for kind in ("buckets",):
            union = decision["testing"]["coverage_gap"]["subjects"][name][kind]["union"]
            masks = {}

            def mask(sha1):
                if sha1 not in masks:
                    encoded = data["inputs"].get(sha1)
                    if not encoded:
                        masks[sha1] = 0
                    else:
                        blob = base64.b64decode(encoded)
                        count = len(blob) // 5
                        sides = struct.unpack(f"<{count}I", blob[:4 * count])
                        buckets = blob[4 * count:]
                        bits = (sides if kind == "sides"
                                else (8 * side + bucket for side, bucket in zip(sides, buckets)))
                        value = 0
                        for bit in bits:
                            value |= 1 << bit
                        masks[sha1] = value
                return masks[sha1]

            shares = {}
            for arm in arms:
                runs = [run for run in data["runs"] if run["arm"] == arm]
                if not runs:
                    raise ValueError(f"{name}/{arm}: no recorded runs")
                reached = []
                for run in runs:
                    covered = 0
                    for sha1 in run["sha1"][:budget]:
                        covered |= mask(sha1)
                    reached.append(100 * covered.bit_count() / union if union else 0.0)
                shares[arm] = statistics.median(reached)
            values[name] = (shares[arms[1]] - shares[arms[0]],
                            shares[arms[2]] - shares[arms[1]],
                            shares[arms[2]] - shares[arms[0]])

    figure, axes = plt.subplots(1, 3, figsize=(7.16, 2.3), sharey=True)
    rows = list(range(len(FORMATS)))[::-1]
    labels = [name.removesuffix("_large").upper() for name in FORMATS]
    for column, (axis, title) in enumerate(zip(axes,
            ("NoTurns - NoPart", "Tablao - NoTurns", "Tablao - NoPart"))):
        colour = (COLOURS["tablao-nopartition"], COLOURS["tablao-noturns"],
                  COLOURS["tablao"])[column]
        for row, name in zip(rows, FORMATS):
            gain = values[name][column]
            axis.plot([0, gain], [row, row], color=colour, alpha=0.48,
                      linewidth=1.7, solid_capstyle="round", zorder=2)
            axis.plot(gain, row, marker="o", color=colour,
                      markersize=4.4, linestyle="", zorder=3)
        axis.axvline(0, color=TEXT, linewidth=0.85)
        axis.set_yticks(rows, labels)
        axis.set_ylim(-0.6, len(FORMATS) - 0.4)
        axis.set_title(title, color=TEXT, pad=5)
        axis.set_xlabel("gain (percentage points)")
        axis.grid(axis="y", visible=False)
        axis.tick_params(axis="y", length=0)
        if column:
            axis.spines["left"].set_visible(False)
    axes[0].set_xlim(-22, 66)
    axes[0].set_xticks([-20, 0, 20, 40, 60])
    axes[1].set_xlim(-5, 36)
    axes[1].set_xticks([0, 10, 20, 30])
    axes[2].set_xlim(-4, 66)
    axes[2].set_xticks([0, 20, 40, 60])
    # Keep the published scales where they fit, but never clip results from another run.
    for column, axis in enumerate(axes):
        low, high = axis.get_xlim()
        gains = [values[name][column] for name in FORMATS]
        axis.set_xlim(min(low, min(gains) - 3), max(high, max(gains) + 3))
    figure.subplots_adjust(left=0.09, right=0.99, top=0.89, bottom=0.20, wspace=0.28)
    save(figure, output, "eval_ablation")


def code_classes(decision, output):
    subjects = decision["testing"]["code_classes"]["subjects"]
    figure, axis = plt.subplots(figsize=(3.5, 1.4))
    rows = list(range(len(FORMATS)))[::-1]  # the first format on top
    for row, name in zip(rows, FORMATS):
        entry = subjects[name]
        if entry.get("accuracy") is None:
            axis.text(0.5, row, "requires multiple seeds", ha="center", color=MUTED)
            continue
        axis.plot([entry["null_max"], entry["accuracy"]], [row, row], color=GRID, linewidth=2.4,
                  solid_capstyle="round", zorder=1)
        axis.plot(entry["null_max"], row, marker="|", color=MUTED, markersize=5,
                  markeredgewidth=1.2, linestyle="", zorder=2)
        axis.plot(entry["size"], row, marker="o", markerfacecolor="white", markeredgecolor=MUTED,
                  markersize=3.6, markeredgewidth=0.9, linestyle="", zorder=2)
        axis.plot(entry["accuracy"], row, marker="o", color=TEXT, markersize=3.8, linestyle="",
                  zorder=3)
    axis.set_yticks(rows, [name.removesuffix("_large").upper() for name in FORMATS])
    axis.tick_params(axis="y", length=0)
    axis.grid(axis="y", visible=False)
    axis.set_xlim(0, 1)
    axis.set_ylim(-0.6, len(FORMATS) - 0.4)
    axis.set_xlabel("cross-seed class prediction accuracy", labelpad=1)
    figure.tight_layout(pad=0.3)
    save(figure, output, "eval_codeclasses")


def main():
    if len(sys.argv) != 4:
        raise SystemExit("Usage: paper_figures.py DECISION.json OUTPUT_DIR RQ2-peach.json")
    decision = json.load(open(sys.argv[1]))
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    peach = json.load(open(sys.argv[3]))
    discovery(decision, output, arms=("tablao", "fandango"), formats=FORMATS,
              stem="eval_discovery", size=(7.16, 2.55), peach=peach, predicted=True)
    coverage_ablation(decision, output, Path(sys.argv[1]).parent / "sides")
    code_classes(decision, output)


if __name__ == "__main__":
    main()
