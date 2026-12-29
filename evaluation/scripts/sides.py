#!/usr/bin/env python3
"""Each stored input's own branch sides in the subject's parser, measured once and cached.

For every subject of a campaign stage (scripts/campaign.py's p1), every unit and main arm, the
first `--inputs` stored inputs run one at a time through the subject's instrumented parser
(`FormatSpec.branch_counts`): the branch sides each input takes, and how often, in AFL's
hit-count buckets (`harness.c_coverage.afl_bucket`). A distinct input (the sha1 of its bytes)
is measured once, and the measurements are cached per subject, so a re-run after more seeds
arrive measures only the new inputs; an input whose measurement failed is measured again. The
analyses of scripts/classcode.py read the result, and scripts/analyze.py runs it. Usage:

    .venv/bin/python scripts/sides.py results/campaign/p1 --cache results/campaign/analysis/sides \\
        --workers 9 [--seeds 0-29] [--inputs 300]

A subject's data (`measure`; cached in `<cache>/<subject>.json.gz`):

    subject   the subject
    harness   the sha256 of its instrumented parser: a cache of another build is not reused
    record_harness
              the sha256 of the parsers the units' records were measured with; the check
              below compares like with like only where that is `harness` alone
    sides     the branch sides its inputs take (harness.c_coverage.Branch), sorted; an input
              names a side by its index here
    inputs    sha1 -> the input's [side index, bucket] pairs, None where its measurement
              failed; held compactly (`Inputs`), read through `plain` and `bucketed`
    runs      per unit and arm, in seed order: {"seed", "arm", "sha1", "labels", "sizes"}, per
              input its sha1, declared class (None: no declared one) and size in bytes
    check     per run and prefix n of its record's `coverage_at` within the inputs measured:
              {"seed", "arm", "n", "sides": the branch sides of the run's first n inputs
              together, "branches": the record's}; `mismatches` lists those that differ (XML's
              sides lie above its summary counts by design, see `_export_branches`; 87 TAR
              prefixes in the checked-in run differ by one side)
    failures  sha1 -> why the measurement failed, for the inputs measured in this call

The cache keeps every input it ever measured; `measure` returns the inputs and sides of the
runs asked for alone. In the file an input's pairs are the base64 of `_pack`.
"""
from __future__ import annotations

import argparse
import base64
import functools
import gzip
import hashlib
import json
import os
import sys
import time
from array import array
from collections.abc import Container, Iterable, Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from harness import formats  # noqa: E402
from harness.arms import MAIN_ARMS  # noqa: E402
from harness.c_coverage import Branch, afl_bucket  # noqa: E402
from harness.formats.base import sha256  # noqa: E402

# Seconds between two saves of a subject's cache while its inputs are measured.
CHECKPOINT = 600
# The version of what one input's measurement holds (the scope and identity of a branch side in
# harness.c_coverage, the hit-count buckets): a cache of another version is not reused.
MEASUREMENT = 1


# --- one input --------------------------------------------------------------------------------

@functools.cache
def _spec(name: str):
    return formats.load(name)


def declared(spec, raw: bytes) -> str | None:
    """An input's declared class: the labeller's label if it is one of the spec's classes, None
    if it is not. A labeller that fails raises: a missing dependency must stop the analysis,
    not leave every input without a class."""
    try:
        label = spec.class_of(raw)
    except Exception as error:
        error.add_note(f"labelling a {len(raw)}-byte input of {spec.name}")
        raise
    return str(label) if label in spec.classes else None


def _buckets(spec, raw: bytes) -> dict[Branch, int]:
    """The AFL bucket of each branch side one input takes."""
    return {side: afl_bucket(count) for side, count in spec.branch_counts([raw]).items()
            if count > 0}


# --- the compact form of an input's pairs -----------------------------------------------------

def _pack(indices: Iterable[int], buckets: bytes) -> bytes:
    """An input's pairs, sorted by side: the side indices as unsigned 32-bit little-endian
    integers, then one byte per bucket."""
    packed = array("I", indices)
    if sys.byteorder == "big":
        packed.byteswap()
    return packed.tobytes() + buckets


def _unpack(blob: bytes) -> tuple[array, bytes]:
    """The side indices and the buckets of `_pack`."""
    count = len(blob) // 5
    indices = array("I")
    indices.frombytes(blob[:4 * count])
    if sys.byteorder == "big":
        indices.byteswap()
    return indices, blob[4 * count:]


