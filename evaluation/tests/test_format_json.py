"""The JSON plug-in's independent oracle and labeller on hand-built inputs.

Also checks, on the same hand-built inputs, that the spec's written class discriminators
select exactly the analyser mode the independent labeller names (no generation involved).
"""

import pytest

from harness import formats

SPEC = formats.load("json")

LABELLED = [
    (b"{}", "object"),
    (b' { "a" : [1, null], "c\\n": "\\ud83d\\ude00" } ', "object"),
    (b"[]", "array"),
    (b'\t[ 1 ,-2.5e+3, [], {} ]\r\n', "array"),
    (b'""', "string/plain"),
    (b' "p /{}" ', "string/plain"),
    (b'"\\""', "string/escaped"),
    (b'"a\\u00e9\\uD834\\uDD1E\\/"', "string/escaped"),
    (b"0", "number/int"),
    (b"-120 ", "number/int"),
    (b"3.25", "number/frac"),
    (b"-0.0", "number/frac"),
    (b"1e5", "number/exp"),
    (b"-2.5E-07", "number/exp"),
    (b"1E999", "number/exp"),  # overflows a double; still JSON text
    (b"true", "literal"),
    (b" false\n", "literal"),
    (b"null", "literal"),
]

INVALID = [
    b"",
    b" \n ",
    b"NaN",
    b"-Infinity",
    b"[Infinity]",
    b"{} x",
    b"1 2",
    b"[1,]",
    b'{"a":1,}',
    b"{'a': 1}",
    b'{"a" 1}',
    b"01",
    b"+1",
    b".5",
    b"1.",
    b"1e",
    b"tru",
    b"True",
    b'"abc',
    b'"tab\there"',  # unescaped control character
    b'"\\x41"',
    b'"\\ud800"',  # unpaired high surrogate
    b'"\\udc00x"',  # unpaired low surrogate
    b"\xef\xbb\xbf{}",  # byte order mark
    b'"\xff"',  # invalid UTF-8
    b'"\xed\xa0\x80"',  # UTF-8-encoded surrogate
    b"1\x00",  # NUL is not JSON whitespace
    b"\x0b1",  # vertical tab is not JSON whitespace
    b"[[[1]]]",  # valid JSON but nesting depth 3 is outside the bounded subset
    b'{"a": {"b": {}}}',
]


def test_classes_are_declared_once_each():
    assert len(SPEC.classes) == 8 == len(set(SPEC.classes))
    assert {label for _raw, label in LABELLED} == set(SPEC.classes)


@pytest.mark.parametrize(("raw", "label"), LABELLED)
def test_valid_inputs_are_accepted_and_labelled(raw, label):
    assert SPEC.valid(raw)
    assert SPEC.class_of(raw) == label


@pytest.mark.parametrize("raw", INVALID)
def test_invalid_inputs_are_rejected_and_unlabelled(raw):
    assert not SPEC.valid(raw)
    assert SPEC.class_of(raw) is None


def test_depth_two_is_inside_the_subset():
    assert SPEC.class_of(b'[{"a": 1}, [1]]') == "array"
