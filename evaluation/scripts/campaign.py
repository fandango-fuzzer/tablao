#!/usr/bin/env python3
"""The evaluation campaign; every stage resumes where it stopped.

    scripts/campaign.py all        # every stage below in one pool of workers (evaluate.sh)
    scripts/campaign.py pilot      # seeds 100-102: the main arms to 300 inputs, at most 600 s
    scripts/campaign.py ceilings   # CEILINGS.json and BUDGETS.json from the pilot
    scripts/campaign.py p1         # one run per subject, seed and arm, seeds 0-29 (the
                                   #   ablations on seeds 0-29), which writes three views:
                                   #   p1 (same inputs), p2 (same time) and long (10 minutes)

The benchmark is the large specifications of harness/subjects.py. Every stage runs the main
arms of harness/arms.py: Tablao, Tablao without turns (`tablao-noturns`), Tablao without a
partition (`tablao-nopartition`) and Fandango.
Budgets and ceilings start when an arm's setup ends (harness.generation.collect).

Each arm runs once per subject and seed, and every RQ reads views of that run's stored inputs.
A main arm of a P1 unit generates until it has 300 valid inputs and the subject's budget T has
passed (or until the ceiling); on the seeds of the long view (0-29) it generates for 600 s. The
unit writes, from that one run, the p1 record (its first 300 valid inputs within the subject's
ceiling, unit.py's inputs view), the p2 record (its outputs within T) and, on seeds 0-29, the
long record (its outputs within 600 s). p2 and long have no units of their own. T is the
subject's budget from the pilot: the time the slowest main arm needs for 300 valid inputs (its
median), so that p2 gives every arm the time p1's suite costs the slowest. The ablations run
the inputs protocol only, to 300 valid inputs: their table reads the classes within the first k
(at most 92).

Each (stage, subject, seed) unit is one run of scripts/unit.py and writes
`<out>/<stage>/<subject>/seed_<n>.json` (and its views' records); a unit whose records exist
for the arms it plans is skipped, so an interrupted campaign continues when it is run again.
The first run writes `<out>/STAMP.json`, the digest of the evaluation's code (CODE), and a run
whose code differs, or that finds records without a stamp, stops: a campaign resumes only
records of its own code. A unit that fails is rerun once; if it fails again a failure record
takes its place (the unit's header with `unit_error` and no arm entries), and every arm
delivered nothing there.

`all` runs the units of every stage in one pool: the pilot first, and a subject's P1 units as
soon as its pilot units are done, since they need its ceiling and budget. Among the units
ready, the longest run first. `--subjects` selects subjects of the benchmark. `--quick` runs
an exploratory reduced campaign: three subjects, seeds 0-2, the same views at
smaller budgets and a fixed ceiling instead of the pilot. `--smoke` runs the smoke test of
`evaluate.sh smoke`: every subject on seeds 0-1, the same views at small budgets without a pilot,
and the ablations on two subjects, to check in minutes that every stage runs and writes its
records.
"""
from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import math
import signal
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, as_completed, wait
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from harness import formats  # noqa: E402
from harness.arms import MAIN_ARMS as MAIN, TABLAO_ABLATIONS  # noqa: E402
from harness.subjects import BENCHMARK  # noqa: E402

# Sensitivity checks supporting the paper; other component switches remain available
# through unit.py --arms for additional experiments.
ABLATIONS = ("tablao-noart", "tablao-budget16", "tablao-budget64")
# Ceilings: min(CAP, max(FLOOR, FACTOR x the slowest arm's median pilot time to the target)),
# a time after setup, as the ceiling is.
FLOOR, FACTOR, CAP = 120.0, 2.0, 600.0
# Exit statuses of unit.py that are not a failed unit: its refusal of the arguments (nothing
# ran) and a stop by interrupt or termination (the stage is resumed by running it again).
NOT_FAILED = (2, -signal.SIGINT, -signal.SIGTERM)
QUICK_SUBJECTS = ("png_large", "tar_large", "cbor_large")
# The evaluation's code, whose digest STAMP.json holds: (folder, pattern), recursively.
CODE = (("../fandango/src/fandango", "*.py"), ("harness", "*.py"), ("scripts", "*.py"),
        ("specs", "*.fan"), ("peach", "*.py"), ("peach/pits", "*.xml"))
