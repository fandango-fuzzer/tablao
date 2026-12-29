"""PNG with every legal colour type and bit depth pairing (15 classes).

A rich specification for the tests: `specs/png_rich.fan` describes non-interlaced images of 1 to 4
pixels each way with a filter type per scanline, a palette sized to the bit depth for indexed
colour, optional tRNS, gAMA (45455 with sRGB), sRGB, pHYs and tEXt (up to 24 printable
characters) chunks, and one IDAT chunk. It shares the PNG parser (libspng) and coverage scope.

The oracle checks the chunk structure and every rule of the specification's language itself
(stdlib zlib and struct), requires that no MUST-level rule of the PNG Third Edition is broken
(`harness.strict`), then decodes the image with the pure-Python `pypng` reader. No part shares
code with libspng or with the checker in `harness/validators.py`.
"""

from __future__ import annotations

import io
import re
import struct
import warnings
import zlib

from harness import strict
from harness.formats.base import FormatSpec

SIGNATURE = b"\x89PNG\r\n\x1a\n"
DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
KEYWORDS = (b"Title", b"Author", b"Description", b"Comment", b"Software")
# The chunk sequence of the specification: optional chunks in their fixed places, one IDAT.
_ORDER = re.compile(r"IHDR (gAMA )?(sRGB )?(PLTE )?(tRNS )?(pHYs )?(tEXt )?IDAT IEND ")
_MAX_U31 = 2**31 - 1
# Table 17: the gamma of sRGB.
SRGB_GAMMA = 45455


def _chunks(raw: bytes) -> list[tuple[bytes, bytes]] | None:
    """The (type, data) chunks of a PNG with correct framing and CRCs, ending at IEND."""
    if raw[:8] != SIGNATURE:
        return None
    chunks, offset = [], 8
    while offset < len(raw):
        if offset + 12 > len(raw):
            return None
        length = int.from_bytes(raw[offset:offset + 4], "big")
        kind = raw[offset + 4:offset + 8]
        end = offset + 12 + length
        if length > _MAX_U31 or end > len(raw):
            return None
        data = raw[offset + 8:offset + 8 + length]
        if raw[end - 4:end] != zlib.crc32(kind + data).to_bytes(4, "big"):
            return None
        chunks.append((kind, data))
        offset = end
        if kind == b"IEND":
            break
    if offset != len(raw) or not chunks or chunks[-1][0] != b"IEND":
        return None
    return chunks


def _row_bytes(width: int, colour: int, depth: int) -> int:
    return (width * CHANNELS[colour] * depth + 7) // 8


def _unfilter(pixels: bytes, height: int, row_bytes: int, bpp: int) -> list[bytearray] | None:
    """The reconstructed rows, or None if a filter type is out of range."""
    rows, prior = [], bytearray(row_bytes)
    for y in range(height):
        line = pixels[y * (row_bytes + 1):(y + 1) * (row_bytes + 1)]
        kind, encoded = line[0], line[1:]
        if kind > 4:
            return None
        row = bytearray(row_bytes)
        for x, value in enumerate(encoded):
            left = row[x - bpp] if x >= bpp else 0
            above = prior[x]
            corner = prior[x - bpp] if x >= bpp else 0
            if kind == 1:
                value += left
            elif kind == 2:
                value += above
            elif kind == 3:
                value += (left + above) >> 1
            elif kind == 4:
                estimate = left + above - corner
                distances = (abs(estimate - left), abs(estimate - above), abs(estimate - corner))
                value += (left, above, corner)[distances.index(min(distances))]
            row[x] = value & 0xFF
        rows.append(row)
        prior = row
    return rows


