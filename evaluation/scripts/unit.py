#!/usr/bin/env python3
"""One unit of the evaluation: one subject, one seed, one protocol, every arm.

Protocols:
  inputs  each arm generates until `--target` oracle-valid inputs (or `--ceiling` seconds);
          coverage is measured within its first n inputs for every n of `--prefixes` and on the
          whole suite, diversity on its first `--diversity-inputs`.
  time    each arm generates for `--budget` seconds; coverage is measured on every valid output
          and within its first n outputs, diversity on its first `--stored-outputs`.
  both    one run per arm gives both: each arm of `--time-arms` generates until it has
          `--target` valid inputs and `--budget` seconds have passed (or `--ceiling`), and the
          unit writes the inputs record from its first `--target` valid inputs to `--output`
          and the time record from its outputs of the first `--budget` seconds to
          `--time-output`; the other arms run the inputs protocol and appear in the inputs
          record only. With `--long-budget` and `--long-output`, each arm of `--long-arms`
          (default: the time arms) generates for `--long-budget` seconds instead, and the unit
          also writes the long record from all its outputs, a third view of the same run. Every
          record is as the separate protocols write it.

The inputs view of a run is its first `--target` valid inputs that arrived within `--ceiling`,
so that a run that goes on past the ceiling gives the same inputs view as one that stops there.

Each arm runs in a fresh interpreter whose hash seed is the unit's seed and whose garbage
collector runs less often (`GC_THRESHOLDS`), with at most `MEMORY_LIMIT` of memory, and the arm
order rotates with the seed. Setup is not part of a budget: `setup_seconds`, the generator's
construction (Tablao's inference included), is reported separately; the ceiling or budget
starts when setup ends and bounds `collection_seconds`, the generation, and each input's
arrival counts from the same moment.
Per arm the record holds validity, timing (with each stored input's arrival), the count of each
declared class (the subject's labeller), diversity, and parser coverage; for Tablao also its own
classes against the declared ones and its inference report. The valid suites are kept next to
the record (`<output stem>.suites.json.gz`): the whole suite in the inputs protocol, the first
`--stored-outputs` outputs in the time protocol. Every view also records, per declared class,
the position and arrival of its first input (`class_first`), over all its outputs. An arm whose
process crashes is rerun once with the same seed; if it fails again it delivered nothing. An
arm whose process hits its timeout is not rerun, since the same seed would hang again; it
delivered nothing. Usage:

    .venv/bin/python scripts/unit.py --format png_large --seed 0 --target 300 --ceiling 600 \\
        --arms tablao,tablao-noturns,tablao-nopartition,fandango \\
        --output results/campaign/p1/png_large/seed_0.json
"""
from __future__ import annotations

import argparse
import dataclasses
import gc
import gzip
import json
import os
import resource
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from harness import formats  # noqa: E402
from harness.arms import ARMS  # noqa: E402

# Coverage prefixes per protocol: P1 within 30, 120 and 300 valid inputs, P2 within 30, 120,
# 480 and 1,000 valid outputs.
DEFAULT_PREFIXES = {"inputs": "30,120,300", "time": "30,120,480,1000"}
# Garbage-collector thresholds of every arm's process. With Python's defaults, collections that
# scan the derivation trees took a third of the generation time on the large specifications;
# the outputs are the same either way. The older generations keep Python's own pace: a tree is a
# cycle, so with rarer full collections (50, 1000) discarded trees piled up, and Fandango 1.3.2
# reached `MEMORY_LIMIT` on four formats within 115 to 190 s of its 600 s. With these it still
# does on TAR, after some 200 s, long after its last new class and branch.
GC_THRESHOLDS = (200_000, 10, 10)
# Memory ceiling of every arm's process, beside the ceiling on time: Fandango's population grows
# past 14 GB on the BMP specifications, and the units running at once share the machine's
# memory. An arm that reaches it keeps the inputs it delivered before.
MEMORY_LIMIT = 5 << 30