class Inputs(Mapping):
    """The inputs' measurements by sha1, packed (`_pack`): an input's [side index, bucket]
    pairs take five bytes each instead of a list each (a subject's final pass holds tens of
    millions). Reading one gives its pairs, or None where the measurement failed."""

    def __init__(self, blobs: dict[str, bytes | None]):
        self.blobs = blobs

    def __getitem__(self, sha1: str) -> list[list[int]] | None:
        blob = self.blobs[sha1]
        if blob is None:
            return None
        indices, buckets = _unpack(blob)
        return [[index, bucket] for index, bucket in zip(indices, buckets)]

    def __iter__(self) -> Iterator[str]:
        return iter(self.blobs)

    def __len__(self) -> int:
        return len(self.blobs)


def _pairs(data: dict, sha1: str):
    """An input's measurement: packed, a list of [side index, bucket] pairs, or None."""
    inputs = data["inputs"]
    return inputs.blobs[sha1] if isinstance(inputs, Inputs) else inputs[sha1]


def plain(data: dict, sha1: str) -> frozenset[int]:
    """The branch sides (indices into data["sides"]) one input takes; none where its
    measurement failed."""
    pairs = _pairs(data, sha1)
    if pairs is None:
        return frozenset()
    if isinstance(pairs, bytes):
        return frozenset(_unpack(pairs)[0])
    return frozenset(index for index, _ in pairs)


def bucketed(data: dict, sha1: str) -> frozenset[tuple[int, int]]:
    """The (side index, AFL bucket) pairs one input takes; none where its measurement
    failed."""
    pairs = _pairs(data, sha1)
    if pairs is None:
        return frozenset()
    if isinstance(pairs, bytes):
        return frozenset(zip(*_unpack(pairs)))
    return frozenset((index, bucket) for index, bucket in pairs)


def mismatches(data: dict) -> list[dict]:
    """The checks whose sides differ from the record's branches."""
    return [entry for entry in data["check"] if entry["sides"] != entry["branches"]]


# --- the cache --------------------------------------------------------------------------------

def _harness(spec) -> str | None:
    """The sha256 of the subject's instrumented parser, None where it is not built."""
    path = getattr(spec, "harness_path", None)
    return sha256(Path(path)) if path is not None and Path(path).is_file() else None


def _load(path: Path, harness: str | None) -> tuple[list[Branch], dict[str, bytes | None]]:
    """A subject's cached sides and inputs; none without a cache, for another build or for
    another version of the measurement."""
    if not path.exists():
        return [], {}
    with gzip.open(path, "rt") as stream:
        cached = json.load(stream)
    if cached.get("harness") != harness or cached.get("measurement") != MEASUREMENT:
        return [], {}
    return ([Branch(*fields) for fields in cached["sides"]],
            {sha1: None if text is None else base64.b64decode(text)
             for sha1, text in cached["inputs"].items()})


def _save(path: Path, data: dict) -> None:
    """Write a subject's data through a temporary file, so that an interrupted write keeps the
    previous cache."""
    blobs = data["inputs"].blobs
    content = {**data, "measurement": MEASUREMENT,
               "sides": [list(side) for side in data["sides"]],
               "inputs": {sha1: None if blobs[sha1] is None
                          else base64.b64encode(blobs[sha1]).decode("ascii")
                          for sha1 in sorted(blobs)}}
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    with gzip.open(partial, "wt", compresslevel=6) as stream:
        json.dump(content, stream)
    os.replace(partial, path)


class _Packed:
    """A subject's packed inputs while new ones are measured: each is packed as its result
    arrives, against the sides in the order they were found, and `sort` moves them all to the
    sorted sides."""

    def __init__(self, sides: list[Branch], blobs: dict[str, bytes | None]):
        self.sides, self.blobs = list(sides), blobs
        self.index = {side: i for i, side in enumerate(self.sides)}

    def add(self, sha1: str, buckets: dict[Branch, int] | None) -> None:
        """One input's buckets (None: its measurement failed)."""
        if buckets is None:
            self.blobs[sha1] = None
            return
        for side in buckets:
            if side not in self.index:
                self.index[side] = len(self.sides)
                self.sides.append(side)
        pairs = sorted((self.index[side], bucket) for side, bucket in buckets.items())
        self.blobs[sha1] = _pack([i for i, _ in pairs], bytes([b for _, b in pairs]))

    def sort(self) -> None:
        """Put the sides in sorted order, and the packed inputs' indices with them."""
        order = sorted(range(len(self.sides)), key=self.sides.__getitem__)
        if order == list(range(len(order))):
            return
        moved = [0] * len(order)
        for new, old in enumerate(order):
            moved[old] = new
        for sha1, blob in self.blobs.items():
            if blob is not None:
                indices, buckets = _unpack(blob)
                pairs = sorted(zip([moved[i] for i in indices], buckets))
                self.blobs[sha1] = _pack([i for i, _ in pairs], bytes([b for _, b in pairs]))
        self.sides = [self.sides[old] for old in order]
        self.index = {side: i for i, side in enumerate(self.sides)}


