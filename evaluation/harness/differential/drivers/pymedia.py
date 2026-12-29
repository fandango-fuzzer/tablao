"""Python implementations of WAVE for the differential harness, behind the driver line
protocol (harness/differential/core.py):

    build/differential/venv/bin/python -I pymedia.py <implementation> <file>...

prints one line per file: `<index> TAB ok TAB <json>`, `<index> TAB reject TAB <message>`, or
`<index> TAB crash TAB <message>` when the library raised an exception outside its documented
error types. The value shape is that of drivers/media.h. The file is self-contained because
it runs with `-I`.
"""
from __future__ import annotations

import io
import json
import struct
import sys
import warnings


def _s32(values) -> str:
    return struct.pack(f"<{len(values)}i", *values).hex()


# WAVE -----------------------------------------------------------------------------------------


def _left_justified(raw: bytes, width: int, bits: int = 32) -> list[int]:
    """Little-endian PCM samples of `width` bytes, 8-bit ones unsigned (the WAVE rule),
    left-justified in a `bits`-bit integer."""
    if width == 1:
        return [(b - 128) << (bits - 8) for b in raw]
    shift = bits - 8 * width
    return [int.from_bytes(raw[i:i + width], "little", signed=True) << shift
            for i in range(0, len(raw) - len(raw) % width, width)]


def python_wave(data: bytes) -> dict:
    """The standard library's `wave` (integer PCM, also inside WAVE_FORMAT_EXTENSIBLE). It
    returns raw frames; their interpretation (8-bit unsigned, others signed little-endian) is
    the WAVE rule applied here."""
    import wave

    with wave.open(io.BytesIO(data), "rb") as reader:
        channels, width = reader.getnchannels(), reader.getsampwidth()
        rate, frames = reader.getframerate(), reader.getnframes()
        if frames * channels > 1 << 26:
            raise ValueError("too many samples")
        raw = reader.readframes(frames)
    if not 1 <= width <= 8:
        raise ValueError(f"sample width {width}")
    got = len(raw) // (width * channels)
    raw = raw[:got * width * channels]
    value = {"channels": channels, "rate": rate, "bits": 8 * width, "format": "pcm",
             "frames": got}
    if width <= 4:
        value["s32"] = _s32(_left_justified(raw, width))
    else:
        samples = _left_justified(raw, width, 64)
        value["s64"] = struct.pack(f"<{len(samples)}q", *samples).hex()
    return value


def scipy_wavfile(data: bytes) -> dict:
    """scipy.io.wavfile.read. scipy returns integer PCM left-justified in the smallest numpy
    type that holds it (uint8 for 8 bits and fewer, unsigned; int16, int32 or int64 above) and
    floats as stored; it does not report the header's bits per sample."""
    import numpy
    from scipy.io import wavfile

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rate, samples = wavfile.read(io.BytesIO(data), mmap=False)
    if samples.ndim == 1:
        samples = samples[:, None]
    frames, channels = samples.shape
    if frames * channels > 1 << 26:
        raise ValueError("too many samples")
    flat = samples.reshape(-1)
    value = {"channels": int(channels), "rate": int(rate), "bits": None, "frames": int(frames)}
    kind, size = flat.dtype.kind, flat.dtype.itemsize  # big-endian (RIFX) types included
    if (kind, size) == ("u", 1):
        value.update(format="pcm", s32=((flat.astype(numpy.int64) - 128) << 24)
                     .astype("<i4").tobytes().hex())
    elif (kind, size) == ("i", 2):
        value.update(format="pcm", s32=(flat.astype(numpy.int64) << 16).astype("<i4")
                     .tobytes().hex())
    elif (kind, size) == ("i", 4):
        value.update(format="pcm", s32=flat.astype("<i4").tobytes().hex())
    elif (kind, size) == ("i", 8):
        value.update(format="pcm", s64=flat.astype("<i8").tobytes().hex())
    elif kind == "f" and size in (4, 8):
        value.update(format="float", f64=flat.astype("<f8").tobytes().hex())
    else:
        raise ValueError(f"sample type {flat.dtype}")
    return value


IMPLEMENTATIONS = {
    "python-wave": (python_wave, "wave.Error EOFError ValueError"),
    "scipy-wavfile": (scipy_wavfile, "ValueError EOFError"),
}


def _expected(names: str) -> tuple[type, ...]:
    import builtins
    import importlib
    classes = []
    for name in names.split():
        module, _, attribute = name.rpartition(".")
        if not module:
            classes.append(getattr(builtins, name))
            continue
        classes.append(getattr(importlib.import_module(module), attribute))
    return tuple(classes)


def _exit_on_fatal_signals() -> None:
    """A crash inside a compiled extension must not raise a macOS crash report: libc's _exit is
    installed as the handler of the fatal signals (as in drivers/pydriver.py)."""
    import ctypes
    import signal
    libc = ctypes.CDLL(None)
    libc.signal.argtypes = [ctypes.c_int, ctypes.c_void_p]
    handler = ctypes.cast(libc._exit, ctypes.c_void_p)
    for signum in (signal.SIGSEGV, signal.SIGBUS, signal.SIGABRT, signal.SIGFPE,
                   signal.SIGILL):
        libc.signal(int(signum), handler)


def main() -> None:
    _exit_on_fatal_signals()
    name, paths = sys.argv[1], sys.argv[2:]
    function, errors = IMPLEMENTATIONS[name]
    expected = _expected(errors)
    for index, path in enumerate(paths):
        with open(path, "rb") as source:
            data = source.read()
        try:
            value = function(data)
        except expected as error:
            line = f"{index}\treject\t{type(error).__name__}: {error}"[:500]
        except Exception as error:  # outside the library's documented errors
            line = f"{index}\tcrash\tpython {type(error).__name__}: {error}"[:500]
        else:
            line = f"{index}\tok\t{json.dumps(value, allow_nan=False)}"
        sys.stdout.write(line.replace("\n", " ") + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
