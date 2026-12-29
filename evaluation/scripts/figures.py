#!/usr/bin/env python3
"""The figures of each RQ from DECISION.json (scripts/analyze.py), as PDF and PNG.

    rq2_class_frequencies  each main arm's class frequencies per subject, sorted (how unevenly
                           an arm spreads its inputs over the declared classes)
    rq3_class_discovery    producible classes reached against inputs drawn per subject,
                           observed (solid) and predicted from the arm's class frequencies
                           (dashed)
    rq4_coverage           each arm's share of each subject's side buckets against inputs drawn,
                           per subject in one row (RQ3's coverage; legacy file name)
    rq4_coverage_gap       Tablao's share of each subject's code minus each baseline's against
                           inputs drawn, per subject (thin) and the median over subjects
                           (thick), in side buckets and in branch sides (RQ3's coverage gap)
    rq4_signatures         deviations found against inputs drawn and against seconds after
                           setup, per arm, summed over the subjects (median over seeds), for the
                           subjects' implementations and for the reader population (a reader
                           signature is one deviation), as RQ4's tables count them

Each arm keeps one colour and one marker in every figure. Usage:

    .venv/bin/python scripts/figures.py results/campaign/analysis/DECISION.json --output results/campaign/analysis/figures
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

# Categorical slots in a fixed order (validated for colour-vision deficiency on white).
ARMS = ("tablao", "tablao-noturns", "tablao-nopartition", "fandango")
COLOURS = {"tablao": "#2a78d6", "tablao-noturns": "#eb6834", "tablao-nopartition": "#a040a0",
           "fandango": "#1baf7a", "peach": "#4a4a46"}
MARKERS = {"tablao": "o", "tablao-noturns": "s", "tablao-nopartition": "D",
           "fandango": "^", "peach": "x"}
TEXT, MUTED, GRID = "#1f1f1e", "#6b6a63", "#e4e3dd"
INSTRUMENTS = (("implementations", "implementations"),
               ("readers", "readers"))


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.size": 7, "axes.titlesize": 7, "axes.labelsize": 7, "legend.fontsize": 6.5,
        "xtick.labelsize": 6, "ytick.labelsize": 6, "axes.edgecolor": MUTED,
        "axes.labelcolor": TEXT, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.5, "lines.linewidth": 1.2,
        "pdf.fonttype": 42, "figure.dpi": 150,
    })
    return plt


def _grid(plt, count: int, width: float = 7.0, columns: int = 4, height: float = 1.6):
    columns = min(columns, max(1, count))
    rows = math.ceil(count / columns)
    figure, axes = plt.subplots(rows, columns, figsize=(width, height * rows + 0.5),
                                squeeze=False)
    for axis in axes.flat[count:]:
        axis.set_visible(False)
    return figure, list(axes.flat[:count])


def _legend(figure, arms):
    plt = _pyplot()
    handles = [plt.Line2D([], [], color=COLOURS[a], marker=MARKERS[a], markersize=3.5, label=a)
               for a in arms]
    figure.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False,
                  bbox_to_anchor=(0.5, 0.0))


def _save(figure, output: Path, stem: str, legend_room: float = 0.06) -> list[Path]:
    output.mkdir(parents=True, exist_ok=True)
    paths = [output / f"{stem}.pdf", output / f"{stem}.png"]
    figure.tight_layout(rect=(0, legend_room, 1, 1), w_pad=0.4)
    for path in paths:
        figure.savefig(path, dpi=300 if path.suffix == ".png" else None)
    _pyplot().close(figure)
    return paths


def rq2_class_frequencies(decision: dict, output: Path) -> list[Path]:
    """Sorted class frequencies (rank on x, share on a log scale) per subject, one line per
    arm, the subjects in one row."""
    plt = _pyplot()
    from matplotlib.ticker import MaxNLocator, NullFormatter

    shares = {name: entry for name, entry in decision["rq2"].items()
           if any(row["shares"] for row in entry["arms"].values())}
    if not shares:
        return []
    figure, axes = _grid(plt, len(shares), columns=len(shares), height=1.15)
    for index, (axis, (name, entry)) in enumerate(zip(axes, shares.items())):
        for arm in ARMS:
            shares = (entry["arms"].get(arm) or {}).get("shares")
            ordered = sorted((s for s in (shares or {}).values() if s > 0), reverse=True)
            if ordered:
                axis.plot(range(1, len(ordered) + 1), ordered, color=COLOURS[arm],
                          marker=MARKERS[arm], markersize=2, linewidth=0.9)
        axis.set_yscale("log")
        axis.yaxis.set_minor_formatter(NullFormatter())
        axis.xaxis.set_major_locator(MaxNLocator(3, integer=True))
        axis.set_title(f"{name.removesuffix('_large').upper()} (k = {entry['k']})", color=TEXT)
        axis.set_xlabel("class rank")
        if index == 0:
            axis.set_ylabel("share of inputs")
    _legend(figure, ARMS)
    return _save(figure, output, "rq2_class_frequencies", legend_room=0.14)


def rq3_class_discovery(decision: dict, output: Path, peach: dict | None = None) -> list[Path]:
    """Producible classes reached against inputs drawn: observed (solid) and predicted from the
    arm's class frequencies (dashed); the dotted line is k. The subjects in one row."""
    plt = _pyplot()
    from matplotlib.ticker import LogLocator, MaxNLocator

    curves = {name: entry for name, entry in decision["rq3"]["curves"].items() if entry["arms"]}
    if not curves:
        return []
    figure, axes = _grid(plt, len(curves), columns=len(curves), height=1.15)
    for index, (axis, (name, entry)) in enumerate(zip(axes, curves.items())):
        for arm in ARMS:
            data = entry["arms"].get(arm)
            if not data or not data["observed"]:
                continue
            xs = [n for n, _ in data["observed"]]
            axis.plot(xs, [v for _, v in data["observed"]], color=COLOURS[arm],
                      marker=MARKERS[arm], markersize=2, linewidth=1.0)
            if data["predicted"]:
                axis.plot(xs, [v for _, v in data["predicted"]], color=COLOURS[arm],
                          linestyle="--", linewidth=0.8)
        if peach and name in peach:
            data = peach[name]["curve"]
            observed = data.get("observed") or []
            if observed:
                axis.plot([n for n, _ in observed], [v for _, v in observed],
                          color=COLOURS["peach"], marker=MARKERS["peach"], markersize=2,
                          linewidth=1.0)
            predicted = data.get("predicted") or []
            if predicted:
                axis.plot([n for n, _ in predicted], [v for _, v in predicted],
                          color=COLOURS["peach"], linestyle="--", linewidth=0.8)
        axis.axhline(entry["k"], color=MUTED, linewidth=0.6, linestyle=":")
        axis.set_xscale("log")
        axis.xaxis.set_major_locator(LogLocator(base=100.0))  # 10^0, 10^2, 10^4
        axis.yaxis.set_major_locator(MaxNLocator(3, integer=True))
        axis.set_title(f"{name.removesuffix('_large').upper()} (k = {entry['k']})", color=TEXT)
        axis.set_xlabel("inputs drawn")
        if index == 0:
            axis.set_ylabel("classes reached")
    _legend(figure, (*ARMS, "peach") if peach else ARMS)
    return _save(figure, output, "rq3_class_discovery", legend_room=0.14)


