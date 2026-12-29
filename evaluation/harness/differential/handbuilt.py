"""Hand-built JSON files, one or more per feature of the bounded language.

These are written here, case by case, to check the adapters of JSON without any generator:
every class of harness/formats/json.py, the edges of each value type, and every reading the
policy (json_policy.py) names. Each case is meant to be inside the bounded language unless its
name starts with "outside-"; `check()` verifies that against the oracle.

    .venv/bin/python -m harness.differential.handbuilt --format json --out DIR
"""
from __future__ import annotations

import argparse
from pathlib import Path

# JSON -----------------------------------------------------------------------------------------

_JSON = {
    # literals and whitespace
    "literal-true": b"true",
    "literal-false": b"false",
    "literal-null": b"null",
    "literal-whitespace": b" \t\r\n null \n",
    # integers
    "int-zero": b"0",
    "int-negative-zero": b"-0",
    "int-one": b"1",
    "int-negative": b"-123456789",
    "int-2^53": b"9007199254740992",
    "int-2^53+1": b"9007199254740993",
    "int-int64-max": b"9223372036854775807",
    "int-int64-min": b"-9223372036854775808",
    "int-2^63": b"9223372036854775808",
    "int-uint64-max": b"18446744073709551615",
    "int-2^64": b"18446744073709551616",
    "int-below-int64": b"-9223372036854775809",
    "int-30-digits": b"123456789012345678901234567890",
    # fractions
    "frac-half": b"0.5",
    "frac-negative-zero": b"-0.0",
    "frac-one": b"1.0",
    "frac-tenth": b"0.1",
    "frac-30-digits": b"3.14159265358979323846264338327950",
    "frac-tiny-normal": b"0.000000000000000000000000000001",
    "frac-long-zero": b"0.0000000000000000000000000000000",
    # exponents
    "exp-plain": b"1e2",
    "exp-upper-plus": b"1E+2",
    "exp-negative": b"1e-2",
    "exp-frac": b"-2.5e-3",
    "exp-zero-mantissa": b"0e10",
    "exp-negative-zero": b"-0e-10",
    "exp-double-max": b"1.7976931348623157e308",
    "exp-rounds-to-max": b"1.7976931348623158e308",
    "exp-overflow-just": b"1.8e308",
    "exp-overflow": b"1e400",
    "exp-overflow-negative": b"-1e400",
    "exp-smallest-subnormal": b"4.9e-324",
    "exp-rounds-to-subnormal": b"2.4703282292062328e-324",
    "exp-underflow": b"1e-400",
    "exp-underflow-negative": b"-1e-400",
    "exp-min-normal": b"2.2250738585072014e-308",
    "exp-php-hang": b"2.2250738585072011e-308",
    "exp-halfway": b"9007199254740993e0",
    "exp-many-digits": b"1.00000000000000011102230246251565404236316680908203125",
    "exp-long-lexeme": b"0." + b"0" * 70 + b"1e70",
    "exp-huge": b"1e100000000000000000000",
    "exp-huge-negative": b"-1e-100000000000000000000",
    # strings
    "string-empty": b'""',
    "string-ascii": b'"abc"',
    "string-two-byte": '"\u00e9t\u00e9"'.encode(),
    "string-three-byte": '"\u65e5\u672c"'.encode(),
    "string-four-byte": '"\U0001f600"'.encode(),
    "string-escapes": b'"\\"\\\\\\/\\b\\f\\n\\r\\t"',
    "string-escaped-ascii": b'"\\u0041\\u0062"',
    "string-escaped-latin": b'"\\u00e9\\u00E9"',
    "string-escaped-pair": b'"\\ud83d\\ude00"',
    "string-escaped-nul": b'"\\u0000"',
    "string-nul-inside": b'"a\\u0000b"',
    "string-escaped-control": b'"\\u001f\\u007f"',
    "string-escaped-bmp-end": b'"\\uffff"',
    "string-del-raw": b'"\x7f"',
    # arrays
    "array-empty": b"[]",
    "array-mixed": b'[1, "a", null, true, -0.5e1]',
    "array-nested-empty": b"[[]]",
    "array-nested": b"[[1, 2], [3], []]",
    "array-of-objects": b'[{}, {"a": 1}]',
    "array-numbers": b"[1e400, 18446744073709551616, -0, 0.1]",
    "array-whitespace": b"[ 1 ,\n\t2 ]",
    # objects
    "object-empty": b"{}",
    "object-one": b'{"a": 1}',
    "object-many": b'{"a": 1, "b": [true, false], "c": {"d": null}}',
    "object-duplicate": b'{"a": 1, "a": 2}',
    "object-duplicate-types": b'{"a": [1], "b": 0, "a": {"c": 2}}',
    "object-duplicate-three": b'{"x": 1, "x": "two", "x": 3}',
    "object-empty-name": b'{"": 0}',
    "object-nul-name": b'{"\\u0000": 1}',
    "object-nul-inside-name": b'{"a\\u0000b": 1, "a": 2}',
    "object-escaped-name": b'{"\\u00e9": 1, "\\ud83d\\ude00": 2}',
    "object-names-differ-by-escape": b'{"a": 1, "\\u0061": 2}',
    "object-number-names": b'{"1": 1, "0": 0, "b": 2}',
    "object-whitespace": b'{\n  "a" : 1 ,\r\n  "b":2\n}\n',
    # outside the bounded language: deeper than two
    "outside-depth-3": b"[[[1]]]",
}


def cases(fmt: str) -> dict[str, bytes]:
    if fmt == "json":
        return dict(_JSON)
    raise KeyError(fmt)


def check(fmt: str) -> list[str]:
    """Cases whose oracle verdict disagrees with their name. An "outside-" case must be
    outside the bounded language, any other inside it; the oracle checks the bounded language
    itself."""
    from harness import formats
    spec = formats.load(fmt)
    wrong = []
    for name, raw in cases(fmt).items():
        inside = spec.valid(raw)
        if inside == name.startswith("outside-"):
            wrong.append(name)
    return wrong


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--format", required=True, choices=("json",))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, raw in cases(args.format).items():
        (args.out / f"{name}.{args.format}").write_bytes(raw)
    print(f"{len(cases(args.format))} {args.format} files -> {args.out}")


if __name__ == "__main__":
    main()
