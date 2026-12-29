"""The analyses of the per-input branch sides (scripts/classcode.py) on small synthetic runs."""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import classcode  # noqa: E402


def _subject(runs, inputs, name="s"):
    """A cache of scripts/sides.py: runs are (seed, arm, [(sha1, label, size), ...]), inputs
    map sha1 to its sides (bucket 0) or to [[side, bucket], ...] pairs."""
    pairs = {sha1: None if sides is None else
             [list(s) if isinstance(s, (list, tuple)) else [s, 0] for s in sides]
             for sha1, sides in inputs.items()}
    return {"subject": name, "sides": [], "inputs": pairs, "check": [],
            "runs": [{"seed": seed, "arm": arm, "sha1": [h for h, _l, _s in rows],
                      "labels": [label for _h, label, _s in rows],
                      "sizes": [size for _h, _l, size in rows]} for seed, arm, rows in runs]}


def _run(labels, new, subject="s", seed=0, arm="fandango", sizes=None):
    return {"subject": subject, "seed": seed, "arm": arm, "labels": list(labels),
            "sizes": list(sizes or [1] * len(labels)), "new": list(new)}


# --- new outcomes -----------------------------------------------------------------------------

def test_new_flags_count_sides_or_side_buckets_no_earlier_input_reached():
    data = _subject([(0, "tablao", [("a", "x", 1), ("b", "x", 1), ("c", "y", 1), ("d", "y", 1)])],
                    {"a": [(0, 0), (1, 0)], "b": [(0, 1)], "c": [(1, 0)], "d": None})
    run = data["runs"][0]
    assert classcode.new_flags(data, run, "sides") == [True, False, False, False]
    assert classcode.new_flags(data, run, "buckets") == [True, True, False, False]
    assert classcode.new_counts(data, run, "buckets") == [2, 1, 0, 0]
    with pytest.raises(ValueError):
        classcode.new_flags(data, run, "lines")


# --- class novelty ----------------------------------------------------------------------------

def test_class_novelty_neighbours_skip_unlabelled_inputs_and_input_one():
    """First-of-class inputs always reach new code and repeats never; unlabelled inputs do,
    and would turn the repeat rates to 1 if they counted as repeats."""
    labels = ["a", "a", None, "b", None, "b", "c", "c", None, "d", "d"]
    new = [True, False, True, True, True, False, True, False, True, True, False]
    runs = [_run(labels, new, seed=s) for s in range(3)]
    result = classcode.class_novelty(runs, after=6, resamples=50)
    every = result["pooled"]["all"]
    # b at 4 (repeats 2 and 6), c at 7 (6 and 8), d at 10 (8 and 11); a at 1 is input 1.
    assert every["triples"] == 9
    assert (every["first"], every["repeat_before"], every["repeat_after"]) == (1.0, 0.0, 0.0)
    assert every["rr_before"] == math.inf
    assert every["discordant_before"] == [9, 0] and every["discordant_after"] == [9, 0]
    assert every["runs_before"] == [3, 0, 0]
    assert every["p_runs_before"] == pytest.approx(0.25)
    # After input 6, only c and d.
    assert result["pooled"]["late"]["triples"] == 6
    assert result["arms"]["fandango"]["identified"]


def test_class_novelty_holm_over_subjects():
    """The run sign test over 5 and 3 runs that all favour first-of-class inputs: p 1/16 and
    1/4, Holm 1/8 and 1/4."""
    labels, new = ["a", "a", "b", "b"], [True, False, True, False]
    runs = ([_run(labels, new, "one", s) for s in range(5)]
            + [_run(labels, new, "two", s) for s in range(3)])
    result = classcode.class_novelty(runs, resamples=20)
    assert result["subjects"]["one"]["all"]["p_runs_before"] == pytest.approx(1 / 16)
    assert result["subjects"]["one"]["holm"]["runs"] == pytest.approx(1 / 8)
    assert result["subjects"]["two"]["holm"]["runs"] == pytest.approx(1 / 4)


