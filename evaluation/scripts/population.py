#!/usr/bin/env python3
"""A supplementary illustration of class populations, simulated and measured, as LaTeX.

The paper's current figures are exported by paper_figures.py and render_assets.py.

    population.tex       `\\tn{fig2/...}` for every number the figure and its caption print
    population-data.tex  the coordinates of both panels: for panel (a) each PNG class's cell
                         and the position of each simulated input in it, as TikZ lists; for
                         panel (b) a pgfplots table of the measured format's classes

Panel (a) simulates a generator that leaves the class to chance on PNG, whose header allows 15
pairings of colour type and bit depth (the interlace method, which doubles them, is not
drawn). The odds are assumed, not measured: a class's odds are the product of its colour
type's and its bit depth's (`COLOUR_ODDS`, `DEPTH_ODDS`) over the pairings the standard allows,
eight bits and the colour types without a palette rule favoured, so that one class gets about a
quarter of the inputs and the sub-byte depths fewer than one in 300, as skewed as the class
frequencies the campaign measures for Fandango. `INPUTS` inputs are drawn at these odds and as
many in turns, the same number per class. The draw is the first seed from `SEED` on that
leaves as many classes empty as the odds lead one to expect, so the illustration is a typical
one. The keys are `fig2/png/{inputs,classes,empty,max,top_pct,perclass,seed}`.

Panel (b) is measured: one p1 record (each arm's first valid inputs of one run, the campaign's
inputs view) of one format (default WAVE), with Fandango's and Tablao's inputs in each
observed class (the declared classes that any main arm produced in any finished seed). The
classes are ordered by Fandango's count, then by Tablao's. The run is the seed whose Fandango
run is typical: its number of classes nearest the median over the finished seeds, then its
share in its most common class nearest the median.
The keys are `fig2/{format,classes,inputs,seed,seeds}`, `fig2/fandango/{occupied,empty,
occupied_median,top,top_pct}` and `fig2/tablao/{occupied,max,min}`.

Only the seeds' JSON records are read; a record that does not parse (a run still writing it),
a failed unit and an arm without class counts are left out, and so are the ablations. Usage:

    python3 scripts/population.py results/campaign [--output DIR] [--format NAME] [--seed N]
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.paper import number  # noqa: E402

MAIN_ARMS = ("tablao", "tablao-noturns", "tablao-nopartition", "fandango")

COLOURS = ("grey", "RGB", "indexed", "grey+alpha", "RGBA")
DEPTHS = (16, 8, 4, 2, 1)
ALLOWED = {"grey": (1, 2, 4, 8, 16), "RGB": (8, 16), "indexed": (1, 2, 4, 8),
           "grey+alpha": (8, 16), "RGBA": (8, 16)}
COLOUR_ODDS = {"grey": 0.20, "RGB": 0.32, "indexed": 0.06, "grey+alpha": 0.16, "RGBA": 0.26}
DEPTH_ODDS = {1: 0.01, 2: 0.015, 4: 0.025, 8: 0.70, 16: 0.25}
INPUTS = 300
SEED = 0
DOT_GRID = (11, 7)


# ------------------------------------------------------------------------------ panel (a)


def png_classes() -> list[tuple[str, int]]:
    """The 15 (colour type, bit depth) pairings PNG allows, column by column."""
    return [(colour, depth) for colour in COLOURS for depth in ALLOWED[colour]]


def png_odds() -> dict[tuple[str, int], float]:
    """Each pairing's illustrative odds: its colour type's times its bit depth's, normalised
    over the allowed pairings."""
    weights = {c: COLOUR_ODDS[c[0]] * DEPTH_ODDS[c[1]] for c in png_classes()}
    total = sum(weights.values())
    return {c: w / total for c, w in weights.items()}


def expected_empty(odds: dict, inputs: int) -> float:
    """The number of classes that `inputs` draws at `odds` are expected to leave empty."""
    return sum((1 - p) ** inputs for p in odds.values())


def counts_at_chance(odds: dict, inputs: int, seed: int) -> dict:
    """Each class's inputs among `inputs` drawn at `odds`, zero for a class none falls in."""
    classes = list(odds)
    drawn = collections.Counter(random.Random(seed).choices(
        classes, weights=[odds[c] for c in classes], k=inputs))
    return {c: drawn[c] for c in classes}


