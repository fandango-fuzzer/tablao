#!/usr/bin/env python3
"""The evaluation's analysis: every table and test, computed from the campaign's raw records.

Reads under `--campaign` the three views of scripts/campaign.py's runs (p1 same inputs, p2 same
time, long 10 minutes; any may be absent), the differential files of scripts/defects.py
(`p1/<subject>/differential/`), the reader population's recorded results
(`readers/RQ4.json`) and RQ1's specification experiments (`specs/*.json`), each if present, and
writes:

    DECISION.json   every test with its statistics, and the data scripts/figures.py draws
    TABLES.md       the tables of RQ1 to RQ4 (also printed)
    sides/          the branch sides of each distinct p1 input, measured once and cached
                    (scripts/sides.py, which runs the parsers; `--no-sides` skips it and the
                    analyses of scripts/classcode.py that read them)

Classes. A declared class is one of the subject's labeller, an inferred class one of Tablao's.
A subject's observed classes are the declared classes that any arm produced in any stored run
(shared-engine p1/long records and Peach records); k is their number. An arm's class frequencies are the shares of its
valid outputs in each declared class, pooled over the seeds of the view where it delivered the
most (long, p2 or p1).

Metrics. `classes@k` counts the observed classes among an arm's first k p1 inputs,
`groups@k` the code groups among them (declared classes whose inputs reach the same parser code
count as one, scripts/classcode.py), `classes@T` the observed classes among its outputs within
the subject's budget T (p2), `branches@300` the parser branches within its first 300 p1 inputs,
and `deviations@n` the distinct deviations within its first n p1 inputs, of the subjects'
implementations (one implementation and how it departs from the majority, `deviations`) or of
the reader population (one reader's signature). The inputs to every class of a run are the
position of its first valid output by which every observed class has appeared, censored at
the end of the view (the subject's longest: the long view, else per seed the longer of p1 and
p2).
The predicted inputs to every class are the expected number of draws that see every observed
class when each draw falls into class i with the arm's frequency p_i (the coupon collector with
unequal probabilities). A unit in which an arm delivered nothing scores zero for it (the
missing-suite rule); an arm that never ran on a subject is not compared there. Tablao is
compared with an arm on the seeds that arm ran (all full-run configurations use 30 seeds).

Tests. Two-sided Mann-Whitney U with a permutation p-value (`--resamples` permutations, fixed
seed), the Vargha-Delaney Â12 with a bootstrap interval, and the Hodges-Lehmann shift with its
exact interval. Holm's correction at 0.05 within each family: one comparison and one metric
(for RQ4, and one instrument), across the subjects. A win is an adjusted p below 0.05 with Â12
above 0.5, a loss the same with Â12 below 0.5, otherwise a tie. The code analyses used in
RQ2 and RQ3 and the deviation analyses in RQ4 resample runs, not inputs (at most
`NOVELTY_RESAMPLES` times), and sign-test runs or subject and seed pairs. Usage:

    .venv/bin/python scripts/analyze.py --campaign results/campaign --output results/campaign/analysis
"""
from __future__ import annotations

import argparse
import functools
import gzip
import json
import math
import os
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from harness import formats  # noqa: E402
from harness.arms import MAIN_ARMS, TABLAO_ABLATIONS  # noqa: E402
from harness.effects import (  # noqa: E402
    a12_fast, a12_interval, hodges_lehmann, mann_whitney_permutation,
)
from harness.subjects import BENCHMARK  # noqa: E402
from scripts import classcode, sides  # noqa: E402

ALPHA = 0.05
TREATMENT = "tablao"
NO_TURNS = "tablao-noturns"
NO_PARTITION = "tablao-nopartition"
# Tablao's three baselines: Tablao without turns, Tablao without a partition and Fandango.
BASELINES = tuple(arm for arm in MAIN_ARMS if arm != TREATMENT)
# RQ2's arms, which leave the class to chance, and Tablao as the reference.
CHANCE = ("fandango", NO_PARTITION, NO_TURNS)
PRIMARY = "classes@k"
# Tablao's own classes among the first c inputs, c their number: one round. Tablao without
# turns has the same classes; Tablao without a partition has one, so it is not compared there.
INFERRED = "inferred@c"
# What covering the classes early gives a tester: parser coverage within the first k inputs (k
# the declared classes), 30, 120 and 300; the diversity of the first 120 inputs; and, from each
# stored input's own branch sides (scripts/sides.py), the analyses of scripts/classcode.py.
COVERAGE = ("branches@k", "branches@30", "branches@120", "branches@300", "lines@300")
DIVERSITY = ("div_distinct_productions", "div_distinct_kpaths", "div_unique_outputs",
             "div_mean_pairwise_distance", "udiv_size_entropy", "udiv_byte4_distance")
DIVERSITY_NAMES = {"div_distinct_productions": "distinct productions",
                   "div_distinct_kpaths": "distinct k-paths",
                   "div_unique_outputs": "distinct outputs",
                   "div_mean_pairwise_distance": "structural distance",
                   "udiv_size_entropy": "size entropy",
                   "udiv_byte4_distance": "byte 4-gram distance"}
# The code groups among the first k inputs: declared classes whose inputs reach the same parser
# code count as one (classcode.code_classes).
GROUPS = "groups@k"
RQ3_METRICS = (PRIMARY, GROUPS, "classes@T", "branches@300")
# The kinds of new code: a branch side with the AFL bucket of its hit count, and a branch side.
CODE_KINDS = ("buckets", "sides")
# The novelty analysis's seed-bootstrap resamples, at most (each resamples every seed).
NOVELTY_RESAMPLES = 2000
# Defects: distinct deviations (one implementation and how it departs from the majority, an
# atom of a disagreement signature; for the readers, a signature is one reader's deviation).
DEFECTS = ("deviations@30", "deviations@120", "deviations@300")
DEFECT_PREFIXES = (30, 120, 300)
CLEAN_DEFECTS = tuple(f"clean_{name}" for name in DEFECTS)
ABLATIONS = tuple(arm for arm in TABLAO_ABLATIONS if arm not in MAIN_ARMS)
INSTRUMENTS = ("implementations", "readers")
CURVE_POINTS = (1, 2, 3, 5, 8, 12, 16, 20, 25, 30, 40, 50, 60, 80, 100, 120, 160, 200, 250, 300,
                400, 500, 650, 800, 1000, 1500, 2000, 3000, 5000, 8000, 12000, 20000, 30000,
                50000, 100000)
# Signatures against seconds after setup.
TIME_POINTS = (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 300, 450, 600)


# --- records ----------------------------------------------------------------------------------

def load(stage: Path) -> dict[str, list[dict]]:
    """Per subject, its units in seed order: {"seed", "record", "path"}."""
    units: dict[str, list[dict]] = {}
    if not stage.is_dir():
        return units
    for folder in sorted(p for p in stage.iterdir() if p.is_dir()):
        for path in sorted(folder.glob("seed_*.json"), key=lambda p: int(p.stem.split("_")[1])):
            record = json.loads(path.read_text())
            units.setdefault(folder.name, []).append(
                {"seed": record["seed"], "record": record, "path": path})
    return units


@functools.lru_cache(maxsize=64)
def _suites(path: Path) -> dict[str, list[bytes]]:
    with gzip.open(path.with_suffix(".suites.json.gz"), "rt") as stream:
        return {arm: [bytes.fromhex(h) for h in hexes] for arm, hexes in json.load(stream).items()}


@functools.lru_cache(maxsize=None)
def _spec(name: str):
    return formats.load(name)


@functools.lru_cache(maxsize=64)
def _labels(path: Path, name: str, arm: str) -> tuple:
    """The declared class of each stored input of an arm in one unit (None: no declared one).
    A labeller that fails raises (sides.declared): a missing dependency must stop the analysis,
    not leave every input without a class."""
    spec = _spec(name)
    return tuple(sides.declared(spec, raw) for raw in _suites(path).get(arm, []))


def label_check(p1: dict[str, list[dict]]) -> dict:
    """The labels against the records: per unit and arm, the declared classes of its stored
    suite counted against the record's `class_counts`, which the campaign counted with the same
    labeller over all of the arm's inputs. P1 stores every input, so the counts must be equal;
    a suite shorter than the record's inputs may hold at most the recorded count. Returns the
    units and arms checked and one line per mismatch."""
    checked, mismatches = 0, []
    for name in BENCHMARK:
        classes = tuple(str(label) for label in _spec(name).classes)
        for unit in p1.get(name, []):
            for arm in unit["record"].get("arm_order", ()):
                entry = entry_of(unit, arm)
                if entry is None:
                    continue
                counted = Counter(label for label in _labels(unit["path"], name, arm)
                                  if label is not None)
                recorded = entry.get("class_counts", {})
                whole = len(_suites(unit["path"]).get(arm, [])) >= entry["attained"]
                checked += 1
                for label in classes:
                    mine, theirs = counted.get(label, 0), recorded.get(label, 0)
                    if mine != theirs if whole else mine > theirs:
                        mismatches.append(f"{name} seed {unit['seed']} {arm}: {label} "
                                          f"labelled {mine}, recorded {theirs}")
    return {"checked": checked, "mismatches": mismatches}


def ran(units: list[dict], arm: str) -> bool:
    """Whether the arm ran in any unit of a subject (an arm that never ran is not compared)."""
    return any(arm in unit["record"].get("arm_order", ()) for unit in units)


def paired(units: list[dict], arm: str) -> list[dict]:
    """The units that ran `arm`, those that failed as a whole among them (their record keeps the
    unit's arms; every arm scores zero there)."""
    return [unit for unit in units if arm in unit["record"].get("arm_order", ())]


def entry_of(unit: dict, arm: str) -> dict | None:
    """An arm's entry in a unit, None where it delivered nothing (or the unit failed)."""
    record = unit["record"]
    return None if "unit_error" in record else record.get(arm)


def evenness(counts, k: int) -> float:
    """Shannon entropy of `counts` over k categories, divided by log k: 1 when every category
    has the same count, 0 when one holds everything (or nothing is counted)."""
    counts = [c for c in counts if c]
    total = sum(counts)
    if not total or k < 2:
        return 0.0
    return -sum(c / total * math.log(c / total) for c in counts) / math.log(k)


# --- classes ----------------------------------------------------------------------------------

def producible(name: str, *stages: dict[str, list[dict]]) -> tuple[str, ...]:
    """The declared classes any arm produced in any unit of the stages given, in the labeller's
    order."""
    seen = set()
    for stage in stages:
        for unit in stage.get(name, []):
            for arm in unit["record"].get("arm_order", ()):
                entry = entry_of(unit, arm) or {}
                seen.update(label for label, n in entry.get("class_counts", {}).items() if n)
    return tuple(str(label) for label in _spec(name).classes if str(label) in seen)


def observed_classes(name: str, campaign: Path, *stages) -> tuple[str, ...]:
    """Independent labels observed in shared-engine or Peach runs."""
    seen = set(producible(name, *stages))
    for path in (campaign / "peach/Free" / name).glob("seed_*.json"):
        record = json.loads(path.read_text())
        seen.update(label for _, label in record["inputs"] if label is not None)
    return tuple(str(label) for label in _spec(name).classes if str(label) in seen)


def exact_prefixes(p1: dict, classes_of: dict) -> dict:
    """Measure the observed-k prefix when it differs from the generation-time budget.

    Generation cannot know the union of labels of future runs. Its stored prefix uses the
    labeler's count; analysis measures the smaller observed-k prefix from the saved bytes.
    Original run records are left untouched on disk.
    """
    measured = {}
    for name, units in p1.items():
        spec, k = _spec(name), len(classes_of[name])
        if k == len(spec.classes):
            continue
        for unit in units:
            for arm in MAIN_ARMS:
                entry = entry_of(unit, arm)
                if not entry or not entry.get("attained"):
                    continue
                n = min(k, entry["attained"])
                if str(n) in entry.get("coverage_at", {}):
                    continue
                suite = _suites(unit["path"])[arm][:n]
                coverage = spec.measure(suite)
                entry.setdefault("coverage_at", {})[str(n)] = coverage
                measured.setdefault(name, {}).setdefault(arm, {})[str(unit["seed"])] = {
                    "inputs": n, **coverage}
    return measured


