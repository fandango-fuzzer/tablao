"""Each stored input's branch sides (scripts/sides.py) on a fake stage, with a fake parser."""

from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

from harness.arms import MAIN_ARMS
from harness.c_coverage import Branch
from harness.formats.base import FormatSpec

ROOT = Path(__file__).resolve().parents[1]


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sides = _script("sides")


def _side(byte: int) -> Branch:
    return Branch("demo.c", byte, 1, True)


@pytest.fixture
def parser(tmp_path, monkeypatch):
    """A subject "demo" whose class is an input's first byte (a to c), and a parser in which
    every byte value is a branch side, taken once per occurrence; the side at line 0 is never
    taken. An input that starts with "!" makes the parser fail. Returns the inputs measured."""
    calls: list[bytes] = []
    spec = FormatSpec(name="demo", fan="specs/demo.fan", harness_dir=str(tmp_path),
                      coverage_source="demo.c", classes=("a", "b", "c"),
                      valid=lambda raw: True, class_of=lambda raw: raw[:1].decode(),
                      extension="bin", parser="demo 1.0", oracle="none")

    def branch_counts(self, raws):
        assert self is spec and len(raws) == 1
        calls.append(raws[0])
        if raws[0].startswith(b"!"):
            raise RuntimeError("the harness crashed")
        return Counter({_side(0): 0, **Counter(_side(byte) for byte in raws[0])})

    monkeypatch.setattr(FormatSpec, "branch_counts", branch_counts)
    monkeypatch.setattr(sides, "_spec", lambda name: spec)
    return calls


def _union(suite: list[bytes], n: int) -> int:
    return len({byte for raw in suite[:n] for byte in raw})


def _unit(stage: Path, seed: int, suites: dict[str, list[bytes]], wrong: int | None = None,
          **fields):
    """One unit of the subject: its record, with coverage within 2 and 300 inputs as the fake
    parser gives it (`wrong` adds one there), and its stored suites."""
    folder = stage / "demo"
    folder.mkdir(parents=True, exist_ok=True)
    record = {"format": "demo", "seed": seed, "arm_order": list(suites), **fields}
    for arm, suite in suites.items():
        record[arm] = {"coverage_at": {str(n): {"branches": _union(suite, n) + (n == wrong)}
                                       for n in (2, len(suite), 300) if 0 < n <= len(suite)}}
    path = folder / f"seed_{seed}.json"
    path.write_text(json.dumps(record))
    with gzip.open(path.with_suffix(".suites.json.gz"), "wt") as stream:
        json.dump({arm: [raw.hex() for raw in suite] for arm, suite in suites.items()}, stream)


SEED_0 = {"tablao": [b"a1", b"b22", b"z1"], "tablao-noturns": [b"a1", b"a1", b"c3"],
          "tablao-nopartition": [b"z1"], "fandango": [], "tablao-nofold": [b"b9"]}
SEED_1 = {"tablao": [b"a1", b"b0"], "tablao-noturns": [b"c3"], "tablao-nopartition": [b"b0"],
          "fandango": [b"a4"], "tablao-nofold": [b"b8"]}


def _sides_of(data: dict, raw: bytes) -> set[Branch]:
    return {data["sides"][i] for i in sides.plain(data, hashlib.sha1(raw).hexdigest())}