def typical_draw(odds: dict, inputs: int, first: int = SEED) -> tuple[int, dict]:
    """The first seed from `first` on whose draw leaves as many classes empty as expected
    (rounded), and its counts."""
    target = round(expected_empty(odds, inputs))
    seed = first
    while True:
        counts = counts_at_chance(odds, inputs, seed)
        if sum(1 for n in counts.values() if n == 0) == target:
            return seed, counts
        seed += 1


def in_turns(classes: list, inputs: int) -> dict:
    """Each class's inputs among `inputs` taken in turns: the same number, the first classes
    one more when the classes do not divide the inputs."""
    share, rest = divmod(inputs, len(classes))
    return {c: share + (i < rest) for i, c in enumerate(classes)}


def positions(count: int, rng: random.Random, grid: tuple[int, int] = DOT_GRID) -> list:
    """`count` positions in a cell, as fractions of its width and height: distinct points of
    a `grid` of columns and rows, chosen at random and jittered by up to a sixth of a step."""
    columns, rows = grid
    if count > columns * rows:
        raise ValueError(f"{count} inputs do not fit a cell of {columns} x {rows} positions")
    points = []
    for slot in rng.sample(range(columns * rows), count):
        column, row = divmod(slot, rows)
        points.append(((column + 0.5 + rng.uniform(-1 / 6, 1 / 6)) / columns,
                       (row + 0.5 + rng.uniform(-1 / 6, 1 / 6)) / rows))
    return points


def simulated(inputs: int = INPUTS, first: int = SEED) -> dict:
    """Panel (a): the draw at natural odds and the one in turns, each class's count and the
    positions of its inputs."""
    odds = png_odds()
    seed, chance = typical_draw(odds, inputs, first)
    turns = in_turns(list(odds), inputs)
    rng = random.Random(seed)
    return {"seed": seed, "odds": odds, "chance": chance, "turns": turns,
            "chance_dots": {c: positions(n, rng) for c, n in chance.items()},
            "turns_dots": {c: positions(n, rng) for c, n in turns.items()}}


# ------------------------------------------------------------------------------ panel (b)


def records(campaign: Path, name: str) -> dict[int, dict]:
    """The readable records of a format's p1 seeds, by seed; a record that does not parse or a
    failed unit is left out."""
    found = {}
    for path in sorted((campaign / "p1" / name).glob("seed_*.json")):
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(record, dict) or "unit_error" in record:
            continue
        seed = record.get("seed", path.stem.removeprefix("seed_"))
        found[int(seed)] = record
    return found


def class_counts(record: dict, arm: str) -> dict[str, int] | None:
    """An arm's inputs per declared class in a record, None where it has none recorded."""
    entry = record.get(arm)
    if not isinstance(entry, dict) or not isinstance(entry.get("class_counts"), dict):
        return None
    return {str(label): int(n) for label, n in entry["class_counts"].items() if n}


def producible(runs: dict[int, dict]) -> set[str]:
    """The declared classes that any main arm produced in any of the runs."""
    seen = set()
    for record in runs.values():
        for arm in MAIN_ARMS:
            seen.update(class_counts(record, arm) or {})
    return seen


def _top_share(counts: dict[str, int]) -> float:
    total = sum(counts.values())
    return max(counts.values()) / total if total else 0.0


def finished(runs: dict[int, dict]) -> dict[int, dict[str, int]]:
    """Fandango's class counts by seed, in the runs where both Fandango and Tablao have them."""
    return {seed: class_counts(r, "fandango") for seed, r in runs.items()
            if class_counts(r, "fandango") is not None and class_counts(r, "tablao") is not None}


