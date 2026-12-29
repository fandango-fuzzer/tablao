"""CBOR with every major type, nested containers and tags (32 classes).

A large specification of the benchmark: `specs/cbor_large.fan` describes one data item of RFC
8949 with integers and string lengths in every argument width, indefinite-length strings, arrays
and maps, half, single and double floats, simple values, and the registered tags 0 to 5, 21 to
24, 32 and 55799 with their content, nested up to four levels. It shares the CBOR parser
(tinycbor) and coverage scope.

The oracle is a decoder written here from RFC 8949; it shares no code with tinycbor or with the
checker in `harness/validators.py`. It decodes the whole input as exactly one data item
and checks well-formedness (Appendix C: reserved additional information 28 to 30, indefinite
length only for strings, arrays and maps, chunks of an indefinite string are definite strings
of its own major type, a break only where an indefinite item ends, two-byte simple values from
32), validity (text is strict UTF-8 chunk by chunk, the keys of a map are distinct data items,
registered tags hold their registered content: an RFC 3339 date-time text for tag 0, an integer
or float for 1, a byte string for 2 and 3, an array of two integers whose second may be a
bignum for 4 and 5, a byte string holding one well-formed item for 24, a URI text for 32), and
the bounds of the specification:

- levels: the item is at level 1; the items of an array or map and the content of tags 21 to
  23 and 55799 are one level below it; arrays, maps and those tags occur at levels 1 to 4, and
  tags 4 and 5 at levels 1 to 3; level 5 holds scalars only;
- arrays hold 0 to 4 items and maps 0 to 4 pairs whose keys are integers or strings; an
  indefinite string has 0 to 3 chunks; a definite byte string has 0 to 8 bytes and a definite
  text string 0 to 5 characters; the item at level 1 may also be an array of 5 to 200
  unsigned integers 0 to 23 in the initial byte with a four-byte count, which holds the
  language of `specs/cbor.fan`;
- the tag numbers are 0 to 5, 21 to 24, 32 and 55799; tag 0's text is `YYYY-MM-DDTHH:MM:SS`
  (day at most 28) with Z, milliseconds and Z, or a numeric offset, headed 0x74, 0x78 0x18 and
  0x78 0x19; tags 1 to 5 hold definite integers, floats or bignums; tag 24's byte string has a
  one-byte length (0x58) and holds one scalar of the language; tag 32's text is
  `http://example.org/` and 0 to 4 of [a-z0-9] with its length in the initial byte.

An input with a MUST-level violation of RFC 8949 that `harness.strict` finds is invalid too.

The labeller uses the same decoder and names the class of a valid input:

- `uint`, `nint`, `float`, `simple` (false, true, null, undefined and unassigned values),
  `bytes/definite`, `bytes/indefinite`, `text/definite`, `text/indefinite`: a scalar item;
- `array/<d>/<lengths>` and `map/<d>/<lengths>`: a container whose arrays and maps nest `d`
  deep (1 to 4; tags do not count, the array inside a decimal fraction does), `indefinite` if
  any string, array or map in it has indefinite length, else `definite`;
- `tag/<family>`: a tagged item, by the outermost tag: `datetime` (0), `epoch` (1), `bignum`
  (2, 3), `decimal` (4, 5), `conversion` (21 to 23), `embedded` (24), `uri` (32),
  `self-described` (55799).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from harness import strict
from harness.formats.base import FormatSpec

MAX_LEVEL = 4
MAX_ITEMS = 4
MAX_LONG = 200  # the long array at level 1 (specs/cbor.fan's language)
MAX_CHUNKS = 3
MAX_BYTES = 8
MAX_CHARS = 5
FAMILIES = {0: "datetime", 1: "epoch", 2: "bignum", 3: "bignum", 4: "decimal", 5: "decimal",
            21: "conversion", 22: "conversion", 23: "conversion", 24: "embedded", 32: "uri",
            55799: "self-described"}
_DATETIME = re.compile(r"\d{4}-(0[1-9]|1[0-2])-(0[1-9]|1\d|2[0-8])T([01]\d|2[0-3]):[0-5]\d:[0-5]\d"
                       r"(Z|\.\d{3}Z|[+-]([01]\d|2[0-3]):[0-5]\d)")
_URI = re.compile(r"http://example\.org/[a-z0-9]{0,4}")


class CborError(ValueError):
    """The input is not a data item of the specification's language."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise CborError(message)


@dataclass(frozen=True)
class Item:
    """One decoded data item.

    `major` is the major type (0 to 7), `value` the integer value, the string content (bytes
    for a byte string, str for text), the tuple of items of an array, the tuple of (key, value)
    pairs of a map, (tag number, content) for a tag, and the additional information for major
    type 7 (with the simple value or the float bits). `depth` is the nesting of arrays and maps
    (0 for a scalar), `indefinite` whether an indefinite-length item occurs in it.
    """

    major: int
    value: object
    depth: int
    indefinite: bool
    raw: bytes


