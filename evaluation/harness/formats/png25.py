"""PNG, five colour types crossed with the first row's five filter types (25 classes).

A rich specification for the tests, `specs/png25.fan` (2x2 pixels). It shares the
PNG oracle, parser and coverage scope; the oracle also requires that no MUST-level rule of the
PNG Third Edition is broken (`harness.strict`).
"""

from __future__ import annotations

import struct
import zlib

from harness import strict
from harness.formats.base import FormatSpec

_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def class_of(raw: bytes) -> str | None:
    """`<colour type>/<first-row filter>`, read from IHDR and the decompressed IDAT data."""
    try:
        width, height = struct.unpack(">II", raw[16:24])
        depth, colour = raw[24], raw[25]
        row_bytes = (width * _CHANNELS[colour] * depth + 7) // 8
        chunks, offset = [], 8
        while offset + 12 <= len(raw):
            length = int.from_bytes(raw[offset:offset + 4], "big")
            if raw[offset + 4:offset + 8] == b"IDAT":
                chunks.append(raw[offset + 8:offset + 8 + length])
            offset += length + 12
        pixels = zlib.decompress(b"".join(chunks))
    except (KeyError, struct.error, zlib.error):
        return None
    if (width, height) != (2, 2) or len(pixels) != height * (row_bytes + 1) or pixels[0] > 4:
        return None
    return f"{colour}/{pixels[0]}"


def _valid(raw: bytes) -> bool:
    from harness.validators import valid_png

    return valid_png(raw) and not strict.must("png", raw)


SPEC = FormatSpec(
    name="png25",
    fan="specs/png25.fan",
    harness_dir="png",
    coverage_source="spng.c",
    classes=tuple(f"{colour}/{filter_}" for colour in (0, 2, 3, 4, 6) for filter_ in range(5)),
    valid=_valid,
    class_of=class_of,
    extension="png",
    parser="libspng 0.7.4",
    oracle="stdlib zlib/struct PNG checker + strict PNG rules",
    binary="png",
)
