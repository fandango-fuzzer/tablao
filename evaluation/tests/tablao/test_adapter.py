"""
The GeneticAlgorithm adapter (`tablao`) and the ablation arms.

The adapter runs the partition sampler with every component on; each ablation arm turns one
component off (Tablao without a partition makes the whole specification one class), and each
component can be turned off on its own.
"""

from __future__ import annotations

import inspect
import itertools
import random

import pytest

from fandango.api import Fandango, get_algorithm_class
from fandango.evolution.algorithm.tablao import sampler as sampler_module
from fandango.evolution.algorithm.tablao.resolvers.local import SearchMode
from fandango.evolution.algorithm.tablao.sampler import (
    TablaoAlgorithm,
    PartitionSampler,
)
from fandango.language.parse.parse import parse
from harness.arms import FANDANGO_ARMS, MAIN_ARMS, PAPER, TABLAO_ABLATIONS

_DIGIT = '<digit> ::= "0" | "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9"\n'
SPEC = (
    '<start> ::= <kind> ":" <n> <rest>\n<kind> ::= "a" | "b" | "c"\n<n> ::= <digit>+\n'
    '<rest> ::= "" | "!"\n' + _DIGIT + "where int(<n>) > 3\n"
)
COMPONENTS = ("use_turns", "use_fold", "use_local_search", "use_art", "use_count_weights", "use_pairwise",
              "use_repetitions", "use_presence", "use_optional", "use_slots", "use_forms",
              "use_homogeneous", "use_tokens", "use_cases", "use_members", "use_lift",
              "use_value_turns", "use_families", "use_values", "use_counts",
              "use_run_memory", "use_blocked_turns")


def _outputs(algorithm: str, seed: int, count: int = 30, options: dict | None = None):
    fan = Fandango(SPEC, use_stdlib=False, use_cache=False)
    settings = {"tablao_options": PAPER | (options or {})} if algorithm == "tablao" else {}
    fan.init_population(algorithm=algorithm, random_seed=seed, **settings)
    outputs = []
    for tree in fan.generate_solutions():
        outputs.append(str(tree))
        if len(outputs) == count:
            break
    return outputs


def test_the_adapter_is_registered_with_every_component_on():
    assert get_algorithm_class("tablao") is TablaoAlgorithm
    defaults = inspect.signature(PartitionSampler).parameters
    assert all(defaults[name].default is True for name in COMPONENTS)


def test_outputs_are_reproducible_and_valid():
    first = _outputs("tablao", 3)
    assert first == _outputs("tablao", 3)
    assert all(int(out.split(":")[1].rstrip("!")) > 3 for out in first)


@pytest.mark.parametrize("component", COMPONENTS)
def test_each_component_can_be_turned_off(component: str):
    outputs = _outputs("tablao", 0, count=10, options={component: False})
    assert len(outputs) == 10
    assert all(int(out.split(":")[1].rstrip("!")) > 3 for out in outputs)


def test_each_ablation_arm_turns_one_component_off():
    expected = {
        "tablao-noturns": {"use_turns": False},
        "tablao-nopartition": {"max_classes": 1, "max_modes": 1, "use_value_turns": False},
        "tablao-nofold": {"use_fold": False},
        "tablao-nolocal": {"use_local_search": False},
        "tablao-noart": {"use_art": False},
        "tablao-nocount": {"use_count_weights": False},
        "tablao-nopairwise": {"use_pairwise": False},
        "tablao-norepeat": {"use_repetitions": False},
        "tablao-nopresence": {"use_presence": False},
        "tablao-nooptional": {"use_optional": False},
        "tablao-noslots": {"use_slots": False},
        "tablao-noforms": {"use_forms": False},
        "tablao-nohomogeneous": {"use_homogeneous": False},
        "tablao-notokens": {"use_tokens": False},
        "tablao-nocases": {"use_cases": False},
        "tablao-nomembers": {"use_members": False},
        "tablao-nofamilies": {"use_families": False},
        "tablao-budget16": {"max_classes": 16},
        "tablao-nolift": {"use_lift": False},
        "tablao-novalueturns": {"use_value_turns": False},
        "tablao-budget64": {"max_classes": 64},
        "tablao-novalues": {"use_values": False},
        "tablao-nocounts": {"use_counts": False},
        "tablao-norunmemory": {"use_run_memory": False},
        "tablao-noblockedturns": {"use_blocked_turns": False},
    }
    assert TABLAO_ABLATIONS == expected
    assert FANDANGO_ARMS["tablao"] == ("tablao", PAPER)
    assert FANDANGO_ARMS["fandango"] == ("simple", {})
    assert all(FANDANGO_ARMS[arm] == ("tablao", PAPER | options)
               for arm, options in expected.items())


