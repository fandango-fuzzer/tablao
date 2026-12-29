"""The implementations of each format and how their values are compared.

`implementations(name)` lists every adapter of a format, available or not; `comparator(name)`
gives the comparison. Drivers built by harness/differential/build.sh live in
build/differential/bin; the Python implementations run in build/differential/venv; command-line
tools are the system's (Debian packages in the Docker image) and run once per input. Their
versions are recorded in data/differential/MANIFEST.json (harness/differential/manifest.py).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
from collections.abc import Callable
from pathlib import Path

from harness.differential import values
from harness.differential.core import (
    OK, BatchDriver, Comparator, Implementation, Outcome, PerInput,
)

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build" / "differential"
BIN = BUILD / "bin"
PYTHON = BUILD / "venv" / "bin" / "python"
PYDRIVER = ROOT / "harness" / "differential" / "drivers" / "pydriver.py"
BREW = Path(os.environ.get("HOMEBREW_PREFIX", "/opt/homebrew"))


def _program(name: str, homebrew: str) -> Path:
    """A system program: Homebrew's keg-only build where there is one (on macOS /usr/bin/java
    is a stub without a system JDK), else the one on PATH."""
    keg = BREW / homebrew
    found = shutil.which(name)
    return keg if keg.exists() or not found else Path(found)


JAVA = _program("java", "opt/openjdk/bin/java")
# GNU tar is `gtar` on macOS (Homebrew) and `tar` on Linux.
GTAR = shutil.which("gtar") or "tar"
# The version of a system tool or library: the package the system installed, as recorded in
# data/differential/MANIFEST.json.
SYSTEM = "system package"

# Formats whose adapters implementations() lists itself.
LISTED_FORMATS = ("png", "bmp", "tga", "cbor", "tar")
# Formats whose adapters, comparison policy and input features live in <name>_policy.py.
DATA_FORMATS = ("json",)


# Netpbm images (PBM, PGM, PPM and PAM), the output of the image command-line tools ------------


def _token(data: bytes, position: int) -> tuple[bytes, int]:
    while position < len(data):
        if data[position:position + 1] == b"#":
            while position < len(data) and data[position:position + 1] not in b"\r\n":
                position += 1
        elif data[position:position + 1].isspace():
            position += 1
        else:
            break
    start = position
    while position < len(data) and not data[position:position + 1].isspace():
        position += 1
    return data[start:position], position


def parse_netpbm(data: bytes) -> dict:
    """A binary PBM, PGM, PPM or PAM image as a driver image value (samples scaled to 8 or 16
    bits by rounding when maxval is not 255 or 65535)."""
    magic = data[:2]
    if magic == b"P7":
        # Header lines end in LF only. A comment line may hold any byte: ImageMagick writes
        # a TGA image ID there, and a CR or LF inside it is followed by another `#`.
        fields, position = {}, 3
        while True:
            end = data.index(b"\n", position)
            line, position = data[position:end], end + 1
            if line.startswith(b"#"):
                continue
            if line.strip() == b"ENDHDR":
                break
            parts = line.decode("latin-1").split()
            if len(parts) >= 2:
                fields[parts[0]] = parts[1]
        width, height = int(fields["WIDTH"]), int(fields["HEIGHT"])
        channels, maximum = int(fields["DEPTH"]), int(fields["MAXVAL"])
        body = data[position:]
    elif magic in (b"P4", b"P5", b"P6"):
        position = 2
        width_text, position = _token(data, position)
        height_text, position = _token(data, position)
        width, height = int(width_text), int(height_text)
        maximum = 1
        if magic != b"P4":
            maximum_text, position = _token(data, position)
            maximum = int(maximum_text)
        body = data[position + 1:]
        channels = 3 if magic == b"P6" else 1
        if magic == b"P4":
            stride = (width + 7) // 8
            samples = []
            for y in range(height):
                row = body[y * stride:(y + 1) * stride]
                samples += [0 if (row[x // 8] >> (7 - x % 8)) & 1 else 255 for x in range(width)]
            return {"w": width, "h": height, "c": 1, "bits": 8, "data": bytes(samples).hex()}
    else:
        raise ValueError(f"not a binary netpbm image: {magic!r}")
    count = width * height * channels
    wide = maximum > 255
    raw = body[:count * (2 if wide else 1)]
    if len(raw) != count * (2 if wide else 1):
        raise ValueError("short raster")
    samples = ([int.from_bytes(raw[i:i + 2], "big") for i in range(0, len(raw), 2)]
               if wide else list(raw))
    bits = 16 if wide else 8
    target = (1 << bits) - 1
    if maximum != target:
        samples = [(v * target + maximum // 2) // maximum for v in samples]
    data_hex = (b"".join(v.to_bytes(2, "big") for v in samples) if wide
                else bytes(samples)).hex()
    return {"w": width, "h": height, "c": channels, "bits": bits, "data": data_hex}


def _image_tool(completed: subprocess.CompletedProcess, path: Path, workdir: Path) -> Outcome:
    if completed.returncode != 0 or not completed.stdout:
        message = completed.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ValueError(message[-1] if message else f"exit {completed.returncode}")
    return Outcome(OK, parse_netpbm(completed.stdout))


def _tgatoppm(completed: subprocess.CompletedProcess, path: Path, workdir: Path) -> Outcome:
    """tgatoppm writes colour to stdout and alpha to a second file. For an image without an
    alpha channel it documents an all-transparent alpha file, so alpha is used only for
    32-bit pixels, the depth tgatoppm reads alpha from."""
    outcome = _image_tool(completed, path, workdir)
    alpha_path = workdir / "alpha.pgm"
    header = path.read_bytes()[:17]
    if len(header) == 17 and header[16] == 32 and alpha_path.exists() and alpha_path.stat().st_size:
        colour = values.normalize_image(outcome.value)
        alpha = values.normalize_image(parse_netpbm(alpha_path.read_bytes()))
        if colour["bits"] != alpha["bits"]:
            raise ValueError("alpha and colour differ in sample size")
        rgba = colour["rgba"]
        rgba[3::4] = alpha["rgba"][0::4]
        data = (b"".join(v.to_bytes(2, "big") for v in rgba) if colour["bits"] == 16
                else bytes(rgba)).hex()
        outcome = Outcome(OK, {"w": colour["w"], "h": colour["h"], "c": 4,
                               "bits": colour["bits"], "data": data})
    return outcome


def _bmptopnm_image(value: dict) -> dict:
    """bmptopnm writes PBM, PGM or PPM, which cannot carry alpha, and has no option for an
    alpha output (its manual lists only -verbose). Its value is therefore compared on colour
    only (values.without_alpha), not read as opaque."""
    return values.without_alpha(values.normalize_image(value))


# Archives through command-line tools: extract into a directory, then list -------------------


def _special(target: Path) -> str | None:
    """The kind of a special file ("fifo", "char" or "block"), else None."""
    try:
        mode = os.lstat(target).st_mode
    except OSError:
        return None
    for test, kind in ((stat.S_ISFIFO, "fifo"), (stat.S_ISCHR, "char"), (stat.S_ISBLK, "block")):
        if test(mode):
            return kind
    return None


def _dot_name(name: str) -> bool:
    """A member named `.` or ending in `/.`: extracting it names a directory that exists, so
    no file system can hold it as stored."""
    name = name.rstrip("/") if name not in ("/", "./") else name
    return name in (".", "./") or name.endswith("/.")


def _walk_extracted(root: Path, names: list[str], listed: dict | None = None) -> dict:
    """The entries `names` as extracted under `root`. `listed` gives, per name, the kind and
    link target of the tool's own listing; they are taken for what an extraction cannot show:
    a FIFO or device node the tool did not create (an empty regular file or nothing is left in
    its place) and a member named `.` or ending in `/.`."""
    # An archive may store an entry with mode 000; the tool extracts it as stored, and walking
    # it would then fail with a permission error rather than describe what was extracted.
    subprocess.run(["chmod", "-R", "u+rwX", str(root)], capture_output=True, check=False)
    listed = listed or {}
    entries = []
    for name in names:
        target = root / name.rstrip("/")
        kind, link = listed.get(name, (None, ""))
        if kind and (_dot_name(name) or kind in _SPECIAL_KINDS and (
                not target.exists() and not target.is_symlink()
                or target.is_file() and not target.is_symlink() and not target.stat().st_size)):
            entries.append({"name": name.encode().hex(), "type": kind, "size": 0,
                            "link": link.encode().hex(), "data": ""})
        elif target.is_symlink():
            entries.append({"name": name.encode().hex(), "type": "symlink", "size": 0,
                            "link": os.readlink(target).encode().hex(), "data": ""})
        elif target.is_dir():
            entries.append({"name": name.encode().hex(), "type": "dir", "size": 0,
                            "link": "", "data": ""})
        elif target.is_file():
            content = target.read_bytes()
            entries.append({"name": name.encode().hex(), "type": "file", "size": len(content),
                            "link": "", "data": content.hex()})
        elif special := _special(target):
            # A FIFO or device node, with the kind the libraries report for it (no content).
            entries.append({"name": name.encode().hex(), "type": special, "size": 0,
                            "link": "", "data": ""})
        else:
            raise ValueError(f"listed entry {name!r} was not extracted")
    return {"entries": entries}


_SPECIAL_KINDS = ("fifo", "char", "block")
# The first character of an `ls -l` style mode, as GNU tar's verbose listing and 7-Zip's Mode
# field write it.
_MODE_KINDS = {"-": "file", "d": "dir", "l": "symlink", "h": "hardlink", "c": "char",
               "b": "block", "p": "fifo"}


# GNU tar prefixes its messages with the name it was run by: `tar: ` on Linux, the full path
# of Homebrew's gtar on macOS.
_MKNOD = re.compile(r"[^:]*: .*: Cannot mknod: ")
_TAR_FAILED = ": Exiting with failure status due to previous errors"


def _gnu_listing(verbose: str, names: list[str]) -> dict:
    """Kind and link target per name, from `tar -tvf` (one line per name of `tar -tf`)."""
    lines = [line for line in verbose.split("\n") if line]
    if len(lines) != len(names):
        return {}
    listed = {}
    for name, line in zip(names, lines):
        kind = _MODE_KINDS.get(line[:1])
        link = ""
        for arrow in (f"{name} -> ", f"{name} link to "):
            if arrow in line:
                link = line[line.rindex(arrow) + len(arrow):]
        if kind:
            listed[name] = (kind, link)
    return listed


def _gnu_tar(completed: subprocess.CompletedProcess, path: Path, workdir: Path) -> Outcome:
    """GNU tar's extraction, with its warnings off. A device node it cannot create (Linux
    refuses a major number above 4095 or a minor above 2^20 - 1, and an unprivileged user
    any device) is an error of the system, not of the archive, and so is a member named `.` or
    ending in `/.` that collides with the directory already there: when those are its only
    errors, such entries have the kind its verbose listing gives them."""
    errors = [line for line in (workdir / "errors").read_text("utf-8", "replace").splitlines()
              if not line.endswith(_TAR_FAILED)]
    failed = (workdir / "status").read_text().strip() != "0"
    names = [line for line in completed.stdout.decode("utf-8", "surrogateescape").split("\n")
             if line]
    dots = [name for name in names if _dot_name(name)]

    def system(line: str) -> bool:
        message = line.split(": ", 1)[-1]
        return bool(_MKNOD.match(line)) or any(message.startswith(f"{name}: ") for name in dots)

    if completed.returncode != 0 or failed and not all(map(system, errors or [""])):
        raise ValueError(("\n".join(errors) or completed.stderr.decode("utf-8", "replace")
                          ).strip()[-200:] or f"exit {completed.returncode}")
    verbose = (workdir / "verbose").read_bytes().decode("utf-8", "surrogateescape")
    listed = _gnu_listing(verbose, names)
    if failed and not listed:
        raise ValueError("\n".join(errors)[-200:])
    if not failed:  # every entry was created: only dot names need the listing
        listed = {name: entry for name, entry in listed.items() if _dot_name(name)}
    return Outcome(OK, _walk_extracted(workdir / "x", names, listed))


def _gnu_tar_argv(path: Path, workdir: Path) -> list[str]:
    (workdir / "x").mkdir()
    return ["sh", "-c", '"$0" -xf "$1" -C "$2" --no-same-owner --no-same-permissions '
            '--warning=no-all 2>"$3/errors"; echo $? >"$3/status"; '
            '"$0" -tvf "$1" >"$3/verbose" && "$0" -tf "$1"',
            GTAR, str(path), str(workdir / "x"), str(workdir)]


def _sevenzip(completed: subprocess.CompletedProcess, path: Path, workdir: Path) -> Outcome:
    """7-Zip's extraction; kinds and link targets of what it cannot create (FIFOs, devices,
    a member named `.`) from its listing's Mode, Symbolic Link and Hard Link fields."""
    if completed.returncode != 0:
        lines = completed.stdout.decode("utf-8", "replace").strip().splitlines()
        raise ValueError(" ".join(lines[-3:])[:200])
    text = completed.stdout.decode("utf-8", "surrogateescape")
    listing = text.split("----------", 1)[-1]
    names, listed = [], {}
    for block in listing.strip().split("\n\n"):
        fields = dict(line.split(" = ", 1) for line in block.splitlines() if " = " in line)
        if "Path" in fields:
            names.append(fields["Path"])
            kind = _MODE_KINDS.get(fields.get("Mode", "")[:1])
            if kind:
                listed[fields["Path"]] = (kind, fields.get("Symbolic Link")
                                          or fields.get("Hard Link") or "")
    return Outcome(OK, _walk_extracted(workdir / "x", names, listed))