def _scope(sides: list[Branch], blobs: dict[str, bytes | None],
           digests: Iterable[str]) -> tuple[list[Branch], dict[str, bytes | None]]:
    """The sides and packed inputs of the given inputs alone, re-indexed where other cached
    inputs take sides they do not."""
    kept = {sha1: blobs[sha1] for sha1 in digests}
    reached: set[int] = set()
    for blob in kept.values():
        if blob is not None:
            reached.update(_unpack(blob)[0])
    if len(reached) == len(sides):
        return sides, kept
    order = sorted(reached)
    moved = {old: new for new, old in enumerate(order)}
    for sha1, blob in kept.items():
        if blob is not None:
            indices, buckets = _unpack(blob)
            kept[sha1] = _pack((moved[i] for i in indices), buckets)
    return [sides[old] for old in order], kept


# --- a stage ----------------------------------------------------------------------------------

def _units(folder: Path, seeds: Container[int] | None) -> list[tuple[dict, Path]]:
    """A subject's records and their paths in seed order, without the units that failed as a
    whole."""
    units = []
    for path in sorted(folder.glob("seed_*.json"), key=lambda p: int(p.stem.split("_")[1])):
        if seeds is not None and int(path.stem.split("_")[1]) not in seeds:
            continue
        record = json.loads(path.read_text())
        if "unit_error" not in record:
            units.append((record, path))
    return units


def _stored(path: Path, arms: Iterable[str], inputs: int) -> dict[str, list[bytes]]:
    """The first `inputs` stored inputs of each arm in one unit."""
    with gzip.open(path.with_suffix(".suites.json.gz"), "rt") as stream:
        suites = json.load(stream)
    return {arm: [bytes.fromhex(h) for h in suites.get(arm, [])[:inputs]] for arm in arms}


def _measured(name: str, spec, pending: dict[str, bytes], workers: int, packed: _Packed,
              save) -> dict[str, str]:
    """Measure each pending input, `workers` at once, into `packed`, and return why the failed
    ones failed. `save` receives those every `CHECKPOINT` seconds."""
    failures: dict[str, str] = {}
    last = time.monotonic()
    pool = ThreadPoolExecutor(max(1, workers))
    try:
        futures = {pool.submit(_buckets, spec, raw): sha1 for sha1, raw in sorted(pending.items())}
        for done, future in enumerate(as_completed(futures), 1):
            sha1 = futures[future]
            try:
                buckets = future.result()
            except Exception as error:  # a harness that fails or hangs on the input
                buckets = None
                failures[sha1] = f"{type(error).__name__}: {error}"[:300]
            packed.add(sha1, buckets)
            if time.monotonic() - last > CHECKPOINT and done < len(futures):
                save(failures)
                print(f"{name}: {done} of {len(futures)} inputs measured", file=sys.stderr,
                      flush=True)
                last = time.monotonic()
    finally:
        pool.shutdown(cancel_futures=True)
    return failures