def test_the_main_arms_form_a_ladder():
    """Each step changes one thing: turns, then the partition, then the construction."""
    assert MAIN_ARMS == ("tablao", "tablao-noturns", "tablao-nopartition", "fandango")
    assert all(arm in FANDANGO_ARMS for arm in MAIN_ARMS)


def test_without_a_partition_the_whole_specification_is_one_class():
    # Three kinds and two constraint modes: six classes with the partition, one without.
    spec = ('<start> ::= <kind> ":" <n>\n<kind> ::= "a" | "b" | "c"\n<n> ::= <digit>+\n'
            + _DIGIT + "where int(<n>) > 5 or int(<n>) < 2\n")
    grammar, constraints = parse(spec, use_stdlib=False, use_cache=False)
    random.seed(0)
    assert PartitionSampler(grammar, constraints).num_classes > 1
    sampler = PartitionSampler(grammar, constraints, **TABLAO_ABLATIONS["tablao-nopartition"])
    assert sampler.num_classes == 1
    outputs = [str(tree) for tree in sampler.generate(20)]
    assert len(set(outputs)) == 20
    # The unsplit disjunction is left to the residual search, which can miss it.
    assert sum(not 2 <= int(out.split(":")[1]) <= 5 for out in outputs) >= 18
    assert {out[0] for out in outputs} == {"a", "b", "c"}


def _algorithm(spec: str, seed: int, options: dict) -> TablaoAlgorithm:
    fan = Fandango(spec, use_stdlib=False, use_cache=False)
    fan.init_population(algorithm="tablao", random_seed=seed, tablao_options=options)
    return fan.fandango


def test_the_paper_setup_runs_the_partition_sampler_alone():
    assert PAPER == {"plain": True}
    algorithm = _algorithm(SPEC, 0, PAPER)
    assert not (algorithm._portfolio or algorithm._grow or algorithm._graft)
    assert algorithm._variants_per_output == 0
    assert algorithm._guide is None


@pytest.mark.parametrize("arm", MAIN_ARMS[:3])
def test_the_paper_setup_adds_no_class_during_a_run(arm: str, monkeypatch):
    # Without `plain` a due growth step adds classes; NoPartition would then have a partition.
    monkeypatch.setattr(sampler_module, "_GROW_EVERY", -1.0)
    algorithm = _algorithm(SPEC, 0, FANDANGO_ARMS[arm][1])
    before = algorithm.sampler.num_classes
    list(itertools.islice(algorithm.generate(), 40))
    assert algorithm.sampler.num_classes == len(algorithm.sampler.labels) == before
    assert arm != "tablao-nopartition" or before == 1


def test_the_paper_setup_always_searches_by_moves():
    mode = _algorithm(SPEC, 0, PAPER).sampler._search_mode
    for _ in range(50):
        mode.note(False)
    assert mode.moves and mode.steps(2000) == 2000
    usual = SearchMode()
    for _ in range(2):
        usual.note(False)
    assert not usual.moves


def test_every_class_has_an_output_before_any_has_a_second():
    algorithm = _algorithm(SPEC, 1, PAPER)
    classes = algorithm.sampler.num_classes
    assert classes > 2
    origins = []
    for _tree in itertools.islice(algorithm.generate(), 2 * classes):
        origins.append(algorithm.sampler.last_class)
    assert sorted(origins[:classes]) == sorted(origins[classes:]) == list(range(classes))
    assert origins[:classes] == origins[classes:]  # one fixed order


def test_a_class_that_missed_has_its_next_turn_before_a_second_output():
    sampler = _algorithm(SPEC, 1, PAPER).sampler
    sampler.rounds, sampler.rounding = 0, True
    for class_ in sampler._classes:
        class_.visits = class_.outputs = 1
    late = sampler._classes[-1]
    late.outputs = 0
    assert sampler._select() is late
    late.visits = 1 + sampler_module._ROUND_MISSES  # its further turns are spent
    assert sampler._select() is not late
