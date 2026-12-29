"""Oracles and labellers of the rich specifications png_rich and bmp_rich, on hand-built inputs.

The inputs are built here byte by byte, without the generator, so the tests pin the language
each oracle accepts: every declared class has a valid member, and single corruptions of a valid
member are rejected.
"""

import struct
import zlib

import pytest

from harness import formats

PNG = formats.load("png_rich")
BMP = formats.load("bmp_rich")

CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")


def png(colour=0, depth=8, width=3, height=2, filters=(0, 1), *, palette=None, trns=None,
        before=(), scanlines=None, ihdr=None, after=b""):
    """A PNG with the given header; `before` holds ancillary chunks placed before IDAT.

    Indexed images get a full palette unless `palette` is given (False leaves PLTE out)."""
    ihdr = ihdr or struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, 0)
    row = (width * CHANNELS[colour] * depth + 7) // 8
    if scanlines is None:
        scanlines = b"".join(bytes([filters[y % len(filters)]]) + bytes(range(7, 7 + row))
                             for y in range(height))
    if palette is None and colour == 3:
        palette = bytes(3 * 2**depth)
    elif palette is False:
        palette = None
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
    head = [c for c in before if c[4:8] in (b"gAMA", b"sRGB")]
    tail = [c for c in before if c[4:8] not in (b"gAMA", b"sRGB")]
    out += b"".join(head)
    if palette is not None:
        out += chunk(b"PLTE", palette)
    if trns is not None:
        out += chunk(b"tRNS", trns)
    out += b"".join(tail)
    return out + chunk(b"IDAT", zlib.compress(scanlines)) + chunk(b"IEND", b"") + after


@pytest.mark.parametrize("label", PNG.classes)
def test_png_every_class_has_a_valid_member(label):
    colour, depth = map(int, label.split("/"))
    raw = png(colour, depth)
    assert PNG.valid(raw)
    assert PNG.class_of(raw) == label


def test_png_optional_chunks_and_transparency_forms():
    gama = chunk(b"gAMA", struct.pack(">I", 45455))
    srgb = chunk(b"sRGB", b"\x03")
    phys = chunk(b"pHYs", struct.pack(">IIB", 2835, 2835, 1))
    text = chunk(b"tEXt", b"Comment\x00small image")
    cases = [
        png(0, 1, before=(gama, text), trns=struct.pack(">H", 1)),
        png(2, 16, palette=bytes(range(12)), trns=struct.pack(">HHH", 65535, 0, 7)),
        png(3, 2, palette=bytes(range(12)), trns=b"\x00\x80", before=(srgb, phys)),
        png(6, 8, palette=bytes(range(3)), before=(gama, srgb, phys, text)),
        png(4, 16, width=1, height=4, filters=(4, 3, 2, 1)),
    ]
    assert [PNG.class_of(raw) for raw in cases] == ["0/1", "2/16", "3/2", "6/8", "4/16"]
    assert all(PNG.valid(raw) for raw in cases)


VALID_PNG = png()

