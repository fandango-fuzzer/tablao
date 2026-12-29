"""Python implementations of the differential harness, behind the driver line protocol.

    build/differential/venv/bin/python -I pydriver.py <implementation> <file>...

prints one line per file: `<index> TAB ok TAB <json>`, `<index> TAB reject TAB <message>`, or
`<index> TAB crash TAB <message>` when the library raised an exception outside its documented
error types (an IndexError from a parser, say). The JSON shapes are those of the C drivers
(drivers/common.h, tree.h, tar_libarchive.c). The file is self-contained because it
runs with `-I`.
"""
from __future__ import annotations

import io
import json
import struct
import sys
from collections.abc import Mapping


def image(width, height, channels, bits, samples: bytes) -> dict:
    return {"w": width, "h": height, "c": channels, "bits": bits, "data": samples.hex()}


# Images --------------------------------------------------------------------------------------


def pillow(data: bytes, fmt: str):
    from PIL import Image

    formats = {"png": ["PNG"], "bmp": ["BMP", "DIB"], "tga": ["TGA"]}[fmt]
    picture = Image.open(io.BytesIO(data), formats=formats)
    picture.load()
    width, height = picture.size
    if picture.mode in ("I;16", "I;16B", "I;16L", "I"):
        values = list(picture.get_flattened_data())
        if picture.mode == "I" and any(v < 0 or v > 65535 for v in values):
            raise ValueError("32-bit grey samples")
        key = picture.info.get("transparency")
        if isinstance(key, int):  # a tRNS grey key: Pillow keeps it beside the samples
            return image(width, height, 2, 16, b"".join(
                struct.pack(">HH", v, 0 if v == key else 65535) for v in values))
        return image(width, height, 1, 16, b"".join(struct.pack(">H", v) for v in values))
    rgba = picture.convert("RGBA")
    return image(width, height, 4, 8, rgba.tobytes())


def pypng(data: bytes, fmt: str):
    import png

    def stored():
        """A reader of the stored samples. With an sBIT chunk, asRGBA shifts them down to the
        sBIT depth and asRGBA8 widens them again, a reading of sBIT, which is informational."""
        reader = png.Reader(bytes=data)
        reader.preamble()
        reader.sbit = None
        return reader

    # The image is decoded once through pypng's own sBIT path, so that its errors there are
    # pypng's outcome, and its value is then read again without sBIT.
    reader = png.Reader(bytes=data)
    width, height, rows, info = reader.asRGBA()
    rows = [list(row) for row in rows]
    if reader.sbit:
        width, height, rows, info = stored().asRGBA()
        rows = [list(row) for row in rows]
    bits = info["bitdepth"]
    if bits not in (8, 16):
        width, height, rows, info = stored().asRGBA8()
        rows, bits = [list(row) for row in rows], 8
    samples = [value for row in rows for value in row]
    if bits == 16:
        return image(width, height, 4, 16, struct.pack(f">{len(samples)}H", *samples))
    return image(width, height, 4, 8, bytes(samples))


def opencv(data: bytes, fmt: str):
    import cv2
    import numpy

    picture = cv2.imdecode(numpy.frombuffer(data, numpy.uint8), cv2.IMREAD_UNCHANGED)
    if picture is None:
        raise ValueError("cv2.imdecode returned None")
    if picture.ndim == 2:
        picture = picture[:, :, None]
    height, width, channels = picture.shape
    if channels == 3:
        picture = picture[:, :, ::-1]
    elif channels == 4:
        picture = picture[:, :, [2, 1, 0, 3]]
    bits = 16 if picture.dtype == numpy.uint16 else 8
    if picture.dtype not in (numpy.uint8, numpy.uint16):
        raise ValueError(f"sample type {picture.dtype}")
    samples = picture.astype(">u2").tobytes() if bits == 16 else picture.tobytes()
    return image(width, height, channels, bits, samples)


# Typed trees (CBOR) --------------------------------------------------------------------------


def _float(value: float) -> dict:
    return {"float": struct.pack(">d", value).hex()}


