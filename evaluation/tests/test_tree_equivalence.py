"""Faster tree operations and regular-expression draws against the code they replaced.

Tablao's sampler counts the tree nodes each draw builds (`nodes_created`) to decide how many
candidates a step draws, so a rewrite of a tree operation must build the same nodes, not just
an equal tree, or a fixed seed no longer reproduces a run. The reference functions below are the
earlier code, kept verbatim apart from the recursion. A regular-expression draw must give the
same string and consume the same random numbers as `exrex.getone`.
"""

import random

import exrex
import pytest

from fandango.evolution.algorithm.tablao.sampler import tree_features
from fandango.language.grammar.nodes.non_terminal import NonTerminalNode
from fandango.language.grammar.regex_sampler import getone
from fandango.language.parse.parse import parse
from fandango.language.symbols import NonTerminal, Terminal
from fandango.language.tree import (
    ChildStep,
    DerivationTree,
    SourceStep,
    nodes_created,
)
from fandango.language.tree_value import TreeValue

# A generator (`:=`) whose source holds a field, so a replacement inside the source makes
# the generator output be derived anew.
_ZLIB = (
    "<start> ::= <lenfield> <payload> <tail>\n"
    "<lenfield> ::= <byte> <byte> <byte> <byte>\n"
    "<payload> ::= rb'[\\x00-\\xff]*' := zlib.compress(bytes(<block>))\n"
    "<block> ::= b'\\x00' <pixel> := zlib.decompress(bytes(<payload>))\n"
    "<pixel> ::= <byte>{1,8}\n"
    "<tail> ::= <item>{0,6}\n"
    "<item> ::= <byte> | 'a' <digit>\n"
    "<digit> ::= '0' | '1' | '2'\n"
    "<byte> ::= rb'[\\x00-\\xff]'\n"
    "import zlib\n"
)

# Text and nested repetitions.
_TEXT = (
    "<start> ::= <record>{1,4}\n"
    "<record> ::= <key> '=' <value> ';'\n"
    "<key> ::= <letter>+\n"
    "<value> ::= <digit>+ | <letter> <value>\n"
    "<letter> ::= 'a' | 'b' | 'c'\n"
    "<digit> ::= '0' | '1' | '2'\n"
)


def _reference_replace_multiple(
    tree, grammar, replacements, path_to_replacement=None, current_path=None
):
    if path_to_replacement is None:
        path_to_replacement = dict()
        for replacee, replacement in replacements:
            path_to_replacement[replacee.get_choices_path()] = replacement

    if current_path is None:
        current_path = tree.get_choices_path()

    if (
        current_path in path_to_replacement
        and tree.symbol == path_to_replacement[current_path].symbol
        and not tree.read_only
    ):
        new_subtree = path_to_replacement[current_path].deepcopy(
            copy_children=True, copy_params=False, copy_parent=False
        )
        new_subtree.origin_repetitions = list(tree.origin_repetitions)
        new_children = []
        for i, child in enumerate(new_subtree._children):
            new_children.append(
                _reference_replace_multiple(
                    child, grammar, replacements, path_to_replacement,
                    current_path + (ChildStep(i),),
                )
            )
        new_subtree.set_children(new_children)
        new_subtree._parent = tree.parent
        grammar.populate_sources(new_subtree)
        return new_subtree

    regen_children = False
    regen_params = False
    new_children = []
    sources = []
    for i, param in enumerate(tree._sources):
        new_param = _reference_replace_multiple(
            param, grammar, replacements, path_to_replacement,
            current_path + (SourceStep(i),),
        )
        sources.append(new_param)
        if new_param != param:
            regen_children = True
    for i, child in enumerate(tree._children):
        new_child = _reference_replace_multiple(
            child, grammar, replacements, path_to_replacement,
            current_path + (ChildStep(i),),
        )
        new_children.append(new_child)
        if new_child != child:
            regen_params = True

    new_tree = DerivationTree(
        tree.symbol,
        new_children,
        sender=tree.sender,
        recipient=tree.recipient,
        sources=sources,
        read_only=tree.read_only,
        origin_repetitions=list(tree.origin_repetitions),
    )
    new_tree._parent = tree.parent

    if new_tree.symbol not in grammar.generators:
        new_tree.sources = []
        return new_tree

    if regen_children:
        self_is_generator_child = False
        current = tree
        current_parent = tree.parent
        while current_parent is not None:
            if current in current_parent.sources:
                break
            elif current in current_parent.children and grammar.is_use_generator(
                current_parent
            ):
                self_is_generator_child = True
                break
            current = current_parent
            current_parent = current_parent.parent

        if self_is_generator_child:
            new_tree.sources = []
        else:
            new_tree.set_children(grammar.derive_generator_output(new_tree))
            for child in new_tree.children:
                child.set_all_read_only(True)
    elif regen_params:
        new_tree.sources = grammar.derive_sources(new_tree)

    return new_tree


