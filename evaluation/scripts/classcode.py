#!/usr/bin/env python3
"""What producing every class early buys a tester: the analyses of the per-input branch sides.

Pure functions over the cache of scripts/sides.py and over generic per-run sequences; none of
them runs a parser. The cache holds per subject the parser's branch sides, each distinct stored
input's sides with the AFL bucket of their hit counts (`inputs`: sha1 -> [[side, bucket], ...],
None where the measurement failed), and per run (seed and arm) the sha1, declared class and size
of its first stored inputs. Every random draw comes from a `random.Random` seeded with the
`seed` argument, so the same seed gives the same numbers.

    class_novelty      does an input of a declared class the run has not produced yet reach
                       code (or expose a deviation) the run has not reached yet more often than
                       the inputs of produced classes next to it?
    coverage_gap       the share of a subject's code Tablao's first n inputs reach beyond a
                       baseline's, at equal inputs and at equal bytes
    class_attribution  is the code a run misses within k inputs the code of the classes it has
                       not produced?
    code_classes       do the declared classes run distinct parser code (cross-seed 1-NN,
                       separability), and which classes run the same code (code groups)?

Two measures of code: `sides`, the branch sides an input reaches, and `buckets`, each side with
the AFL bucket of its hit count (1, 2, 3, 4-7, 8-15, 16-31, 32-127, 128+), which keeps growing
after the plain sides saturate. A side set is held as an int whose bit i is side i (in
`buckets`, bit 8 * side + bucket).
"""
from __future__ import annotations

import itertools
import math
import random
import statistics
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict

TREATMENT = "tablao"
NO_TURNS = "tablao-noturns"
NO_PARTITION = "tablao-nopartition"
# Tablao's baselines, and the arms that leave the class to chance (where class novelty varies
# between seeds: Tablao's turns give every seed the same schedule of first-of-class inputs).
BASELINES = (NO_TURNS, NO_PARTITION, "fandango")
CHANCE = ("fandango", NO_PARTITION, NO_TURNS)
KINDS = ("sides", "buckets")
BUCKETS = 8
# Position bins of the Mantel-Haenszel strata, and their halves for the expected share of new
# outcomes after a position (input 1 is never compared: it is always first of its class).
BINS = ((2, 5), (6, 10), (11, 20), (21, 40), (41, 80), (81, 160), (161, 300))
FINE = ((2, 2), (3, 3), (4, 5), (6, 7), (8, 11), (12, 15), (16, 23), (24, 31), (32, 47), (48, 63),
        (64, 95), (96, 127), (128, 191), (192, 255), (256, 300))
# Coverage gaps: the input counts (k: the subject's producible classes) and the ranges averaged.
GAP_POINTS = ("1", "5", "10", "30", "k", "120", "300")
GAP_MEANS = ("1-10", "1-k", "1-300")
GAP_INPUTS = 300
# A gap within this share of the union counts as a tie.
GAP_TIE = 0.0005
# The 1-NN label-permutation null: at least this many permutations.
PERMUTATIONS = 100
# Code groups: two classes are merged when their mean distance is at most this factor of their
# mean within-class distances (the rule, and a 10% looser one).
GROUP_RULES = {"1.0": 1.0, "1.1": 1.1}


# --- inputs -----------------------------------------------------------------------------------

def _mask(pairs, kind: str) -> int:
    """An input's sides (`sides`) or sides with buckets (`buckets`) as a bit set; 0 if None."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    if not pairs:
        return 0
    bits = [side if kind == "sides" else side * BUCKETS + bucket for side, bucket in pairs]
    packed = bytearray(max(bits) // 8 + 1)
    for bit in bits:
        packed[bit >> 3] |= 1 << (bit & 7)
    return int.from_bytes(packed, "little")


def _masks(data: dict, kind: str) -> dict[str, int | None]:
    """Every measured input's bit set by sha1 (None: not measured)."""
    return {sha1: None if pairs is None else _mask(pairs, kind)
            for sha1, pairs in data["inputs"].items()}


def new_counts(data: dict, run: dict, kind: str) -> list[int]:
    """Per input of a run, the sides (or side-bucket pairs) it reaches and none of the run's
    earlier inputs reach; an input that was not measured reaches none."""
    covered, counts = 0, []
    for sha1 in run["sha1"]:
        mask = _mask(data["inputs"].get(sha1), kind)
        counts.append((mask & ~covered).bit_count())
        covered |= mask
    return counts


def new_flags(data: dict, run: dict, kind: str) -> list[bool]:
    """Per input of a run, whether it reaches a side (`sides`) or side-bucket pair (`buckets`)
    that none of the run's earlier inputs reach."""
    return [count > 0 for count in new_counts(data, run, kind)]


def _k(k_of, name: str) -> int:
    return k_of(name) if callable(k_of) else k_of[name]


# --- statistics -------------------------------------------------------------------------------

def _sign_p(up: int, down: int) -> float:
    """Two-sided exact sign test over the pairs that differ."""
    n = up + down
    if not n:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(up, down) + 1)) / 2 ** n)


def _holm(pvalues: list) -> list:
    """Holm step-down adjusted p-values in input order; None stays None."""
    present = [i for i, p in enumerate(pvalues) if p is not None]
    adjusted = [None] * len(pvalues)
    running = 0.0
    for rank, index in enumerate(sorted(present, key=lambda i: pvalues[i])):
        running = max(running, min(1.0, (len(present) - rank) * pvalues[index]))
        adjusted[index] = running
    return adjusted


def _ratio(numerator: float, denominator: float) -> float | None:
    """numerator / denominator; infinite over 0, None for 0 / 0."""
    if denominator:
        return numerator / denominator
    return math.inf if numerator else None