def test_mantel_haenszel_odds_and_risk_ratios_by_hand():
    """Bin 2-5: a, b, c, d = 1, 1, 1, 1; bin 6-10: 2, 0, 1, 2. OR (1/4 + 4/5) / (1/4) = 4.2,
    RR (2/4 + 6/5) / (2/4 + 2/5) = 17/9, CMH z 0.8 / sqrt(1/3 + 0.36)."""
    labels = ["x", "a", "a", "b", "x", "c", "c", "d", "d", "a"]
    new = [True, True, True, False, False, True, True, True, False, False]
    result = classcode.class_novelty([_run(labels, new)], resamples=20)
    mh = result["pooled"]["mh"]
    assert mh["or"] == pytest.approx(4.2)
    assert mh["rr"] == pytest.approx(17 / 9)
    assert mh["z"] == pytest.approx(0.8 / math.sqrt(1 / 3 + 0.36))
    assert (mh["strata"], mh["informative"]) == (2, 2)
    # The bootstrap of a single seed resamples the same run: its interval is the estimate.
    assert mh["or_interval"] == pytest.approx([4.2, 4.2])
    # Seeded: the same seed gives the same numbers.
    again = classcode.class_novelty([_run(labels, new)], resamples=20)
    assert again == result


def test_size_record_strata_remove_an_effect_that_is_all_size():
    """New code exactly when the input is the largest so far, and first-of-class inputs mostly
    are: OR 7 and RR 3 over position strata, no association within size-record strata."""
    labels = ["x", "a", "x", "b", "a", "c", "c", "d", "x", "e"]
    sizes = [10, 20, 5, 30, 1, 40, 50, 2, 3, 60]
    record = [True, True, False, True, False, True, True, False, False, True]
    result = classcode.class_novelty([_run(labels, record, sizes=sizes)], resamples=20)
    assert result["pooled"]["mh"]["or"] == pytest.approx(7.0)
    assert result["pooled"]["mh"]["rr"] == pytest.approx(3.0)
    assert result["pooled"]["mh_size"]["rr"] == pytest.approx(1.0)
    assert result["pooled"]["mh_size"]["or"] is None


def test_mismatched_seed_null_equals_observed_under_one_schedule():
    """Every seed has the same class sequence: pairing one seed's classes with another's
    outcomes reproduces the observed sums."""
    labels = ["a", "b", "a", "c", "b", "d", "a", "e", "c", "f", "a", "b"]
    rng = random.Random(3)
    runs = [_run(labels, [rng.random() < 0.5 for _ in labels], seed=s) for s in range(4)]
    result = classcode.class_novelty(runs, resamples=200)
    observed = result["pooled"]["mh"]["or"]
    mismatched = result["pooled"]["mismatched"]
    assert observed is not None and 0 < observed < math.inf
    assert mismatched["median"] == pytest.approx(observed)
    assert mismatched["interval"] == pytest.approx([observed, observed])
    assert mismatched["mean"] == pytest.approx(observed)


def test_late_outcomes_against_the_fine_bin_expectation():
    """After input 3, inputs 4 (first, 2 new outcomes) and 5 (repeat, 1) share bin 4-5: 2 of 3
    outcomes by first-of-class inputs, 1.5 of 3 expected from half the inputs being first."""
    run = {**_run(["a", "a", "a", "b", "a"], [True, False, False, True, True]),
           "fresh": [1, 0, 0, 2, 1]}
    late = classcode.class_novelty([run], after=3, resamples=10)["pooled"]["late_outcomes"]
    assert late["outcomes"] == 3
    assert late["first"] == pytest.approx(2 / 3)
    assert late["expected"] == pytest.approx(0.5)
    assert late["first_inputs"] == pytest.approx(0.5)


# --- coverage gap -----------------------------------------------------------------------------

def _gap_subject():
    """Tablao's 1-byte inputs reach one side each; Tablao without turns' 10-byte inputs reach
    two sides, then one more."""
    rows_t = [("t1", "a", 1), ("t2", "b", 1), ("t3", "c", 1)]
    rows_n = [("n1", "a", 10), ("n2", "a", 10)]
    return _subject([(seed, arm, rows) for seed in (0, 1)
                     for arm, rows in (("tablao", rows_t), ("tablao-noturns", rows_n))],
                    {"t1": [0], "t2": [1], "t3": [2], "n1": [0, 1], "n2": [3]})


