"""The analysis (scripts/analyze.py) and the figures (scripts/figures.py) on synthetic records."""

from __future__ import annotations

import gzip
import importlib.util
import json
import sys
import types
from collections import Counter
from pathlib import Path

import pytest

from harness.c_coverage import Branch

ROOT = Path(__file__).resolve().parents[1]


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # a dataclass resolves its module by name
    spec.loader.exec_module(module)
    return module


analyze = _script("analyze")
CLASSES = ("a", "b", "c", "d", "e")


def test_observed_budget_includes_classes_seen_only_by_peach(tmp_path):
    folder = tmp_path / "peach/Free/png_large"
    folder.mkdir(parents=True)
    (folder / "seed_0.json").write_text(json.dumps({"inputs": [[0.1, "e"], [0.2, None]]}))
    stage = {"png_large": [{"record": {"arm_order": ["tablao"],
              "tablao": {"class_counts": {"a": 3, "b": 2}}}}]}
    assert analyze.observed_classes("png_large", tmp_path, stage) == ("a", "b", "e")


def test_observed_prefix_uses_saved_bytes_and_does_not_rewrite_records(tmp_path, monkeypatch):
    arms = {"tablao": _arm(100, _spread(30, "ab"))}
    _write(tmp_path, "p1", "png_large", 0, arms)
    path = tmp_path / "p1/png_large/seed_0.json"
    original = path.read_bytes()
    spec = analyze._spec("png_large")
    measured = []
    spec.measure = lambda raws: measured.append(raws) or {"branches": 7, "lines": 9}
    monkeypatch.setattr(analyze, "_spec", lambda name: spec)
    p1 = analyze.load(tmp_path / "p1")
    result = analyze.exact_prefixes(p1, {"png_large": ("a", "b")})
    assert measured == [_spread(2, "ab")]
    assert analyze.metric(p1["png_large"][0], "png_large", "tablao", "branches@k", ("a", "b")) == 7
    assert result["png_large"]["tablao"]["0"]["inputs"] == 2
    assert path.read_bytes() == original


def branch_counts(raws) -> Counter:
    """A fake parser: every input takes side 0 once, and the side of its class (1 to 5) once
    per byte; class b inputs of more than two bytes also take side 9."""
    counts: Counter = Counter()
    for raw in raws:
        label = raw[:1].decode()
        counts[Branch("parser.c", 0, 1, True)] += 1
        counts[Branch("parser.c", 1 + CLASSES.index(label), 1, True)] += len(raw)
        if label == "b" and len(raw) > 2:
            counts[Branch("parser.c", 9, 1, False)] += 1
    return counts


@pytest.fixture(autouse=True)
def fake_labeller(monkeypatch):
    """Every subject declares classes a to e; an input's class is its first byte, and its
    branch sides come from `branch_counts` (no parser runs)."""
    def spec(name):
        return types.SimpleNamespace(
            name=name, classes=CLASSES, class_of=lambda raw: raw[:1].decode(),
            fan_path=ROOT / "specs" / f"{name}.fan", parser="parser 1.0", binary=None,
            branch_counts=branch_counts)
    monkeypatch.setattr(analyze, "_spec", spec)
    monkeypatch.setattr(analyze.sides, "_spec", spec)
    analyze._labels.cache_clear()
    analyze._suites.cache_clear()
    analyze._dissent.cache_clear()