def _source() -> dict:
    """The commit this unit ran from, and whether the checkout had uncommitted changes."""
    def git(*command: str) -> str:
        try:
            return subprocess.run(["git", *command], cwd=ROOT, capture_output=True,
                                  text=True).stdout.strip()
        except FileNotFoundError:
            return ""

    return {"source_commit": git("rev-parse", "HEAD"),
            "source_dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}


# The inputs whose inferred class a view records in order (`generator_sequence`): beyond one
# round of the largest partition, and beyond the inputs chance needs to see every class.
_SEQUENCE = 1000


def _view(spec, run, keep: list[int], generated: int, seconds: float, cap: int,
          extra: dict) -> dict:
    """The worker result of one view of a run: the valid outputs `keep` (indices into the run's
    valid outputs, in arrival order), with the outputs generated and the clock seconds up to
    the view's end."""
    from harness.metrics import byte_ngram_distance, diversity

    trees = [run.trees[i] for i in keep]
    raws = [run.raws[i] for i in keep]
    times = [run.times[i] for i in keep]
    generator: dict = {}
    if run.class_labels is not None:
        # Tablao's class x declared class (None: fits no declared class).
        table: dict[str, Counter] = {}
        for i in keep:
            origin = run.generator_classes[i]
            name = run.class_labels[origin] if origin is not None else "?"
            table.setdefault(name, Counter())[str(spec.class_of(run.raws[i]))] += 1
        generator = {"generator_classes": len(run.class_labels),
                     "generator_class_labels": run.class_labels,
                     # The inferred class of each of the view's first inputs, in arrival
                     # order: Tablao's own classes within one round (scripts/analyze.py).
                     "generator_sequence": [run.generator_classes[i]
                                            for i in keep[:_SEQUENCE]],
                     "generator_vs_declared": {k: dict(v) for k, v in table.items()},
                     **({"inference": run.inference} if run.inference else {})}
    declared = [spec.class_of(raw) for raw in raws]
    labels = Counter(declared)
    # Per declared class, the position (1-based, among the view's valid outputs) and the
    # arrival of its first input: class discovery over the whole view, beyond the stored suite.
    first: dict[str, list] = {}
    for position, (label, arrival) in enumerate(zip(declared, times), 1):
        if label in spec.classes:
            first.setdefault(str(label), [position, round(arrival, 4)])
    metrics = {
        "attained": len(raws),
        "generated": generated,
        # Setup is reported, not charged: the rate and the budget count generation only.
        "setup_seconds": run.setup_seconds,
        "collection_seconds": seconds,
        "independent_validity": len(raws) / generated if generated else 0.0,
        "valid_per_second": len(raws) / seconds if seconds else 0.0,
        "classes_occupied": sum(1 for label in labels if label in spec.classes),
        "top_class_share": max(labels.values()) / len(raws) if raws else 0.0,
        **extra,
    }
    # Diversity is measured on each arm's first valid outputs, the same count for every arm:
    # in P1 the first `--diversity-inputs`, in P2 the first `--stored-outputs`. Every output
    # has a derivation tree; the byte 4-gram distance needs none.
    div_trees, div_raws = trees[:cap], raws[:cap]
    metrics.update(
        {f"div_{k}": v for k, v in dataclasses.asdict(diversity(div_trees, div_raws)).items()}
    )
    # Distribution-level diversity over distinct outputs as well: duplicates of an unusual
    # input raise pairwise distance and size entropy although they add no test value.
    first_tree: dict[bytes, object] = {}
    for tree, raw in zip(div_trees, div_raws):
        first_tree.setdefault(raw, tree)
    distinct = dataclasses.asdict(diversity(list(first_tree.values()), list(first_tree)))
    for key in ("mean_pairwise_distance", "size_entropy", "size_stdev"):
        metrics[f"udiv_{key}"] = distinct[key]
    metrics["udiv_byte4_distance"] = byte_ngram_distance(raws[:cap])
    return {"metrics": metrics, "classes": {str(k): v for k, v in labels.items()},
            "class_first": first,
            "generator": generator, "raws_hex": [raw.hex() for raw in raws],
            "times": [round(t, 4) for t in times]}


def _worker(args) -> None:
    from harness.generation import collect

    spec = formats.load(args.format)
    both = args.protocol == "both"
    inputs = args.protocol in ("inputs", "both")
    long_ = both and args.long_budget is not None
    # The metrics read the trees of each view's first outputs only (diversity).
    keep_trees = max(args.target if inputs else 0, args.stored_outputs, args.diversity_inputs)
    # A run with a long view generates for its whole budget, which is at least the ceiling.
    budget = args.long_budget if long_ else args.budget if both else None
    run = collect(str(spec.fan_path), args.arm_worker, args.seed,
                  budget if long_ else args.ceiling if inputs else args.budget, spec.valid,
                  target=args.target if inputs else None, budget=budget,
                  keep_trees=keep_trees, memory_limit=MEMORY_LIMIT)
    extra = {"generation_error": run.error} if run.error else {}

    def within(seconds: float) -> dict:
        """The time view of the run's outputs within `seconds`."""
        keep = [i for i, arrival in enumerate(run.times) if arrival <= seconds]
        return _view(spec, run, keep, sum(1 for arrival in run.arrivals if arrival <= seconds),
                     min(seconds, run.collection_seconds), args.stored_outputs, extra)

    if not inputs:
        result = within(args.budget)
    else:
        # The inputs view: the first `--target` valid inputs within the ceiling, with the
        # outputs generated and the time up to the last of them (a run with a time or long
        # view goes on).
        keep = [i for i, arrival in enumerate(run.times) if arrival <= args.ceiling]
        keep = keep[:args.target]
        if len(keep) == args.target:
            end = run.times[keep[-1]]
        else:
            end = min(args.ceiling, run.collection_seconds)
        generated = sum(1 for arrival in run.arrivals if arrival <= end)
        result = _view(spec, run, keep, generated, end, args.diversity_inputs, extra)
        if both:
            result = {"inputs": result, "time": within(args.budget),
                      **({"long": within(args.long_budget)} if long_ else {})}
    args.output.write_text(json.dumps(result, allow_nan=False) + "\n")


def _attempt(command: list[str], env: dict, timeout: float,
             output: Path) -> tuple[dict | None, str, bool]:
    """Run an arm worker once: its result, or None and the last line it printed on failure,
    and whether the process hit its timeout."""
    output.unlink(missing_ok=True)
    try:
        subprocess.run(command, cwd=ROOT, check=True, capture_output=True, timeout=timeout,
                       env=env)
        return json.loads(output.read_text()), "", False
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) \
            else (exc.stderr or "")
        return (None, (stderr.strip().splitlines() or [type(exc).__name__])[-1],
                isinstance(exc, subprocess.TimeoutExpired))


