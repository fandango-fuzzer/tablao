"""JSON (RFC 8259) with nesting four deep and every string and number form (28 classes).

A large specification of the benchmark: `specs/json_large.fan` describes JSON texts whose
top-level value is of any kind, objects and arrays nested up to four deep (4 members or elements
at depth 1, 3 at depths 2 and 3, 2 at depth 4), strings of up to 8 characters with raw non-ASCII
UTF-8 and every escape form, and numbers with up to 12 integer digits, 6 fraction digits and 3
exponent digits. It shares the JSON parser (cJSON 1.7.18) and coverage scope of `json`.

The oracle has two independent parts, neither of which shares code with cJSON. The first is
the whole-format check of the `json` plug-in: strict UTF-8, Python's own `json` decoder with
NaN and Infinity rejected, full-input consumption, no byte order mark and no unpaired
surrogate. The second is a scanner written here that reads the text token by token and
checks the bounds of the language: nesting depth, member and element counts per depth,
whitespace runs of at most 2 characters, raw string characters, the number of characters in
each string (an escape or a surrogate pair counts as one) and the shape of each number. An
input with a MUST-level violation of RFC 8259 that `harness.strict` finds is invalid too.

The labeller reads the same scanner's result. Its classes:

- `object/<d>/<s>` and `array/<d>/<s>` for a top-level container of nesting depth d (1 to 4;
  an empty or flat container has depth 1), where s is `escaped` if some string anywhere in the
  text, member name or value, holds an escape or a raw non-ASCII character, else `plain`
  (16 classes);
- `string/<k>` for a top-level string, k the most special form it holds, in this order:
  `surrogate-pair`, `u-escape` (\\uXXXX), `short-escape`, `utf8` (raw non-ASCII), `plain`
  (5 classes);
- `number/<k>` for a top-level number: `int`, `frac`, `exp` or `frac-exp` (4 classes);
- `literal/true`, `literal/false`, `literal/null` (3 classes).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from harness import strict
from harness.formats.base import FormatSpec
from harness.formats.json import _parse

MAX_DEPTH = 4
# Members or elements per container, by depth.
MAX_ITEMS = {1: 4, 2: 3, 3: 3, 4: 2}
MAX_CHARS = 8
MAX_WS = 2
_WS = " \t\n\r"
_NUMBER = re.compile(r"-?(0|[1-9][0-9]{0,11})(\.[0-9]{1,6})?([eE][+\-]?[0-9]{1,3})?")
_HEX4 = re.compile(r"[0-9a-fA-F]{4}")
_SHORT = '"\\/bfnrt'
STRING_KINDS = ("surrogate-pair", "u-escape", "short-escape", "utf8", "plain")
NUMBER_KINDS = ("int", "frac", "exp", "frac-exp")


class _Outside(ValueError):
    """The text is outside the bounded language."""


@dataclass
class _Scan:
    """Facts the scanner collects about a text in the language."""

    escaped: bool = False  # some string holds an escape or a raw non-ASCII character
    top: str = ""
    depth: int = 0
    string_kind: str = ""
    number_kind: str = ""


class _Scanner:
    def __init__(self, text: str) -> None:
        self.text = text
        self.i = 0
        self.facts = _Scan()

    def ws(self) -> None:
        start = self.i
        while self.i < len(self.text) and self.text[self.i] in _WS:
            self.i += 1
        if self.i - start > MAX_WS:
            raise _Outside("whitespace run longer than 2")

    def peek(self) -> str:
        return self.text[self.i] if self.i < len(self.text) else ""

    def expect(self, char: str) -> None:
        if self.peek() != char:
            raise _Outside(f"expected {char!r}")
        self.i += 1

    def value(self, depth: int) -> tuple[str, int]:
        """(kind, nesting depth) of the value at the cursor; `depth` is the container depth a
        container starting here would have."""
        char = self.peek()
        if char in "{[":
            if depth > MAX_DEPTH:
                raise _Outside("nesting deeper than 4")
            return self.container(depth)
        if char == '"':
            self.facts.string_kind = self.string()
            return "string", 0
        for word in ("true", "false", "null"):
            if self.text.startswith(word, self.i):
                self.i += len(word)
                return f"literal/{word}", 0
        match = _NUMBER.match(self.text, self.i)
        if match is None or match.end() == self.i:
            raise _Outside("expected a value")
        self.i = match.end()
        fraction, exponent = match.group(2) is not None, match.group(3) is not None
        self.facts.number_kind = {(False, False): "int", (True, False): "frac",
                                  (False, True): "exp", (True, True): "frac-exp"}[
            (fraction, exponent)]
        return "number", 0

    def container(self, depth: int) -> tuple[str, int]:
        opener = self.peek()
        closer, kind = ("}", "object") if opener == "{" else ("]", "array")
        self.i += 1
        self.ws()
        if self.peek() == closer:
            self.i += 1
            return kind, 1
        inner = 0
        count = 0
        while True:
            count += 1
            if count > MAX_ITEMS[depth]:
                raise _Outside("too many members or elements")
            if kind == "object":
                if self.peek() != '"':
                    raise _Outside("member name is not a string")
                self.string()
                self.ws()
                self.expect(":")
                self.ws()
            _kind, nested = self.value(depth + 1)
            inner = max(inner, nested)
            self.ws()
            if self.peek() == ",":
                self.i += 1
                self.ws()
                continue
            self.expect(closer)
            return kind, 1 + inner

    def string(self) -> str:
        """Scan one string; return its most special character form."""
        self.expect('"')
        forms: set[str] = set()
        chars = 0
        while True:
            char = self.peek()
            if char == "":
                raise _Outside("unterminated string")
            if char == '"':
                self.i += 1
                break
            chars += 1
            if char == "\\":
                following = self.text[self.i + 1:self.i + 2]
                if following in _SHORT:
                    forms.add("short-escape")
                    self.i += 2
                    continue
                if following != "u" or not _HEX4.fullmatch(self.text[self.i + 2:self.i + 6]):
                    raise _Outside("malformed escape")
                code = int(self.text[self.i + 2:self.i + 6], 16)
                self.i += 6
                if 0xDC00 <= code <= 0xDFFF:
                    raise _Outside("unpaired low surrogate")
                if 0xD800 <= code <= 0xDBFF:
                    low = self.text[self.i:self.i + 6]
                    if not (low[:2] == "\\u" and _HEX4.fullmatch(low[2:])
                            and 0xDC00 <= int(low[2:], 16) <= 0xDFFF):
                        raise _Outside("unpaired high surrogate")
                    self.i += 6
                    forms.add("surrogate-pair")
                else:
                    forms.add("u-escape")
                continue
            if ord(char) >= 0x80:
                forms.add("utf8")
            elif not 0x20 <= ord(char) <= 0x7E:
                raise _Outside("raw control character or DEL")
            self.i += 1
        if chars > MAX_CHARS:
            raise _Outside("string longer than 8 characters")
        if forms:
            self.facts.escaped = True
        return next((kind for kind in STRING_KINDS if kind in forms), "plain")

    def document(self) -> _Scan:
        self.ws()
        kind, depth = self.value(1)
        self.ws()
        if self.i != len(self.text):
            raise _Outside("text after the value")
        self.facts.top, self.facts.depth = kind, depth
        return self.facts


def _scan(raw: bytes) -> _Scan | None:
    """The scanner's facts for a JSON text in the bounded language, else None."""
    parsed = _parse(raw)  # the whole-format check of the json plug-in
    if parsed is None or strict.must("json", raw):
        return None
    try:
        return _Scanner(raw.decode("utf-8")).document()
    except (_Outside, KeyError):
        return None


