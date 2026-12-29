#!/usr/bin/env python3
"""RQ4: differential testing of the P1 suites, and the rarity of the classes that expose defects.

Reads the unit records of the P1 stage (`<dir>/<format>/seed_<n>.json` with their
`.suites.json.gz`), and of each record the main arms' first 300 inputs. For each subject it
runs every implementation that harness/differential registers for it once on the union of all
units' distinct inputs, groups the disagreements by signature (which implementations disagree,
and how), and writes:

- `<format>/differential/seed_<n>.json`: per arm of the unit, the sorted signatures its suite
  exposes, the signatures exposed within its first 30, 120 and 300 inputs (generation order),
  and the position of the first input exposing each signature (read by scripts/analyze.py);
- `<format>/differential/SUMMARY.json`: per signature, its inputs, the declared classes of
  those inputs, how many units of each arm exposed it, and the rarity of those classes: per
  arm, the share of its inputs, pooled over every unit, that fall into them.

An implementation that is registered but not built is an error, checked for every subject
before any runs. `--allow-missing` (the reduced campaign) goes on without it and records the
omission in SUMMARY.json. A unit that failed as a whole (`unit_error`, no suites) has no
differential file and is listed in SUMMARY.json. A format whose SUMMARY.json is newer than
its unit records, covers the same units and implementations, and was written by the same
harness (`harness_sha256`: the sources of harness/differential and the built drivers of
build/differential/bin) is not run again unless `--restart` is given. Usage:

    .venv/bin/python scripts/defects.py results/campaign/p1
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from harness import formats  # noqa: E402
from harness.arms import MAIN_ARMS  # noqa: E402
from harness.differential import registry  # noqa: E402
from harness.differential.core import classify, run_implementations  # noqa: E402

PREFIXES = (30, 120, 300)


def _label(spec, raw: bytes) -> str:
    try:
        return str(spec.class_of(raw))
    except Exception:
        return "None"


# Inputs per job: a batch driver's batch, so that a driver starts the same processes as on the
# whole list, while a tool run once per input is spread over several workers.
CHUNK = 200


def run_parallel(available: list, inputs: list[bytes], extension: str, workers: int
                 ) -> tuple[dict, dict[str, float]]:
    """Every implementation on every input, in jobs of one implementation on up to CHUNK inputs
    run in parallel threads (each drives its own subprocesses), with the seconds each
    implementation's jobs took in all. Every input gets its own outcome, so the result does
    not depend on how the inputs are split."""
    def one(job):
        implementation, start = job
        started = time.perf_counter()
        part = run_implementations([implementation], inputs[start:start + CHUNK], extension)
        return part, time.perf_counter() - started

    jobs = [(implementation, start) for implementation in available
            for start in range(0, len(inputs), CHUNK)]
    results: dict = {raw: {} for raw in inputs}
    seconds: dict[str, float] = {implementation.name: 0.0 for implementation in available}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for (implementation, _start), (part, taken) in zip(jobs, pool.map(one, jobs)):
            seconds[implementation.name] += taken
            for raw, outcomes in part.items():
                results[raw].update(outcomes)
    return results, {name: round(taken, 1) for name, taken in seconds.items()}


# The files whose change changes the implementations' outcomes or their comparison.
HARNESS_SOURCES = ROOT / "harness" / "differential"
HARNESS_BUILDS = ROOT / "build" / "differential" / "bin"


def harness_digest() -> str:
    """SHA-256 over the harness's sources (drivers, adapters, normalization, comparison) and
    its built drivers, so that a change to any of them makes the results stale."""
    digest = hashlib.sha256()
    files = [p for p in HARNESS_SOURCES.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    if HARNESS_BUILDS.is_dir():
        files += [p for p in HARNESS_BUILDS.iterdir() if p.is_file()]
    for path in sorted(files):
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def up_to_date(folder: Path, digest: str | None = None) -> bool:
    """Whether `folder`'s differential/SUMMARY.json is newer than its unit records and its
    differential files, covers the same units and the implementations available now, and was
    written by the same harness (`digest`, default harness_digest())."""
    summary_path = folder / "differential" / "SUMMARY.json"
    if not summary_path.exists():
        return False
    summary = json.loads(summary_path.read_text())
    if summary.get("harness_sha256") != (digest or harness_digest()):
        return False
    records = sorted(folder.glob("seed_*.json"))
    written = sorted((folder / "differential").glob("seed_*.json"))
    newest = max((p.stat().st_mtime for p in [*records, *folder.glob("seed_*.suites.json.gz"),
                                              *written]), default=0.0)
    if summary_path.stat().st_mtime < newest:
        return False
    failed = {f"seed_{seed}.json" for seed in summary.get("failed_units", [])}
    if ({p.name for p in written} | failed != {p.name for p in records}
            or len(written) != summary.get("units")):
        return False
    spec = formats.load(folder.name)
    available = [i.name for i in registry.implementations(spec.binary or spec.name)
                 if i.available()]
    return [i["name"] for i in summary.get("implementations", [])] == available


def missing_implementations(name: str) -> list[str]:
    """The registered implementations of a format that are not built here."""
    spec = formats.load(name)
    # A variant such as png25 shares its base format's parser and implementations.
    return [i.name for i in registry.implementations(spec.binary or spec.name)
            if not i.available()]


def check_implementations(names: list[str], allow_missing: bool = False) -> list[str]:
    """One line per format whose registered implementations are not all built, unless
    `allow_missing`."""
    problems = []
    for name in names:
        missing = missing_implementations(name)
        if missing and not allow_missing:
            problems.append(f"{name}: not built: {', '.join(missing)}")
    return problems


def analyse(folder: Path, workers: int = 4, allow_missing: bool = False,
            digest: str | None = None) -> dict:
    spec = formats.load(folder.name)
    problems = check_implementations([folder.name], allow_missing)
    if problems:
        raise RuntimeError(f"{problems[0]} (harness/differential/build.sh)")
    units, failed = [], []
    for path in sorted(folder.glob("seed_*.json")):
        record = json.loads(path.read_text())
        if "unit_error" in record:
            failed.append(record["seed"])
            continue
        with gzip.open(path.with_suffix(".suites.json.gz"), "rt") as stream:
            suites = {arm: [bytes.fromhex(h) for h in hexes[:PREFIXES[-1]]]
                      for arm, hexes in json.load(stream).items() if arm in MAIN_ARMS}
        units.append((path, record, suites))
    distinct = list(dict.fromkeys(raw for _p, _r, suites in units for s in suites.values()
                                  for raw in s))
    base = spec.binary or spec.name
    candidates = registry.implementations(base)
    available = [i for i in candidates if i.available()]
    results, seconds = run_parallel(available, distinct, spec.extension, workers)
    comparator = registry.comparator(base)
    classes, verdicts = classify(results, comparator)
    out = folder / "differential"
    out.mkdir(exist_ok=True)
    exposed: dict[str, Counter] = defaultdict(Counter)
    pooled: dict[str, Counter] = defaultdict(Counter)
    for path, record, suites in units:
        per_arm, prefixes, first = {}, {}, {}
        for arm, suite in suites.items():
            positions: dict[str, int] = {}
            for position, raw in enumerate(suite, 1):
                if verdicts[raw].dissent:
                    positions.setdefault(verdicts[raw].signature, position)
            per_arm[arm] = sorted(positions)
            prefixes[arm] = {str(k): sorted(sig for sig, at in positions.items() if at <= k)
                             for k in PREFIXES}
            first[arm] = positions
            for signature in positions:
                exposed[signature][arm] += 1
            pooled[arm].update(_label(spec, raw) for raw in suite)
        (out / path.name).write_text(json.dumps({
            "format": folder.name, "seed": record["seed"],
            "implementations": [i.name for i in available], "arms": per_arm,
            "within": prefixes, "first_exposure": first}, indent=1) + "\n")

    def share(arm: str, classes: set[str]) -> float | None:
        total = sum(pooled[arm].values())
        return sum(pooled[arm][label] for label in classes) / total if total else None

    summary = []
    for entry in classes:
        labels = {_label(spec, raw) for raw in entry.inputs}
        summary.append({
            "signature": entry.signature, "inputs": len(entry.inputs),
            "dissent": [list(pair) for pair in entry.dissent],
            "classes": dict(Counter(_label(spec, raw) for raw in entry.inputs)),
            "units_exposing": dict(exposed[entry.signature]),
            "class_shares": {arm: share(arm, labels) for arm in sorted(pooled)},
            "example_hex": entry.example().hex() if len(entry.example()) <= 4096 else None,
        })
    missing = [i.name for i in candidates if i not in available]
    report = {"format": folder.name, "harness_sha256": digest or harness_digest(),
              "units": len(units), "failed_units": sorted(failed),
              "distinct_inputs": len(distinct),
              "implementations": [{**i.describe(), "seconds": seconds.get(i.name)}
                                  for i in available],
              # Only a run under --allow-missing gets here with any missing.
              "missing": missing, "missing_allowed": bool(missing),
              "agreeing_inputs": sum(1 for v in verdicts.values() if not v.dissent),
              "classes": summary}
    (out / "SUMMARY.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--formats", help="comma list (default: every format directory)")
    parser.add_argument("--workers", type=int, default=4,
                        help=f"jobs (an implementation on up to {CHUNK} inputs) run at once")
    parser.add_argument("--restart", action="store_true",
                        help="run every format again, also those whose SUMMARY.json is current")
    parser.add_argument("--allow-missing", action="store_true",
                        help="go on without unbuilt implementations and record them in "
                             "SUMMARY.json")
    args = parser.parse_args()
    wanted = set(args.formats.split(",")) if args.formats else None
    folders = []
    for folder in sorted(p for p in args.directory.iterdir() if p.is_dir()):
        if wanted and folder.name not in wanted or not any(folder.glob("seed_*.json")):
            continue
        folders.append(folder)
    problems = check_implementations([folder.name for folder in folders], args.allow_missing)
    if problems:
        sys.exit("registered implementations not built (harness/differential/build.sh):\n"
                 + "\n".join(problems))
    digest = harness_digest()
    for folder in folders:
        if not args.restart and up_to_date(folder, digest):
            print(f"{folder.name}: up to date (differential/SUMMARY.json; --restart runs it "
                  f"again)", flush=True)
            continue
        report = analyse(folder, args.workers, args.allow_missing, digest)
        print(f"{folder.name}: {report['distinct_inputs']} inputs, "
              f"{len(report['implementations'])} implementations"
              f"{' (missing: ' + ', '.join(report['missing']) + ')' if report['missing'] else ''}, "
              f"{len(report['classes'])} disagreement classes", flush=True)
        for entry in report["classes"]:
            print(f"    {entry['signature']}: {entry['inputs']} inputs, classes "
                  f"{sorted(entry['classes'])}, units {entry['units_exposing']}")


if __name__ == "__main__":
    main()