def typical_seed(runs: dict[int, dict]) -> int:
    """The seed whose Fandango run is typical: its classes nearest the median over the finished
    seeds, then its top share nearest the median, then the lowest."""
    eligible = finished(runs)
    if not eligible:
        raise ValueError("no finished seed has both Fandango's and Tablao's class counts")
    occupied = statistics.median(len(c) for c in eligible.values())
    top = statistics.median(_top_share(c) for c in eligible.values())
    return min(eligible, key=lambda s: (abs(len(eligible[s]) - occupied),
                                        abs(_top_share(eligible[s]) - top), s))


def measured(runs: dict[int, dict], seed: int) -> list[tuple[str, int, int]]:
    """Panel (b): (class, Fandango's inputs, Tablao's inputs) for every producible class, by
    Fandango's count, then Tablao's, then the label."""
    record = runs[seed]
    fandango = class_counts(record, "fandango") or {}
    tablao = class_counts(record, "tablao") or {}
    rows = [(label, fandango.get(label, 0), tablao.get(label, 0))
            for label in producible(runs)]
    return sorted(rows, key=lambda row: (-row[1], -row[2], row[0]))


def format_name(name: str) -> str:
    """A format as the paper prints it: wave_large as WAVE."""
    return name.removesuffix("_large").upper()


# ----------------------------------------------------------------------------------- output


def keys(panel_a: dict, name: str, runs: dict[int, dict], seed: int,
         rows: list[tuple[str, int, int]]) -> dict[str, object]:
    """The figure's numbers by key."""
    chance, turns = panel_a["chance"], panel_a["turns"]
    fandango = [f for _, f, _ in rows if f]
    tablao = [t for _, _, t in rows if t]
    done = finished(runs).values()
    inputs = runs[seed].get("target", sum(fandango))
    return {
        "fig2/png/inputs": sum(chance.values()),
        "fig2/png/classes": len(chance),
        "fig2/png/empty": sum(1 for n in chance.values() if n == 0),
        "fig2/png/max": max(chance.values()),
        "fig2/png/top_pct": 100.0 * max(chance.values()) / sum(chance.values()),
        "fig2/png/perclass": min(turns.values()),
        "fig2/png/seed": panel_a["seed"],
        "fig2/format": format_name(name),
        "fig2/classes": len(rows),
        "fig2/inputs": inputs,
        "fig2/seed": seed,
        "fig2/seeds": len(done),
        "fig2/fandango/occupied": len(fandango),
        "fig2/fandango/empty": len(rows) - len(fandango),
        "fig2/fandango/occupied_median": float(statistics.median(len(c) for c in done)),
        "fig2/fandango/top": max(fandango, default=0),
        "fig2/fandango/top_pct": 100.0 * max(fandango, default=0) / sum(fandango)
        if fandango else 0.0,
        "fig2/tablao/occupied": len(tablao),
        "fig2/tablao/max": max(tablao, default=0),
        "fig2/tablao/min": min(tablao, default=0),
    }


def numbers_latex(values: dict[str, object]) -> str:
    """population.tex: one `\\tn` key per line, printed as scripts/paper.py prints numbers."""
    lines = ["% Generated by scripts/population.py from the campaign's p1 records; do not edit.",
             "% \\tn{key} prints a number; an unknown key prints in bold as ??key.",
             r"\providecommand{\tn}[1]{\ifcsname tn@#1\endcsname\csname tn@#1\endcsname"
             r"\else\textbf{??\detokenize{#1}}\fi}"]
    lines += [rf"\expandafter\def\csname tn@{key}\endcsname{{{number(value, key)}}}"
              for key, value in values.items()]
    return "\n".join(lines) + "\n"


def _list(items: list[str], per_line: int = 8) -> str:
    return ",\n  ".join(", ".join(items[i:i + per_line]) for i in range(0, len(items),
                                                                         per_line))


