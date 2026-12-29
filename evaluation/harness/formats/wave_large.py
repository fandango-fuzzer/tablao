"""WAVE with integer PCM, IEEE float, A-law and mu-law samples, three fmt layouts, one to eight
channels and the fact, LIST and cue chunks (60 classes).

`specs/wave_large.fan` describes RIFF/WAVE files whose chunks come in the order
`fmt `, an optional `fact`, an optional `LIST` of type `INFO`, an optional `cue `, and `data`:

- sample encodings: integer PCM of 8, 16, 24 and 32 bits, IEEE float of 32 and 64 bits, and
  8-bit A-law and mu-law;
- fmt layouts: WAVEFORMAT (16 bytes, PCM only: every other format has cbSize), WAVEFORMATEX
  with an empty extension (18 bytes, cbSize 0) and WAVEFORMATEXTENSIBLE (40 bytes, cbSize 22),
  whose SubFormat GUID names the encoding;
  the extension's valid bits per sample lie between 1 and the sample width for PCM and equal
  it otherwise, and its channel mask is 0 (no speaker assignment) or the usual layout for the
  channel count (mono front centre, stereo, 3.0, quad, 5.0, 5.1, 6.1, 7.1);
- 1 to 8 channels, sample rates from 1 to 384,000 Hz (dr_wav's maximum), block align and
  byte rate derived from them;
- 1 to 96 whole frames of sample data, at most 1,024 bytes, followed by the RIFF pad byte when
  the data length is odd; any sample bytes are valid samples in every encoding;
- `fact` holds the frame count; every format but plain PCM (format tag 1, a 16- or 18-byte fmt)
  has it, as the 1994 Multimedia Data Standards Update requires for non-PCM data and asks for
  WAVE_FORMAT_EXTENSIBLE; `LIST`/`INFO` holds 1 to 4 text items under the 23 info IDs of the
  RIFF specification, each 0 to 24 printable characters, NUL-terminated and padded to an even
  length, the creation date (ICRD) in the specification's year-month-day form (1553-05-03);
  `cue ` holds 1 to 4 cue points with distinct IDs, each at a frame of the data (position equal
  to sample offset, chunk ID `data`, chunk and block start 0), in A-law and mu-law data, which
  the RIFF specification counts as compressed, at the first frame.

What the real format has and the language leaves out: compressed encodings (MS ADPCM, IMA
ADPCM), which dr_wav decodes but whose block headers the oracle would need its own decoder to
check; 16-bit float and PCM wider than 32 bits; chunks after the data chunk (dr_wav stops its
walk at the data chunk when it does not read metadata) and other chunk types (bext, smpl, inst,
acid, LIST adtl, JUNK); the RIFX, RF64, Wave64 and AIFF containers. The data chunk holds at
most 1,024 bytes, below the 4,096-byte block in which dr_wav converts samples, so each
conversion runs one block. The bounds of 96 frames and 1,024 bytes make the language a superset
of the base WAVE specification's (`specs/wave.fan`, up to 96 one-byte frames).

Classes: sample format x fmt layout x channel group, labelled `<sample>/<layout>/<channels>`;
of the 8 x 3 x 3 = 72 combinations the 12 of a format other than PCM in a 16-byte fmt, which
has no cbSize, are empty, so 60 classes remain:
    sample   pcm8, pcm16, pcm24, pcm32, float32, float64, alaw, mulaw (the encoding is the
             format tag, or the SubFormat of an extensible fmt; the width is wBitsPerSample)
    layout   waveformat (16-byte fmt), waveformatex (18), extensible (40)
    channels mono (1), stereo (2), multichannel (3 to 8)
The sample format selects dr_wav's converters (u8, s16, s24, s32, f32, f64, A-law and mu-law
to s16, f32 and s32); the layout selects its fmt parsing (cbSize, the extension and the
sub-format translation).

The oracle is independent of dr_wav and of the specification: a RIFF chunk walk with exact
size and pad checks, every field rule above, and, for PCM, a full read through Python's stdlib
`wave` module whose header fields and frame bytes must agree with the walk (the stdlib reads
PCM only; for float, A-law and mu-law the field and size checks are the whole check). It shares
the base WAVE parser (dr_wav) and coverage scope. The oracle also rejects every input that
breaks a MUST-level rule `harness.strict` checks for WAVE, or one of the rules whose force it
leaves uncertain and the language keeps (the fact chunk of WAVE_FORMAT_EXTENSIBLE, the ICRD
date form, cue points in companded data).
"""

from __future__ import annotations

import io
import re
import struct
import wave
from dataclasses import dataclass

from harness import strict
from harness.formats.base import FormatSpec
from harness.formats.wave import SUBTYPE_PCM

