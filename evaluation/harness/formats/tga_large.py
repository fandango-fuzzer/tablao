"""TGA with colour-mapped, true-colour and grayscale images, each raw or run-length, both
origins and an optional image ID (56 classes).

A large specification of the benchmark: `specs/tga_large.fan` describes images in every image type
stb_image reads: colour-mapped (1) and its run-length form (9) with a 256-entry colour map at
16 or 24 bits and an 8-bit index; true-colour (2) and its run-length form (10) at 16, 24 or 32
bits, 32-bit with or without an alpha attribute; and grayscale (3) and its run-length form
(11) at 8 bits. Raw images are 1 to 16 pixels each way, run-length images 1 to 4. Rows are
bottom-up or top-down (image-descriptor bit 5), with or without an image ID of up to 4 bytes.
Run-length streams mix raw and repeated packets, no run crossing a scanline. It shares the
TGA parser (stb_image) and coverage scope.

Classes: `<image type>/<sample>/<origin>/<id>`, where the sample is the bit depth for
true-colour and grayscale (`32a` for 32-bit true-colour with an alpha attribute) and
`cm<entry size>` for a colour-mapped image, the origin is `bl` (bottom-left) or `tl`
(top-left), and the id is `id` (an image ID of 1 to 4 bytes) or `noid`.

The oracle checks every header field, the colour map and the pixel data against the
specification's language (stdlib only, with its own run-length reader), requires that no
MUST-level rule of TGA 2.0 is broken (`harness.strict`), then decodes the image with Pillow.
No part shares code with stb_image.
"""

from __future__ import annotations

import io
import struct

from harness import strict
from harness.formats.base import FormatSpec

MAX_SIDE = 16
RAW_TYPES = (1, 2, 3)
RLE_TYPES = (9, 10, 11)
GREY_TYPES = (3, 11)
TRUECOLOUR_TYPES = (2, 10)
MAPPED_TYPES = (1, 9)
CMAP_ENTRY_SIZES = (16, 24)
TRUECOLOUR_DEPTHS = (16, 24, 32)


def _sample_bytes(depth: int) -> int:
    return (depth + 7) // 8


def _rle_rows(stream: bytes, sample_bytes: int, width: int) -> list[int] | None:
    """Pixels per scanline of a run-length packet stream, or None if it is malformed (a run
    crosses a scanline, overruns the data, or the stream does not end at a line boundary)."""
    widths, line, i = [], 0, 0
    while i < len(stream):
        header = stream[i]
        i += 1
        count = (header & 0x7F) + 1
        i += sample_bytes if header & 0x80 else count * sample_bytes
        if i > len(stream):
            return None
        line += count
        if line > width:
            return None
        if line == width:
            widths.append(line)
            line = 0
    return widths if i == len(stream) and line == 0 else None


def _header(raw: bytes) -> tuple[int, str, int, bool] | None:
    """(image type, sample label, origin bit, image ID present) of an input in the language,
    else None."""
    if len(raw) < 18:
        return None
    (id_length, colourmap_type, image_type, cmap_first, cmap_length, cmap_entry_size,
     x_origin, y_origin, width, height, pixel_depth, descriptor) = struct.unpack_from(
        "<BBBHHBHHHHBB", raw, 0)
    if image_type not in RAW_TYPES + RLE_TYPES:
        return None
    if cmap_first or x_origin or y_origin:
        return None
    if id_length > 4:
        return None
    side = 4 if image_type in RLE_TYPES else MAX_SIDE
    if not (1 <= width <= side and 1 <= height <= side):
        return None
    if descriptor & ~0x2F or (descriptor & 0x0F) not in (0, 8):
        return None
    origin = (descriptor >> 5) & 1
    alpha = bool(descriptor & 0x0F)

    mapped = image_type in MAPPED_TYPES
    if (colourmap_type == 1) != mapped:
        return None
    if mapped:
        if cmap_length != 256 or cmap_entry_size not in CMAP_ENTRY_SIZES or pixel_depth != 8:
            return None
        sample = f"cm{cmap_entry_size}"
    else:
        if cmap_length or cmap_entry_size:
            return None
        if image_type in GREY_TYPES:
            if pixel_depth != 8:
                return None
            sample = "8"
        else:
            if pixel_depth not in TRUECOLOUR_DEPTHS:
                return None
            sample = f"{pixel_depth}a" if (pixel_depth == 32 and alpha) else str(pixel_depth)
    if alpha and not (image_type in TRUECOLOUR_TYPES and pixel_depth == 32):
        return None

    position = 18
    if len(raw) < position + id_length:
        return None
    position += id_length
    if mapped:
        map_bytes = 256 * _sample_bytes(cmap_entry_size)
        if len(raw) < position + map_bytes:
            return None
        position += map_bytes
    pixels = raw[position:]
    if not pixels:
        return None
    sample_bytes = _sample_bytes(pixel_depth)
    if image_type in RAW_TYPES:
        if len(pixels) != width * height * sample_bytes:
            return None
    else:
        if _rle_rows(pixels, sample_bytes, width) != [width] * height:
            return None
    return image_type, sample, origin, bool(id_length)


def _decodes(raw: bytes, width: int, height: int) -> bool:
    """Whether Pillow opens and fully decodes the image at its declared size."""
    from PIL import Image

    try:
        with Image.open(io.BytesIO(raw), formats=["TGA"]) as image:
            image.load()
            return image.size == (width, height)
    except Exception:
        return False


def valid(raw: bytes) -> bool:
    """An input in the specification's language that breaks no MUST-level rule of TGA 2.0
    (`harness.strict`) and that Pillow fully decodes."""
    if _header(raw) is None or strict.must("tga", raw):
        return False
    width, height = struct.unpack_from("<HH", raw, 12)
    return _decodes(raw, width, height)


def _label(image_type: int, sample: str, origin: int, has_id: bool) -> str:
    return f"{image_type}/{sample}/{'tl' if origin else 'bl'}/{'id' if has_id else 'noid'}"


def class_of(raw: bytes) -> str | None:
    """`<image type>/<sample>/<origin>/<id>` of a valid input, else None."""
    header = _header(raw)
    return None if header is None else _label(*header)


def _samples(image_type: int) -> tuple[str, ...]:
    if image_type in GREY_TYPES:
        return ("8",)
    if image_type in MAPPED_TYPES:
        return tuple(f"cm{size}" for size in CMAP_ENTRY_SIZES)
    return ("16", "24", "32", "32a")


CLASSES = tuple(
    _label(image_type, sample, origin, has_id)
    for image_type in RAW_TYPES + RLE_TYPES
    for sample in _samples(image_type)
    for origin in (0, 1)
    for has_id in (False, True)
)

SPEC = FormatSpec(
    name="tga_large",
    fan="specs/tga_large.fan",
    harness_dir="tga",
    coverage_source="stb_image.h",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="tga",
    parser="stb_image 2.30",
    oracle="Pillow full decode, a stdlib structural check and strict TGA rules",
    binary="tga",
)
