"""JSON (RFC 8259, bounded subset): small specification for the tests, parsed by cJSON 1.7.18.

The oracle and the labeller share nothing with cJSON: they decode the bytes as strict UTF-8 and
parse them with Python's own `json` decoder, rejecting the non-JSON constants NaN/Infinity,
anything but JSON whitespace around the value (full-input consumption), a byte order mark, and
strings holding an unpaired surrogate (I-JSON, RFC 7493 s2.1). The bounded subset of
`specs/json.fan` additionally limits container nesting to depth 2; the labeller
classifies the top-level value from the parsed type and its own source token. An input with a
MUST-level violation of RFC 8259 that `harness.strict` finds is invalid too.
"""

from __future__ import annotations

import json

from harness import strict
from harness.formats.base import FormatSpec

# RFC 8259 s2: the only insignificant whitespace.
_WS = " \t\n\r"
# Container nesting bound of the spec: a top-level container counts as depth 1.
MAX_DEPTH = 2

CLASSES = (
    "object",
    "array",
    "string/plain",
    "string/escaped",
    "number/int",
    "number/frac",
    "number/exp",
    "literal",
)


def _reject_constant(name: str) -> None:
    raise ValueError(f"not a JSON value: {name}")


_DECODER = json.JSONDecoder(parse_constant=_reject_constant, strict=True)


def _unicode_scalars_only(value: object) -> bool:
    """No string (value or member name) holds a surrogate code point."""
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            try:
                item.encode("utf-8")
            except UnicodeEncodeError:
                return False
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
    return True


def _depth(value: object) -> int:
    """Container nesting depth: 0 for a scalar, 1 for a flat object/array, ..."""
    if isinstance(value, dict):
        return 1 + max((_depth(v) for v in value.values()), default=0)
    if isinstance(value, list):
        return 1 + max((_depth(v) for v in value), default=0)
    return 0


def _parse(raw: bytes) -> tuple[object, str] | None:
    """(value, top-level source token) of a strict JSON text, or None if it is not one."""
    try:
        text = raw.decode("utf-8")  # strict: invalid UTF-8 and encoded surrogates fail here
    except UnicodeDecodeError:
        return None
    if text.startswith("﻿"):
        return None  # a BOM is not JSON text (RFC 8259 s8.1)
    start = len(text) - len(text.lstrip(_WS))
    try:
        value, end = _DECODER.raw_decode(text, start)
    except (ValueError, RecursionError):
        return None
    if text[end:].strip(_WS):
        return None  # anything but whitespace after the value: input not fully consumed
    if not _unicode_scalars_only(value):
        return None
    return value, text[start:end]


def _label(value: object, token: str) -> str:
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, str):
        return "string/escaped" if "\\" in token else "string/plain"
    if value is None or isinstance(value, bool):
        return "literal"
    if isinstance(value, int):
        return "number/int"
    # A float token has a fraction and/or an exponent (an integer token decodes to int).
    return "number/exp" if "e" in token.lower() else "number/frac"


def class_of(raw: bytes) -> str | None:
    parsed = _parse(raw)
    if parsed is None or _depth(parsed[0]) > MAX_DEPTH or strict.must("json", raw):
        return None
    return _label(*parsed)


def valid(raw: bytes) -> bool:
    parsed = _parse(raw)
    return parsed is not None and _depth(parsed[0]) <= MAX_DEPTH and not strict.must("json", raw)


SPEC = FormatSpec(
    name="json",
    fan="specs/json.fan",
    harness_dir="json",
    coverage_source="cJSON.c",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="json",
    parser="cJSON 1.7.18",
    oracle=(
        "strict UTF-8 + Python json (NaN/Infinity rejected, full-input consumption, no BOM,"
        " no unpaired surrogates) + nesting depth <= 2; harness.strict's RFC 8259 MUST rules"
    ),
)