def _quantile(values: list, q: float):
    """The q quantile with linear interpolation (None and NaN left out; inf allowed)."""
    values = sorted(v for v in values if v is not None and v == v)
    if not values:
        return None
    position = q * (len(values) - 1)
    low, high = math.floor(position), math.ceil(position)
    if values[high] == math.inf:
        return math.inf if position > low or values[low] == math.inf else values[low]
    return values[low] + (values[high] - values[low]) * (position - low)


def _interval(values: list) -> list:
    return [_quantile(values, 0.025), _quantile(values, 0.975)]


def _median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def _mean(values):
    values = [v for v in values if v is not None]
    return statistics.fmean(values) if values else None


# --- class novelty ----------------------------------------------------------------------------

def _span(low: int, high: int) -> int:
    """The bit set of the positions low..high."""
    return ((1 << (high + 1)) - 1) ^ ((1 << low) - 1)


_BIN_SPANS = tuple(_span(low, high) for low, high in BINS)
# A run's Mantel-Haenszel sums: R, S (odds ratio), Rr, Sr (risk ratio), O, E, V (the CMH test),
# strata, informative strata.
_MH_FIELDS = 9


def _mh_add(sums: list, a: int, b: int, c: int, d: int) -> None:
    """Add one stratum (a first and new, b first, c repeat and new, d repeat) to `sums`."""
    n = a + b + c + d
    if not n:
        return
    n1, n0, m1, m0 = a + b, c + d, a + c, b + d
    sums[0] += a * d / n
    sums[1] += b * c / n
    sums[2] += a * n0 / n
    sums[3] += c * n1 / n
    sums[7] += 1
    if n1 and n0 and m1 and m0:
        sums[4] += a
        sums[5] += n1 * m1 / n
        sums[6] += n1 * n0 * m1 * m0 / (n * n * (n - 1))
        sums[8] += 1


def _mh_sums(firsts: int, repeats: int, new: int, limit: int, strata=(-1,)) -> list:
    """The Mantel-Haenszel sums of one run over strata of position bin (x `strata`, bit sets
    that split each bin) of the positions in `limit`."""
    sums = [0.0] * _MH_FIELDS
    for span in _BIN_SPANS:
        for part in strata:
            f, r = firsts & span & part & limit, repeats & span & part & limit
            a, c = (f & new).bit_count(), (r & new).bit_count()
            _mh_add(sums, a, f.bit_count() - a, c, r.bit_count() - c)
    return sums


def _mh_result(sums: list) -> dict:
    z = (sums[4] - sums[5]) / math.sqrt(sums[6]) if sums[6] > 0 else None
    return {"or": _ratio(sums[0], sums[1]), "rr": _ratio(sums[2], sums[3]),
            "z": z, "p": math.erfc(abs(z) / math.sqrt(2)) if z is not None else None,
            "strata": int(sums[7]), "informative": int(sums[8])}


def _novelty_run(run: dict, after: int) -> dict:
    """One run's novelty data: its neighbour triples, Mantel-Haenszel sums, the new outcomes
    after `after`, and the bit sets the mismatched-seed null pairs with other runs."""
    labels, new = run["labels"], [bool(x) for x in run["new"]]
    fresh = list(run.get("fresh") or (int(x) for x in new))
    sizes = run["sizes"]
    n = len(labels)
    first, repeat, record = [False] * n, [False] * n, [False] * n
    seen: set = set()
    largest = -1
    for i, label in enumerate(labels):
        if label is not None:
            first[i], repeat[i] = label not in seen, label in seen
            seen.add(label)
        record[i] = sizes[i] > largest
        largest = max(largest, sizes[i])

    def bits(flags) -> int:
        return sum(1 << (i + 1) for i, flag in enumerate(flags) if flag)

    firsts, repeats, news, records = bits(first), bits(repeat), bits(new), bits(record)
    limit = _span(1, n)
    # Each first-of-class input after input 1 with the nearest repeats before and after it.
    positions = [i for i in range(n) if repeat[i]]
    triples = []
    for i in range(1, n):
        j = bisect_left(positions, i)
        if first[i] and 0 < j < len(positions):
            before, later = positions[j - 1], positions[j]
            triples.append((i + 1, new[i], new[before], new[later],
                            fresh[i], fresh[before], fresh[later]))
    # The new outcomes after `after`, and their share expected from the share of first-of-class
    # inputs at each fine position bin.
    total = by_first = expected = 0.0
    inputs = firsts_late = 0
    for low, high in FINE:
        low = max(low, after + 1)
        part = range(low - 1, min(high, n))
        if not part:
            continue
        outcomes = sum(fresh[i] for i in part)
        count = sum(first[i] for i in part)
        total += outcomes
        by_first += sum(fresh[i] for i in part if first[i])
        expected += outcomes * count / len(part)
        inputs += len(part)
        firsts_late += count
    return {"cell": (run["subject"], run["arm"]), "triples": triples,
            "mh": _mh_sums(firsts, repeats, news, limit),
            "mh_size": _mh_sums(firsts, repeats, news, limit, (records, ~records)),
            "late": [total, by_first, expected, inputs, firsts_late],
            "firsts": firsts, "repeats": repeats, "new": news, "limit": limit}


def _neighbour_counts(triples) -> list:
    """Triples, first / before / after new, discordant pairs against the repeat before and
    after (first new and repeat not, the reverse), and new outcomes of each."""
    out = [0] * 11
    for _position, f, b, a, nf, nb, na in triples:
        out[0] += 1
        out[1] += f
        out[2] += b
        out[3] += a
        out[4] += f and not b
        out[5] += b and not f
        out[6] += f and not a
        out[7] += a and not f
        out[8] += nf
        out[9] += nb
        out[10] += na
    return out


def _vector(summary: dict, after: int) -> list:
    """The run's sums the bootstrap resamples: first / before / after new over all triples and
    over those after `after`, and the Mantel-Haenszel sums of both stratifications."""
    every = _neighbour_counts(summary["triples"])
    late = _neighbour_counts(t for t in summary["triples"] if t[0] > after)
    return [every[1], every[2], every[3], late[1], late[2], late[3],
            *summary["mh"][:4], *summary["mh_size"][:4]]