PNG_INVALID = {
    "bad CRC": VALID_PNG[:-13] + bytes([VALID_PNG[-13] ^ 1]) + VALID_PNG[-12:],
    "truncated": VALID_PNG[:-6],
    "data after IEND": png(after=b"\x00"),
    "illegal depth for colour": png(2, 4),
    "indexed without palette": png(3, 4, palette=False),
    "palette in greyscale": png(0, 8, palette=bytes(3)),
    "short palette": png(3, 2, palette=bytes(9)),
    "tRNS with alpha": png(6, 8, trns=struct.pack(">HHH", 0, 0, 0)),
    "grey key above depth": png(0, 1, trns=struct.pack(">H", 2)),
    "key of wrong size": png(2, 8, trns=struct.pack(">H", 2)),
    "alpha table too long": png(3, 1, trns=b"\x00\x00\x00"),
    "filter type 5": png(filters=(5,)),
    "short scanline": png(scanlines=b"\x00\x01\x02\x00\x01\x02"),
    "width 5": png(width=5),
    "interlaced": png(ihdr=struct.pack(">IIBBBBB", 3, 2, 8, 0, 0, 0, 1)),
    "sRGB intent 4": png(before=(chunk(b"sRGB", b"\x04"),)),
    "zero gamma": png(before=(chunk(b"gAMA", bytes(4)),)),
    "pHYs unit 2": png(before=(chunk(b"pHYs", struct.pack(">IIB", 1, 1, 2)),)),
    "unregistered keyword": png(before=(chunk(b"tEXt", b"Banner\x00x"),)),
    "text of 25 characters": png(before=(chunk(b"tEXt", b"Comment\x00" + b"x" * 25),)),
    "gAMA other than 45455 with sRGB": png(before=(chunk(b"gAMA", struct.pack(">I", 100000)),
                                                   chunk(b"sRGB", b"\x00"))),
}


@pytest.mark.parametrize("name", sorted(PNG_INVALID))
def test_png_corruptions_are_rejected(name):
    raw = PNG_INVALID[name]
    assert not PNG.valid(raw)
    assert PNG.class_of(raw) is None


LCS_SRGB = 0x73524742
# A version 4 colour space: LCS_CALIBRATED_RGB, the sRGB primaries in CIEXYZ (2.30 fixed point)
# and a gamma of 2.2 per channel (16.16 fixed point).
CALIBRATED = struct.pack("<I9I3I", 0, *(round(v * 2**30) for v in (
    0.4124, 0.2126, 0.0193, 0.3576, 0.7152, 0.1192, 0.1805, 0.0722, 0.9505)),
    *[round(2.2 * 2**16)] * 3)
MASKS = {16: (0xF800, 0x07E0, 0x001F), 32: (0x00FF0000, 0x0000FF00, 0x000000FF)}


def bmp(size=40, bits=24, compression=0, width=3, height=2, *, pixels=None, masks=None,
        alpha=0, used=0, table=None, file_size=None, offset=None):
    """A BMP with the given header; `pixels` defaults to zero-padded rows or one run per line."""
    rows = abs(height)
    if pixels is None:
        if compression in (1, 2):
            pixels = b"".join(bytes([width, 0x21]) + b"\x00\x00" for _ in range(rows)) + b"\x00\x01"
        else:
            packed, stride = (width * bits + 7) // 8, (width * bits + 31) // 32 * 4
            pixels = b"".join(bytes(range(1, packed + 1)) + bytes(stride - packed)
                              for _ in range(rows))
    if masks is None:
        masks = MASKS.get(bits, (0, 0, 0)) if compression == 3 else (0, 0, 0)
    if table is None:
        table = b"".join(bytes([i, i, i, 0]) for i in range(2**bits)) if bits <= 8 else b""
    info = struct.pack("<IiiHHIIiiII", size, width, height, 1, bits, compression, len(pixels),
                       2835, 2835, used, 0)
    extra = b""
    if size == 108:
        info += struct.pack("<IIII", *masks, alpha) + CALIBRATED
    elif size == 124:
        info += struct.pack("<IIIII", *masks, alpha, LCS_SRGB) + bytes(48)
        info += struct.pack("<IIII", 4, 0, 0, 0)
    elif compression == 3:
        extra = struct.pack("<III", *masks)
    body = info + extra + table + pixels
    offset = 14 + len(info) + len(extra) + len(table) if offset is None else offset
    file_size = 14 + len(body) if file_size is None else file_size
    return b"BM" + struct.pack("<IHHI", file_size, 0, 0, offset) + body


def _bmp_for(label: str) -> bytes:
    size, bits, compression, order = label.split("/")
    code = {"rgb": 0, "rle8": 1, "rle4": 2, "bitfields": 3}[compression]
    return bmp(int(size), int(bits), code, height=-2 if order == "top-down" else 2)


