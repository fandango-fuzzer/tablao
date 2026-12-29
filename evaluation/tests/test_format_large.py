"""Oracles, labellers and membership tests of the large image formats, on hand-built inputs.

The inputs are built here byte by byte, without the generator, so the tests pin the language
each oracle accepts: every declared class has a valid member, single corruptions of a valid
member are rejected, and the exact membership test of `harness/baselines/membership.py` agrees
with the independent oracle on the built members. Each large format adds its own section; this
file is shared, so a section only reads its own format's plug-in.
"""

import struct
import zlib

import pytest

from harness import formats
from harness.baselines import membership

# --------------------------------------------------------------------------- png_large

PNG_LARGE = formats.load("png_large")
_PNG_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")


def _png_adam7(number: int) -> tuple[int, int, int, int]:
    return ((0, 8, 0, 8), (4, 8, 0, 8), (0, 4, 4, 8), (2, 4, 0, 4), (0, 2, 2, 4), (1, 2, 0, 2),
            (0, 1, 1, 2))[number - 1]


def _png_scanlines(width: int, height: int, colour: int, depth: int, interlace: int) -> bytes:
    def rows(columns: int, lines: int) -> bytes:
        stride = (columns * _PNG_CHANNELS[colour] * depth + 7) // 8
        return b"".join(bytes([y % 5]) + bytes(range(7, 7 + stride)) for y in range(lines))

    if not interlace:
        return rows(width, height)
    out = b""
    for number in range(1, 8):
        x0, dx, y0, dy = _png_adam7(number)
        columns = max(0, (width - x0 + dx - 1) // dx)
        lines = max(0, (height - y0 + dy - 1) // dy)
        if columns and lines:
            out += rows(columns, lines)
    return out


# Table 17 and a one-entry 0th IFD pointing to an Exif IFD holding the Exif version.
_PNG_SRGB_CHRM = struct.pack(">8I", 31270, 32900, 64000, 33000, 30000, 60000, 15000, 6000)
_PNG_EXIF = (b"MM\x00*\x00\x00\x00\x08" + struct.pack(">HHHII", 1, 0x8769, 4, 1, 26) + bytes(4)
             + struct.pack(">HHHI", 1, 0x9000, 7, 4) + b"0232" + bytes(4))
_PNG_ORDER = (b"cHRM", b"gAMA", b"sRGB", b"sBIT", b"PLTE", b"tRNS", b"bKGD", b"hIST", b"pHYs",
              b"oFFs", b"sPLT", b"tIME", b"eXIf", b"prVt", b"abCd", b"teSt", b"tEXt", b"zTXt",
              b"iTXt")


def png_large(colour=0, depth=8, width=3, height=2, interlace=0, *, before=(), palette=None,
              trns=None, scanlines=None, idat_size=256, level=6, after=b"", ihdr=None):
    """A png_large image; `before` holds ancillary chunks, emitted with PLTE and tRNS in the
    specification's canonical chunk order."""
    ihdr = ihdr or struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, interlace)
    if palette is None and colour == 3:
        palette = bytes(3 * 2**depth)
    elif palette is False:
        palette = None
    if scanlines is None:
        scanlines = _png_scanlines(width, height, colour, depth, interlace)
    chunks = list(before)
    if palette is not None:
        chunks.append(_png_chunk(b"PLTE", palette))
    if trns is not None:
        chunks.append(_png_chunk(b"tRNS", trns))
    chunks.sort(key=lambda c: _PNG_ORDER.index(c[4:8]))
    out = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + b"".join(chunks)
    stream = zlib.compress(scanlines, level)
    for start in range(0, len(stream), idat_size):
        out += _png_chunk(b"IDAT", stream[start:start + idat_size])
    return out + _png_chunk(b"IEND", b"") + after


@pytest.mark.parametrize("label", PNG_LARGE.classes)
def test_png_large_every_class_has_a_valid_member(label):
    colour, depth, interlace = map(int, label.split("/"))
    raw = png_large(colour, depth, interlace=interlace)
    assert PNG_LARGE.valid(raw)
    assert PNG_LARGE.class_of(raw) == label
    assert membership.CHECKERS["png_large"](raw)


def test_png_large_optional_chunks_and_split_idat():
    cases = [
        png_large(0, 1, before=(_png_chunk(b"cHRM", struct.pack(">8I", *([40000] * 8))),
                                _png_chunk(b"gAMA", struct.pack(">I", 45455)),
                                _png_chunk(b"tIME", struct.pack(">HBBBBB", 2026, 10, 23, 9, 0, 0)))),
        png_large(2, 16, width=4, height=4, interlace=1, idat_size=8,
                  before=(_png_chunk(b"sRGB", b"\x00"),
                          _png_chunk(b"pHYs", struct.pack(">IIB", 2835, 2835, 1)),
                          _png_chunk(b"tEXt", b"Comment\x00large image"),
                          _png_chunk(b"zTXt", b"Author\x00\x00" + zlib.compress(b"me")))),
        png_large(3, 4, trns=b"\x00\x80", before=(
            _png_chunk(b"sBIT", b"\x08\x08\x08"), _png_chunk(b"bKGD", b"\x00"),
            _png_chunk(b"hIST", struct.pack(">16H", *range(16, 0, -1))),
            _png_chunk(b"iTXt", b"Title\x00\x00\x00en\x00Titel\x00hello"),
            _png_chunk(b"sPLT", b"Default\x00\x08" + bytes(6)),
            _png_chunk(b"prVt", b"\x01\x02\x03"))),
        png_large(6, 8, before=(
            _png_chunk(b"eXIf", _PNG_EXIF), _png_chunk(b"gAMA", struct.pack(">I", 45455)),
            _png_chunk(b"sRGB", b"\x00"), _png_chunk(b"cHRM", _PNG_SRGB_CHRM),
            _png_chunk(b"tIME", struct.pack(">HBBBBB", 2016, 12, 31, 23, 59, 59)))),
    ]
    assert [PNG_LARGE.class_of(raw) for raw in cases] == ["0/1/0", "2/16/1", "3/4/0", "6/8/0"]
    assert all(PNG_LARGE.valid(raw) and membership.CHECKERS["png_large"](raw) for raw in cases)


def test_png_large_one_entry_palette_with_blank_scanlines():
    # 11.2.2 allows fewer palette entries than 2^depth if the pixels name only those. The
    # language has one-entry palettes with blank scanlines (zero bytes after each filter type;
    # with Adam7, zero bytes only), as png.fan and png25.fan have.
    one = bytes(3)
    cases = [png_large(3, 8, width=1, height=1, palette=one, scanlines=b"\x00\x00"),
             png_large(3, 8, width=2, height=2, palette=one,
                       scanlines=b"\x01\x00\x00\x04\x00\x00", trns=b"\x80",
                       before=(_png_chunk(b"hIST", b"\x00\x04"),)),
             png_large(3, 2, width=5, height=3, interlace=1, palette=one,
                       scanlines=bytes(len(_png_scanlines(5, 3, 3, 2, 1))))]
    assert [PNG_LARGE.class_of(raw) for raw in cases] == ["3/8/0", "3/8/0", "3/2/1"]
    assert all(PNG_LARGE.valid(raw) and membership.CHECKERS["png_large"](raw) for raw in cases)


_PNG_VALID = png_large()
PNG_LARGE_INVALID = {
    "bad CRC": _PNG_VALID[:-13] + bytes([_PNG_VALID[-13] ^ 1]) + _PNG_VALID[-12:],
    "data after IEND": png_large(after=b"\x00"),
    "illegal depth for colour": png_large(2, 4),
    "indexed without palette": png_large(3, 4, palette=False),
    "filter type 5": png_large(scanlines=b"\x05" + bytes(9)),
    "width 17": png_large(width=17),
    "interlace 2": png_large(ihdr=struct.pack(">IIBBBBB", 3, 2, 8, 0, 0, 0, 2)),
    "sRGB intent 4": png_large(before=(_png_chunk(b"sRGB", b"\x04"),)),
    "private chunk too long": png_large(before=(_png_chunk(b"prVt", bytes(17)),)),
    "gAMA other than 45455 with sRGB": png_large(before=(
        _png_chunk(b"gAMA", struct.pack(">I", 50000)), _png_chunk(b"sRGB", b"\x00"))),
    "cHRM other than sRGB with sRGB": png_large(before=(
        _png_chunk(b"sRGB", b"\x00"), _png_chunk(b"cHRM", struct.pack(">8I", *([40000] * 8))))),
    "sPLT frequency rises": png_large(before=(_png_chunk(
        b"sPLT", b"Default\x00\x08" + bytes(4) + b"\x00\x01" + bytes(4) + b"\x00\x02"),)),
    "tIME 30 February": png_large(before=(
        _png_chunk(b"tIME", struct.pack(">HBBBBB", 2024, 2, 30, 0, 0, 0)),)),
    "tIME second 60 off a leap second": png_large(before=(
        _png_chunk(b"tIME", struct.pack(">HBBBBB", 2026, 10, 24, 12, 0, 60)),)),
    "empty Exif directory": png_large(before=(_png_chunk(
        b"eXIf", b"II*\x00\x08\x00\x00\x00\x00\x00\x00\x00\x00\x00"),)),
    "hIST zero for a used entry": png_large(3, 1, before=(_png_chunk(b"hIST", bytes(4)),)),
    "tIME second 60 (a leap second, left out)": png_large(before=(
        _png_chunk(b"tIME", struct.pack(">HBBBBB", 2016, 12, 31, 23, 59, 60)),)),
    "five-entry palette at depth 4": png_large(3, 4, palette=bytes(15),
                                               scanlines=b"\x00\x01\x23\x02\x00\x01"),
    "one-entry palette, pixel 1": png_large(3, 8, width=1, height=1, palette=bytes(3),
                                            scanlines=b"\x00\x01"),
    "one-entry palette with bKGD": png_large(3, 8, width=1, height=1, palette=bytes(3),
                                             scanlines=b"\x00\x00",
                                             before=(_png_chunk(b"bKGD", b"\x00"),)),
    "alpha table longer than the palette": png_large(3, 4, palette=bytes(3 * 16), trns=bytes(17)),
}


@pytest.mark.parametrize("name", sorted(PNG_LARGE_INVALID))
def test_png_large_corruptions_are_rejected(name):
    raw = PNG_LARGE_INVALID[name]
    assert not PNG_LARGE.valid(raw)
    assert PNG_LARGE.class_of(raw) is None


# --------------------------------------------------------------------------- bmp_large

BMP_LARGE = formats.load("bmp_large")
_LCS_SRGB = 0x73524742
# A version 4 colour space: LCS_CALIBRATED_RGB, the sRGB primaries in CIEXYZ (2.30 fixed point)
# and a gamma of 2.2 per channel (16.16 fixed point).
_BMP_CALIBRATED = struct.pack("<I9I3I", 0, *(round(v * 2**30) for v in (
    0.4124, 0.2126, 0.0193, 0.3576, 0.7152, 0.1192, 0.1805, 0.0722, 0.9505)),
    *[round(2.2 * 2**16)] * 3)
_BMP_MASKS = {"bitfields-565": (0xF800, 0x07E0, 0x001F), "bitfields-555": (0x7C00, 0x03E0, 0x001F),
              "bitfields": (0x00FF0000, 0x0000FF00, 0x000000FF),
              "bitfields-alpha": (0x00FF0000, 0x0000FF00, 0x000000FF)}


def bmp_large(size=40, bits=24, compression=0, width=3, height=2, *, pixels=None, masks=None,
              alpha=0, used=0, table=None, file_size=None, offset=None):
    rows = abs(height)
    if pixels is None:
        if compression in (1, 2):
            pixels = b"".join(bytes([width, 0x21]) + b"\x00\x00" for _ in range(rows)) + b"\x00\x01"
        else:
            packed, stride = (width * bits + 7) // 8, (width * bits + 31) // 32 * 4
            pixels = b"".join(bytes(range(1, packed + 1)) + bytes(stride - packed)
                              for _ in range(rows))
    if masks is None:
        masks = (0, 0, 0)
    if table is None:
        table = b"".join(bytes([i, i, i, 0]) for i in range(2**bits)) if bits <= 8 else b""
    info = struct.pack("<IiiHHIIiiII", size, width, height, 1, bits, compression, len(pixels),
                       2835, 2835, used, 0)
    extra = b""
    if size == 108:
        info += struct.pack("<IIII", *masks, alpha) + _BMP_CALIBRATED
    elif size == 124:
        info += struct.pack("<IIIII", *masks, alpha, _LCS_SRGB) + bytes(48)
        info += struct.pack("<IIII", 4, 0, 0, 0)
    elif compression == 3:
        extra = struct.pack("<III", *masks)
    body = info + extra + table + pixels
    offset = 14 + len(info) + len(extra) + len(table) if offset is None else offset
    file_size = 14 + len(body) if file_size is None else file_size
    return b"BM" + struct.pack("<IHHI", file_size, 0, 0, offset) + body


def _bmp_for(label: str) -> bytes:
    size, bits, kind, order = label.split("/")
    size, bits = int(size), int(bits)
    compression = {"rgb": 0, "rle8": 1, "rle4": 2}.get(kind, 3)
    masks = _BMP_MASKS.get(kind, (0, 0, 0))
    alpha = 0xFF000000 if kind == "bitfields-alpha" else 0
    return bmp_large(size, bits, compression, height=-2 if order == "top-down" else 2,
                     masks=masks, alpha=alpha)


def test_bmp_large_declares_64_classes():
    assert len(BMP_LARGE.classes) == len(set(BMP_LARGE.classes)) == 64


@pytest.mark.parametrize("label", BMP_LARGE.classes)
def test_bmp_large_every_class_has_a_valid_member(label):
    raw = _bmp_for(label)
    assert BMP_LARGE.valid(raw)
    assert BMP_LARGE.class_of(raw) == label
    assert membership.CHECKERS["bmp_large"](raw)


def test_bmp_large_dimensions_and_rle_escape_codes():
    # A 4x2 RLE8 image using every escape code: row 1 is an encoded run of 1 then an absolute
    # run of 3; row 2 is a forward delta of 4; then the end-of-line and end-of-bitmap codes.
    row1 = b"\x01\x0a" + b"\x00\x03\x04\x05\x06\x00" + b"\x00\x00"
    row2 = b"\x00\x02\x04\x00" + b"\x00\x00"
    cases = [
        bmp_large(40, 8, width=16, height=16),
        bmp_large(124, 32, 3, masks=_BMP_MASKS["bitfields-alpha"], alpha=0xFF000000),
        bmp_large(40, 8, 1, width=4, height=2, pixels=row1 + row2 + b"\x00\x01", used=256),
    ]
    assert BMP_LARGE.valid(cases[0]) and BMP_LARGE.class_of(cases[0]) == "40/8/rgb/bottom-up"
    assert BMP_LARGE.valid(cases[1]) and BMP_LARGE.class_of(cases[1]) == "124/32/bitfields-alpha/bottom-up"
    assert BMP_LARGE.valid(cases[2]) and BMP_LARGE.class_of(cases[2]) == "40/8/rle8/bottom-up"
    assert all(membership.CHECKERS["bmp_large"](raw) for raw in cases)


def test_bmp_large_two_entry_colour_table():
    # An uncompressed image of any bit count may carry a two-entry table (biClrUsed 2), as
    # bmp.fan's 1x1 images do; 4 and 8-bit images then store the pixel bytes 0 and 1 only.
    two = b"\x10\x20\x30\x00\x40\x50\x60\x00"
    cases = [bmp_large(40, bits, width=1, height=1, used=2, table=two, pixels=bytes(4))
             for bits in (1, 4, 8, 24, 32)]
    cases += [bmp_large(108, 8, width=2, height=-2, used=2, table=two,
                        pixels=b"\x01\x00\x00\x00" * 2),
              bmp_large(124, 4, width=3, height=1, used=2, table=two, pixels=b"\x01\x01\x00\x00")]
    assert [BMP_LARGE.class_of(raw) for raw in cases] == [
        "40/1/rgb/bottom-up", "40/4/rgb/bottom-up", "40/8/rgb/bottom-up", "40/24/rgb/bottom-up",
        "40/32/rgb/bottom-up", "108/8/rgb/top-down", "124/4/rgb/bottom-up"]
    assert all(BMP_LARGE.valid(raw) and membership.CHECKERS["bmp_large"](raw) for raw in cases)


_BMP_VALID = bmp_large()
BMP_LARGE_INVALID = {
    "file size": bmp_large(file_size=10),
    "truncated": bmp_large()[:-1],
    "trailing byte": bmp_large() + b"\x00",
    "width 17": bmp_large(width=17),
    "top-down RLE": bmp_large(40, 8, 1, height=-2),
    "masks with BI_RGB": bmp_large(108, 32, 0, masks=_BMP_MASKS["bitfields"]),
    "RLE line too wide": bmp_large(40, 8, 1, height=1, pixels=b"\x05\x01\x00\x00\x00\x01"),
    "RLE8 absolute run padding not zero": bmp_large(
        40, 8, 1, width=3, height=1, pixels=b"\x00\x03\x01\x02\x03\x07\x00\x00\x00\x01"),
    "palette reserved byte": bmp_large(40, 1, table=b"\x00\x00\x00\x01\xff\xff\xff\x00"),
    "V4 header naming sRGB": bmp_large(108, 24).replace(
        _BMP_CALIBRATED, struct.pack("<I", _LCS_SRGB) + bytes(48)),
    "two-entry table indexed by 2": bmp_large(40, 8, width=1, height=1, used=2,
                                              table=bytes(8), pixels=b"\x02\x00\x00\x00"),
    "two-entry table, 4-bit byte 0x10": bmp_large(40, 4, width=2, height=1, used=2,
                                                  table=bytes(8), pixels=b"\x10\x00\x00\x00"),
    "two-entry table with RLE": bmp_large(40, 8, 1, width=1, height=1, used=2, table=bytes(8),
                                          pixels=b"\x01\x00\x00\x00\x00\x01"),
    "three-entry table": bmp_large(40, 8, width=1, height=1, used=3, table=bytes(12),
                                   pixels=bytes(4)),
}


@pytest.mark.parametrize("name", sorted(BMP_LARGE_INVALID))
def test_bmp_large_corruptions_are_rejected(name):
    raw = BMP_LARGE_INVALID[name]
    assert not BMP_LARGE.valid(raw)
    assert BMP_LARGE.class_of(raw) is None


# --------------------------------------------------------------------------- tga_large

TGA_LARGE = formats.load("tga_large")


def _tga_sample_bytes(depth: int) -> int:
    return (depth + 7) // 8


def tga_large(image_type, depth, *, origin=0, idlen=0, cmap_entry=0, width=3, height=2,
              alpha=False, pixels=None):
    mapped = image_type in (1, 9)
    alpha_bits = 8 if alpha else 0
    desc = (0x20 if origin else 0) | alpha_bits
    header = bytes([idlen, 1 if mapped else 0, image_type]) + b"\x00\x00"
    header += struct.pack("<H", 256 if mapped else 0) + bytes([cmap_entry])
    header += b"\x00\x00\x00\x00" + struct.pack("<HH", width, height) + bytes([depth, desc])
    out = header + (b"TEST"[:idlen])
    if mapped:
        out += bytes(range(1, _tga_sample_bytes(cmap_entry) + 1)) * 256
    bpp = _tga_sample_bytes(depth)
    if pixels is None:
        if image_type in (1, 2, 3):
            pixels = bytes(range(1, bpp + 1)) * (width * height)
        else:
            pixels = b"".join(bytes([0x80 | (width - 1)]) + bytes(range(1, bpp + 1))
                              for _ in range(height))
    return out + pixels


def _tga_for(label: str) -> bytes:
    image_type, sample, origin, idp = label.split("/")
    image_type = int(image_type)
    kwargs = dict(origin=1 if origin == "tl" else 0, idlen=4 if idp == "id" else 0)
    if sample.startswith("cm"):
        return tga_large(image_type, 8, cmap_entry=int(sample[2:]), **kwargs)
    return tga_large(image_type, int(sample.rstrip("a")), alpha=sample.endswith("a"), **kwargs)


def test_tga_large_declares_56_classes():
    assert len(TGA_LARGE.classes) == len(set(TGA_LARGE.classes)) == 56


@pytest.mark.parametrize("label", TGA_LARGE.classes)
def test_tga_large_every_class_has_a_valid_member(label):
    raw = _tga_for(label)
    assert TGA_LARGE.valid(raw)
    assert TGA_LARGE.class_of(raw) == label
    assert membership.CHECKERS["tga_large"](raw)


def test_tga_large_rle_mixes_raw_and_repeated_runs():
    # A 4x2 RLE grayscale image: row of a repeated run of 2 then a raw run of 2; row of one raw run.
    row1 = b"\x81\x07" + b"\x01\x0a\x0b"
    row2 = b"\x03\x01\x02\x03\x04"
    raw = tga_large(11, 8, width=4, height=2, pixels=row1 + row2)
    assert TGA_LARGE.valid(raw) and TGA_LARGE.class_of(raw) == "11/8/bl/noid"
    assert membership.CHECKERS["tga_large"](raw)


def test_tga_large_image_id_of_any_length_up_to_4():
    raw = tga_large(2, 24, idlen=2, width=16, height=16)
    assert TGA_LARGE.valid(raw) and TGA_LARGE.class_of(raw) == "2/24/bl/id"
    assert membership.CHECKERS["tga_large"](raw)


_TGA_VALID = tga_large(2, 24)
TGA_LARGE_INVALID = {
    "unknown image type": tga_large(2, 24)[:2] + b"\x05" + tga_large(2, 24)[3:],
    "width 17": tga_large(2, 24, width=17),
    "32-bit alpha on grayscale": tga_large(3, 8)[:17] + b"\x08" + tga_large(3, 8)[18:],
    "colour map on true-colour": b"\x00\x01" + tga_large(2, 24)[2:],
    "rle run crosses scanline": tga_large(11, 8, width=2, height=2, pixels=b"\x83\x01\x00\x00"),
    "rle image wider than 4": tga_large(11, 8, width=5, height=1, pixels=b"\x84\x01"),
    "image ID of 5 bytes": b"\x05" + tga_large(2, 24)[1:18] + b"ABCDE" + tga_large(2, 24)[18:],
    "short raw pixels": tga_large(2, 24, pixels=b"\x01\x02\x03"),
}


@pytest.mark.parametrize("name", sorted(TGA_LARGE_INVALID))
def test_tga_large_corruptions_are_rejected(name):
    raw = TGA_LARGE_INVALID[name]
    assert not TGA_LARGE.valid(raw)
    assert TGA_LARGE.class_of(raw) is None


# --------------------------------------------------------------------------- small in large

def _png_small(width, height, colour, scanlines, *chunks, depth=8):
    """A PNG of one IDAT chunk at zlib's default level, as png.fan, png25.fan and png_rich.fan
    write it; `chunks` come between IHDR and IDAT."""
    ihdr = struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + b"".join(chunks)
            + _png_chunk(b"IDAT", zlib.compress(scanlines)) + _png_chunk(b"IEND", b""))