def _derangement(m: int, rng: random.Random) -> list[int]:
    """A uniformly random permutation of range(m) without a fixed point (m >= 2): random
    permutations, by sorting random keys, until one has no fixed point."""
    while True:
        keys = [rng.random() for _ in range(m)]
        order = sorted(range(m), key=keys.__getitem__)
        if all(i != j for i, j in enumerate(order)):
            return order


def class_novelty(runs: list[dict], after: int = 30, resamples: int = 2000, seed: int = 0
                  ) -> dict:
    """Whether an input of a declared class its run has not produced yet (first of its class)
    has a new outcome more often than the inputs of produced classes (repeats) next to it.

    `runs`: per run {"subject", "seed", "arm", "labels" (declared class or None), "sizes",
    "new" (whether the input has an outcome no earlier input of the run has: a new branch side,
    a new side-bucket pair, a new deviation)}, optionally "fresh" (how many new outcomes, else
    1 per new input). An input without a declared class is neither first of its class nor a
    repeat, but its outcomes count. Input 1 is never compared.

    Per subject, per arm and pooled over the runs given:
    - neighbours: each first-of-class input with the nearest repeat before and after it in the
      same run (triples where both exist), over all positions and with the first-of-class input
      after `after` (`late`): the rates of new outcomes, the risk ratios with bootstrap 95%
      intervals (`resamples` times, each subject's seeds drawn with replacement, every run of a
      drawn seed with it), the discordant pairs with the two-sided McNemar p, the runs where
      first-of-class inputs win more discordant pairs than they lose (up, down, tied) with the
      two-sided sign p, and the mean new outcomes per input;
    - mh: the Mantel-Haenszel odds ratio and risk ratio of first-of-class against repeat inputs
      over strata of run and position bin (BINS), with the same bootstrap's intervals and the
      two-sided Cochran-Mantel-Haenszel p; mh_size: the same with each stratum split by whether
      the input is the run's largest so far;
    - mismatched: the odds ratio when each run's classes are paired with the outcomes of
      another seed's run of the same subject and arm (a random derangement per subject and arm,
      `resamples` draws; a subject and arm with one run keeps its own pairing): the median and
      95% range of the draws, and the ratio of the mean sums over all such pairings (`mean`);
    - late_outcomes: of the new outcomes after `after`, the share first-of-class inputs bring
      and the share expected from their share of the inputs at each fine position bin (FINE).
    Per subject also the Holm-adjusted p over the subjects of the runs' sign test (against the
    repeat before) and of the CMH test; pooled also the late outcomes averaged over subjects."""
    result = {"after": after, "bins": [list(b) for b in BINS], "resamples": resamples,
              "pooled": None, "subjects": {}, "arms": {}}
    if not runs:
        return result
    rng = random.Random(seed)
    summaries = [_novelty_run(run, after) for run in runs]
    cells: dict[tuple, list[int]] = defaultdict(list)
    for index, summary in enumerate(summaries):
        cells[summary["cell"]].append(index)
    order = sorted(cells)
    vectors = [_vector(s, after) for s in summaries]
    # Per resample, each subject's seeds drawn with replacement, every run of a drawn seed with
    # it (the seed is the unit the campaign repeats); per cell, the sums of its runs over them.
    boot = {}
    for subject in sorted({cell[0] for cell in order}):
        mine = [cell for cell in order if cell[0] == subject]
        seeds = sorted({runs[i]["seed"] for cell in mine for i in cells[cell]}, key=str)
        drawn = [rng.choices(seeds, k=len(seeds)) for _ in range(resamples)]
        for cell in mine:
            of_seed = defaultdict(lambda: [0.0] * len(vectors[0]))
            for i in cells[cell]:
                of_seed[runs[i]["seed"]] = [x + y for x, y in zip(of_seed[runs[i]["seed"]],
                                                                  vectors[i])]
            zero = [0.0] * len(vectors[0])
            boot[cell] = [[sum(column) for column in zip(*(of_seed.get(s, zero) for s in draw))]
                          for draw in drawn]
    # Per cell, the odds-ratio sums of each run's classes with each other run's outcomes.
    pairs = {}
    for cell in order:
        members = [summaries[i] for i in cells[cell]]
        pairs[cell] = [[_mh_sums(one["firsts"], one["repeats"], other["new"],
                                 one["limit"] & other["limit"])[:2] for other in members]
                       for one in members]
    draws = {cell: [] for cell in order}
    for _ in range(resamples):
        for cell in order:
            table = pairs[cell]
            mapping = _derangement(len(table), rng) if len(table) > 1 else [0]
            draws[cell].append((sum(table[i][j][0] for i, j in enumerate(mapping)),
                                sum(table[i][j][1] for i, j in enumerate(mapping))))

    def stats(group: list[tuple]) -> dict:
        members = [summaries[i] for cell in group for i in cells[cell]]
        resampled = [[sum(column) for column in zip(*(boot[cell][b] for cell in group))]
                     for b in range(resamples)]
        out = {"runs": len(members)}
        for key, offset, keep in (("all", 0, lambda t: True), ("late", 3, lambda t: t[0] > after)):
            counts = _neighbour_counts(t for s in members for t in s["triples"] if keep(t))
            up = down = tied = up_after = down_after = tied_after = 0
            for s in members:
                own = _neighbour_counts(t for t in s["triples"] if keep(t))
                if own[0]:
                    up, down, tied = (up + (own[4] > own[5]), down + (own[4] < own[5]),
                                      tied + (own[4] == own[5]))
                    up_after, down_after, tied_after = (
                        up_after + (own[6] > own[7]), down_after + (own[6] < own[7]),
                        tied_after + (own[6] == own[7]))
            n = counts[0]
            out[key] = {
                "triples": n,
                "first": counts[1] / n if n else None,
                "repeat_before": counts[2] / n if n else None,
                "repeat_after": counts[3] / n if n else None,
                "rr_before": _ratio(counts[1], counts[2]),
                "rr_before_interval": _interval([_ratio(r[offset], r[offset + 1])
                                                 for r in resampled]),
                "rr_after": _ratio(counts[1], counts[3]),
                "rr_after_interval": _interval([_ratio(r[offset], r[offset + 2])
                                                for r in resampled]),
                "discordant_before": counts[4:6], "p_before": _sign_p(*counts[4:6]),
                "discordant_after": counts[6:8], "p_after": _sign_p(*counts[6:8]),
                "runs_before": [up, down, tied], "p_runs_before": _sign_p(up, down),
                "runs_after": [up_after, down_after, tied_after],
                "p_runs_after": _sign_p(up_after, down_after),
                "fresh": [c / n if n else None for c in counts[8:11]]}
        for key, offset in (("mh", 6), ("mh_size", 10)):
            sums = [sum(s[key][f] for s in members) for f in range(_MH_FIELDS)]
            out[key] = {**_mh_result(sums),
                        "or_interval": _interval([_ratio(r[offset], r[offset + 1])
                                                  for r in resampled]),
                        "rr_interval": _interval([_ratio(r[offset + 2], r[offset + 3])
                                                  for r in resampled])}
        null = [_ratio(sum(draws[c][d][0] for c in group), sum(draws[c][d][1] for c in group))
                for d in range(resamples)]
        mean = [0.0, 0.0]
        for cell in group:
            table = pairs[cell]
            m = len(table)
            for i in range(m):
                for f in range(2):
                    mean[f] += (sum(table[i][j][f] for j in range(m) if j != i) / (m - 1)
                                if m > 1 else table[i][i][f])
        out["mismatched"] = {"or": out["mh"]["or"], "median": _quantile(null, 0.5),
                             "interval": _interval(null), "mean": _ratio(*mean)}
        late = [sum(s["late"][f] for s in members) for f in range(5)]
        out["late_outcomes"] = {"outcomes": late[0], "first": _ratio(late[1], late[0]),
                                "expected": _ratio(late[2], late[0]),
                                "inputs": late[3], "first_inputs": _ratio(late[4], late[3])}
        return out

    subjects = list(dict.fromkeys(s["cell"][0] for s in summaries))
    arms = list(dict.fromkeys(s["cell"][1] for s in summaries))
    result.update({
        "pooled": stats(order),
        "subjects": {s: stats([c for c in order if c[0] == s]) for s in subjects},
        "arms": {a: {**stats([c for c in order if c[1] == a]), "identified": a in CHANCE}
                 for a in arms}})
    for key in ("runs", "mh"):
        values = [result["subjects"][s]["all"]["p_runs_before"] if key == "runs"
                  else result["subjects"][s]["mh"]["p"] for s in subjects]
        for s, adjusted in zip(subjects, _holm(values)):
            result["subjects"][s].setdefault("holm", {})[key] = adjusted
    shares = [(row["late_outcomes"]["first"], row["late_outcomes"]["expected"])
              for row in result["subjects"].values() if row["late_outcomes"]["outcomes"]]
    result["pooled"]["late_outcomes"]["macro"] = {
        "subjects": len(shares), "first": _mean(f for f, _e in shares),
        "expected": _mean(e for _f, e in shares),
        "above": sum(f > e for f, e in shares)}
    return result


