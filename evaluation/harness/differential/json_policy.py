"""JSON: the implementations, the comparison policy and the input features.

The bounded language is that of harness/formats/json.py: strict UTF-8 without a byte-order
mark, one RFC 8259 value with nothing but JSON whitespace around it, no NaN or Infinity, no
unpaired surrogate (escaped or not), and containers nested at most two deep. Python's `json`
decides validity, so within those bounds the language holds every number lexeme, duplicate
member names and every escape, \\u0000 included. RFC 8259 leaves several readings of such
inputs to the implementation. The policy below fixes one reading for each, so that a
disagreement on an input of the bounded language is either a defect or one of the
ambiguities the features name. scripts/defects.py runs the adapters on the suites of
json_large (harness/formats/json_large.py), whose language nests up to four deep and bounds
the length of strings and numbers.

Values. Each driver reports the decoded value as a typed tree (drivers/json.h): numbers as
the library's lexeme where it keeps one, otherwise its value printed exactly (%.17g, or the
integer); strings and member names as the bytes of their UTF-8; members in the library's
order, duplicates included when the library keeps them. values.normalize_json then applies:

1. Numbers compare as the nearest IEEE 754 double (RFC 8259 s6: "good interoperability can be
   achieved" within double precision; I-JSON, RFC 7493 s2.2). An integer of magnitude at most
   2^53 is exact either way; beyond that a library that keeps int64 and one that rounds to a
   double agree. A lexeme with more than 17 significant digits compares by its correctly
   rounded double, so a library that rounds differently disagrees (a defect). cJSON copies at
   most 63 characters of a number into a buffer and rejects a longer lexeme (feature "number
   lexeme longer than 63 characters").
2. The sign of zero is not compared: "-0", "-0.0" and a negative number that underflows read
   as 0. JSON has the lexeme but RFC 8259 gives it no value, and integer readings of "-0" are 0.
3. Range. RFC 8259 s6 allows limits on the range of numbers. A lexeme whose nearest double is
   infinite (1e400) reads as infinity where a library returns it (cJSON, json-c, Python, Go,
   serde_json, JSON.parse, and the lexeme-keeping drivers) and is rejected by jansson,
   nlohmann/json, RapidJSON, simdjson and sonic-rs. jansson rejects an integer lexeme outside
   int64; simdjson one outside int64 and uint64; json-c in its default (non-strict) mode
   saturates it to the nearest 64-bit bound; the rest round it to a double. These are the
   documented limits of each library; the features "number beyond double range", "integer
   beyond int64" and "integer beyond 64 bits" mark the inputs.
4. Duplicate member names: the last member wins (RFC 8259 s4 calls the behaviour
   unpredictable; it is the reading of JSON.parse, Python, json-c, nlohmann/json, serde_json
   and every map-based decoder here). Drivers of libraries that keep every member report all of
   them, and the normalizer keeps the last. A library that kept the first would disagree; the
   feature "duplicate names" marks the inputs.
5. Member order is not compared (an object is "an unordered collection", RFC 8259 s4).
6. Strings and names compare as their Unicode scalar values (the UTF-8 bytes), after escapes
   are resolved: "\\/" is "/", an escaped surrogate pair is its scalar. U+0000 is a value like
   any other. cJSON (values and member names) and json-c (member names) hold strings as C
   strings and end them at U+0000, and jansson rejects U+0000 in a member name; that is data
   loss, reported (features "U+0000 in a string" and "U+0000 in a member name").
7. Depth: the bounded languages nest at most two (json) and four (json_large) deep, below
   every library's limit (json-c's default of 32 is the lowest). RFC 8259 s9 allows a limit,
   so a rejection of deeper conformance files is a documented choice.

Each library runs with its defaults except where a flag makes it accept standard JSON:
jansson with JSON_DECODE_ANY (scalars at the top level) and JSON_ALLOW_NUL (\\u0000),
RapidJSON with kParseValidateEncodingFlag and kParseFullPrecisionFlag (see its driver), yyjson
with numbers as raw lexemes, serde_json with arbitrary_precision. orjson is not listed: it
builds yyjson in and parses with it.
"""
from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation

