"""Tests of the JSON part of the differential harness: the comparison policy (json_policy.py),
the hand-built files, and every installed adapter on the hand-built files and on the
conformance suite.

Each adapter is compared with a reference computed here with Python's json. An adapter may
differ from it only on inputs whose features include a reading the policy documents for that
adapter (KNOWN). Adapters whose tool is missing, and a suite that was not fetched, are
skipped. No generated input is used.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]

from harness import formats  # noqa: E402
from harness.differential import handbuilt, json_policy, registry, values  # noqa: E402
from harness.differential.core import OK  # noqa: E402

SRC = ROOT / "build" / "differential" / "src"


def _hex(text: str) -> str:
    return text.encode("utf-8", "surrogatepass").hex()


# References -----------------------------------------------------------------------------------


def json_reference(raw: bytes):
    def tree(value):
        if value is None:
            return {"null": True}
        if value is True or value is False:
            return {"bool": value}
        if isinstance(value, str):
            return {"string": _hex(value)}
        if isinstance(value, list):
            return {"array": [tree(item) for item in value]}
        return value

    def members(pairs):
        return {"object": [[_hex(key), tree(item)] for key, item in pairs]}

    def number(lexeme):
        return {"number": lexeme}

    decoded = json.loads(raw, parse_int=number, parse_float=number, object_pairs_hook=members)
    return values.normalize_json(tree(decoded))


REFERENCE = {"json": json_reference}
POLICY = {"json": json_policy}

# Readings each adapter is documented to resolve differently from the reference (the feature
# names of the policies). Everything else must agree.
_RANGE = {"number beyond double range"}
_BIG = {"integer beyond 64 bits"}
_NUL = {"U+0000 in a string"}
_NUL_NAME = {"U+0000 in a member name"}
KNOWN = {
    ("json", "cjson"): _NUL | _NUL_NAME | {"number lexeme longer than 63 characters"},
    ("json", "json-c"): _NUL_NAME | _BIG,
    ("json", "jansson"): _RANGE | _BIG | _NUL_NAME | {"integer beyond int64"},
    ("json", "simdjson"): _RANGE | _BIG,
    ("json", "nlohmann-json"): _RANGE,
    ("json", "rapidjson"): _RANGE,
    ("json", "rust-sonic-rs"): _RANGE,
}


def _check_adapter(fmt: str, adapter, cases: dict[str, bytes], expected=None) -> list[str]:
    """Cases on which the adapter differs from the reference without a known reason."""
    if not adapter.available():
        pytest.skip(f"{adapter.name} is not installed (harness/differential/build.sh)")
    names = list(cases)
    outcomes = adapter.run([cases[name] for name in names], formats.load(fmt).extension)
    comparator = registry.comparator(fmt)
    known = KNOWN.get((fmt, adapter.name), set())
    unexplained = []
    for name, outcome in zip(names, outcomes):
        raw = cases[name]
        reference = expected[name] if expected is not None else REFERENCE[fmt](raw)
        if outcome.kind == OK and comparator.agree(reference, outcome.value, raw):
            continue
        if known & set(POLICY[fmt].features(raw)):
            continue
        detail = outcome.value if outcome.kind == OK else f"{outcome.kind} {outcome.detail}"
        unexplained.append(f"{name}: {str(detail)[:200]}")
    return unexplained


def _adapters(fmt: str):
    return [pytest.param(adapter, id=adapter.name) for adapter in registry.implementations(fmt)]


# The hand-built files -------------------------------------------------------------------------


@pytest.mark.parametrize("fmt", ["json"])
def test_handbuilt_cases_lie_where_their_names_say(fmt):
    assert handbuilt.check(fmt) == []


@pytest.mark.parametrize("fmt", ["json"])
def test_reference_reads_every_handbuilt_case(fmt):
    for name, raw in handbuilt.cases(fmt).items():
        assert REFERENCE[fmt](raw) is not None, name


@pytest.mark.parametrize("adapter", _adapters("json"))
def test_json_adapters_on_handbuilt_files(adapter):
    cases = {k: v for k, v in handbuilt.cases("json").items() if not k.startswith("outside-")}
    assert _check_adapter("json", adapter, cases) == []


# Conformance suites ---------------------------------------------------------------------------


@pytest.mark.parametrize("adapter", _adapters("json"))
def test_json_adapters_on_jsontestsuite_accept_files(adapter):
    suite = SRC / "JSONTestSuite" / "test_parsing"
    if not suite.is_dir():
        pytest.skip("JSONTestSuite is not fetched (harness/differential/fetch.py)")
    cases = {p.name: p.read_bytes() for p in sorted(suite.glob("y_*.json"))}
    assert _check_adapter("json", adapter, cases) == []


# Policies -------------------------------------------------------------------------------------


def test_json_numbers_with_exponents_beyond_decimal():
    normalize = values.normalize_json
    assert normalize({"number": "1e100000000000000000000"}) == {"float": "inf"}
    assert normalize({"number": "-1e100000000000000000000"}) == {"float": "-inf"}
    assert normalize({"number": "1e-100000000000000000000"}) == {"int": "0"}
    assert normalize({"number": "0e100000000000000000000"}) == {"int": "0"}
    assert normalize({"number": "-0"}) == normalize({"number": "0.0"}) == {"int": "0"}


def test_json_features_name_the_policy_readings():
    features = json_policy.features
    assert "duplicate names" in features(b'{"a": 1, "a": 2}')
    assert "number beyond double range" in features(b"[1e400]")
    assert "number beyond double range" in features(b"1e100000000000000000000")
    assert "integer beyond 64 bits" in features(b"18446744073709551616")
    assert features(b"18446744073709551615") == ["integer beyond int64",
                                                  "more than 17 significant digits"]
    assert "U+0000 in a string" in features(b'"a\\u0000"')
    assert "U+0000 in a member name" in features(b'{"\\u0000": 1}')
    assert "negative zero" in features(b"-0.0")
    assert features(b"[1, 2]") == []


@pytest.mark.parametrize("fmt", ["json"])
def test_data_formats_have_independent_adapters_and_a_policy(fmt):
    adapters = registry.implementations(fmt)
    assert len(adapters) >= 6
    assert len({a.name for a in adapters}) == len(adapters)
    assert registry.features(fmt) is POLICY[fmt].features
    assert registry.comparator(fmt) is not None