# --- coverage gap -----------------------------------------------------------------------------

def _curve(masks: dict, run: dict, inputs: int = GAP_INPUTS) -> list[int]:
    """B(n) for n = 1..inputs: the code a run's first n inputs reach (flat after a short run)."""
    covered, curve = 0, []
    for sha1 in run["sha1"][:inputs]:
        covered |= masks.get(sha1) or 0
        curve.append(covered.bit_count())
    return curve + [curve[-1] if curve else 0] * (inputs - len(curve))


def _within(cumulative: list[int], budget: float) -> int:
    """The inputs of a run whose bytes fit in `budget` (taken in order while they fit)."""
    return bisect_right(cumulative, budget) - 1


def coverage_gap(data_by_subject: dict[str, dict], k_of) -> dict:
    """The share of a subject's code Tablao's first n inputs reach beyond each baseline's.

    Per subject and measure (`sides`, `buckets`): the union (the code any input of any run
    reaches), each arm's median share of it after n = 1..300 inputs (`curves`, over its runs
    with stored inputs), and Tablao's gap to each baseline, the difference of the median shares:
    at n = 1, 5, 10, 30, k, 120 and 300 and its mean over 1..10, 1..k and 1..300 (`inputs`),
    and the same at equal bytes (`bytes`): at n, the budget is the baseline's median bytes
    within its first n inputs, and every run, of both arms, takes its inputs in order while
    their bytes fit. Per subject also the seeds where Tablao's run reaches more, less and as
    much as the baseline's run of the same seed (`pairs`: at each point; for a mean, the run's
    own mean share), and each arm's mean input size within k inputs (`size_k`). A run without
    stored inputs (a seed in which the arm delivered nothing) is left out of every median and
    pair; `empty` counts them per arm.

    The summary, per measure, mode and baseline at each point and mean: the subjects where
    Tablao is ahead, behind and tied (|gap| <= GAP_TIE), the median gap, and the sign test over
    every subject and seed (`pairs`: wins, losses, ties, two-sided p)."""
    result = {"points": list(GAP_POINTS), "means": list(GAP_MEANS), "tie": GAP_TIE,
              "subjects": {}, "summary": {}}
    collected = {kind: {mode: defaultdict(lambda: defaultdict(list))
                        for mode in ("inputs", "bytes")} for kind in KINDS}
    for name, data in data_by_subject.items():
        k = _k(k_of, name)
        runs = [run for run in data["runs"] if run["sha1"]]
        arms = [arm for arm in (TREATMENT, *BASELINES) if any(r["arm"] == arm for r in runs)]
        arms += sorted({r["arm"] for r in runs} - set(arms))
        of = {arm: [r for r in runs if r["arm"] == arm] for arm in arms}
        entry: dict = {"k": k, "runs": {arm: len(of[arm]) for arm in arms},
                       "empty": dict(Counter(r["arm"] for r in data["runs"] if not r["sha1"])),
                       "size_k": {arm: _mean(size for r in of[arm] for size in r["sizes"][:k])
                                  for arm in arms}}
        points = {p: min(k if p == "k" else int(p), GAP_INPUTS) for p in GAP_POINTS}
        ranges = {m: range(1, min(k if m.endswith("k") else int(m.split("-")[1]), GAP_INPUTS) + 1)
                  for m in GAP_MEANS}
        cumulative = {id(r): list(itertools.accumulate(r["sizes"][:GAP_INPUTS], initial=0))
                      for r in runs}
        for kind in KINDS:
            masks = _masks(data, kind)
            union = 0
            for mask in masks.values():
                union |= mask or 0
            size = union.bit_count()
            curves = {id(r): _curve(masks, r) for r in runs}

            def share(run: dict, n: int) -> float:
                return curves[id(run)][n - 1] / size if size and n else 0.0

            row = {"union": size, "curves": {arm: [statistics.median(
                share(r, n) for r in of[arm]) for n in range(1, GAP_INPUTS + 1)] for arm in arms},
                   "gaps": {}, "pairs": {}}
            for other in BASELINES:
                if TREATMENT not in of or other not in of:
                    continue
                theirs = {r["seed"]: r for r in of[other]}
                mine = {r["seed"]: r for r in of[TREATMENT]}
                seeds = [s for s in mine if s in theirs]
                gaps, pairs = {}, {}
                for mode in ("inputs", "bytes"):
                    # Per n, each run's share after n inputs, or after the inputs that fit in the
                    # baseline's median bytes within n.
                    values = {}
                    for n in range(1, GAP_INPUTS + 1):
                        if mode == "inputs":
                            values[n] = {id(r): share(r, n) for r in runs}
                        else:
                            budget = statistics.median(
                                cumulative[id(r)][min(n, len(cumulative[id(r)]) - 1)]
                                for r in of[other])
                            values[n] = {id(r): share(r, _within(cumulative[id(r)], budget))
                                         for r in of[TREATMENT] + of[other]}
                    gap = {n: statistics.median(values[n][id(r)] for r in of[TREATMENT])
                           - statistics.median(values[n][id(r)] for r in of[other])
                           for n in values}
                    at = {p: gap[n] for p, n in points.items()}
                    mean = {m: statistics.fmean(gap[n] for n in span) for m, span in ranges.items()}
                    gaps[mode] = {"at": at, "mean": mean}
                    counted = {}
                    for label, span in [*((p, (n,)) for p, n in points.items()), *ranges.items()]:
                        diffs = [statistics.fmean(values[n][id(mine[s])] for n in span)
                                 - statistics.fmean(values[n][id(theirs[s])] for n in span)
                                 for s in seeds]
                        counted[label] = [sum(d > 0 for d in diffs), sum(d < 0 for d in diffs),
                                          sum(d == 0 for d in diffs)]
                        value = at[label] if label in at else mean[label]
                        collected[kind][mode][other][label].append((value, counted[label]))
                    pairs[mode] = counted
                row["gaps"][other], row["pairs"][other] = gaps, pairs
            entry[kind] = row
        result["subjects"][name] = entry
    for kind in KINDS:
        result["summary"][kind] = {}
        for mode in ("inputs", "bytes"):
            result["summary"][kind][mode] = {}
            for other, labels in collected[kind][mode].items():
                rows = {}
                for label, found in labels.items():
                    gaps = [g for g, _c in found]
                    wins = sum(c[0] for _g, c in found)
                    losses = sum(c[1] for _g, c in found)
                    rows[label] = {
                        "ahead": sum(g > GAP_TIE for g in gaps),
                        "behind": sum(g < -GAP_TIE for g in gaps),
                        "tied": sum(abs(g) <= GAP_TIE for g in gaps),
                        "median": statistics.median(gaps),
                        "pairs": {"wins": wins, "losses": losses,
                                  "ties": sum(c[2] for _g, c in found),
                                  "p": _sign_p(wins, losses)}}
                result["summary"][kind][mode][other] = rows
    return result


