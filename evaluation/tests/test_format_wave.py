"""WAVE plug-in: the independent oracle and labeller on hand-built valid and invalid inputs."""

import io
import struct
import wave

import pytest

from harness import formats
from harness.formats.wave import SUBTYPE_PCM

SPEC = formats.load("wave")


def fmt_body(tag=1, channels=1, rate=8000, bits=16, block_align=None, byte_rate=None,
             ext=None):
    block_align = channels * bits // 8 if block_align is None else block_align
    byte_rate = rate * block_align if byte_rate is None else byte_rate
    body = struct.pack("<HHIIHH", tag, channels, rate, byte_rate, block_align, bits)
    if ext is None and tag == 0xFFFE:
        ext = struct.pack("<HHI", 22, bits, 0) + SUBTYPE_PCM
    return body + (ext or b"")


def chunk(chunk_id, body, size=None, pad=None):
    size = len(body) if size is None else size
    if pad is None:
        pad = b"\x00" if len(body) % 2 else b""
    return chunk_id + struct.pack("<I", size) + body + pad


def riff(*chunks, riff_size=None):
    body = b"WAVE" + b"".join(chunks)
    return b"RIFF" + struct.pack("<I", len(body) if riff_size is None else riff_size) + body


def build(tag=1, channels=1, rate=8000, bits=16, payload=bytes(range(24)), fact=None, **fmt):
    """fmt and data chunks; with the extensible layout, or with `fact`, a fact chunk between
    them that holds the frame count (or the bytes `fact`)."""
    if fact is None and tag == 0xFFFE:
        fact = struct.pack("<I", len(payload) // (channels * bits // 8))
    return riff(chunk(b"fmt ", fmt_body(tag, channels, rate, bits, **fmt)),
                *([chunk(b"fact", fact)] if fact else []), chunk(b"data", payload))


def stdlib_wav(channels, width, frames):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setnchannels(channels)
        writer.setsampwidth(width)
        writer.setframerate(44100)
        writer.writeframes(bytes(range(channels * width * frames)))
    return buffer.getvalue()


def test_spec_is_registered():
    assert len(SPEC.classes) == 8
    assert set(SPEC.classes) == {
        f"{layout}/{bits}bit" for layout in ("pcm", "extensible") for bits in (8, 16, 24, 32)
    }


@pytest.mark.parametrize("layout,tag", [("pcm", 1), ("extensible", 0xFFFE)])
@pytest.mark.parametrize("bits", [8, 16, 24, 32])
@pytest.mark.parametrize("channels", [1, 2])
@pytest.mark.parametrize("blocks", [1, 4])
def test_every_class_is_labelled_from_hand_built_input(layout, tag, bits, channels, blocks):
    raw = build(tag=tag, channels=channels, bits=bits, payload=bytes(range(24 * blocks)))
    assert SPEC.valid(raw)
    assert SPEC.class_of(raw) == f"{layout}/{bits}bit"


@pytest.mark.parametrize("channels", [1, 2])
@pytest.mark.parametrize("width", [1, 2, 3, 4])
def test_stdlib_written_files_are_valid_pcm(channels, width):
    frames = 24 // (channels * width)
    raw = stdlib_wav(channels, width, frames)
    assert SPEC.valid(raw)
    assert SPEC.class_of(raw) == f"pcm/{8 * width}bit"


def test_valid_wave_outside_the_subset_is_unlabelled():
    odd_payload = build(bits=8, payload=b"\x80\x81\x82")  # 3 frames + RIFF pad byte
    extra_chunk = riff(chunk(b"fmt ", fmt_body()),
                       chunk(b"LIST", b"INFO" + chunk(b"INAM", b"x\x00")),
                       chunk(b"data", bytes(24)))
    three_channels = build(channels=3, bits=8)
    unusual_rate = build(rate=96000)
    waveformatex_pcm = build(ext=b"\x00\x00")  # 18-byte fmt with cbSize 0
    pcm_with_fact = build(fact=struct.pack("<I", 12))
    for raw in (odd_payload, extra_chunk, three_channels, unusual_rate, waveformatex_pcm,
                pcm_with_fact):
        assert SPEC.valid(raw)
        assert SPEC.class_of(raw) is None


INVALID = {
    "riff size too large": build()[:4] + struct.pack("<I", len(build()) - 7) + build()[8:],
    "riff size too small": riff(chunk(b"fmt ", fmt_body()), chunk(b"data", bytes(24)),
                                riff_size=36),
    "not WAVE": b"RIFF" + build()[4:8] + b"AVI " + build()[12:],
    "truncated data": build()[:-1],
    "data size overstated": riff(chunk(b"fmt ", fmt_body()), chunk(b"data", bytes(24), size=26)),
    "fmt size wrong": riff(chunk(b"fmt ", fmt_body(), size=18), chunk(b"data", bytes(24))),
    "block align wrong": build(block_align=4),
    "byte rate wrong": build(byte_rate=8000),
    "partial frame": build(channels=2, bits=24, payload=bytes(9)),
    "empty data": build(payload=b""),
    "missing data chunk": riff(chunk(b"fmt ", fmt_body())),
    "data before fmt": riff(chunk(b"data", bytes(24)), chunk(b"fmt ", fmt_body())),
    "two fmt chunks": riff(chunk(b"fmt ", fmt_body()), chunk(b"fmt ", fmt_body()),
                           chunk(b"data", bytes(24))),
    "odd chunk without pad": riff(chunk(b"fmt ", fmt_body()),
                                  chunk(b"data", bytes(3), pad=b""), riff_size=None),
    "nonzero pad byte": build(bits=8, payload=bytes(3))[:-1] + b"\x01",
    "IEEE float format": build(tag=3, bits=32),
    "zero channels": build(channels=0, block_align=0),
    "zero sample rate": build(rate=0),
    "12-bit samples": build(bits=12, block_align=2, byte_rate=16000),
    "PCM tag with extension": build(ext=struct.pack("<HHI", 22, 16, 0) + SUBTYPE_PCM),
    "extensible without extension": build(tag=0xFFFE, ext=b"\x00\x00"),
    "extensible bad cbSize": build(tag=0xFFFE, ext=struct.pack("<HHI", 20, 16, 0) + SUBTYPE_PCM),
    "extensible valid bits differ": build(tag=0xFFFE,
                                          ext=struct.pack("<HHI", 22, 12, 0) + SUBTYPE_PCM),
    "extensible float subformat": build(tag=0xFFFE, bits=32, ext=struct.pack("<HHI", 22, 32, 0)
                                        + b"\x03" + SUBTYPE_PCM[1:]),
    "not RIFF": b"RIFX" + build()[4:],
    "extensible without fact": riff(chunk(b"fmt ", fmt_body(0xFFFE)), chunk(b"data", bytes(24))),
    "extensible fact frame count": build(tag=0xFFFE, fact=struct.pack("<I", 13)),
    "too short": b"RIFF\x04\x00\x00\x00WAVE",
}


@pytest.mark.parametrize("name", sorted(INVALID))
def test_invalid_inputs_are_rejected_and_unlabelled(name):
    raw = INVALID[name]
    assert not SPEC.valid(raw), name
    assert SPEC.class_of(raw) is None, name


def test_oracle_agrees_with_stdlib_frame_count():
    raw = build(channels=2, bits=24, payload=bytes(range(48)))
    with wave.open(io.BytesIO(raw)) as reader:
        assert reader.getnframes() == 8 and reader.getsampwidth() == 3
    assert SPEC.valid(raw)


def test_strict_c_harness_accepts_valid_and_rejects_invalid():
    if not SPEC.harness_path.is_file():
        pytest.skip("wave_harness not built (scripts/build_parsers.sh)")
    valid = [build(tag=tag, channels=channels, bits=bits)
             for tag in (1, 0xFFFE) for channels in (1, 2) for bits in (8, 16, 24, 32)]
    assert SPEC.decoded_count(valid) == len(valid)
    assert SPEC.decoded_count([INVALID["truncated data"][:40], b"not a wave file"]) == 0