def _subject(name: str, units: list[tuple[dict, Path]], cache: Path, workers: int,
             inputs: int, arms: tuple[str, ...]) -> dict:
    """One subject's data (see the module's docstring), its cache updated."""
    spec = _spec(name)
    path = cache / f"{name}.json.gz"
    harness = _harness(spec)
    sides, blobs = _load(path, harness)
    runs, prefixes, pending = [], [], {}
    for record, unit in units:
        stored = _stored(unit, arms, inputs)
        for arm in arms:
            if arm not in record.get("arm_order", ()):
                continue
            suite = stored[arm]
            digests = [hashlib.sha1(raw).hexdigest() for raw in suite]
            runs.append({"seed": record["seed"], "arm": arm, "sha1": digests,
                         "labels": [declared(spec, raw) for raw in suite],
                         "sizes": [len(raw) for raw in suite]})
            coverage = (record.get(arm) or {}).get("coverage_at", {})
            prefixes.append({int(n): at["branches"] for n, at in coverage.items()
                             if int(n) <= inputs})
            pending.update((sha1, raw) for sha1, raw in zip(digests, suite)
                           if blobs.get(sha1) is None)

    packed = _Packed(sides, blobs)

    def save(failures):
        packed.sort()
        _save(path, {"subject": name, "harness": harness, "sides": packed.sides,
                     "inputs": Inputs(blobs), "runs": [], "check": [], "failures": failures})

    failures = _measured(name, spec, pending, workers, packed, save) if pending else {}
    packed.sort()
    sides = packed.sides
    digests = list(dict.fromkeys(sha1 for run in runs for sha1 in run["sha1"]))
    if digests and all(blobs[sha1] is None for sha1 in digests):
        # A parser that is not built, or a toolchain that fails: no measurement at all.
        raise RuntimeError(f"{name}: no input could be measured "
                           f"({next(iter(failures.values()), 'no reason recorded')})")
    recorded = sorted({record["parser_binary_sha256"] for record, _ in units
                       if record.get("parser_binary_sha256")})
    whole = {"subject": name, "harness": harness, "record_harness": recorded, "sides": sides,
             "inputs": Inputs(blobs), "runs": runs, "check": [], "failures": failures}
    for run, points in zip(runs, prefixes):
        union: set[int] = set()
        start = 0
        for n in sorted(points):
            for sha1 in run["sha1"][start:n]:
                union |= plain(whole, sha1)
            start = max(start, n)
            whole["check"].append({"seed": run["seed"], "arm": run["arm"], "n": n,
                                   "sides": len(union), "branches": points[n]})
    _save(path, whole)
    scoped, kept = _scope(sides, blobs, digests)
    print(f"{name}: {len(digests)} distinct inputs, {len(pending)} measured, {len(failures)} "
          f"failed, {len(scoped)} sides, {len(mismatches(whole))} of {len(whole['check'])} "
          "prefixes differ from the records"
          + ("" if recorded in ([], [harness]) else ", whose parser is another build"),
          file=sys.stderr, flush=True)
    return {**whole, "sides": scoped, "inputs": Inputs(kept)}


def measure(stage: Path, cache: Path, workers: int, seeds: Container[int] | None = None,
            inputs: int = 300, arms: tuple[str, ...] = MAIN_ARMS) -> dict[str, dict]:
    """Per subject of a campaign stage, its data (see the module's docstring): the branch
    sides of the first `inputs` stored inputs of every run of the arms given, over the units
    of `seeds` (None: every unit) that did not fail as a whole. Each distinct input is measured
    once, `workers` at once, and cached in `<cache>/<subject>.json.gz`."""
    stage, cache = Path(stage), Path(cache)
    result: dict[str, dict] = {}
    if not stage.is_dir():
        return result
    for folder in sorted(p for p in stage.iterdir() if p.is_dir()):
        units = _units(folder, seeds)
        if units:
            result[folder.name] = _subject(folder.name, units, cache, workers, inputs,
                                           tuple(arms))
    return result


def _seeds(text: str) -> range:
    """A seed range: "a-b" (both included) or one seed."""
    low, _, high = text.partition("-")
    return range(int(low), int(high or low) + 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("stage", type=Path, help="a campaign stage, e.g. results/campaign/p1")
    parser.add_argument("--cache", type=Path, required=True, help="the cache folder")
    parser.add_argument("--workers", type=int, required=True, help="parser runs at once")
    parser.add_argument("--seeds", type=_seeds, default=None,
                        help="the seeds a-b, both included (default: every seed)")
    parser.add_argument("--inputs", type=int, default=300, help="stored inputs per run")
    args = parser.parse_args()
    for name, data in measure(args.stage, args.cache, args.workers, args.seeds,
                              args.inputs).items():
        for entry in mismatches(data):
            print(f"{name} seed {entry['seed']} {entry['arm']}: {entry['sides']} sides within "
                  f"{entry['n']} inputs, {entry['branches']} in the record")


if __name__ == "__main__":
    main()