CODE_FILES = ("evaluate.sh", "Dockerfile")


@dataclass(frozen=True)
class Stage:
    seeds: tuple[int, ...]
    protocol: str
    arms: tuple[str, ...]
    target: int = 300
    ceiling: float | None = None  # None: from CEILINGS.json (the inputs protocol only)
    budget: float | None = None  # the time protocol; None: from BUDGETS.json
    prefixes: str | None = None
    ablation_seeds: tuple[int, ...] = ()  # seeds on which the ablations run too
    # The valid inputs an ablation generates: its table reads the classes within k (at most
    # 92) of the first inputs.
    short_target: int = 300
    # The subjects whose units run the ablations on the ablation seeds (None: every subject).
    ablation_subjects: tuple[str, ...] | None = None
    # The time-protocol stages whose records this stage's runs also write, on those stages'
    # seeds and arms: the same-time view (the subject's budget T) and the long view (a fixed
    # budget, at least the ceiling). They have no units of their own.
    time_view: str | None = None
    long_view: str | None = None


STAGES = {
    "pilot": Stage(tuple(range(100, 103)), "inputs", MAIN, ceiling=CAP),
    "p1": Stage(tuple(range(30)), "inputs", MAIN, ablation_seeds=tuple(range(30)),
                time_view="p2", long_view="long"),
    "p2": Stage(tuple(range(30)), "time", MAIN),
    "long": Stage(tuple(range(30)), "time", MAIN, budget=CAP,
                  prefixes="30,120,480,1000,5000,20000"),
}
QUICK = {
    "p1": Stage(tuple(range(3)), "inputs", MAIN, ceiling=60.0, ablation_seeds=(0,),
                time_view="p2", long_view="long"),
    "p2": Stage(tuple(range(3)), "time", MAIN, budget=20.0),
    "long": Stage(tuple(range(2)), "time", MAIN, budget=60.0, prefixes="30,120,480,1000,5000"),
}
# Two smoke seeds exercise cross-seed code/class prediction as well as generation and replay.
# Every view has small budgets; the ablations run on seed 0 only, on
# the two subjects whose inference takes the least time, to their first 20 inputs.
SMOKE = {
    "p1": Stage((0, 1), "inputs", MAIN, ceiling=10.0, ablation_seeds=(0,),
                ablation_subjects=("json_large", "wave_large"), short_target=20,
                time_view="p2", long_view="long"),
    "p2": Stage((0, 1), "time", MAIN, budget=5.0),
    "long": Stage((0, 1), "time", MAIN, budget=20.0, prefixes="30,120"),
}


@dataclass(frozen=True, order=True)
class Unit:
    stage: str
    subject: str
    seed: int

    def path(self, out: Path) -> Path:
        return out / self.stage / self.subject / f"seed_{self.seed}.json"

    def views(self, stages: dict[str, Stage]) -> dict[str, Unit]:
        """The units of the time-protocol stages that this unit's runs also write, by kind
        ("time", "long"): those whose seeds include this unit's."""
        stage = stages[self.stage]
        return {kind: Unit(name, self.subject, self.seed)
                for kind, name in (("time", stage.time_view), ("long", stage.long_view))
                if name is not None and self.seed in stages[name].seeds}

    def done(self, out: Path, stages: dict[str, Stage]) -> bool:
        """Whether the unit's record exists, and those of its views, each for the arms the unit
        plans there (a record of other arms, or one cut short, is run again)."""
        return all(_holds(unit.path(out), arms_for(unit.subject, stages[unit.stage], unit.seed))
                   for unit in (self, *self.views(stages).values()))


def _holds(path: Path, arms: tuple[str, ...]) -> bool:
    """Whether a record exists at `path` for `arms` (unit.py rotates their order by the seed)."""
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    return (isinstance(record, dict) and not record.get("unit_error")
            and sorted(record.get("arm_order", ())) == sorted(arms)
            and all(arm in record for arm in arms)
            and path.with_suffix(".suites.json.gz").is_file())