def _failed_arm(seconds: float, reason: str) -> dict:
    """The worker result of an arm whose process crashed or hung: an empty suite."""
    return {"metrics": {"attained": 0, "generated": 0, "setup_seconds": 0.0,
                        "collection_seconds": seconds,
                        "independent_validity": 0.0, "valid_per_second": 0.0,
                        "classes_occupied": 0, "top_class_share": 0.0,
                        "worker_error": reason},
            "classes": {}, "class_first": {}, "generator": {}, "raws_hex": [], "times": []}


def _write(record: dict, suites: dict[str, list[bytes]], spec, prefixes: list[int],
           keep: int | None, output: Path) -> None:
    """Measure coverage on each arm's suite and write the suites, then the record. `keep`
    bounds the stored suites (None: whole)."""
    for arm, suite in suites.items():
        # Coverage within an arm's first n inputs for every prefix n it reached, and on its
        # whole suite. An arm with no valid input covers nothing.
        sizes = sorted({size for size in prefixes if size < len(suite)} | {len(suite)} - {0})
        record[arm]["coverage_at"] = {str(size): spec.measure(suite[:size]) for size in sizes}
        whole = record[arm]["coverage_at"].get(str(len(suite)), {})
        record[arm]["branches"] = whole.get("branches", 0)
        record[arm]["lines"] = whole.get("lines", 0)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Suites first: a record without its suites must not look like a finished unit. P1 keeps
    # each arm's whole suite; P2 keeps each arm's first `--stored-outputs` outputs (suites of
    # fast generators run to tens of thousands of inputs), coverage was measured on all of them.
    if keep is not None:
        record["suite_stored"] = {arm: min(len(suite), keep) for arm, suite in suites.items()}
    with gzip.open(output.with_suffix(".suites.json.gz"), "wt") as stream:
        json.dump({arm: [raw.hex() for raw in suite[:keep]] for arm, suite in suites.items()},
                  stream)
    output.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
    summary = " ".join(
        f"{arm}:valid={record[arm]['attained']} classes={record[arm]['classes_occupied']}"
        f" branches={record[arm]['branches']}" for arm in suites
    )
    print(f"{record['format']} seed={record['seed']} {record['protocol']}: {summary}",
          flush=True)