def _arm(branches: int, suite: list[bytes], **fields) -> tuple[dict, list[bytes]]:
    n = len(suite)
    entry = {"attained": n, "branches": branches, "lines": 2 * branches,
             "coverage_at": {str(k): {"branches": branches * min(k, n) // max(n, 1),
                                      "lines": 2 * branches * min(k, n) // max(n, 1)}
                             for k in sorted({30, 120, 300, n} - {0}) if k <= n},
             "setup_seconds": 2.0, "collection_seconds": 10.0, "independent_validity": 1.0,
             "class_counts": {c: sum(raw[:1] == c.encode() for raw in suite) for c in CLASSES
                              if any(raw[:1] == c.encode() for raw in suite)},
             "arrival_seconds": [0.1 * (i + 1) for i in range(n)],
             **fields}
    return entry, suite


def _write(root: Path, stage: str, name: str, seed: int, arms: dict, protocol="inputs",
           target=300):
    folder = root / stage / name
    folder.mkdir(parents=True, exist_ok=True)
    record = {"format": name, "seed": seed, "protocol": protocol, "target": target,
              "coverage_prefixes": [30, 120, 300], "arm_order": list(arms)}
    suites = {}
    for arm, (entry, suite) in arms.items():
        record[arm] = entry
        suites[arm] = [raw.hex() for raw in suite]
    path = folder / f"seed_{seed}.json"
    path.write_text(json.dumps(record))
    with gzip.open(path.with_suffix(".suites.json.gz"), "wt") as stream:
        json.dump(suites, stream)


def _spread(n: int, classes: str = "abcd") -> list[bytes]:
    """In turns over `classes`."""
    return [f"{classes[i % len(classes)]}{i}".encode() for i in range(n)]


def _skewed(n: int) -> list[bytes]:
    """Class a but every tenth input, which is b; c only at input 50."""
    return [(b"c" if i == 49 else b"b" if i % 10 == 9 else b"a") + str(i).encode()
            for i in range(n)]


def _campaign(root: Path, seeds: int = 10):
    """png_large: Tablao in turns over a to d, Tablao without turns and Fandango skewed, Tablao
    without a partition spread over a to c; class e appears only in Tablao's long runs. The
    long view runs on seeds 0 to 4."""
    for seed in range(seeds):
        _write(root, "p1", "png_large", seed, {
            "tablao": _arm(200 + seed % 2, _spread(300)),
            "tablao-noturns": _arm(150, _skewed(300)),
            "tablao-nopartition": _arm(170, _spread(300, "abc")),
            "fandango": _arm(100 + seed % 3, _skewed(300)),
            "tablao-nofold": _arm(200, _skewed(300)),
        })
        _write(root, "p2", "png_large", seed, {
            "tablao": _arm(200, _spread(400)), "fandango": _arm(100, _skewed(200)),
            "tablao-noturns": _arm(150, _skewed(400)),
            "tablao-nopartition": _arm(170, _spread(400, "abc"))}, protocol="time")
        if seed < 5:
            _write(root, "long", "png_large", seed, {
                "tablao": _arm(200, _spread(2000, "abcde")),
                "fandango": _arm(100, _skewed(1000)),
                "tablao-noturns": _arm(150, _skewed(2000)),
                "tablao-nopartition": _arm(170, _spread(2000, "abc"))}, protocol="time")


def test_a_missing_suite_scores_zero_and_an_arm_that_never_ran_is_not_compared(tmp_path):
    _write(tmp_path, "p1", "png_large", 0, {"tablao": _arm(10, _spread(8))})
    record = json.loads((tmp_path / "p1/png_large/seed_0.json").read_text())
    record["arm_order"].append("fandango")  # it ran and delivered no record entry
    (tmp_path / "p1/png_large/seed_0.json").write_text(json.dumps(record))
    units = analyze.load(tmp_path / "p1")["png_large"]
    value_of = analyze.class_values({"png_large": ("a", "b", "c", "d")})
    assert value_of(units, "png_large", "fandango", "branches@300") == [0.0]
    assert value_of(units, "png_large", "tablao-noturns", "branches@300") is None
    # A suite shorter than n counts what it delivered.
    assert value_of(units, "png_large", "tablao", "branches@300") == [10.0]
    assert value_of(units, "png_large", "tablao", "classes@k") == [4.0]
    assert value_of(units, "png_large", "fandango", "classes@k") == [0.0]


def test_holm_and_verdicts_follow_the_protocol():
    adjusted = analyze.holm([0.01, 0.04, 0.03])
    assert adjusted == pytest.approx([0.03, 0.06, 0.06])
    tests = analyze.family([{"p": 0.001, "a12": 0.9}, {"p": 0.001, "a12": 0.1},
                            {"p": 0.2, "a12": 0.9}])
    assert [t["verdict"] for t in tests] == ["win", "loss", "tie"]


def test_the_coupon_collector():
    assert analyze.predicted([0.5, 0.5], 1) == pytest.approx(1.0)
    assert analyze.predicted([0.5, 0.5], 2) == pytest.approx(1.5)
    assert analyze.predicted([1.0, 0.0], 100) == pytest.approx(1.0)
    # Equal shares: k times the k-th harmonic number; unequal: by inclusion and exclusion.
    assert analyze.expected_draws([0.25] * 4) == pytest.approx(4 * (1 + 1 / 2 + 1 / 3 + 1 / 4),
                                                               rel=1e-4)
    assert analyze.expected_draws([0.9, 0.1]) == pytest.approx(1 / 0.9 + 1 / 0.1 - 1, rel=1e-4)
    # Draws in no class are wasted: half the draws hit one class.
    assert analyze.expected_draws([0.5]) == pytest.approx(2.0, rel=1e-4)
    assert analyze.expected_draws([0.5, 0.0]) is None and analyze.expected_draws([]) is None


def test_censored_counts_and_their_median(tmp_path):
    _write(tmp_path, "long", "png_large", 0, {
        "tablao": _arm(1, _spread(40, "abcde")), "fandango": _arm(1, _skewed(40)),
        "tablao-noturns": _arm(1, _skewed(40), class_first={"a": [1, 0.1], "b": [3, 0.3],
                                                                "c": [7, 0.7]})},
        protocol="time")
    unit = analyze.load(tmp_path / "long")["png_large"][0]
    classes = ("a", "b", "c")
    assert analyze.to_every(unit, "png_large", "tablao", classes) == (3, False)
    assert analyze.to_every(unit, "png_large", "tablao", (*classes, "e")) == (5, False)
    # Fandango's stored suite holds a and b but c only at input 50, past its 40 inputs.
    assert analyze.to_every(unit, "png_large", "fandango", classes) == (40, True)
    # `class_first` gives the positions over the whole view.
    assert analyze.to_every(unit, "png_large", "tablao-noturns", classes) == (7, False)
    assert analyze.censored_median([(3, False), (5, False), (9, True)]) == {
        "value": 5, "censored": False, "reached": "2/3"}
    assert analyze.censored_median([(3, False), (9, True), (12, True)]) == {
        "value": 9, "censored": True, "reached": "1/3"}
    assert analyze.censored_median([(4, False), (6, False)])["value"] == 5
    # Two slow seeds' views end (300, 400) before the median count (700): only a lower bound,
    # the median of the counts and the censoring points.
    assert analyze.censored_median([(548, False), (600, False), (700, False), (300, True),
                                    (400, True)]) == {
        "value": 548, "censored": True, "reached": "3/5"}


def test_producible_classes_come_from_the_stored_runs(tmp_path):
    _campaign(tmp_path, seeds=6)
    p1, long_ = analyze.load(tmp_path / "p1"), analyze.load(tmp_path / "long")
    # Class e appears only in Tablao's long runs; p2 does not count.
    assert analyze.producible("png_large", p1) == ("a", "b", "c", "d")
    assert analyze.producible("png_large", p1, long_) == CLASSES


def test_decisions_tables_and_figures_from_a_campaign(tmp_path):
    _campaign(tmp_path)
    decision = analyze.decide(tmp_path, resamples=2000)
    rq1 = decision["rq2"]["png_large"]
    assert rq1["k"] == 5 and rq1["view"] == "long"
    fandango = rq1["arms"]["fandango"]
    # Fandango's frequencies come from the view where it delivered the most, its long view
    # (5 x 1000 inputs against 3000 in p1): 90% a, 10% b less c's one input.
    assert fandango["frequency_view"] == "long" and fandango["frequency_inputs"] == 5000
    assert fandango["top_share"] == pytest.approx(0.9)
    assert fandango["shares"]["c"] == pytest.approx(1 / 1000)
    assert fandango["missed_300"] == 2 and fandango["never_300"] == 2
    assert fandango["missed_600"] == 2 and fandango["predicted"] is None
    assert fandango["observed"]["censored"] and fandango["observed"]["reached"] == "0/5"
    tablao = rq1["arms"]["tablao"]
    assert tablao["observed"] == {"value": 5, "censored": False, "reached": "5/5"}
    assert tablao["evenness"] == pytest.approx(1.0) and tablao["predicted"] > 5
    # Tablao without a partition spreads its inputs over a to c and never produces d or e.
    one_class = rq1["arms"]["tablao-nopartition"]
    assert one_class["top_share"] == pytest.approx(0.334, abs=1e-3)
    assert one_class["never_600"] == 2 and one_class["predicted"] is None
    rq2 = decision["rq3"]
    assert set(rq2["tests"]) == {"tablao-noturns", "tablao-nopartition", "fandango"}
    primary = {t["format"]: t for t in rq2["tests"]["fandango"]["classes@k"]["tests"]}
    assert primary["png_large"]["verdict"] == "win" and primary["png_large"]["median"] == 4
    assert rq2["medians"]["classes@k"]["png_large"]["fandango"]["classes@k"] == 1
    partition = rq2["tests"]["tablao-nopartition"]["classes@k"]["tests"][0]
    assert partition["verdict"] == "win" and partition["median_other"] == 3
    timed = {t["format"]: t for t in rq2["tests"]["tablao-noturns"]["classes@T"]["tests"]}
    assert timed["png_large"]["median"] == 4 and timed["png_large"]["median_other"] == 3
    branches = rq2["tests"]["fandango"]["branches@300"]
    assert branches["wins"] == 1 and branches["tests"][0]["median"] == 200.5
    # The ablations: Tablao against each one on the seeds it ran.
    assert rq2["ablations"]["tablao-nofold"]["wins"] == 1
    assert rq2["ablations"]["tablao-noart"]["not_compared"] == ["png_large"]
    curve = rq2["curves"]["png_large"]["arms"]["tablao"]
    assert dict(map(tuple, curve["observed"]))[5] == 5
    assert dict(map(tuple, curve["predicted"]))[1] == pytest.approx(1.0)
    assert decision["rq1"]["setup"]["png_large"]["setup"]["fandango"] == 2.0
    assert set(decision["rq1"]) == {"setup"}
    assert [row["format"] for row in decision["subjects"]] == ["png_large"]
    assert decision["subjects"][0]["classes_producible"] == 5
    text = analyze.markdown(decision, None)
    for title in ("## Subjects", "## RQ1.", "## RQ2.", "## RQ4.",
                  "### Classes within the first k inputs", "### Inputs to every observed class",
                  "### Classes within the same time", "### Branches within 300 inputs",
                  "### Ablations", "### Setup"):
        assert title in text
    assert "## RQ3." in text and "### Necessity" not in text
    assert "| png_large | 5 | 4 | 1 | 1.00 + | 3 | 1.00 + | 1 | 1.00 + |" in text
    assert "| png_large | 5 | fandango | 0.9 | " in text
    # RQ2's arms that leave the class to chance, then Tablao.
    rq1_text = text[text.index("## RQ2."):text.index("## RQ3.")]
    assert [line.split(" | ")[2] for line in rq1_text.splitlines()
            if line.startswith("| png_large |")] == [
        "fandango", "tablao-nopartition", "tablao-noturns", "tablao"]
    output = tmp_path / "analysis"
    output.mkdir(exist_ok=True)  # it holds the branch sides measured
    (output / "DECISION.json").write_text(json.dumps(decision, default=str))
    figures = _script("figures")
    written = []
    for draw in figures.FIGURES:
        written += draw(json.loads((output / "DECISION.json").read_text()), output / "figures")
    assert {p.name for p in written} == {"rq2_class_frequencies.pdf", "rq2_class_frequencies.png",
                                         "rq3_class_discovery.pdf", "rq3_class_discovery.png",
                                         "rq4_coverage.pdf", "rq4_coverage.png",
                                         "rq4_coverage_gap.pdf", "rq4_coverage_gap.png"}
    assert all(p.stat().st_size > 1000 for p in written)


def test_rq1_reads_the_specification_experiments_if_present(tmp_path):
    from tests.test_specs_analysis import _campaign as specification_variants

    _campaign(tmp_path, seeds=3)
    specification_variants(tmp_path)
    decision = analyze.decide(tmp_path, resamples=200)
    assert "toy" in decision["rq1"]["invariance"]
    text = analyze.markdown(decision, None)
    assert "## RQ1." in text and "### Necessity" in text


def test_the_statistics():
    from harness.effects import a12_fast, a12_interval, hodges_lehmann, mann_whitney_permutation

    assert a12_fast([3, 4], [1, 2]) == 1.0 and a12_fast([1, 2], [1, 2]) == 0.5
    low, high = a12_interval([3, 4, 5], [1, 2, 3], resamples=500)
    assert low <= a12_fast([3, 4, 5], [1, 2, 3]) <= high
    shift, _low, _high = hodges_lehmann([10, 11, 12], [0, 1, 2])
    assert shift == 10
    assert mann_whitney_permutation([5] * 10, [5] * 10) == 1.0
    assert mann_whitney_permutation(list(range(10, 20)), list(range(10)), resamples=2000) < 0.01


def test_class_evenness():
    assert analyze.evenness([5, 5, 5, 5], 4) == pytest.approx(1.0)
    assert analyze.evenness([10], 4) == 0.0 and analyze.evenness([], 4) == 0.0
    assert analyze.evenness([3, 1], 4) < analyze.evenness([2, 2], 4) == pytest.approx(0.5)


def test_bugs_only_one_arm_finds_with_the_class_of_their_input(tmp_path):
    _campaign(tmp_path, seeds=4)
    folder = tmp_path / "p1" / "png_large" / "differential"
    folder.mkdir()
    (folder / "SUMMARY.json").write_text(json.dumps({"classes": []}))
    for seed in range(4):
        # Tablao's input 4 (class d) exposes "crash" in every seed; "mismatch" every arm finds.
        first = {"tablao": {"crash": 4, "mismatch": 2}, "tablao-noturns": {"mismatch": 1},
                 "tablao-nopartition": {"mismatch": 3}, "fandango": {"mismatch": 5}}
        (folder / f"seed_{seed}.json").write_text(json.dumps({
            "first_exposure": first,
            "within": {arm: {str(n): sorted(s for s, p in found.items() if p <= n)
                             for n in (30, 120, 300)} for arm, found in first.items()}}))
    decision = analyze.decide(tmp_path, resamples=200)
    implementations = decision["rq4"]["implementations"]
    assert implementations["medians"]["png_large"]["tablao"]["deviations@30"] == 2
    assert implementations["medians"]["png_large"]["fandango"]["deviations@300"] == 1
    tests = implementations["tests"]["fandango"]["deviations@120"]["tests"]
    assert tests[0]["median"] == 2 and tests[0]["median_other"] == 1
    [row] = implementations["only"]["png_large"]
    assert row["signature"] == "crash" and row["arm"] == "tablao" and row["seeds"] == 4
    assert row["class"] == "d" and row["shares"]["fandango"] == 0.0
    assert row["shares"]["tablao"] == pytest.approx(0.2)
    assert row["first_position"] == 4 and row["first_seconds"] == pytest.approx(0.4)
    text = analyze.markdown(decision, None)
    assert "#### Signatures only one arm exposes (implementations)" in text
    assert "| png_large | crash | tablao | 4/4 | d | 0.2 | 0 | 0 | 0 | 4 | 0.4 |" in text
    curves = implementations["curves"]
    assert dict(map(tuple, curves["inputs"]["tablao"]))[5] == 2
    figures = _script("figures")
    written = figures.rq4_signatures(json.loads(json.dumps(decision, default=str)),
                                     tmp_path / "figures")
    assert {p.name for p in written} == {"rq4_signatures.pdf", "rq4_signatures.png"}


def _readers(root: Path, seeds: int = 10) -> None:
    """Reader results over P1's png_large: per seed, Tablao exposes s1, s2 and s3, Tablao without
    turns and Tablao without a partition s1 and s2, and Fandango, which delivered nothing in seed
    0, s2 only; only Tablao exposes s4, in seed 0."""
    def unit(keys: dict[str, int]) -> dict:
        first = {k: {"position": p, "seconds": 0.5 * p} for k, p in keys.items()}
        return {"inputs": 120, "first": first,
                "within": {str(n): sorted(k for k, p in keys.items() if p <= n)
                           for n in (30, 120, 300)}}
    results = {"tablao": {}, "tablao-noturns": {}, "tablao-nopartition": {}, "fandango": {}}
    for seed in range(seeds):
        results["tablao"][str(seed)] = unit({"s1": 3, "s2": 10, "s3": 40,
                                             **({"s4": 7} if seed == 0 else {})})
        results["tablao-noturns"][str(seed)] = unit({"s1": 50, "s2": 20})
        results["tablao-nopartition"][str(seed)] = unit({"s1": 30, "s2": 12})
        if seed:
            results["fandango"][str(seed)] = unit({"s2": 25})
    rq4 = {
        "seeds": list(range(seeds)), "arms": list(analyze.MAIN_ARMS),
        "units": {"png_large": {str(s): {} for s in range(seeds)}},
        "readers": {arm: {"readers": 3, "records": 10, "complete": True, "unfinished": []}
                    for arm in analyze.MAIN_ARMS},
        "results": {"png_large": results},
        "signatures": {key: {"kind": "rejected"} for key in ("s1", "s2", "s3", "s4")},
    }
    (root / "readers").mkdir()
    (root / "readers" / "RQ4.json").write_text(json.dumps(rq4))


def test_rq4_tables_of_the_reader_population(tmp_path):
    _campaign(tmp_path)
    _readers(tmp_path)
    for seed in range(10):  # Fandango ran in seed 0 and delivered nothing
        path = tmp_path / "p1/png_large" / f"seed_{seed}.json"
        record = json.loads(path.read_text())
        if seed == 0:
            del record["fandango"]
        path.write_text(json.dumps(record))
    decision = analyze.decide(tmp_path, resamples=2000)
    readers = decision["rq4"]["readers"]
    tests = {(m, other): r["tests"][0] for other in analyze.BASELINES
             for m, r in readers["tests"][other].items()}
    primary = tests[("deviations@120", "fandango")]
    assert primary["median"] == 3 and primary["median_other"] == 1 and primary["n"] == 10
    assert primary["verdict"] == "win"
    within30 = tests[("deviations@30", "tablao-noturns")]
    assert within30["median"] == 2 and within30["median_other"] == 1
    assert tests[("deviations@120", "tablao-nopartition")]["median_other"] == 2
    # The signatures only Tablao exposes, with the class of the exposing input.
    only = {row["signature"]: row for row in readers["only"]["png_large"]}
    assert set(only) == {"s3", "s4"} and only["s3"]["class"] == "d" and only["s3"]["seeds"] == 10
    assert only["s4"]["class"] == "c" and only["s4"]["seeds"] == 1
    assert only["s3"]["first_position"] == 40 and only["s3"]["first_seconds"] == 20
    # New deviations from a new class, over the three arms that leave the class to chance:
    # Fandango's seed 0 delivered nothing; every run stops at the 120 inputs the readers
    # ran, 90 of them after input 30.
    novelty = readers["novelty"]
    assert novelty["pooled"]["runs"] == 29 and novelty["arms"]["tablao"]["runs"] == 10
    assert novelty["arms"]["tablao-nopartition"]["identified"]
    assert novelty["pooled"]["late_outcomes"]["inputs"] == 29 * 90
    assert not novelty["arms"]["tablao"]["identified"]
    # Curves summed over the subjects, median over seeds.
    curves = readers["curves"]
    assert dict(map(tuple, curves["inputs"]["tablao"]))[30] == 2
    assert dict(map(tuple, curves["inputs"]["tablao"]))[300] == 3
    assert dict(map(tuple, curves["seconds"]["fandango"]))[20] == 1
    text = analyze.markdown(decision, None)
    assert "### Reader population" in text
    assert "| png_large | 2 / 3 / 3 | 1 / 2 / 2 | 2 / 2 / 2 | 1 / 1 / 1 |" in text
    assert "#### Signatures only one arm exposes (readers)" in text
    figures = _script("figures")
    written = figures.rq4_signatures(json.loads(json.dumps(decision, default=str)),
                                     tmp_path / "analysis" / "figures")
    assert {p.name for p in written} == {"rq4_signatures.pdf", "rq4_signatures.png"}


def test_rq4_without_reader_or_implementation_results(tmp_path):
    _campaign(tmp_path, seeds=3)
    decision = analyze.decide(tmp_path, resamples=200)
    assert "readers" not in decision["rq4"]
    # scripts/defects.py did not run: the implementations are not compared.
    implementations = decision["rq4"]["implementations"]
    assert implementations["tests"]["fandango"]["deviations@120"]["tests"] == []
    assert implementations["medians"] == {} and implementations["only"] == {}
    text = analyze.markdown(decision, None)
    assert "### Reader population" not in text and "### Confirmed defects" in text
    assert "Not run (scripts/defects.py)." in text
    figures = _script("figures")
    assert figures.rq4_signatures(json.loads(json.dumps(decision, default=str)),
                                  tmp_path / "figures") == []


def test_deviations_count_each_departure_once():
    signatures = ["a: reject; b: pixels", "a: reject", "c: crash"]
    assert analyze.deviations(signatures) == {"a: reject", "b: pixels", "c: crash"}


def test_the_pooled_sign_test_pairs_each_subject_and_seed(monkeypatch):
    monkeypatch.setattr(analyze, "BENCHMARK", ("x", "y"))
    units_of = {"x": [{"seed": 0}, {"seed": 1}], "y": [{"seed": 0}]}
    values = {("x", "tablao"): [3.0, 2.0], ("x", "fandango"): [1.0, 2.0],
              ("y", "tablao"): [5.0], ("y", "fandango"): [4.0]}
    monkeypatch.setattr(analyze, "paired", lambda units, other: units)
    result = analyze.pooled(units_of, "fandango", "deviations@30",
                            lambda units, name, arm, metric: values[(name, arm)])
    assert (result["wins"], result["losses"], result["ties"]) == (2, 0, 1)
    assert result["p"] == 0.5


def test_deviations_drop_the_tie_mark_and_keep_a_crash_detail_whole(tmp_path):
    signatures = ["a: reject; b: reject (tie)", "b: reject; c: crash [x; y: z]"]
    # From the signatures: the tie mark goes; with the names known, the detail stays whole.
    assert analyze.deviations(signatures, None, ("a", "b", "c")) == {
        "a: reject", "b: reject", "c: crash [x; y: z]"}
    # From SUMMARY.json's dissent pairs.
    folder = tmp_path / "differential"
    folder.mkdir()
    (folder / "SUMMARY.json").write_text(json.dumps({
        "implementations": [{"name": "a"}, {"name": "b"}, {"name": "c"}],
        "classes": [{"signature": signatures[0], "dissent": [["a", "reject"], ["b", "reject"]]},
                    {"signature": signatures[1],
                     "dissent": [["b", "reject"], ["c", "crash [x; y: z]"]]}]}))
    assert analyze.deviations(signatures, *analyze._dissent(folder)) == {
        "a: reject", "b: reject", "c: crash [x; y: z]"}


def _differential(root: Path, seeds, first: dict, dissent: dict | None = None) -> Path:
    folder = root / "p1" / "png_large" / "differential"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SUMMARY.json").write_text(json.dumps({"classes": [
        {"signature": signature, "dissent": pairs} for signature, pairs in
        (dissent or {}).items()]}))
    for seed in seeds:
        (folder / f"seed_{seed}.json").write_text(json.dumps({
            "first_exposure": first,
            "within": {arm: {str(n): sorted(s for s, p in found.items() if p <= n)
                             for n in (30, 120, 300)} for arm, found in first.items()}}))
    return folder