from harness.differential import values
from harness.differential.core import Comparator, Implementation
from harness.differential.data_adapters import NODE_VERSION, cxx, godata, node, pydata, rsdata
from harness.differential.registry import _c, _c_plain, _go, _py, _rust

NORMALIZE = values.normalize_json


def implementations() -> list[Implementation]:
    plain = "library not instrumented; driver built with sanitizers"
    return [
        _c("cjson", "1.7.18", "cjson", NORMALIZE),
        _c("yyjson", "0.13.0", "yyjson", NORMALIZE),
        _c_plain("json-c", "system package", "json-c", NORMALIZE, note=plain),
        _c_plain("simdjson", "system package", "simdjson", NORMALIZE, note=plain),
        _c("jansson", "2.15.1", "jansson", NORMALIZE),
        cxx("nlohmann-json", "3.12.0", "nlohmann-json", NORMALIZE),
        cxx("rapidjson", "commit 24b5e7a", "rapidjson", NORMALIZE),
        _py("python-json", "Python 3.14.7", "json", "json", NORMALIZE),
        pydata("ujson", "6.0.0", "ujson", NORMALIZE, language="C (Python extension)"),
        _go("go-encoding/json", "Go 1.27.1", "encoding/json", NORMALIZE),
        godata("go-goccy/go-json", "0.11.2", "goccy/go-json", NORMALIZE),
        _rust("rust-serde_json", "1.0.154", "serde_json", NORMALIZE),
        rsdata("rust-sonic-rs", "0.5.10", "sonic-rs", NORMALIZE),
        node("js-JSON.parse", NODE_VERSION, "json", NORMALIZE),
    ]


def comparator() -> Comparator:
    return values.json_comparator()


_INT64_MIN, _INT64_MAX, _UINT64_MAX = -(2 ** 63), 2 ** 63 - 1, 2 ** 64 - 1


def _significant_digits(number: Decimal) -> int:
    digits = "".join(map(str, number.as_tuple().digits)).lstrip("0").rstrip("0")
    return len(digits)


def features(raw: bytes) -> list[str]:
    """The implementation-defined readings an input exercises (policy points 1 to 6)."""
    found: set[str] = set()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return ["not UTF-8"]

    def number(lexeme: str) -> str:
        if len(lexeme) > 63:
            found.add("number lexeme longer than 63 characters")
        try:
            value = Decimal(lexeme)
        except InvalidOperation:  # an exponent beyond what Decimal holds
            exponent = int(lexeme.lower().rpartition("e")[2])
            found.add("number beyond double range" if exponent > 0
                      else "nonzero number that rounds to zero")
            return lexeme
        nearest = float(value)
        if value.is_zero() and lexeme.startswith("-"):
            found.add("negative zero")
        if nearest in (float("inf"), float("-inf")):
            found.add("number beyond double range")
        elif nearest == 0 and not value.is_zero():
            found.add("nonzero number that rounds to zero")
        if not any(c in lexeme for c in ".eE"):
            integer = int(lexeme)
            if not _INT64_MIN <= integer <= _UINT64_MAX:
                found.add("integer beyond 64 bits")
            elif integer > _INT64_MAX:
                found.add("integer beyond int64")
            elif abs(integer) > 2 ** 53:
                found.add("integer beyond 2^53")
        if _significant_digits(value) > 17:
            found.add("more than 17 significant digits")
        return lexeme

    def members(pairs: list) -> dict:
        names = [name for name, _ in pairs]
        if len(set(names)) != len(names):
            found.add("duplicate names")
        if any("\x00" in name for name in names):
            found.add("U+0000 in a member name")
        return dict(pairs)

    def constant(name: str) -> str:
        found.add("NaN or Infinity literal")
        return name

    try:
        value = json.JSONDecoder(parse_int=number, parse_float=number, parse_constant=constant,
                                 object_pairs_hook=members).decode(text)
    except (ValueError, RecursionError):
        return sorted(found | {"not JSON (Python json)"})
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if "\x00" in item:
                found.add("U+0000 in a string")
            if any(ord(c) > 0xFFFF for c in item):
                found.add("character outside the BMP")
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, dict):
            stack.extend(item.values())
    if "\\u" in text and any(f"\\u{p}" in text.lower() for p in ("d8", "d9", "da", "db")):
        found.add("escaped surrogate pair")
    return sorted(found)