def _prefixes(value: str | None, protocol: str) -> list[int]:
    return sorted({int(p) for p in (DEFAULT_PREFIXES[protocol] if value is None
                                    else value).split(",") if p})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--format", required=True, choices=formats.names())
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--protocol", choices=("inputs", "time", "both"), default="inputs")
    parser.add_argument("--target", type=int, default=300)
    parser.add_argument("--ceiling", type=float, default=600.0)
    parser.add_argument("--budget", type=float,
                        help="seconds of generation (the time and both protocols)")
    parser.add_argument("--prefixes",
                        help="coverage prefixes, comma-separated (default "
                             f"{DEFAULT_PREFIXES['inputs']} for the inputs protocol, "
                             f"{DEFAULT_PREFIXES['time']} for the time protocol)")
    parser.add_argument("--diversity-inputs", type=int, default=120,
                        help="inputs protocol: diversity on each arm's first this many valid "
                             "inputs")
    parser.add_argument("--arms", required=True, help=f"comma-separated, from {list(ARMS)}")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stored-outputs", type=int, default=1000,
                        help="time protocol: diversity on each arm's first this many valid "
                             "outputs, which the suites and arrival times keep")
    parser.add_argument("--short-arms",
                        help="the arms that generate only `--short-target` valid inputs (the "
                             "ablations, whose analysis reads at most the first k)")
    parser.add_argument("--short-target", type=int, default=120)
    parser.add_argument("--time-arms",
                        help="both: the arms that also give the time record (default all)")
    parser.add_argument("--time-output", type=Path, help="both: the time record")
    parser.add_argument("--time-prefixes",
                        help=f"both: the time record's coverage prefixes (default "
                             f"{DEFAULT_PREFIXES['time']})")
    parser.add_argument("--long-budget", type=float,
                        help="both: the seconds the arms of the long record generate for, at "
                             "least the ceiling")
    parser.add_argument("--long-arms",
                        help="both: the arms that also give the long record (default: the time "
                             "arms)")
    parser.add_argument("--long-output", type=Path, help="both: the long record")
    parser.add_argument("--long-prefixes",
                        help=f"both: the long record's coverage prefixes (default "
                             f"{DEFAULT_PREFIXES['time']})")
    parser.add_argument("--arm-worker", help=argparse.SUPPRESS)
    # Set by scripts/campaign.py: the rerun of a unit that failed as a whole, and the failure
    # record written when the rerun fails too.
    parser.add_argument("--first-unit-error", help=argparse.SUPPRESS)
    parser.add_argument("--unit-error", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.arm_worker:
        # The arm's process (not `_worker` itself, which tests call in theirs).
        gc.set_threshold(*GC_THRESHOLDS)
        try:
            resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT, MEMORY_LIMIT))
        except (ValueError, OSError):
            pass  # not enforced on macOS; the image runs Linux
        _worker(args)
        return
    both = args.protocol == "both"
    long_ = both and args.long_output is not None
    if args.protocol in ("time", "both") and args.budget is None:
        parser.error(f"--protocol {args.protocol} needs --budget")
    if both and args.time_output is None:
        parser.error("--protocol both needs --time-output")
    if both and args.ceiling < args.budget:
        parser.error("--protocol both needs a ceiling of at least the budget")
    if (args.long_output is None) != (args.long_budget is None) or (
            args.long_output is not None and not both):
        parser.error("--long-output and --long-budget go together, with --protocol both")
    if long_ and args.long_budget < args.ceiling:
        parser.error("--long-budget must be at least the ceiling")
    protocol = "inputs" if both else args.protocol
    spec = formats.load(args.format)
    prefixes = _prefixes(args.prefixes, protocol)
    if protocol == "inputs" and args.prefixes is None and getattr(spec, "classes", ()):
        # Coverage within the first k inputs too, k the declared classes: one per class.
        prefixes = sorted({*prefixes, len(spec.classes)})

    def arm_list(value: str | None, default: list[str]) -> list[str]:
        return default if value is None else [arm.strip() for arm in value.split(",")
                                              if arm.strip()]

    arms = arm_list(args.arms, [])
    timed = arm_list(args.time_arms, arms) if both else []
    longs = arm_list(args.long_arms, timed) if long_ else []
    shorts = arm_list(args.short_arms, [])
    unknown = [arm for arm in arms + timed + longs + shorts if arm not in ARMS]
    if unknown:
        parser.error(f"unknown arms {unknown}; the arms are {list(ARMS)}")
    if not set(timed) <= set(arms):
        parser.error("--time-arms must be among --arms")
    if not set(longs) <= set(timed):
        parser.error("--long-arms must be among the time arms")
    if set(shorts) & set(timed):
        parser.error("--short-arms must not give a time record")
    shift = args.seed % len(arms)
    order = arms[shift:] + arms[:shift]
    record: dict = {
        "format": args.format, "parser": spec.parser,
        "seed": args.seed, "protocol": protocol,
        "target": args.target, "ceiling_seconds": args.ceiling, "budget_seconds": args.budget,
        "coverage_prefixes": prefixes,
        "diversity_inputs": (args.diversity_inputs if protocol == "inputs"
                             else args.stored_outputs),
        "fan": spec.fan, **spec.hashes(), "arm_order": order,
        "stored_outputs": args.stored_outputs,
        "pythonhashseed": args.seed,
        **_source(),
        **({"attempts": 2, "first_unit_error": args.first_unit_error}
           if args.first_unit_error is not None else {}),
    }
    # The records of the views beside the inputs record, by kind: [record, suites, the record's
    # arms, prefixes, path]. `shared_run` says that their arms' outputs are those of the inputs
    # record's runs.
    views: dict[str, list] = {}
    if both:
        record["shared_run"] = True
        for kind, kind_arms, budget, kind_prefixes, path in (
                ("time", timed, args.budget, args.time_prefixes, args.time_output),
                ("long", longs, args.long_budget, args.long_prefixes, args.long_output)):
            if kind == "long" and not long_:
                continue
            view_prefixes = _prefixes(kind_prefixes, "time")
            views[kind] = [{**record, "protocol": "time", "budget_seconds": budget,
                            "coverage_prefixes": view_prefixes,
                            "diversity_inputs": args.stored_outputs,
                            "arm_order": [arm for arm in order if arm in kind_arms]},
                           {}, kind_arms, view_prefixes, path]
    if args.unit_error is not None:
        # Both attempts failed: a record with no arm entries and no suites, so every arm of
        # `arm_order` delivered nothing in this unit.
        outputs = [(view[0], view[4]) for view in views.values()] + [(record, args.output)]
        for failed, path in outputs:
            failed["unit_error"] = args.unit_error
            path.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(path.with_suffix(".suites.json.gz"), "wt") as stream:
                json.dump({}, stream)
            path.write_text(json.dumps(failed, indent=2, allow_nan=False) + "\n")
        return
    suites: dict[str, list[bytes]] = {}
    for arm in order:
        arm_protocol = "both" if arm in timed else protocol
        target = args.short_target if arm in shorts else args.target
        kinds = [kind for kind, view in views.items() if arm in view[2]]
        limit = (args.long_budget if arm in longs else
                 args.ceiling if arm_protocol != "time" else args.budget)
        with tempfile.TemporaryDirectory(prefix=f"{args.format}_arm_") as directory:
            worker_output = Path(directory) / "arm.json"
            command = [sys.executable, __file__, "--format", args.format,
                       "--seed", str(args.seed), "--protocol", arm_protocol,
                       "--target", str(target), "--ceiling", str(args.ceiling),
                       *(["--budget", str(args.budget)] if args.budget is not None else []),
                       *(["--long-budget", str(args.long_budget)] if arm in longs else []),
                       "--arms", arm, "--arm-worker", arm,
                       "--stored-outputs", str(args.stored_outputs),
                       "--diversity-inputs", str(args.diversity_inputs),
                       "--output", str(worker_output)]
            started = time.perf_counter()
            # Fandango iterates hash-ordered sets, so its outputs vary with Python's
            # per-process hash randomization; the hash seed is the run seed.
            env = dict(os.environ, PYTHONHASHSEED=str(args.seed))
            # The limit starts after setup, so the margin also bounds setup.
            worker, error, timed_out = _attempt(command, env, limit + 600, worker_output)
            rerun = {}
            if worker is None and timed_out:
                # A run that hung hangs again with the same seed: it is not rerun.
                rerun = {"timed_out": True}
            elif worker is None:
                # A crashed arm is rerun once, with the same command.
                rerun = {"rerun": True, "first_error": error}
                started = time.perf_counter()
                worker, error, _timed_out = _attempt(command, env, limit + 600, worker_output)
            if worker is None:
                # It delivered nothing; the unit keeps the other arms.
                failed = _failed_arm(time.perf_counter() - started, error)
                worker = ({"inputs": failed, **{kind: failed for kind in kinds}}
                          if arm_protocol == "both" else failed)
            process_seconds = time.perf_counter() - started
        parts = ([(worker["inputs"], record, suites, target)]
                 + [(worker[kind], views[kind][0], views[kind][1], args.stored_outputs)
                    for kind in kinds]
                 if arm_protocol == "both" else
                 [(worker, record, suites,
                   target if protocol == "inputs" else args.stored_outputs)])
        for view, into, into_suites, stored in parts:
            into_suites[arm] = [bytes.fromhex(value) for value in view["raws_hex"]]
            # Seconds from the end of the arm's setup to each stored input's arrival (time
            # to a defect).
            into[arm] = {**view["metrics"], "process_seconds": process_seconds, **rerun,
                         "class_counts": view["classes"], "class_first": view["class_first"],
                         **view["generator"], "arrival_seconds": view["times"][:stored]}

    if protocol == "inputs":
        suites = {arm: suites[arm][:args.target] for arm in arms}
    else:
        suites = {arm: suites[arm] for arm in arms}
    # The views first: a finished inputs record means that the unit is done.
    for view_record, view_suites, view_arms, view_prefixes, path in views.values():
        _write(view_record, {arm: view_suites[arm] for arm in view_arms}, spec, view_prefixes,
               args.stored_outputs, path)
    _write(record, suites, spec, prefixes, None if protocol == "inputs" else args.stored_outputs,
           args.output)


if __name__ == "__main__":
    main()
