"""WAVE: the adapters, the normalized value and how values are compared.

The value of a WAVE file is its format fields and its samples: the channel count, the sample
rate, the bits per sample, the sample format (`pcm` for integer PCM, `float` for IEEE floating
point, `alaw`, `mulaw`, `ima-adpcm`, `ms-adpcm`, `gsm610`), the number of frames delivered,
and the samples in file order, interleaved. Drivers report integer samples as int32 (or int64)
left-justified, so a 16-bit sample s is s << 16 and an 8-bit sample u is (u - 128) << 24;
floating-point samples as doubles (drivers/media.h). Every integer PCM sample of up to 32 bits
is exact in both forms, so the comparison is exact.

Choices that the normalization makes explicit:

- 8-bit PCM is unsigned in WAVE; every other width is signed. Where a library returns the
  stored byte (scipy, go-audio/wav, Python's `wave` and Java's PCM_UNSIGNED, which return raw
  frames or unsigned values by documented design) the driver removes the offset of 128 as the
  library documents; dr_wav, libsndfile, hound, symphonia and FFmpeg remove it themselves.
- 24-bit samples are three bytes, little-endian, sign-extended; samples narrower than their
  container (WAVE_FORMAT_EXTENSIBLE with fewer valid bits, or 12-bit PCM in 16-bit
  containers) are compared at the container's width, left-justified, which is how they are
  stored.
- Bits per sample: libraries report the container size (dr_wav, Python's `wave`, FFmpeg, Java),
  the valid bits of WAVE_FORMAT_EXTENSIBLE (hound), or the size of their sample type
  (libsndfile's subtype); scipy reports none. Two reports agree when they are equal or when
  both are among the file's container bits, valid bits and block-align width. They are
  compared for PCM and float data only: for A-law, mu-law and ADPCM, libraries report the
  stored, the decoded or a codec-specific width.
- Samples are compared through their SHA-256; the first 32 are kept to show.

In the bounded language of harness/formats/wave.py (PCM and WAVE_FORMAT_EXTENSIBLE, 8, 16, 24
and 32 bits, one or two channels, `fmt ` then `data`, valid bits equal to the container
size) these choices fix one value per file. scripts/defects.py runs the adapters on the suites
of harness/formats/wave_large.py, whose language contains that of specs/wave.fan and adds,
among others, IEEE float, A-law and mu-law samples, up to eight channels, fewer valid bits
than the container, and the fact, LIST and cue chunks.
"""
from __future__ import annotations

import hashlib
import json
import struct
import subprocess
from pathlib import Path

from harness.differential import media
from harness.differential.core import OK, Comparator, Implementation, Outcome

HEAD = 32


def normalize_wave(value: dict) -> dict:
    channels = int(value["channels"])
    frames = int(value["frames"])
    if "s32" in value or "s64" in value:
        if "s32" in value:
            data = bytes.fromhex(value["s32"])
            samples = [v << 32 for v in struct.unpack(f"<{len(data) // 4}i", data)]
        else:
            data = bytes.fromhex(value["s64"])
            samples = list(struct.unpack(f"<{len(data) // 8}q", data))
        canonical = struct.pack(f"<{len(samples)}q", *samples)
        head: list = [v >> 32 if v & 0xFFFFFFFF == 0 else f"{v}/2^32" for v in samples[:HEAD]]
        kind = "int"
    else:
        canonical = bytes.fromhex(value["f64"])
        samples = struct.unpack(f"<{len(canonical) // 8}d", canonical)
        head = [float(v).hex() for v in samples[:HEAD]]
        kind = "float"
    if len(samples) != frames * channels:
        raise ValueError("sample count is not frames times channels")
    rate = value["rate"]
    return {"channels": channels, "rate": int(rate) if float(rate) == int(rate) else rate,
            "bits": value.get("bits"), "format": value["format"], "frames": frames,
            "samples": hashlib.sha256(kind.encode() + canonical).hexdigest(), "head": head}