def test_rq4_counts_deviations_and_needs_every_unit_analysed(tmp_path):
    _campaign(tmp_path, seeds=4)
    # Tablao exposes "a: reject" through two signatures, at inputs 3 and 9, and "b: reject" at
    # 9; Fandango "a: reject" at 5.
    first = {"tablao": {"a: reject (tie)": 3, "a: reject; b: reject": 9},
             "tablao-noturns": {}, "fandango": {"a: reject": 5}}
    folder = _differential(tmp_path, range(4), first, {
        "a: reject (tie)": [["a", "reject"]], "a: reject; b: reject": [["a", "reject"],
                                                                       ["b", "reject"]],
        "a: reject": [["a", "reject"]]})
    decision = analyze.decide(tmp_path, resamples=200)
    implementations = decision["rq4"]["implementations"]
    assert implementations["medians"]["png_large"]["tablao"]["deviations@30"] == 2
    assert implementations["medians"]["png_large"]["fandango"]["deviations@30"] == 1
    # The curves count deviations too: one by input 3, two by input 12.
    curve = dict(map(tuple, implementations["curves"]["inputs"]["tablao"]))
    assert curve[3] == 1 and curve[8] == 1 and curve[12] == 2
    assert implementations["incomplete"] == {}
    # A unit that did not fail but has no differential file: the subject is not compared.
    (folder / "seed_2.json").unlink()
    decision = analyze.decide(tmp_path, resamples=200)
    implementations = decision["rq4"]["implementations"]
    assert implementations["medians"] == {} and implementations["incomplete"] == {
        "png_large": [2]}
    assert implementations["tests"]["fandango"]["deviations@30"]["not_compared"] == [
        "png_large"]
    assert "differential file: png_large (seeds 2)" in analyze.markdown(decision, None)


