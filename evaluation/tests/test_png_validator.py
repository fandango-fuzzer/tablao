"""Regression cases for the independent PNG validity oracle."""

import zlib

from harness.validators import valid_png


def _chunk(kind: bytes, data: bytes) -> bytes:
    return (len(data).to_bytes(4, "big") + kind + data
            + zlib.crc32(kind + data).to_bytes(4, "big"))


def _png(colour: int, pixel: bytes, *, palette: bytes | None = None) -> bytes:
    ihdr = (b"\x00\x00\x00\x01" * 2 + bytes((8, colour, 0, 0, 0)))
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + (_chunk(b"PLTE", palette) if palette is not None else b"")
            + _chunk(b"IDAT", zlib.compress(b"\x00" + pixel))
            + _chunk(b"IEND", b""))


def test_palette_rules_and_decoded_pixel_count() -> None:
    palette = b"\x00\x00\x00\xff\xff\xff"
    assert valid_png(_png(0, b"\x80"))
    assert not valid_png(_png(0, b"\x80", palette=palette))
    assert valid_png(_png(3, b"\x01", palette=palette))
    assert not valid_png(_png(3, b"\x01"))
    assert not valid_png(_png(3, b"\x02", palette=palette))
    assert valid_png(_png(2, b"\x00\x00\x00", palette=palette))
    assert valid_png(_png(2, b"\x00\x00\x00"))
    assert not valid_png(_png(2, b"\x00\x00"))


def test_chunk_crc_is_checked() -> None:
    raw = bytearray(_png(0, b"\x80"))
    raw[29] ^= 1
    assert not valid_png(bytes(raw))