def code_digests(root: Path = ROOT) -> dict[str, str]:
    """The SHA-256 of each file of the evaluation's code, by its path under `root`."""
    paths = [path for folder, pattern in CODE for path in (root / folder).rglob(pattern)
             if not any(part == "__pycache__" or (part.startswith(".") and part != "..")
                        for part in path.relative_to(root).parts)]
    paths += [root / name for name in CODE_FILES if (root / name).exists()]
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(paths)}


# The exit status of a campaign that refuses an output directory of other code, which
# evaluate.sh stops at (any other failure lets the later stages run on what was written).
REFUSED = 3


def _refuse(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(REFUSED)


def check_stamp(out: Path, root: Path = ROOT, *, profile: str = "full") -> None:
    """Write `<out>/STAMP.json` on a campaign's first run, and stop if `out` holds records of
    other code: a stamp with another digest, or records without a stamp."""
    files = code_digests(root)
    digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    path = out / "STAMP.json"
    advice = "move it aside or pass another --out (evaluate.sh: OUT=<folder>)"
    if path.exists():
        stamp = json.loads(path.read_text())
        if stamp.get("profile", "full") != profile:
            _refuse(f"{out} uses profile {stamp.get('profile', 'full')}, requested {profile}; {advice}")
        if stamp.get("digest") == digest:
            return
        theirs = stamp.get("files", {})
        changed = sorted(name for name in files.keys() | theirs.keys()
                         if files.get(name) != theirs.get(name))
        _refuse(f"{out} holds records of other code, changed since its STAMP.json in "
                 f"{', '.join(changed[:5])}{', ...' if len(changed) > 5 else ''} "
                 f"({len(changed)} of the files); {advice}")
    if any(out.glob("*/*/seed_*.json")):
        _refuse(f"{out} holds records but no STAMP.json, so the code that wrote them is "
                 f"unknown; {advice}")
    out.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"digest": digest, "files": files, "profile": profile}, indent=2, sort_keys=True)
                    + "\n")


def viewed(stages: dict[str, Stage]) -> set[str]:
    """The stages whose records other stages' runs write."""
    return {name for stage in stages.values() for name in (stage.time_view, stage.long_view)
            if name}


def needs_ceiling(stage: Stage) -> bool:
    """Whether a stage's ceiling comes from the pilot: a time budget needs none."""
    return stage.protocol == "inputs" and stage.ceiling is None


def ceiling_for(stage: Stage, subject: str, ceiling_of: dict[str, float]) -> float:
    if not needs_ceiling(stage):
        return stage.ceiling if stage.ceiling is not None else CAP
    return ceiling_of[subject]


def time_stage(name: str, stages: dict[str, Stage]) -> Stage | None:
    """The time-protocol stage of a stage's runs: its own, or its same-time view."""
    stage = stages[name]
    if stage.time_view is not None:
        return stages[stage.time_view]
    return stage if stage.protocol == "time" else None


def needs_pilot(name: str, stages: dict[str, Stage]) -> bool:
    """Whether a stage's units wait for their subject's pilot: for a ceiling or a budget."""
    timed = time_stage(name, stages)
    return needs_ceiling(stages[name]) or (timed is not None and timed.budget is None)


def budget_for(name: str, stages: dict[str, Stage], subject: str,
               budget_of: dict[str, float]) -> float | None:
    """The time budget of a stage's runs (its same-time view's), None for runs without one."""
    timed = time_stage(name, stages)
    if timed is None:
        return None
    return timed.budget if timed.budget is not None else budget_of[subject]


def long_budget_for(unit: Unit, stages: dict[str, Stage]) -> float | None:
    """The budget of a unit's long view, None if the unit writes none."""
    view = unit.views(stages).get("long")
    return stages[view.stage].budget if view is not None else None


def arms_for(name: str, stage: Stage, seed: int) -> tuple[str, ...]:
    """The arms of one unit: the stage's, and the ablations on its ablation seeds and
    subjects."""
    if seed in stage.ablation_seeds and (stage.ablation_subjects is None
                                         or name in stage.ablation_subjects):
        return (*stage.arms, *ABLATIONS)
    return stage.arms