def _header(raw: bytes) -> tuple[int, int] | None:
    """(colour type, bit depth) of an input in the specification's language, else None."""
    chunks = _chunks(raw)
    if chunks is None:
        return None
    kinds = [kind for kind, _ in chunks]
    if not _ORDER.fullmatch("".join(kind.decode("latin-1") + " " for kind in kinds)):
        return None
    data = dict(chunks)  # each chunk type occurs at most once (checked above)
    ihdr = data[b"IHDR"]
    if len(ihdr) != 13:
        return None
    width, height, depth, colour, compression, filtering, interlace = struct.unpack(
        ">IIBBBBB", ihdr
    )
    if not (1 <= width <= 4 and 1 <= height <= 4) or depth not in DEPTHS.get(colour, ()):
        return None
    if compression or filtering or interlace:
        return None

    gama = data.get(b"gAMA")
    if gama is not None and (len(gama) != 4 or not 1 <= int.from_bytes(gama, "big") <= _MAX_U31):
        return None
    srgb = data.get(b"sRGB")
    if srgb is not None and (len(srgb) != 1 or srgb[0] > 3):
        return None
    if srgb is not None and gama is not None and int.from_bytes(gama, "big") != SRGB_GAMMA:
        return None
    phys = data.get(b"pHYs")
    if phys is not None:
        if len(phys) != 9:
            return None
        ppu_x, ppu_y, unit = struct.unpack(">IIB", phys)
        if ppu_x > _MAX_U31 or ppu_y > _MAX_U31 or unit > 1:
            return None
    text = data.get(b"tEXt")
    if text is not None:
        keyword, separator, words = text.partition(b"\x00")
        if keyword not in KEYWORDS or not separator:
            return None
        if len(words) > 24 or any(not 0x20 <= byte <= 0x7E for byte in words):
            return None

    plte = data.get(b"PLTE")
    if colour == 3:
        if plte is None or len(plte) != 3 * 2**depth:
            return None
    elif colour in (0, 4):
        if plte is not None:
            return None
    elif plte is not None and (not plte or len(plte) % 3 or len(plte) > 768):
        return None
    trns = data.get(b"tRNS")
    if trns is not None:
        if colour in (4, 6) or not trns:
            return None
        if colour == 3 and len(trns) > len(plte) // 3:  # at most one alpha per entry
            return None
        if colour in (0, 2):
            if len(trns) != {0: 2, 2: 6}[colour]:
                return None
            samples = struct.unpack(f">{len(trns) // 2}H", trns)
            if any(sample >= 2**depth for sample in samples):
                return None

    try:
        inflater = zlib.decompressobj()
        pixels = inflater.decompress(data[b"IDAT"]) + inflater.flush()
    except zlib.error:
        return None
    if not inflater.eof or inflater.unused_data:
        return None
    row_bytes = _row_bytes(width, colour, depth)
    if len(pixels) != height * (row_bytes + 1):
        return None
    bpp = max(1, CHANNELS[colour] * depth // 8)
    if _unfilter(pixels, height, row_bytes, bpp) is None:
        return None
    return colour, depth


def _decodes(raw: bytes) -> bool:
    """Whether pypng reads the image and every pixel row, with warnings treated as errors."""
    import png

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            width, height, rows, _info = png.Reader(file=io.BytesIO(raw)).asDirect()
            return sum(1 for _row in rows) == height and width > 0
    except Exception:
        return False


def valid(raw: bytes) -> bool:
    """An input in the specification's language that breaks no MUST-level rule of the
    standard and that pypng fully decodes."""
    return _header(raw) is not None and not strict.must("png", raw) and _decodes(raw)


def class_of(raw: bytes) -> str | None:
    """`<colour type>/<bit depth>` of a valid input, None for anything else."""
    header = _header(raw)
    return None if header is None else f"{header[0]}/{header[1]}"


CLASSES = tuple(f"{colour}/{depth}" for colour, depths in DEPTHS.items() for depth in depths)

SPEC = FormatSpec(
    name="png_rich",
    fan="specs/png_rich.fan",
    harness_dir="png",
    coverage_source="spng.c",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="png",
    parser="libspng 0.7.4",
    oracle="pypng full decode, a stdlib structural check and strict PNG rules",
    binary="png",
)
