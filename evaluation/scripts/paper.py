#!/usr/bin/env python3
"""The paper's numbers and tables from the analysis (scripts/analyze.py), as LaTeX.

    numbers.tex     `\\tn{key}` for every number the paper cites, by a key that follows the
                    path of the number in DECISION.json, and the summaries over the subjects;
                    an unknown key prints in bold as ??key, so a number the analysis did not
                    produce cannot pass unnoticed
    tables/*.tex    every table of TABLES.md as a booktabs tabular, one file per table, named
                    after its headings and label (`rq3-classes-within-the-first-k-inputs.tex`,
                    `rq3-code-coverage-branches-30.tex`)

Keys. A test of Tablao against a baseline B on a metric over the subjects is
`rq3/<metric>/<B>/{wins,ties,losses,compared}`, and per subject S
`rq3/<metric>/<B>/<S>/{a12,p,p_holm,shift,n,verdict,tablao_median,other_median}`. An arm's median
on a subject is `rq3/<metric>/<S>/<arm>`, and over the subjects `rq3/<metric>/<arm>/{median,min,
max,median_sum,subjects}`; for the classes and the code groups also `share_pct` (the median sum
over the subjects' observed classes or code groups, in percent), `all` (the subjects where the
median reaches them) and, per baseline, `gain_pts` (Tablao's share minus the baseline's, in
points). RQ1, RQ2 and RQ4 follow DECISION.json's paths the same way (`rq2/<S>/<arm>/top_share`,
`rq1/necessity/<S>/<widening>/either_pct`, `rq4/readers/deviations@30/<B>/pooled/p`). A share
is a fraction unless its key ends in `_pct` (percent) or `_pts` (points). A count that did not
reach its end within its view prints as >n, with `.../censored` beside it. `tables/<name>/rows`
is the number of rows of a table.

The main numbers come from the campaign's records. With --peach and --catalog, the same
numbers.tex also includes the Peach runs and the adjudicated defect catalog. Usage:

    .venv/bin/python scripts/paper.py results/campaign/analysis [--output DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path

MAIN_ARMS = ("tablao", "tablao-noturns", "tablao-nopartition", "fandango")


# ------------------------------------------------------------------------------ formatting


def _rounded(value: float, places: int) -> Decimal:
    """`value` rounded to `places` decimals as Python's format rounds it (the float's exact
    binary value, a tie to even), so that a number in the text matches its table."""
    return Decimal(value).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_EVEN)


def _text(value: Decimal, keep_zeros: bool = False) -> str:
    text = format(value, "f")
    if not keep_zeros and "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _significant(value: float, digits: int) -> Decimal:
    """A positive value rounded to `digits` significant digits."""
    return _rounded(value, max(digits - 1 - math.floor(math.log10(value)), 0))


def _p(value: float) -> str:
    """A p-value: below 0.001 as <0.001, else with three significant digits, as TABLES.md
    prints it, and as many more as keep a value below 0.05 from printing as 0.05."""
    if value < 0.001:
        return r"\ensuremath{{<}0.001}"
    digits = 3
    while value < 0.05 and _significant(value, digits) >= Decimal("0.05"):
        digits += 1
    return _text(_significant(value, digits))


def _bounded(value: float, places: int, top: float, keep_zeros: bool) -> str:
    """A value within [0, top] rounded to `places` decimals, but never onto a bound it does
    not equal: 0.9996 of 1 prints as >0.999, not 1."""
    rounded = _rounded(value, places)
    step = Decimal(1).scaleb(-places)
    bound = Decimal(repr(top)).normalize()
    if 0 < value < top and rounded >= bound:
        return rf"\ensuremath{{{{>}}{_text(bound - step, keep_zeros=True)}}}"
    if 0 < value < top and rounded <= 0:
        return rf"\ensuremath{{{{<}}{_text(step, keep_zeros=True)}}}"
    return _text(rounded, keep_zeros)


def number(value, key: str = "") -> str:
    """A value as the paper prints it, in text or math mode: integers whole; p-values as `_p`;
    Â12 and the adjusted Rand index with two decimals; a percent (`_pct`, RQ1's whole) and a
    difference of percents (`_pts`) with one decimal; a fraction with three significant
    digits; neither a percent nor a fraction rounded onto 0 or its top; other values with three
    significant digits, whole from 100 on, below 0.001 as <0.001 (never in scientific
    notation); negative values with a minus sign; None as --."""
    if value is None:
        return "--"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return rf"\ensuremath{{-}}{-value}" if value < 0 else str(value)
    if not isinstance(value, float):
        return escape(str(value))
    if math.isnan(value):
        return "--"
    if math.isinf(value):
        return r"\ensuremath{\infty}" if value > 0 else r"\ensuremath{-\infty}"
    if value < 0:
        magnitude = number(-value, key)
        for below, above in ((r"\ensuremath{{<}", r"\ensuremath{{>}{-}"),
                             (r"\ensuremath{{>}", r"\ensuremath{{<}{-}")):
            if magnitude.startswith(below):
                return above + magnitude[len(below):]
        return rf"\ensuremath{{-}}{magnitude}"
    segments = key.split("/")
    last = segments[-1]
    if last == "p" or last.startswith("p_") or last.endswith("_p"):
        return _p(value)
    if any(segment.startswith("a12") or segment == "ari" for segment in segments):
        return _bounded(value, 2, 1.0, keep_zeros=True)
    if any(segment.endswith("_pts") for segment in segments):
        return _text(_rounded(value, 1), keep_zeros=True)
    if any(segment.endswith("_pct") for segment in segments):
        # RQ1's shares are whole percents in its tables, the others one decimal.
        places = 0 if segments[0] == "rq1" else 1
        return _bounded(value, places, 100.0, keep_zeros=True)
    if value.is_integer() and value < 1e15:
        return str(int(value))
    # An even number of runs can yield a half-integer branch median. Preserve it
    # so gains calculated from table entries match the underlying measurements.
    if key.startswith("rq4/coverage/branches@") and (2 * value).is_integer():
        return str(value)
    if value < 1:
        if value < 0.001:
            return r"\ensuremath{{<}0.001}"
        return _bounded(value, max(2 - math.floor(math.log10(value)), 0), 1.0, False)
    if value >= 100:
        return _text(_rounded(value, 0))
    return _text(_significant(value, 3))


_ESCAPES = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
            "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
            "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}",
            "|": r"\textbar{}", "Â12": r"\ensuremath{\hat{A}_{12}}", "≤": r"\ensuremath{\leq}",
            "≥": r"\ensuremath{\geq}", "−": r"\ensuremath{-}", "→": r"\ensuremath{\to}",
            "×": r"\ensuremath{\times}", "±": r"\ensuremath{\pm}", "≈": r"\ensuremath{\approx}",
            "…": r"\dots{}"}
_ESCAPE = re.compile(r"\bA12\b|\^\d+|" + "|".join(
    re.escape(token) for token in sorted(_ESCAPES, key=len, reverse=True)))


def escape(text: str) -> str:
    """Text for LaTeX's text mode: its special characters escaped, A12 and Â12 as Â12, a power
    such as 2^63 as a superscript, and a few Unicode symbols as math."""
    def one(match: re.Match) -> str:
        token = match.group(0)
        if token == "A12":
            return _ESCAPES["Â12"]
        if token.startswith("^") and token[1:].isdigit():
            return rf"\ensuremath{{^{{{token[1:]}}}}}"
        return _ESCAPES[token]
    return _ESCAPE.sub(one, text)


# ----------------------------------------------------------------------------------- numbers


class Numbers:
    """The paper's numbers by key, in the order they were added."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def add(self, key: str, value, censored: bool = False) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_@./+-]+", key):
            raise ValueError(f"key {key!r} has a character LaTeX cannot take in \\csname")
        text = number(value, key)
        if censored and value is not None:
            text = rf"\ensuremath{{>}}{text}"
        self.values[key] = text

    def summary(self, key: str, values: list, additive: bool = False) -> None:
        """Median, minimum and maximum of the values (None left out), how many there are
        (`count`: subjects, widenings, rewrites or signatures, whatever was summarized) and for
        counts their total."""
        present = [v for v in values if v is not None and not (isinstance(v, float)
                                                                and math.isnan(v))]
        self.add(f"{key}/count", len(present))
        if not present:
            return
        self.add(f"{key}/median", float(statistics.median(present)))
        self.add(f"{key}/min", min(present))
        self.add(f"{key}/max", max(present))
        if additive:
            self.add(f"{key}/total", sum(present))

    def latex(self, source: str) -> str:
        lines = [f"% Generated by scripts/paper.py from {source}; do not edit.",
                 "% \\tn{key} prints a number; an unknown key prints in bold as ??key.",
                 r"\providecommand{\tn}[1]{\ifcsname tn@#1\endcsname\csname tn@#1\endcsname"
                 r"\else\textbf{??\detokenize{#1}}\fi}"]
        lines += [rf"\expandafter\def\csname tn@{key}\endcsname{{{value}}}"
                  for key, value in self.values.items()]
        return "\n".join(lines) + "\n"


def _arm_order(arm: str) -> tuple[int, str]:
    return (MAIN_ARMS.index(arm) if arm in MAIN_ARMS else len(MAIN_ARMS), arm)


def _family(numbers: Numbers, key: str, family: dict | None) -> None:
    """A family of tests over the subjects (`analyze.compare`): its wins, ties and losses, each
    subject's test (Tablao's median and the other arm's), and Â12 and the shift over the
    subjects."""
    if not family:
        return
    tests = family.get("tests", [])
    for field in ("wins", "ties", "losses"):
        numbers.add(f"{key}/{field}", family.get(field, 0))
    numbers.add(f"{key}/compared", len(tests))
    numbers.add(f"{key}/not_compared", len(family.get("not_compared", [])))
    for test in tests:
        for field, name in (("a12", "a12"), ("p", "p"), ("p_holm", "p_holm"),
                            ("shift", "shift"), ("n", "n"), ("verdict", "verdict"),
                            ("median", "tablao_median"), ("median_other", "other_median")):
            if field in test:
                numbers.add(f"{key}/{test['format']}/{name}", test[field])
    numbers.summary(f"{key}/a12", [t.get("a12") for t in tests])
    numbers.summary(f"{key}/shift", [t.get("shift") for t in tests])
    numbers.summary(f"{key}/n", [t.get("n") for t in tests])


def _pooled(numbers: Numbers, key: str, pooled: dict | None) -> None:
    """A pooled sign test over the subjects and seeds: wins, losses, ties and p."""
    if not pooled:
        return
    for field in ("wins", "losses", "ties", "p"):
        if field in pooled:
            numbers.add(f"{key}/{field}", pooled[field])


def _medians(numbers: Numbers, key: str, medians: dict, metric: str,
             of: dict[str, float] | None = None) -> dict[str, dict[str, float]]:
    """Each subject's median per arm, and per arm the summaries over the subjects; with `of`
    (the subjects' observed classes or code groups) also the share of them and the subjects
    where the arm reaches them all. Returns each arm's medians on the subjects counted."""
    arms = sorted({arm for row in medians.values() for arm in row}, key=_arm_order)
    shares: dict[str, dict[str, float]] = {}
    for subject, row in medians.items():
        for arm, values in row.items():
            numbers.add(f"{key}/{subject}/{arm}",
                        values.get(metric) if isinstance(values, dict) else values)
    for arm in arms:
        values = {subject: (row.get(arm) or {}).get(metric) for subject, row in medians.items()}
        present = {s: v for s, v in values.items() if v is not None}
        numbers.summary(f"{key}/{arm}", list(values.values()))
        if present:
            numbers.add(f"{key}/{arm}/median_sum", sum(present.values()))
        if of:
            counted = {s: v for s, v in present.items() if of.get(s)}
            if counted:
                shares[arm] = counted
                numbers.add(f"{key}/{arm}/share_pct",
                            100.0 * sum(counted.values()) / sum(of[s] for s in counted))
            numbers.add(f"{key}/{arm}/all",
                        sum(1 for s, v in counted.items() if v >= of[s]))
    return shares


def _novelty(numbers: Numbers, key: str, novelty: dict | None) -> None:
    """Whether a new class brings new code or a new deviation (`classcode.class_novelty`):
    per part (all inputs, the late ones) its rates, risk ratios with their intervals, and the
    tests over runs; the input-level tests are named p_inputs_*, as the runs' are the RQ's."""
    pooled = (novelty or {}).get("pooled") or {}
    if not pooled:
        return
    numbers.add(f"{key}/runs", pooled.get("runs"))
    for part in ("all", "late"):
        entry = pooled.get(part) or {}
        if not entry:
            continue
        prefix = f"{key}/{part}"
        for field in ("triples", "first", "repeat_before", "repeat_after", "rr_before",
                      "rr_after", "p_runs_before", "p_runs_after"):
            numbers.add(f"{prefix}/{field}", entry.get(field))
        for field in ("p_before", "p_after"):
            numbers.add(f"{prefix}/p_inputs_{field[2:]}", entry.get(field))
        for field in ("rr_before_interval", "rr_after_interval"):
            interval = entry.get(field) or [None, None]
            numbers.add(f"{prefix}/{field[:-9]}/low", interval[0])
            numbers.add(f"{prefix}/{field[:-9]}/high", interval[1])
        for field in ("runs_before", "runs_after"):
            runs = entry.get(field) or []
            for index, name in enumerate(("up", "down", "tied")[:len(runs)]):
                numbers.add(f"{prefix}/{field}/{name}", runs[index])
        for field in ("first", "repeat_before", "repeat_after"):
            if entry.get(field) is not None:
                numbers.add(f"{prefix}/{field}_pct", 100.0 * entry[field])
    for part in ("mh", "mh_size"):
        entry = pooled.get(part) or {}
        for field in ("or", "rr", "p", "strata", "informative"):
            numbers.add(f"{key}/{part}/{field}", entry.get(field))
        for field in ("or_interval", "rr_interval"):
            for bound, value in zip(("low", "high"), entry.get(field) or []):
                numbers.add(f"{key}/{part}/{field[:2]}/{bound}", value)
    mismatched = pooled.get("mismatched") or {}
    numbers.add(f"{key}/mismatched/median", mismatched.get("median"))
    for bound, value in zip(("low", "high"), mismatched.get("interval") or []):
        numbers.add(f"{key}/mismatched/{bound}", value)
    outcomes = pooled.get("late_outcomes") or {}
    for field in ("outcomes", "inputs"):
        numbers.add(f"{key}/late_outcomes/{field}", outcomes.get(field))
    for field in ("first", "expected", "first_inputs"):
        if outcomes.get(field) is not None:
            numbers.add(f"{key}/late_outcomes/{field}_pct", 100.0 * outcomes[field])
    macro = outcomes.get("macro") or {}
    for field in ("subjects", "above"):
        numbers.add(f"{key}/late_outcomes/macro/{field}", macro.get(field))
    for field in ("first", "expected"):
        if macro.get(field) is not None:
            numbers.add(f"{key}/late_outcomes/macro/{field}_pct", 100.0 * macro[field])


def numbers_of(decision: dict) -> Numbers:
    """Every number the paper cites, from DECISION.json."""
    numbers = Numbers()

    # The benchmark and the campaign.
    subjects = decision.get("subjects") or []
    k_of = {row["format"]: row["classes_producible"] for row in subjects}
    numbers.add("subjects/count", len(subjects))
    for row in subjects:
        for field, name in (("classes_producible", "k"), ("classes_declared", "declared"),
                            ("classes_inferred", "inferred"),
                            ("specification_lines", "lines"),
                            ("implementations", "implementations"), ("parser", "parser"),
                            ("ceiling_seconds", "ceiling"), ("budget_seconds", "budget")):
            numbers.add(f"subjects/{row['format']}/{name}", row.get(field))
    for field, name, additive in (("classes_producible", "k", True),
                                  ("classes_declared", "declared", True),
                                  ("classes_inferred", "inferred", True),
                                  ("specification_lines", "lines", True),
                                  ("implementations", "implementations", True),
                                  ("ceiling_seconds", "ceiling", False),
                                  ("budget_seconds", "budget", False)):
        numbers.summary(f"subjects/{name}", [row.get(field) for row in subjects], additive)
    failed = decision.get("failed_units") or {}
    numbers.add("campaign/failed_units",
                sum(len(v) for v in failed.values() if isinstance(v, (list, dict))))
    testing = decision.get("testing") or {}
    labels = testing.get("labels_check") or {}
    numbers.add("campaign/labels_checked", labels.get("checked"))
    numbers.add("campaign/label_mismatches", len(labels.get("mismatches") or []))
    sides = testing.get("sides_check") or {}
    numbers.add("campaign/sides_checked", sum((v or {}).get("checked", 0) for v in sides.values()))
    numbers.add("campaign/side_mismatches",
                sum(len((v or {}).get("mismatches") or []) for v in sides.values()))

    # RQ2: how each arm spreads its inputs over the declared classes.
    unevenness = decision.get("rq2") or {}
    fields = ("top_share", "evenness", "missed_300", "never_300", "missed_600", "never_600",
              "valid_300", "validity_300", "valid_600", "validity_600", "predicted")
    for subject, row in unevenness.items():
        for arm, entry in row.get("arms", {}).items():
            prefix = f"rq2/{subject}/{arm}"
            for field in fields:
                numbers.add(f"{prefix}/{field}", entry.get(field))
            if entry.get("predicted") is None and entry.get("shares"):
                # As TABLES.md: chance never sees a class the arm never produced.
                numbers.add(f"{prefix}/predicted", "never")
            if entry.get("top_share") is not None:
                numbers.add(f"{prefix}/top_share_pct", 100.0 * entry["top_share"])
            numbers.add(f"{prefix}/lasted", entry.get("long_lasted"))
            numbers.add(f"{prefix}/cut", entry.get("long_cut") or "--")
            observed = entry.get("observed") or {}
            numbers.add(f"{prefix}/observed", observed.get("value"),
                        censored=bool(observed.get("censored")))
            numbers.add(f"{prefix}/observed/censored", observed.get("censored"))
            numbers.add(f"{prefix}/observed/reached", observed.get("reached"))
    arms = sorted({arm for row in unevenness.values() for arm in row.get("arms", {})}, key=_arm_order)
    for arm in arms:
        rows = [(row, row["arms"][arm]) for row in unevenness.values() if arm in row.get("arms", {})]
        entries = [entry for _row, entry in rows]
        for field in ("top_share", "evenness", "missed_300", "never_300", "missed_600",
                      "never_600", "valid_300", "validity_300", "valid_600", "validity_600"):
            numbers.summary(f"rq2/{arm}/{field}", [e.get(field) for e in entries])
        numbers.summary(f"rq2/{arm}/top_share_pct",
                        [None if e.get("top_share") is None else 100.0 * e["top_share"]
                         for e in entries])
        for field in ("missed_300", "never_300", "missed_600", "never_600"):
            numbers.add(f"rq2/{arm}/{field}/subjects_any",
                        sum(1 for e in entries if (e.get(field) or 0) > 0))
        numbers.add(f"rq2/{arm}/predicted/never",
                    sum(1 for e in entries if e.get("predicted") is None))
        numbers.summary(f"rq2/{arm}/predicted", [e.get("predicted") for e in entries])
        numbers.summary(f"rq2/{arm}/predicted_per_k",
                        [None if e.get("predicted") is None or not row.get("k")
                         else e["predicted"] / row["k"] for row, e in rows])
        numbers.add(f"rq2/{arm}/observed/reached", sum(
            1 for e in entries if (e.get("observed") or {}).get("value") is not None
            and not (e.get("observed") or {}).get("censored", True)))
        cut = [re.match(r"(\d+)", str(e.get("long_cut") or "")) for e in entries]
        numbers.add(f"rq2/{arm}/cut/runs", sum(int(m.group(1)) for m in cut if m))

    # RQ3: Tablao against each baseline, its medians and the ablations; RQ1: the setup.
    turns = decision.get("rq3") or {}
    codes = (testing.get("code_classes") or {}).get("subjects") or {}
    groups_of = {s: (row.get("groups") or {}).get("1.0") for s, row in codes.items()}
    counted: dict[str, dict[str, dict[str, float]]] = {}
    denominators: dict[str, dict] = {}
    for metric, medians in (turns.get("medians") or {}).items():
        of = k_of if metric in ("classes@k", "classes@T") else (
            groups_of if metric == "groups@k" else None)
        counted[metric] = _medians(numbers, f"rq3/{metric}", medians, metric, of)
        denominators[metric] = of or {}
    for baseline, metrics in (turns.get("tests") or {}).items():
        for metric, family in metrics.items():
            _family(numbers, f"rq3/{metric}/{baseline}", family)
            mine = (counted.get(metric) or {}).get("tablao") or {}
            theirs = (counted.get(metric) or {}).get(baseline) or {}
            common = [s for s in mine if s in theirs]
            if common:
                # Tablao's share minus the baseline's, over the subjects where both have one.
                total = sum(denominators[metric][s] for s in common)
                numbers.add(f"rq3/{metric}/{baseline}/gain_pts",
                            100.0 * (sum(mine[s] for s in common)
                                     - sum(theirs[s] for s in common)) / total)
    ablations = turns.get("ablations") or {}
    for arm, family in ablations.items():
        _family(numbers, f"rq3/ablation/{arm}", family)
    numbers.add("rq3/ablations/count", len(ablations))
    numbers.add("rq3/ablations/tablao_ahead",
                sum(1 for f in ablations.values() if f.get("wins", 0) > f.get("losses", 0)))
    numbers.add("rq3/ablations/tablao_behind",
                sum(1 for f in ablations.values() if f.get("losses", 0) > f.get("wins", 0)))
    numbers.add("rq3/ablations/any_win", sum(1 for f in ablations.values() if f.get("wins")))
    numbers.add("rq3/ablations/any_loss", sum(1 for f in ablations.values() if f.get("losses")))
    numbers.add("rq3/ablations/wins/total", sum(f.get("wins", 0) for f in ablations.values()))
    numbers.add("rq3/ablations/losses/total",
                sum(f.get("losses", 0) for f in ablations.values()))
    inferred = turns.get("inferred") or {}
    _family(numbers, "rq3/inferred", inferred.get("test"))
    within: dict[str, list[tuple]] = {}
    for subject, row in (inferred.get("rows") or {}).items():
        numbers.add(f"rq3/inferred/{subject}/predicted", row.get("predicted"))
        for arm, entry in (row.get("arms") or {}).items():
            prefix = f"rq3/inferred/{subject}/{arm}"
            numbers.add(f"{prefix}/classes", entry.get("classes"))
            numbers.add(f"{prefix}/within", entry.get("within"))
            every = entry.get("every") or {}
            numbers.add(f"{prefix}/every", every.get("value"), censored=bool(every.get("censored")))
            numbers.add(f"{prefix}/every/censored", every.get("censored"))
            numbers.add(f"{prefix}/every/reached", every.get("reached"))
            if entry.get("classes") and entry.get("within") is not None:
                within.setdefault(arm, []).append((entry["within"], entry["classes"]))
    for arm, pairs in within.items():
        numbers.add(f"rq3/inferred/{arm}/share_pct",
                    100.0 * sum(w for w, _c in pairs) / sum(c for _w, c in pairs))
        numbers.add(f"rq3/inferred/{arm}/all", sum(1 for w, c in pairs if w >= c))
        numbers.add(f"rq3/inferred/{arm}/subjects", len(pairs))
    setup = (decision.get("rq1") or {}).get("setup") or {}
    for subject, row in setup.items():
        numbers.add(f"rq1/setup/{subject}/inference_median", row.get("inference_median"))
        numbers.add(f"rq1/setup/{subject}/inference_max", row.get("inference_max"))
        numbers.add(f"rq1/setup/{subject}/inferred_classes", row.get("inferred_classes"))
        numbers.add(f"rq1/setup/{subject}/failed", row.get("failed"))
        numbers.add(f"rq1/setup/{subject}/timed_out", row.get("timed_out"))
        for arm, seconds in (row.get("setup") or {}).items():
            numbers.add(f"rq1/setup/{subject}/{arm}", seconds)
    numbers.summary("rq1/setup/inference_median",
                    [row.get("inference_median") for row in setup.values()])
    numbers.summary("rq1/setup/inference_max", [row.get("inference_max")
                                                for row in setup.values()])
    for arm in sorted({a for row in setup.values() for a in (row.get("setup") or {})},
                      key=_arm_order):
        numbers.summary(f"rq1/setup/{arm}", [(row.get("setup") or {}).get(arm)
                                             for row in setup.values()])
    numbers.add("rq1/setup/failed", sum(row.get("failed", 0) for row in setup.values()))
    numbers.add("rq1/setup/timed_out", sum(row.get("timed_out", 0) for row in setup.values()))

    # RQ1: necessity by widening and invariance by rewriting.
    origin = decision.get("rq1") or {}
    verdicts = ("standard", "reader", "either", "oracle")
    shares3: dict[str, list[float]] = {verdict: [] for verdict in verdicts}
    controls, widened, measured, by_fandango = [], 0, 0, 0
    necessity = origin.get("necessity") or {}
    for subject, row in necessity.items():
        for widening, entry in row.items():
            if not isinstance(entry, dict):
                continue
            prefix = f"rq1/necessity/{subject}/{widening}"
            for field in ("inputs", "measured", "exercised"):
                numbers.add(f"{prefix}/{field}", entry.get(field))
            if entry.get("exercised") is not None:
                numbers.add(f"{prefix}/exercised_pct", 100.0 * entry["exercised"])
            for verdict in verdicts:
                rejected = entry.get(f"rejected_{verdict}") or {}
                share = rejected.get("share")
                numbers.add(f"{prefix}/{verdict}", share)
                numbers.add(f"{prefix}/{verdict}_pct", None if share is None else 100.0 * share)
                for bound, value in zip(("low", "high"), rejected.get("ci") or []):
                    numbers.add(f"{prefix}/{verdict}_pct/{bound}", 100.0 * value)
                if widening == "control":
                    if verdict == "either" and share is not None:
                        controls.append(share)
                elif share is not None:
                    shares3[verdict].append(share)
            if widening == "control":
                continue
            widened += 1
            measured += 1 if entry.get("measured") else 0
            by_fandango += 1 if "fandango" in (entry.get("generators") or []) else 0
    numbers.add("rq1/necessity/subjects", len(necessity))
    numbers.add("rq1/necessity/widened", widened)
    numbers.add("rq1/necessity/measured", measured)
    numbers.add("rq1/necessity/unmeasured", widened - measured)
    numbers.add("rq1/necessity/fandango", by_fandango)
    numbers.add("rq1/necessity/not_widened",
                sum(len(v) for v in (origin.get("not_widened") or {}).values()))
    for verdict, values in shares3.items():
        numbers.summary(f"rq1/necessity/{verdict}", values)
        numbers.summary(f"rq1/necessity/{verdict}_pct", [100.0 * v for v in values])
        numbers.add(f"rq1/necessity/{verdict}/rejecting", sum(1 for v in values if v > 0))
    numbers.summary("rq1/necessity/control_pct", [100.0 * v for v in controls])
    rewrites, ari, a12 = 0, [], []
    invariance = origin.get("invariance") or {}
    for subject, row in invariance.items():
        for rewrite, entry in row.items():
            if not isinstance(entry, dict):
                continue
            for field in ("ari", "a12", "within_k_median", "classes", "k", "matched", "inputs",
                          "determined"):
                numbers.add(f"rq1/invariance/{subject}/{rewrite}/{field}", entry.get(field))
            if rewrite != "original":
                rewrites += 1
                ari.append(entry.get("ari"))
                a12.append(entry.get("a12"))
    numbers.add("rq1/invariance/subjects", len(invariance))
    numbers.add("rq1/invariance/rewrites", rewrites)
    numbers.add("rq1/invariance/identical",
                sum(1 for value in ari if value is not None and value >= 1.0 - 1e-12))
    numbers.summary("rq1/invariance/ari", ari)
    numbers.summary("rq1/invariance/a12", a12)

    # RQ2 and RQ3: code, diversity and what classes say about code (legacy rq4 keys).
    for part in ("coverage", "diversity"):
        entry = testing.get(part) or {}
        for baseline, metrics in (entry.get("tests") or {}).items():
            for metric, family in metrics.items():
                _family(numbers, f"rq4/{part}/{metric}/{baseline}", family)
        for baseline, metrics in (entry.get("pooled") or {}).items():
            for metric, pooled in metrics.items():
                _pooled(numbers, f"rq4/{part}/{metric}/{baseline}/pooled", pooled)
        medians = entry.get("medians") or {}
        for metric in sorted({m for row in medians.values() for arm in row.values()
                              for m in (arm or {})}):
            _medians(numbers, f"rq4/{part}/{metric}", medians, metric)
    long_coverage = testing.get("long_coverage") or {}
    for subject, row in long_coverage.items():
        for arm, entry in (row or {}).items():
            for point, value in ((entry or {}).get("at") or {}).items():
                numbers.add(f"rq4/long/{subject}/{arm}/at/{point}", value)
            numbers.add(f"rq4/long/{subject}/{arm}/end", (entry or {}).get("end"))
            numbers.add(f"rq4/long/{subject}/{arm}/inputs", (entry or {}).get("inputs"))
    for arm in MAIN_ARMS:
        numbers.summary(f"rq4/long/{arm}/end", [((row or {}).get(arm) or {}).get("end")
                                                for row in long_coverage.values()])
    for subject, row in codes.items():
        prefix = f"rq4/codeclasses/{subject}"
        for field in ("items", "accuracy", "balanced", "majority", "size", "null_max",
                      "null_mean", "classes", "pairs", "separable_pairs", "separable_classes",
                      "separable_null_max"):
            numbers.add(f"{prefix}/{field}", row.get(field))
        numbers.add(f"{prefix}/separable_pairs_share", row.get("separable"))
        numbers.add(f"{prefix}/groups", groups_of.get(subject))
        numbers.add(f"{prefix}/groups_1.1", (row.get("groups") or {}).get("1.1"))
    for field in ("accuracy", "balanced", "majority", "size", "null_max"):
        numbers.summary(f"rq4/codeclasses/{field}", [row.get(field) for row in codes.values()])
    numbers.summary("rq4/codeclasses/separable_pairs_share",
                    [row.get("separable") for row in codes.values()])
    pooled_codes = (testing.get("code_classes") or {}).get("pooled") or {}
    for field in ("subjects", "accuracy_median", "accuracy_mean", "balanced_median",
                  "majority_mean", "size_mean", "null_max", "above_null", "pairs",
                  "separable_pairs", "classes", "separable_classes"):
        numbers.add(f"rq4/codeclasses/pooled/{field}", pooled_codes.get(field))
    for level, groups in (pooled_codes.get("groups") or {}).items():
        numbers.add(f"rq4/codeclasses/pooled/groups_{level}", groups)
    if "above_null" in pooled_codes:
        numbers.add("rq4/codeclasses/above_null", pooled_codes["above_null"])
    else:
        numbers.add("rq4/codeclasses/above_null", sum(
            1 for row in codes.values() if row.get("accuracy") is not None
            and row.get("null_max") is not None and row["accuracy"] > row["null_max"]))
    for kind, entry in (testing.get("novelty") or {}).items():
        _novelty(numbers, f"rq4/novelty/{kind}", entry)
    gap = (testing.get("coverage_gap") or {}).get("summary") or {}
    for kind, entry in gap.items():
        for view, by_baseline in (entry or {}).items():
            for baseline, points in (by_baseline or {}).items():
                for point, row in (points or {}).items():
                    key = f"rq4/gap/{kind}/{view}/{baseline}/{point}"
                    for field in ("ahead", "behind", "tied", "median"):
                        numbers.add(f"{key}/{field}", row.get(field))
                    if row.get("median") is not None:
                        numbers.add(f"{key}/median_pts", 100.0 * row["median"])
                    _pooled(numbers, f"{key}/pairs", row.get("pairs"))
    for arm, row in ((testing.get("attribution") or {}).get("arms") or {}).items():
        prefix = f"rq4/attribution/{arm}"
        for field in ("runs", "lacked", "lacked_median", "attributed", "share", "null",
                      "missing_median", "recovered_missing", "recovered_seen", "chance"):
            numbers.add(f"{prefix}/{field}", row.get(field))
        for field in ("share", "null", "recovered_missing", "recovered_seen"):
            if row.get(field) is not None:
                numbers.add(f"{prefix}/{field}_pct", 100.0 * row[field])
        for field, names in (("runs_recovered", ("runs_more", "runs_less", "runs_same")),
                             ("subjects", ("subjects_more", "subjects_less", "subjects_same"))):
            for name, value in zip(names, row.get(field) or []):
                numbers.add(f"{prefix}/recovered/{name}", value)
        numbers.add(f"{prefix}/recovered/p_runs", row.get("p_runs"))
        numbers.add(f"{prefix}/recovered/p_subjects", row.get("p_subjects"))

    # RQ4: the deviations of the subjects' implementations and of the reader population.
    for instrument, entry in (decision.get("rq4") or {}).items():
        if not isinstance(entry, dict):
            continue
        for part in ("tests", "sensitivity"):
            for baseline, metrics in (entry.get(part) or {}).items():
                for metric, family in metrics.items():
                    _family(numbers, f"rq4/{instrument}/{metric}/{baseline}", family)
        for baseline, metrics in (entry.get("pooled") or {}).items():
            for metric, pooled in metrics.items():
                _pooled(numbers, f"rq4/{instrument}/{metric}/{baseline}/pooled", pooled)
        medians = entry.get("medians") or {}
        for metric in sorted({m for row in medians.values() for arm in row.values()
                              for m in (arm or {})}):
            _medians(numbers, f"rq4/{instrument}/{metric}", medians, metric)
        only = [row for rows in (entry.get("only") or {}).values() for row in rows or []]
        for arm in MAIN_ARMS:
            mine = [row for row in only if row.get("arm") == arm]
            numbers.add(f"rq4/{instrument}/only/{arm}", len(mine))
            numbers.summary(f"rq4/{instrument}/only/{arm}/first_position",
                            [row.get("first_position") for row in mine])
        _novelty(numbers, f"rq4/{instrument}/novelty", entry.get("novelty"))
        runs = entry.get("runs") or {}
        if runs:
            numbers.add(f"rq4/{instrument}/ran", max((row.get("readers") or 0)
                                                     for row in runs.values()))
        if entry.get("seeds") is not None:
            numbers.add(f"rq4/{instrument}/seeds", len(entry["seeds"]))
        if entry.get("incomplete") is not None:
            numbers.add(f"rq4/{instrument}/incomplete", len(entry["incomplete"]))
    return numbers


# ------------------------------------------------------------------------------------ tables


def _slug(text: str) -> str:
    text = text.replace("Â12", "a12").lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def _cells(line: str) -> list[str]:
    """A Markdown table row's cells; a pipe escaped as \\| is part of its cell."""
    inner = line.strip()
    inner = inner[1:] if inner.startswith("|") else inner
    inner = inner[:-1] if inner.endswith("|") and not inner.endswith("\\|") else inner
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", inner)]


def tables_of(markdown: str) -> list[tuple[str, str, list[str], list[list[str]]]]:
    """Every table of a Markdown text: (name, headings, alignment per column, rows), the first
    row the header. The name joins the RQ, the headings below it and the label line just above
    the table (a short line ending in a colon), as `rq3-code-coverage-branches-30`."""
    found, headings = [], {}
    names: dict[str, int] = {}
    lines = markdown.splitlines()
    label = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        heading = re.match(r"(#{2,6}) (.*)", line)
        if heading:
            level = len(heading.group(1))
            headings = {lv: text for lv, text in headings.items() if lv < level}
            headings[level] = heading.group(2).strip()
            label = ""
        elif line.startswith("|") and i + 1 < len(lines) and re.fullmatch(
                r"\|(\s*:?-+:?\s*\|)+", lines[i + 1].strip()):
            header, rule = _cells(line), _cells(lines[i + 1])
            if len(rule) != len(header):
                raise ValueError(f"the separator of the table under {headings} has {len(rule)} "
                                 f"cells, its header {len(header)}")
            rows = []
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1
            for row in rows:
                if len(row) != len(header):
                    raise ValueError(f"a row of the table under {headings} has {len(row)} "
                                     f"cells, its header {len(header)}: {row}")
            top = headings.get(2, "")
            rq = re.match(r"(RQ\d)", top)
            parts = [rq.group(1) if rq else top] + [headings[lv] for lv in sorted(headings)
                                                    if lv > 2] + [label]
            base = _slug(" ".join(p for p in parts if p)) or "table"
            names[base] = names.get(base, 0) + 1
            name = base if names[base] == 1 else f"{base}-{names[base]}"
            align = ["r" if cell.endswith(":") else "l" for cell in rule]
            path = " > ".join([*(headings[lv] for lv in sorted(headings)), *([label] if label
                                                                             else [])])
            found.append((name, path, align, [header, *rows]))
            label = ""
            continue
        elif line.strip():
            text = line.strip()
            label = text[:-1] if text.endswith(":") and len(text) <= 80 else ""
        i += 1
    return found


_EXPONENT = re.compile(r"(\d(?:\.\d+)?)e([+-]?)0*(\d+)")


def _cell(text: str, header: bool = False) -> str:
    """One cell for a tabular, as `number` prints values: a missing value (-) as --, a leading
    minus as a minus sign, scientific notation as a power of ten, inf as the infinity sign; in
    a header a range such as 1-10 with an en dash; and a leading bracket braced so that it is
    not read as the optional argument of the \\\\ before."""
    if text in ("-", "–"):
        return "--"
    parts = []
    for token in re.split(r"(\s+)", text):
        if token in ("-", "–"):
            parts.append("--")
        elif token.lower() == "inf" or token.lower() == "[inf," or token.lower() == "inf]":
            parts.append(escape(token.lower().replace("inf", "\x00")).replace(
                "\x00", r"\ensuremath{\infty}"))
        else:
            parts.append(token)
    out = "".join(escape(p) if "\\ensuremath" not in p and p != "--" else p for p in parts)
    out = _EXPONENT.sub(lambda m: rf"\ensuremath{{{m.group(1)}\times10^{{{m.group(2)}{m.group(3)}}}}}",
                        out)
    if header:
        out = re.sub(r"(?<=\d)-(?=\d)", "--", out)
    # A minus sign before a number that does not follow a word (+0.7/-0.3, -2.2).
    out = re.sub(r"(?<![\w.{}-])-(?=\d)", r"\\ensuremath{-}", out)
    if out.startswith("["):
        out = "{[}" + out[1:]
    return out


def tabular(headings: str, align: list[str], rows: list[list[str]]) -> str:
    """A booktabs tabular of a table's rows, the first the header."""
    lines = [f"% Generated by scripts/paper.py from TABLES.md ({escape(headings)}); do not edit.",
             rf"\begin{{tabular}}{{{''.join(align)}}}", r"\toprule",
             " & ".join(_cell(cell, header=True) for cell in rows[0]) + r" \\", r"\midrule"]
    lines += [" & ".join(_cell(cell) for cell in row) + r" \\" for row in rows[1:]]
    lines += [r"\bottomrule", r"\end{tabular}%"]
    return "\n".join(lines) + "\n"


# -------------------------------------------------------------------------------------- main


def write(analysis: Path, output: Path, peach: Path | None = None,
          catalog: Path | None = None) -> list[Path]:
    """numbers.tex and tables/*.tex from `analysis`'s DECISION.json and TABLES.md."""
    decision = json.loads((analysis / "DECISION.json").read_text())
    numbers = numbers_of(decision)
    output.mkdir(parents=True, exist_ok=True)
    tables = output / "tables"
    tables.mkdir(exist_ok=True)
    written = []
    markdown = analysis / "TABLES.md"
    if markdown.exists():
        for name, headings, align, rows in tables_of(markdown.read_text()):
            path = tables / f"{name}.tex"
            path.write_text(tabular(headings, align, rows))
            written.append(path)
            numbers.add(f"tables/{name}/rows", len(rows) - 1)
    # The source is named without its folder, so that the file reveals no local path.
    latex = numbers.latex("the analysis's DECISION.json")
    if peach:
        for test in ("Free",):
            for filename in ("peach-numbers.tex", "coverage-numbers.tex", "branches-numbers.tex"):
                path = peach / test / filename
                if not path.is_file():
                    raise FileNotFoundError(f"missing Peach paper numbers: {path}")
                latex += "\n" + path.read_text()
    if catalog:
        latex += "\n" + catalog.read_text()
    (output / "numbers.tex").write_text(latex)
    # Drop obsolete exports after headings change, but preserve other table sources.
    if markdown.exists():
        current = set(written)
        for path in tables.glob("*.tex"):
            if path not in current and path.read_text().startswith(
                    "% Generated by scripts/paper.py from TABLES.md "):
                path.unlink()
    count = latex.count("\\csname tn@")
    print(f"{output / 'numbers.tex'}: {count} numbers; {tables}: "
          f"{len(written)} tables")
    return [output / "numbers.tex", *written]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("analysis", type=Path, help="the analysis folder (DECISION.json, "
                                                    "TABLES.md)")
    parser.add_argument("--output", type=Path, help="default: <analysis>/paper")
    parser.add_argument("--peach", type=Path, help="folder containing Free and Default results")
    parser.add_argument("--catalog", type=Path, help="bug catalog's generated LaTeX numbers")
    args = parser.parse_args()
    write(args.analysis, args.output or args.analysis / "paper", args.peach, args.catalog)


if __name__ == "__main__":
    main()