def test_failed_units_count_only_for_the_arms_they_planned(tmp_path):
    _campaign(tmp_path, seeds=3)
    # Seed 12 failed as a whole; it planned the main arms only, as on seeds 10 to 29.
    folder = tmp_path / "p1" / "png_large"
    (folder / "seed_12.json").write_text(json.dumps({
        "format": "png_large", "seed": 12, "protocol": "inputs", "target": 300,
        "arm_order": list(analyze.MAIN_ARMS), "unit_error": "RuntimeError: two"}))
    units = analyze.load(tmp_path / "p1")["png_large"]
    assert [u["seed"] for u in analyze.paired(units, "tablao-nofold")] == [0, 1, 2]
    assert [u["seed"] for u in analyze.paired(units, "fandango")] == [0, 1, 2, 12]


def test_setup_leaves_out_arms_that_crashed_or_hung(tmp_path):
    for seed, inference in enumerate((30.0, 50.0, None)):
        entry = (_arm(200, _spread(300), inference={"seconds": inference},
                      generator_classes=32) if inference else
                 _arm(0, [], setup_seconds=0.0, worker_error="TimeoutExpired", timed_out=True))
        _write(tmp_path, "p1", "png_large", seed, {
            "tablao": entry, "fandango": _arm(100, _skewed(300), setup_seconds=1.0)})
    row = analyze.setup(analyze.load(tmp_path / "p1"))["png_large"]
    assert row["inference_median"] == 40.0 and row["inference_max"] == 50.0
    assert row["inferred_classes"] == 32 and (row["failed"], row["timed_out"]) == (1, 1)
    assert row["setup"] == {"tablao": 2.0, "fandango": 1.0}


