"""The campaign (scripts/campaign.py) and its units (scripts/unit.py): stages, arms, ceilings
and the failure records."""

from __future__ import annotations

import gzip
import importlib.util
import json
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # a dataclass resolves its module by name
    spec.loader.exec_module(module)
    return module


campaign = _script("campaign")


def test_ceilings_are_twice_the_slowest_median_time_to_the_target_within_bounds(tmp_path):
    folder = tmp_path / "pilot" / "tar_large"
    folder.mkdir(parents=True)
    for seed, (fast, slow) in enumerate(((100.0, 260.0), (110.0, 280.0), (90.0, 300.0))):
        # (attained, setup, time to the target after setup); Tablao's setup is long.
        arms = {"tablao": (1000, 200.0, fast), "fandango": (120, 1.0, 600.0),
                "tablao-noturns": (1000, 1.0, slow)}
        record = {"target": 1000, "seed": seed, "arm_order": list(arms), **{
            arm: {"attained": attained, "setup_seconds": setup, "collection_seconds": seconds}
            for arm, (attained, setup, seconds) in arms.items()}}
        (folder / f"seed_{seed}.json").write_text(json.dumps(record))
    # Fandango never reaches the target and does not drive the ceiling, and setup does not
    # count (with it, Tablao's median of 300 s would give 600): 2 x 280 = 560. P2's budget is
    # the slowest median itself.
    assert campaign.ceilings(tmp_path / "pilot") == ({"tar_large": 560.0}, {"tar_large": 280.0})
    for seed in range(3):
        record = json.loads((folder / f"seed_{seed}.json").read_text())
        record["tablao-noturns"]["collection_seconds"] = 20.0
        record["tablao"]["collection_seconds"] = 10.0
        (folder / f"seed_{seed}.json").write_text(json.dumps(record))
    # The ceiling has a floor; the budget has none and is rounded up to a tenth of a second.
    assert campaign.ceilings(tmp_path / "pilot") == ({"tar_large": campaign.FLOOR},
                                                     {"tar_large": 20.0})
    for seed in range(3):
        record = json.loads((folder / f"seed_{seed}.json").read_text())
        record["tablao-noturns"]["collection_seconds"] = 0.42 + seed * 0.01
        (folder / f"seed_{seed}.json").write_text(json.dumps(record))
    assert campaign.ceilings(tmp_path / "pilot")[1] == {"tar_large": 10.0}  # Tablao's 10 s
    for seed in range(3):
        record = json.loads((folder / f"seed_{seed}.json").read_text())
        for arm in ("tablao", "tablao-noturns"):
            record[arm]["collection_seconds"] = 0.42 + seed * 0.01
        (folder / f"seed_{seed}.json").write_text(json.dumps(record))
    assert campaign.ceilings(tmp_path / "pilot")[1] == {"tar_large": 0.5}
    # With no arm at the target, the budget is the ceiling.
    for seed in range(3):
        record = json.loads((folder / f"seed_{seed}.json").read_text())
        for arm in ("tablao", "tablao-noturns"):
            record[arm]["attained"] = 10
        (folder / f"seed_{seed}.json").write_text(json.dumps(record))
    assert campaign.ceilings(tmp_path / "pilot") == ({"tar_large": campaign.FLOOR},
                                                     {"tar_large": campaign.FLOOR})