def test_each_distinct_input_is_measured_once_and_cached(tmp_path, parser):
    _unit(tmp_path / "p1", 0, SEED_0)
    data = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=2)["demo"]
    # The main arms alone, and each distinct input once.
    assert sorted(parser) == [b"a1", b"b22", b"c3", b"z1"]
    assert [(run["seed"], run["arm"]) for run in data["runs"]] == [(0, arm) for arm in MAIN_ARMS]
    tablao = data["runs"][0]
    assert tablao["labels"] == ["a", "b", None] and tablao["sizes"] == [2, 3, 2]
    assert tablao["sha1"] == [hashlib.sha1(raw).hexdigest() for raw in SEED_0["tablao"]]
    assert data["runs"][3] == {"seed": 0, "arm": "fandango", "sha1": [], "labels": [],
                               "sizes": []}
    # Sides with a count only; "2" is taken twice in b22: AFL bucket 1.
    assert _sides_of(data, b"b22") == {_side(ord("b")), _side(ord("2"))}
    two = data["sides"].index(_side(ord("2")))
    assert (two, 1) in sides.bucketed(data, hashlib.sha1(b"b22").hexdigest())
    assert data["inputs"][hashlib.sha1(b"a1").hexdigest()] == sorted(
        [[data["sides"].index(_side(ord("a"))), 0], [data["sides"].index(_side(ord("1"))), 0]])
    assert data["sides"] == sorted(data["sides"]) and _side(0) not in data["sides"]
    assert (tmp_path / "cache/demo.json.gz").exists()

    # A second call reads the cache.
    again = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=2)["demo"]
    assert len(parser) == 4
    assert again["runs"] == data["runs"] and again["sides"] == data["sides"]
    assert dict(again["inputs"]) == dict(data["inputs"])
    # The first n inputs of a run.
    short = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1, inputs=1)["demo"]
    assert [len(run["sha1"]) for run in short["runs"]] == [1, 1, 1, 0]


def test_a_rerun_measures_only_the_new_inputs(tmp_path, parser):
    _unit(tmp_path / "p1", 0, SEED_0)
    _unit(tmp_path / "p1", 1, SEED_1)
    _unit(tmp_path / "p1", 2, SEED_1, unit_error="crashed")
    first = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=2, seeds=range(1))["demo"]
    assert len(parser) == 4 and {run["seed"] for run in first["runs"]} == {0}
    # Seed 1 brings b0 and a4; "0" sorts before every side seen so far, so the cached inputs
    # move to new indices. The unit that failed as a whole is not read.
    data = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=2)["demo"]
    assert sorted(parser[4:]) == [b"a4", b"b0"]
    assert [run["seed"] for run in data["runs"]] == [0] * 4 + [1] * 4
    assert data["sides"][0] == _side(ord("0"))
    for raw in (b"a1", b"b22", b"c3", b"b0"):
        assert _sides_of(data, raw) == {_side(byte) for byte in raw}
    # Fewer seeds again: nothing is measured, and the inputs and sides are those of the runs
    # asked for, while the cache keeps the others.
    scoped = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=2, seeds={0})["demo"]
    assert len(parser) == 6
    assert _side(ord("0")) not in scoped["sides"] and len(scoped["inputs"]) == 4
    assert _sides_of(scoped, b"b22") == {_side(ord("b")), _side(ord("2"))}
    sides.measure(tmp_path / "p1", tmp_path / "cache", workers=2)
    assert len(parser) == 6


def test_a_cache_of_another_parser_build_is_not_reused(tmp_path, parser):
    harness = tmp_path / "demo_harness"
    harness.write_bytes(b"build 1")
    _unit(tmp_path / "p1", 0, SEED_0, parser_binary_sha256="recorded build")
    sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)
    sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)
    assert len(parser) == 4
    harness.write_bytes(b"build 2")
    data = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)["demo"]
    assert len(parser) == 8
    # The records name the parser they were measured with.
    assert data["harness"] == hashlib.sha256(b"build 2").hexdigest()
    assert data["record_harness"] == ["recorded build"]


def test_an_interrupted_run_keeps_what_it_measured(tmp_path, parser, monkeypatch):
    # The cache is saved after every input; the last input to be measured is interrupted.
    _unit(tmp_path / "p1", 0, SEED_0)
    last = max((b"a1", b"b22", b"c3", b"z1"), key=lambda raw: hashlib.sha1(raw).hexdigest())
    monkeypatch.setattr(sides, "CHECKPOINT", -1)
    measure = FormatSpec.branch_counts

    def interrupted(self, raws):
        if raws[0] == last and parser.count(last) == 0:
            parser.append(last)
            raise KeyboardInterrupt
        return measure(self, raws)

    monkeypatch.setattr(FormatSpec, "branch_counts", interrupted)
    with pytest.raises(KeyboardInterrupt):
        sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)
    assert len(parser) == 4
    data = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)["demo"]
    assert parser[4:] == [last] and sides.mismatches(data) == []
    assert _sides_of(data, b"b22") == {_side(ord("b")), _side(ord("2"))}