def test_the_longest_view_per_seed_and_how_long_the_long_view_lasted(tmp_path):
    for seed in range(2):
        # A slow Tablao: 300 inputs in p1, 40 within T; Fandango the other way.
        _write(tmp_path, "p1", "png_large", seed, {
            "tablao": _arm(1, _spread(300, "abcde")), "fandango": _arm(1, _skewed(300))})
        _write(tmp_path, "p2", "png_large", seed, {
            "tablao": _arm(1, _spread(40, "abcde")), "fandango": _arm(1, _skewed(900))},
            protocol="time")
    views = {view: analyze.load(tmp_path / view) for view in ("p1", "p2", "long")}
    view, units = analyze.longest_view("png_large", views, "tablao")
    assert view == "p1" and [u["record"]["protocol"] for u in units] == ["inputs"] * 2
    assert analyze.longest_view("png_large", views, "fandango")[0] == "p2"
    # A long view the memory ceiling cut at 402.9 s of 600 s in one seed of two.
    for seed, error in enumerate((None, "memory ceiling reached at 402.9 s (4996 MB)")):
        fields = ({"collection_seconds": 402.9, "generation_error": error} if error
                  else {"collection_seconds": 600.1})
        _write(tmp_path, "long", "png_large", seed, {"tablao": _arm(1, _spread(40), **fields)},
               protocol="time")
        path = tmp_path / "long" / "png_large" / f"seed_{seed}.json"
        path.write_text(json.dumps({**json.loads(path.read_text()), "budget_seconds": 600.0}))
    lasted = analyze.lasted(analyze.load(tmp_path / "long")["png_large"], "tablao")
    assert lasted == {"long_lasted": pytest.approx(501.45), "long_cut": "1/2"}