def data_latex(panel_a: dict, name: str, seed: int, rows: list[tuple[str, int, int]],
               runs_inputs: int) -> str:
    """population-data.tex: panel (a)'s cells and dots as TikZ lists, panel (b)'s table."""
    def cell(c):
        return f"{COLOURS.index(c[0])}/{DEPTHS.index(c[1])}"

    def dots(side):
        return _list([f"{cell(c)}/{x:.3f}/{y:.3f}" for c, points in panel_a[side].items()
                      for x, y in points], per_line=6)

    lines = [
        "% Generated by scripts/population.py; do not edit.",
        "% Panel (a), simulated PNG (illustrative odds): per class, column/row/inputs at",
        "% natural odds/inputs in turns; the column is the colour type (" + ", ".join(COLOURS)
        + "), the row the bit depth (" + ", ".join(map(str, DEPTHS)) + ").",
        r"\def\popcells{" + _list([f"{cell(c)}/{panel_a['chance'][c]}/{panel_a['turns'][c]}"
                                   for c in panel_a["chance"]]) + "}",
        "% Per colour type, column/first row/rows below its last: the outline of its cells.",
        r"\def\popcolumns{" + ", ".join(
            f"{i}/{min(held)}/{max(held) + 1}" for i, held in enumerate(
                [DEPTHS.index(d) for d in ALLOWED[colour]] for colour in COLOURS)) + "}",
        "% Each input: column/row/x/y, its position as fractions of the cell's width and",
        "% height.",
        r"\def\popchancedots{" + dots("chance_dots") + "}",
        r"\def\popturnsdots{" + dots("turns_dots") + "}",
        f"% Panel (b), measured: {format_name(name)}, seed {seed}; each producible class by",
        "% rank (Fandango's count, then Tablao's), with each arm's inputs in it:",
    ]
    lines += [f"%   {rank} {label}" for rank, (label, _, _) in enumerate(rows, 1)]
    table = [r"rank fandango tablao"] + [f"{rank} {f} {t}" for rank, (_, f, t)
                                         in enumerate(rows, 1)]
    lines.append(r"\pgfplotstableread[row sep=\\]{" + r"\\ ".join(table) + r"\\}\popmeasured")
    lines.append(rf"\def\popclassesn{{{len(rows)}}}")
    lines.append(rf"\def\popinputs{{{runs_inputs}}}")
    lines.append(rf"\def\popoccupied{{{sum(1 for _, f, _ in rows if f)}}}")
    return "\n".join(lines) + "\n"


def write(campaign: Path, output: Path, name: str = "wave_large",
          seed: int | None = None) -> list[Path]:
    """population.tex and population-data.tex from the campaign's records of `name`."""
    runs = records(campaign, name)
    if not runs:
        raise SystemExit(f"no readable record of {name} under {campaign / 'p1'}")
    seed = typical_seed(runs) if seed is None else seed
    if seed not in runs:
        raise SystemExit(f"seed {seed} of {name} has no readable record")
    rows = measured(runs, seed)
    panel_a = simulated()
    output.mkdir(parents=True, exist_ok=True)
    values = keys(panel_a, name, runs, seed, rows)
    paths = [output / "population.tex", output / "population-data.tex"]
    paths[0].write_text(numbers_latex(values))
    paths[1].write_text(data_latex(panel_a, name, seed, rows, values["fig2/inputs"]))
    print(f"{paths[0]}: {len(values)} numbers; {paths[1]}: {len(panel_a['chance'])} PNG "
          f"classes, {format_name(name)} seed {seed} of {values['fig2/seeds']}, "
          f"{len(rows)} classes")
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("campaign", type=Path, help="the campaign folder (p1/<format>/...)")
    parser.add_argument("--output", type=Path, help="default: <campaign>/analysis/paper, "
                                                    "beside scripts/paper.py's numbers.tex")
    parser.add_argument("--format", default="wave_large", help="the measured format")
    parser.add_argument("--seed", type=int, help="the measured run (default: the typical seed)")
    args = parser.parse_args()
    write(args.campaign, args.output or args.campaign / "analysis" / "paper", args.format,
          args.seed)


if __name__ == "__main__":
    main()
