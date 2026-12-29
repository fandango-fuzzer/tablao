"""Membership of outputs in a specification's language (harness/baselines): the parse with the
specification and the exact tests of membership.py."""

from __future__ import annotations

import struct
import zlib

from harness.baselines import membership, trees_for


def test_trees_for_keeps_only_parses_that_satisfy_the_constraints():
    from fandango.language.parse.parse import parse

    grammar, constraints = parse(
        r"""
<start> ::= <n> <items>
<n> ::= <b>
<items> ::= <b>{0,3}
<b> ::= rb'[\x00-\xff]'
where <n> == len(bytes(<items>)).to_bytes(1, 'big')
""",
        use_stdlib=False, use_cache=False,
    )
    trees = trees_for(grammar, constraints, [b"\x02ab", b"\x01ab", b"\x00"])
    assert [tree is not None for tree in trees] == [True, False, True]
    assert trees[0].to_bytes() == b"\x02ab"


def _chunk(kind: bytes, data: bytes) -> bytes:
    return len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")


def _png(colour: int, pixel: bytes, idat: bytes | None = None) -> bytes:
    ihdr = b"\x00\x00\x00\x01\x00\x00\x00\x01\x08" + bytes([colour]) + b"\x00\x00\x00"
    plte = b"\x00\x00\x00\x03PLTE\x00\x00\x00\xa7z=\xda" if colour == 3 else b""
    idat = zlib.compress(b"\x00" + pixel) if idat is None else idat
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + plte + _chunk(b"IDAT", idat)
            + b"\x00\x00\x00\x00IEND\xaeB`\x82")


def test_png_membership_follows_png_fan():
    assert membership.png(_png(0, b"\x7f"))
    assert membership.png(_png(3, b"\x00"))
    assert membership.png(_png(6, b"\x01\x02\x03\x04"))
    assert not membership.png(_png(2, b"\x7f"))  # colour 2 needs a 3-byte pixel
    assert not membership.png(_png(3, b"\x01"))  # indexed pixel must be palette entry 0
    # Same image, IDAT compressed at level 9: valid PNG, but not zlib.compress's bytes.
    assert not membership.png(_png(0, b"\x7f", zlib.compress(b"\x00\x7f", 9)))


def _tar(data: bytes, flag: bytes) -> bytes:
    pre = (b"f" + b"\x00" * 99 + b"0000644\x00" + b"0000000\x00" * 2
           + b"%011o\x00" % len(data) + b"00000000000\x00")
    post = (flag + b"\x00" * 100 + b"ustar\x00" + b"00" + b"\x00" * 64 + b"\x00" * 16
            + b"\x00" * 155 + b"\x00" * 12)
    checksum = b"%06o\x00 " % (sum(pre) + 256 + sum(post))
    return pre + checksum + post + data + b"\x00" * ((-len(data)) % 512) + b"\x00" * 1024


def test_tar_membership_follows_tar_fan():
    assert membership.tar(_tar(b"x" * 512, b"0"))
    assert membership.tar(_tar(b"", b"5"))
    assert not membership.tar(_tar(b"", b"0"))  # a regular file has data
    assert not membership.tar(_tar(b"x", b"5"))  # a directory has none
    assert not membership.tar(_tar(b"x" * 513, b"0"))  # at most 512 data bytes
    broken = bytearray(_tar(b"x", b"0"))
    broken[150] ^= 1  # checksum digit
    assert not membership.tar(bytes(broken))


def _png25(colour: int, rows: tuple[bytes, bytes], filters=(0, 0), level: int = -1) -> bytes:
    ihdr = b"\x00\x00\x00\x02\x00\x00\x00\x02\x08" + bytes([colour]) + b"\x00\x00\x00"
    plte = b"\x00\x00\x00\x03PLTE\x00\x00\x00\xa7z=\xda" if colour == 3 else b""
    scanlines = bytes([filters[0]]) + rows[0] + bytes([filters[1]]) + rows[1]
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + plte
            + _chunk(b"IDAT", zlib.compress(scanlines, level)) + b"\x00\x00\x00\x00IEND\xaeB`\x82")


def test_png25_membership_follows_png25_fan():
    assert membership.png25(_png25(0, (b"\x01\x02", b"\x03\x04"), (1, 4)))
    assert membership.png25(_png25(3, (b"\x00\x00", b"\x00\x00"), (2, 0)))
    assert membership.png25(_png25(6, (b"\x07" * 8, b"\x08" * 8)))
    assert not membership.png25(_png25(0, (b"\x01\x02", b"\x03\x04"), (5, 0)))  # filter 5
    assert not membership.png25(_png25(2, (b"\x01\x02", b"\x03\x04")))  # rows of 6 bytes
    assert not membership.png25(_png25(3, (b"\x00\x01", b"\x00\x00")))  # palette entry 1
    assert not membership.png25(_png25(0, (b"\x01\x02", b"\x03\x04"), level=9))


def _png_rich(colour: int, depth: int, *chunks: bytes, width: int = 1, height: int = 1,
              filters: int = 0) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, 0)
    row = (width * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour] * depth + 7) // 8
    scanlines = (bytes([filters]) + b"\x05" * row) * height
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + b"".join(chunks)
            + _chunk(b"IDAT", zlib.compress(scanlines)) + b"\x00\x00\x00\x00IEND\xaeB`\x82")


