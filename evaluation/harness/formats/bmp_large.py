"""BMP with three header versions, six bit counts, four compressions, both row orders, and the
5-6-5/5-5-5 and alpha variants of bit-field compression (64 classes).

A large specification of the benchmark: `specs/bmp_large.fan` describes images of 1 to 16 pixels
each way with a BITMAPINFOHEADER, BITMAPV4HEADER (colour space LCS_CALIBRATED_RGB) or
BITMAPV5HEADER (LCS_sRGB); 1, 4, 8, 16, 24 or 32 bits per pixel; BI_RGB, BI_RLE8, BI_RLE4 or
BI_BITFIELDS compression; and bottom-up or top-down rows (run-length images are bottom-up
only). The colour table is full for 1, 4 and 8 bits, or an uncompressed image of any bit count
has a two-entry table (biClrUsed 2); a 4 or 8-bit image then stores the pixel bytes 0 and 1
only, so its pixels index only those entries. Run-length streams use every escape code:
encoded runs, absolute runs (zero-padded), a forward delta within a line, end of line and end
of bitmap. It shares the BMP parser (stb_image) and coverage scope; stb_image does not support
run-length BMPs and rejects them.

Classes: `<header size>/<bit count>/<compression>/<row order>`, where bit-field compression is
split into `bitfields-565`/`bitfields-555` for 16 bits and `bitfields`/`bitfields-alpha` for
32 bits (the presence of an alpha mask). Run-length images are bottom-up only.

The oracle checks every header field, the palette, the masks and the pixel array against the
specification's language (stdlib only, including its own run-length parser with delta codes),
requires strict validity under the BMP documentation (`harness.strict`: no MUST-level rule
broken, and a version 4 colour space of LCS_CALIBRATED_RGB and zero RLE4 padding, which it
marks uncertain), then decodes the image with Pillow. No part shares code with stb_image.
"""

from __future__ import annotations

import io
import struct

from harness import strict
from harness.formats.base import FormatSpec

VERSIONS = (40, 108, 124)
# Legal compressions per bit count.
FORMATS = {1: (0,), 4: (0, 2), 8: (0, 1), 16: (0, 3), 24: (0,), 32: (0, 3)}
MASKS_565 = (0xF800, 0x07E0, 0x001F)
MASKS_555 = (0x7C00, 0x03E0, 0x001F)
MASKS_888 = (0x00FF0000, 0x0000FF00, 0x000000FF)
MASKS = {16: (MASKS_565, MASKS_555), 32: (MASKS_888,)}
MAX_SIDE = 16
LCS_SRGB = 0x73524742
LCS_GM_IMAGES = 4
# A version 4 header's colour space: LCS_CALIBRATED_RGB, the sRGB primaries as CIEXYZ
# endpoints (2.30 fixed point) and a gamma of 2.2 per channel (16.16 fixed point).
CALIBRATED_RGB = struct.pack("<I9I3I", 0, 442811128, 228277512, 20723217, 383970076,
                             767940153, 127990025, 193810399, 77524160, 1020591604,
                             0x23333, 0x23333, 0x23333)
# Rules the strict check marks uncertain that the specification follows.
FOLLOWED = ("uncertain: bmp: V4 bV4CSType other than LCS_CALIBRATED_RGB",
            "uncertain: bmp: RLE4 absolute run padding not zero")


def _rle_widths(stream: bytes, four_bit: bool) -> list[int] | None:
    """Pixels per line of a run-length stream that ends exactly at its end-of-bitmap code,
    with encoded, absolute, delta (dy == 0), end-of-line and end-of-bitmap codes."""
    widths, pixels, offset = [], 0, 0
    while offset + 2 <= len(stream):
        count, value = stream[offset], stream[offset + 1]
        offset += 2
        if count:
            pixels += count
            continue
        if value == 0:  # end of line
            widths.append(pixels)
            pixels = 0
        elif value == 1:  # end of bitmap
            return widths if offset == len(stream) and pixels == 0 else None
        elif value == 2:  # delta: dx forward, dy must be 0 (stays within the line)
            if offset + 2 > len(stream) or stream[offset] < 1 or stream[offset + 1] != 0:
                return None
            pixels += stream[offset]
            offset += 2
        else:  # absolute run of `value` pixels, zero-padded to a 16-bit boundary
            size = (value + 1) // 2 if four_bit else value
            if size & 1 and stream[offset + size:offset + size + 1] != b"\x00":
                return None  # the padding byte is zero
            offset += size + (size & 1)
            if offset > len(stream):
                return None
            pixels += value
    return None


