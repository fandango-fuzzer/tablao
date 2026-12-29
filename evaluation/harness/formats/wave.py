"""WAVE (RIFF, uncompressed integer PCM) parsed by dr_wav: a small specification for the tests.

The oracle is independent of dr_wav: a hand-written RIFF chunk walk with exact size checks
(RIFF size, fmt size, data size, pad bytes, block align, byte rate) plus a full read through
Python's stdlib `wave` module, whose header fields and frame bytes must agree with the walk.
The subject's oracle (`SPEC.valid`, `strict_valid`) also rejects every input that breaks a
MUST-level rule `harness.strict` checks for WAVE, and WAVE_FORMAT_EXTENSIBLE data without a fact
chunk, a rule whose force harness.strict leaves uncertain and the specification keeps; `valid`
is the oracle without these rules. The labeller parses the bytes itself and
names the class (fmt layout x sample width); the subset's chunks are `fmt ` and `data`, with a
`fact` chunk between them in the extensible layout.
"""

from __future__ import annotations

import io
import struct
import wave
from dataclasses import dataclass

from harness import strict
from harness.formats.base import FormatSpec

WAVE_FORMAT_PCM = 0x0001
WAVE_FORMAT_EXTENSIBLE = 0xFFFE
# KSDATAFORMAT_SUBTYPE_PCM {00000001-0000-0010-8000-00aa00389b71}, little-endian GUID layout.
SUBTYPE_PCM = bytes.fromhex("0100000000001000800000aa00389b71")

LAYOUTS = ("pcm", "extensible")
WIDTHS = (8, 16, 24, 32)
CHANNELS = (1, 2)
SAMPLE_RATES = (8000, 11025, 16000, 22050, 44100, 48000)
SAMPLE_BLOCK = 24  # the subset's payload is 1..4 blocks of this many bytes
MAX_BLOCKS = 4
# The chunks of the subset per fmt layout.
CHUNKS = {"pcm": (b"fmt ", b"data"), "extensible": (b"fmt ", b"fact", b"data")}
# Rules harness.strict reports as uncertain that the specification keeps.
STRICT_UNCERTAIN = frozenset(("uncertain: wave: WAVE_FORMAT_EXTENSIBLE data without a fact chunk",))


@dataclass(frozen=True)
class _Wave:
    layout: str
    fmt_size: int
    channels: int
    sample_rate: int
    bits: int
    block_align: int
    chunk_ids: tuple[bytes, ...]
    data: bytes
    fact: bytes | None = None


def _parse(raw: bytes) -> _Wave | None:
    """Walk the RIFF chunks and check every size field; None if anything is inconsistent."""
    if len(raw) < 12 or raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        return None
    if struct.unpack_from("<I", raw, 4)[0] != len(raw) - 8:
        return None
    chunks: list[tuple[bytes, bytes]] = []
    offset = 12
    while offset < len(raw):
        if offset + 8 > len(raw):
            return None
        chunk_id = raw[offset:offset + 4]
        size = struct.unpack_from("<I", raw, offset + 4)[0]
        body_end = offset + 8 + size
        padded_end = body_end + (size & 1)
        if padded_end > len(raw):
            return None
        if size & 1 and raw[body_end] != 0:
            return None
        chunks.append((chunk_id, raw[offset + 8:body_end]))
        offset = padded_end
    ids = tuple(chunk_id for chunk_id, _ in chunks)
    if ids.count(b"fmt ") != 1 or ids.count(b"data") != 1:
        return None
    if ids.index(b"fmt ") > ids.index(b"data"):
        return None
    fmt = dict(chunks)[b"fmt "]
    data = dict(chunks)[b"data"]
    if len(fmt) < 16:
        return None
    tag, channels, rate, byte_rate, block_align, bits = struct.unpack_from("<HHIIHH", fmt)
    if tag == WAVE_FORMAT_PCM:
        # PCMWAVEFORMAT, or WAVEFORMATEX with an empty extension (cbSize 0).
        if fmt[16:] not in (b"", b"\x00\x00"):
            return None
        layout = "pcm"
    elif tag == WAVE_FORMAT_EXTENSIBLE:
        if len(fmt) != 40:
            return None
        cb_size, valid_bits, _mask = struct.unpack_from("<HHI", fmt, 16)
        if cb_size != 22 or valid_bits != bits or fmt[24:40] != SUBTYPE_PCM:
            return None
        layout = "extensible"
    else:
        return None
    if channels < 1 or rate < 1 or bits < 8 or bits > 32 or bits % 8:
        return None
    if block_align != channels * bits // 8 or byte_rate != rate * block_align:
        return None
    if not data or len(data) % block_align:
        return None
    return _Wave(layout, len(fmt), channels, rate, bits, block_align, ids, data,
                 dict(chunks).get(b"fact"))


def class_of(raw: bytes) -> str | None:
    """`<layout>/<bits>bit` for a WAVE inside the bounded subset, else None."""
    parsed = _parse(raw)
    if parsed is None:
        return None
    if parsed.chunk_ids != CHUNKS[parsed.layout]:
        return None
    if parsed.fact is not None and parsed.fact != struct.pack("<I", len(parsed.data)
                                                              // parsed.block_align):
        return None
    if parsed.fmt_size != {"pcm": 16, "extensible": 40}[parsed.layout]:
        return None
    if parsed.bits not in WIDTHS or parsed.channels not in CHANNELS:
        return None
    if parsed.sample_rate not in SAMPLE_RATES:
        return None
    blocks, remainder = divmod(len(parsed.data), SAMPLE_BLOCK)
    if remainder or not 1 <= blocks <= MAX_BLOCKS:
        return None
    return f"{parsed.layout}/{parsed.bits}bit"


def strictly_valid(raw: bytes) -> bool:
    """No MUST-level rule of `harness.strict` broken, nor an uncertain one the specification
    keeps."""
    return not any(message in STRICT_UNCERTAIN
                   or not message.startswith(("uncertain:", "unchecked:", "should:"))
                   for message in strict.violations("wave", raw))


def valid(raw: bytes) -> bool:
    """RIFF size checks above, then a full stdlib `wave` read that must agree with them."""
    parsed = _parse(raw)
    if parsed is None:
        return False
    frames = len(parsed.data) // parsed.block_align
    try:
        with wave.open(io.BytesIO(raw), "rb") as reader:
            if (
                reader.getnchannels() != parsed.channels
                or reader.getsampwidth() * 8 != parsed.bits
                or reader.getframerate() != parsed.sample_rate
                or reader.getnframes() != frames
                or reader.getcomptype() != "NONE"
            ):
                return False
            if reader.readframes(frames) != parsed.data:
                return False
            return reader.readframes(1) == b""
    except Exception:
        return False


def strict_valid(raw: bytes) -> bool:
    """The subject's oracle: `valid` and the strict rules."""
    return valid(raw) and strictly_valid(raw)


SPEC = FormatSpec(
    name="wave",
    fan="specs/wave.fan",
    harness_dir="wave",
    coverage_source="dr_wav.h",
    classes=tuple(f"{layout}/{bits}bit" for layout in LAYOUTS for bits in WIDTHS),
    valid=strict_valid,
    class_of=class_of,
    extension="wav",
    parser="dr_wav 0.14.5 (dr_libs fa931f3285ced10ace628f7f1ac951e1951e7ea6)",
    oracle="RIFF chunk walk with exact size/align/rate checks + stdlib wave full read + "
           "harness.strict",
)