def _sevenzip_argv(path: Path, workdir: Path) -> list[str]:
    return ["sh", "-c", '7z x -y -bd -o"$2" "$1" >/dev/null && 7z l -slt "$1"', "7z",
            str(path), str(workdir / "x")]


_LSAR_KINDS = (("XADIsFIFO", "fifo"), ("XADIsCharacterDevice", "char"),
               ("XADIsBlockDevice", "block"), ("XADIsHardLink", "hardlink"),
               ("XADIsLink", "symlink"), ("XADIsDirectory", "dir"))


def _unar(completed: subprocess.CompletedProcess, path: Path, workdir: Path) -> Outcome:
    """unar's extraction; kinds and link targets of what it cannot create (FIFOs, devices, a
    member named `.`) from `lsar -j`. A failure to extract only such dot-named members is
    not a rejection."""
    errors = (workdir / "errors").read_text("utf-8", "replace").strip()
    status = (workdir / "status").read_text().strip()
    listing = json.loads(completed.stdout.decode("utf-8", "surrogateescape") or "{}")
    contents = listing.get("lsarContents", [])
    names = [entry["XADFileName"] for entry in contents]
    failed = [line.split("  (", 1)[0] for line in errors.splitlines() if "Failed!" in line]
    if completed.returncode != 0 or status != "0" and not (
            failed and all(_dot_name(name) for name in failed)):
        raise ValueError(errors[-200:] or f"exit {status}")
    listed = {}
    for entry in contents:
        kind = next((kind for key, kind in _LSAR_KINDS if entry.get(key)), None)
        if kind:
            listed[entry["XADFileName"]] = (kind, entry.get("XADLinkDestination", ""))
    return Outcome(OK, _walk_extracted(workdir / "x", names, listed))