# --- missed code and missed classes -----------------------------------------------------------

def class_attribution(data_by_subject: dict[str, dict], k_of, draws: int = 200, seed: int = 0,
                      kind: str = "sides") -> dict:
    """Whether the code a run misses within its first k inputs belongs to the declared classes
    it has not produced by then.

    Per run with stored inputs (every arm; the chance arms are the test): the sides of the
    subject's union (any input of any run) the run's first k inputs do not reach (`lacked`);
    those of them that inputs of classes the run has not produced reach and inputs of classes
    it has produced do not, over every input of every run (`attributed`); the same for random
    sets of as many of the subject's classes (`null`, the mean over `draws` draws, or over all
    such sets if there are at most `draws`); and the share of the lacked sides that one input
    of each missing class recovers, drawn from the same arm's runs of other seeds, against as
    many inputs of produced classes from the same pool (`recovered_missing`, `recovered_seen`;
    means over `draws` draws; inputs that repeat one of the run's first k are left out of the
    pool).

    Per subject and arm: the runs, the median lacked sides, their total, the share attributed
    (total over total) and its null, the median recovered shares, and the runs where missing
    classes recover more, less and as much as seen ones. Pooled per arm over the subjects: the
    same totals, and the subjects where the median recovered share of missing classes is above
    and below that of seen ones, with the two-sided sign p."""
    result: dict = {"kind": kind, "draws": draws, "subjects": {}, "arms": {}}
    for name, data in data_by_subject.items():
        k = _k(k_of, name)
        masks = _masks(data, kind)
        runs = [run for run in data["runs"] if run["sha1"]]
        union, reach = 0, defaultdict(int)
        for run in runs:
            for sha1, label in zip(run["sha1"], run["labels"]):
                mask = masks.get(sha1) or 0
                union |= mask
                if label is not None:
                    reach[label] |= mask
        classes = sorted(reach)
        rows = []
        for run in runs:
            rng = random.Random(f"{seed}/{name}/{run['arm']}/{run['seed']}")
            prefix = run["sha1"][:k]
            covered = 0
            for sha1 in prefix:
                covered |= masks.get(sha1) or 0
            lacked = union & ~covered
            produced = sorted({label for label in run["labels"][:k] if label is not None})

            def attributed(chosen) -> int:
                seen = missing = 0
                for label in classes:
                    if label in chosen:
                        seen |= reach[label]
                    else:
                        missing |= reach[label]
                return (lacked & missing & ~seen).bit_count()

            found = attributed(set(produced))
            many = min(len(produced), len(classes))
            chosen = ([set(c) for c in itertools.combinations(classes, many)]
                      if math.comb(len(classes), many) <= draws else
                      [set(rng.sample(classes, many)) for _ in range(draws)])
            null = [attributed(c) for c in chosen]
            # One input of each missing class, or of a produced one, from the arm's other seeds.
            mine = set(prefix)
            pool = defaultdict(list)
            for other in runs:
                if other["arm"] == run["arm"] and other["seed"] != run["seed"]:
                    for sha1, label in zip(other["sha1"], other["labels"]):
                        if label is not None and sha1 not in mine \
                                and masks.get(sha1) is not None:
                            pool[label].append(masks[sha1])
            missing = [label for label in classes if label not in produced and pool[label]]
            seen = [label for label in produced if pool[label]]
            recovered_missing, recovered_seen = [], []
            for _ in range(draws):
                added = 0
                for label in missing:
                    added |= rng.choice(pool[label])
                recovered_missing.append((lacked & added).bit_count())
                added = 0
                for _label in missing:
                    if seen:
                        added |= rng.choice(pool[rng.choice(seen)])
                recovered_seen.append((lacked & added).bit_count())
            size = lacked.bit_count()
            rows.append({"seed": run["seed"], "arm": run["arm"], "classes": len(produced),
                         "missing": len(classes) - len(produced), "lacked": size,
                         "attributed": found, "null": statistics.fmean(null) if null else 0.0,
                         "recovered_missing": statistics.fmean(recovered_missing) / size
                         if size and draws else None,
                         "recovered_seen": statistics.fmean(recovered_seen) / size
                         if size and draws else None})
        per_arm = {}
        for arm in sorted({row["arm"] for row in rows}):
            mine = [row for row in rows if row["arm"] == arm]
            per_arm[arm] = _attribution_row(mine)
        result["subjects"][name] = {"k": k, "union": union.bit_count(), "classes": len(classes),
                                    "arms": per_arm, "runs": rows}
    for arm in sorted({a for s in result["subjects"].values() for a in s["arms"]}):
        rows = [row for s in result["subjects"].values() for row in s["runs"]
                if row["arm"] == arm]
        medians = [(s["arms"][arm]["recovered_missing"], s["arms"][arm]["recovered_seen"])
                   for s in result["subjects"].values() if arm in s["arms"]]
        medians = [(m, s) for m, s in medians if m is not None and s is not None]
        up, down = sum(m > s for m, s in medians), sum(m < s for m, s in medians)
        result["arms"][arm] = {**_attribution_row(rows), "chance": arm in CHANCE,
                               "subjects": [up, down, len(medians) - up - down],
                               "p_subjects": _sign_p(up, down)}
    return result