PCM, IEEE_FLOAT, ALAW, MULAW, EXTENSIBLE = 0x0001, 0x0003, 0x0006, 0x0007, 0xFFFE
# Sample widths per encoding.
WIDTHS = {PCM: (8, 16, 24, 32), IEEE_FLOAT: (32, 64), ALAW: (8,), MULAW: (8,)}
NAMES = {PCM: "pcm", IEEE_FLOAT: "float", ALAW: "alaw", MULAW: "mulaw"}
SAMPLES = ("pcm8", "pcm16", "pcm24", "pcm32", "float32", "float64", "alaw", "mulaw")
LAYOUTS = {16: "waveformat", 18: "waveformatex", 40: "extensible"}
GROUPS = ("mono", "stereo", "multichannel")
# KSDATAFORMAT_SUBTYPE_* GUIDs share every byte after the first two (the format tag).
GUID_TAIL = SUBTYPE_PCM[2:]
# Speaker masks (dwChannelMask) of the usual layout for each channel count.
SPEAKERS = {1: 0x4, 2: 0x3, 3: 0x7, 4: 0x33, 5: 0x37, 6: 0x3F, 7: 0x13F, 8: 0x63F}
MAX_RATE = 384000
MAX_FRAMES = 96
MAX_DATA = 1024
INFO_IDS = frozenset(
    b"IARL IART ICMS ICMT ICOP ICRD ICRP IDIM IDPI IENG IGNR IKEY ILGT IMED INAM IPLT IPRD "
    b"ISBJ ISFT ISHP ISRC ISRF ITCH".split()
)
MAX_INFO_ITEMS = 4
MAX_INFO_TEXT = 24
MAX_CUE_POINTS = 4
_ORDER = re.compile(r"fmt (fact)?(LIST)?(cue )?data")
_DATE = re.compile(rb"[0-9]{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])")
# Rules harness.strict reports as uncertain that the language keeps.
STRICT_UNCERTAIN = frozenset((
    "uncertain: wave: WAVE_FORMAT_EXTENSIBLE data without a fact chunk",
    "uncertain: wave: ICRD not a year-month-day date",
    "uncertain: wave: cue point in compressed data with dwBlockStart 0",
))


@dataclass(frozen=True)
class _Wave:
    encoding: int
    bits: int
    layout: str
    channels: int
    sample_rate: int
    block_align: int
    data: bytes


def _chunks(raw: bytes) -> list[tuple[bytes, bytes]] | None:
    """The (id, body) chunks of a RIFF/WAVE file with exact sizes and zero pad bytes."""
    if len(raw) < 12 or raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        return None
    if struct.unpack_from("<I", raw, 4)[0] != len(raw) - 8:
        return None
    chunks, offset = [], 12
    while offset < len(raw):
        if offset + 8 > len(raw):
            return None
        size = struct.unpack_from("<I", raw, offset + 4)[0]
        end = offset + 8 + size
        if end + (size & 1) > len(raw) or (size & 1 and raw[end] != 0):
            return None
        chunks.append((raw[offset:offset + 4], raw[offset + 8:end]))
        offset = end + (size & 1)
    return chunks


def _fmt(body: bytes) -> tuple[int, int, str, int, int, int] | None:
    """(encoding, bits, layout, channels, rate, block align) of a fmt chunk in the language."""
    if len(body) not in LAYOUTS:
        return None
    tag, channels, rate, byte_rate, block_align, bits = struct.unpack_from("<HHIIHH", body)
    if len(body) == 40:
        cb_size, valid_bits, mask = struct.unpack_from("<HHI", body, 16)
        encoding = int.from_bytes(body[24:26], "little")
        if tag != EXTENSIBLE or cb_size != 22 or body[26:] != GUID_TAIL:
            return None
        if mask not in (0, SPEAKERS.get(channels)):
            return None
        if not (1 <= valid_bits <= bits if encoding == PCM else valid_bits == bits):
            return None
    else:
        encoding = tag
        if len(body) == 18 and body[16:] != b"\x00\x00":
            return None
        if len(body) == 16 and encoding != PCM:
            return None
    if bits not in WIDTHS.get(encoding, ()):
        return None
    if not (1 <= channels <= 8 and 1 <= rate <= MAX_RATE):
        return None
    if block_align != channels * bits // 8 or byte_rate != rate * block_align:
        return None
    return encoding, bits, LAYOUTS[len(body)], channels, rate, block_align