def _unar_argv(path: Path, workdir: Path) -> list[str]:
    return ["sh", "-c", 'unar -q -f -D -o "$2" "$1" >/dev/null 2>"$3/errors"; '
            'echo $? >"$3/status"; lsar -j "$1"', "unar", str(path), str(workdir / "x"),
            str(workdir)]


# The registry ---------------------------------------------------------------------------------


def _c(name: str, version: str, binary: str, normalize, *extra: str, note: str = ""):
    return BatchDriver(name, version, "C (ASan+UBSan)", [BIN / binary, *extra],
                       normalize=normalize, note=note)


def _c_plain(name: str, version: str, binary: str, normalize, *extra: str, note: str = ""):
    return BatchDriver(name, version, "C", [BIN / binary, *extra], normalize=normalize,
                       note=note)


def _py(name: str, version: str, implementation: str, fmt: str, normalize, note: str = ""):
    return BatchDriver(name, version, "Python", [PYTHON, "-I", PYDRIVER, implementation, fmt],
                       normalize=normalize, note=note, startup=20.0)


def _go(name: str, version: str, implementation: str, normalize, note: str = ""):
    return BatchDriver(name, version, "Go", [BIN / "godiff", implementation],
                       normalize=normalize, note=note)


def _rust(name: str, version: str, implementation: str, normalize, note: str = ""):
    return BatchDriver(name, version, "Rust", [BIN / "rsdiff", implementation],
                       normalize=normalize, note=note)