def header_bits(raw: bytes) -> set[int]:
    """The widths a file's fmt chunk declares: wBitsPerSample, the valid bits of
    WAVE_FORMAT_EXTENSIBLE, and 8 * nBlockAlign / nChannels. Empty when no fmt chunk is
    found in a RIFF, RIFX or RF64 file."""
    if len(raw) < 12 or raw[:4] not in (b"RIFF", b"RIFX", b"RF64") or raw[8:12] != b"WAVE":
        return set()
    order = ">" if raw[:4] == b"RIFX" else "<"
    position = 12
    while position + 8 <= len(raw):
        chunk, size = raw[position:position + 4], struct.unpack(order + "I", raw[position + 4:position + 8])[0]
        body = raw[position + 8:position + 8 + size]
        if chunk == b"fmt " and len(body) >= 16:
            tag, channels, _, _, align, bits = struct.unpack(order + "HHIIHH", body[:16])
            widths = {bits}
            if channels:
                widths.add(8 * align // channels)
            if tag == 0xFFFE and len(body) >= 20:
                widths.add(struct.unpack(order + "H", body[18:20])[0])
            return widths - {0}
        position += 8 + size + (size & 1)
    return set()


def _bits_agree(a, b, raw: bytes) -> bool:
    if a is None or b is None or a == b:
        return True
    widths = header_bits(raw)
    return a in widths and b in widths


FIELDS = ("format", "channels", "rate", "frames", "samples")


def _bits_compared(a: dict, b: dict, raw: bytes) -> bool:
    """Bits per sample are compared for PCM and float data only: for companded and ADPCM data
    libraries report the stored, the decoded or a codec-specific width."""
    if a["format"] not in ("pcm", "float"):
        return True
    return _bits_agree(a["bits"], b["bits"], raw)


def agree(a: dict, b: dict, raw: bytes) -> bool:
    return all(a[f] == b[f] for f in FIELDS) and _bits_compared(a, b, raw)


def explain(reference: dict, other: dict, raw: bytes) -> str:
    for field in FIELDS[:4]:
        if reference[field] != other[field]:
            return field
    if not _bits_compared(reference, other, raw):
        return "bits"
    return "samples"


def comparator() -> Comparator:
    return Comparator(agree, explain)


# FFmpeg ---------------------------------------------------------------------------------------

_FFMPEG_FORMATS = {"pcm_alaw": "alaw", "pcm_mulaw": "mulaw", "adpcm_ima_wav": "ima-adpcm",
                   "adpcm_ms": "ms-adpcm", "gsm_ms": "gsm610"}


def _ffmpeg_argv(path: Path, workdir: Path) -> list[str]:
    """ffprobe for the stream's fields, then FFmpeg's WAV demuxer and decoder with the samples
    written as doubles: every integer sample of up to 32 bits and every float is exact as a
    double, so no conversion loses anything."""
    return ["sh", "-c", 'ffprobe -v error -f wav -of json -show_streams -select_streams a:0 '
            '"$1" && ffmpeg -nostdin -v error -f wav -i "$1" -map 0:a:0 -f f64le '
            '-c:a pcm_f64le -y "$2"', "ffmpeg", str(path), str(workdir / "samples.f64")]


def _ffmpeg(completed: subprocess.CompletedProcess, path: Path, workdir: Path) -> Outcome:
    if completed.returncode != 0:
        message = completed.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ValueError(message[-1] if message else f"exit {completed.returncode}")
    streams = json.loads(completed.stdout.decode("utf-8", "replace")).get("streams", [])
    if not streams:
        raise ValueError("no audio stream")
    stream = streams[0]
    codec = stream.get("codec_name", "")
    channels = int(stream["channels"])
    data = (workdir / "samples.f64").read_bytes()
    values = struct.unpack(f"<{len(data) // 8}d", data)
    frames = len(values) // channels
    if codec.startswith("pcm_f"):
        name, payload = "float", {"f64": data[:frames * channels * 8].hex()}
    else:
        name = "pcm" if codec.startswith(("pcm_s", "pcm_u")) else _FFMPEG_FORMATS.get(codec, "other")
        samples = []
        for v in values[:frames * channels]:
            scaled = v * 2147483648.0
            if scaled != int(scaled) or not -2 ** 31 <= scaled < 2 ** 31:
                raise ValueError(f"sample {v!r} is not an int32 sample")
            samples.append(int(scaled))
        payload = {"s32": struct.pack(f"<{len(samples)}i", *samples).hex()}
    return Outcome(OK, {"channels": channels, "rate": int(stream["sample_rate"]),
                        "bits": int(stream.get("bits_per_sample") or 0) or None,
                        "format": name, "frames": frames, **payload})


# The implementations --------------------------------------------------------------------------

WAVE = normalize_wave


def implementations() -> list[Implementation]:
    return [
        media.c("dr_wav", "0.14.5", "wave_drwav", WAVE),
        media.c("libsndfile", "1.2.2", "wave_sndfile", WAVE),
        media.py("python-wave", "Python 3.14.7", "python-wave", WAVE),
        media.py("scipy", "scipy 1.18.1", "scipy-wavfile", WAVE),
        media.go("go-audio/wav", "1.1.0", "go-audio/wav", WAVE),
        media.rust("rust-hound", "3.5.1", "hound", WAVE),
        media.rust("rust-symphonia", "0.6.1", "symphonia", WAVE),
        media.java("java-sound", media.JDK, "wave", WAVE),
        media.tool("ffmpeg", media.FFMPEG, "ffmpeg", _ffmpeg_argv, _ffmpeg, WAVE),
    ]