def test_stages_run_the_planned_arms_on_the_planned_subjects():
    p1, p2, long_ = campaign.STAGES["p1"], campaign.STAGES["p2"], campaign.STAGES["long"]
    pilot = campaign.STAGES["pilot"]
    assert campaign.MAIN == ("tablao", "tablao-noturns", "tablao-nopartition", "fandango")
    # The ablations are the other arms of harness/arms.py, not the main arms among them.
    assert set(campaign.ABLATIONS) == {"tablao-noart", "tablao-budget16", "tablao-budget64"}
    assert set(campaign.STAGES) == {"pilot", "p1", "p2", "long"}
    assert len(campaign.BENCHMARK) == 8 and all(n.endswith("_large") for n in campaign.BENCHMARK)
    assert p2.arms == long_.arms == campaign.MAIN and p2.budget is None
    # P2's budget is the subject's, from the pilot; the long view's is fixed.
    budgets = {"png_large": 37.5}
    assert campaign.budget_for("p1", campaign.STAGES, "png_large", budgets) == 37.5
    assert campaign.budget_for("pilot", campaign.STAGES, "png_large", budgets) is None
    assert campaign.needs_pilot("p1", campaign.STAGES)
    assert not campaign.needs_pilot("p1", campaign.QUICK)
    assert p1.arms == campaign.MAIN and p1.target == 300 and p1.ablation_seeds == tuple(range(30))
    # P1's runs write P2 on every seed and the long view on every seed; neither has units.
    assert p1.time_view == "p2" and p1.long_view == "long" and p2.seeds == p1.seeds
    assert long_.seeds == tuple(range(30)) and long_.budget == 600.0
    assert campaign.viewed(campaign.STAGES) == campaign.viewed(campaign.QUICK) == {"p2", "long"}
    assert campaign.Unit("p1", "png_large", 3).views(campaign.STAGES) == {
        "time": campaign.Unit("p2", "png_large", 3), "long": campaign.Unit("long", "png_large", 3)}
    assert campaign.Unit("p1", "png_large", 12).views(campaign.STAGES) == {
        "time": campaign.Unit("p2", "png_large", 12), "long": campaign.Unit("long", "png_large", 12)}
    assert campaign.Unit("pilot", "png_large", 100).views(campaign.STAGES) == {}
    assert campaign.long_budget_for(campaign.Unit("p1", "png_large", 3), campaign.STAGES) == 600.0
    assert campaign.long_budget_for(campaign.Unit("p1", "png_large", 5), campaign.STAGES) == 600.0
    # The ablations run on the ablation seeds, every arm that harness/arms.py lists.
    assert set(campaign.arms_for("png_large", p1, 9)) == {
        *campaign.MAIN, *campaign.ABLATIONS}
    assert campaign.arms_for("png_large", p1, 29) == (*campaign.MAIN, *campaign.ABLATIONS)
    assert campaign.arms_for("png_large", pilot, 100) == campaign.MAIN
    # The quick campaign has the same views at smaller budgets.
    quick = campaign.QUICK
    assert quick["long"].budget >= quick["p1"].ceiling >= quick["p2"].budget


def _write(unit, stages, out, record):
    """A unit's record, and those of its views, each with the unit's arms there."""
    for written in (unit, *unit.views(stages).values()):
        arms = campaign.arms_for(written.subject, stages[written.stage], written.seed)
        written.path(out).parent.mkdir(parents=True, exist_ok=True)
        written.path(out).write_text(json.dumps({**{arm: {} for arm in arms},
                                                **record, "arm_order": list(arms)}))
        with gzip.open(written.path(out).with_suffix(".suites.json.gz"), "wt") as stream:
            json.dump({arm: [] for arm in arms}, stream)


def test_all_runs_a_subjects_later_units_once_its_pilot_is_done(tmp_path, monkeypatch):
    order, budgets = [], []

    def run_unit(unit, stages, out, ceiling, budget):
        order.append((unit.stage, unit.subject, unit.seed, ceiling))
        budgets.append((unit.stage, budget))
        stage = stages[unit.stage]
        arms = campaign.arms_for(unit.subject, stage, unit.seed)
        record = {"target": stage.target, "seed": unit.seed,
                  **{arm: {"attained": stage.target, "collection_seconds": 80.0}
                     for arm in arms}}
        _write(unit, stages, out, record)
        return 0, "ok"

    monkeypatch.setattr(campaign, "run_unit", run_unit)
    names = ["json_large", "xml_large"]
    assert campaign.run_all(names, tmp_path, 2, False) == 0
    position = {(stage, subject, seed): i for i, (stage, subject, seed, _) in enumerate(order)}
    for subject in names:
        last_pilot = max(position[("pilot", subject, seed)] for seed in range(100, 103))
        assert all(position[("p1", subject, seed)] > last_pilot for seed in range(30))
    # Every P1 unit runs with its subject's ceiling: 2 x 80 s, the pilot's median.
    assert {ceiling for stage, _, _, ceiling in order if stage == "p1"} == {160.0}
    assert json.loads((tmp_path / "CEILINGS.json").read_text()) == {
        "json_large": 160.0, "xml_large": 160.0}
    # P2's budget, from the same pilot: 80 s, the pilot's median.
    assert json.loads((tmp_path / "BUDGETS.json").read_text()) == {
        "json_large": 80.0, "xml_large": 80.0}
    assert {budget for stage, budget in budgets if stage == "p1"} == {80.0}
    assert {budget for stage, budget in budgets if stage == "pilot"} == {None}
    counts = {stage: sum(entry[0] == stage for entry in order)
              for stage in ("pilot", "p1", "p2", "long")}
    assert counts == {"pilot": 6, "p1": 60, "p2": 0, "long": 0}
    assert len(list((tmp_path / "p2").glob("*/seed_*.json"))) == 60
    assert len(list((tmp_path / "long").glob("*/seed_*.json"))) == 60
    # A second run finds every record and runs nothing.
    order.clear()
    assert campaign.run_all(names, tmp_path, 2, False) == 0 and order == []
    # A P1 unit whose long record is missing is not done.
    (tmp_path / "long" / "json_large" / "seed_4.json").unlink()
    assert campaign.run_all(names, tmp_path, 2, False) == 0
    assert [entry[:3] for entry in order] == [("p1", "json_large", 4)]