def _java(name: str, version: str, fmt: str, normalize, note: str = ""):
    # Without a core dump a fatal JVM error ends in _exit(1), not abort() and a crash report.
    driver = BatchDriver(name, version, "Java", [JAVA, "-XX:-CreateCoredumpOnCrash", "-cp",
                                                 BUILD / "java", "ImageIODriver", fmt],
                         normalize=normalize, note=note, startup=20.0)
    driver.available = lambda: JAVA.exists() and (BUILD / "java" / "ImageIODriver.class").exists()
    return driver


def _tool(name: str, version: str, program: str, argv: Callable, parse: Callable, normalize,
          note: str = "", timeout: float = 20.0):
    return PerInput(name, version, "C (system build)", program, argv, parse,
                    normalize=normalize, note=note, timeout=timeout)


def _magick(fmt: str) -> Callable[[Path, Path], list[str]]:
    return lambda path, workdir: ["magick", f"{fmt}:{path}", "-depth", "16", "pam:-"]


def _ffmpeg(codec: str, paletted: Callable[[bytes], bool] = lambda head: False
            ) -> Callable[[Path, Path], list[str]]:
    """FFmpeg's own decoder, its output written as PAM.

    Without -pix_fmt the PAM encoder keeps the decoder's pixel format (grey, RGB, RGBA at 8
    or 16 bits): asking for one format makes swscale convert, and its RGB24 to RGBA64 path is
    not exact. Palette images are the exception: PAM has no palette format and FFmpeg's
    automatic choice drops the palette's alpha, so they are written as 8-bit RGBA.
    """
    def argv(path: Path, workdir: Path) -> list[str]:
        with path.open("rb") as source:
            head = source.read(64)
        convert = ["-pix_fmt", "rgba"] if paletted(head) else []
        return ["ffmpeg", "-nostdin", "-v", "error", "-f", "image2", "-c:v", codec,
                "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-c:v", "pam",
                *convert, "-"]
    return argv


