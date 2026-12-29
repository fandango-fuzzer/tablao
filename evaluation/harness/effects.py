"""The statistics of the evaluation, in pure Python.

The two-sided Mann-Whitney U test with a permutation p-value, the Vargha-Delaney Â12 with a
percentile bootstrap interval, and the Hodges-Lehmann shift with its distribution-free (Moses)
interval. `a` is Tablao throughout.
"""
from __future__ import annotations

import bisect
import functools
import math
import random
import statistics


def _ranks(values: list[float]) -> list[float]:
    """Average (fractional) ranks, 1-based; ties share the mean of their rank span."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return ranks


@functools.cache
def _u_counts(n1: int, n2: int) -> tuple[int, ...]:
    """How many of the C(n1 + n2, n1) orderings without ties give U = 0, 1, ..., n1 * n2: the
    coefficients of the Gaussian binomial prod_{i=1..n1} (1 - q^(n2+i)) / (1 - q^i)."""
    top = n1 * n2
    counts = [1] + [0] * top
    for i in range(1, n1 + 1):
        for u in range(top, n2 + i - 1, -1):  # times 1 - q^(n2+i)
            counts[u] -= counts[u - n2 - i]
        for u in range(i, top + 1):  # divided by 1 - q^i
            counts[u] += counts[u - i]
    return tuple(counts)


def _moses_k(n1: int, n2: int, alpha: float) -> int:
    """The order statistic d_(k) of the pairwise differences that bounds the shift with error
    at most `alpha` on one side: the largest k with P(U <= k - 1) < alpha. 0 if none does."""
    counts, total = _u_counts(n1, n2), math.comb(n1 + n2, n1)
    k, below = 0, 0
    for count in counts:
        below += count
        if below / total >= alpha:
            break
        k += 1
    return k


def hodges_lehmann(a: list[float], b: list[float], confidence: float = 0.95,
                   one_sided: bool = False) -> tuple[float, float, float]:
    """Hodges-Lehmann shift (median of all a_i - b_j) and its Moses interval.

    Returns (estimate, lower, upper). With `one_sided`, `lower` is the one-sided lower bound at
    `confidence` and `upper` is infinity. The bounds are order statistics of the pairwise
    differences chosen from the exact distribution of U without ties (distribution-free; ties
    make the interval conservative). When no order statistic reaches `confidence` (at 95 %, 3
    or fewer seeds per arm), the bound is infinite.
    """
    differences = sorted(x - y for x in a for y in b)
    if not differences:
        return 0.0, -math.inf, math.inf
    estimate = statistics.median(differences)
    alpha = round(1.0 - confidence, 12)
    k = _moses_k(len(a), len(b), alpha if one_sided else alpha / 2)
    lower = differences[k - 1] if k else -math.inf
    upper = math.inf if one_sided or not k else differences[len(differences) - k]
    return estimate, lower, upper


def a12_fast(a: list[float], b: list[float]) -> float:
    """Vargha-Delaney Â12, P(a > b) + P(a = b) / 2, by binary search over sorted `b`."""
    if not a or not b:
        return 0.5
    ordered = sorted(b)
    score = 0.0
    for value in a:
        below = bisect.bisect_left(ordered, value)
        equal = bisect.bisect_right(ordered, value) - below
        score += below + 0.5 * equal
    return score / (len(a) * len(b))


def a12_interval(a: list[float], b: list[float], resamples: int = 10_000, seed: int = 0,
                 confidence: float = 0.95) -> tuple[float, float]:
    """Percentile bootstrap interval of Â12, resampling each group with replacement."""
    if not a or not b:
        return 0.5, 0.5
    rng = random.Random(seed)
    values = sorted(
        a12_fast(rng.choices(a, k=len(a)), rng.choices(b, k=len(b))) for _ in range(resamples)
    )
    tail = (1 - confidence) / 2
    low = values[max(0, math.floor(tail * resamples))]
    high = values[min(resamples - 1, math.ceil((1 - tail) * resamples) - 1)]
    return low, high


def mann_whitney_permutation(a: list[float], b: list[float], resamples: int = 10_000,
                             seed: int = 0) -> float:
    """Two-sided permutation p-value of the Mann-Whitney U statistic.

    The pooled ranks (ties averaged) are fixed; group labels are permuted `resamples` times
    with a fixed seed, and p is the share of permutations, counting the observed one, whose U
    is at least as far from its mean as the observed U. Unlike the normal approximation, it
    keeps its level when most values tie, as coverage counts do once every arm saturates a
    parser.
    """
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return 1.0
    ranks = _ranks(a + b)
    centre = n1 * (n1 + n2 + 1) / 2.0
    observed = abs(sum(ranks[:n1]) - centre)
    if observed == 0:
        return 1.0
    rng = random.Random(seed)
    tolerance = 1e-9 * (1.0 + observed)
    extreme = sum(abs(sum(rng.sample(ranks, n1)) - centre) >= observed - tolerance
                  for _ in range(resamples))
    return (extreme + 1) / (resamples + 1)