def test_png_rich_membership_follows_png_rich_fan():
    gama, srgb = _chunk(b"gAMA", (45455).to_bytes(4, "big")), _chunk(b"sRGB", b"\x03")
    text = _chunk(b"tEXt", b"Comment\x00hello world")
    assert membership.png_rich(_png_rich(0, 1))
    assert membership.png_rich(_png_rich(0, 16, gama, srgb, _chunk(b"tRNS", b"\xff\xff"), text,
                                         width=4, height=4, filters=4))
    assert membership.png_rich(_png_rich(3, 2, _chunk(b"PLTE", b"\x01" * 12),
                                         _chunk(b"tRNS", b"\x00\x80")))
    assert membership.png_rich(_png_rich(6, 8, _chunk(b"PLTE", b"\x01" * 3), width=3))
    assert not membership.png_rich(_png_rich(2, 4))  # truecolour needs depth 8 or 16
    assert not membership.png_rich(_png_rich(0, 8, _chunk(b"PLTE", b"\x01" * 3)))  # grey: none
    assert not membership.png_rich(_png_rich(3, 2, _chunk(b"PLTE", b"\x01" * 9)))  # 4 entries
    assert not membership.png_rich(_png_rich(0, 2, _chunk(b"tRNS", b"\x00\x04")))  # below 2^2
    assert not membership.png_rich(_png_rich(0, 8, srgb, gama))  # gAMA comes first
    assert not membership.png_rich(_png_rich(0, 8, _chunk(b"gAMA", bytes(4))))  # gamma >= 1
    assert not membership.png_rich(_png_rich(0, 8, _chunk(b"tEXt", b"Title\x00\x07")))
    assert not membership.png_rich(_png_rich(0, 8, filters=5))
    other_gamma = _chunk(b"gAMA", (50000).to_bytes(4, "big"))
    assert not membership.png_rich(_png_rich(0, 8, other_gamma, srgb))  # sRGB fixes gAMA
    assert not membership.png_rich(_png_rich(0, 8, _chunk(b"tEXt", b"Title\x00" + b"x" * 25)))


def _bmp_rich(bits: int, compression: int, height: int, pixels: bytes, size: int = 40,
              masks: bytes = b"") -> bytes:
    palette = b"\x10\x20\x30\x00" * (2**bits if bits <= 8 else 0)
    header = struct.pack("<IiiHHIIiiII", size, 2, height, 1, bits, compression, len(pixels),
                         0, 0, 0, 0)
    if size == 108:  # LCS_CALIBRATED_RGB, the sRGB endpoints, a gamma of 2.2
        header += (masks or bytes(12)) + bytes(4) + struct.pack(
            "<I9I3I", 0, 442811128, 228277512, 20723217, 383970076, 767940153, 127990025,
            193810399, 77524160, 1020591604, *[0x23333] * 3)
    elif size == 124:
        header += (masks or bytes(12)) + bytes(4) + b"BGRs" + bytes(48) + b"\x04" + bytes(15)
    elif compression == 3:
        header += masks
    offset = 14 + len(header) + len(palette)
    return (b"BM" + struct.pack("<IIi", offset + len(pixels), 0, offset) + header + palette
            + pixels)


def test_bmp_rich_membership_follows_bmp_rich_fan():
    rows = b"\x01\x02\x03\x04\x05\x06\x00\x00" * 2  # two 2-pixel 24-bit rows, padded
    masks = b"\x00\xf8\x00\x00\xe0\x07\x00\x00\x1f\x00\x00\x00"
    assert membership.bmp_rich(_bmp_rich(24, 0, 2, rows))
    assert membership.bmp_rich(_bmp_rich(24, 0, -2, rows, size=124))
    assert membership.bmp_rich(_bmp_rich(16, 3, 1, b"\x01\x02\x03\x04", masks=masks))
    assert membership.bmp_rich(_bmp_rich(16, 3, 1, b"\x01\x02\x03\x04", size=108, masks=masks))
    # RLE8: an encoded run of 2 pixels, end of line, end of bitmap.
    assert membership.bmp_rich(_bmp_rich(8, 1, 1, b"\x02\x07\x00\x00\x00\x01"))
    assert not membership.bmp_rich(_bmp_rich(8, 1, -1, b"\x02\x07\x00\x00\x00\x01"))
    assert not membership.bmp_rich(_bmp_rich(8, 1, 1, b"\x01\x07\x00\x00\x00\x01"))  # 1 of 2
    assert not membership.bmp_rich(_bmp_rich(24, 0, 2, rows[:-1] + b"\x01"))  # padding
    assert not membership.bmp_rich(_bmp_rich(24, 2, 2, rows))  # RLE4 needs 4 bits
    assert not membership.bmp_rich(_bmp_rich(16, 0, 1, b"\x01\x02\x03\x04", size=108,
                                             masks=masks))  # masks only for BI_BITFIELDS
    v4 = _bmp_rich(24, 0, 2, rows, size=108)
    assert membership.bmp_rich(v4)
    assert not membership.bmp_rich(v4[:70] + b"BGRs" + bytes(48) + v4[122:])  # V4 names sRGB