IMAGE = values.normalize_image


def _gd_image(value: dict) -> dict:
    """gd keeps 7-bit alpha: its decodings are compared with others at 7 bits of alpha."""
    return {**values.normalize_image(value), "alpha_bits": 7}


TREE = values.normalize_tree
ARCHIVE = values.normalize_archive
JSON = values.normalize_json

MAGICK = NETPBM = FFMPEG = JDK = GDK = SYSTEM
PILLOW = "12.2.0"
STB = "2.30"
WUFFS = "0.4.0-alpha.12"
IMAGE_RS = "image 0.25.10"


def implementations(name: str) -> list[Implementation]:
    if name in MODULES:
        return _module(name).implementations()
    if name == "png":
        return [
            _c("libspng", "0.7.4", "libspng", IMAGE),
            _c("stb_image", STB, "stb_image", IMAGE),
            _c("lodepng", "e584a84", "lodepng", IMAGE),
            _c("wuffs", WUFFS, "wuffs", IMAGE, "png"),
            _c("libpng", "1.6.58", "libpng", IMAGE),
            _py("pillow", PILLOW, "pillow", "png", IMAGE),
            _py("pypng", "0.20220715.0", "pypng", "png", IMAGE),
            _go("go-image/png", "Go 1.27.1", "image/png", IMAGE),
            _rust("rust-image", IMAGE_RS + " (png 0.18)", "image-png", IMAGE),
            _java("java-imageio", JDK, "png", IMAGE),
            _tool("ffmpeg", FFMPEG, "ffmpeg", _ffmpeg("png", lambda h: len(h) > 25 and h[25] == 3),
                  _image_tool, IMAGE),
        ]
    if name == "bmp":
        return [
            _c("stb_image", STB, "stb_image", IMAGE),
            _c("wuffs", WUFFS, "wuffs", IMAGE, "bmp"),
            _c_plain("libgd", SYSTEM, "libgd", _gd_image, "bmp",
                     note="library not instrumented; driver built with sanitizers"),
            _c_plain("gdk-pixbuf", GDK, "gdk-pixbuf", IMAGE, "bmp",
                     note="loaders not instrumented; driver built with sanitizers"),
            _py("pillow", PILLOW, "pillow", "bmp", IMAGE),
            _py("opencv", "5.0.0", "opencv", "bmp", IMAGE),
            _go("go-x/image/bmp", "x/image 0.47.0", "x/image/bmp", IMAGE),
            _rust("rust-image", IMAGE_RS, "image-bmp", IMAGE),
            _java("java-imageio", JDK, "bmp", IMAGE),
            _tool("imagemagick", MAGICK, "magick", _magick("bmp"), _image_tool, IMAGE),
            _tool("netpbm-bmptopnm", NETPBM, "bmptopnm",
                  lambda path, workdir: ["bmptopnm", str(path)], _image_tool, _bmptopnm_image),
            _tool("ffmpeg", FFMPEG, "ffmpeg", _ffmpeg("bmp", lambda h: len(h) > 29 and
                                                    int.from_bytes(h[28:30], "little") <= 8),
                  _image_tool, IMAGE),
        ]
    if name == "tga":
        return [
            _c("stb_image", STB, "stb_image", IMAGE),
            _c("wuffs", WUFFS, "wuffs", IMAGE, "tga"),
            _c_plain("libgd", SYSTEM, "libgd", _gd_image, "tga",
                     note="library not instrumented; driver built with sanitizers"),
            _c_plain("gdk-pixbuf", GDK, "gdk-pixbuf", IMAGE, "tga",
                     note="loaders not instrumented; driver built with sanitizers"),
            _py("pillow", PILLOW, "pillow", "tga", IMAGE),
            _go("go-tga", "ftrvxmtrx/tga bd8e8d5", "tga", IMAGE),
            _rust("rust-image", IMAGE_RS, "image-tga", IMAGE),
            _tool("imagemagick", MAGICK, "magick", _magick("tga"), _image_tool, IMAGE),
            _tool("netpbm-tgatoppm", NETPBM, "tgatoppm",
                  lambda path, workdir: ["tgatoppm", f"-alphaout={workdir / 'alpha.pgm'}",
                                         str(path)], _tgatoppm, IMAGE),
            _tool("ffmpeg", FFMPEG, "ffmpeg",
                  _ffmpeg("targa", lambda h: len(h) > 2 and h[2] in (1, 9)), _image_tool, IMAGE),
        ]
    if name == "cbor":
        return [
            _c("tinycbor", "0.6.0", "tinycbor", TREE),
            _c("libcbor", "0.14.0", "libcbor", TREE),
            _c("qcbor", "1.6.1", "qcbor", TREE),
            _py("cbor2", "6.1.5", "cbor2", "cbor", TREE),
            _go("go-fxamacker/cbor", "2.9.6", "fxamacker/cbor", TREE),
            _rust("rust-ciborium", "0.2.2", "ciborium", TREE),
        ]
    if name == "tar":
        return [
            _c("libarchive", "3.8.7", "libarchive", ARCHIVE),
            _c("microtar", "27076e1", "microtar", ARCHIVE),
            _py("python-tarfile", "Python 3.14.7", "tarfile", "tar", ARCHIVE),
            _go("go-archive/tar", "Go 1.27.1", "archive/tar", ARCHIVE),
            _rust("rust-tar", "0.4.46", "tar", ARCHIVE),
            _tool("gnu-tar", SYSTEM, GTAR, _gnu_tar_argv, _gnu_tar, ARCHIVE),
            _tool("7-zip", SYSTEM, "7z", _sevenzip_argv,
                  _sevenzip, ARCHIVE),
            _tool("unar", SYSTEM, "unar", _unar_argv, _unar, ARCHIVE),
        ]
    if name in DATA_FORMATS:
        # JSON, whose adapters were checked on a conformance suite and hand-built files
        # (scripts/conformance/differential_conformance.py). Its adapters and policy are in
        # <name>_policy.py.
        return _data_policy(name).implementations()
    if name == "xml":
        # XML, whose adapters were checked on conformance material and hand-built files
        # (scripts/conformance/differential_xml_corpus_runs.sh). The adapters, normalization and
        # comparison are in xmldiff.py.
        from harness.differential import xmldiff
        return xmldiff.implementations()
    known = (*LISTED_FORMATS, *DATA_FORMATS, "xml", *MODULES)
    raise KeyError(f"no differential adapters for {name!r}; the formats with adapters: {known}")


