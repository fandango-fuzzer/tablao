"""Normalized values and how they are compared, per family of formats.

Each driver reports a value in a shape shared by its family (images, typed trees,
archives). The normalizers here remove differences that are documented
implementation choices rather than decoding results, so they are not reported as
disagreements:

- Images: every value becomes RGBA (grey is copied to R, G and B; a missing alpha channel is
  opaque). Two 16-bit decodings of a 16-bit file must agree exactly. Otherwise both are
  reduced to 8 bits. 8-bit samples must then agree exactly. One step of difference is allowed
  when the file's samples are 16-bit or must be scaled to 8 bits, because 16-to-8
  conversion by shifting and by rounding, and scaling by rounding and by truncation, are all
  common. A channel the file stores with fewer than 8 bits (the 5- and
  6-bit channels of 16-bit BMP and TGA pixels, the attribute bit of 16-bit TGA) is compared at
  its stored width: both 8-bit values are shifted right to that width and must be equal.
  Widening by shifting (31 becomes 248), by bit replication and by rounding (31 becomes 255)
  are all legitimate conversions, and each keeps the stored value in the top bits, so the
  comparison does not depend on which one a decoder uses; the same holds for the 16-bit
  colour map entries of TGA. gd keeps 7-bit alpha, so its alpha is compared at 7 bits, and the
  pixels an RLE BMP's stream skips (delta, end of line, end of bitmap) are undefined and not
  compared. The colour of a pixel that is fully transparent in both decodings is not
  compared, because decoders that store premultiplied alpha cannot keep it. A decoder whose
  output cannot carry alpha (netpbm's bmptopnm writes PPM) marks its value with
  `"alpha": False`; it is compared on colour only, and core.compare never takes it as the
  pivot of a group, so it cannot join two groups that differ in alpha.
- Typed trees (CBOR): integers compare by value, every NaN is one NaN, bignums (tags 2 and
  3) are integers, tag 55799 (self-described CBOR) is left out, and map entries compare
  without order.
- Archives: entries keep their order; names lose a leading `./` and a trailing `/`; content is
  compared by SHA-256.
- JSON: a number is its value as the nearest double, or an exact integer when it is one of
  magnitude at most 2^53 (an exponent too large for Decimal gives 0 or infinity); objects
  follow the last-member-wins reading of duplicate names and compare without order. The full
  policy, with the readings it leaves to each library, is in json_policy.py.
- XML has its values and comparison in xmldiff.py.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from decimal import Decimal, InvalidOperation
from typing import Any

from harness.differential.core import Comparator

# Images ---------------------------------------------------------------------------------------


def normalize_image(value: dict) -> dict:
    width, height, channels, bits = value["w"], value["h"], value["c"], value["bits"]
    data = bytes.fromhex(value["data"])
    if bits == 16:
        samples = list(struct.unpack(f">{len(data) // 2}H", data))
    elif bits == 8:
        samples = list(data)
    else:
        raise ValueError(f"unsupported sample size {bits}")
    if len(samples) != width * height * channels:
        raise ValueError("sample count does not match the dimensions")
    top = (1 << bits) - 1
    rgba: list[int] = []
    for start in range(0, len(samples), channels):
        pixel = samples[start:start + channels]
        if channels == 1:
            rgba += [pixel[0]] * 3 + [top]
        elif channels == 2:
            rgba += [pixel[0]] * 3 + [pixel[1]]
        elif channels == 3:
            rgba += pixel + [top]
        elif channels == 4:
            rgba += pixel
        else:
            raise ValueError(f"unsupported channel count {channels}")
    return {"w": width, "h": height, "bits": bits, "rgba": rgba}


def _eight(image: dict) -> list[int]:
    """8-bit samples. A 16-bit value is shifted right, which undoes both common widenings of
    an 8-bit sample (v * 257 and v << 8) exactly."""
    if image["bits"] == 8:
        return image["rgba"]
    return [value >> 8 for value in image["rgba"]]


def _visible(rgba: list[int], other: list[int]) -> list[int]:
    """`rgba` with the colour of pixels that are fully transparent in both images zeroed:
    a decoder that stores premultiplied alpha cannot keep that colour."""
    out = list(rgba)
    for i in range(3, len(out), 4):
        if out[i] == 0 and other[i] == 0:
            out[i - 3:i] = [0, 0, 0]
    return out


def without_alpha(image: dict) -> dict:
    """A normalized image from a decoder whose output cannot carry alpha."""
    return {**image, "alpha": False}


def reports_alpha(image: dict) -> bool:
    return image.get("alpha", True)


def _shared_alpha(x: list[int], y: list[int], a: dict, b: dict) -> tuple[list[int], list[int]]:
    """The two sample lists, with the alpha of a decoding that reports none taken from the
    other, so that only colour is compared between them."""
    if not reports_alpha(a):
        x = list(x)
        x[3::4] = y[3::4]
    elif not reports_alpha(b):
        y = list(y)
        y[3::4] = x[3::4]
    return x, y


def _seven_bit_alpha(rgba: list[int]) -> list[int]:
    return [value >> 1 if i % 4 == 3 else value for i, value in enumerate(rgba)]


def _blank(rgba: list[int], written: list[bool]) -> list[int]:
    """`rgba` with the pixels the file leaves undefined zeroed."""
    out = list(rgba)
    for pixel, defined in enumerate(written):
        if not defined:
            out[4 * pixel:4 * pixel + 4] = [0, 0, 0, 0]
    return out


def image_comparator(native: callable, written: callable | None = None) -> Comparator:
    """`native(raw)` describes the samples of the file itself: "8", "16", "scaled" (samples
    that must be scaled to 8 bits), or a tuple of the stored widths of R, G, B and A when
    some channel has fewer than 8 bits (a channel that is not stored counts as 8: decoders
    must agree that it is opaque). `written(raw)`, where given, says which pixels the file
    defines (top-down, row by row), or None when it defines them all; the others are not
    compared. A decoding whose alpha has 7 bits (`"alpha_bits": 7`, gd's) is compared with
    the other at 7 bits of alpha."""

    def tolerance(raw: bytes) -> int:
        return 0 if native(raw) == "8" or isinstance(native(raw), tuple) else 1

    def stored(rgba: list[int], raw: bytes) -> list[int]:
        """8-bit samples shifted right to the width the file stores them with."""
        widths = native(raw)
        if not isinstance(widths, tuple):
            return rgba
        shifts = [8 - min(width, 8) for width in widths]
        return [value >> shifts[i % 4] for i, value in enumerate(rgba)]

    def close(a: list[int], b: list[int], tol: int) -> bool:
        return all(abs(x - y) <= tol for x, y in zip(a, b))

    def prepared(a: dict, b: dict, raw: bytes, wide: bool) -> tuple[list[int], list[int]]:
        """The two decodings' samples as compared: 16-bit when `wide`, else 8-bit at the
        file's stored widths; alpha shared where one reports none, at 7 bits where one keeps
        no more; pixels the file leaves undefined zeroed."""
        if wide:
            x, y = _shared_alpha(a["rgba"], b["rgba"], a, b)
        else:
            x, y = _shared_alpha(stored(_eight(a), raw), stored(_eight(b), raw), a, b)
            if 7 in (a.get("alpha_bits"), b.get("alpha_bits")):
                x, y = _seven_bit_alpha(x), _seven_bit_alpha(y)
        defined = written(raw) if written else None
        if defined is not None and 4 * len(defined) == len(x) == len(y):
            x, y = _blank(x, defined), _blank(y, defined)
        return x, y

    def agree(a: dict, b: dict, raw: bytes) -> bool:
        if (a["w"], a["h"]) != (b["w"], b["h"]):
            return False
        if a["bits"] == b["bits"] == 16 and native(raw) == "16":
            x, y = prepared(a, b, raw, True)
            return _visible(x, y) == _visible(y, x)
        x, y = prepared(a, b, raw, False)
        return close(_visible(x, y), _visible(y, x), tolerance(raw))

    def explain(reference: dict, other: dict, raw: bytes) -> str:
        if (reference["w"], reference["h"]) != (other["w"], other["h"]):
            return "dimensions"
        tol = tolerance(raw)
        x, y = prepared(reference, other, raw, False)
        a, b = _visible(x, y), _visible(y, x)
        if close(a, b, tol):
            return "16-bit samples"
        rgb = close([v for i, v in enumerate(a) if i % 4 != 3],
                    [v for i, v in enumerate(b) if i % 4 != 3], tol)
        alpha = close(a[3::4], b[3::4], tol)
        if rgb and not alpha:
            return "alpha"
        row = 4 * reference["w"]
        flipped = [v for y in reversed(range(reference["h"])) for v in b[y * row:(y + 1) * row]]
        if close(a, flipped, tol):
            return "rows flipped"
        swapped = [b[i + (2, 1, 0, 3)[i % 4] - i % 4] for i in range(len(b))]
        if close(a, swapped, tol):
            return "red and blue swapped"
        return "pixels" if alpha else "pixels and alpha"

    return Comparator(agree, explain, partial=lambda value: not reports_alpha(value))


# Typed trees ----------------------------------------------------------------------------------


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def normalize_tree(value: Any) -> Any:
    if isinstance(value, list):
        return [normalize_tree(item) for item in value]
    if not isinstance(value, dict):
        return value
    if "int" in value:
        return {"int": str(int(value["int"]))}
    if "float" in value:
        bits = value["float"]
        if bits != "nan":
            number = struct.unpack(">d", bytes.fromhex(bits))[0]
            if number != number:
                return {"float": "nan"}
        return {"float": bits}
    if "tag" in value:
        tag, item = str(int(value["tag"])), normalize_tree(value["item"])
        if tag == "55799":  # self-described CBOR: a magic number without semantics
            return item
        if tag in ("2", "3") and isinstance(item, dict) and "bytes" in item:
            magnitude = int.from_bytes(bytes.fromhex(item["bytes"]), "big")
            return {"int": str(magnitude if tag == "2" else -1 - magnitude)}
        return {"tag": tag, "item": item}
    if "map" in value:
        pairs = [[normalize_tree(k), normalize_tree(v)] for k, v in value["map"]]
        return {"map": sorted(pairs, key=_canonical)}
    if "array" in value:
        return {"array": [normalize_tree(item) for item in value["array"]]}
    return {key: normalize_tree(item) for key, item in value.items()}


def first_difference(a: Any, b: Any, path: str = "") -> str:
    """The path of the first difference between two JSON values, list indices left out."""
    if type(a) is not type(b):
        return path or "type"
    if isinstance(a, dict):
        if set(a) != set(b):
            return f"{path}.kind" if path else "kind"
        for key in sorted(a):
            if a[key] != b[key]:
                return first_difference(a[key], b[key], f"{path}.{key}" if path else key)
        return path
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}.length" if path else "length"
        for x, y in zip(a, b):
            if x != y:
                return first_difference(x, y, path)
        return path
    return path or "value"


def tree_comparator() -> Comparator:
    def explain(reference: Any, other: Any, raw: bytes) -> str:
        path = first_difference(reference, other)
        # A typed tree's path is a chain of kinds ("array.map.int"); its last two steps say
        # where the values part.
        return ".".join(path.split(".")[-2:]) or "value"

    return Comparator(lambda a, b, raw: a == b, explain)


# Archives -------------------------------------------------------------------------------------


def _path(hex_text: str) -> str:
    text = bytes.fromhex(hex_text).decode("utf-8", "surrogateescape")
    while text.startswith("./"):
        text = text[2:]
    return text.rstrip("/") if len(text) > 1 else text


def normalize_archive(value: dict) -> dict:
    entries = []
    for entry in value["entries"]:
        data = bytes.fromhex(entry.get("data", ""))
        kind = entry["type"]
        record = {"name": _path(entry["name"]), "type": kind,
                  "size": int(entry["size"]) if kind == "file" else 0}
        if kind == "file":
            record["sha256"] = hashlib.sha256(data).hexdigest()
        if kind in ("symlink", "hardlink"):
            record["link"] = _path(entry.get("link", ""))
        entries.append(record)
    return {"entries": entries}


def archive_comparator() -> Comparator:
    def explain(reference: dict, other: dict, raw: bytes) -> str:
        return first_difference(reference, other)

    return Comparator(lambda a, b, raw: a == b, explain)


# JSON -----------------------------------------------------------------------------------------


_JSON_LEXEME = re.compile(r"\s*(-?)(\d+)(?:\.(\d+))?[eE]([+-]?\d+)\s*$")


def _json_number(text: str) -> dict:
    try:
        number = Decimal(text)
    except InvalidOperation:
        # An exponent beyond what Decimal holds: the nearest double is 0 or infinite.
        match = _JSON_LEXEME.match(text)
        if not match:
            return {"number": text}
        sign, whole, fraction, exponent = match.groups()
        if not (whole + (fraction or "")).strip("0") or int(exponent) < 0:
            return {"int": "0"}
        return {"float": "-inf" if sign else "inf"}
    if number.is_nan():
        return {"float": "nan"}
    if number.is_infinite():
        return {"float": "inf" if number > 0 else "-inf"}
    if number == number.to_integral_value() and abs(number) <= 2 ** 53:
        return {"int": str(int(number))}
    value = float(number)
    if value in (float("inf"), float("-inf")):
        return {"float": "inf" if value > 0 else "-inf"}
    if value == int(value) and abs(value) <= 2 ** 53:
        return {"int": str(int(value))}
    return {"float": value.hex()}


def normalize_json(value: Any) -> Any:
    if "number" in value:
        return _json_number(value["number"])
    if "array" in value:
        return {"array": [normalize_json(item) for item in value["array"]]}
    if "object" in value:
        members: dict[str, Any] = {}
        for key, item in value["object"]:
            members.pop(key, None)
            members[key] = normalize_json(item)
        return {"object": sorted([key, item] for key, item in members.items())}
    return value


def json_comparator() -> Comparator:
    def explain(reference: Any, other: Any, raw: bytes) -> str:
        path = first_difference(reference, other)
        return ".".join(path.split(".")[-2:]) or "value"

    return Comparator(lambda a, b, raw: a == b, explain)