def _header(raw: bytes) -> tuple[int, int, int, bool, tuple[int, int, int] | None, int] | None:
    """(header size, bit count, compression, top-down, rgb masks, alpha mask) of an input in the
    language, else None."""
    if len(raw) < 54 or raw[:2] != b"BM":
        return None
    file_size, reserved, offset, size = struct.unpack_from("<IIII", raw, 2)
    if file_size != len(raw) or reserved or size not in VERSIONS or len(raw) < 14 + size:
        return None
    (width, height, planes, bits, compression, image_size, _x_ppm, _y_ppm, used,
     important) = struct.unpack_from("<iiHHIIiiII", raw, 18)
    if planes != 1 or bits not in FORMATS or compression not in FORMATS[bits]:
        return None
    top_down = height < 0
    rows = -height if top_down else height
    rle = compression in (1, 2)
    side = 4 if rle else MAX_SIDE
    if not (1 <= width <= side and 1 <= rows <= side) or (rle and top_down):
        return None
    # biClrUsed: zero, the full table of 1, 4 and 8-bit images, or a two-entry table of an
    # uncompressed image of any bit count.
    allowed = ((0, 1 << bits) if bits <= 8 else (0,)) + ((2,) if compression == 0 else ())
    if important or used not in allowed:
        return None
    entries = used or (1 << bits if bits <= 8 else 0)

    position = 14 + size
    if size == 40 and compression == 3:
        if len(raw) < position + 12:
            return None  # the three masks after the header are cut off
        masks = struct.unpack_from("<III", raw, position)
        alpha = 0
        position += 12
    elif size > 40:
        *masks, alpha = struct.unpack_from("<IIII", raw, 54)
        if size == 108 and raw[70:122] != CALIBRATED_RGB:
            return None
        if size == 124:
            cs_type, = struct.unpack_from("<I", raw, 70)
            if cs_type != LCS_SRGB or any(raw[74:122]):
                return None
            intent, profile_data, profile_size, reserved_v5 = struct.unpack_from("<IIII", raw,
                                                                                 122)
            if intent != LCS_GM_IMAGES or profile_data or profile_size or reserved_v5:
                return None
    else:
        masks, alpha = None, 0
    rgb_masks = tuple(masks) if masks is not None else None
    if masks is not None:
        if compression == 3:
            if rgb_masks not in MASKS[bits] or alpha not in (
                    (0, 0xFF000000) if bits == 32 else (0,)):
                return None
        elif any(masks) or alpha:
            return None

    table = raw[position:position + 4 * entries]
    if len(table) != 4 * entries or any(table[3::4]):
        return None
    position += len(table)
    if offset != position:
        return None
    pixels = raw[offset:]
    if image_size != len(pixels):
        return None
    if rle:
        if _rle_widths(pixels, compression == 2) != [width] * rows:
            return None
    else:
        packed = (width * bits + 7) // 8
        stride = (width * bits + 31) // 32 * 4
        if len(pixels) != rows * stride:
            return None
        if any(any(pixels[row * stride + packed:(row + 1) * stride]) for row in range(rows)):
            return None
        if used == 2 and bits in (4, 8) and any(
                byte > 1 for row in range(rows)
                for byte in pixels[row * stride:row * stride + packed]):
            return None  # index rows of a two-entry table hold the bytes 0 and 1 only
    return size, bits, compression, top_down, rgb_masks, alpha


def _decodes(raw: bytes, width: int, rows: int) -> bool:
    """Whether Pillow opens and fully decodes the image at its declared size."""
    from PIL import Image

    try:
        with Image.open(io.BytesIO(raw), formats=["BMP"]) as image:
            image.load()
            return image.size == (width, rows)
    except Exception:
        return False


def _strictly_valid(raw: bytes) -> bool:
    """No MUST-level rule of the standard broken, nor an uncertain rule the specification
    follows (`harness.strict`)."""
    return not any(not message.startswith(("uncertain:", "unchecked:", "should:"))
                   or message in FOLLOWED for message in strict.violations("bmp", raw))


def valid(raw: bytes) -> bool:
    """An input in the specification's language that Pillow fully decodes and that breaks no
    rule of the standard the specification follows."""
    if _header(raw) is None or not _strictly_valid(raw):
        return False
    width, height = struct.unpack_from("<ii", raw, 18)
    return _decodes(raw, width, abs(height))


def _compression_label(compression: int, bits: int, rgb_masks, alpha: int) -> str:
    if compression == 0:
        return "rgb"
    if compression == 1:
        return "rle8"
    if compression == 2:
        return "rle4"
    if bits == 16:
        return "bitfields-565" if rgb_masks == MASKS_565 else "bitfields-555"
    return "bitfields-alpha" if alpha else "bitfields"


def _label(size: int, bits: int, compression: int, top_down: bool, rgb_masks, alpha: int) -> str:
    kind = _compression_label(compression, bits, rgb_masks, alpha)
    return f"{size}/{bits}/{kind}/{'top-down' if top_down else 'bottom-up'}"


def class_of(raw: bytes) -> str | None:
    """`<header size>/<bit count>/<compression>/<row order>` of a valid input, else None."""
    header = _header(raw)
    return None if header is None else _label(*header)


def _classes() -> tuple[str, ...]:
    labels = []
    for size in VERSIONS:
        for bits, compressions in FORMATS.items():
            for compression in compressions:
                if compression == 3 and bits == 16:
                    variants = [(MASKS_565, 0), (MASKS_555, 0)]
                elif compression == 3 and size == 40:
                    # A BITMAPINFOHEADER holds only the three RGB masks, so no alpha channel.
                    variants = [(MASKS_888, 0)]
                elif compression == 3:
                    variants = [(MASKS_888, 0), (MASKS_888, 0xFF000000)]
                else:
                    variants = [(None, 0)]
                orders = (False,) if compression in (1, 2) else (False, True)
                for rgb_masks, alpha in variants:
                    for top_down in orders:
                        labels.append(_label(size, bits, compression, top_down, rgb_masks, alpha))
    return tuple(labels)


CLASSES = _classes()

SPEC = FormatSpec(
    name="bmp_large",
    fan="specs/bmp_large.fan",
    harness_dir="bmp",
    coverage_source="stb_image.h",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="bmp",
    parser="stb_image 2.30",
    oracle="Pillow full decode, a stdlib structural check and strict BMP rules",
    binary="bmp",
)