def test_a_record_of_other_arms_is_run_again(tmp_path):
    stages = campaign.STAGES
    unit = campaign.Unit("p1", "png_large", 3)
    _write(unit, stages, tmp_path, {})
    assert unit.done(tmp_path, stages)
    # A record of yesterday's arms (an ablation since removed), or with its arms rotated.
    planned = list(campaign.arms_for("png_large", stages["p1"], 3))
    unit.path(tmp_path).write_text(json.dumps({"arm_order": [*planned, "tablao-budget8"]}))
    assert not unit.done(tmp_path, stages)
    unit.path(tmp_path).write_text(json.dumps({**{arm: {} for arm in planned},
                                             "arm_order": planned[1:] + planned[:1]}))
    assert unit.done(tmp_path, stages)
    # A long view of other arms, and a record cut short while it was written.
    long_ = unit.views(stages)["long"]
    long_.path(tmp_path).write_text(json.dumps({"arm_order": planned}))
    assert not unit.done(tmp_path, stages)
    _write(unit, stages, tmp_path, {})
    long_.path(tmp_path).write_text('{"arm_order": ["tab')
    assert not unit.done(tmp_path, stages)


def test_failure_records_and_missing_suites_are_not_completed_units(tmp_path):
    unit = campaign.Unit("p1", "png_large", 0)
    stages = campaign.STAGES
    _write(unit, stages, tmp_path, {"unit_error": "infrastructure failure"})
    assert not unit.done(tmp_path, stages)
    _write(unit, stages, tmp_path, {})
    unit.path(tmp_path).with_suffix(".suites.json.gz").unlink()
    assert not unit.done(tmp_path, stages)


def test_a_campaign_resumes_only_records_of_its_own_code(tmp_path, capsys):
    root, out = tmp_path / "code", tmp_path / "out"
    (root / "scripts" / "__pycache__").mkdir(parents=True)
    (root / "scripts" / "unit.py").write_text("one")
    (root / "scripts" / "__pycache__" / "stale.py").write_text("")
    (root / "specs").mkdir()
    (root / "specs" / "png_large.fan").write_text("<start> ::= 'x'")
    (root / "evaluate.sh").write_text("#!/bin/sh")
    campaign.check_stamp(out, root)
    stamp = json.loads((out / "STAMP.json").read_text())
    assert set(stamp["files"]) == {"scripts/unit.py", "specs/png_large.fan", "evaluate.sh"}
    (out / "p1" / "png_large").mkdir(parents=True)
    (out / "p1" / "png_large" / "seed_0.json").write_text("{}")
    campaign.check_stamp(out, root)  # the same code resumes
    (root / "specs" / "png_large.fan").write_text("<start> ::= 'y'")
    with pytest.raises(SystemExit) as stopped:
        campaign.check_stamp(out, root)
    assert stopped.value.code == campaign.REFUSED
    assert "changed since its STAMP.json in specs/png_large.fan" in capsys.readouterr().err
    # Records without a stamp, from code before stamps.
    (out / "STAMP.json").unlink()
    with pytest.raises(SystemExit) as stopped:
        campaign.check_stamp(out, root)
    assert stopped.value.code == campaign.REFUSED
    assert "no STAMP.json" in capsys.readouterr().err


def test_smoke_records_cannot_resume_as_a_full_campaign(tmp_path):
    root, out = tmp_path / "code", tmp_path / "out"
    root.mkdir()
    campaign.check_stamp(out, root, profile="smoke")
    campaign.check_stamp(out, root, profile="smoke")
    with pytest.raises(SystemExit) as stopped:
        campaign.check_stamp(out, root, profile="full")
    assert stopped.value.code == campaign.REFUSED