def slowest_from(directory: Path) -> float | None:
    """The slowest arm's median time to the target after its setup (`collection_seconds`) in
    one subject's pilot records. Arms that never reach the target in a pilot seed do not count;
    None if no arm reaches it."""
    records = [json.loads(path.read_text()) for path in directory.glob("seed_*.json")]
    records = [r for r in records if "unit_error" not in r]
    medians = []
    for arm in {arm for r in records for arm in r["arm_order"]}:
        times = [r[arm]["collection_seconds"] for r in records
                 if arm in r and r[arm]["attained"] >= r["target"]]
        if times:
            medians.append(statistics.median(times))
    return max(medians, default=None)


def ceiling_from(directory: Path) -> float:
    """One subject's ceiling: FACTOR x the slowest arm's median pilot time to the target,
    within FLOOR and CAP."""
    return round(min(CAP, max(FLOOR, FACTOR * (slowest_from(directory) or 0))), 1)


def budget_from(directory: Path) -> float:
    """One subject's P2 budget: the slowest arm's median pilot time to the target, rounded up to
    a tenth of a second; the ceiling if no arm reaches the target."""
    slowest = slowest_from(directory)
    if slowest is None:
        return ceiling_from(directory)
    # Within the ceiling: a run's last output may arrive just after it.
    return min(ceiling_from(directory), max(0.1, math.ceil(round(slowest * 10, 6)) / 10))


def ceilings(pilot: Path) -> tuple[dict[str, float], dict[str, float]]:
    """Per subject: the ceiling and the P2 budget from the pilot's times to the target."""
    directories = sorted(p for p in pilot.iterdir() if p.is_dir())
    return ({d.name: ceiling_from(d) for d in directories},
            {d.name: budget_from(d) for d in directories})


def _failure(done: subprocess.CompletedProcess) -> str:
    """The last line a failed unit printed, as a rule its exception."""
    lines = done.stderr.strip().splitlines() or done.stdout.strip().splitlines()
    return lines[-1] if lines else f"exit status {done.returncode}"


def run_unit(unit: Unit, stages: dict[str, Stage], out: Path, ceiling: float,
             budget: float | None) -> tuple[int, str]:
    """Run one unit, rerun it once if it fails, and write a failure record if the rerun fails
    too; returns unit.py's exit status and the last line it printed."""
    stage = stages[unit.stage]
    views = unit.views(stages)
    command = [sys.executable, str(ROOT / "scripts/unit.py"), "--format", unit.subject,
               "--seed", str(unit.seed),
               "--protocol", stage.protocol if not views else "both",
               "--arms", ",".join(arms_for(unit.subject, stage, unit.seed)),
               "--target", str(stage.target), "--ceiling", str(ceiling),
               *(["--budget", str(budget)] if budget is not None else []),
               *(["--short-arms", ",".join(ABLATIONS), "--short-target", str(stage.short_target)]
                 if unit.seed in stage.ablation_seeds else []),
               "--output", str(unit.path(out)),
               *(["--prefixes", stage.prefixes] if stage.prefixes else [])]
    for kind, view in views.items():
        view_stage = stages[view.stage]
        command += [f"--{kind}-output", str(view.path(out)),
                    f"--{kind}-arms", ",".join(arms_for(unit.subject, view_stage, unit.seed)),
                    *([f"--{kind}-prefixes", view_stage.prefixes] if view_stage.prefixes
                      else [])]
        if kind == "long":
            command += ["--long-budget", str(view_stage.budget)]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    note = ""
    if done.returncode not in (0, *NOT_FAILED):
        rerun = [*command, f"--first-unit-error={_failure(done)}"]
        done = subprocess.run(rerun, cwd=ROOT, capture_output=True, text=True)
        note = " (rerun)"
        if done.returncode not in (0, *NOT_FAILED):
            written = subprocess.run([*rerun, f"--unit-error={_failure(done)}"],
                                     cwd=ROOT, capture_output=True, text=True)
            note = (" (rerun; failure record written)" if written.returncode == 0 else
                    f" (rerun; no failure record: {_failure(written)})")
    tail = (done.stdout.strip().splitlines() or done.stderr.strip().splitlines() or [""])[-1]
    return done.returncode, tail + note


