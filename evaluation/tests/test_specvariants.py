"""Specification variants: rewrites keep the language, widenings remove one distinction."""

from __future__ import annotations

import logging
import random
from pathlib import Path

from fandango.api import Fandango
from fandango.evolution.algorithm.tablao.inference import infer_partition
from fandango.evolution.algorithm.tablao.sampler import PartitionSampler
from harness import specvariants as sv

ROOT = Path(__file__).resolve().parents[1]

SPEC = """<start> ::= <kind> <size> <record>
<kind> ::= <small> | <large>
<small> ::= b'a' | b'b'
<large> ::= b'c'
<size> ::= b'\\x01' | b'\\x02' | b'\\x04'
<record> ::= <a_record> | <b_record>
<a_record> ::= b'A' <byte>
<b_record> ::= b'B' <byte> <byte>

where bytes(<size>) != b'\\x03'
"""
SYMBOLS = ["<kind>", "<size>", "<record>"]


def _fan(text: str):
    return Fandango(text, logging_level=logging.CRITICAL, use_cache=False)


def test_rules_and_alternatives_are_read_from_the_text():
    assert sv.alternatives(sv.rule(SPEC, "<size>")) == ["b'\\x01'", "b'\\x02'", "b'\\x04'"]
    assert sv.flatten(SPEC, "<kind>") == [b"a", b"b", b"c"]
    assert sv.flatten(SPEC, "<record>") is None
    assert sv.alternatives("b'|' | (<a> | <b>) | <c>") == ["b'|'", "(<a> | <b>)", "<c>"]


def test_reorder_reverses_every_split_choice():
    text = sv.reorder(SPEC, SYMBOLS)
    assert sv.rule(text, "<size>") == "b'\\x04' | b'\\x02' | b'\\x01'"
    assert sv.rule(text, "<record>") == "<b_record> | <a_record>"


def test_membership_and_disjunction_widen_the_rule_and_constrain_it():
    text = sv.membership(SPEC, SYMBOLS)
    assert sv.rule(text, "<size>") == "<byte>"
    assert "where bytes(<size>) in [b'\\x01', b'\\x02', b'\\x04']" in text
    text = sv.disjunction(SPEC, SYMBOLS)
    assert "bytes(<size>) == b'\\x01' or bytes(<size>) == b'\\x02'" in text


def test_inline_flattens_helpers_and_outline_adds_them():
    text = sv.inline(SPEC, SYMBOLS)
    assert sv.rule(text, "<kind>") == "b'a' | b'b' | b'c'"
    outlined = sv.outline(SPEC, ["<size>"])
    assert sv.rule(outlined, "<size>") == "<size_v0> | <size_v1> | <size_v2>"
    assert sv.rule(outlined, "<size_v2>") == "b'\\x04'"


def test_every_rewrite_parses_and_infers_the_original_classes():
    random.seed(0)
    fan = _fan(SPEC)
    expected = len(infer_partition(fan.grammar, fan.constraints)[0])
    for name, rewrite in sv.REWRITES.items():
        fan = _fan(rewrite(SPEC, SYMBOLS))
        random.seed(0)
        classes, _report = infer_partition(fan.grammar, fan.constraints)
        assert len(classes) == expected, name


def test_widenings_complement_literal_choices_and_decouple_layouts():
    widenings = {w.name: w for w in sv.widenings(SPEC, SYMBOLS)}
    assert set(widenings) == {"kind", "size", "record"}
    size = widenings["size"]
    assert size.kind == "complement" and size.values == ("01", "02", "04")
    assert sv.rule(size.text, "<size>") == "<byte>"
    assert "bytes(<size>) not in [b'\\x01', b'\\x02', b'\\x04']" in size.text
    record = widenings["record"]
    assert record.kind == "decouple"
    assert sv.rule(record.text, "<a_record_decoupled>") == "b'B'"
    assert sv.rule(record.text, "<a_record>") == "<a_record_decoupled> <byte>"
    for widening in widenings.values():
        _fan(widening.text)


def test_a_widened_value_outside_the_choice_is_generated():
    widening = {w.name: w for w in sv.widenings(SPEC, SYMBOLS)}["size"]
    fan = _fan(widening.text)
    random.seed(0)
    trees = list(PartitionSampler(fan.grammar, fan.constraints).generate(4))
    assert all(t.to_bytes()[1:2] not in (b"\x01", b"\x02", b"\x04", b"\x03") for t in trees)


def test_readers_accept_valid_and_reject_broken_inputs():
    import json

    class Spec:
        harness_dir = "json"

    assert sv.reader_accepts(Spec, json.dumps({"a": [1, 2]}).encode())
    assert not sv.reader_accepts(Spec, b"{\"a\": [1, 2}")
    assert sv.reader_name(Spec) == "json"


def test_a_bounded_numeric_complement_is_written_as_literals():
    text = (ROOT / "specs" / "wave_large.fan").read_text()
    widened, values = sv.complement(text, "<bits>", "wave_large")
    assert b"\x10\x00" in values
    assert sv.rule(widened, "<bits>").startswith("b'\\x04\\x00' | b'\\x0c\\x00'")
    assert "WIDTHS[bytes(<encoding>)]" not in widened
    assert "not in" not in widened.split("<bits>")[-1]