def test_the_quick_campaign_runs_every_view_without_a_pilot(tmp_path, monkeypatch):
    order = []

    def run_unit(unit, stages, out, ceiling, budget):
        order.append((unit.stage, ceiling, budget))
        _write(unit, stages, out, {})
        return 0, "ok"

    monkeypatch.setattr(campaign, "run_unit", run_unit)
    assert campaign.run_all(list(campaign.QUICK_SUBJECTS), tmp_path, 3, True) == 0
    assert {stage for stage, _, _ in order} == {"p1"} and len(order) == 9
    assert {(ceiling, budget) for _, ceiling, budget in order} == {(60.0, 20.0)}
    assert len(list((tmp_path / "p2").glob("*/seed_*.json"))) == 9
    assert len(list((tmp_path / "long").glob("*/seed_*.json"))) == 6


def test_the_smoke_test_runs_two_seeds_per_subject_without_a_pilot(tmp_path, monkeypatch):
    runs = []

    def run_unit(unit, stages, out, ceiling, budget):
        arms = campaign.arms_for(unit.subject, stages[unit.stage], unit.seed)
        runs.append((unit.subject, unit.stage, ceiling, budget, arms))
        _write(unit, stages, out, {})
        return 0, "ok"

    monkeypatch.setattr(campaign, "run_unit", run_unit)
    smoke = campaign.SMOKE
    assert smoke["long"].budget >= smoke["p1"].ceiling >= smoke["p2"].budget
    assert campaign.run_all(list(campaign.BENCHMARK), tmp_path, 3, False, smoke=True) == 0
    assert sorted(subject for subject, *_ in runs) == sorted(campaign.BENCHMARK * 2)
    assert {(stage, ceiling, budget) for _, stage, ceiling, budget, _ in runs} == {
        ("p1", 10.0, 5.0)}
    # The ablations run on two subjects only; every other unit runs the main arms.
    assert {subject for subject, *_, arms in runs if arms != campaign.MAIN} == {
        "json_large", "wave_large"}
    for view in ("p2", "long"):
        assert len(list((tmp_path / view).glob("*/seed_*.json"))) == len(campaign.BENCHMARK) * 2

def test_a_p1_unit_runs_the_combined_protocol(tmp_path, monkeypatch):
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, "ok", "")

    monkeypatch.setattr(campaign.subprocess, "run", run)
    for seed in (3, 7, 12):
        campaign.run_unit(campaign.Unit("p1", "png_large", seed), campaign.STAGES, tmp_path,
                          200.0, 37.5)
    campaign.run_unit(campaign.Unit("pilot", "png_large", 100), campaign.STAGES, tmp_path,
                      600.0, None)
    options = [dict(zip(command[2::2], command[3::2])) for command in commands]
    # Seed 3: the main arms run 600 s and give all three views; the ablations run to 300 inputs.
    assert options[0]["--protocol"] == "both" and options[0]["--budget"] == "37.5"
    assert options[0]["--time-arms"] == options[0]["--long-arms"] == ",".join(campaign.MAIN)
    assert options[0]["--long-budget"] == "600.0"
    assert options[0]["--long-output"] == str(tmp_path / "long/png_large/seed_3.json")
    assert options[0]["--time-output"] == str(tmp_path / "p2/png_large/seed_3.json")
    assert "tablao-noart" in options[0]["--arms"].split(",")
    # Every seed runs the same protocol and sensitivity checks.
    for option in options[:3]:
        assert "--long-output" in option
        assert set(option["--arms"].split(",")) == {*campaign.MAIN, *campaign.ABLATIONS}
        assert option["--time-arms"] == ",".join(campaign.MAIN)
    assert options[3]["--protocol"] == "inputs" and "--budget" not in options[3]


def test_views_have_no_units_of_their_own(tmp_path):
    for stage in ("p2", "long"):
        done = subprocess.run([sys.executable, "scripts/campaign.py", stage, "--out",
                               str(tmp_path)], cwd=ROOT, capture_output=True, text=True)
        assert done.returncode == 2 and "run p1" in done.stderr


