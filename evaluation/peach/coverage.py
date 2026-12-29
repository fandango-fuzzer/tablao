#!/usr/bin/env python3
"""RQ2's code claim for Peach: the parser code a Peach run lacks belongs to the classes it misses.

Run in the evaluation's image, which holds the instrumented parsers, through
`evaluate.sh tables`; for one set of Peach runs:

    .venv/bin/python peach/coverage.py DIR --campaign results/campaign \\
        [--subjects png_large,...] [--prefix rq2/peach/free]

DIR holds peach/run.py's records (`<subject>/seed_<n>.valid.json.gz`, Peach's valid inputs in
order). Each distinct input runs once through the subject's instrumented parser
(scripts/sides.py's measurement: the branch sides it takes). The campaign's coverage cache
(results/campaign/analysis/sides) gives the sides of the paper's runs: every
generator's first 300 inputs on seeds 0 to 29.

Per run of Peach, and of Fandango for comparison, as scripts/classcode.py's class_attribution
computes it: the sides of the subject's union (any input of any run) that the run's first k
inputs do not reach (`lacked`, k the observed classes); the share of them reached only by
inputs of the classes the run has not produced (`attributed`); and the share that one input of
each missing class recovers against as many inputs of produced classes (`recovered_missing`,
`recovered_seen`, means over 200 draws). class_attribution draws those inputs from the same
generator's other seeds; Peach's other seeds rarely hold the classes it misses, so here they
come from every generator's other runs, for Peach and Fandango alike. Medians over
the runs per subject and over all runs, in `<DIR>/coverage.json`.

Over all of a generator's inputs together (`loss`; Peach: its valid inputs of every seed's ten
minutes; Fandango: its first 300 inputs of seeds 0 to 29, as the cache holds them): the share
of the union's sides they reach, the share they miss, and of the missed sides those that only
inputs of classes the generator never produces reach (from any generator's runs), the code it
loses with the classes it misses.

`<DIR>/coverage-numbers.tex` holds the paper's \\tn keys for them (`--prefix`, default
`rq2/peach`): `<prefix>/code/<arm>/...` pooled over the runs and `<prefix>/<subject>/loss/...`.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from harness import formats  # noqa: E402
from harness.c_coverage import Branch  # noqa: E402
from scripts.sides import _unpack  # noqa: E402
from scripts import sides as coverage_cache

DRAWS = 200


def load(subject: str, campaign: Path):
    with gzip.open(campaign / "analysis/sides" / f"{subject}.json.gz", "rt") as stream:
        cached = json.load(stream)
    sides = [Branch(*fields) for fields in cached["sides"]]
    masks = {}
    for sha1, text in cached["inputs"].items():
        if text is not None:
            mask = 0
            for index in _unpack(base64.b64decode(text))[0]:
                mask |= 1 << index
            masks[sha1] = mask
    return sides, masks, cached["runs"]


def peach_runs(subject: str, runs: Path, sides: list, masks: dict, workers: int = 1) -> list[dict]:
    spec = formats.load(subject)
    index = {side: position for position, side in enumerate(sides)}
    cache = runs / "coverage-cache" / f"{subject}.json.gz"
    harness = coverage_cache._harness(spec)
    stored_sides, blobs = coverage_cache._load(cache, harness)
    packed = coverage_cache._Packed(stored_sides, blobs)

    def save(failures):
        coverage_cache._save(cache, {"subject": subject, "harness": harness,
            "sides": packed.sides, "inputs": coverage_cache.Inputs(blobs),
            "runs": [], "check": [], "failures": failures})

    result = []
    for path in sorted((runs / subject).glob("seed_*.valid.json.gz"),
                       key=lambda p: int(p.name.split("_")[1].split(".")[0])):
        with gzip.open(path, "rt") as stream:
            valid = json.load(stream)
        seed = int(path.name.split("_")[1].split(".")[0])
        pending = {}
        for _position, _label, text in valid:
            raw = bytes.fromhex(text)
            sha1 = hashlib.sha1(raw).hexdigest()
            if sha1 not in masks and blobs.get(sha1) is None:
                pending[sha1] = raw
        if pending:
            failures = coverage_cache._measured(subject, spec, pending, workers, packed, save)
            save(failures)
            if failures:
                raise RuntimeError(f"{subject}: {len(failures)} Peach inputs could not be measured")
        sha1s, labels = [], []
        for _position, label, text in valid:
            raw = bytes.fromhex(text)
            sha1 = hashlib.sha1(raw).hexdigest()
            if sha1 not in masks:
                mask = 0
                for side_index in _unpack(blobs[sha1])[0]:
                    side = packed.sides[side_index]
                    if side not in index:
                        index[side] = len(sides)
                        sides.append(side)
                    mask |= 1 << index[side]
                masks[sha1] = mask
            sha1s.append(sha1)
            labels.append(label if label in spec.classes else None)
        result.append({"seed": seed, "arm": "peach", "sha1": sha1s, "labels": labels})
    return result


def attribution(runs: list[dict], masks: dict, k: int, arms: tuple[str, ...]) -> dict:
    union, reach = 0, defaultdict(int)
    for run in runs:
        for sha1, label in zip(run["sha1"], run["labels"]):
            mask = masks.get(sha1, 0)
            union |= mask
            if label is not None:
                reach[label] |= mask
    classes = sorted(reach)
    rows = []
    for run in runs:
        if run["arm"] not in arms or not run["sha1"]:
            continue
        rng = random.Random(f"0/{run['arm']}/{run['seed']}")
        prefix = run["sha1"][:k]
        covered = 0
        for sha1 in prefix:
            covered |= masks.get(sha1, 0)
        lacked = union & ~covered
        produced = {label for label in run["labels"][:k] if label is not None}
        seen_code = missing_code = 0
        for label in classes:
            if label in produced:
                seen_code |= reach[label]
            else:
                missing_code |= reach[label]
        pool = defaultdict(list)
        mine = set(prefix)
        for other in runs:
            if other is run:
                continue
            for sha1, label in zip(other["sha1"], other["labels"]):
                if label is not None and sha1 not in mine and sha1 in masks:
                    pool[label].append(masks[sha1])
        missing = [label for label in classes if label not in produced and pool[label]]
        seen = [label for label in sorted(produced) if pool[label]]
        recovered_missing, recovered_seen = [], []
        for _ in range(DRAWS):
            added = 0
            for label in missing:
                added |= rng.choice(pool[label])
            recovered_missing.append((lacked & added).bit_count())
            added = 0
            for _label in missing:
                if seen:
                    added |= rng.choice(pool[rng.choice(seen)])
            recovered_seen.append((lacked & added).bit_count())
        size = lacked.bit_count()
        rows.append({
            "arm": run["arm"], "seed": run["seed"], "inputs": len(prefix),
            "classes": len(produced), "missing": len(classes) - len(produced), "lacked": size,
            "attributed": (lacked & missing_code & ~seen_code).bit_count() / size if size else None,
            "recovered_missing": statistics.fmean(recovered_missing) / size if size else None,
            "recovered_seen": statistics.fmean(recovered_seen) / size if size else None,
        })
    return {"union": union.bit_count(), "classes": len(classes), "rows": rows}


def loss(runs: list[dict], masks: dict, arm: str) -> dict:
    """The code all of an arm's inputs together miss, and the part only its missing classes
    hold."""
    union, reach, mine, produced = 0, defaultdict(int), 0, set()
    for run in runs:
        for sha1, label in zip(run["sha1"], run["labels"]):
            mask = masks.get(sha1, 0)
            union |= mask
            if label is not None:
                reach[label] |= mask
            if run["arm"] == arm:
                mine |= mask
                if label is not None:
                    produced.add(label)
    if not mine:
        return {"classes": 0}
    seen_code = missing_code = 0
    for label, code in reach.items():
        if label in produced:
            seen_code |= code
        else:
            missing_code |= code
    missed = union & ~mine
    only = missed & missing_code & ~seen_code
    size = union.bit_count()
    return {"classes": len(produced), "of": len(reach), "union": size,
            "reached": mine.bit_count() / size, "missed": missed.bit_count() / size,
            "missed_sides": missed.bit_count(), "only_missing": only.bit_count(),
            "only_missing_of_missed": only.bit_count() / missed.bit_count()
            if missed else None}


def summary(rows: list[dict]) -> dict:
    def median(key):
        values = [row[key] for row in rows if row[key] is not None]
        return statistics.median(values) if values else None

    measured = [row for row in rows if row["recovered_missing"] is not None]
    return {"runs": len(rows), "lacked": median("lacked"), "attributed": median("attributed"),
            "recovered_missing": median("recovered_missing"),
            "recovered_seen": median("recovered_seen"),
            "more": sum(row["recovered_missing"] > row["recovered_seen"] for row in measured),
            "less": sum(row["recovered_missing"] < row["recovered_seen"] for row in measured)}


def numbers(result: dict, prefix: str) -> str:
    lines = ["% Generated by peach/coverage.py from Peach's runs; do not edit."]

    def put(key, value):
        lines.append(f"\\expandafter\\def\\csname tn@{prefix}/{key}\\endcsname{{{value}}}")

    for arm, row in result["arms"].items():
        for key in ("attributed", "recovered_missing", "recovered_seen"):
            if row[key] is not None:
                put(f"code/{arm}/{key}_pct", f"{100 * row[key]:.1f}")
        put(f"code/{arm}/runs", row["runs"])
        put(f"code/{arm}/runs_more", row["more"])
        put(f"code/{arm}/runs_less", row["less"])
    for subject, entry in result["subjects"].items():
        for arm, row in entry["loss"].items():
            if not row.get("union"):
                continue
            put(f"{subject}/loss/{arm}/reached_pct", f"{100 * row['reached']:.1f}")
            put(f"{subject}/loss/{arm}/missed_pct", f"{100 * row['missed']:.1f}")
            put(f"{subject}/loss/{arm}/only_missing_pct",
                f"{100 * row['only_missing'] / row['union']:.1f}")
            if row["only_missing_of_missed"] is not None:
                put(f"{subject}/loss/{arm}/only_missing_of_missed_pct",
                    f"{100 * row['only_missing_of_missed']:.1f}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("runs", type=Path)
    parser.add_argument("--campaign", type=Path, default=ROOT / "results/campaign")
    parser.add_argument("--subjects", default="")
    parser.add_argument("--prefix", default="rq2/peach")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    k_of = {name: entry["k"] for name, entry in json.loads(
        (args.campaign / "analysis/DECISION.json").read_text())["rq2"].items()}
    subjects = [s for s in args.subjects.split(",") if s] or sorted(
        p.name for p in args.runs.iterdir() if p.is_dir() and p.name in k_of)
    result = {"subjects": {}, "arms": {}}
    every = defaultdict(list)
    for subject in subjects:
        sides, masks, runs = load(subject, args.campaign)
        runs = runs + peach_runs(subject, args.runs, sides, masks, args.workers)
        data = attribution(runs, masks, k_of[subject], ("peach", "fandango"))
        per_arm = {}
        for arm in ("peach", "fandango"):
            rows = [row for row in data["rows"] if row["arm"] == arm]
            every[arm] += rows
            per_arm[arm] = summary(rows)
        losses = {arm: loss(runs, masks, arm) for arm in ("peach", "fandango")}
        result["subjects"][subject] = {"k": k_of[subject], "union": data["union"],
                                       "arms": per_arm, "loss": losses, "rows": data["rows"]}
        print(subject, json.dumps(per_arm), flush=True)
        print(subject, "loss", json.dumps(losses), flush=True)
    result["arms"] = {arm: summary(rows) for arm, rows in every.items()}
    print("all", json.dumps(result["arms"]), flush=True)
    (args.runs / "coverage.json").write_text(json.dumps(result, indent=1) + "\n")
    (args.runs / "coverage-numbers.tex").write_text(numbers(result, args.prefix))


if __name__ == "__main__":
    main()