def valid(raw: bytes) -> bool:
    """A JSON text (strict, as the json plug-in checks it) inside the language's bounds."""
    return _scan(raw) is not None


def class_of(raw: bytes) -> str | None:
    facts = _scan(raw)
    if facts is None:
        return None
    if facts.top in ("object", "array"):
        return f"{facts.top}/{facts.depth}/{'escaped' if facts.escaped else 'plain'}"
    if facts.top == "string":
        return f"string/{facts.string_kind}"
    if facts.top == "number":
        return f"number/{facts.number_kind}"
    return facts.top


CLASSES = (
    tuple(f"{kind}/{depth}/{strings}" for kind in ("object", "array")
          for depth in range(1, MAX_DEPTH + 1) for strings in ("plain", "escaped"))
    + tuple(f"string/{kind}" for kind in STRING_KINDS)
    + tuple(f"number/{kind}" for kind in NUMBER_KINDS)
    + ("literal/true", "literal/false", "literal/null")
)

SPEC = FormatSpec(
    name="json_large",
    fan="specs/json_large.fan",
    harness_dir="json",
    coverage_source="cJSON.c",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="json",
    parser="cJSON 1.7.18",
    oracle=(
        "strict UTF-8 + Python json (NaN/Infinity rejected, full-input consumption, no BOM, no"
        " unpaired surrogates) + own scanner of the bounds: depth <= 4, items per depth,"
        " whitespace runs, string characters, number shape; harness.strict's RFC 8259 MUST"
        " rules"
    ),
    binary="json",
)