def rq4_signatures(decision: dict, output: Path) -> list[Path]:
    """Per instrument, deviations found against inputs drawn and against seconds after setup,
    one line per arm, summed over the subjects, the panels in one row."""
    plt = _pyplot()
    rows = [(key, label) for key, label in INSTRUMENTS
            if (decision["rq4"].get(key) or {}).get("curves")]
    if not rows:
        return []
    figure, axes = _grid(plt, 2 * len(rows), columns=2 * len(rows), height=1.15)
    for row, (key, label) in enumerate(rows):
        data = decision["rq4"][key]["curves"]
        count = len(data["subjects"])
        for column, (axis_key, xlabel) in enumerate(
                (("inputs", "inputs drawn"), ("seconds", "seconds after setup"))):
            axis = axes[2 * row + column]
            for arm, curve in data[axis_key].items():
                if curve and arm in COLOURS:
                    axis.plot([x for x, _ in curve], [y for _, y in curve], color=COLOURS[arm],
                              marker=MARKERS[arm], markersize=2.5)
            axis.set_xscale("log")
            axis.set_xlabel(xlabel)
            if column == 0:
                axis.set_ylabel("deviations")
            axis.set_title(f"{label} ({count} subjects)" if count != 1 else label, color=TEXT)
    _legend(figure, ARMS)
    return _save(figure, output, "rq4_signatures", legend_room=0.14)


