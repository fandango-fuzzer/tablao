"""PNG with every legal colour type and bit depth, with and without Adam7 interlacing (30
classes).

A large specification of the benchmark: `specs/png_large.fan` describes images of 1 to 16 pixels
each way in every pairing of colour type and bit depth, progressive or Adam7-interlaced, with a
filter type per scanline. Indexed images have a palette of one entry per index value, or of one
entry with blank scanlines (zero bytes after each filter type, or zero bytes only with Adam7)
and no bKGD chunk; truecolour images an optional suggested palette of 1 to 256 entries. The chunks
libspng reads before the image data (all but iCCP) may appear, each at most once and in a fixed
order: cHRM, gAMA, sRGB (with which gAMA and cHRM hold the sRGB values), sBIT, PLTE, tRNS (a
colour key or an alpha table), bKGD, hIST (indexed images, every frequency nonzero), pHYs, oFFs,
sPLT (entries after the first of frequency zero), tIME (a calendar date without 29 February,
second 0 to 59), eXIf (an Exif profile whose two directories have one entry each), a private
ancillary chunk, then up to three text chunks (tEXt, zTXt, iTXt with or without compression)
under registered keywords. The image data is the zlib stream of the scanlines at a compression
level from 0 to 9, split into IDAT chunks of at most 1 to 256 bytes. It shares the PNG parser
(libspng) and coverage scope.

Classes: `<colour type>/<bit depth>/<interlace method>`, the 15 legal pairs of colour type
and bit depth, each progressive (0) or Adam7-interlaced (1).

The oracle checks the chunk structure and every rule of the specification's language itself
(stdlib zlib and struct, including its own Adam7 layout and filter reconstruction), requires
strict validity under the PNG Third Edition (`harness.strict`: no MUST-level rule broken, and
the Exif and tIME rules it marks uncertain), then decodes the image with the pure-Python
`pypng` reader. No part shares code with libspng, with the checker in `harness/validators.py`,
or with the specification's helpers.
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
KEYWORDS = (b"Title", b"Author", b"Description", b"Copyright", b"Creation Time", b"Software",
            b"Disclaimer", b"Warning", b"Source", b"Comment")
LANGUAGES = (b"", b"en", b"de", b"x-klingon")
PALETTE_NAMES = (b"Default", b"Web safe", b"Greys")
MAX_SIDE = 16
# The chunk sequence of the specification: optional chunks in their fixed places.
PRIVATE_TYPES = (b"prVt", b"abCd", b"teSt")
# Exif profiles: the 0th directory's one entry points to the Exif directory (tag 0x8769), whose
# one entry is the Exif version 0232 (tag 0x9000), in either byte order.
EXIF = tuple(head + struct.pack(order + "HHHII", 1, 0x8769, 4, 1, 26) + bytes(4)
             + struct.pack(order + "HHHI", 1, 0x9000, 7, 4) + b"0232" + bytes(4)
             for head, order in ((b"II*\x00\x08\x00\x00\x00", "<"),
                                 (b"MM\x00*\x00\x00\x00\x08", ">")))
# Table 17: the gamma, white point and primaries of sRGB.
SRGB_GAMMA = 45455
SRGB_CHROMATICITIES = (31270, 32900, 64000, 33000, 30000, 60000, 15000, 6000)
# Days of the months (February in a common year).
_MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
# Rules the strict check marks uncertain that the specification follows.
FOLLOWED = ("uncertain: png: eXIf 0th IFD has no entries",
            "uncertain: png: tIME day beyond its month",
            "uncertain: png: tIME second 60 outside a leap second")
_ORDER = re.compile(r"IHDR (cHRM )?(gAMA )?(sRGB )?(sBIT )?(PLTE )?(tRNS )?(bKGD )?(hIST )?"
                    r"(pHYs )?(oFFs )?(sPLT )?(tIME )?(eXIf )?((prVt|abCd|teSt) )?"
                    r"((tEXt|zTXt|iTXt) ){0,3}(IDAT )+IEND ")
_MAX_U31 = 2**31 - 1
# Adam7 passes: first column, column step, first row, row step.
_ADAM7 = ((0, 8, 0, 8), (4, 8, 0, 8), (0, 4, 4, 8), (2, 4, 0, 4), (0, 2, 2, 4), (1, 2, 0, 2),
          (0, 1, 1, 2))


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
    if offset != len(raw) or not chunks or chunks[-1] != (b"IEND", b""):
        return None
    return chunks


def _row_bytes(width: int, colour: int, depth: int) -> int:
    return (width * CHANNELS[colour] * depth + 7) // 8


def _subimages(width: int, height: int, interlace: int) -> list[tuple[int, int]]:
    """(columns, rows) of each non-empty subimage, in storage order."""
    if not interlace:
        return [(width, height)]
    passes = []
    for x0, dx, y0, dy in _ADAM7:
        columns = max(0, (width - x0 + dx - 1) // dx)
        rows = max(0, (height - y0 + dy - 1) // dy)
        if columns and rows:
            passes.append((columns, rows))
    return passes


def _unfilter(line: bytes, prior: bytearray, bpp: int) -> bytearray | None:
    """One reconstructed row, or None if the filter type is out of range."""
    kind, encoded = line[0], line[1:]
    if kind > 4:
        return None
    row = bytearray(len(encoded))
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
    return row


def _scanlines_ok(pixels: bytes, width: int, height: int, colour: int, depth: int,
                  interlace: int, blank: bool) -> bool:
    """Whether the decompressed data is exactly the scanlines of the image, with legal filter
    types; `blank` (an indexed image with a one-entry palette) asks for zero bytes after each
    filter type, and with Adam7 for zero bytes only."""
    if blank and interlace:
        return not any(pixels) and len(pixels) == sum(
            rows * (1 + _row_bytes(columns, colour, depth))
            for columns, rows in _subimages(width, height, interlace))
    bpp = max(1, CHANNELS[colour] * depth // 8)
    offset = 0
    for columns, rows in _subimages(width, height, interlace):
        stride = _row_bytes(columns, colour, depth)
        prior = bytearray(stride)
        for _ in range(rows):
            line = pixels[offset:offset + 1 + stride]
            offset += 1 + stride
            if len(line) != 1 + stride:
                return False
            row = _unfilter(line, prior, bpp)
            if row is None:
                return False
            if blank and any(line[1:]):
                return False
            prior = row
    return offset == len(pixels)


def _keyword_text(data: bytes) -> tuple[bytes, bytes] | None:
    keyword, separator, rest = data.partition(b"\x00")
    if keyword not in KEYWORDS or not separator:
        return None
    return keyword, rest


def _printable(text: bytes, most: int) -> bool:
    return len(text) <= most and all(0x20 <= byte <= 0x7E for byte in text)


def _inflate(data: bytes) -> bytes | None:
    """The data of a complete zlib stream that ends exactly at the end of `data`."""
    try:
        inflater = zlib.decompressobj()
        out = inflater.decompress(data) + inflater.flush()
    except zlib.error:
        return None
    if not inflater.eof or inflater.unused_data:
        return None
    return out


def _text_ok(kind: bytes, data: bytes) -> bool:
    parsed = _keyword_text(data)
    if parsed is None:
        return False
    _keyword, rest = parsed
    if kind == b"tEXt":
        return _printable(rest, 24)
    if kind == b"zTXt":
        if rest[:1] != b"\x00":
            return False
        text = _inflate(rest[1:])
        return text is not None and _printable(text, 24) and zlib.compress(text) == rest[1:]
    # iTXt: compression flag, method, language tag, translated keyword, text.
    if len(rest) < 2 or rest[0] not in (0, 1) or rest[1] != 0:
        return False
    flag = rest[0]
    language, separator, rest = rest[2:].partition(b"\x00")
    if language not in LANGUAGES or not separator:
        return False
    translated, separator, text = rest.partition(b"\x00")
    if not separator or not _printable(translated, 8):
        return False
    if flag:
        plain = _inflate(text)
        return plain is not None and _printable(plain, 24) and zlib.compress(plain) == text
    return _printable(text, 24)


def _idat_ok(parts: list[bytes]) -> bytes | None:
    """The scanlines of IDAT chunks in the language: zlib.compress at a level from 0 to 9,
    split into chunks of one size from 1 to 256 bytes (every chunk but the last full)."""
    stream = b"".join(parts)
    size = len(parts[0]) if len(parts) > 1 else 256
    if size > 256 or any(len(part) != size for part in parts[:-1]):
        return None
    if not 0 < len(parts[-1]) <= size:
        return None
    pixels = _inflate(stream)
    if pixels is None:
        return None
    if not any(zlib.compress(pixels, level) == stream for level in range(10)):
        return None
    return pixels


def _below(data: bytes, depth: int) -> bool:
    """Whether every two-byte sample of `data` lies below 2^depth."""
    return all(sample < 2**depth for sample in struct.unpack(f">{len(data) // 2}H", data))


def _header(raw: bytes) -> tuple[int, int, int] | None:
    """(colour type, bit depth, interlace method) of an input in the language, else None."""
    chunks = _chunks(raw)
    if chunks is None:
        return None
    kinds = [kind for kind, _ in chunks]
    if not _ORDER.fullmatch("".join(kind.decode("latin-1") + " " for kind in kinds)):
        return None
    single = {kind: data for kind, data in chunks if kind not in (b"IDAT", b"tEXt", b"zTXt",
                                                                    b"iTXt")}
    ihdr = single[b"IHDR"]
    if len(ihdr) != 13:
        return None
    width, height, depth, colour, compression, filtering, interlace = struct.unpack(
        ">IIBBBBB", ihdr)
    if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
        return None
    if depth not in DEPTHS.get(colour, ()) or compression or filtering or interlace > 1:
        return None

    chrm = single.get(b"cHRM")
    if chrm is not None and (len(chrm) != 32 or any(
            value > 100000 for value in struct.unpack(">8I", chrm))):
        return None
    gama = single.get(b"gAMA")
    if gama is not None and (len(gama) != 4 or not 1 <= int.from_bytes(gama, "big") <= _MAX_U31):
        return None
    srgb = single.get(b"sRGB")
    if srgb is not None and (len(srgb) != 1 or srgb[0] > 3):
        return None
    if srgb is not None and gama is not None and int.from_bytes(gama, "big") != SRGB_GAMMA:
        return None
    if srgb is not None and chrm is not None and struct.unpack(">8I", chrm) != SRGB_CHROMATICITIES:
        return None
    sbit = single.get(b"sBIT")
    if sbit is not None:
        most = 8 if colour == 3 else depth
        if len(sbit) != {0: 1, 2: 3, 3: 3, 4: 2, 6: 4}[colour]:
            return None
        if any(not 1 <= bits <= most for bits in sbit):
            return None

    plte = single.get(b"PLTE")
    if colour == 3:
        if plte is None or len(plte) not in (3, 3 * 2**depth):
            return None
    elif colour in (0, 4):
        if plte is not None:
            return None
    elif plte is not None and (not plte or len(plte) % 3 or len(plte) > 768):
        return None
    trns = single.get(b"tRNS")
    if trns is not None:
        if colour in (4, 6) or not trns:
            return None
        if colour == 3:
            if len(trns) > len(plte) // 3:
                return None
        elif len(trns) != {0: 2, 2: 6}[colour] or not _below(trns, depth):
            return None
    bkgd = single.get(b"bKGD")
    if bkgd is not None:
        if len(bkgd) != {0: 2, 2: 6, 3: 1, 4: 2, 6: 6}[colour]:
            return None
        if colour == 3:
            if bkgd[0] >= 2**depth or len(plte) == 3:  # none with a one-entry palette
                return None
        elif not _below(bkgd, depth):
            return None
    hist = single.get(b"hIST")
    if hist is not None and (colour != 3 or len(hist) != 2 * (len(plte) // 3)
                             or 0 in struct.unpack(f">{len(hist) // 2}H", hist)):
        return None
    phys = single.get(b"pHYs")
    if phys is not None:
        if len(phys) != 9:
            return None
        ppu_x, ppu_y, unit = struct.unpack(">IIB", phys)
        if ppu_x > _MAX_U31 or ppu_y > _MAX_U31 or unit > 1:
            return None
    offs = single.get(b"oFFs")
    if offs is not None and (len(offs) != 9 or offs[8] > 1):
        return None
    exif = single.get(b"eXIf")
    if exif is not None and exif not in EXIF:
        return None
    for kind in PRIVATE_TYPES:
        if kind in single and len(single[kind]) > 16:
            return None
    splt = single.get(b"sPLT")
    if splt is not None:
        name, separator, rest = splt.partition(b"\x00")
        if name not in PALETTE_NAMES or not separator or not rest or rest[0] not in (8, 16):
            return None
        entry = 6 if rest[0] == 8 else 10
        if not 1 <= len(rest[1:]) // entry <= 4 or len(rest[1:]) % entry:
            return None
        frequencies = [int.from_bytes(rest[k - 2:k], "big")
                       for k in range(1 + entry, len(rest) + 1, entry)]
        if any(frequencies[1:]):
            return None  # the entries after the first have frequency zero
    time = single.get(b"tIME")
    if time is not None:
        if len(time) != 7:
            return None
        _year, month, day, hour, minute, second = struct.unpack(">HBBBBB", time)
        if not (1 <= month <= 12 and 1 <= day <= 31 and hour <= 23 and minute <= 59
                and second <= 60):
            return None
        if day > _MONTH_DAYS[month - 1] or second > 59:
            return None  # February has 28 days and seconds stop at 59 here
    for kind, data in chunks:
        if kind in (b"tEXt", b"zTXt", b"iTXt") and not _text_ok(kind, data):
            return None

    pixels = _idat_ok([data for kind, data in chunks if kind == b"IDAT"])
    blank = colour == 3 and len(plte) == 3
    if pixels is None or not _scanlines_ok(pixels, width, height, colour, depth, interlace,
                                           blank):
        return None
    return colour, depth, interlace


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


def _strictly_valid(raw: bytes) -> bool:
    """No MUST-level rule of the standard broken, nor an uncertain rule the specification
    follows (`harness.strict`)."""
    return not any(not message.startswith(("uncertain:", "unchecked:", "should:"))
                   or message in FOLLOWED for message in strict.violations("png", raw))


def valid(raw: bytes) -> bool:
    """An input in the specification's language that breaks no rule of the standard the
    specification follows and that pypng fully decodes."""
    return _header(raw) is not None and _strictly_valid(raw) and _decodes(raw)


def class_of(raw: bytes) -> str | None:
    """`<colour type>/<bit depth>/<interlace method>` of a valid input, None for anything
    else."""
    header = _header(raw)
    return None if header is None else "/".join(map(str, header))


CLASSES = tuple(f"{colour}/{depth}/{interlace}" for colour, depths in DEPTHS.items()
                for depth in depths for interlace in (0, 1))

SPEC = FormatSpec(
    name="png_large",
    fan="specs/png_large.fan",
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