def _report(unit: Unit, code: int, tail: str) -> None:
    print(f"  [{'ok' if code == 0 else f'FAIL {code}'}] {unit.stage} {unit.subject} seed "
          f"{unit.seed}: {tail}", flush=True)


def run_stage(name: str, stages: dict[str, Stage], names: list[str], out: Path, workers: int,
              ceiling_of: dict[str, float], budget_of: dict[str, float]) -> int:
    """Run every missing unit of one stage; returns the number of units that failed."""
    stage = stages[name]
    units = [Unit(name, subject, seed) for subject in names for seed in stage.seeds]
    missing = [unit for unit in units if not unit.done(out, stages)]
    print(f"{name}: {len(missing)} of {len(units)} units to run under {out / name}", flush=True)
    failures = 0
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(run_unit, unit, stages, out,
                               ceiling_for(stage, unit.subject, ceiling_of),
                               budget_for(name, stages, unit.subject, budget_of)): unit
                   for unit in missing}
        for future in as_completed(futures):
            code, tail = future.result()
            failures += code != 0
            _report(futures[future], code, tail)
    return failures


def stages_for(quick: bool, smoke: bool = False) -> dict[str, Stage]:
    """The stages of the full campaign, the quick one or the smoke test."""
    return SMOKE if smoke else QUICK if quick else STAGES