def test_tablao_s_own_classes_within_one_round():
    def entry(sequence):
        return {"attained": len(sequence), "generator_classes": 3,
                "generator_class_labels": ["a", "b", "c"], "generator_sequence": sequence,
                "generator_vs_declared": {label: {"x": sequence.count(i)}
                                          for i, label in enumerate("abc")}}

    record = {"arm_order": ["tablao", "tablao-noturns"],
              "tablao": entry([0, 1, 2, 0, 1, 2]),
              "tablao-noturns": entry([0, 0, 1, 0, 0, 2])}
    unit = {"seed": 0, "record": record, "path": Path("p1/png_large/seed_0.json")}
    assert analyze.inferred_round(unit, "tablao") == {
        "classes": 3, "within": 3, "every": 3, "censored": False}
    assert analyze.inferred_round(unit, "tablao-noturns") == {
        "classes": 3, "within": 2, "every": 6, "censored": False}
    rows = analyze.inferred_rows({"png_large": [unit]})["png_large"]
    assert rows["arms"]["tablao"]["within"] == 3 and rows["arms"]["tablao-noturns"]["within"] == 2
    assert rows["predicted"] > 3  # chance needs more than one round
    no_sequence = {"seed": 1, "path": unit["path"], "record": {
        "arm_order": ["tablao"], "tablao": {k: v for k, v in record["tablao"].items()
                                            if k != "generator_sequence"}}}
    assert analyze.inferred_round(no_sequence, "tablao") is None


def _generator(sequence: list[int], classes: int) -> dict:
    """A Tablao arm's own classes in a record: c classes and the class of each input."""
    return {"generator_classes": classes,
            "generator_class_labels": [f"g{i}" for i in range(classes)],
            "generator_sequence": sequence,
            "generator_vs_declared": {f"g{i}": {"a": sequence.count(i)} for i in range(classes)}}


