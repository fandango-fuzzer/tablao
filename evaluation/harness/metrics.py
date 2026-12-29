"""Input-diversity metrics over a set of outputs.

Three complementary views of how varied a test suite is:
  1. GRAMMAR / k-PATH COVERAGE: how much of the grammar's structure is exercised, the number
     of distinct production rules used and of distinct nonterminal paths of length up to k
     (k-paths). More means the suite reaches more of the language.
  2. UNIQUE-OUTPUT + SIZE SPREAD: distinct outputs (catches mode collapse) and the standard
     deviation / Shannon entropy of output sizes (catches "all the same shape").
  3. PAIRWISE STRUCTURAL DISTANCE: mean Jaccard distance between outputs' structural-feature
     sets (productions + 2-paths), over sampled pairs: how different outputs are from each
     other, not merely how many.

All operate on `DerivationTree`s, so they compare the arms on the same grammar (the coverage
denominators cancel; absolute counts are directly comparable).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass


def _sym(node) -> str:
    """A stable symbol label: the nonterminal name, or the terminal's literal value."""
    sym = node.symbol
    if sym.is_non_terminal:
        return sym.name()
    return f"'{node!s}'"


def _walk_features(tree, k: int = 3):
    """Yield this tree's production rules and its length<=k nonterminal paths.

    Returns (productions, kpaths): productions are ``"A -> b c"`` strings for each nonterminal
    node (RHS uses child nonterminal names and terminal literals); kpaths are tuples of up to
    `k` nonterminal names along nested chains.
    """
    productions: set[str] = set()
    kpaths: set[tuple[str, ...]] = set()

    def visit(node, trail: tuple[str, ...]) -> None:
        sym = node.symbol
        if sym.is_non_terminal:
            trail = (trail + (sym.name(),))[-k:]
            for i in range(len(trail)):
                kpaths.add(trail[i:])
            kids = node.children
            if kids:
                rhs = " ".join(_sym(c) for c in kids)
                productions.add(f"{sym.name()} -> {rhs}")
        for c in node.children:
            visit(c, trail)

    visit(tree, ())
    return productions, kpaths


def _features(tree) -> frozenset:
    """A tree's structural-feature set (productions + 2-paths) for pairwise distance."""
    prods, kpaths = _walk_features(tree, k=2)
    return frozenset(prods | {f"path:{'/'.join(p)}" for p in kpaths})


@dataclass
class Diversity:
    n: int
    distinct_productions: int
    distinct_kpaths: int
    unique_outputs: int
    size_mean: float
    size_stdev: float
    size_entropy: float
    mean_pairwise_distance: float

    def row(self) -> str:
        return (
            f"prod={self.distinct_productions:5d}  kpath={self.distinct_kpaths:6d}  "
            f"uniq={self.unique_outputs:5d}/{self.n:<5d}  "
            f"size~{self.size_mean:6.0f}±{self.size_stdev:<6.0f}  "
            f"H(size)={self.size_entropy:4.2f}  dist={self.mean_pairwise_distance:.3f}"
        )


def _entropy(values: list[int]) -> float:
    """Shannon entropy (bits) of the output-size distribution."""
    if not values:
        return 0.0
    counts: dict[int, int] = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    total = len(values)
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


def diversity(trees: list, raws: list[bytes], *, pair_samples: int = 400, seed: int = 0) -> Diversity:
    """Compute the diversity metrics over a list of trees and their serialized bytes."""
    all_prods: set[str] = set()
    all_kpaths: set[tuple[str, ...]] = set()
    feats: list[frozenset] = []
    for t in trees:
        prods, kpaths = _walk_features(t, k=3)
        all_prods |= prods
        all_kpaths |= kpaths
        feats.append(_features(t))

    sizes = [len(r) for r in raws]
    size_mean = sum(sizes) / len(sizes) if sizes else 0.0
    size_stdev = (
        math.sqrt(sum((s - size_mean) ** 2 for s in sizes) / len(sizes)) if sizes else 0.0
    )

    rng = random.Random(seed)
    dists: list[float] = []
    if len(feats) >= 2:
        for _ in range(pair_samples):
            a, b = rng.sample(range(len(feats)), 2)
            fa, fb = feats[a], feats[b]
            union = fa | fb
            inter = fa & fb
            dists.append(1.0 - (len(inter) / len(union) if union else 1.0))
    mean_dist = sum(dists) / len(dists) if dists else 0.0

    return Diversity(
        n=len(trees),
        distinct_productions=len(all_prods),
        distinct_kpaths=len(all_kpaths),
        unique_outputs=len(set(raws)),
        size_mean=size_mean,
        size_stdev=size_stdev,
        size_entropy=_entropy(sizes),
        mean_pairwise_distance=mean_dist,
    )


def byte_ngram_distance(raws: list[bytes], *, n: int = 4, pair_samples: int = 400,
                        seed: int = 0) -> float:
    """Mean Jaccard distance between the byte n-gram sets of distinct outputs.

    Needs no derivation tree: it measures the bytes alone. Pairs are sampled as in
    `diversity`; an output shorter than `n` is its own single n-gram.
    """
    distinct = list(dict.fromkeys(raws))
    if len(distinct) < 2:
        return 0.0
    grams = [frozenset(raw[i:i + n] for i in range(max(1, len(raw) - n + 1)))
             for raw in distinct]
    rng = random.Random(seed)
    total = 0.0
    for _ in range(pair_samples):
        a, b = rng.sample(range(len(grams)), 2)
        union = grams[a] | grams[b]
        total += 1.0 - len(grams[a] & grams[b]) / len(union) if union else 0.0
    return total / pair_samples
