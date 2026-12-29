#!/usr/bin/env python3
"""Hand-built WAVE files for checking the differential adapters.

Every file is written byte by byte here, from explicit parameters, one or a few per feature of
the bounded language of harness/formats/wave.py: no generator is involved. The files inside
the bounded language are checked against its oracle and labeller when they are written; a few
files outside it (named `outside-...`) check the adapters on features the public test files
also cover.

    .venv/bin/python -m harness.differential.handmade build/differential/corpus/handmade

writes <dir>/wave/*.wav.
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# WAVE -----------------------------------------------------------------------------------------

SUBTYPE_PCM = bytes.fromhex("0100000000001000800000aa00389b71")
SUBTYPE_FLOAT = bytes.fromhex("0300000000001000800000aa00389b71")


def wave(samples: list[int], *, bits: int, channels: int, rate: int, extensible: bool = False,
         mask: int | None = None, valid: int | None = None, tag: int = 1,
         fmt_extra: bytes = b"", chunks_before: bytes = b"", chunks_after: bytes = b"",
         data: bytes | None = None, subtype: bytes = SUBTYPE_PCM,
         declared_data: int | None = None, riff_size: int | None = None) -> bytes:
    """A RIFF WAVE file; `samples` are signed integers at `bits` (8-bit ones are stored with
    the offset of 128, as WAVE requires). An extensible file has a fact chunk with its frame
    count after the fmt chunk, as the 1994 Multimedia Data Standards Update asks."""
    width = (bits + 7) // 8
    if data is None:
        body = bytearray()
        for sample in samples:
            if bits == 8:
                body.append(sample + 128)
            else:
                body += (sample & ((1 << (8 * width)) - 1)).to_bytes(width, "little")
        data = bytes(body)
    align = channels * width
    if extensible:
        if mask is None:
            mask = 4 if channels == 1 else 3
        fmt = struct.pack("<HHIIHH", 0xFFFE, channels, rate, rate * align, align, 8 * width)
        fmt += struct.pack("<HHI", 22, valid if valid is not None else bits, mask) + subtype
    else:
        fmt = struct.pack("<HHIIHH", tag, channels, rate, rate * align, align, bits) + fmt_extra
    size = len(data) if declared_data is None else declared_data
    pad = b"\0" if len(data) % 2 else b""
    fact = b"fact" + struct.pack("<II", 4, len(data) // align) if extensible and align else b""
    body = (b"WAVE" + chunks_before + b"fmt " + struct.pack("<I", len(fmt)) + fmt + fact
            + b"data" + struct.pack("<I", size) + data + pad + chunks_after)
    return b"RIFF" + struct.pack("<I", len(body) if riff_size is None else riff_size) + body


def _extremes(bits: int) -> list[int]:
    top = (1 << (bits - 1)) - 1
    return [0, top, -top - 1, -1, 1, top // 2, -(top // 2), 1 << (bits - 2)]


def _ramp(bits: int, count: int) -> list[int]:
    top = 1 << (bits - 1)
    step = max(1, (2 * top) // max(1, count))
    return [(-top + i * step) % (2 * top) - top for i in range(count)]


def wave_files() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    rates = (8000, 11025, 16000, 22050, 44100, 48000)
    for extensible in (False, True):
        layout = "extensible" if extensible else "pcm"
        for bits in (8, 16, 24, 32):
            width = bits // 8
            for channels in (1, 2):
                for blocks in (1, 4):
                    count = blocks * 24 // width
                    rate = rates[(bits // 8 + channels + blocks) % len(rates)]
                    extremes = (_extremes(bits) * count)[:count]
                    files[f"{layout}-{bits}bit-{channels}ch-{blocks}blocks-extremes"] = wave(
                        extremes, bits=bits, channels=channels, rate=rate, extensible=extensible)
                    files[f"{layout}-{bits}bit-{channels}ch-{blocks}blocks-ramp"] = wave(
                        _ramp(bits, count), bits=bits, channels=channels, rate=rate,
                        extensible=extensible)
            files[f"{layout}-{bits}bit-zeros"] = wave([0] * (48 // width), bits=bits,
                                                      channels=2, rate=44100,
                                                      extensible=extensible)
    for rate in rates:
        files[f"pcm-16bit-rate{rate}"] = wave(_ramp(16, 12), bits=16, channels=1, rate=rate)
        files[f"extensible-24bit-rate{rate}"] = wave(_ramp(24, 16), bits=24, channels=2,
                                                     rate=rate, extensible=True)
    for mask in (0, 1, 2, 3, 4, 0x3F, 0x80000000, 0xFFFFFFFF):
        for channels in (1, 2):
            files[f"extensible-16bit-{channels}ch-mask{mask:x}"] = wave(
                _ramp(16, 24), bits=16, channels=channels, rate=48000, extensible=True,
                mask=mask)
    files["extensible-8bit-2ch-mask0"] = wave(_extremes(8) * 6, bits=8, channels=2, rate=8000,
                                              extensible=True, mask=0)
    files["extensible-32bit-1ch-mask-ffffffff"] = wave(_extremes(32) * 3, bits=32, channels=1,
                                                       rate=22050, extensible=True,
                                                       mask=0xFFFFFFFF)
    # Outside the bounded language: chunks, header variants, valid bits, floats, odd sizes.
    files["outside-pcm-fmt18-cbsize0"] = wave(_ramp(16, 12), bits=16, channels=1, rate=8000,
                                               fmt_extra=b"\0\0")
    files["outside-list-chunk-before-data"] = wave(
        _ramp(16, 12), bits=16, channels=1, rate=8000,
        chunks_before=b"LIST" + struct.pack("<I", 4) + b"INFO")
    files["outside-junk-after-data"] = wave(_ramp(16, 12), bits=16, channels=1, rate=8000,
                                            chunks_after=b"junk" + struct.pack("<I", 3) + b"abc\0")
    files["outside-odd-data-8bit"] = wave([1, 2, 3], bits=8, channels=1, rate=8000)
    files["outside-24bit-in-32bit-valid24"] = wave(
        [v << 8 for v in _extremes(24)], bits=32, channels=1, rate=48000, extensible=True,
        valid=24)
    files["outside-20bit-in-24bit-valid20"] = wave(
        [v << 4 for v in _extremes(20)], bits=24, channels=2, rate=48000, extensible=True,
        valid=20)
    files["outside-12bit-pcm"] = wave([v << 4 for v in _extremes(12)], bits=12, channels=1,
                                      rate=8000)
    floats = struct.pack("<8f", 0.0, 0.5, -0.5, 1.0, -1.0, 0.25, 1e-7, -0.75)
    files["outside-float32"] = wave([], bits=32, channels=1, rate=44100, tag=3, data=floats)
    files["outside-float32-extensible"] = wave([], bits=32, channels=2, rate=44100,
                                               extensible=True, subtype=SUBTYPE_FLOAT,
                                               data=floats)
    files["outside-float64"] = wave([], bits=64, channels=1, rate=44100, tag=3,
                                    data=struct.pack("<4d", 0.0, 0.125, -1.0, 1.0 / 3))
    files["outside-data-size-beyond-file"] = wave(_ramp(16, 12), bits=16, channels=1,
                                                  rate=8000, declared_data=48)
    files["outside-riff-size-zero"] = wave(_ramp(16, 12), bits=16, channels=1, rate=8000,
                                           riff_size=0)
    files["outside-3ch-24bit"] = wave(_ramp(24, 24), bits=24, channels=3, rate=8000)
    return files


# Writing and checking -------------------------------------------------------------------------


def check(files: dict[str, bytes], fmt: str) -> None:
    """Every file not named `outside-...` must lie in the bounded language and be valid."""
    sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
    from harness import formats
    spec = formats.load(fmt)
    for name, raw in files.items():
        inside = not name.startswith("outside-")
        class_ = spec.class_of(raw)
        if inside and (class_ is None or not spec.valid(raw)):
            raise SystemExit(f"{fmt}/{name}: not a valid input of the bounded language "
                             f"(class {class_})")
        if not inside and class_ is not None and spec.valid(raw):
            raise SystemExit(f"{fmt}/{name}: named outside but lies in class {class_}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    for fmt, files, extension in (("wave", wave_files(), "wav"),):
        check(files, fmt)
        target = args.directory / fmt
        target.mkdir(parents=True, exist_ok=True)
        for name, raw in files.items():
            (target / f"{name}.{extension}").write_bytes(raw)
        inside = sum(not name.startswith("outside-") for name in files)
        print(f"{fmt}: {len(files)} files ({inside} in the bounded language) -> {target}")


if __name__ == "__main__":
    main()