def _reference_find_all_nodes(tree, symbol, exclude_read_only=True):
    nodes = []
    if tree.symbol.is_non_terminal:
        if tree.symbol == symbol and not (exclude_read_only and tree.read_only):
            nodes.append(tree)
        for child in tree._children:
            nodes.extend(_reference_find_all_nodes(child, symbol, exclude_read_only))
        for param in tree._sources:
            nodes.extend(_reference_find_all_nodes(param, symbol, exclude_read_only))
    return nodes


def _shape(tree):
    """Everything about a tree that generation can observe."""
    return (
        type(tree.symbol).__name__,
        tree.symbol.format_as_spec(),
        tree.sender,
        tree.recipient,
        tree.read_only,
        tuple(tree.origin_repetitions),
        tree.size(),
        tuple(_shape(child) for child in tree.children),
        tuple(_shape(source) for source in tree.sources),
    )


def _grammar(spec):
    grammar, _constraints = parse(spec, use_stdlib=False, use_cache=False)
    return grammar


def _nonterminals(tree):
    nodes, stack = [], [tree]
    while stack:
        node = stack.pop()
        if node.symbol.is_non_terminal:
            nodes.append(node)
        stack.extend(node.children)
        stack.extend(node.sources)
    return nodes


def _replacements(grammar, tree, rng):
    """A few nonterminal nodes of `tree`, each with the subtree of the same symbol from
    another fuzzed tree."""
    donors: dict = {}
    for node in _nonterminals(grammar.fuzz(NonTerminal("<start>"), max_nodes=200)):
        donors.setdefault(node.symbol, []).append(node)
    candidates = [
        node for node in _nonterminals(tree)
        if node.parent is not None and node.symbol in donors
    ]
    chosen = rng.sample(candidates, k=min(len(candidates), rng.randint(1, 3)))
    return [
        (node, rng.choice(donors[node.symbol]).deepcopy(copy_parent=False))
        for node in chosen
    ]


def _replace_runs(spec, replace):
    """Fuzz trees and replace a few of their subtrees with `replace`, on a fresh grammar
    (deriving generator outputs fills the grammar's parse cache, which changes how many
    nodes later derivations build). Returns (nodes built, result) per replacement."""
    grammar = _grammar(spec)
    rng = random.Random(7)
    runs = []
    for seed in range(40):
        random.seed(seed)
        tree = grammar.fuzz(NonTerminal("<start>"), max_nodes=rng.randint(20, 200))
        replacements = _replacements(grammar, tree, rng)
        before = nodes_created()
        result = replace(tree, grammar, replacements)
        runs.append((nodes_created() - before, result))
    return runs


# Without generators only: Fandango 1.3.2 itself changed what a replacement does to the output
# of a generator, so the reference no longer describes that case.
@pytest.mark.parametrize("spec", [_TEXT], ids=["text"])
def test_replace_multiple_builds_the_same_tree_and_the_same_nodes(spec):
    expected = _replace_runs(spec, _reference_replace_multiple)
    actual = _replace_runs(
        spec, lambda tree, grammar, replacements: tree.replace_multiple(grammar, replacements)
    )
    for (actual_nodes, actual_tree), (expected_nodes, expected_tree) in zip(actual, expected):
        assert actual_nodes <= expected_nodes  # it copies no more than the reference does
        assert _shape(actual_tree) == _shape(expected_tree)
        assert hash(actual_tree) == hash(expected_tree)
        assert actual_tree.to_bytes() == expected_tree.to_bytes()


def test_find_all_nodes_keeps_the_order_and_skips_read_only_nodes():
    grammar = _grammar(_ZLIB)
    for seed in range(20):
        random.seed(seed)
        tree = grammar.fuzz(NonTerminal("<start>"), max_nodes=150)
        for symbol in grammar.rules:
            for exclude in (True, False):
                actual = tree.find_all_nodes(symbol, exclude)
                expected = _reference_find_all_nodes(tree, symbol, exclude)
                assert [id(n) for n in actual] == [id(n) for n in expected]


def _reference_value(tree):
    """The tree's value, its terminals appended one by one."""
    if tree.symbol.is_terminal:
        return tree.symbol.value()
    value = TreeValue.empty()
    for child in tree.children:
        value = value.append(_reference_value(child))
    return value


def _leaf(value):
    return DerivationTree(Terminal(value))


