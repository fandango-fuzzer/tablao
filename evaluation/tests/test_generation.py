"""The collector of the Fandango arms (harness/generation.py): setup is not part of a budget."""

from __future__ import annotations

import time

import pytest

from harness import generation

SPEC = """
<start> ::= <bit>{1,12}
<bit> ::= "0" | "1"
"""
SETUP_DELAY = 1.5  # longer than the budget: under a clock that included setup, nothing would run
LIMIT = 1.0


@pytest.fixture
def slow_setup(monkeypatch):
    """The generator's construction takes `SETUP_DELAY` seconds longer than it does."""
    construct = generation._init_population

    def slow(*args):
        time.sleep(SETUP_DELAY)
        construct(*args)

    monkeypatch.setattr(generation, "_init_population", slow)


@pytest.mark.parametrize("arm", ["tablao", "fandango"])
@pytest.mark.parametrize("target", [None, 5], ids=["time", "inputs"])
def test_a_slow_setup_does_not_shorten_the_budget(tmp_path, slow_setup, arm, target):
    spec = tmp_path / "bits.fan"
    spec.write_text(SPEC)
    run = generation.collect(str(spec), arm, 0, LIMIT, lambda raw: True, target=target)
    assert run.error is None and run.setup_seconds >= SETUP_DELAY
    # The budget starts when setup ends: the time protocol runs its whole budget and the inputs
    # protocol reaches its target, both after a setup longer than the budget.
    if target is None:
        assert LIMIT <= run.collection_seconds < LIMIT + 3.0 and run.raws
    else:
        assert len(run.raws) == target
    # Arrivals count from the end of setup.
    assert run.times == sorted(run.times)
    assert 0.0 <= run.times[0] < SETUP_DELAY and run.times[-1] <= run.collection_seconds


def _slow_oracle(raw: bytes) -> bool:
    time.sleep(0.05)
    return raw.endswith(b"1")


def test_validation_is_off_the_clock(tmp_path):
    spec = tmp_path / "bits.fan"
    spec.write_text(SPEC)
    began = time.perf_counter()
    run = generation.collect(str(spec), "fandango", 0, 30.0, _slow_oracle, target=20)
    wall = time.perf_counter() - began
    # Validating the outputs took at least 20 x 0.05 s of the wall clock and none of the budget.
    assert len(run.raws) == 20 and run.generated >= 20 and wall >= 1.0
    assert run.collection_seconds < 0.5 * wall
    assert all(raw.endswith(b"1") for raw in run.raws)


def test_one_run_gives_the_target_and_the_budget(tmp_path):
    spec = tmp_path / "bits.fan"
    spec.write_text(SPEC)
    run = generation.collect(str(spec), "tablao", 0, 30.0, lambda raw: True, target=5,
                             budget=LIMIT)
    # It reached the target early and went on until the budget had passed.
    assert len(run.raws) > 5 and LIMIT <= run.collection_seconds < LIMIT + 3.0
    assert run.times[4] < LIMIT and run.times == sorted(run.times)
    # Every output's arrival is kept, valid or not, on the same clock.
    assert len(run.arrivals) == run.generated >= len(run.raws)
    assert set(run.times) <= set(run.arrivals) and run.arrivals == sorted(run.arrivals)


def test_only_the_first_trees_are_kept(tmp_path):
    spec = tmp_path / "bits.fan"
    spec.write_text(SPEC)
    run = generation.collect(str(spec), "fandango", 0, 30.0, lambda raw: raw.endswith(b"1"),
                             target=20, keep_trees=5)
    # Every valid output keeps its bytes and arrival; only the first five keep a tree.
    assert len(run.raws) == len(run.trees) == 20 and all(r.endswith(b"1") for r in run.raws)
    assert all(t is not None for t in run.trees[:5]) and all(t is None for t in run.trees[5:])
    assert [t.to_bytes() for t in run.trees[:5]] == run.raws[:5]


def test_the_constraints_of_a_tablao_run_remember_few_checked_trees():
    import gc
    import logging

    from fandango.api import Fandango
    from fandango.constraints.constraint import Constraint
    from fandango.evolution.algorithm.tablao.caches import CACHE_ENTRIES, FitnessCache

    # An entry keeps the tree it checked alive through its failing trees: with Fandango's 10,000
    # entries per constraint, a long run would hold thousands of candidates (gigabytes on BMP).
    # Other tests of the same process leave constraints with Fandango's caches behind.
    others = [c for c in gc.get_objects() if isinstance(c, Constraint)]
    known = {id(c) for c in others}
    fan = Fandango(SPEC + "where int(str(<start>)[0]) == 1\n", logging_level=logging.CRITICAL)
    fan.init_population(algorithm="tablao", random_seed=0)
    for _, _tree in zip(range(60), fan.generate_solutions()):
        pass
    sampler = fan.fandango.sampler
    used = [c.cache for c in gc.get_objects()
            if isinstance(c, Constraint) and id(c) not in known and len(c.cache)]
    assert sampler is not None and used
    assert all(isinstance(cache, FitnessCache) and len(cache) <= CACHE_ENTRIES for cache in used)


@pytest.mark.parametrize("arm", ["tablao", "fandango"])
def test_generation_with_caches_smaller_than_a_population(tmp_path, monkeypatch, arm):
    # Fandango's evaluator reads its population's fitness from a cache; an entry the cache
    # dropped is evaluated again.
    monkeypatch.setenv("FANDANGO_CACHE_SIZE", "2")
    spec = tmp_path / "bits.fan"
    spec.write_text(SPEC + "where int(str(<start>)[0]) == 1\n")
    run = generation.collect(str(spec), arm, 0, 60.0, lambda raw: raw.startswith(b"1"),
                             target=40)
    assert run.error is None and len(run.raws) == 40
