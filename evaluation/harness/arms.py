"""The arms of the evaluation and how each one runs.

    tablao               language-based partition testing as in the paper (`--algorithm tablao` with `PAPER`)
    tablao-<component>   Tablao with one component off (the ablations, `TABLAO_ABLATIONS`)
    fandango             Fandango 1.3.2's evolutionary algorithm (`--algorithm simple`)

The main arms (`MAIN_ARMS`) compare three configurations and a search baseline: Tablao;
Tablao without turns (`tablao-noturns`), whose inferred classes are drawn by chance; Tablao
without a partition (`tablao-nopartition`), whose construction treats the whole
specification as one class; and Fandango.

Every arm runs inside Fandango on the subject's one specification.
"""

from __future__ import annotations

# The algorithm the paper describes: the partition, turns, and adaptive random testing inside each
# class. The engine can do more, which the paper does not describe and every Tablao arm runs
# without (`plain`): Fandango's genetic search, grafts and a guide towards unused grammar options,
# edited copies of earlier outputs, classes added during the run, and whole files drawn anew in
# the place of a local search.
PAPER: dict = {"plain": True}
# Tablao without one component: arm name -> `PartitionSampler` options.
TABLAO_ABLATIONS: dict[str, dict] = {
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
# Arms that run inside Fandango: arm name -> (`--algorithm`, options).
FANDANGO_ARMS: dict[str, tuple[str, dict]] = {
    "tablao": ("tablao", PAPER),
    **{arm: ("tablao", PAPER | options) for arm, options in TABLAO_ABLATIONS.items()},
    "fandango": ("simple", {}),
}
ARMS: tuple[str, ...] = tuple(FANDANGO_ARMS)
# Tablao and its three baselines, which every stage runs, listed as: Tablao
# without turns, Tablao without a partition and Fandango.
MAIN_ARMS: tuple[str, ...] = ("tablao", "tablao-noturns", "tablao-nopartition", "fandango")
