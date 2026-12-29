"""Language membership of generated outputs, for the subjects' tests.

`parse_back` decides whether each output lies in the bounded language of the subject's
specification: a parse with the specification that also satisfies every constraint, with the
derivation tree it finds. Where the fork's parser cannot parse the language back (`:=`
generators in PNG and its variants; minutes per input in TAR and bmp_rich),
membership is decided by the exact tests of harness/baselines/membership.py and no tree is
given.
"""

from __future__ import annotations

import dataclasses
import itertools
import time
from pathlib import Path


def trees_for(grammar, constraints, raws: list[bytes], max_parses: int = 4096) -> list:
    """For each raw output, a derivation tree of `grammar` satisfying all `constraints`, or None.

    Grammars can be ambiguous, so up to `max_parses` parses are tried and the first one meeting
    every constraint is kept. TGA: 0x81 is a packet header or a pixel byte. Where adjacent
    repetitions can split one payload many ways, the parser may list the constraint-satisfying
    split late, so a small cap rejects valid outputs. Beware: the fork's parser memoizes per
    input, and an enumeration cut short is all that a later `parse_multiple` of the same bytes
    returns, so parse each distinct output once, with one cap.
    """
    trees = []
    for raw in raws:
        try:
            candidates = itertools.islice(grammar.parse_multiple(raw), max_parses)
            tree = next(
                (t for t in candidates if all(c.check(t) for c in constraints)), None
            )
        except Exception:
            tree = None
        trees.append(tree)
    return trees


@dataclasses.dataclass
class ParseBack:
    """Bounded-language membership and derivation trees of distinct outputs.

    `trees[raw]` is None for an output without a tree: outside the language, or a format whose
    membership is decided by membership.py (`grammar` is then None too).
    """

    member: dict[bytes, bool]
    trees: dict[bytes, object]
    method: str
    grammar: Path | None
    seconds: float


def parse_back(format_name: str, raws: list[bytes]) -> ParseBack:
    """Decide the language membership of each distinct output in `raws`, with trees where the
    specification parses."""
    from fandango.language.parse.parse import parse

    from harness import formats
    from harness.baselines import membership

    started = time.perf_counter()
    distinct = list(dict.fromkeys(raws))
    if format_name in membership.CHECKERS:
        member = {raw: membership.CHECKERS[format_name](raw) for raw in distinct}
        return ParseBack(member, dict.fromkeys(distinct), "exact test (harness/baselines/membership.py)",
                         None, time.perf_counter() - started)
    path = formats.load(format_name).fan_path
    method = "constraint-satisfying parse with the specification"
    if not distinct:  # nothing to parse: skip loading the specification
        return ParseBack({}, {}, method, path, 0.0)
    with path.open() as source:
        grammar, constraints = parse(source, use_cache=False)
    trees = dict(zip(distinct, trees_for(grammar, constraints, distinct)))
    member = {raw: tree is not None for raw, tree in trees.items()}
    return ParseBack(member, trees, method, path, time.perf_counter() - started)