def test_unknown_arms_are_refused(tmp_path):
    done = subprocess.run([sys.executable, "scripts/unit.py", "--format", "png", "--seed", "0",
                           "--arms", "tablao,nosuch", "--output", str(tmp_path / "x.json")],
                          cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 2 and "unknown arms ['nosuch']" in done.stderr


def test_a_unit_that_failed_twice_leaves_a_failure_record(tmp_path):
    if not (ROOT / "csubjects/png/png_harness").exists():
        pytest.skip("instrumented PNG harness not built (scripts/build_parsers.sh)")
    output = tmp_path / "png" / "seed_3.json"
    subprocess.run([sys.executable, "scripts/unit.py", "--format", "png", "--seed", "3",
                    "--arms", "tablao,fandango", "--output", str(output),
                    "--first-unit-error=RuntimeError: one", "--unit-error=RuntimeError: two"],
                   cwd=ROOT, check=True, capture_output=True)
    record = json.loads(output.read_text())
    assert record["unit_error"] == "RuntimeError: two" and record["attempts"] == 2
    assert record["arm_order"] == ["fandango", "tablao"]  # rotated by the seed
    assert "tablao" not in record and "fandango" not in record
    with gzip.open(output.with_suffix(".suites.json.gz"), "rt") as stream:
        assert json.load(stream) == {}


def test_a_unit_records_every_arm_with_coverage_at_its_prefixes(tmp_path):
    if not (ROOT / "csubjects/png/png_harness").exists():
        pytest.skip("instrumented PNG harness not built (scripts/build_parsers.sh)")
    output = tmp_path / "png" / "seed_0.json"
    subprocess.run([sys.executable, "scripts/unit.py", "--format", "png", "--seed", "0",
                    "--target", "12", "--ceiling", "60", "--prefixes", "5,10",
                    "--arms", "tablao,tablao-noturns", "--output", str(output)],
                   cwd=ROOT, check=True, capture_output=True)
    record = json.loads(output.read_text())
    for arm in ("tablao", "tablao-noturns"):
        entry = record[arm]
        assert entry["attained"] == 12 and set(entry["coverage_at"]) == {"5", "10", "12"}
        assert entry["branches"] == entry["coverage_at"]["12"]["branches"] > 0
        assert sum(entry["class_counts"].values()) == 12
        arrivals = entry["arrival_seconds"]
        assert len(arrivals) == 12 and arrivals == sorted(arrivals)
        # Arrivals count from the end of setup, on the clock of `collection_seconds`.
        assert arrivals[-1] <= entry["collection_seconds"] + 1e-4  # arrivals are rounded
    assert record["tablao"]["generator_classes"] == 5
    with gzip.open(output.with_suffix(".suites.json.gz"), "rt") as stream:
        assert {arm: len(s) for arm, s in json.load(stream).items()} == {
            "tablao": 12, "tablao-noturns": 12}




def test_one_run_writes_the_inputs_the_time_and_the_long_record(tmp_path):
    if not (ROOT / "csubjects/png/png_harness").exists():
        pytest.skip("instrumented PNG harness not built (scripts/build_parsers.sh)")
    output, time_output = tmp_path / "p1" / "seed_0.json", tmp_path / "p2" / "seed_0.json"
    long_output = tmp_path / "long" / "seed_0.json"
    subprocess.run([sys.executable, "scripts/unit.py", "--format", "png", "--seed", "0",
                    "--protocol", "both", "--target", "12", "--ceiling", "6", "--budget", "4",
                    "--long-budget", "8", "--prefixes", "5,10", "--time-prefixes", "10,30",
                    "--arms", "tablao,tablao-noturns", "--time-arms", "tablao",
                    "--output", str(output), "--time-output", str(time_output),
                    "--long-output", str(long_output)],
                   cwd=ROOT, check=True, capture_output=True)
    inputs, timed = json.loads(output.read_text()), json.loads(time_output.read_text())
    long_ = json.loads(long_output.read_text())
    assert inputs["protocol"] == "inputs" and timed["protocol"] == long_["protocol"] == "time"
    assert inputs["shared_run"] and timed["shared_run"] and long_["shared_run"]
    assert timed["arm_order"] == long_["arm_order"] == ["tablao"]
    assert timed["budget_seconds"] == 4 and long_["budget_seconds"] == 8
    for arm in ("tablao", "tablao-noturns"):
        entry = inputs[arm]
        assert entry["attained"] == 12 and set(entry["coverage_at"]) == {"5", "10", "12"}
        assert entry["collection_seconds"] == pytest.approx(entry["arrival_seconds"][-1], abs=1e-3)
    entry, whole = timed["tablao"], long_["tablao"]
    # The time view holds the outputs of the first 4 s, the long view those of 8 s, and the
    # inputs view the first 12 of them.
    assert 12 < entry["attained"] < whole["attained"] and max(entry["arrival_seconds"]) <= 4.0
    assert entry["arrival_seconds"][:12] == inputs["tablao"]["arrival_seconds"]
    assert whole["arrival_seconds"][:entry["attained"]] == entry["arrival_seconds"]
    assert set(whole["class_first"]) >= set(inputs["tablao"]["class_first"])
    with gzip.open(output.with_suffix(".suites.json.gz"), "rt") as stream:
        first = json.load(stream)
    with gzip.open(long_output.with_suffix(".suites.json.gz"), "rt") as stream:
        assert json.load(stream)["tablao"][:12] == first["tablao"]


def _arm_view(tmp_path: Path, name: str, *options: str) -> dict:
    """One Tablao arm process on png with seed 0 and hash seed 0 (scripts/unit.py's worker)."""
    output = tmp_path / f"{name}.json"
    subprocess.run([sys.executable, "scripts/unit.py", "--format", "png", "--seed", "0",
                    "--arms", "tablao", "--arm-worker", "tablao", "--target", "12",
                    "--output", str(output), *options],
                   cwd=ROOT, check=True, capture_output=True,
                   env=dict(os.environ, PYTHONHASHSEED="0"))
    return json.loads(output.read_text())


def test_a_three_view_run_gives_the_inputs_of_a_plain_inputs_run(tmp_path):
    # Tablao repeats its outputs given the seed and the hash seed, so the inputs view of a run
    # that goes on for its long view is the suite of a run that stops at the target.
    plain = _arm_view(tmp_path, "plain", "--protocol", "inputs", "--ceiling", "60")
    views = _arm_view(tmp_path, "views", "--protocol", "both", "--ceiling", "3",
                      "--budget", "3", "--long-budget", "4")
    assert set(views) == {"inputs", "time", "long"} and len(plain["raws_hex"]) == 12
    # The 12 inputs take 0.2 s. A busy machine may reach the ceiling first; the view then
    # holds the first of them.
    inputs = views["inputs"]
    n = len(inputs["raws_hex"])
    assert n == 12 or 0 < n < 12 and inputs["metrics"]["collection_seconds"] >= 3
    assert inputs["raws_hex"] == plain["raws_hex"][:n]
    # The same first input of each class (arrival times are the clock's, not the run's).
    assert {label: first[0] for label, first in inputs["class_first"].items()} == {
        label: first[0] for label, first in plain["class_first"].items() if first[0] <= n}
    assert inputs["classes"] == plain["classes"] if n == 12 else sum(inputs["classes"].values()) == n
    # The long view goes on to its budget and holds the inputs view's inputs first.
    assert views["long"]["metrics"]["collection_seconds"] >= 4
    assert views["long"]["raws_hex"][:n] == plain["raws_hex"][:n]
    assert len(views["long"]["raws_hex"]) >= len(views["time"]["raws_hex"]) >= n


def _main(monkeypatch, tmp_path, outcomes: list) -> tuple[dict, int]:
    """unit.py's main on one arm with the arm process's outcomes given; returns the record
    written and the number of attempts."""
    unit = _script("unit")
    attempts, written = [], {}

    def attempt(command, env, timeout, output):
        attempts.append(command)
        return outcomes[len(attempts) - 1]

    def write(record, suites, spec, prefixes, keep, output):
        written.update(record)

    monkeypatch.setattr(unit, "_attempt", attempt)
    monkeypatch.setattr(unit, "_write", write)
    # The record's header without the parser binary's hash (the parser need not be built).
    monkeypatch.setattr(unit.formats, "load", lambda name: types.SimpleNamespace(
        parser="parser", fan=f"specs/{name}.fan", hashes=dict))
    monkeypatch.setattr(sys, "argv", ["unit.py", "--format", "png", "--seed", "0", "--arms",
                                      "tablao", "--output", str(tmp_path / "x.json")])
    unit.main()
    return written, len(attempts)


def test_an_arm_that_hit_its_timeout_is_not_rerun_and_a_crash_is(tmp_path, monkeypatch):
    record, attempts = _main(monkeypatch, tmp_path, [(None, "TimeoutExpired", True)])
    assert attempts == 1 and record["tablao"]["timed_out"]
    assert record["tablao"]["attained"] == 0 and record["tablao"]["worker_error"]
    record, attempts = _main(monkeypatch, tmp_path, [(None, "MemoryError", False)] * 2)
    assert attempts == 2 and record["tablao"]["rerun"]
    assert record["tablao"]["first_error"] == "MemoryError" and record["tablao"]["attained"] == 0