def discovery(unit: dict, name: str, arm: str) -> tuple[dict[str, int], int, int]:
    """An arm's class discovery in one unit's view: per declared class, the position of its
    first input; the number of inputs over which these positions are known (the whole view with
    `class_first`, else the stored suite); and the inputs of the view."""
    entry = entry_of(unit, arm)
    if entry is None:
        return {}, 0, 0
    if "class_first" in entry:
        return ({label: first[0] for label, first in entry["class_first"].items()},
                entry["attained"], entry["attained"])
    first: dict[str, int] = {}
    labels = _labels(unit["path"], name, arm)
    for position, label in enumerate(labels, 1):
        if label is not None:
            first.setdefault(label, position)
    return first, len(labels), entry["attained"]


def classes_within(unit: dict, name: str, arm: str, classes: tuple[str, ...], n: int) -> int:
    """The classes of `classes` among an arm's first n inputs of a unit (a suite shorter than n
    counts what it delivered)."""
    first, _known, _inputs = discovery(unit, name, arm)
    return sum(1 for label in classes if first.get(label, n + 1) <= n)


def to_every(unit: dict, name: str, arm: str, classes: tuple[str, ...]) -> tuple[int, bool]:
    """The inputs by which every class of `classes` has appeared in a unit's view, and whether
    the count is censored (not every class appeared within the known inputs; the count is then
    the end of the view, or of the stored suite if the view holds every class beyond it)."""
    first, known, inputs = discovery(unit, name, arm)
    if classes and all(label in first for label in classes):
        return max(first[label] for label in classes), False
    entry = entry_of(unit, arm) or {}
    held = {label for label, n in entry.get("class_counts", {}).items() if n}
    return (known if set(classes) <= held else inputs), True