class _Decoder:
    def __init__(self, raw: bytes) -> None:
        self.raw = raw
        self.i = 0

    def byte(self) -> int:
        _require(self.i < len(self.raw), "truncated")
        self.i += 1
        return self.raw[self.i - 1]

    def take(self, count: int) -> bytes:
        _require(self.i + count <= len(self.raw), "truncated")
        self.i += count
        return self.raw[self.i - count:self.i]

    def head(self) -> tuple[int, int, int | None]:
        """(major type, additional information, argument; None for indefinite length)."""
        initial = self.byte()
        major, info = initial >> 5, initial & 0x1F
        _require(info not in (28, 29, 30), "reserved additional information")
        if info < 24:
            return major, info, info
        if info == 31:
            return major, info, None
        return major, info, int.from_bytes(self.take(1 << (info - 24)), "big")

    def string(self, major: int, length: int | None) -> tuple[bytes | str, int | None]:
        """Content of a byte or text string; the number of chunks, None for a definite one.
        Each definite string and each chunk respects the bound of a definite string."""
        if length is not None:
            return self._content(major, self.take(length)), None
        parts = []
        while True:
            _require(self.i < len(self.raw), "indefinite string without a break")
            if self.raw[self.i] == 0xFF:
                self.i += 1
                break
            chunk_major, _info, chunk_length = self.head()
            _require(chunk_major == major and chunk_length is not None,
                     "a chunk is not a definite string of the same type")
            parts.append(self._content(major, self.take(chunk_length)))
        _require(len(parts) <= MAX_CHUNKS, "too many chunks")
        return (b"".join(parts) if major == 2 else "".join(parts)), len(parts)

    @staticmethod
    def _content(major: int, data: bytes) -> bytes | str:
        if major == 2:
            _require(len(data) <= MAX_BYTES, "byte string too long")
            return data
        try:
            text = data.decode("utf-8", errors="strict")
        except UnicodeDecodeError as error:
            raise CborError("text is not UTF-8") from error
        _require(len(text) <= MAX_CHARS, "text string too long")
        return text

    def item(self, level: int) -> Item:
        """Decode the item at the cursor, which sits at `level` of the language (5: scalars)."""
        start = self.i
        major, info, argument = self.head()
        indefinite = argument is None
        depth = 0
        if major in (0, 1):
            _require(not indefinite, "indefinite integer")
            value: object = argument if major == 0 else -1 - argument
        elif major in (2, 3):
            value, _chunks = self.string(major, argument)
        elif major == 4 and level == 1 and info == 26 and argument > MAX_ITEMS:
            _require(argument <= MAX_LONG, "too many items")
            data = self.take(argument)
            _require(all(byte < 24 for byte in data),
                     "a long array holds an item other than an unsigned integer 0 to 23")
            value = tuple(Item(0, byte, 0, False, bytes([byte])) for byte in data)
            depth = 1
        elif major in (4, 5):
            _require(level <= MAX_LEVEL, "container at level 5")
            items = []
            while True:
                if indefinite:
                    _require(self.i < len(self.raw), "indefinite container without a break")
                    if self.raw[self.i] == 0xFF:
                        self.i += 1
                        break
                elif len(items) == argument * (2 if major == 5 else 1):
                    break
                _require(len(items) < MAX_ITEMS * (2 if major == 5 else 1), "too many items")
                items.append(self.item(level + 1))
            if major == 4:
                value = tuple(items)
            else:
                _require(len(items) % 2 == 0, "a map key without its value")
                pairs = tuple(zip(items[0::2], items[1::2]))
                keys = [key for key, _ in pairs]
                _require(all(key.major in (0, 1, 2, 3) for key in keys), "key is not a scalar")
                _require(len({(key.major, key.value) for key in keys}) == len(keys),
                         "duplicate map key")
                value = pairs
            depth = 1 + max((item.depth for item in items), default=0)
            indefinite = indefinite or any(item.indefinite for item in items)
        elif major == 6:
            _require(not indefinite, "indefinite tag")
            _require(level <= MAX_LEVEL, "tag at level 5")
            content = self._tag_content(argument, level)
            value = (argument, content)
            depth, indefinite = content.depth, content.indefinite
        else:
            _require(info != 31, "break outside an indefinite item")
            if info == 24:
                _require(argument >= 32, "two-byte simple value below 32")
            value = (info, argument)
        return Item(major, value, depth, indefinite, self.raw[start:self.i])

    def _text(self, heads: dict[bytes, int], pattern: re.Pattern) -> Item:
        """A tag's text of a fixed shape: one of `heads` (head bytes -> length) and `pattern`."""
        start = self.i
        for head, length in heads.items():
            if self.raw.startswith(head, self.i):
                self.i += len(head)
                text = self.take(length).decode("ascii", errors="replace")
                _require(pattern.fullmatch(text) is not None, "tag text of the wrong shape")
                return Item(3, text, 0, False, self.raw[start:self.i])
        raise CborError("tag text with the wrong head")

    def _tag_content(self, number: int, level: int) -> Item:
        _require(number in FAMILIES, "tag number outside the language")
        if number in (21, 22, 23, 55799):
            return self.item(level + 1)
        if number == 0:
            return self._text({b"\x74": 20, b"\x78\x18": 24, b"\x78\x19": 25}, _DATETIME)
        if number == 32:
            return self._text({bytes([0x60 + n]): n for n in range(19, 24)}, _URI)
        if number == 1:
            content = self.item(MAX_LEVEL + 1)
            _require(content.major in (0, 1) or (content.major == 7 and content.value[0] in
                                                (25, 26, 27)), "tag 1 holds no number")
            return content
        if number in (2, 3):
            content = self.item(MAX_LEVEL + 1)
            _require(content.major == 2, "a bignum holds no byte string")
            return content
        if number in (4, 5):
            _require(level <= MAX_LEVEL - 1, "decimal fraction at level 4")
            start = self.i
            major, _info, count = self.head()
            _require(major == 4 and count == 2, "tags 4 and 5 hold no definite pair")
            exponent = self.item(MAX_LEVEL + 1)
            _require(exponent.major in (0, 1), "exponent is not an integer")
            if self.raw[self.i:self.i + 1] and self.raw[self.i] >> 5 == 6:
                _major, _info, inner = self.head()
                _require(inner in (2, 3), "mantissa is not a bignum")
                mantissa = self.item(MAX_LEVEL + 1)
                _require(mantissa.major == 2, "a bignum holds no byte string")
            else:
                mantissa = self.item(MAX_LEVEL + 1)
                _require(mantissa.major in (0, 1), "mantissa is not an integer")
            return Item(4, (exponent, mantissa), 1, exponent.indefinite or mantissa.indefinite,
                        self.raw[start:self.i])
        # 24: a byte string with a one-byte length, holding exactly one scalar of the language.
        start = self.i
        _require(self.raw[self.i:self.i + 1] == b"\x58", "tag 24 without a one-byte length")
        self.i += 1
        data = self.take(self.byte())
        inner = _Decoder(data)
        embedded = inner.item(MAX_LEVEL + 1)
        _require(inner.i == len(data), "tag 24 holds more than one item")
        del embedded
        return Item(2, data, 0, False, self.raw[start:self.i])