def test_tablao_s_own_classes_leave_out_the_one_class_arm(tmp_path):
    """Tablao without a partition has one inferred class: its round is one input, and Tablao's
    own classes compare Tablao with Tablao without turns only, while the declared classes
    compare Tablao with all three baselines."""
    for seed in range(4):
        _write(tmp_path, "p1", "png_large", seed, {
            "tablao": _arm(200, _spread(300), **_generator([i % 4 for i in range(300)], 4)),
            "tablao-noturns": _arm(150, _skewed(300), **_generator(
                [(i // 3) % 4 if i % 3 == 0 else 0 for i in range(300)], 4)),
            "tablao-nopartition": _arm(170, _spread(300, "abc"), **_generator([0] * 300, 1)),
            "fandango": _arm(100, _skewed(300))})
    unit = analyze.load(tmp_path / "p1")["png_large"][0]
    assert analyze.inferred_round(unit, "tablao-nopartition") == {
        "classes": 1, "within": 1, "every": 1, "censored": False}
    decision = analyze.decide(tmp_path, resamples=200, measure_sides=False)
    inferred = decision["rq3"]["inferred"]
    [test] = inferred["test"]["tests"]
    assert (test["median"], test["median_other"]) == (4, 2)
    assert set(inferred["rows"]["png_large"]["arms"]) == {"tablao", "tablao-noturns"}
    assert inferred["rows"]["png_large"]["predicted"] > 4
    primary = decision["rq3"]["tests"]["tablao-nopartition"]["classes@k"]["tests"][0]
    assert (primary["median"], primary["median_other"]) == (4, 3)
    assert decision["subjects"][0]["classes_inferred"] == 4
    text = analyze.markdown(decision, None)
    assert "### Tablao's own classes within one round" in text
    assert "tablao-nopartition within c" not in text
    assert "- Tablao against tablao-noturns on inferred@c: " in text
    assert "- Tablao against tablao-nopartition on inferred@c" not in text


def test_coverage_within_k_and_diversity_come_from_the_records():
    entry = {"attained": 300, "branches": 90, "lines": 400,
             "coverage_at": {"5": {"branches": 20, "lines": 80},
                             "30": {"branches": 50, "lines": 200},
                             "300": {"branches": 90, "lines": 400}},
             "div_distinct_kpaths": 12, "class_counts": {}}
    unit = {"seed": 0, "path": Path("p1/png_large/seed_0.json"),
            "record": {"arm_order": ["tablao"], "target": 300, "tablao": entry}}
    # Every subject here declares 5 classes, so coverage within k is coverage within 5.
    assert analyze.metric(unit, "png_large", "tablao", "branches@k", CLASSES) == 20.0
    assert analyze.metric(unit, "png_large", "tablao", "lines@300", ()) == 400.0
    assert analyze.metric(unit, "png_large", "tablao", "div_distinct_kpaths", ()) == 12.0
    # A record without coverage within k is not compared on it.
    del entry["coverage_at"]["5"]
    assert analyze.metric(unit, "png_large", "tablao", "branches@k", CLASSES) is None
    long = analyze.long_coverage({"png_large": [unit]})
    assert long["png_large"]["tablao"]["at"][30] == 50 and long["png_large"]["tablao"]["end"] == 90


def test_labels_fail_loudly_and_are_checked_against_the_records(tmp_path, monkeypatch):
    _campaign(tmp_path, seeds=2)
    p1 = analyze.load(tmp_path / "p1")
    assert analyze.label_check(p1) == {"checked": 10, "mismatches": []}
    # A record whose count the stored suite does not give.
    path = tmp_path / "p1/png_large/seed_1.json"
    record = json.loads(path.read_text())
    record["fandango"]["class_counts"]["a"] += 1
    path.write_text(json.dumps(record))
    p1 = analyze.load(tmp_path / "p1")
    assert analyze.label_check(p1)["mismatches"] == [
        "png_large seed 1 fandango: a labelled 270, recorded 271"]
    assert analyze.decide(tmp_path, resamples=200, measure_sides=False)["testing"][
        "labels_check"]["mismatches"] == ["png_large seed 1 fandango: a labelled 270, recorded 271"]

    # A labeller that fails (a missing dependency) stops the analysis.
    def failing(raw):
        raise ModuleNotFoundError("No module named 'PIL'")

    def spec(name):
        return types.SimpleNamespace(name=name, classes=CLASSES, class_of=failing,
                                     fan_path=ROOT / "specs" / f"{name}.fan",
                                     parser="parser 1.0", binary=None)

    monkeypatch.setattr(analyze, "_spec", spec)
    analyze._labels.cache_clear()
    with pytest.raises(ModuleNotFoundError):
        analyze.decide(tmp_path, resamples=200, measure_sides=False)


def test_deviation_novelty_from_the_first_exposures(tmp_path):
    _campaign(tmp_path, seeds=4)
    # Tablao exposes "a: reject" first at input 3 and "b: reject" at input 9; Fandango "a:
    # reject" at 5.
    first = {"tablao": {"a: reject (tie)": 3, "a: reject; b: reject": 9},
             "tablao-noturns": {}, "fandango": {"a: reject": 5}}
    folder = _differential(tmp_path, range(4), first, {
        "a: reject (tie)": [["a", "reject"]], "a: reject; b: reject": [["a", "reject"],
                                                                       ["b", "reject"]],
        "a: reject": [["a", "reject"]]})
    units = analyze.load(tmp_path / "p1")["png_large"]
    exposures = analyze.deviation_exposures(analyze.implementation_exposures(
        units, analyze.MAIN_ARMS), folder)
    runs = {(run["arm"], run["seed"]): run
            for run in analyze.novelty_runs(units, "png_large", exposures)}
    assert len(runs) == 16
    tablao = runs["tablao", 0]
    assert [i + 1 for i, new in enumerate(tablao["new"]) if new] == [3, 9]
    assert tablao["labels"][:5] == ["a", "b", "c", "d", "a"] and len(tablao["new"]) == 300
    assert tablao["sizes"][:2] == [2, 2] and tablao["subject"] == "png_large"
    assert [i + 1 for i, new in enumerate(runs["fandango", 2]["new"]) if new] == [5]
    assert not any(runs["tablao-noturns", 1]["new"])
    # An instrument that ran fewer inputs (the recorded readers) bounds the run.
    bounded = analyze.novelty_runs(units, "png_large", exposures, lambda arm, seed: 4)
    assert {len(run["new"]) for run in bounded} == {4}
    novelty = analyze.decide(tmp_path, resamples=200, measure_sides=False)["rq4"][
        "implementations"]["novelty"]
    assert novelty is not None


def test_tables_with_and_without_the_branch_sides(tmp_path, monkeypatch):
    _campaign(tmp_path, seeds=4)
    decision = analyze.decide(tmp_path, resamples=200, output=tmp_path / "analysis")
    assert (tmp_path / "analysis/sides/png_large.json.gz").exists()
    testing = decision["testing"]
    assert "only_reached" not in testing
    # The fake parser's counts are not the records': every prefix is listed.
    check = testing["sides_check"]["png_large"]
    assert check["checked"] == len(check["mismatches"]) > 0 and check["not_measured"] == 0
    assert set(testing["novelty"]) == {"buckets", "sides"}
    sides_novelty = testing["novelty"]["sides"]
    assert sides_novelty["primary"] == list(analyze.CHANCE)
    # The pooled result is the chance arms'; Tablao has its own line.
    assert sides_novelty["pooled"]["runs"] == 12 and sides_novelty["arms"]["tablao"]["runs"] == 4
    # Class c first appears at input 50 of a skewed run and brings new code.
    assert sides_novelty["subjects"]["png_large"]["all"]["first"] == 1.0
    assert testing["coverage_gap"]["subjects"]["png_large"]["k"] == 5
    assert set(testing["attribution"]["arms"]) == set(analyze.MAIN_ARMS)
    assert testing["code_classes"]["subjects"]["png_large"]["groups"]["1.0"] == 4
    # Code groups within k in RQ3: a to d each run their own code.
    groups = decision["rq3"]["medians"][analyze.GROUPS]["png_large"]
    assert groups["tablao"][analyze.GROUPS] == 4 and groups["fandango"][analyze.GROUPS] == 1
    assert decision["rq3"]["tests"]["fandango"][analyze.GROUPS]["wins"] == 1
    # The sign test over every subject and seed of the records' coverage and diversity.
    assert testing["coverage"]["pooled"]["fandango"]["branches@300"]["wins"] == 4
    assert set(testing["diversity"]["pooled"]["fandango"]) == set(analyze.DIVERSITY)
    text = analyze.markdown(decision, None)
    titles = ["### Declared classes in the parser's code", "### New code from a new class",
              "### Coverage gap by input count", "### Missed code and missed classes",
              "### Code coverage", "### Bugs"]
    assert [text.index(title) for title in titles] == sorted(text.index(t) for t in titles)
    rq4 = text.index("## RQ4. Which bugs and vulnerabilities do these class gains expose, and why?")
    assert text.index(titles[0]) < rq4 < text.index("### Bugs")
    assert "### Code groups within the first k inputs" in text
    assert "| png_large | 5 | 4 | 1 | 1.00 + | 3 | 1.00 + | 1 | 1.00 + |" in text
    assert "Side buckets, equal inputs:" in text and "Sides, equal bytes:" in text
    assert text.index("Side buckets, equal inputs:") < text.index("Sides, equal inputs:")
    assert "Code only one arm reaches" not in text and "Not measured" not in text
    assert "## Checks" in text and "- Labels: 20 units and arms checked" in text

    # Classes c and d run the same code: one code group, so Tablao's first five inputs (a to d
    # and a) reach four classes but three groups.
    def merged(raws):
        return branch_counts([raw.replace(b"d", b"c", 1) if raw[:1] == b"d" else raw
                              for raw in raws])

    def spec(name):
        return types.SimpleNamespace(
            name=name, classes=CLASSES, class_of=lambda raw: raw[:1].decode(),
            fan_path=ROOT / "specs" / f"{name}.fan", parser="parser 1.0", binary=None,
            branch_counts=merged)

    monkeypatch.setattr(analyze.sides, "_spec", spec)
    decision = analyze.decide(tmp_path, resamples=200, output=tmp_path / "merged")
    assert decision["testing"]["code_classes"]["subjects"]["png_large"]["merged"]["1.0"] == [
        ["c", "d"]]
    groups = decision["rq3"]["medians"][analyze.GROUPS]["png_large"]
    assert groups["tablao"][analyze.GROUPS] == 3
    assert decision["rq3"]["medians"][analyze.PRIMARY]["png_large"]["tablao"][
        analyze.PRIMARY] == 4

    # Without the sides, the code tables say so and nothing runs the parser.
    def unmeasured(*args, **kwargs):
        raise AssertionError("measured the branch sides")

    monkeypatch.setattr(analyze.sides, "measure", unmeasured)
    decision = analyze.decide(tmp_path, resamples=200, measure_sides=False)
    testing = decision["testing"]
    assert testing["sides_check"] is None and testing["code_classes"] is None
    assert testing["novelty"] is None and testing["coverage_gap"] is None
    assert decision["rq3"]["tests"]["fandango"][analyze.GROUPS]["not_compared"] == ["png_large"]
    text = analyze.markdown(decision, None)
    for title in titles[:4] + ["### Code groups within the first k inputs"]:
        assert f"{title}\n\nNot measured (`--no-sides`)." in text


def test_a_seed_without_inputs_is_left_out_of_the_coverage_gap(tmp_path):
    _campaign(tmp_path, seeds=4)
    _write(tmp_path, "p1", "png_large", 3, {
        "tablao": _arm(201, _spread(300)), "tablao-noturns": _arm(150, _skewed(300)),
        "fandango": _arm(0, [])})
    decision = analyze.decide(tmp_path, resamples=200, output=tmp_path / "analysis")
    gap = decision["testing"]["coverage_gap"]["subjects"]["png_large"]
    assert gap["runs"]["fandango"] == 3 and gap["empty"] == {"fandango": 1}
    assert sum(gap["sides"]["pairs"]["fandango"]["inputs"]["30"]) == 3
    assert "- Runs without stored inputs, left out: png_large fandango (1)" in analyze.markdown(
        decision, None)


def test_the_command_line_skips_the_branch_sides(tmp_path, monkeypatch):
    _campaign(tmp_path, seeds=3)
    output = tmp_path / "analysis"
    monkeypatch.setattr(sys, "argv", ["analyze.py", "--campaign", str(tmp_path), "--output",
                                      str(output), "--resamples", "200", "--quiet",
                                      "--no-sides"])
    analyze.main()
    assert "Not measured (`--no-sides`)." in (output / "TABLES.md").read_text()
    assert not (output / "sides").exists()
    monkeypatch.setattr(sys, "argv", sys.argv[:-1] + ["--workers", "2"])
    analyze.main()
    assert (output / "sides/png_large.json.gz").exists()
    decision = json.loads((output / "DECISION.json").read_text())
    assert decision["testing"]["code_classes"]["subjects"]["png_large"]["groups"]["1.0"] == 4