def censored_median(observations: list[tuple[int, bool]]) -> dict:
    """The median of censored counts, censored ones ranked above every count: the median if it
    falls on counts and every censoring point is at least that high (so every censored count
    ranks above it), else a lower bound, the median of the counts and the censoring points
    (every true count is at least its own)."""
    if not observations:
        return {"value": None, "censored": False, "reached": "0/0"}
    ranked = sorted(observations, key=lambda o: (o[1], o[0]))
    low, high = ranked[(len(ranked) - 1) // 2], ranked[len(ranked) // 2]
    reached = f"{sum(1 for _n, censored in observations if not censored)}/{len(observations)}"
    if low[1] or high[1] or any(n < high[0] for n, censored in observations if censored):
        return {"value": statistics.median(n for n, _censored in observations), "censored": True,
                "reached": reached}
    return {"value": (low[0] + high[0]) / 2 if low != high else low[0], "censored": False,
            "reached": reached}


def frequencies(name: str, arm: str, classes: tuple[str, ...],
                views: dict[str, dict[str, list[dict]]]) -> dict | None:
    """An arm's class frequencies: per class of `classes`, its share of the arm's valid outputs
    pooled over the units of the view where the arm delivered the most (outputs in no class
    count toward the total); None if it delivered nothing."""
    best = None
    for view, stage in views.items():
        counts: Counter = Counter()
        total = 0
        for unit in stage.get(name, []):
            entry = entry_of(unit, arm)
            if entry:
                total += entry["attained"]
                counts.update(entry.get("class_counts", {}))
        if total and (best is None or total > best["inputs"]):
            best = {"view": view, "inputs": total,
                    "shares": {label: counts[label] / total for label in classes}}
    return best


def predicted(p: list[float], n: int) -> float:
    """Expected number of classes reached after n independent draws with class shares p."""
    return sum(1 - (1 - share) ** n for share in p)


def expected_draws(p: list[float], steps: int = 4000) -> float | None:
    """The expected number of independent draws that see every class when a draw falls into
    class i with probability p_i (the rest into none): the coupon collector with unequal
    probabilities, the integral over t of 1 - prod_i (1 - exp(-p_i t)) (Flajolet, Gardy and
    Thimonier, 1992). None if a class has no share."""
    if not p or min(p) <= 0:
        return None
    low, high = math.log(1e-6 / max(p)), math.log(60 / min(p))
    width = (high - low) / steps
    total = math.exp(low)  # the integrand is 1 below the lower end

    def term(u: float) -> float:
        t = math.exp(u)
        return (1 - math.prod(1 - math.exp(-share * t) for share in p)) * t

    previous = term(low)
    for step in range(1, steps + 1):
        current = term(low + step * width)
        total += (previous + current) / 2 * width
        previous = current
    return total


# --- metrics ----------------------------------------------------------------------------------

def metric(unit: dict, name: str, arm: str, metric_name: str,
           classes: tuple[str, ...]) -> float | None:
    """One arm's value of one metric in one unit; 0 where the arm delivered nothing, None where
    the record does not hold it."""
    entry = entry_of(unit, arm)
    if entry is None:
        return 0.0
    if metric_name == "classes@k":
        return float(classes_within(unit, name, arm, classes, len(classes)))
    if metric_name == "classes@T":
        return float(sum(1 for label in classes if entry.get("class_counts", {}).get(label)))
    if metric_name == "branches@end":
        return float(entry.get("branches", 0))
    if metric_name.startswith(("branches@", "lines@")):
        measure, at = metric_name.split("@")
        n = len(classes) if at == "k" else int(at)
        attained = min(entry["attained"], unit["record"].get("target", entry["attained"]))
        if attained == 0:
            return 0.0
        covered = entry["coverage_at"].get(str(min(n, attained)))
        if covered is None and at == "k":
            return None  # a record from before coverage within k was measured
        return float(covered[measure]) if covered else float(entry[measure])
    if metric_name in DIVERSITY:
        value = entry.get(metric_name)
        return None if value is None else float(value)
    raise KeyError(metric_name)


def class_values(classes_of: dict[str, tuple[str, ...]], groups: dict[str, dict] | None = None):
    """The value function of the class and coverage metrics, given each subject's classes and
    the code groups within k of each run (per subject, {(arm, seed): groups}; None: the code
    was not measured, and `groups@k` is not compared)."""
    def value_of(units: list[dict], name: str, arm: str, metric_name: str) -> list[float] | None:
        if not units or not ran(units, arm):
            return None
        if metric_name == GROUPS:
            if groups is None or name not in groups:
                return None
            values = []
            for unit in units:
                found = groups[name].get((arm, unit["seed"]))
                if found is None and (entry_of(unit, arm) or {}).get("attained"):
                    return None  # a run whose inputs were not measured
                values.append(float(found or 0))
            return values
        if metric_name == INFERRED:
            rounds = [inferred_round(unit, arm) for unit in units]
            if any(r is None and "unit_error" not in unit["record"]
                   for r, unit in zip(rounds, units)):
                return None  # an arm without inferred classes, or records without the sequence
            return [0.0 if r is None else float(r["within"]) for r in rounds]
        values = [metric(unit, name, arm, metric_name, classes_of[name]) for unit in units]
        return None if any(v is None for v in values) else values
    return value_of


def long_coverage(long: dict[str, list[dict]]) -> dict[str, dict]:
    """Per subject and main arm, the median branches over the 10-minute view after each of its
    coverage prefixes (inputs) and at its end."""
    result: dict[str, dict] = {}
    for name in BENCHMARK:
        units = long.get(name, [])
        per_arm = {}
        for arm in MAIN_ARMS:
            entries = [e for e in (entry_of(u, arm) for u in units) if e]
            if not entries:
                continue
            points = sorted({int(n) for e in entries for n in e.get("coverage_at", {})})
            per_arm[arm] = {
                "at": {n: statistics.median(e["coverage_at"][str(n)]["branches"]
                                            for e in entries if str(n) in e["coverage_at"])
                       for n in points},
                "end": statistics.median(e["branches"] for e in entries),
                "inputs": statistics.median(e["attained"] for e in entries)}
        if per_arm:
            result[name] = per_arm
    return result


# --- code -------------------------------------------------------------------------------------

def novelty(runs: list[dict], resamples: int) -> dict:
    """Whether an input of a new class has a new outcome more often than the inputs of seen
    classes next to it (classcode.class_novelty), over the runs of the arms that leave the
    class to chance, per subject and pooled; and per arm, Tablao's too, where Tablao's turns
    give every seed the same schedule of new classes, so position is not controlled."""
    chance = [run for run in runs if run["arm"] in CHANCE]
    turns = [run for run in runs if run["arm"] not in CHANCE]
    resamples = min(resamples, NOVELTY_RESAMPLES)
    result = (classcode.class_novelty(chance, resamples=resamples) if chance
              else {"pooled": None, "subjects": {}, "arms": {}})
    if turns:
        result["arms"].update(classcode.class_novelty(turns, resamples=resamples)["arms"])
    return {**result, "primary": list(CHANCE)}


def code_analyses(measured: dict[str, dict], k_of: dict[str, int], resamples: int) -> dict:
    """RQ2 and RQ3's analyses of each stored input's branch sides (scripts/sides.py's data per
    subject; scripts/classcode.py): the declared classes in the parser's code and their code
    groups, new code from a new class (a new branch side, and a new side-bucket pair), the
    coverage gap by input count, and the missed code of the missed classes."""
    data = {name: measured[name] for name in BENCHMARK
            if name in measured and k_of.get(name)}
    found: dict[str, list] = {kind: [] for kind in CODE_KINDS}
    for name, subject in data.items():
        for run in subject["runs"]:
            if not run["sha1"]:
                continue
            for kind in CODE_KINDS:
                counts = classcode.new_counts(subject, run, kind)
                found[kind].append({"subject": name, "seed": run["seed"], "arm": run["arm"],
                                    "labels": run["labels"], "sizes": run["sizes"],
                                    "new": [count > 0 for count in counts], "fresh": counts})
    # The parser's code of the classes over all campaign seeds.
    seeds = sorted({run["seed"] for subject in data.values() for run in subject["runs"]})
    return {"novelty": {kind: novelty(runs, resamples) if runs else None
                        for kind, runs in found.items()},
            "coverage_gap": classcode.coverage_gap(data, k_of),
            "attribution": classcode.class_attribution(data, k_of),
            "code_classes": classcode.code_classes(data, seeds=seeds or range(30), k_of=k_of)}


def code_groups(code: dict | None) -> dict[str, dict] | None:
    """Per subject, the code groups within k of each run ({(arm, seed): groups}); None if the
    code was not measured."""
    if code is None:
        return None
    return {name: {(run["arm"], run["seed"]): run["groups@k"] for run in entry["runs"]}
            for name, entry in code["code_classes"]["subjects"].items()}


def sides_check(measured: dict[str, dict]) -> dict[str, dict]:
    """The branch sides against the records: per subject, the run prefixes checked, those
    whose sides together differ from the record's branches (XML's lie above by design: its
    sides merge three tokenizer builds by position; some TAR prefixes differ by one), and the
    inputs not measured."""
    result = {}
    for name, data in measured.items():
        inputs = data["inputs"]
        blobs = getattr(inputs, "blobs", inputs)
        result[name] = {"checked": len(data["check"]), "mismatches": sides.mismatches(data),
                        "inputs": len(blobs),
                        "not_measured": sum(1 for blob in blobs.values() if blob is None),
                        "failures": dict(sorted(data.get("failures", {}).items())[:3])}
    return result


def inferred_round(unit: dict, arm: str) -> dict | None:
    """A Tablao arm's own classes in one unit (`generator_sequence`): the classes c, those among
    its first c inputs (one round: every class once), and the inputs by which every class has
    appeared, censored at the recorded sequence's end; None without the sequence."""
    entry = entry_of(unit, arm)
    if not entry or not entry.get("generator_classes") or "generator_sequence" not in entry:
        return None
    classes, sequence = entry["generator_classes"], entry["generator_sequence"]
    seen: set = set()
    every = None
    for position, origin in enumerate(sequence, 1):
        if origin is not None:
            seen.add(origin)
        if len(seen) == classes:
            every = position
            break
    return {"classes": classes,
            "within": len({origin for origin in sequence[:classes] if origin is not None}),
            "every": every if every is not None else len(sequence), "censored": every is None}


def inferred_rows(p1: dict[str, list[dict]]) -> dict[str, dict]:
    """Per subject, Tablao and Tablao without turns on Tablao's own classes, which are the same
    in both (Tablao without a partition has one): the classes, those within one round and the
    inputs to every class (medians over seeds), and the inputs chance needs to see every class,
    predicted from Tablao without turns' measured shares of the classes (the coupon collector
    with unequal probabilities)."""
    rows = {}
    for name in BENCHMARK:
        units = p1.get(name, [])
        per_arm = {}
        for arm in (TREATMENT, NO_TURNS):
            rounds = [r for r in (inferred_round(u, arm) for u in units) if r is not None]
            if not rounds:
                continue
            per_arm[arm] = {
                "classes": statistics.median(r["classes"] for r in rounds),
                "within": statistics.median(r["within"] for r in rounds),
                "every": censored_median([(r["every"], r["censored"]) for r in rounds])}
        if not per_arm:
            continue
        counts: Counter = Counter()
        total = 0
        labels: list[str] = []
        for unit in units:
            entry = entry_of(unit, NO_TURNS) or {}
            labels = entry.get("generator_class_labels") or labels
            for label, row in entry.get("generator_vs_declared", {}).items():
                counts[label] += sum(row.values())
                total += sum(row.values())
        shares = [counts[label] / total for label in labels] if total and labels else []
        rows[name] = {"arms": per_arm, "predicted": expected_draws(shares) if shares else None}
    return rows


# --- defects ----------------------------------------------------------------------------------

def differential_ran(units: list[dict]) -> bool:
    """Whether scripts/defects.py ran on a subject's P1 units (its SUMMARY.json exists)."""
    return bool(units) and (units[0]["path"].parent / "differential" / "SUMMARY.json").exists()


def differential_missing(units: list[dict]) -> list[int]:
    """The seeds of a subject's P1 units that did not fail but have no differential file
    (scripts/defects.py did not analyse them): the subject is then not compared."""
    return [unit["seed"] for unit in units if "unit_error" not in unit["record"]
            and not (unit["path"].parent / "differential" / unit["path"].name).exists()]


def differential_complete(units: list[dict]) -> bool:
    """Whether scripts/defects.py analysed every unit of a subject that did not fail."""
    return differential_ran(units) and not differential_missing(units)


@functools.lru_cache(maxsize=64)
def _dissent(folder: Path) -> tuple[dict[str, tuple[str, ...]], tuple[str, ...]]:
    """A subject's differential results (`<folder>/SUMMARY.json`): per signature, its
    deviations from its dissent pairs; and the implementations' names."""
    path = folder / "SUMMARY.json"
    if not path.exists():
        return {}, ()
    summary = json.loads(path.read_text())
    return ({entry["signature"]: tuple(f"{impl}: {how}" for impl, how in entry["dissent"])
             for entry in summary.get("classes", []) if entry.get("dissent")},
            tuple(i["name"] for i in summary.get("implementations", [])))


def defect_values(units: list[dict], name: str, arm: str, metric_name: str,
                  artifacts: set[str]) -> list[float] | None:
    """An arm's implementation deviations within n inputs over the units of a subject; None
    where the arm never ran, or the implementations did not run on every unit of the subject
    that did not fail. With `clean_`, without the signatures triage attributes to the
    harness."""
    if not units or not ran(units, arm) or not differential_complete(units):
        return None
    clean = metric_name.startswith("clean_")
    n = metric_name.removeprefix("clean_").split("@")[1]
    folder = units[0]["path"].parent / "differential"
    result = []
    for unit in units:
        if "unit_error" in unit["record"]:
            result.append(0.0)
            continue
        within = json.loads((folder / unit["path"].name).read_text())["within"].get(
            arm, {}).get(n, [])
        within = [s for s in within if not (clean and s in artifacts)]
        result.append(float(len(deviations(within, *_dissent(folder)))))
    return result


def split_signature(signature: str, implementations=()) -> tuple[str, ...]:
    """The deviations of a signature without its dissent pairs: each "implementation: how" of
    "impl: how; impl: how", without the " (tie)" of a verdict whose majority is a tie; split
    before each implementation's name where the names are known, since a crash's or a
    sanitizer's detail may hold "; "."""
    body = signature.removesuffix(" (tie)")
    if implementations:
        names = "|".join(re.escape(n) for n in sorted(implementations, key=len, reverse=True))
        return tuple(re.split(rf"; (?=(?:{names}): )", body))
    return tuple(body.split("; "))


def deviations(signatures, dissent: dict[str, tuple[str, ...]] | None = None,
               implementations=()) -> set[str]:
    """The deviations of disagreement signatures: each "implementation: how" of a signature,
    from its dissent pairs (`dissent`, from SUMMARY.json) or else from the signature. A
    signature combines the deviations one input shows, so two inputs that share a deviation but
    differ in another give two signatures; the deviations count each departure once, also those
    of a verdict whose majority is a tie (a signature marked " (tie)")."""
    dissent = dissent or {}
    return {atom for signature in signatures
            for atom in dissent.get(signature) or split_signature(signature, implementations)
            if atom}


def implementation_exposures(units: list[dict], arms: tuple[str, ...]) -> dict[str, dict]:
    """Per arm and seed of a unit in which it ran (or which failed as a whole): the subjects'
    implementations' signatures within its first 300 inputs, each with the position and
    arrival time of its first exposing input."""
    result: dict[str, dict] = {}
    if not differential_complete(units):
        return result
    for arm in arms:
        if not ran(units, arm):
            continue
        for unit in paired(units, arm):
            path = unit["path"].parent / "differential" / unit["path"].name
            first = {}
            if "unit_error" not in unit["record"]:
                arrivals = (unit["record"].get(arm) or {}).get("arrival_seconds") or []
                for signature, position in (json.loads(path.read_text()).get("first_exposure", {})
                                            .get(arm, {}).items()):
                    if position <= DEFECT_PREFIXES[-1]:
                        first[signature] = (position, arrivals[position - 1]
                                            if position <= len(arrivals) else None)
            result.setdefault(arm, {})[unit["seed"]] = first
    return result


def load_readers(path: Path) -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def reader_units(p1: dict[str, list[dict]], rq4: dict | None) -> dict[str, list[dict]]:
    """The P1 units that the recorded readers cover (their seeds)."""
    if not rq4:
        return {}
    covered = rq4["units"]
    return {name: [u for u in units if str(u["seed"]) in covered[name]]
            for name, units in p1.items() if name in covered}


def reader_values(rq4: dict, units: list[dict], name: str, arm: str,
                  metric_name: str) -> list[float] | None:
    """An arm's reader signatures within n inputs over the units of a subject. An arm whose
    corpus the readers did not run is not compared."""
    if not units or not ran(units, arm) or arm not in rq4["readers"]:
        return None
    n = metric_name.split("@")[1]
    per_seed = rq4["results"].get(name, {}).get(arm, {})
    result = []
    for unit in units:
        entry = per_seed.get(str(unit["seed"]))
        within = entry["within"][n] if entry else []  # failed unit or nothing delivered: zero
        result.append(float(len(within)))
    return result


def reader_exposures(rq4: dict, units: list[dict], name: str,
                     arms: tuple[str, ...]) -> dict[str, dict]:
    """Per arm and seed of a unit: the reader signatures within its first 300 inputs, each with
    the position and arrival time of its first exposing input."""
    result: dict[str, dict] = {}
    for arm in arms:
        if not units or not ran(units, arm) or arm not in rq4["readers"]:
            continue
        per_seed = rq4["results"].get(name, {}).get(arm, {})
        for unit in paired(units, arm):
            entry = per_seed.get(str(unit["seed"])) or {"first": {}}
            result.setdefault(arm, {})[unit["seed"]] = {
                key: (f["position"], f["seconds"]) for key, f in entry["first"].items()
                if f["position"] <= DEFECT_PREFIXES[-1]}
    return result


def only_one_arm(exposures: dict[str, dict], units: list[dict], name: str,
                 unevenness: dict | None) -> list[dict]:
    """The signatures that one main arm exposes in some seed and no other main arm in any: per
    signature, the arm, the seeds that expose it, the declared class of the first exposing
    input (the most common over those seeds), each main arm's share of inputs in that class
    (RQ2's frequencies), and the median position and seconds after setup of the first
    exposure."""
    found = {arm: {key for unit in per_seed.values() for key in unit}
             for arm, per_seed in exposures.items()}
    by_seed = {unit["seed"]: unit for unit in units}
    rows = []
    for arm, per_seed in exposures.items():
        others = set().union(*(found[o] for o in exposures if o != arm))
        for key in sorted(found[arm] - others):
            hits = [(seed, unit[key]) for seed, unit in per_seed.items() if key in unit]
            labels = Counter()
            for seed, (position, _seconds) in hits:
                if seed in by_seed and "unit_error" not in by_seed[seed]["record"]:
                    stored = _labels(by_seed[seed]["path"], name, arm)
                    if position <= len(stored):
                        labels[stored[position - 1]] += 1
            label = labels.most_common(1)[0][0] if labels else None
            arms = (unevenness or {}).get("arms", {})
            seconds = [s for _seed, (_p, s) in hits if s is not None]
            rows.append({
                "signature": key, "arm": arm, "seeds": len(hits), "of": len(per_seed),
                "class": label,
                "shares": {other: arms[other]["shares"].get(label) if label in
                           arms.get(other, {}).get("shares", {}) else None for other in MAIN_ARMS},
                "first_position": statistics.median(p for _seed, (p, _s) in hits),
                "first_seconds": statistics.median(seconds) if seconds else None})
    return rows


def deviation_exposures(exposures: dict[str, dict], folder: Path) -> dict[str, dict]:
    """The implementations' exposures (implementation_exposures) by deviation instead of
    signature: per arm and seed, each deviation with the position and arrival time of the first
    input whose signature holds it."""
    result: dict[str, dict] = {}
    for arm, per_seed in exposures.items():
        for seed, first in per_seed.items():
            found: dict[str, tuple] = {}
            for signature, exposure in first.items():
                for atom in deviations([signature], *_dissent(folder)):
                    if atom not in found or exposure[0] < found[atom][0]:
                        found[atom] = exposure
            result.setdefault(arm, {})[seed] = found
    return result


def novelty_runs(units: list[dict], name: str, exposures: dict[str, dict],
                 inputs_of=None) -> list[dict]:
    """The runs of the novelty analysis of bugs (classcode.class_novelty): per arm and seed of
    `exposures` (each deviation, or reader signature, with the position of its first exposing
    input), the declared class and size of each of its first 300 stored inputs, and whether the
    input exposes a deviation no earlier input of the run exposes (`fresh`: how many).
    `inputs_of(arm, seed)` bounds the inputs the instrument ran (the readers may run
    fewer); a unit that failed or in which the arm delivered nothing has no run."""
    by_seed = {unit["seed"]: unit for unit in units}
    runs = []
    for arm, per_seed in exposures.items():
        for seed, first in per_seed.items():
            unit = by_seed.get(seed)
            if unit is None or entry_of(unit, arm) is None:
                continue
            raws = _suites(unit["path"]).get(arm, [])[:DEFECT_PREFIXES[-1]]
            if inputs_of is not None:
                raws = raws[:inputs_of(arm, seed)]
            if not raws:
                continue
            exposed = Counter(position for position, _seconds in first.values())
            fresh = [exposed[position] for position in range(1, len(raws) + 1)]
            runs.append({"subject": name, "seed": seed, "arm": arm,
                         "labels": list(_labels(unit["path"], name, arm)[:len(raws)]),
                         "sizes": [len(raw) for raw in raws],
                         "new": [count > 0 for count in fresh], "fresh": fresh})
    return runs


def exposure_curves(per_subject: dict[str, dict[str, dict]]) -> dict:
    """Deviations against inputs and against seconds after setup, per arm, summed over the
    subjects given (`per_subject`: per arm and seed, each deviation's first exposure): per seed,
    the subjects' deviations within n inputs or t seconds, and the median over seeds."""
    arms = sorted({arm for exposures in per_subject.values() for arm in exposures},
                  key=lambda a: MAIN_ARMS.index(a) if a in MAIN_ARMS else len(MAIN_ARMS))
    result: dict = {"subjects": sorted(per_subject), "inputs": {}, "seconds": {}}
    for arm in arms:
        seeds = sorted({seed for e in per_subject.values() for seed in e.get(arm, {})})
        if not seeds:
            continue

        def totals(within) -> list[float]:
            return [sum(sum(1 for f in e.get(arm, {}).get(seed, {}).values() if within(f))
                        for e in per_subject.values()) for seed in seeds]

        result["inputs"][arm] = [[n, statistics.median(totals(lambda f, n=n: f[0] <= n))]
                                 for n in CURVE_POINTS if n <= DEFECT_PREFIXES[-1]]
        result["seconds"][arm] = [[t, statistics.median(totals(
            lambda f, t=t: f[1] is not None and f[1] <= t))] for t in TIME_POINTS]
    return result


# --- statistics -------------------------------------------------------------------------------

def holm(pvalues: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, in input order."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [1.0] * len(pvalues)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[index]))
        adjusted[index] = running
    return adjusted


def test(mine: list[float], theirs: list[float], resamples: int) -> dict:
    p = mann_whitney_permutation(mine, theirs, resamples=resamples)
    low, high = a12_interval(mine, theirs, resamples=resamples)
    shift, shift_low, shift_high = hodges_lehmann(mine, theirs)
    return {"p": p, "a12": a12_fast(mine, theirs), "a12_interval": [low, high],
            "shift": shift, "shift_interval": [shift_low, shift_high],
            "median": statistics.median(mine), "median_other": statistics.median(theirs),
            "n": len(mine)}


def family(tests: list[dict]) -> list[dict]:
    """Holm-adjust one family's tests and give each its verdict."""
    for entry, adjusted in zip(tests, holm([t["p"] for t in tests])):
        entry["p_holm"] = adjusted
        favours = entry["a12"] - 0.5
        entry["verdict"] = "tie" if adjusted >= ALPHA or favours == 0 else (
            "win" if favours > 0 else "loss")
    return tests


def pooled(units_of: dict[str, list[dict]], other: str, metric_name: str, value_of) -> dict:
    """Tablao against `other` over every (subject, seed) pair at once: the pairs Tablao has
    more, fewer and as many of, and the two-sided sign test's p over the pairs that differ.
    The seeds pair the arms (the same seed and specification), so the test needs no
    assumption on how values compare across subjects."""
    wins = losses = ties = 0
    for name in BENCHMARK:
        units = paired(units_of.get(name, []), other)
        mine = value_of(units, name, TREATMENT, metric_name) if units else None
        theirs = value_of(units, name, other, metric_name) if units else None
        if not mine or not theirs:
            continue
        for a, b in zip(mine, theirs):
            wins += a > b
            losses += a < b
            ties += a == b
    n = wins + losses
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / 2 ** n) \
        if n else 1.0
    return {"wins": wins, "losses": losses, "ties": ties, "p": p}


def compare(units_of: dict[str, list[dict]], other: str, metric_name: str, resamples: int,
            value_of) -> dict:
    """Tablao against `other` on one metric over the subjects: one Holm family. Both arms'
    values come from the units in which `other` ran."""
    tests, not_compared = [], []
    for name in BENCHMARK:
        if name not in units_of:
            continue
        units = paired(units_of[name], other)
        mine = value_of(units, name, TREATMENT, metric_name)
        theirs = value_of(units, name, other, metric_name)
        if not mine or not theirs:
            not_compared.append(name)
            continue
        tests.append({"format": name, "metric": metric_name, **test(mine, theirs, resamples)})
    family(tests)
    return {"tests": tests, "not_compared": not_compared,
            "wins": sum(t["verdict"] == "win" for t in tests),
            "ties": sum(t["verdict"] == "tie" for t in tests),
            "losses": sum(t["verdict"] == "loss" for t in tests)}


def medians(units_of: dict[str, list[dict]], arms: tuple[str, ...], metric_names: tuple[str, ...],
            value_of) -> dict[str, dict]:
    """Per subject, arm and metric: the arm's median over the units in which it ran."""
    result: dict[str, dict] = {}
    for name in BENCHMARK:
        for arm in arms:
            for metric_name in metric_names:
                found = value_of(paired(units_of.get(name, []), arm), name, arm, metric_name)
                if found:
                    result.setdefault(name, {}).setdefault(arm, {})[metric_name] = \
                        statistics.median(found)
    return result


# --- analyses ---------------------------------------------------------------------------------

def longest_view(name: str, views: dict[str, dict[str, list[dict]]], arm: str
                 ) -> tuple[str, list[dict]]:
    """An arm's units in a subject's longest view, and the view: the long view's if it has
    units, else per seed the p1 or p2 unit in which the arm has more inputs (both are prefixes
    of the same run's outputs; "p1/p2" if the seeds take both)."""
    if views["long"].get(name):
        return "long", paired(views["long"][name], arm)
    chosen: dict[int, tuple[int, str, dict]] = {}
    for view in ("p2", "p1"):
        for unit in paired(views[view].get(name, []), arm):
            inputs = (entry_of(unit, arm) or {}).get("attained", 0)
            if unit["seed"] not in chosen or inputs > chosen[unit["seed"]][0]:
                chosen[unit["seed"]] = (inputs, view, unit)
    taken = sorted({view for _inputs, view, _unit in chosen.values()})
    return ("/".join(taken) or "p1",
            [chosen[seed][2] for seed in sorted(chosen)])


def _views_label(labels) -> str:
    """The view of a subject's rows from those of its arms."""
    taken = sorted({part for label in labels for part in label.split("/")})
    return "long" if "long" in taken else "/".join(taken) or "p1"


def lasted(units: list[dict], arm: str) -> dict:
    """How long an arm's long view lasted: the median over its seeds of its seconds of
    generation, at most the budget, and the seeds whose run ended before the budget (the memory
    ceiling, or another error), over the seeds it ran (a failed unit lasted 0 s)."""
    seconds, cut = [], 0
    for unit in paired(units, arm):
        budget = unit["record"].get("budget_seconds") or 0.0
        entry = entry_of(unit, arm) or {}
        # A process that crashed or hung delivered nothing.
        collected = (0.0 if "worker_error" in entry else
                     min(entry.get("collection_seconds", 0.0), budget))
        seconds.append(collected)
        cut += "generation_error" in entry or collected < budget - 1.0
    if not seconds:
        return {}
    return {"long_lasted": statistics.median(seconds), "long_cut": f"{cut}/{len(seconds)}"
            if cut else None}


def spread(views: dict[str, dict[str, list[dict]]], classes_of: dict[str, tuple[str, ...]]
           ) -> dict:
    """RQ2: per subject and main arm, how its inputs spread over the observed classes: its
    class frequencies, the share of its inputs in its most common class, their evenness over
    the k classes, the classes it missed within 300 inputs (p1) and within 10 minutes (long),
    median over seeds and over all seeds together, its valid inputs and validity, the predicted
    inputs to every class from its frequencies, and the observed inputs to every class in the
    subject's longest view (censored median over seeds)."""
    result = {}
    for name in BENCHMARK:
        classes = classes_of.get(name)
        if not classes:
            continue
        k = len(classes)
        labels = []
        arms = {}
        for arm in MAIN_ARMS:
            freq = frequencies(name, arm, classes, views)
            if freq is None and not ran(views["p1"].get(name, []), arm):
                continue
            shares = [freq["shares"][label] for label in classes] if freq else []
            row: dict = {"frequency_view": freq["view"] if freq else None,
                         "frequency_inputs": freq["inputs"] if freq else 0,
                         "shares": freq["shares"] if freq else {},
                         "top_share": max(shares) if shares else None,
                         "evenness": evenness(shares, k) if shares else None}
            for label, stage in (("300", views["p1"]), ("600", views["long"])):
                stage_units = paired(stage.get(name, []), arm)
                if not stage_units:
                    continue
                seen = [{c for c in classes if (entry_of(u, arm) or {}).get("class_counts", {})
                         .get(c)} for u in stage_units]
                row[f"missed_{label}"] = statistics.median(k - len(s) for s in seen)
                row[f"never_{label}"] = k - len(set().union(*seen))
                row[f"valid_{label}"] = statistics.median(
                    (entry_of(u, arm) or {}).get("attained", 0) for u in stage_units)
                row[f"validity_{label}"] = statistics.median(
                    (entry_of(u, arm) or {}).get("independent_validity", 0.0)
                    for u in stage_units)
            row.update(lasted(views["long"].get(name, []), arm))
            row["predicted"] = expected_draws(shares) if shares else None
            view, units = longest_view(name, views, arm)
            labels.append(view)
            row["observed"] = censored_median([to_every(u, name, arm, classes) for u in units])
            arms[arm] = row
        budgets = [u["record"].get("budget_seconds") for u in views["long"].get(name, [])]
        result[name] = {"k": k, "classes": list(classes), "view": _views_label(labels),
                        "long_seconds": max((b for b in budgets if b), default=None),
                        "arms": arms}
    return result


def discovery_curves(views: dict[str, dict[str, list[dict]]], unevenness: dict) -> dict:
    """Per subject and main arm, in the subject's longest view: the median over seeds of the
    observed classes within n inputs, observed and predicted from the arm's frequencies, at
    the curve points up to which every seed's discovery is known."""
    result = {}
    for name, entry in unevenness.items():
        classes = tuple(entry["classes"])
        arms = {}
        labels = []
        for arm, row in entry["arms"].items():
            view, units = longest_view(name, views, arm)
            labels.append(view)
            found = [discovery(u, name, arm) for u in units]
            if not found:
                continue
            # A seed whose stored suite is shorter than its view stops the curve there.
            limit = min((known for _first, known, inputs in found if known < inputs),
                        default=max(inputs for _first, _known, inputs in found))
            points = [n for n in CURVE_POINTS if n <= max(limit, 1)]
            observed = [[n, statistics.median(sum(1 for c in classes if first.get(c, n + 1) <= n)
                                              for first, _known, _inputs in found)]
                        for n in points]
            shares = [row["shares"].get(c, 0.0) for c in classes] if row["shares"] else None
            arms[arm] = {"observed": observed,
                         "predicted": [[n, predicted(shares, n)] for n in points]
                         if shares else None}
        result[name] = {"k": entry["k"], "view": _views_label(labels), "arms": arms}
    return result


def setup(p1: dict[str, list[dict]]) -> dict:
    """Per subject: Tablao's inference seconds (median and maximum over its P1 seeds), its
    inferred classes (median), and each main arm's median setup seconds, over the seeds where
    the arm's process delivered; and Tablao's seeds whose process crashed or hung (`failed`,
    `timed_out`), which have no setup to count."""
    result = {}

    def delivered(units: list[dict], arm: str) -> list[dict]:
        return [e for e in (entry_of(u, arm) for u in units) if e and "worker_error" not in e]

    for name in BENCHMARK:
        units = p1.get(name, [])
        entries = delivered(units, TREATMENT)
        failed = [e for e in (entry_of(u, TREATMENT) for u in units)
                  if e and "worker_error" in e]
        if not entries and not failed:
            continue
        inference = [(e.get("inference") or {}).get("seconds", e["setup_seconds"])
                     for e in entries]
        result[name] = {
            "inference_median": statistics.median(inference) if inference else None,
            "inference_max": max(inference, default=None),
            "inferred_classes": statistics.median(e.get("generator_classes", 0) for e in entries)
            if entries else None,
            "failed": len(failed), "timed_out": sum(1 for e in failed if e.get("timed_out")),
            "setup": {arm: statistics.median(e["setup_seconds"] for e in found)
                      for arm in MAIN_ARMS if (found := delivered(units, arm))}}
    return result


def spec_experiments(campaign: Path) -> dict | None:
    """RQ1's specification experiments (`scripts/specrq.py`): the necessity of the distinctions
    Tablao splits on, and the invariance of its classes under rewritten specifications, from
    `<campaign>/specs/` (`scripts/specs_analysis.py`); None without the folder."""
    if not (campaign / "specs").is_dir():
        return None
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "specs_analysis", Path(__file__).resolve().parent / "specs_analysis.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.specification_dependence(campaign)
    result["markdown"] = module.markdown(result)
    return result


def subjects_table(p1: dict, classes_of: dict, campaign: Path) -> list[dict]:
    """One row per subject that has records."""
    from harness.differential import registry

    def limits(file: str) -> dict:
        path = campaign / file
        return json.loads(path.read_text()) if path.exists() else {}

    ceilings, budgets = limits("CEILINGS.json"), limits("BUDGETS.json")
    rows = []
    for name in BENCHMARK:
        if name not in classes_of:
            continue
        spec = _spec(name)
        inferred = [e["generator_classes"] for e in (entry_of(u, TREATMENT)
                                                     for u in p1.get(name, []))
                    if e and "generator_classes" in e]
        try:
            implementations = len(registry.implementations(spec.binary or spec.name))
        except Exception:
            implementations = 0
        rows.append({
            "format": name,
            "specification_lines": sum(1 for line in spec.fan_path.read_text().splitlines()
                                       if line.strip() and not line.lstrip().startswith("#")),
            "classes_declared": len(spec.classes), "classes_producible": len(classes_of[name]),
            "classes_inferred": statistics.median(inferred) if inferred else None,
            "parser": spec.parser, "implementations": implementations,
            "ceiling_seconds": ceilings.get(name), "budget_seconds": budgets.get(name),
        })
    return rows


def decide(campaign: Path, resamples: int, artifacts: set[str] | None = None,
           readers: Path | None = None, measure_sides: bool = True, workers: int = 1,
           output: Path | None = None) -> dict:
    """Every test and table's data. With `measure_sides`, each distinct p1 input's branch sides
    are measured (scripts/sides.py, `workers` parser runs at once) and cached under
    `<output>/sides` (`output`: the analysis folder, by default `<campaign>/analysis`)."""
    views = {view: load(campaign / view) for view in ("p1", "p2", "long")}
    p1 = views["p1"]
    artifacts = artifacts or set()
    rq4_readers = load_readers(readers or campaign / "readers" / "RQ4.json")
    covered = reader_units(p1, rq4_readers)
    names = [name for name in BENCHMARK if any(name in stage for stage in views.values())]
    classes_of = {name: observed_classes(name, campaign, p1, views["long"]) for name in names}
    k_of = {name: len(classes) for name, classes in classes_of.items()}
    prefixes = exact_prefixes(p1, classes_of) if measure_sides else {}
    if output:
        output.mkdir(parents=True, exist_ok=True)
        (output / "observed-prefixes.json").write_text(json.dumps(prefixes, indent=2) + "\n")
    measured = (sides.measure(campaign / "p1", (output or campaign / "analysis") / "sides",
                              workers) if measure_sides else None)
    code = code_analyses(measured, k_of, resamples) if measured is not None else None
    value_of = class_values(classes_of, code_groups(code))

    unevenness = spread(views, classes_of)
    stage_of = {"classes@k": p1, GROUPS: p1, "classes@T": views["p2"], "branches@300": p1}
    turns = {
        "tests": {other: {m: compare(stage_of[m], other, m, resamples, value_of)
                          for m in RQ3_METRICS} for other in BASELINES},
        "medians": {m: medians(stage_of[m], MAIN_ARMS, (m,), value_of) for m in RQ3_METRICS},
        "ablations": {arm: compare(p1, arm, PRIMARY, resamples, value_of) for arm in ABLATIONS},
        "curves": discovery_curves(views, unevenness),
        "inferred": {"test": compare(p1, NO_TURNS, INFERRED, resamples, value_of),
                     "rows": inferred_rows(p1)},
    }
    testing = {
        "coverage": {"tests": {other: {m: compare(p1, other, m, resamples, value_of)
                                       for m in COVERAGE} for other in BASELINES},
                     "medians": medians(p1, MAIN_ARMS, COVERAGE, value_of),
                     "pooled": {other: {m: pooled(p1, other, m, value_of) for m in COVERAGE}
                                for other in BASELINES}},
        "long_coverage": long_coverage(views["long"]),
        "long_tests": {other: compare(views["long"], other, "branches@end", resamples, value_of)
                       for other in BASELINES},
        "diversity": {"tests": {other: {m: compare(p1, other, m, resamples, value_of)
                                        for m in DIVERSITY} for other in BASELINES},
                      "medians": medians(p1, MAIN_ARMS, DIVERSITY, value_of),
                      "pooled": {other: {m: pooled(p1, other, m, value_of) for m in DIVERSITY}
                                 for other in BASELINES}},
        "labels_check": label_check(p1),
        "sides_check": sides_check(measured) if measured is not None else None,
        **(code or dict.fromkeys(("novelty", "coverage_gap", "attribution", "code_classes"))),
    }

    def defect_value(units, name, arm, metric_name):
        return defect_values(units, name, arm, metric_name, artifacts)

    def reader_value(units, name, arm, metric_name):
        return reader_values(rq4_readers, units, name, arm, metric_name)

    found = {name: implementation_exposures(units, MAIN_ARMS) for name, units in p1.items()}
    # The curves count deviations, as the tables do; a reader signature is one deviation. The
    # last entry bounds a run's inputs that the instrument ran (None: its first 300).
    instruments = {"implementations": (
        p1, defect_value, found,
        {name: deviation_exposures(e, p1[name][0]["path"].parent / "differential")
         for name, e in found.items() if e}, None)}
    if rq4_readers:
        found = {name: reader_exposures(rq4_readers, units, name, MAIN_ARMS)
                 for name, units in covered.items()}

        def exported(name: str):
            per_arm = rq4_readers["results"].get(name, {})
            return lambda arm, seed: per_arm.get(arm, {}).get(str(seed), {}).get("inputs", 0)

        instruments["readers"] = (covered, reader_value, found, found, exported)
    rq4: dict = {}
    for instrument, (units_of, value, exposures, by_deviation, inputs_of) in instruments.items():
        exposures = {name: e for name, e in exposures.items() if e}
        by_deviation = {name: e for name, e in by_deviation.items() if e}
        # Whether an input of a new class exposes a new deviation: the runs of every subject.
        runs = [run for name, e in by_deviation.items() for run in novelty_runs(
            units_of.get(name, []), name, e, inputs_of(name) if inputs_of else None)]
        rq4[instrument] = {
            "tests": {other: {m: compare(units_of, other, m, resamples, value) for m in DEFECTS}
                      for other in BASELINES},
            "sensitivity": {other: {m: compare(units_of, other, m, resamples, value)
                                    for m in CLEAN_DEFECTS} for other in BASELINES}
            if instrument == "implementations" and artifacts else {},
            "medians": medians(units_of, MAIN_ARMS, DEFECTS, value),
            "pooled": {other: {m: pooled(units_of, other, m, value) for m in DEFECTS}
                       for other in BASELINES},
            "only": {name: only_one_arm(e, units_of.get(name, []), name, unevenness.get(name))
                     for name, e in exposures.items()},
            "curves": exposure_curves(by_deviation) if by_deviation else {},
            "novelty": novelty(runs, resamples) if runs else None,
        }
    # Subjects whose differential files miss units that did not fail: not compared.
    rq4["implementations"]["incomplete"] = {
        name: missing for name, units in p1.items()
        if differential_ran(units) and (missing := differential_missing(units))}
    if rq4_readers:
        rq4["readers"].update({
            "seeds": rq4_readers["seeds"], "runs": rq4_readers["readers"]})
    return {
        "campaign": str(campaign), "resamples": resamples,
        "subjects": subjects_table(p1, classes_of, campaign),
        "rq1": {"setup": setup(p1), **(spec_experiments(campaign) or {})},
        "rq2": unevenness, "rq3": turns, "testing": testing,
        "rq4": rq4,
        "failed_units": {
            view: [f"{name} seed {u['seed']}: {u['record']['unit_error']}"
                   for name, units in data.items() for u in units if "unit_error" in u["record"]]
            for view, data in views.items()},
    }


# --- tables -----------------------------------------------------------------------------------

MARK = {"win": "+", "tie": "=", "loss": "-"}


def _fmt(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.0f}" if abs(value) >= 100 else f"{value:.3g}"
    return str(value)


def _cell(text: str, width: int | None = None) -> str:
    """A signature in a table cell: cut to `width`, its pipes escaped."""
    return (text[:width] if width else text).replace("|", "\\|")


def _verdicts(result: dict) -> dict[str, dict]:
    return {t["format"]: t for t in result.get("tests", [])}


def _censored(entry: dict | None) -> str:
    if not entry or entry["value"] is None:
        return "-"
    return (f"> {_fmt(entry['value'])}" if entry["censored"] else _fmt(entry["value"])) \
        + f" ({entry['reached']})"


def _summary(results: dict, what: str) -> list[str]:
    """One line per comparison: its wins, ties and losses over the subjects."""
    return [f"- Tablao against {other} on {what(metric_name)}: {r['wins']} wins, {r['ties']} "
            f"ties, {r['losses']} losses"
            + (f"; not compared: {', '.join(r['not_compared'])}" if r["not_compared"] else "")
            for other, per_metric in results.items() for metric_name, r in per_metric.items()]


def _comparison_table(result: dict, metrics: tuple[str, ...], title: str, text: str,
                      label=lambda m: m) -> list[str]:
    """A table of each main arm's medians per subject and metric, with Tablao's Â12 against
    each baseline (+ win, = tie, - loss after Holm), and the summary lines."""
    if not result.get("medians"):
        return []
    out = [f"### {title}", "", text, ""]
    for metric_name in metrics:
        tables = {other: _verdicts(result["tests"][other][metric_name]) for other in BASELINES}
        out += [f"{label(metric_name)}:", "",
                f"| subject | {TREATMENT} | " + " | ".join(f"{o} | Â12" for o in BASELINES) + " |",
                "|---|---:|" + "---:|---:|" * len(BASELINES)]
        for name in BENCHMARK:
            per_arm = result["medians"].get(name)
            if not per_arm or metric_name not in per_arm.get(TREATMENT, {}):
                continue
            cells = []
            for other in BASELINES:
                entry = tables[other].get(name)
                cells += [_fmt(per_arm.get(other, {}).get(metric_name)),
                          "-" if entry is None else f"{entry['a12']:.2f} {MARK[entry['verdict']]}"]
            out.append(f"| {name} | {_fmt(per_arm[TREATMENT][metric_name])} | "
                       + " | ".join(cells) + " |")
        out += ["", *_summary({o: {metric_name: result["tests"][o][metric_name]}
                               for o in BASELINES}, label)]
        out += [f"- Over every subject and seed, Tablao against {other}: {r['wins']} more, "
                f"{r['losses']} fewer, {r['ties']} equal (sign test p = {_fmt(r['p'])})"
                for other in BASELINES
                if (r := result.get("pooled", {}).get(other, {}).get(metric_name))
                and r["wins"] + r["losses"] + r["ties"]]
        out.append("")
    return out


NOT_MEASURED = "Not measured (`--no-sides`)."
KIND_NAMES = {"buckets": "side buckets", "sides": "sides"}
# The coverage gaps whose sign test over every subject and seed is printed.
GAP_TESTS = (("30", "after 30 inputs"), ("k", "after k inputs"), ("1-k", "on average over 1 to k"))


def _pct(value) -> str:
    """A share in percent."""
    return "-" if value is None else f"{100 * value:.1f}"


def _gap(value) -> str:
    """A gap in shares, in percentage points with its sign."""
    return "-" if value is None else f"{100 * value:+.1f}"


def _ratio_cell(value, interval=None) -> str:
    """A ratio with its 95% interval."""
    if value is None:
        return "-"
    return _fmt(float(value)) + (f" [{_fmt(interval[0])}, {_fmt(interval[1])}]"
                                 if interval and interval[0] is not None else "")


def _novelty_cells(row: dict, holm: float | None = None) -> str:
    """One row of a novelty table: runs, comparisons over all positions and after input 30, the
    three rates, the risk ratios, the runs up and down, the Mantel-Haenszel odds ratios, the
    mismatched-seed null and the share of late new outcomes first-of-class inputs reach."""
    every, late = row["all"], row["late"]
    up, down, _tied = every["runs_before"]
    p = every["p_runs_before"] if holm is None else holm
    outcomes = row["late_outcomes"]
    return (f"{row['runs']} | {every['triples']} ({late['triples']}) | "
            f"{_pct(every['first'])} / {_pct(every['repeat_before'])} / "
            f"{_pct(every['repeat_after'])} | {_pct(late['first'])} / "
            f"{_pct(late['repeat_before'])} / {_pct(late['repeat_after'])} | "
            f"{_ratio_cell(every['rr_before'], every['rr_before_interval'])} | "
            f"{_ratio_cell(every['rr_after'], every['rr_after_interval'])} | "
            f"{up}/{down} ({_fmt(p)}) | "
            f"{_ratio_cell(row['mh']['or'], row['mh']['or_interval'])} | "
            f"{_ratio_cell(row['mh_size']['or'], row['mh_size']['or_interval'])} | "
            f"{_ratio_cell(row['mismatched']['median'], row['mismatched']['interval'])} | "
            f"{_pct(outcomes['first'])} / {_pct(outcomes['expected'])} |")


def _novelty_table(results: list[tuple[str, dict]], k_of: dict[str, int], what: str
                   ) -> list[str]:
    """Novelty rows per subject, pooled and per arm, one per (label, class_novelty result)."""
    out = [f"| subject | k | {what} | runs | comparisons (after 30) | first / before / after % "
           "| after 30: first / before / after % | RR before | RR after | runs up/down (p) | "
           "MH OR | MH OR, size | mismatched seeds | new after 30 via first / expected % |",
           "|---|---:|---|---:|---:|---|---|---|---|---|---|---|---|---|"]
    subjects = [name for name in BENCHMARK
                if any(name in result["subjects"] for _label, result in results)]
    for name in subjects:
        for label, result in results:
            row = result["subjects"].get(name)
            if row:
                out.append(f"| {name} | {_fmt(k_of.get(name))} | {label} | "
                           + _novelty_cells(row, row.get("holm", {}).get("runs")))
    for label, result in results:
        if result.get("pooled"):
            out.append(f"| all | - | {label} | " + _novelty_cells(result["pooled"]))
    for arm in (*CHANCE, TREATMENT):
        for label, result in results:
            row = result["arms"].get(arm)
            if row:
                mark = "" if arm in result.get("primary", CHANCE) else " (not identified)"
                out.append(f"| {arm}{mark} | - | {label} | " + _novelty_cells(row))
    out.append("")
    for label, result in results:
        macro = (result.get("pooled") or {}).get("late_outcomes", {}).get("macro")
        if macro and macro["subjects"]:
            out.append(f"- {label.capitalize()}, averaged over {macro['subjects']} subjects: "
                       f"inputs of a new class reach {_pct(macro['first'])}% of the new "
                       f"outcomes after input 30 first, against {_pct(macro['expected'])}% "
                       f"expected from their positions; above it in {macro['above']} subjects")
    return out


NOVELTY_TEXT = (
    "Within a run, each input of a declared class the run has not produced yet (first, from "
    "input 2 on) beside the nearest earlier and the nearest later input of a class the run has "
    "(before, after). Per subject and over all subjects (all) on the arms that leave the class "
    "to chance, then per arm; Tablao's turns give every seed the same schedule of new classes, "
    "so there position is not controlled (not identified). Comparisons: the inputs of a new "
    "class with both neighbours (after input 30). The rates of {outcome}, over all positions "
    "and after input 30; the risk ratios of first against before and after with seed bootstrap "
    "95% intervals; the runs where the first input wins more discordant pairs against the "
    "earlier one than it loses, with the two-sided sign p (Holm over the subjects in their "
    "rows); the Mantel-Haenszel odds ratio of first against seen-class inputs by run and "
    "position bin (2-5, 6-10, 11-20, 21-40, 41-80, 81-160, 161-300), and with the largest "
    "input so far as a further stratum (size); the same odds ratio when each run's classes are "
    "paired with another seed's outcomes (mismatched seeds, median and 95% range of the "
    "draws); and of the {outcomes} after input 30, the share inputs of a new class reach "
    "first against the share their positions predict.")


def code_tables(testing: dict, k_of: dict[str, int]) -> list[str]:
    """RQ2 and RQ3's tables of each input's branch sides: the classes in parser code,
    new code from a new class, the coverage gap by input count, and the missed code of the
    missed classes; each says not measured without the sides."""
    lines = ["### Declared classes in the parser's code", ""]
    code = testing.get("code_classes")
    if code is None:
        lines += [NOT_MEASURED, ""]
    else:
        seeds = code["seeds"]
        lines += [
            f"Seeds {seeds[0]} to {seeds[-1]}, the first {code['inputs']} inputs of every main "
            "arm. Items: the distinct inputs with a declared class and measured branch sides. "
            "1-NN: an item's class predicted from its nearest items by the Jaccard distance of "
            "their branch sides, among the items of other seeds only (the majority of the "
            "equidistant nearest, ties at random), as accuracy and balanced accuracy (mean "
            "recall over the classes), beside the majority class's share, the same 1-NN on "
            "input size, and the largest accuracy over 100 permutations of the classes. "
            "Separable: the class pairs of which one reaches a branch side with every input "
            "and the other with none, with the largest share under the permutations, and the "
            "classes separable so from every other. Groups: declared classes whose inputs' "
            "sides cannot be told apart (mean distance between at most the mean within, or "
            "1.1 times it), which RQ3 counts within k.", "",
            "| subject | items | classes | 1-NN | balanced | majority | size | permuted max | "
            "separable pairs | permuted max | separable classes | groups | groups at 1.1 |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for name in BENCHMARK:
            entry = code["subjects"].get(name)
            if not entry:
                continue
            lines.append(
                f"| {name} | {entry['items']} | {entry['classes']} | {_fmt(entry['accuracy'])} | "
                f"{_fmt(entry['balanced'])} | {_fmt(entry['majority'])} | {_fmt(entry['size'])} | "
                f"{_fmt(entry['null_max'])} | {entry['separable_pairs']}/{entry['pairs']} | "
                f"{_fmt(entry['separable_null_max'])} | {entry['separable_classes']} | "
                f"{entry['groups']['1.0']} | {entry['groups']['1.1']} |")
        pooled = code.get("pooled")
        if pooled:
            lines += ["", f"- 1-NN accuracy over {pooled['subjects']} subjects: median "
                      f"{_fmt(pooled['accuracy_median'])}, mean {_fmt(pooled['accuracy_mean'])}, "
                      f"from {_fmt(pooled['accuracy_range'][0])} ({pooled['lowest']}) to "
                      f"{_fmt(pooled['accuracy_range'][1])} ({pooled['highest']}); balanced "
                      f"median {_fmt(pooled['balanced_median'])}; above every permutation in "
                      f"{pooled['above_null']} subjects",
                      f"- Separable class pairs: {pooled['separable_pairs']} of {pooled['pairs']};"
                      f" separable classes {pooled['separable_classes']} of {pooled['classes']}; "
                      f"groups {pooled['groups']['1.0']} ({pooled['groups']['1.1']} at 1.1)"]
        merged = [f"  - {name}: " + "; ".join(", ".join(group) for group in entry["merged"]["1.0"])
                  for name, entry in code["subjects"].items() if entry["merged"]["1.0"]]
        if merged:
            lines += ["- The classes of each group of more than one:", *merged]
        lines.append("")

    lines += ["### New code from a new class", ""]
    found = testing.get("novelty")
    if not found or not any(found.values()):
        lines += [NOT_MEASURED, ""]
    else:
        lines += [NOVELTY_TEXT.format(
            outcome="new code: a branch side at an AFL bucket of its hit count (side buckets: 1, "
                    "2, 3, 4-7, 8-15, 16-31, 32-127, 128+), or a branch side (sides), that no "
                    "earlier input of the run reaches",
            outcomes="new side buckets or sides"), ""]
        lines += _novelty_table([(KIND_NAMES[kind], found[kind]) for kind in CODE_KINDS
                                 if found.get(kind)], k_of, "outcome")
        lines.append("")

    lines += ["### Coverage gap by input count", ""]
    gap = testing.get("coverage_gap")
    if gap is None:
        lines += [NOT_MEASURED, ""]
    else:
        points, means = gap["points"], gap["means"]
        lines += ["Tablao's median share of the subject's union (the code any input of any run "
                  "reaches) minus the baseline's, in percentage points, after n inputs and on "
                  "average over a range of n; at equal inputs, and at equal bytes (each run "
                  "takes its inputs in order while they fit in the baseline's median bytes "
                  "within n). Side buckets first, then sides. Size: each arm's mean input bytes "
                  "within k (Tablao / baseline). Below each table, per baseline: the subjects "
                  "ahead, behind and tied (within "
                  f"{_fmt(100 * gap['tie'])} points), and the sign test over every subject and "
                  "seed. A seed in which an arm delivered nothing is left out of its medians and "
                  "of the sign test (the records' tables score it zero).", ""]
        empty = [f"{name} {arm} ({count})" for name in BENCHMARK
                 for arm, count in gap["subjects"].get(name, {}).get("empty", {}).items()]
        if empty:
            lines += ["- Runs without stored inputs, left out: " + "; ".join(empty), ""]
        for kind in CODE_KINDS:
            for mode, mode_name in (("inputs", "equal inputs"), ("bytes", "equal bytes")):
                lines += [f"{KIND_NAMES[kind].capitalize()}, {mode_name}:", "",
                          "| subject | k | union | baseline | "
                          + " | ".join(f"at {p}" for p in points) + " | "
                          + " | ".join(f"mean {m}" for m in means) + " | size |",
                          "|---|---:|---:|---|" + "---:|" * (len(points) + len(means) + 1)]
                for name in BENCHMARK:
                    entry = gap["subjects"].get(name)
                    if not entry or kind not in entry:
                        continue
                    for other, row in entry[kind]["gaps"].items():
                        size = entry["size_k"]
                        lines.append(
                            f"| {name} | {entry['k']} | {entry[kind]['union']} | {other} | "
                            + " | ".join(_gap(row[mode]["at"][p]) for p in points) + " | "
                            + " | ".join(_gap(row[mode]["mean"][m]) for m in means)
                            + f" | {_fmt(size.get(TREATMENT))} / {_fmt(size.get(other))} |")
                summary = gap["summary"].get(kind, {}).get(mode, {})
                for other, rows in summary.items():
                    lines.append(f"| ahead / behind / tied | | | {other} | " + " | ".join(
                        "{ahead}/{behind}/{tied}".format(**rows[label]) if label in rows else "-"
                        for label in (*points, *means)) + " | |")
                lines.append("")
                for other, rows in summary.items():
                    lines.append(f"- Over every subject and seed, Tablao against {other}: "
                                 + "; ".join(f"{name} {rows[label]['pairs']['wins']} more, "
                                             f"{rows[label]['pairs']['losses']} fewer, "
                                             f"{rows[label]['pairs']['ties']} equal (sign test "
                                             f"p = {_fmt(rows[label]['pairs']['p'])})"
                                             for label, name in GAP_TESTS if label in rows))
                lines.append("")

    lines += ["### Missed code and missed classes", ""]
    attribution = testing.get("attribution")
    if attribution is None:
        lines += [NOT_MEASURED, ""]
    else:
        lines += ["Per run of each arm with stored inputs, after its first k inputs: the branch "
                  "sides of the subject's union it lacks (median per run), the declared classes "
                  "it has not produced (median), the share of the lacked sides (total over the "
                  "runs) that only those classes reach among all inputs of the subject, against "
                  f"random sets of as many classes (mean of {attribution['draws']} draws), and "
                  "the median share of the lacked sides that one input of each missing class "
                  "recovers against as many inputs of produced classes, both drawn from the "
                  "same arm's other seeds without inputs the run already has, with the runs "
                  "where missing classes recover more and less. The chance arms are the test.",
                  "",
                  "| subject | k | arm | lacked | missing classes | via missing classes | random "
                  "classes | recovered by missing | by seen | runs more/less (p) |",
                  "|---|---:|---|---:|---:|---:|---:|---:|---:|---|"]

        def cells(row: dict) -> str:
            more, less, _same = row["runs_recovered"]
            return (f"{_fmt(row['lacked_median'])} | {_fmt(row['missing_median'])} | "
                    f"{_pct(row['share'])} | {_pct(row['null'])} | "
                    f"{_pct(row['recovered_missing'])} | {_pct(row['recovered_seen'])} | "
                    f"{more}/{less} ({_fmt(row['p_runs'])}) |")

        arms = (*CHANCE, TREATMENT)
        for name in BENCHMARK:
            entry = attribution["subjects"].get(name)
            for arm in arms if entry else ():
                if arm in entry["arms"]:
                    lines.append(f"| {name} | {entry['k']} | {arm} | " + cells(entry["arms"][arm]))
        for arm in arms:
            row = attribution["arms"].get(arm)
            if row:
                lines.append(f"| all | - | {arm} | " + cells(row))
        lines.append("")
        for arm in arms:
            row = attribution["arms"].get(arm)
            if row:
                up, down, same = row["subjects"]
                lines.append(f"- {arm}: missing classes recover more than seen ones in {up} "
                             f"subjects, less in {down}, as much in {same} (sign test p = "
                             f"{_fmt(row['p_subjects'])})")
        lines.append("")
    return lines


def testing_tables(testing: dict, k_of: dict[str, int] | None = None) -> list[str]:
    """RQ2 and RQ3's tables of each input's code (code_tables), then code coverage, coverage
    over the 10-minute run and the input diversity of the records."""
    lines = code_tables(testing, k_of or {})
    lines += _comparison_table(
        testing.get("coverage", {}), COVERAGE, "Code coverage",
        "Parser branches (and lines) covered by each arm's first k, 30, 120 and 300 inputs, k "
        "the subject's declared classes (medians over seeds).")
    long = testing.get("long_coverage") or {}
    if long:
        points = sorted({int(n) for row in long.values() for arm in row.values()
                         for n in arm["at"]})
        lines += ["### Coverage over the 10-minute run", "",
                  "Median branches after each number of inputs of the 10-minute view, and at its "
                  "end (with the inputs it held).", "",
                  "| subject | arm | " + " | ".join(str(n) for n in points) + " | end | inputs |",
                  "|---|---|" + "---:|" * (len(points) + 2)]
        for name, row in long.items():
            for arm, entry in row.items():
                lines.append(f"| {name} | {arm} | " + " | ".join(
                    _fmt(entry["at"].get(n, entry["at"].get(str(n)))) for n in points)
                    + f" | {_fmt(entry['end'])} | {_fmt(entry['inputs'])} |")
        lines.append("")
    lines += _comparison_table(
        testing.get("diversity", {}), DIVERSITY, "Input diversity",
        "The diversity of each arm's first 120 inputs (medians over seeds): distinct grammar "
        "productions and k-paths, distinct outputs, mean structural distance, size entropy and "
        "byte 4-gram distance.", lambda m: DIVERSITY_NAMES.get(m, m))
    return lines


def checks(testing: dict) -> list[str]:
    """The labels and the branch sides against the records."""
    labels, measured = testing.get("labels_check"), testing.get("sides_check")
    lines = []
    if labels:
        lines += [f"- Labels: {labels['checked']} units and arms checked against the records' "
                  "class counts, " + (f"{len(labels['mismatches'])} mismatches: "
                                      + "; ".join(labels["mismatches"][:20])
                                      if labels["mismatches"] else "all equal")]
    for name, entry in (measured or {}).items():
        lines.append(f"- Branch sides of {name}: {len(entry['mismatches'])} of {entry['checked']} "
                     "run prefixes differ from the records' branches"
                     + (f"; {entry['not_measured']} of {entry['inputs']} inputs not measured"
                        if entry["not_measured"] else ""))
    return ["", "## Checks", "",
            "The coverage check compares per-input unions with stored batched LLVM summaries. "
            "LLVM summaries select the best-covered function instantiation; the union includes "
            "outcomes across instantiations, notably in Expat. Parser process state can also "
            "affect batch totals. A difference alone is not a failed measurement.", "",
            *lines] if lines else []


def markdown(decision: dict, triage: list[dict] | None) -> str:
    lines = ["# Results", "",
             "A declared class is one of the subject's labeller, an inferred class one of "
             "Tablao's. A subject's observed classes are the declared classes any arm "
             "produced in any stored run; k is their number.", ""]
    lines += ["## Subjects", "",
              "| subject | spec lines | declared classes | observed classes (k) | inferred "
              "classes | parser | implementations | ceiling s | budget T s |",
              "|---|---:|---:|---:|---:|---|---:|---:|---:|"]
    for row in decision["subjects"]:
        lines.append(f"| {row['format']} | {row['specification_lines']} | "
                     f"{row['classes_declared']} | {row['classes_producible']} | "
                     f"{_fmt(row['classes_inferred'])} | {row['parser']} | "
                     f"{row['implementations']} | {_fmt(row['ceiling_seconds'])} | "
                     f"{_fmt(row['budget_seconds'])} |")

    head, lines = lines, []
    unevenness = decision["rq2"]
    # The long view's budget: 10 minutes in the full campaign.
    seconds = max((entry.get("long_seconds") or 0 for entry in unevenness.values()), default=0)
    long_ = "10 min" if seconds in (0, 600) else f"{_fmt(float(seconds))} s"
    lines += ["", "## RQ2. How does Tablao compare with Fandango and Peach in equivalence-class and parser-code coverage?", "",
              "Per subject and arm (Tablao for reference): the share of its inputs in its most "
              "common declared class and their evenness over the k observed classes (from "
              "its class frequencies, pooled over seeds), the observed classes it missed "
              f"within 300 inputs and within {long_} (median over seeds; in parentheses "
              "those it missed in every seed), its valid inputs "
              f"within 300 and within {long_} and its validity in {long_} (medians), the "
              "predicted inputs to see every observed class from its frequencies (never: a "
              "class it never produced), and the observed inputs to every class in the "
              "subject's longest view (median over seeds; > n: the median seed did not reach "
              "them within its view, or a slower seed's view ended before it, n a lower bound "
              "on the median; seeds that reached them in parentheses). Lasted: the seconds "
              f"its {long_} view actually lasted (median over seeds), with the seeds whose run "
              "the memory ceiling or an error ended before the budget (cut); its columns "
              f"within {long_} cover that time only.", "",
              f"| subject | k | arm | top share | evenness | missed in 300 | missed in {long_} | "
              f"valid in 300 | valid in {long_} | validity | lasted s | predicted inputs | "
              "observed inputs |",
              "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, entry in unevenness.items():
        for arm in (*CHANCE, TREATMENT):
            row = entry["arms"].get(arm)
            if row is None:
                continue
            predicted_cell = (_fmt(row["predicted"]) if row["predicted"] is not None
                              else "never" if row["shares"] else "-")
            missed = ["-" if f"missed_{n}" not in row else
                      f"{_fmt(row[f'missed_{n}'])} ({row[f'never_{n}']})" for n in ("300", "600")]
            lasted_cell = _fmt(row.get("long_lasted")) + (
                f" (cut {row['long_cut']})" if row.get("long_cut") else "")
            lines.append(f"| {name} | {entry['k']} | {arm} | {_fmt(row['top_share'])} | "
                         f"{_fmt(row['evenness'])} | {missed[0]} | {missed[1]} | "
                         f"{_fmt(row.get('valid_300'))} | "
                         f"{_fmt(row.get('valid_600'))} | {_fmt(row.get('validity_600'))} | "
                         f"{lasted_cell} | {predicted_cell} | {_censored(row['observed'])} |")

    part2, lines = lines, []
    turns = decision["rq3"]

    def turns_table(metric_name: str, title: str, text: str, extra=None) -> list[str]:
        tables = {other: _verdicts(turns["tests"][other][metric_name]) for other in BASELINES}
        meds = turns["medians"][metric_name]
        out = [f"### {title}", "", text, "",
               "| subject | " + ("k | " if extra else "") + f"{TREATMENT} | "
               + " | ".join(f"{other} | Â12" for other in BASELINES) + " |",
               "|---|" + ("---:|" if extra else "") + "---:|" + "---:|---:|" * len(BASELINES)]
        for name in BENCHMARK:
            if name not in meds:
                continue
            cells = []
            for other in BASELINES:
                entry = tables[other].get(name)
                cells += [_fmt(meds[name].get(other, {}).get(metric_name)),
                          "-" if entry is None else f"{entry['a12']:.2f} {MARK[entry['verdict']]}"]
            out.append(f"| {name} | " + (f"{extra(name)} | " if extra else "")
                       + f"{_fmt(meds[name].get(TREATMENT, {}).get(metric_name))} | "
                       + " | ".join(cells) + " |")
        return out + ["", *_summary({o: {metric_name: turns["tests"][o][metric_name]}
                                     for o in BASELINES}, lambda m: m), ""]

    def k_of(name: str) -> str:
        return _fmt(unevenness.get(name, {}).get("k"))

    lines += ["", "## RQ3. What do partitioning and turns each add to Tablao?",
              "",
              "Medians over seeds; Â12 of Tablao against the arm, + win, = tie, - loss after "
              "Holm over the subjects, one family per comparison and metric.", ""]
    lines += turns_table(PRIMARY, "Classes within the first k inputs",
                       "Observed classes among each arm's first k inputs (the primary "
                       "metric).", k_of)
    if (decision.get("testing") or {}).get("code_classes") is None:
        lines += ["### Code groups within the first k inputs", "", NOT_MEASURED, ""]
    else:
        lines += turns_table(GROUPS, "Code groups within the first k inputs",
                           "The code groups among each arm's first k inputs: declared classes "
                           "whose inputs reach the same parser code count as one (RQ2, "
                           "declared classes in the parser's code).", k_of)
    inferred = turns.get("inferred", {})
    if inferred.get("rows"):
        verdicts = _verdicts(inferred["test"])
        lines += ["### Tablao's own classes within one round", "",
                  "The inferred classes, which Tablao and Tablao without turns share (Tablao "
                  "without a partition has one): those among each arm's first c inputs, c their "
                  "number (one round), and the inputs by which every one "
                  "has appeared (median over seeds, censored at the recorded 1000), next to the "
                  "inputs chance needs, predicted from Tablao without turns' shares of them.", "",
                  f"| subject | c | {TREATMENT} within c | {NO_TURNS} within c | Â12 | "
                  f"{TREATMENT} inputs to every class | {NO_TURNS} inputs to every class | "
                  "predicted by chance |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for name, row in inferred["rows"].items():
            mine, theirs = row["arms"].get(TREATMENT), row["arms"].get(NO_TURNS)
            entry = verdicts.get(name)
            lines.append(
                f"| {name} | {_fmt((mine or theirs)['classes'])} | "
                f"{_fmt(mine['within']) if mine else '-'} | "
                f"{_fmt(theirs['within']) if theirs else '-'} | "
                + ("-" if entry is None else f"{entry['a12']:.2f} {MARK[entry['verdict']]}")
                + f" | {_censored(mine['every']) if mine else '-'} | "
                f"{_censored(theirs['every']) if theirs else '-'} | {_fmt(row['predicted'])} |")
        lines += ["", *_summary({NO_TURNS: {INFERRED: inferred["test"]}}, lambda m: m), ""]
    lines += ["### Inputs to every observed class", "",
              "Observed in the subject's longest view (median over seeds, censored as in RQ2) "
              "and predicted from the arm's class frequencies.", "",
              "| subject | k | view | " + " | ".join(
                  f"{arm} observed | {arm} predicted" for arm in MAIN_ARMS) + " |",
              "|---|---:|---|" + "---:|---:|" * len(MAIN_ARMS)]
    for name, entry in unevenness.items():
        cells = []
        for arm in MAIN_ARMS:
            row = entry["arms"].get(arm)
            cells += ["-", "-"] if row is None else [
                _censored(row["observed"]),
                _fmt(row["predicted"]) if row["predicted"] is not None
                else "never" if row["shares"] else "-"]
        lines.append(f"| {name} | {entry['k']} | {entry['view']} | " + " | ".join(cells) + " |")
    lines.append("")
    lines += turns_table("classes@T", "Classes within the same time",
                       "Producible classes among each arm's outputs within the subject's budget "
                       "T (p2).")
    lines += turns_table("branches@300", "Branches within 300 inputs",
                       "Parser branches covered by each arm's first 300 inputs.")
    lines += ["### Ablations", "",
              f"Tablao against Tablao without each part on {PRIMARY}, over the subjects: wins, "
              "ties and losses of Tablao after Holm.", "",
              "| arm | wins | ties | losses | subjects | not compared |",
              "|---|---:|---:|---:|---:|---|"]
    for arm, result in turns["ablations"].items():
        lines.append(f"| {arm} | {result['wins']} | {result['ties']} | {result['losses']} | "
                     f"{len(result['tests'])} | {', '.join(result['not_compared']) or '-'} |")
    part3, lines = lines, []
    lines += ["", "## RQ1. What equivalence classes does Tablao infer, and how sensitive are they to the specification's wording?", "", "### Setup", "",
              "Tablao's inference seconds (median and maximum over its P1 seeds) and inferred "
              "classes (median), and each main arm's median setup seconds, over the seeds where "
              "its process delivered; failed: Tablao's seeds whose process crashed or hung "
              "(timed out: hung past its time limit, so its inference took at least that "
              "long), which these columns leave out.", "",
              "| subject | inference s | inference max s | inferred classes | failed | "
              + " | ".join(f"{arm} setup s" for arm in MAIN_ARMS) + " |",
              "|---|---:|---:|---:|---:|" + "---:|" * len(MAIN_ARMS)]
    for name, row in decision["rq1"]["setup"].items():
        failed = row.get("failed", 0)
        failed_cell = (f"{failed} ({row['timed_out']} timed out)" if row.get("timed_out")
                       else str(failed))
        lines.append(f"| {name} | {_fmt(row['inference_median'])} | "
                     f"{_fmt(row['inference_max'])} | {_fmt(row['inferred_classes'])} | "
                     f"{failed_cell} | "
                     + " | ".join(_fmt(row["setup"].get(arm)) for arm in MAIN_ARMS) + " |")

    if decision["rq1"].get("markdown"):
        lines += ["", decision["rq1"]["markdown"], ""]
    lines = head + lines + part2 + part3

    lines += testing_tables(decision.get("testing") or {},
                            {name: entry["k"] for name, entry in unevenness.items()})
    rq4 = decision["rq4"]
    lines += ["", "## RQ4. Which bugs and vulnerabilities do these class gains expose, and why?", ""]
    lines += ["### Bugs", "",
              "Two instruments run every main arm's P1 inputs: the subjects' independent "
              "implementations (every P1 seed), whose disagreements are grouped by signature, "
              "and the reader population (its recorded seeds), whose rejections, "
              "crashes, departures from the majority of an input's readers and "
              "misidentifications are grouped by signature.", ""]
    if decision.get("catalog"):
        catalog = decision["catalog"]
        lines += ["Adjudicated catalog (BUGS.md); distinct defects, separately from deviations.", "",
                  "| Generator | Bugs | Vulnerabilities |", "|---|---:|---:|"]
        for arm, counts in catalog["arms"].items():
            lines.append(f"| {arm} | {counts['bugs']} | {counts['vulnerabilities']} |")
        lines += [f"| All generators | {catalog['bugs']} | {catalog['vulnerabilities']} |", ""]
    for instrument in INSTRUMENTS:
        result = rq4.get(instrument)
        title = ("Subjects' implementations" if instrument == "implementations"
                 else "Reader population")
        undone = (result or {}).get("incomplete") or {}
        missing_line = ("Not compared, scripts/defects.py having left units without a "
                        "differential file: " + "; ".join(
                            f"{name} (seeds {', '.join(map(str, seeds))})"
                            for name, seeds in undone.items()) + ".") if undone else ""
        if not result or not result["medians"]:
            if instrument == "implementations":
                lines += [f"### {title}", "", missing_line or "Not run (scripts/defects.py).",
                          ""]
            continue
        extra = ""
        if instrument == "readers":
            incomplete = [arm for arm, run in result["runs"].items() if not run["complete"]]
            extra = (f" Seeds {', '.join(map(str, result['seeds']))}. A reader's value is "
                     "judged against the majority of all readers of the same input."
                     + (f" Runs not complete: {', '.join(incomplete)}." if incomplete else ""))
        lines += [f"### {title}", "",
                  "Distinct deviations within each arm's first 30, 120 and 300 inputs (medians "
                  "over seeds). A deviation is one "
                  + ("reader and how it departs: a rejection with its cause, a departure from the "
                     "majority on one field, a wrong type" if instrument == "readers"
                     else "implementation and how it departs from the majority of the input's "
                          "implementations")
                  + ("." if instrument == "readers" else
                     "; a verdict whose majority is a tie counts its dissenters too.")
                  + extra + (" " + missing_line if missing_line else ""), "",
                  "| subject | " + " | ".join(f"{arm} 30 / 120 / 300" for arm in MAIN_ARMS) + " |",
                  "|---|" + "---:|" * len(MAIN_ARMS)]
        for name, per_arm in result["medians"].items():
            lines.append(f"| {name} | " + " | ".join(
                " / ".join(_fmt(per_arm.get(arm, {}).get(m)) for m in DEFECTS)
                for arm in MAIN_ARMS) + " |")
        lines += ["", *_summary(result["tests"], lambda m: m), ""]
        for other, per_metric in result.get("pooled", {}).items():
            lines.append(f"Over every subject and seed, Tablao against {other}: " + "; ".join(
                f"{m.split('@')[1]} inputs {r['wins']} more, {r['losses']} fewer, {r['ties']} "
                f"equal (sign test p = {_fmt(r['p'])})" for m, r in per_metric.items()) + ".")
        found = result.get("novelty")
        lines += ["", f"#### New deviations from a new class ({instrument})", ""]
        if found and (found.get("pooled") or found.get("arms")):
            lines += [NOVELTY_TEXT.format(
                outcome="a new deviation: the input exposes " + (
                    "a reader signature" if instrument == "readers" else "a deviation")
                + " that no earlier input of the run exposes",
                outcomes="new deviations") + (
                " The readers ran on the first 300 inputs."
                if instrument == "readers" else ""), "",
                *_novelty_table([("deviations", found)], {n: e["k"] for n, e in unevenness.items()},
                                "outcome")]
        else:
            lines.append("No run with a deviation to compare.")
        if result["sensitivity"]:
            lines += ["", "Without the signatures triage attributes to the harness:", "",
                      *_summary(result["sensitivity"], lambda m: m.removeprefix("clean_"))]
        rows = [{**row, "format": name} for name, found in result["only"].items()
                for row in found]
        if rows:
            lines += ["", f"#### Signatures only one arm exposes ({instrument})", "",
                      "Per signature that one main arm exposes within 300 inputs in some seed "
                      "and no other main arm in any: the seeds that expose it, the declared "
                      "class of the first exposing input (the most common over those seeds), "
                      "each main arm's share of inputs in that class (RQ2's frequencies), and "
                      "the median position and seconds after setup of the first exposing "
                      "input.", "",
                      "| subject | signature | arm | seeds | class | "
                      + " | ".join(f"{arm} share" for arm in MAIN_ARMS)
                      + " | first at input | first after s |",
                      "|---|---|---|---:|---|" + "---:|" * len(MAIN_ARMS) + "---:|---:|"]
            for row in rows:
                lines.append(f"| {row['format']} | {_cell(row['signature'], 60)} | {row['arm']} "
                             f"| {row['seeds']}/{row['of']} | {_fmt(row['class'])} | "
                             + " | ".join(_fmt(row["shares"].get(arm)) for arm in MAIN_ARMS)
                             + f" | {_fmt(row['first_position'])} | "
                             f"{_fmt(row['first_seconds'])} |")
        lines.append("")
    lines += ["### Confirmed defects of the implementations", ""]
    if triage:
        lines += ["| subject | implementation | defect | known before | classes |",
                  "|---|---|---|---|---|"]
        for entry in triage:
            if entry.get("verdict") == "defect":
                lines.append(f"| {entry['format']} | {entry['implementation']} | "
                             f"{entry['description']} | {'yes' if entry.get('known') else 'no'} | "
                             f"{', '.join(entry.get('classes', []))} |")
    else:
        lines.append("No triage file given (`--triage`).")
    lines += checks(decision.get("testing") or {})
    failed = [line for stage in decision["failed_units"].values() for line in stage]
    if failed:
        lines += ["", "## Failed units", "", *(f"- {line}" for line in failed)]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--campaign", type=Path, default=ROOT / "results/campaign")
    parser.add_argument("--output", type=Path, help="default: <campaign>/analysis")
    parser.add_argument("--resamples", type=int, default=10_000)
    parser.add_argument("--triage", type=Path,
                        help="JSON list of triaged signatures: format, signature, implementation, "
                             "verdict (defect | harness | spec), description, known, classes")
    parser.add_argument("--readers", type=Path,
                        help="the recorded reader results (default: "
                             "<campaign>/readers/RQ4.json, if it exists)")
    parser.add_argument("--quiet", action="store_true", help="do not print the tables")
    parser.add_argument("--no-sides", action="store_true",
                        help="do not measure each input's branch sides, which runs the parsers "
                             "(the analyses that read them then report not measured)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1,
                        help="parser runs at once to measure each input's branch sides")
    args = parser.parse_args()
    args.output = args.output or args.campaign / "analysis"
    triage = json.loads(args.triage.read_text()) if args.triage and args.triage.exists() else None
    artifacts = {entry["signature"] for entry in triage or [] if entry.get("verdict") == "harness"}
    decision = decide(args.campaign, args.resamples, artifacts, args.readers,
                      measure_sides=not args.no_sides, workers=args.workers, output=args.output)
    from scripts.bug_catalog import catalog
    decision["catalog"] = catalog(ROOT.parent / "BUGS.md")
    decision["catalog"]["source"] = "BUGS.md"
    text = markdown(decision, triage)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "DECISION.json").write_text(json.dumps(decision, indent=1, default=str) + "\n")
    (args.output / "TABLES.md").write_text(text)
    if not args.quiet:
        print(text)


if __name__ == "__main__":
    main()