def test_coverage_gap_curves_means_and_equal_bytes():
    result = classcode.coverage_gap({"s": _gap_subject()}, {"s": 2})
    row = result["subjects"]["s"]["sides"]
    assert row["union"] == 4
    assert row["curves"]["tablao"][:4] == [0.25, 0.5, 0.75, 0.75]
    assert row["curves"]["tablao-noturns"][:3] == [0.5, 0.75, 0.75]
    gaps = row["gaps"]["tablao-noturns"]
    assert gaps["inputs"]["at"]["1"] == pytest.approx(-0.25)
    assert gaps["inputs"]["at"]["k"] == pytest.approx(-0.25)
    assert gaps["inputs"]["at"]["300"] == pytest.approx(0.0)
    assert gaps["inputs"]["mean"]["1-k"] == pytest.approx(-0.25)
    assert gaps["inputs"]["mean"]["1-10"] == pytest.approx(-0.05)
    # Within the 10 bytes of the baseline's first input, Tablao's run takes all three.
    assert gaps["bytes"]["at"]["1"] == pytest.approx(0.25)
    assert gaps["bytes"]["at"]["5"] == pytest.approx(0.0)
    assert row["pairs"]["tablao-noturns"]["inputs"]["1"] == [0, 2, 0]
    assert row["pairs"]["tablao-noturns"]["bytes"]["1"] == [2, 0, 0]
    assert result["subjects"]["s"]["size_k"] == {"tablao": 1, "tablao-noturns": 10}
    assert "fandango" not in row["gaps"]
    summary = result["summary"]["sides"]["inputs"]["tablao-noturns"]
    assert (summary["1"]["ahead"], summary["1"]["behind"], summary["1"]["tied"]) == (0, 1, 0)
    assert summary["300"]["tied"] == 1
    assert summary["1"]["pairs"] == {"wins": 0, "losses": 2, "ties": 0, "p": 0.5}
    assert result["summary"]["sides"]["bytes"]["tablao-noturns"]["1"]["ahead"] == 1
    # Every side is in bucket 0 here, so the buckets give the same shares.
    assert result["subjects"]["s"]["buckets"]["curves"] == row["curves"]


def test_coverage_gap_against_every_baseline_of_the_ladder():
    """Tablao without a partition's runs, the same inputs as Tablao without turns', give the
    same gap; both leave the class to chance."""
    subject = _gap_subject()
    subject["runs"] += [{**run, "arm": "tablao-nopartition"} for run in subject["runs"]
                        if run["arm"] == "tablao-noturns"]
    row = classcode.coverage_gap({"s": subject}, {"s": 2})["subjects"]["s"]["sides"]
    assert list(row["gaps"]) == ["tablao-noturns", "tablao-nopartition"]
    assert row["gaps"]["tablao-nopartition"] == row["gaps"]["tablao-noturns"]
    assert classcode.BASELINES == ("tablao-noturns", "tablao-nopartition", "fandango")
    assert set(classcode.CHANCE) == set(classcode.BASELINES)


# --- missed code and missed classes -----------------------------------------------------------

def test_class_attribution_its_exact_null_and_the_counterfactual():
    """Classes reach a: {0, 1}, b: {1}, c: {2, 3}. Fandango's seed 0 produces a within k = 2
    and lacks {1, 2, 3}: only c reaches 2 and 3. Its counterfactual pool, seed 1, holds a1 again
    (a duplicate of its prefix, left out), a3 and c1."""
    data = _subject([(0, "fandango", [("a1", "a", 1), ("a2", "a", 1), ("b1", "b", 1)]),
                     (1, "fandango", [("c1", "c", 1), ("a1", "a", 1), ("a3", "a", 1)])],
                    {"a1": [0], "a2": [0], "b1": [1], "c1": [2, 3], "a3": [0, 1]})
    result = classcode.class_attribution({"s": data}, {"s": 2}, draws=50)
    first, second = result["subjects"]["s"]["runs"]
    assert (first["lacked"], first["attributed"], first["classes"]) == (3, 2, 1)
    # All three one-class sets: a gives 2, b 2, c 1.
    assert first["null"] == pytest.approx(5 / 3)
    assert first["recovered_missing"] == pytest.approx(2 / 3)
    assert first["recovered_seen"] == pytest.approx(1 / 3)
    assert (second["lacked"], second["attributed"], second["null"]) == (1, 0, 0.0)
    # Its pool, seed 0 without a1: b1 recovers side 1, a2 (the only seen class) nothing.
    assert (second["recovered_missing"], second["recovered_seen"]) == (1.0, 0.0)
    arm = result["subjects"]["s"]["arms"]["fandango"]
    assert (arm["lacked"], arm["attributed"], arm["share"]) == (4, 2, 0.5)
    assert arm["null"] == pytest.approx(5 / 12)
    assert result["arms"]["fandango"]["chance"]