def decode(raw: bytes) -> Item:
    """Decode an input that must be exactly one data item of the language."""
    decoder = _Decoder(bytes(raw))
    item = decoder.item(1)
    _require(decoder.i == len(decoder.raw), "bytes after the item")
    return item


def valid(raw: bytes) -> bool:
    try:
        decode(raw)
    except (CborError, IndexError, TypeError):
        return False
    return not strict.must("cbor", raw)


def _family(item: Item) -> str:
    return FAMILIES[item.value[0]]


def class_of(raw: bytes) -> str | None:
    """The class of a valid input (see the module docstring), None for anything else."""
    try:
        item = decode(raw)
    except (CborError, IndexError, TypeError):
        return None
    if strict.must("cbor", raw):
        return None
    if item.major == 0:
        return "uint"
    if item.major == 1:
        return "nint"
    if item.major in (2, 3):
        kind = "bytes" if item.major == 2 else "text"
        return f"{kind}/{'indefinite' if item.indefinite else 'definite'}"
    if item.major == 7:
        return "float" if item.value[0] in (25, 26, 27) else "simple"
    if item.major == 6:
        return f"tag/{_family(item)}"
    kind = "array" if item.major == 4 else "map"
    return f"{kind}/{item.depth}/{'indefinite' if item.indefinite else 'definite'}"


CLASSES = (
    "uint", "nint", "float", "simple",
    "bytes/definite", "bytes/indefinite", "text/definite", "text/indefinite",
    *(f"{kind}/{depth}/{lengths}" for kind in ("array", "map") for depth in range(1, 5)
      for lengths in ("definite", "indefinite")),
    *(f"tag/{family}" for family in dict.fromkeys(FAMILIES.values())),
)

SPEC = FormatSpec(
    name="cbor_large",
    fan="specs/cbor_large.fan",
    harness_dir="cbor",
    coverage_source="cborparser.c",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="cbor",
    parser="tinycbor 0.6.0",
    oracle="RFC 8949 decoder written here (well-formedness, UTF-8, distinct keys, tag content) "
           "and the specification's bounds; harness.strict's RFC 8949 MUST rules",
    binary="cbor",
)