def _bmp_small(bits, table=b"\x10\x20\x30\x00\x40\x50\x60\x00"):
    """bmp.fan: a 1x1 image with a two-entry colour table and pixel 0."""
    info = struct.pack("<IiiHHIIiiII", 40, 1, 1, 1, bits, 0, 4, 0, 0, 2, 0)
    return b"BM" + struct.pack("<IHHI", 66, 0, 0, 62) + info + table + bytes(4)


_ONE_PLTE = _png_chunk(b"PLTE", bytes(3))


def _tga_2x2(image_type, depth, descriptor=0, image_id=b""):
    """The header and image ID of a 2x2 image of tga.fan and tga32.fan."""
    return (bytes([len(image_id), 0, image_type]) + bytes(9) + b"\x02\x00\x02\x00"
            + bytes([depth, descriptor]) + image_id)
_SRGB_GAMA = (_png_chunk(b"gAMA", struct.pack(">I", 45455)), _png_chunk(b"sRGB", b"\x01"))
IMAGE_SMALL_MEMBERS = {
    "png": [_png_small(1, 1, 3, b"\x00\x00", _ONE_PLTE),
            _png_small(1, 1, 6, b"\x00\x01\x02\x03\x04")],
    "png25": [_png_small(2, 2, 3, b"\x01\x00\x00\x04\x00\x00", _ONE_PLTE),
              _png_small(2, 2, 2, b"\x03" + bytes(range(6)) + b"\x02" + bytes(6))],
    "png_rich": [_png_small(4, 4, 3, b"\x04\x1b" * 4, *_SRGB_GAMA,
                            _png_chunk(b"PLTE", bytes(range(12))),
                            _png_chunk(b"tRNS", b"\x00\x80"),
                            _png_chunk(b"pHYs", struct.pack(">IIB", 1, 2835, 1)),
                            _png_chunk(b"tEXt", b"Description\x00" + b"~" * 24), depth=2),
                 _png_small(4, 4, 0, (b"\x01" + bytes(range(8))) * 4,
                            _png_chunk(b"tRNS", b"\xff\xff"), depth=16)],
    "bmp": [_bmp_small(bits) for bits in (1, 4, 8, 24, 32)],
    "bmp_rich": [bmp_large(108, 24, width=4, height=4),
                 bmp_large(40, 8, 1, width=3, height=1,
                           pixels=b"\x00\x03\x01\x02\x03\x00\x00\x00\x00\x01")],
    "tga": [_tga_2x2(10, 32) + (b"\x81" + b"\x01\x02\x03\x04") * 2,
            _tga_2x2(3, 8) + b"\x07\x08\x09\x0a"],
    "tga32": [_tga_2x2(11, 8, 0x20, b"TEST") + b"\x81\x05\x81\x06"],
}
IMAGE_LARGE = {"png": "png_large", "png25": "png_large", "png_rich": "png_large",
               "bmp": "bmp_large", "bmp_rich": "bmp_large", "tga": "tga_large",
               "tga32": "tga_large"}


@pytest.mark.parametrize("small", sorted(IMAGE_SMALL_MEMBERS))
def test_image_small_members_are_in_the_large_language(small):
    """The language of each large image specification holds its small and rich ones'."""
    from harness.baselines import parse_back

    raws = IMAGE_SMALL_MEMBERS[small]
    large = formats.load(IMAGE_LARGE[small])
    assert [raw for raw in raws if not formats.load(small).valid(raw)] == []
    assert [raw for raw, member in parse_back(small, raws).member.items() if not member] == []
    assert [raw for raw, member in parse_back(large.name, raws).member.items()
            if not member] == []
    assert [raw for raw in raws if not large.valid(raw)] == []
    assert [raw for raw in raws if large.class_of(raw) not in large.classes] == []