# --- declared classes in the parser's code ----------------------------------------------------

def _code_subject():
    """Classes A and B reach the same sides; C, D and E others. E's two inputs share seed 0, D
    has one input, and `both` is in both seeds, so no input of another seed is a candidate."""
    rows = {0: [("x1", "A", 5), ("y1", "B", 5), ("z1", "C", 7), ("v1", "E", 9), ("v2", "E", 9),
                ("both", "C", 7)],
            1: [("x2", "A", 5), ("y2", "B", 5), ("z2", "C", 7), ("w2", "D", 3), ("both", "C", 7)]}
    return _subject([(seed, "tablao", r) for seed, r in rows.items()],
                    {"x1": [0, 1], "y1": [0, 1], "x2": [0, 1], "y2": [0, 1], "z1": [5], "z2": [5],
                     "both": [5], "w2": [7], "v1": [9], "v2": [9]})


def test_code_classes_cross_seed_neighbours_separability_and_groups():
    result = classcode.code_classes({"s": _code_subject()}, seeds=(0, 1), inputs=10, k_of={"s": 3})
    entry = result["subjects"]["s"]
    assert (entry["items"], entry["classes"], entry["no_candidate"]) == (10, 5, 1)
    # Of the 9 queries, C's two are right and the four of A and B are ties between A and B; E's
    # same-seed twins are no neighbours (they would make E right), D has none of its class.
    assert entry["queries"] == 9
    assert 2 / 9 <= entry["accuracy"] <= 6 / 9
    assert (entry["pairs"], entry["separable_pairs"], entry["separable_classes"]) == (10, 9, 3)
    assert entry["groups"] == {"1.0": 4, "1.1": 4}
    assert entry["merged"]["1.0"] == [["A", "B"]]
    assert entry["group_of"]["1.0"]["B"] == "A"
    # Seed 0's first three inputs are A, B and C: two groups, three classes.
    first = entry["runs"][0]
    assert (first["groups@k"], first["classes@k"]) == (2, 3)
    assert first["groups_first"]["1.0"] == [1, 3, 4]
    assert classcode.code_classes({"s": _code_subject()}, seeds=(0, 1), inputs=10) \
        == classcode.code_classes({"s": _code_subject()}, seeds=(0, 1), inputs=10)


def test_code_classes_excludes_seeds_outside_the_scope():
    entry = classcode.code_classes({"s": _code_subject()}, seeds=(0,), inputs=3)["subjects"]["s"]
    assert (entry["items"], entry["queries"]) == (3, 0)
    assert entry["accuracy"] is None


def test_nothing_to_analyse_gives_empty_results():
    """No runs; and a subject where only Fandango ran (no comparison) or delivered nothing."""
    assert classcode.class_novelty([])["pooled"] is None
    data = _subject([(0, "fandango", [("a", "x", 1)]), (0, "tablao", [])], {"a": [0]})
    gap = classcode.coverage_gap({"s": data}, {"s": 1})["subjects"]["s"]
    assert gap["runs"] == {"fandango": 1} and gap["sides"]["gaps"] == {}
    assert gap["empty"] == {"tablao": 1}
    assert classcode.code_classes({"s": data}, seeds=(1,))["subjects"]["s"]["items"] == 0
    assert classcode.class_attribution({"s": data}, {"s": 1})["arms"]["fandango"]["share"] is None


def test_one_nn_ties_go_to_the_majority_then_to_a_seeded_random_class():
    rng = random.Random(0)
    assert classcode._predict([0, 1, 2], ["A", "B", "B"], rng) == "B"
    picks = {classcode._predict([0, 1], ["A", "B"], rng) for _ in range(50)}
    assert picks == {"A", "B"}
    # Size: the nearest sizes among other seeds, both when equidistant.
    queries = classcode._size_queries([10, 8, 12], [{0}, {1}, {1}])
    assert [(i, sorted(n)) for i, n in queries] == [(0, [1, 2]), (1, [0]), (2, [0])]