def tree(value):
    """A decoded Python value in the typed-tree shape of drivers/tree.h."""
    import datetime
    if value is None:
        return {"null": True}
    if value is True or value is False:
        return {"bool": value}
    if isinstance(value, int):
        return {"int": str(value)}
    if isinstance(value, float):
        return _float(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return {"bytes": bytes(value).hex()}
    if isinstance(value, str):
        return {"text": value.encode("utf-8", "surrogateescape").hex()}
    if isinstance(value, (list, tuple)):
        return {"array": [tree(item) for item in value]}
    if isinstance(value, Mapping):  # dict, and the immutable mappings of tag contents
        return {"map": [[tree(k), tree(v)] for k, v in value.items()]}
    name = type(value).__name__
    if name == "CBORTag":
        return {"tag": str(value.tag), "item": tree(value.value)}
    if name == "CBORSimpleValue":
        return {"simple": int(value.value) if hasattr(value, "value") else int(value)}
    if name == "UndefinedType" or repr(value) == "undefined":
        return {"undefined": True}
    if isinstance(value, (frozenset, set)):
        return {"semantic": "set", "items": sorted(json.dumps(tree(v)) for v in value)}
    if isinstance(value, (datetime.datetime, datetime.date)):
        return {"semantic": name, "text": value.isoformat()}
    return {"semantic": name, "text": repr(value)}


# The tags cbor2 turns into Python objects (dates, decimals, rationals, regular expressions,
# MIME messages, UUIDs, IP addresses, sets). They are kept as tags, as the other libraries
# report them, so that the comparison is of the decoded data model; bignums (2, 3) become
# integers, as the comparison reads them, and stringref and shared values (25, 28, 29, 256)
# change the decoded structure, so cbor2 resolves them.
CBOR2_RAW_TAGS = (0, 1, 4, 5, 30, 35, 36, 37, 52, 54, 100, 258, 260, 261, 1004)


def cbor2(data: bytes, fmt: str):
    import cbor2 as library

    def raw(tag):
        return lambda value, immutable: library.CBORTag(tag, value)

    stream = io.BytesIO(data)
    decoder = library.CBORDecoder(stream, read_size=1,
                                  semantic_decoders={tag: raw(tag) for tag in CBOR2_RAW_TAGS})
    value = decoder.decode()
    if stream.read(1):  # loads ignores what follows the item; the other drivers reject it
        raise library.CBORDecodeError("bytes after the item")
    return tree(value)


# JSON ---------------------------------------------------------------------------------------


def _json_text(text: str) -> str:
    return text.encode("utf-8", "surrogatepass").hex()


def _json_tree(value):
    if value is None:
        return {"null": True}
    if value is True or value is False:
        return {"bool": value}
    if isinstance(value, str):
        return {"string": _json_text(value)}
    if isinstance(value, list):
        return {"array": [_json_tree(item) for item in value]}
    return value  # numbers and objects were converted by the hooks


def pyjson(data: bytes, fmt: str):
    import json as library

    def number(text):
        return {"number": text}

    def members(pairs):
        return {"object": [[_json_text(key), _json_tree(item)] for key, item in pairs]}

    return _json_tree(library.loads(data, parse_int=number, parse_float=number,
                                    parse_constant=number, object_pairs_hook=members))


# TAR ----------------------------------------------------------------------------------------


def _hex(text: str) -> str:
    return text.encode("utf-8", "surrogateescape").hex()


def tarfile(data: bytes, fmt: str):
    import tarfile as library

    kinds = {library.REGTYPE: "file", library.AREGTYPE: "file", library.CONTTYPE: "file",
             library.DIRTYPE: "dir", library.SYMTYPE: "symlink", library.LNKTYPE: "hardlink",
             library.CHRTYPE: "char", library.BLKTYPE: "block", library.FIFOTYPE: "fifo"}
    entries = []
    with library.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for member in archive:
            content = b""
            if member.isfile():
                content = archive.extractfile(member).read()
            entries.append({"name": _hex(member.name), "type": kinds.get(member.type, "other"),
                            "size": member.size, "link": _hex(member.linkname),
                            "data": content.hex()})
    return {"entries": entries}


IMPLEMENTATIONS = {
    "pillow": (pillow, "OSError ValueError SyntaxError EOFError"),
    "pypng": (pypng, "png.Error"),
    "opencv": (opencv, "ValueError cv2.error"),
    "cbor2": (cbor2, "cbor2.CBORDecodeError"),
    "tarfile": (tarfile, "tarfile.TarError"),
    "json": (pyjson, "ValueError"),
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
        try:
            target = importlib.import_module(module)
        except ImportError:
            target = importlib.import_module(module.split(".")[0])
            for part in module.split(".")[1:]:
                target = getattr(target, part)
        classes.append(getattr(target, attribute))
    return tuple(classes)


def _exit_on_fatal_signals() -> None:
    """A crash inside a compiled extension (Pillow, OpenCV, cbor2, ...) must not raise a macOS
    crash report. libc's _exit is installed as the handler of the fatal signals, so the
    process exits with the signal number as its status; the harness charges the input that
    was running with a crash."""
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
    name, fmt, paths = sys.argv[1], sys.argv[2], sys.argv[3:]
    function, errors = IMPLEMENTATIONS[name]
    expected = _expected(errors)
    sys.setrecursionlimit(10000)
    for index, path in enumerate(paths):
        with open(path, "rb") as source:
            data = source.read()
        try:
            value = function(data, fmt)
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