# How each format's values are compared --------------------------------------------------------


def _png_native(raw: bytes) -> str:
    return "16" if len(raw) > 24 and raw[24] == 16 else "8"


def _tga_native(raw: bytes) -> str | tuple[int, ...]:
    """15- and 16-bit true-colour pixels and colour map entries store 5-bit channels; a 16-bit
    pixel or entry also stores an attribute bit, which some decoders read as alpha."""
    if len(raw) > 7 and raw[1] == 1 and raw[2] in (1, 9) and raw[7] in (15, 16):
        return (5, 5, 5, 1 if raw[7] == 16 else 8)
    if len(raw) <= 16 or raw[16] not in (15, 16):
        return "8"
    if raw[2] not in (2, 10):
        return "scaled"
    return (5, 5, 5, 1 if raw[16] == 16 else 8)


def _bmp_native(raw: bytes) -> str | tuple[int, ...]:
    """16-bit pixels store 5-bit channels (BI_RGB) or channels as wide as their masks
    (BI_BITFIELDS: three masks after a 40-byte header, or the masks of a 56-, 108- or 124-byte
    header, which also holds an alpha mask)."""
    if len(raw) < 34 or int.from_bytes(raw[28:30], "little") != 16:
        return "8"
    compression = int.from_bytes(raw[30:34], "little")
    if compression == 0:
        return (5, 5, 5, 8)
    size = int.from_bytes(raw[14:18], "little")
    if compression != 3 or len(raw) < 66 or (size >= 56 and len(raw) < 70):
        return "scaled"
    masks = [int.from_bytes(raw[54 + 4 * i:58 + 4 * i], "little") for i in range(3)]
    alpha = int.from_bytes(raw[66:70], "little") if size >= 56 else 0
    widths = [bin(mask).count("1") for mask in masks] + [bin(alpha).count("1") or 8]
    if not all(widths) or max(widths) > 8:
        return "scaled"
    return tuple(widths)