def run_all(names: list[str], out: Path, workers: int, quick: bool, smoke: bool = False) -> int:
    """Run every missing unit of every stage in one pool; returns the number that failed."""
    stages = stages_for(quick, smoke)
    path, budgets = out / "CEILINGS.json", out / "BUDGETS.json"
    ceiling_of: dict[str, float] = json.loads(path.read_text()) if path.exists() else {}
    budget_of: dict[str, float] = json.loads(budgets.read_text()) if budgets.exists() else {}
    # Units that need their subject's ceiling or budget.
    waiting: dict[str, list[Unit]] = defaultdict(list)
    pilot_left: Counter = Counter()
    ready: list[tuple[int, float, Unit]] = []

    def ceiling(unit: Unit) -> float:
        return ceiling_for(stages[unit.stage], unit.subject, ceiling_of)

    def budget(unit: Unit) -> float | None:
        return budget_for(unit.stage, stages, unit.subject, budget_of)

    def make_ready(unit: Unit) -> None:
        stage = stages[unit.stage]
        limit = budget(unit) if stage.protocol == "time" else ceiling(unit)
        # The pilot first; then the longest units (a unit's arms run one after the other, the
        # main arms of a unit with a long view for its budget).
        main_limit = max(limit, long_budget_for(unit, stages) or 0.0)
        others = len(arms_for(unit.subject, stage, unit.seed)) - len(stage.arms)
        work = len(stage.arms) * main_limit + others * limit
        heapq.heappush(ready, (0 if unit.stage == "pilot" else 1, -work, unit))

    def release(subject: str) -> None:
        ceiling_of[subject] = ceiling_from(out / "pilot" / subject)
        budget_of[subject] = budget_from(out / "pilot" / subject)
        path.write_text(json.dumps(ceiling_of, indent=2, sort_keys=True) + "\n")
        budgets.write_text(json.dumps(budget_of, indent=2, sort_keys=True) + "\n")
        for unit in waiting.pop(subject, []):
            make_ready(unit)

    planned: Counter = Counter()
    for name, stage in stages.items():
        if name in viewed(stages):
            continue  # written by another stage's runs
        for subject in names:
            formats.load(subject)  # an unknown subject fails here, before any unit runs
            for seed in stage.seeds:
                unit = Unit(name, subject, seed)
                if unit.done(out, stages):
                    continue
                planned[name] += 1
                if name == "pilot":
                    pilot_left[subject] += 1
                if needs_pilot(name, stages):
                    waiting[subject].append(unit)
                else:
                    make_ready(unit)
    for subject in list(waiting):
        if pilot_left[subject] == 0:
            release(subject)
    print(f"units to run under {out}: "
          + ", ".join(f"{name} {planned[name]}" for name in stages if name not in viewed(stages))
          + "".join(f" ({name} from {other})" for other, stage in stages.items()
                    for name in (stage.time_view, stage.long_view) if name), flush=True)

    failures: Counter = Counter()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        running: dict = {}
        while ready or running:
            while ready and len(running) < workers:
                unit = heapq.heappop(ready)[2]
                running[pool.submit(run_unit, unit, stages, out, ceiling(unit),
                                    budget(unit))] = unit
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in finished:
                unit = running.pop(future)
                code, tail = future.result()
                failures[unit.stage] += code != 0
                _report(unit, code, tail)
                if unit.stage == "pilot":
                    pilot_left[unit.subject] -= 1
                    if pilot_left[unit.subject] == 0 and unit.subject in waiting:
                        release(unit.subject)
    for unit in (unit for units in waiting.values() for unit in units):
        # Only a subject without pilot units can leave units waiting for its ceiling.
        failures[unit.stage] += 1
        _report(unit, 1, "not run: no pilot records for its ceiling")
    for name in stages:
        if name not in viewed(stages):
            print(f"{name}: done, {failures[name]} failed", flush=True)
    return sum(failures.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("stage", choices=("all", *STAGES, "ceilings"))
    parser.add_argument("--subjects",
                        help="comma-separated subjects of the benchmark (default: all, or "
                             f"{','.join(QUICK_SUBJECTS)} with --quick)")
    parser.add_argument("--out", type=Path, default=ROOT / "results/full")
    parser.add_argument("--workers", type=int, default=9)
    scale = parser.add_mutually_exclusive_group()
    scale.add_argument("--quick", action="store_true")
    scale.add_argument("--smoke", action="store_true")
    args = parser.parse_args()

    if args.stage == "ceilings":
        check_stamp(args.out)
        for name, result in zip(("CEILINGS.json", "BUDGETS.json"), ceilings(args.out / "pilot")):
            (args.out / name).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
            print(f"wrote {args.out / name} ({len(result)} subjects)")
        return
    names = ([s.strip() for s in args.subjects.split(",") if s.strip()] if args.subjects
             else list(QUICK_SUBJECTS if args.quick else BENCHMARK))
    unknown = [name for name in names if name not in BENCHMARK]
    if unknown:
        parser.error(f"not in the benchmark: {unknown}")
    check_stamp(args.out, profile="smoke" if args.smoke else "quick" if args.quick else "full")
    if args.stage == "all":
        sys.exit(1 if run_all(names, args.out, args.workers, args.quick, args.smoke) else 0)
    stages = stages_for(args.quick, args.smoke)
    stage = stages.get(args.stage)
    if stage is None:
        parser.error(f"--{'smoke' if args.smoke else 'quick'} has no {args.stage} stage "
                     "(it uses fixed ceilings)")
    if args.stage in viewed(stages):
        writer = next(name for name, other in stages.items()
                      if args.stage in (other.time_view, other.long_view))
        parser.error(f"{args.stage} has no units of its own: run {writer}, whose runs write it")
    ceiling_of: dict[str, float] = {}
    budget_of: dict[str, float] = {}
    if needs_pilot(args.stage, stages):
        limits = []
        for file in ("CEILINGS.json", "BUDGETS.json"):
            path = args.out / file
            if not path.exists():
                sys.exit(f"{path} missing: run the pilot and `campaign.py ceilings` first")
            limits.append(json.loads(path.read_text()))
            missing = [n for n in names if n not in limits[-1]]
            if missing:
                sys.exit(f"no entry for {missing} in {path}")
        ceiling_of, budget_of = limits
    for name in names:
        formats.load(name)  # an unknown subject fails here, before any unit runs
    failures = run_stage(args.stage, stages, names, args.out, args.workers, ceiling_of,
                         budget_of)
    print(f"{args.stage}: done, {failures} failed", flush=True)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