@pytest.mark.parametrize(
    "leaves",
    [
        [],
        [""],
        ["", ""],
        ["ab", "c"],
        [b"\x00", b"\xff"],
        ["é", b"\xff", "x"],
        [b"\x01", "é"],
        ["a", 1, 0, 1, 0, 1, 0, 1, 0],
        [0, 1],
    ],
)
def test_value_matches_appending_the_terminals_one_by_one(leaves):
    inner = DerivationTree(NonTerminal("<inner>"), [_leaf(v) for v in leaves[1:]])
    tree = DerivationTree(
        NonTerminal("<start>"),
        ([_leaf(leaves[0])] if leaves else []) + [inner, DerivationTree(NonTerminal("<e>"))],
    )
    for node in tree.flattened():
        fast, slow = node.value(), _reference_value(node)
        assert fast == slow and fast.type_ == slow.type_


def test_value_of_fuzzed_trees():
    for spec in (_ZLIB, _TEXT):
        grammar = _grammar(spec)
        for seed in range(20):
            random.seed(seed)
            tree = grammar.fuzz(NonTerminal("<start>"), max_nodes=200)
            for node in tree.flattened():
                fast, slow = node.value(), _reference_value(node)
                assert fast == slow and fast.type_ == slow.type_
            assert TreeValue.empty().type_ == DerivationTree(NonTerminal("<x>")).value().type_


def _reference_nonterminal_fuzz(self, parent, grammar, max_nodes=100, in_message=False):
    """`NonTerminalNode.fuzz` as it was (the gmutator branch left out)."""
    dummy_current_tree = DerivationTree(self.symbol)
    parent.add_child(dummy_current_tree)
    if grammar.is_use_generator(dummy_current_tree):
        for nt in grammar.generator_dependencies(self.symbol):
            NonTerminalNode(nt, self._grammar_settings).fuzz(
                dummy_current_tree, grammar, max_nodes - 1
            )
        parameters = dummy_current_tree.children
        for p in parameters:
            p._parent = None
        generated = grammar.generate(self.symbol, parameters)
        for child in generated.children:
            child.set_all_read_only(True)
        generated.sender = self.sender
        generated.recipient = self.recipient
        parent.set_children(parent.children[:-1])
        parent.add_child(generated)
        return
    parent.set_children(parent.children[:-1])
    assign_sender = None
    assign_recipient = None
    if not in_message and self.sender is not None:
        assign_sender = self.sender
        assign_recipient = self.recipient
        in_message = True
    current_tree = DerivationTree(
        self.symbol, [], sender=assign_sender, recipient=assign_recipient, read_only=False
    )
    parent.add_child(current_tree)
    grammar[self.symbol].fuzz(current_tree, grammar, max_nodes - 1, in_message)


def _fuzz_runs(spec):
    grammar = _grammar(spec)
    runs = []
    for seed in range(30):
        random.seed(seed)
        before = nodes_created()
        tree = grammar.fuzz(NonTerminal("<start>"), max_nodes=20 + 10 * seed)
        runs.append((nodes_created() - before, _shape(tree), random.random()))
    return runs


@pytest.mark.parametrize("spec", [_ZLIB, _TEXT], ids=["generators", "text"])
def test_fuzzing_builds_the_same_trees_and_nodes(spec, monkeypatch):
    actual = _fuzz_runs(spec)
    monkeypatch.setattr(NonTerminalNode, "fuzz", _reference_nonterminal_fuzz)
    assert actual == _fuzz_runs(spec)


def _reference_tree_features(tree, k=3):
    def label(node):
        symbol = node.symbol
        return symbol.name() if symbol.is_non_terminal else f"'{node!s}'"

    features = set()
    stack = [(tree, ())]
    while stack:
        node, trail = stack.pop()
        symbol = node.symbol
        if symbol.is_non_terminal:
            trail = (trail + (symbol.name(),))[-k:]
            for start in range(len(trail)):
                features.add("path:" + "/".join(trail[start:]))
            features.add(
                f"{symbol.name()} -> "
                + (" ".join(label(c) for c in node.children) if node.children else "ε")
            )
        stack.extend((child, trail) for child in node.children)
    return features


def test_tree_features_match_the_reference():
    for spec in (_ZLIB, _TEXT):
        grammar = _grammar(spec)
        for seed in range(20):
            random.seed(seed)
            tree = grammar.fuzz(NonTerminal("<start>"), max_nodes=200)
            assert tree_features(tree) == _reference_tree_features(tree)


@pytest.mark.parametrize(
    "pattern",
    [
        r"[\x00-\xff]",
        r"[\x00-\x7f]{1,4}",
        "[a-c]{2,5}",
        "[^a-y]",
        "[aab]",
        r"(ab|[0-9])+x",
        r"\d\w[\s]",
        r"[\d_]",
        "a{0,30}",
        r"(?:[a-f]{2})*",
        r"(x[yz])\1",
        "[.]",
        ".",
        r"(?=[ab])[a-d]",
    ],
)
def test_regex_draws_match_exrex(pattern):
    for seed in range(60):
        random.seed(seed)
        expected = exrex.getone(pattern)
        state = random.getstate()
        random.seed(seed)
        assert getone(pattern) == expected
        assert random.getstate() == state