def _bmp_written(raw: bytes) -> list[bool] | None:
    """For an RLE8 or RLE4 image, the pixels its stream writes, top-down as decoders return
    them; None for any other image. Microsoft's bitmap compression leaves the pixels that
    delta, end-of-line and end-of-bitmap escapes skip to the application (decoders fill them
    with palette entry 0, black or transparent), so they are not compared."""
    if len(raw) < 54 or raw[:2] != b"BM":
        return None
    bits = int.from_bytes(raw[28:30], "little")
    compression = int.from_bytes(raw[30:34], "little")
    if (compression, bits) not in ((1, 8), (2, 4)):
        return None
    width = int.from_bytes(raw[18:22], "little", signed=True)
    height = int.from_bytes(raw[22:26], "little", signed=True)
    if width <= 0 or height == 0 or width * abs(height) > 1 << 24:
        return None
    rows, data = abs(height), raw[int.from_bytes(raw[10:14], "little"):]
    written = [False] * (width * rows)
    x = y = at = 0

    def mark(count: int) -> None:
        nonlocal x
        for _ in range(count):
            if x < width and y < rows:
                written[(rows - 1 - y if height > 0 else y) * width + x] = True
            x += 1

    while at + 1 < len(data) and y < rows:
        count, value = data[at], data[at + 1]
        at += 2
        if count:  # a run
            mark(count)
        elif value == 0:  # end of line
            x, y = 0, y + 1
        elif value == 1:  # end of bitmap
            break
        elif value == 2:  # delta
            if at + 1 >= len(data):
                break
            x, y, at = x + data[at], y + data[at + 1], at + 2
        else:  # absolute mode, padded to a 16-bit boundary
            mark(value)
            size = value if compression == 1 else (value + 1) // 2
            at += size + size % 2
    return written


def comparator(name: str) -> Comparator:
    if name in MODULES:
        return _module(name).comparator()
    native = {"png": _png_native, "bmp": _bmp_native, "tga": _tga_native}
    if name in native:
        return values.image_comparator(native[name],
                                       _bmp_written if name == "bmp" else None)
    if name == "cbor":
        return values.tree_comparator()
    if name == "tar":
        return values.archive_comparator()
    if name in DATA_FORMATS:
        return _data_policy(name).comparator()
    if name == "xml":
        from harness.differential import xmldiff
        return xmldiff.comparator()
    raise KeyError(name)


# JSON -----------------------------------------------------------------------------------------


def _data_policy(name: str):
    """The policy module of a data format (imported on use: it imports this module)."""
    import importlib
    return importlib.import_module(f"harness.differential.{name}_policy")


def features(name: str):
    """A format's input features (implementation-defined readings an input exercises), as a
    function of the raw input, or None for formats without one."""
    if name in DATA_FORMATS:
        return _data_policy(name).features
    return None


# Formats whose adapters live in modules of their own ------------------------------------------
# WAVE: harness/differential/wave.py, with adapters checked on public test files and
# hand-built files.
MODULES = {"wave": "harness.differential.wave"}


def _module(name: str):
    from importlib import import_module
    return import_module(MODULES[name])
