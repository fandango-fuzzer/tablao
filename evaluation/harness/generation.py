#!/usr/bin/env python3
"""Collecting a Fandango arm's outputs for the evaluation.

`collect` runs the generator in a daemon thread with a wall-clock watchdog: Fandango's genetic
algorithm can block on a hard binary constraint without yielding, so the watchdog abandons a
stuck run and returns what was produced. Arms are those of harness/arms.py.
"""
from __future__ import annotations

import dataclasses
import gc
import logging
import random
import resource
import threading
import time
from collections.abc import Callable

from fandango.api import Fandango

from harness.arms import FANDANGO_ARMS


# Headroom below the memory ceiling at which a run stops: at the ceiling itself an allocation
# can fail inside a C extension, which aborts the process instead of raising MemoryError.
MEMORY_HEADROOM = 128 << 20


def _address_space() -> int | None:
    """The process's virtual memory size in bytes (what RLIMIT_AS bounds); None where /proc is
    missing."""
    try:
        with open("/proc/self/statm") as statm:
            return int(statm.read().split()[0]) * resource.getpagesize()
    except (OSError, ValueError, IndexError):
        return None


def _init_population(fan: Fandango, arm: str, seed: int) -> None:
    algorithm, options = FANDANGO_ARMS[arm]
    settings = {"tablao_options": options} if options else {}
    fan.init_population(algorithm=algorithm, random_seed=seed, **settings)


@dataclasses.dataclass
class Collection:
    """What `collect` returns.

    `setup_seconds` is the generator's construction, `collection_seconds` the time on the
    budget clock, from the end of setup until generation stopped. The clock counts generation
    only: the oracle's validation of each output is timed apart and left off it. `times[i]` is
    the clock time at which valid output i arrived and `arrivals[j]` that of output j, valid or
    not, so that a run can be cut at any time or at any number of valid outputs. `trees[i]` is
    valid output i's derivation tree, or None beyond the run's `keep_trees`.
    `generator_classes[i]` is the index of Tablao's class that produced valid output i (None
    for other arms). `inference` is Tablao's inference report as a dictionary. `error` is why
    the generator could not be constructed or stopped generating early, if it raised.
    """

    trees: list
    raws: list[bytes]
    generated: int
    setup_seconds: float
    collection_seconds: float
    times: list[float]
    generator_classes: list[int | None]
    class_labels: list[str] | None
    inference: dict | None
    error: str | None = None
    arrivals: list[float] = dataclasses.field(default_factory=list)


def collect(spec_path: str, arm: str, seed: int, limit_s: float,
            validate: Callable[[bytes], bool], target: int | None = None,
            budget: float | None = None, keep_trees: int | None = None,
            memory_limit: int | None = None) -> Collection:
    """Generate valid outputs until `target` of them (P1) or, with no target, for `limit_s`
    seconds (P2). With both `target` and `budget`, generate until there are `target` valid
    outputs and `budget` seconds have passed, so that one run gives both: its first `target`
    valid outputs, and its outputs of the first `budget` seconds. `limit_s` bounds every run.

    Setup is startup, not generation: constructing the generator (Tablao's inference,
    Fandango's algorithm) is timed as `setup_seconds`, reported separately and not charged to
    any budget. The budget clock starts when setup ends and counts generation only: an output
    is validated as it arrives, off the clock. Specification parsing is outside both. Invalid
    outputs are counted, not kept, and only the first `keep_trees` valid outputs keep their
    derivation tree (all if None): a long run of a fast generator would otherwise hold tens of
    thousands of trees, and the metrics read the trees of the first outputs only. A generator that cannot be constructed
    (Tablao without folding finds no feasible TGA32 class) yields an empty collection with the
    reason in `error`, so the arm counts as delivering nothing instead of failing the unit. A
    generator that raises while generating, out of memory for one, keeps what it delivered
    until then, also with the reason in `error`; so does a run whose process comes within
    `MEMORY_HEADROOM` of `memory_limit` (the arm's ceiling, in bytes), which stops there.
    The generator is released before the collection is returned.
    """
    random.seed(seed)
    with open(spec_path) as fan_file:
        fan = Fandango(fan_file, logging_level=logging.CRITICAL)
    setup_start = time.perf_counter()
    try:
        _init_population(fan, arm, seed)
    except Exception as exc:
        return Collection([], [], 0, time.perf_counter() - setup_start, 0.0, [], [], None, None,
                          error=f"{type(exc).__name__}: {exc}")
    start = time.perf_counter()  # the budget clock
    setup = start - setup_start
    sampler = getattr(fan.fandango, "sampler", None)
    labels = list(sampler.labels) if hasattr(sampler, "labels") else None
    report = getattr(sampler, "inference", None)
    paused = [0.0]  # validation, off the clock

    def clock() -> float:
        return time.perf_counter() - start - paused[0]

    # (tree, raw, arrival on the clock, generator class) per output kept so far.
    kept: list[tuple] = []
    arrivals: list[float] = []
    stopped: list[str] = []
    done = threading.Event()
    halt = threading.Event()  # the watchdog's request to stop at the memory ceiling

    def run() -> None:
        try:
            valid = 0
            for tree in fan.generate_solutions():
                origin = getattr(sampler, "last_class", None)
                try:
                    raw = tree.to_bytes()
                except Exception:
                    continue
                arrival = clock()
                arrivals.append(arrival)
                began = time.perf_counter()
                ok = validate(raw)
                paused[0] += time.perf_counter() - began
                if ok:
                    keep = keep_trees is None or valid < keep_trees
                    kept.append((tree if keep else None, raw, arrival, origin))
                    valid += 1
                now = clock()
                if halt.is_set() or now >= limit_s or (
                        target is not None and valid >= target
                        and (budget is None or now >= budget)):
                    break
        except Exception as exc:
            stopped.append(f"generation stopped early: {type(exc).__name__}: {exc}")
            print(f"    [{arm}] {stopped[0]}")
        finally:
            done.set()

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    # The watchdog: Fandango can block without yielding. It reads the generation clock, and a
    # run stuck inside one validation is bounded by the arm process's own timeout.
    while not done.wait(0.25):
        if clock() >= limit_s + 2.0:
            break
        size = _address_space() if memory_limit else None
        if size is not None and size >= memory_limit - MEMORY_HEADROOM:
            stopped.append(f"memory ceiling reached at {clock():.1f} s ({size >> 20} MB)")
            print(f"    [{arm}] {stopped[0]}")
            halt.set()
            done.wait(10.0)  # the generator stops at its next output
            break
    collection = clock()
    outputs = list(kept)  # a stuck worker may still append; work on a snapshot
    arrived = list(arrivals)
    # Tablao can add classes while it runs; their names stand after the first ones.
    labels = list(sampler.labels) if labels is not None else None
    if done.is_set():
        # Release the generator (Fandango's population, Tablao's classes) before the caller
        # computes metrics, which an arm out of memory could not otherwise do.
        fan = sampler = worker = None
        kept.clear()
        gc.collect()
    return Collection(
        trees=[o[0] for o in outputs], raws=[o[1] for o in outputs], generated=len(arrived),
        setup_seconds=setup, collection_seconds=collection, times=[o[2] for o in outputs],
        generator_classes=[o[3] for o in outputs], class_labels=labels,
        inference=dataclasses.asdict(report) if dataclasses.is_dataclass(report) else None,
        error=stopped[0] if stopped else None, arrivals=arrived,
    )