def _info(body: bytes) -> bool:
    """A LIST chunk of type INFO with 1 to 4 NUL-terminated printable text items."""
    if body[:4] != b"INFO":
        return False
    items, offset = 0, 4
    while offset < len(body):
        if offset + 8 > len(body):
            return False
        item_id = body[offset:offset + 4]
        size = struct.unpack_from("<I", body, offset + 4)[0]
        end = offset + 8 + size
        if item_id not in INFO_IDS or not 1 <= size <= MAX_INFO_TEXT + 1:
            return False
        text = body[offset + 8:end]
        if end + (size & 1) > len(body) or text[-1:] != b"\x00":
            return False
        if any(not 0x20 <= byte <= 0x7E for byte in text[:-1]):
            return False
        if item_id == b"ICRD" and not _DATE.fullmatch(text[:-1]):
            return False
        if size & 1 and body[end] != 0:
            return False
        offset = end + (size & 1)
        items += 1
    return 1 <= items <= MAX_INFO_ITEMS


def _cue(body: bytes, frames: int, encoding: int) -> bool:
    """1 to 4 cue points with distinct IDs, each at a frame of the data chunk (the first one in
    A-law and mu-law data)."""
    if len(body) < 4:
        return False
    count = struct.unpack_from("<I", body)[0]
    if not 1 <= count <= MAX_CUE_POINTS or len(body) != 4 + 24 * count:
        return False
    ids = set()
    for index in range(count):
        cue_id, position, chunk, chunk_start, block_start, offset = struct.unpack_from(
            "<II4sIII", body, 4 + 24 * index)
        if chunk != b"data" or chunk_start or block_start or position != offset:
            return False
        if offset >= (1 if encoding in (ALAW, MULAW) else frames) or cue_id in ids:
            return False
        ids.add(cue_id)
    return True


def _parse(raw: bytes) -> _Wave | None:
    """The fmt fields and sample data of an input in the specification's language, else None."""
    chunks = _chunks(raw)
    if chunks is None:
        return None
    ids = "".join(chunk_id.decode("latin-1") for chunk_id, _ in chunks)
    if len(chunks) > 5 or not _ORDER.fullmatch(ids):
        return None
    bodies = dict(chunks)
    fmt = _fmt(bodies[b"fmt "])
    if fmt is None:
        return None
    encoding, bits, layout, channels, rate, block_align = fmt
    data = bodies[b"data"]
    frames, partial = divmod(len(data), block_align)
    if partial or not 1 <= frames <= MAX_FRAMES or len(data) > MAX_DATA:
        return None
    fact = bodies.get(b"fact")
    if fact is not None and fact != struct.pack("<I", frames):
        return None
    if fact is None and (encoding != PCM or layout == "extensible"):
        return None
    if b"LIST" in bodies and not _info(bodies[b"LIST"]):
        return None
    if b"cue " in bodies and not _cue(bodies[b"cue "], frames, encoding):
        return None
    return _Wave(encoding, bits, layout, channels, rate, block_align, data)


def _stdlib_reads(raw: bytes, parsed: _Wave) -> bool:
    """Whether the stdlib `wave` reader agrees with the walk and returns every frame."""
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
            return reader.readframes(frames) == parsed.data and reader.readframes(1) == b""
    except Exception:
        return False


def strictly_valid(raw: bytes) -> bool:
    """No MUST-level rule of `harness.strict` broken, nor an uncertain one the language keeps."""
    return not any(message in STRICT_UNCERTAIN
                   or not message.startswith(("uncertain:", "unchecked:", "should:"))
                   for message in strict.violations("wave", raw))


def valid(raw: bytes) -> bool:
    """An input in the specification's language; PCM must also read through stdlib `wave`, and
    every input must be strictly valid."""
    parsed = _parse(raw)
    if parsed is None:
        return False
    return (parsed.encoding != PCM or _stdlib_reads(raw, parsed)) and strictly_valid(raw)


def _label(encoding: int, bits: int, layout: str, channels: int) -> str:
    sample = NAMES[encoding] + (str(bits) if encoding in (PCM, IEEE_FLOAT) else "")
    group = GROUPS[min(channels, 3) - 1]
    return f"{sample}/{layout}/{group}"


def class_of(raw: bytes) -> str | None:
    """`<sample format>/<fmt layout>/<channel group>` of a valid input, else None."""
    if not valid(raw):
        return None
    parsed = _parse(raw)
    return _label(parsed.encoding, parsed.bits, parsed.layout, parsed.channels)


CLASSES = tuple(f"{sample}/{layout}/{group}" for sample in SAMPLES
                for layout in LAYOUTS.values() for group in GROUPS
                if sample.startswith("pcm") or layout != "waveformat")

SPEC = FormatSpec(
    name="wave_large",
    fan="specs/wave_large.fan",
    harness_dir="wave",
    coverage_source="dr_wav.h",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="wav",
    parser="dr_wav 0.14.5 (dr_libs fa931f3285ced10ace628f7f1ac951e1951e7ea6)",
    oracle="RIFF chunk walk with every field and size rule of the language + stdlib wave full "
           "read for PCM",
    binary="wave",
)