def _attribution_row(rows: list[dict]) -> dict:
    lacked = sum(row["lacked"] for row in rows)
    measured = [row for row in rows if row["recovered_missing"] is not None]
    up = sum(row["recovered_missing"] > row["recovered_seen"] for row in measured)
    down = sum(row["recovered_missing"] < row["recovered_seen"] for row in measured)
    return {"runs": len(rows), "lacked_median": _median(row["lacked"] for row in rows),
            "lacked": lacked, "attributed": sum(row["attributed"] for row in rows),
            "share": _ratio(sum(row["attributed"] for row in rows), lacked) if lacked else None,
            "null": _ratio(sum(row["null"] for row in rows), lacked) if lacked else None,
            "missing_median": _median(row["missing"] for row in rows),
            "recovered_missing": _median(row["recovered_missing"] for row in measured),
            "recovered_seen": _median(row["recovered_seen"] for row in measured),
            "runs_recovered": [up, down, len(measured) - up - down],
            "p_runs": _sign_p(up, down)}


# --- declared classes in the parser's code ----------------------------------------------------

def _predict(neighbours: list[int], labels: list, rng: random.Random):
    """The majority label among tied neighbours, ties among labels broken at random."""
    counts = Counter(map(labels.__getitem__, neighbours))
    top = max(counts.values())
    tied = sorted(label for label, count in counts.items() if count == top)
    return tied[0] if len(tied) == 1 else rng.choice(tied)


def _accuracy(queries: list[tuple[int, list[int]]], labels: list, rng: random.Random
              ) -> tuple[float | None, float | None]:
    """Accuracy and balanced accuracy (mean recall over the queries' classes) of 1-NN."""
    if not queries:
        return None, None
    hits, per_class = 0, defaultdict(lambda: [0, 0])
    for i, neighbours in queries:
        hit = _predict(neighbours, labels, rng) == labels[i]
        hits += hit
        per_class[labels[i]][0] += hit
        per_class[labels[i]][1] += 1
    return hits / len(queries), statistics.fmean(h / n for h, n in per_class.values())