def test_labels_outside_the_classes_are_none_and_a_failing_labeller_stops(tmp_path, parser,
                                                                          monkeypatch):
    spec = sides._spec("demo")
    assert sides.declared(spec, b"a1") == "a" and sides.declared(spec, b"z1") is None

    def failing(raw):
        raise ModuleNotFoundError("No module named 'PIL'")

    broken = FormatSpec(**{**spec.__dict__, "class_of": failing})
    monkeypatch.setattr(sides, "_spec", lambda name: broken)
    _unit(tmp_path / "p1", 0, SEED_0)
    with pytest.raises(ModuleNotFoundError):
        sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)
    assert parser == []


def test_the_check_lists_a_prefix_that_differs_from_the_record(tmp_path, parser):
    _unit(tmp_path / "p1", 0, SEED_0, wrong=3)
    data = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)["demo"]
    # Prefixes 2 and 3 of tablao and tablao-noturns, 1 of tablao-nopartition; fandango
    # delivered nothing.
    assert [(c["arm"], c["n"]) for c in data["check"]] == [
        ("tablao", 2), ("tablao", 3), ("tablao-noturns", 2), ("tablao-noturns", 3),
        ("tablao-nopartition", 1)]
    assert sides.mismatches(data) == [
        {"seed": 0, "arm": "tablao", "n": 3, "sides": 5, "branches": 6},
        {"seed": 0, "arm": "tablao-noturns", "n": 3, "sides": 4, "branches": 5}]
    # A prefix beyond the inputs measured is not checked.
    short = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1, inputs=2)["demo"]
    assert {c["n"] for c in short["check"]} == {1, 2} and sides.mismatches(short) == []


def test_a_failed_measurement_is_none_and_measured_again(tmp_path, parser):
    _unit(tmp_path / "p1", 0, {"tablao": [b"a1", b"!x"], "fandango": [b"a1"]})
    data = sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)["demo"]
    failed = hashlib.sha1(b"!x").hexdigest()
    assert data["inputs"][failed] is None and sides.plain(data, failed) == frozenset()
    assert data["failures"] == {failed: "RuntimeError: the harness crashed"}
    # The record's two sides within 2 inputs: the failed input's are missing.
    assert sides.mismatches(data) == [
        {"seed": 0, "arm": "tablao", "n": 2, "sides": 2, "branches": 4}]
    sides.measure(tmp_path / "p1", tmp_path / "cache", workers=1)
    assert sorted(parser) == [b"!x", b"!x", b"a1"] and parser[-1] == b"!x"
    # No input measured at all: a parser that is not built.
    _unit(tmp_path / "other", 0, {"tablao": [b"!y"]})
    with pytest.raises(RuntimeError, match="no input could be measured"):
        sides.measure(tmp_path / "other", tmp_path / "cache2", workers=1)


def test_the_pairs_of_hand_built_data_and_the_seed_ranges():
    data = {"sides": [_side(1), _side(2), _side(3)],
            "inputs": {"x": [[0, 0], [2, 5]], "y": None}}
    assert sides.plain(data, "x") == {0, 2} and sides.bucketed(data, "x") == {(0, 0), (2, 5)}
    assert sides.plain(data, "y") == frozenset() == sides.bucketed(data, "y")
    packed = sides.Inputs({"x": sides._pack([0, 2], bytes([0, 5])), "y": None})
    assert dict(packed) == data["inputs"]
    assert sides.bucketed({"inputs": packed}, "x") == {(0, 0), (2, 5)}
    assert sides._seeds("0-29") == range(30) and sides._seeds("4") == range(4, 5)