def test_bmp_declares_54_classes():
    assert len(BMP.classes) == len(set(BMP.classes)) == 54


@pytest.mark.parametrize("label", BMP.classes)
def test_bmp_every_class_has_a_valid_member(label):
    raw = _bmp_for(label)
    assert BMP.valid(raw)
    assert BMP.class_of(raw) == label


def test_bmp_masks_palette_sizes_and_run_forms():
    rle4_absolute = b"\x00\x03\x12\x30" + b"\x01\x05\x00\x00" + b"\x00\x01"  # 3 + 1 pixels
    rle8_mixed = b"\x02\x07\x01\x09\x00\x00" + b"\x00\x03\x01\x02\x03\x00\x00\x00" + b"\x00\x01"
    cases = [
        bmp(40, 16, 3, masks=(0x7C00, 0x03E0, 0x001F)),
        bmp(108, 32, 3, alpha=0xFF000000),
        bmp(124, 4, 2, width=4, height=1, pixels=rle4_absolute, used=16),
        bmp(40, 8, 1, height=2, pixels=rle8_mixed, used=256),
        bmp(124, 1, 0, width=4, height=-4),
    ]
    assert [BMP.class_of(raw) for raw in cases] == [
        "40/16/bitfields/bottom-up", "108/32/bitfields/bottom-up", "124/4/rle4/bottom-up",
        "40/8/rle8/bottom-up", "124/1/rgb/top-down"]
    assert all(BMP.valid(raw) for raw in cases)


BMP_INVALID = {
    "file size": bmp(file_size=10),
    "pixel offset": bmp(offset=60),
    "truncated": bmp()[:-1],
    "trailing byte": bmp() + b"\x00",
    "RLE8 at 16 bits": bmp(40, 16, 1, pixels=b"\x03\x00\x00\x00\x00\x01"),
    "top-down RLE": bmp(40, 8, 1, height=-2),
    "RLE line too wide": bmp(40, 8, 1, height=1, pixels=b"\x04\x01\x00\x00\x00\x01"),
    "RLE without end of bitmap": bmp(40, 8, 1, height=1, pixels=b"\x03\x01\x00\x00"),
    "RLE delta": bmp(40, 8, 1, height=1, pixels=b"\x00\x02\x01\x00\x02\x01\x00\x00\x00\x01"),
    "nonstandard masks": bmp(40, 16, 3, masks=(0xF000, 0x0F00, 0x00F0)),
    "masks with BI_RGB": bmp(108, 32, 0, masks=MASKS[32]),
    "nonzero row padding": bmp(40, 8, 0, pixels=b"\x01\x02\x03\x09" * 2),
    "palette reserved byte": bmp(40, 1, 0, table=b"\x00\x00\x00\x01\xff\xff\xff\x00"),
    "short palette": bmp(40, 4, 0, table=bytes(8), used=2),
    "colours used 3": bmp(40, 4, 0, used=3),
    "width 5": bmp(width=5),
    "zero height": bmp(height=0, pixels=b""),
    "V5 profile size": bmp(124, 24, 0).replace(struct.pack("<IIII", 4, 0, 0, 0),
                                               struct.pack("<IIII", 4, 0, 8, 0)),
    "V4 header naming sRGB": bmp(108, 24, 0).replace(CALIBRATED,
                                                     struct.pack("<I", LCS_SRGB) + bytes(48)),
    "RLE8 absolute run padding not zero": bmp(40, 8, 1, width=3, height=1,
                                              pixels=b"\x00\x03\x01\x02\x03\x09\x00\x00\x00\x01"),
}


@pytest.mark.parametrize("name", sorted(BMP_INVALID))
def test_bmp_corruptions_are_rejected(name):
    raw = BMP_INVALID[name]
    assert not BMP.valid(raw)
    assert BMP.class_of(raw) is None