def _separable(masks: list[int], labels: list) -> tuple[int, int, int]:
    """Class pairs one of which reaches a side with every input that no input of the other
    reaches, the pairs, and the classes separable in this way from every other class."""
    core, union = {}, defaultdict(int)
    for mask, label in zip(masks, labels):
        core[label] = core[label] & mask if label in core else mask
        union[label] |= mask
    classes = sorted(core)
    apart = {c: set() for c in classes}
    for i, a in enumerate(classes):
        for b in classes[i + 1:]:
            if core[a] & ~union[b] or core[b] & ~union[a]:
                apart[a].add(b)
                apart[b].add(a)
    pairs = len(classes) * (len(classes) - 1) // 2
    return (sum(len(v) for v in apart.values()) // 2, pairs,
            sum(len(apart[c]) == len(classes) - 1 for c in classes))


def _groups(within: dict, between: dict, factor: float) -> dict[str, str]:
    """Per class, its code group (named by its smallest class): classes linked by a pair whose
    mean distance is at most `factor` times the mean of their within-class distances."""
    parent = {c: c for c in within}

    def find(c):
        while parent[c] != c:
            parent[c] = parent[parent[c]]
            c = parent[c]
        return c

    for (a, b), distance in between.items():
        if within[a] is not None and within[b] is not None \
                and distance <= factor * (within[a] + within[b]) / 2:
            low, high = sorted((find(a), find(b)))
            parent[high] = low
    return {c: find(c) for c in sorted(within)}