def rq4_coverage_gap(decision: dict, output: Path) -> list[Path]:
    """Per measure (rows: side buckets, branch sides) and baseline (columns): Tablao's median
    share of the subject's union after n inputs minus the baseline's, in percentage points, one
    thin line per subject and the median over subjects."""
    plt = _pyplot()
    gap = (decision.get("testing") or {}).get("coverage_gap")
    if not gap or not gap["subjects"]:
        return []
    kinds = (("buckets", "side buckets"), ("sides", "branch sides"))
    baselines = [arm for arm in ARMS[1:]
                 if any(arm in (entry.get("buckets") or {}).get("curves", {})
                        for entry in gap["subjects"].values())]
    if not baselines:
        return []
    figure, axes = plt.subplots(len(kinds), len(baselines), figsize=(7.0, 4.3), squeeze=False)
    for row, (kind, label) in enumerate(kinds):
        for column, other in enumerate(baselines):
            axis = axes[row][column]
            lines = []
            for entry in gap["subjects"].values():
                curves = (entry.get(kind) or {}).get("curves", {})
                if "tablao" in curves and other in curves:
                    lines.append([100 * (a - b) for a, b in zip(curves["tablao"], curves[other])])
            xs = range(1, max((len(line) for line in lines), default=0) + 1)
            for line in lines:
                axis.plot(xs[:len(line)], line, color=COLOURS[other], linewidth=0.5, alpha=0.35)
            if lines:
                width = min(len(line) for line in lines)
                axis.plot(xs[:width], [statistics.median(line[i] for line in lines)
                                       for i in range(width)],
                          color=COLOURS[other], linewidth=1.6)
            axis.axhline(0, color=MUTED, linewidth=0.6, linestyle=":")
            axis.set_xscale("log")
            axis.set_xlabel("inputs drawn")
            axis.set_ylabel("gap, points of the union")
            axis.set_title(f"tablao - {other}, {label}", color=TEXT)
    _legend(figure, baselines)
    return _save(figure, output, "rq4_coverage_gap")



def rq4_coverage(decision: dict, output: Path) -> list[Path]:
    """Each arm's median share of the subject's side buckets (the code any input of any run
    reaches) after n inputs, per subject in one row; the dotted line is k."""
    plt = _pyplot()
    from matplotlib.ticker import LogLocator, MaxNLocator

    gap = (decision.get("testing") or {}).get("coverage_gap")
    if not gap or not gap["subjects"]:
        return []
    subjects = {name: entry for name, entry in gap["subjects"].items()
                if (entry.get("buckets") or {}).get("curves")}
    if not subjects:
        return []
    figure, axes = _grid(plt, len(subjects), columns=len(subjects), height=1.15)
    for index, (axis, (name, entry)) in enumerate(zip(axes, subjects.items())):
        curves = entry["buckets"]["curves"]
        for arm in ARMS:
            if curves.get(arm):
                axis.plot(range(1, len(curves[arm]) + 1), [100 * v for v in curves[arm]],
                          color=COLOURS[arm], linewidth=1.1)
        if entry.get("k"):
            axis.axvline(entry["k"], color=MUTED, linewidth=0.6, linestyle=":")
        axis.set_xscale("log")
        axis.xaxis.set_major_locator(LogLocator(base=10.0, numticks=4))
        axis.yaxis.set_major_locator(MaxNLocator(3, integer=True))
        axis.set_ylim(bottom=0)
        axis.set_title(name.removesuffix("_large").upper(), color=TEXT)
        axis.set_xlabel("inputs drawn")
        if index == 0:
            axis.set_ylabel("side buckets, %")
    _legend(figure, ARMS)
    return _save(figure, output, "rq4_coverage", legend_room=0.14)


FIGURES = (rq2_class_frequencies, rq3_class_discovery, rq4_coverage, rq4_coverage_gap,
           rq4_signatures)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("decision", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--peach", type=Path, help="Free/RQ2-peach.json for the discovery curve")
    args = parser.parse_args()
    decision = json.loads(args.decision.read_text())
    peach = json.loads(args.peach.read_text()) if args.peach else None
    written = []
    for draw in FIGURES:
        written += draw(decision, args.output, peach) if draw is rq3_class_discovery else draw(
            decision, args.output)
    for path in written:
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