def code_classes(data_by_subject: dict[str, dict], seeds=range(30), inputs: int = 120,
                 seed: int = 0, k_of=None) -> dict:
    """Whether the declared classes are distinct behaviours of the subject's parser.

    Items: the distinct inputs (by sha1) among the first `inputs` stored inputs of the runs of
    `seeds` (every arm), with a declared class and a measured side set. The distance of two
    items is the Jaccard distance of their branch-side sets.
    - Cross-seed 1-NN: each item's class is predicted from its nearest items of other seeds
      (sharing no seed with it): the majority class among the equidistant nearest, ties broken
      at random. Accuracy over the items that have such a neighbour (`no_candidate`: those
      without), balanced accuracy (mean recall over classes), the majority class's share, the
      same 1-NN on input size alone, and the largest accuracy over `PERMUTATIONS` random
      permutations of the classes over the items (distances fixed).
    - Separability: the class pairs one of which reaches a side with every input that no input
      of the other reaches, the classes separable in this way from every other class, and the
      largest share of separable pairs over the permutations.
    - Code groups: two classes with at least two items each are linked when their mean
      between-class distance is at most the mean of their mean within-class distances (`1.0`;
      `1.1`: at most 1.1 times it); a group is a connected set of linked classes. A class
      without items (or with one) is its own group.
    - Per run of the subject (every seed and arm): the positions at which each group first
      appears among its inputs (`groups_first`, per rule; the groups within n are those at most
      n), and with `k_of` the groups and classes within k (`groups@k`, `loose@k`, `classes@k`)
      and their medians per arm.
    Pooled: the accuracies' median, mean and range over subjects, and the totals."""
    result: dict = {"seeds": list(seeds), "inputs": inputs, "subjects": {}, "pooled": None}
    seeds = set(seeds)
    for name, data in data_by_subject.items():
        rng = random.Random(f"{seed}/{name}/code")
        masks: dict[str, int | None] = {}
        found: dict[str, dict] = {}
        for run in data["runs"]:
            if run["seed"] not in seeds:
                continue
            for sha1, label, size in zip(run["sha1"][:inputs], run["labels"], run["sizes"]):
                if sha1 not in masks:
                    pairs = data["inputs"].get(sha1)
                    masks[sha1] = None if pairs is None else _mask(pairs, "sides")
                if label is None or masks[sha1] is None:
                    continue
                item = found.setdefault(sha1, {"label": label, "size": size, "seeds": set()})
                item["seeds"].add(run["seed"])
        keys = sorted(found)
        labels = [found[h]["label"] for h in keys]
        sizes = [found[h]["size"] for h in keys]
        item_seeds = [found[h]["seeds"] for h in keys]
        item_masks = [masks[h] for h in keys]
        classes = sorted(set(labels))
        entry = {"items": len(keys), "classes": len(classes)}
        # Profiles: the distinct side sets, with their items and the classes of those.
        profile_of: dict[int, int] = {}
        members: list[list[int]] = []
        for i, mask in enumerate(item_masks):
            p = profile_of.setdefault(mask, len(members))
            if p == len(members):
                members.append([])
            members[p].append(i)
        profiles = list(profile_of)
        counts = [sorted(Counter(labels[i] for i in m).items()) for m in members]
        cards = [mask.bit_count() for mask in profiles]
        index = {c: j for j, c in enumerate(classes)}
        totals = [[0.0] * len(classes) for _ in classes]
        queries = []
        for p, mask in enumerate(profiles):
            distances = []
            for q, other in enumerate(profiles):
                shared = (mask & other).bit_count()
                union = cards[p] + cards[q] - shared
                distances.append(1 - shared / union if union else 0.0)
            # Sums of distances between the classes (over ordered pairs of items).
            towards = [0.0] * len(classes)
            for q, distance in enumerate(distances):
                if distance:
                    for label, n in counts[q]:
                        towards[index[label]] += distance * n
            for label, n in counts[p]:
                line = totals[index[label]]
                for j, value in enumerate(towards):
                    line[j] += n * value
            # The nearest items of other seeds of each item of this profile.
            ranked = sorted(range(len(profiles)), key=distances.__getitem__)
            for i in members[p]:
                level, nearest = None, []
                for q in ranked:
                    if level is not None and distances[q] > level:
                        break
                    hits = [j for j in members[q] if not item_seeds[j] & item_seeds[i]]
                    if hits:
                        level = distances[q]
                        nearest += hits
                if nearest:
                    queries.append((i, nearest))
        entry["queries"] = len(queries)
        entry["no_candidate"] = len(keys) - len(queries)
        entry["accuracy"], entry["balanced"] = _accuracy(queries, labels, rng)
        entry["majority"] = max(Counter(labels).values()) / len(labels) if labels else None
        entry["size"] = _accuracy(_size_queries(sizes, item_seeds), labels, rng)[0]
        null, separable_null = [], []
        for _ in range(PERMUTATIONS):
            shuffled = labels[:]
            rng.shuffle(shuffled)
            null.append(_accuracy(queries, shuffled, rng)[0])
            together, pairs, _apart = _separable(item_masks, shuffled)
            separable_null.append(together / pairs if pairs else None)
        entry["null_max"] = max((v for v in null if v is not None), default=None)
        entry["null_mean"] = _mean(null)
        together, pairs, apart = _separable(item_masks, labels)
        entry.update({"pairs": pairs, "separable_pairs": together,
                      "separable": together / pairs if pairs else None,
                      "separable_null_max": max((v for v in separable_null if v is not None),
                                                default=None),
                      "separable_classes": apart})
        # Mean distances within and between classes.
        n_of = Counter(labels)
        within = {c: totals[index[c]][index[c]] / (n_of[c] * (n_of[c] - 1)) if n_of[c] > 1
                  else None for c in classes}
        between = {(a, b): totals[index[a]][index[b]] / (n_of[a] * n_of[b])
                   for i, a in enumerate(classes) for b in classes[i + 1:]}
        group_of = {rule: _groups(within, between, factor) for rule, factor in GROUP_RULES.items()}
        entry["groups"] = {rule: len(set(g.values())) for rule, g in group_of.items()}
        entry["merged"] = {rule: [sorted(c for c in g if g[c] == root)
                                  for root in sorted(set(g.values()))
                                  if sum(1 for c in g if g[c] == root) > 1]
                           for rule, g in group_of.items()}
        entry["group_of"] = group_of
        entry["profiles"] = len(profiles)
        # The groups each run reaches, by position.
        k = _k(k_of, name) if k_of is not None else None
        runs = []
        for run in data["runs"]:
            first: dict[str, dict] = {rule: {} for rule in GROUP_RULES}
            classes_first: dict = {}
            for position, label in enumerate(run["labels"], 1):
                if label is None:
                    continue
                classes_first.setdefault(label, position)
                for rule, g in group_of.items():
                    first[rule].setdefault(g.get(label, label), position)
            row = {"seed": run["seed"], "arm": run["arm"], "inputs": len(run["sha1"]),
                   "groups_first": {rule: sorted(f.values()) for rule, f in first.items()}}
            if k is not None:
                row["groups@k"] = sum(p <= k for p in row["groups_first"]["1.0"])
                row["loose@k"] = sum(p <= k for p in row["groups_first"]["1.1"])
                row["classes@k"] = sum(p <= k for p in classes_first.values())
            runs.append(row)
        entry["runs"] = runs
        if k is not None:
            entry["k"] = k
            entry["at_k"] = {arm: {m: _median(r[m] for r in runs
                                              if r["arm"] == arm and r["inputs"])
                                   for m in ("classes@k", "groups@k", "loose@k")}
                             for arm in sorted({r["arm"] for r in runs})}
        result["subjects"][name] = entry
    rows = [e for e in result["subjects"].values() if e["accuracy"] is not None]
    if rows:
        lowest = min(rows, key=lambda e: e["accuracy"])
        highest = max(rows, key=lambda e: e["accuracy"])
        result["pooled"] = {
            "subjects": len(rows),
            "accuracy_median": statistics.median(e["accuracy"] for e in rows),
            "accuracy_mean": statistics.fmean(e["accuracy"] for e in rows),
            "accuracy_range": [lowest["accuracy"], highest["accuracy"]],
            "balanced_median": _median(e["balanced"] for e in rows),
            "majority_mean": _mean(e["majority"] for e in rows),
            "size_mean": _mean(e["size"] for e in rows),
            "null_max": max((e["null_max"] for e in rows if e["null_max"] is not None),
                            default=None),
            "above_null": sum(e["accuracy"] > (e["null_max"] or 0) for e in rows),
            "pairs": sum(e["pairs"] for e in rows),
            "separable_pairs": sum(e["separable_pairs"] for e in rows),
            "classes": sum(e["classes"] for e in rows),
            "separable_classes": sum(e["separable_classes"] for e in rows),
            "groups": {rule: sum(e["groups"][rule] for e in rows) for rule in GROUP_RULES}}
        for e, key in ((lowest, "lowest"), (highest, "highest")):
            result["pooled"][key] = next(n for n, v in result["subjects"].items() if v is e)
    return result


def _size_queries(sizes: list[int], item_seeds: list[set]) -> list[tuple[int, list[int]]]:
    """Per item, its nearest items in size among those of other seeds (all equidistant ones)."""
    by_size: dict[int, list[int]] = defaultdict(list)
    for i, size in enumerate(sizes):
        by_size[size].append(i)
    values = sorted(by_size)
    queries = []
    for i, size in enumerate(sizes):
        at = bisect_left(values, size)
        low, high = at, at + 1  # values[low] is the item's own size, searched first
        best, nearest = None, []
        while low >= 0 or high < len(values):
            # The nearer of the next sizes below and above.
            down = size - values[low] if low >= 0 else math.inf
            up = values[high] - size if high < len(values) else math.inf
            distance = min(down, up)
            if best is not None and distance > best:
                break
            for j in (low, high):
                if 0 <= j < len(values) and abs(values[j] - size) == distance:
                    hits = [m for m in by_size[values[j]] if not item_seeds[m] & item_seeds[i]]
                    if hits:
                        best = distance
                        nearest += hits
            if down == distance:
                low -= 1
            if up == distance:
                high += 1
        if nearest:
            queries.append((i, nearest))
    return queries
