#!/usr/bin/env python3
"""Download the third-party sources of the differential harness into build/differential/src/.

Every source is pinned to a release tag or a commit of the project's own repository. The first
download records its SHA-256 in data/differential/MANIFEST.json; later downloads must match
it, so a changed upstream file is noticed instead of built. Archives are unpacked with the
`data` extraction filter (no absolute paths, links out of the tree or device files). Nothing
fetched here is executed by this script.

    .venv/bin/python -I harness/differential/fetch.py          # fetch what is missing
    .venv/bin/python -I harness/differential/fetch.py --list   # print the pinned sources
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build" / "differential"
SRC = BUILD / "src"
MANIFEST = ROOT / "data" / "differential" / "MANIFEST.json"

_GH = "https://github.com"
_RAW = "https://raw.githubusercontent.com"

# name -> (version, license, [(url, file name or None to unpack an archive)])
SOURCES: dict[str, tuple[str, str, list[tuple[str, str | None]]]] = {
    "lodepng": ("commit e584a84 (2026-10-06)", "Zlib", [
        (f"{_RAW}/lvandeve/lodepng/e584a8490db1b76b81bf298c11c09d3b55d9c270/lodepng.cpp",
         "lodepng.c"),
        (f"{_RAW}/lvandeve/lodepng/e584a8490db1b76b81bf298c11c09d3b55d9c270/lodepng.h",
         "lodepng.h"),
    ]),
    "wuffs": ("v0.4.0-alpha.12", "Apache-2.0 OR MIT", [
        (f"{_RAW}/google/wuffs/v0.4.0-alpha.12/release/c/wuffs-v0.4.c", "wuffs-v0.4.c"),
    ]),
    "microtar": ("commit 27076e1 (2017-08-31, after v0.1.0)", "MIT", [
        (f"{_RAW}/rxi/microtar/27076e1b9290e9c7842bb7890a54fcf172406c84/src/microtar.c",
         "microtar.c"),
        (f"{_RAW}/rxi/microtar/27076e1b9290e9c7842bb7890a54fcf172406c84/src/microtar.h",
         "microtar.h"),
    ]),
    "libcbor": ("0.14.0", "MIT", [
        (f"{_GH}/PJK/libcbor/archive/refs/tags/v0.14.0.tar.gz", None),
    ]),
    "qcbor": ("1.6.1", "BSD-3-Clause", [
        (f"{_GH}/laurencelundblade/QCBOR/archive/refs/tags/v1.6.1.tar.gz", None),
    ]),
    "libpng": ("1.6.58", "libpng-2.0", [
        (f"{_GH}/pnggroup/libpng/archive/refs/tags/v1.6.58.tar.gz", None),
    ]),
    "yyjson": ("0.13.0", "MIT", [
        (f"{_RAW}/ibireme/yyjson/0.13.0/src/yyjson.c", "yyjson.c"),
        (f"{_RAW}/ibireme/yyjson/0.13.0/src/yyjson.h", "yyjson.h"),
    ]),
    # Public conformance suites. PngSuite checks the PNG adapters beyond the bounded grammar;
    # JSONTestSuite is the conformance suite the JSON adapters are checked on.
    "PngSuite": ("2017jul19", "permission to use, copy, modify and distribute", [
        ("http://www.schaik.com/pngsuite/PngSuite-2017jul19.tgz", None),
    ]),
    "JSONTestSuite": ("commit 1ef36fa (2024-11-22)", "MIT", [
        (f"{_GH}/nst/JSONTestSuite/archive/1ef36fa01286573e846ac449e8683f8833c5b26a.tar.gz",
         None),
    ]),
    # The current development head of stb_image, consulted to see whether a disagreement of
    # the vendored 2.30 release is still present upstream.
    "stb-master": ("commit a7d4c21 (2026-10-19)", "MIT OR Unlicense", [
        (f"{_RAW}/nothings/stb/a7d4c2175630e1ea5b6f8dd00ab96fed0b97b96d/stb_image.h",
         "stb_image.h"),
    ]),
    # JSON: further implementations.
    "jansson": ("2.15.1", "MIT", [
        (f"{_GH}/akheron/jansson/releases/download/v2.15.1/jansson-2.15.1.tar.gz", None),
    ]),
    "nlohmann-json": ("3.12.0", "MIT", [
        (f"{_GH}/nlohmann/json/releases/download/v3.12.0/json.hpp", "json.hpp"),
    ]),
    "rapidjson": ("commit 24b5e7a (2025-02-05)", "MIT", [
        (f"{_GH}/Tencent/rapidjson/archive/24b5e7a8b27f42fa16b96fc70aade9106cf7102f.tar.gz",
         None),
    ]),
    # XML: libraries built here with sanitizers, and the W3C XML Conformance Test Suite, the
    # only public suite the XML adapters are checked on.
    "libxml2": ("2.15.4", "MIT", [
        ("https://download.gnome.org/sources/libxml2/2.15/libxml2-2.15.4.tar.xz", None),
    ]),
    "pugixml": ("1.16", "MIT", [
        (f"{_GH}/zeux/pugixml/releases/download/v1.16/pugixml-1.16.tar.gz", None),
    ]),
    "tinyxml2": ("11.0.0", "Zlib", [
        (f"{_GH}/leethomason/tinyxml2/archive/refs/tags/11.0.0.tar.gz", None),
    ]),
    "xmlts": ("20130923", "W3C Software and Document License", [
        ("https://www.w3.org/XML/Test/xmlts20130923.tar.gz", None),
    ]),
}


# WAVE: the decoder built from source, and the public test files its adapters are checked on.
# Test files are fetched one by one from each project's repository at the pinned tag, so only
# the WAVE files are downloaded.
def _files(base: str, names: str) -> list[tuple[str, str]]:
    return [(f"{base}/{name}", name.rsplit("/", 1)[-1]) for name in names.split()]


_AFSP = "https://www.mmsp.ece.mcgill.ca/Documents/AudioFormats/WAVE/Samples"
SOURCES.update({
    "libsndfile": ("1.2.2", "LGPL-2.1-or-later", [
        (f"{_GH}/libsndfile/libsndfile/releases/download/1.2.2/libsndfile-1.2.2.tar.xz", None),
    ]),
    # WAVE test files: the decoders' own samples and Kabal's public WAVE sample collection.
    "hound-tests": ("v3.5.1", "Apache-2.0", _files(
        f"{_RAW}/ruuda/hound/v3.5.1/testsamples",
        "fuzz/crash-24728523ef4be15c838293b676f6853e73723bf4.wav "
        "fuzz/crash-b8447179832529c48f9c6bf17feab6337bbc78ea.wav "
        "fuzz/crash-cbd757427cea12bd8a21f86cd8cf74d98ce56bee.wav "
        "fuzz/crash-e5471f5b58397287b509db7d026e95f1724454f5.wav "
        "fuzz/crash-e879de4eb4d206c59e21f0e01def16457af80fdc.wav "
        "fuzz/oom-48ae4cd061ff8578ad3f23dc87624bd365cf5216.wav nonstandard-01.wav "
        "nonstandard-02.wav pcmwaveformat-16bit-44100Hz-mono-extra.wav "
        "pcmwaveformat-16bit-44100Hz-mono.wav pcmwaveformat-24bit-4byte-48kHz-stereo.wav "
        "pcmwaveformat-8bit-44100Hz-mono.wav pop.wav waveformatex-16bit-44100Hz-mono-extra.wav "
        "waveformatex-16bit-44100Hz-mono.wav waveformatex-16bit-44100Hz-stereo.wav "
        "waveformatex-8bit-11025Hz-mono.wav waveformatex-ieeefloat-44100Hz-mono.wav "
        "waveformatextensible-24bit-192kHz-mono.wav "
        "waveformatextensible-24bit-4byte-48kHz-stereo.wav "
        "waveformatextensible-32bit-48kHz-stereo.wav "
        "waveformatextensible-ieeefloat-44100Hz-mono.wav")),
    "scipy-wav-tests": ("v1.18.1", "BSD-3-Clause", _files(
        f"{_RAW}/scipy/scipy/v1.18.1/scipy/io/tests/data",
        "test-1234Hz-le-1ch-10S-20bit-extra.wav test-44100Hz-2ch-32bit-float-be.wav "
        "test-44100Hz-2ch-32bit-float-le.wav test-44100Hz-be-1ch-4bytes.wav "
        "test-44100Hz-le-1ch-4bytes-early-eof-no-data.wav test-44100Hz-le-1ch-4bytes-early-eof.wav "
        "test-44100Hz-le-1ch-4bytes-incomplete-chunk.wav test-44100Hz-le-1ch-4bytes-rf64.wav "
        "test-44100Hz-le-1ch-4bytes.wav test-48000Hz-2ch-64bit-float-le-wavex.wav "
        "test-8000Hz-be-3ch-5S-24bit.wav test-8000Hz-le-1ch-1byte-ulaw.wav "
        "test-8000Hz-le-2ch-1byteu.wav test-8000Hz-le-3ch-5S-24bit-inconsistent.wav "
        "test-8000Hz-le-3ch-5S-24bit-rf64.wav test-8000Hz-le-3ch-5S-24bit.wav "
        "test-8000Hz-le-3ch-5S-36bit.wav test-8000Hz-le-3ch-5S-45bit.wav "
        "test-8000Hz-le-3ch-5S-53bit.wav test-8000Hz-le-3ch-5S-64bit.wav "
        "test-8000Hz-le-4ch-9S-12bit.wav test-8000Hz-le-5ch-9S-5bit.wav")),
    "go-audio-wav-tests": ("v1.1.0", "Apache-2.0", _files(
        f"{_RAW}/go-audio/wav/v1.1.0/fixtures",
        "32bit.wav 8bit.wav bass.wav bwf.wav dirty-kick-24b441k.wav flloop.wav "
        "kick-16b441k.wav kick.wav listChunkInHeader.wav listinfo.wav misaligned-chunk.wav "
        "padded24b.wav")),
    "cpython-audiodata": ("v3.14.7", "PSF-2.0", _files(
        f"{_RAW}/python/cpython/v3.14.7/Lib/test/audiodata",
        "pluck-pcm16.wav pluck-pcm24-ext.wav pluck-pcm24.wav pluck-pcm32.wav pluck-pcm8.wav")),
    "afsp-wave-samples": ("page of 2017 (P. Kabal, McGill University)", "public samples", _files(
        _AFSP,
        "AFsp/M1F1-Alaw-AFsp.wav AFsp/M1F1-AlawWE-AFsp.wav AFsp/M1F1-float32-AFsp.wav "
        "AFsp/M1F1-float32WE-AFsp.wav AFsp/M1F1-float64-AFsp.wav AFsp/M1F1-float64WE-AFsp.wav "
        "AFsp/M1F1-int12-AFsp.wav AFsp/M1F1-int12WE-AFsp.wav AFsp/M1F1-int16-AFsp.wav "
        "AFsp/M1F1-int16WE-AFsp.wav AFsp/M1F1-int24-AFsp.wav AFsp/M1F1-int24WE-AFsp.wav "
        "AFsp/M1F1-int32-AFsp.wav AFsp/M1F1-int32WE-AFsp.wav AFsp/M1F1-mulaw-AFsp.wav "
        "AFsp/M1F1-mulawWE-AFsp.wav AFsp/M1F1-uint8-AFsp.wav AFsp/M1F1-uint8WE-AFsp.wav "
        "CCRMA/truspech.wav CCRMA/voxware.wav Goldwave/addf8-Alaw-GW.wav "
        "Goldwave/addf8-GSM-GW.wav Goldwave/addf8-mulaw-GW.wav Microsoft/6_Channel_ID.wav "
        "Microsoft/8_Channel_ID.wav Perverse/Pmiscck.wav Perverse/Ptjunk.wav "
        "SoundCardAttrition/4ch.wav SoundCardAttrition/drmapan.wav "
        "SoundCardAttrition/stereofl.wav SoundCardAttrition/stereol.wav")),
})


def _download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "tablao-differential"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def _unpack(blob: bytes, target: Path) -> None:
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:*") as archive:
        archive.extractall(target, filter="data")
    # GitHub archives hold one top-level directory; flatten it so paths are version-free.
    entries = list(target.iterdir())
    if len(entries) == 1 and entries[0].is_dir():
        inner = entries[0]
        for child in inner.iterdir():
            shutil.move(str(child), target / child.name)
        inner.rmdir()


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {}


def save_manifest(manifest: dict) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def fetch(names: list[str]) -> None:
    manifest = load_manifest()
    recorded = {(entry["name"], entry["url"]): entry
                for entry in manifest.get("sources", [])}
    for name in names:
        version, license_, files = SOURCES[name]
        target = SRC / name
        stamp = target / ".fetched"
        if stamp.exists():
            continue
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)
        for url, file_name in files:
            blob = _download(url)
            digest = hashlib.sha256(blob).hexdigest()
            entry = recorded.get((name, url))
            if entry and entry["sha256"] != digest:
                raise SystemExit(f"{name}: {url} changed upstream "
                                 f"({digest} != recorded {entry['sha256']})")
            recorded[(name, url)] = {"name": name, "version": version, "license": license_,
                                     "url": url, "sha256": digest, "bytes": len(blob)}
            if file_name is None:
                _unpack(blob, target)
            else:
                (target / file_name).write_bytes(blob)
            print(f"{name} {version}: {url} sha256 {digest}")
        stamp.write_text(version + "\n")
    manifest["sources"] = sorted(recorded.values(), key=lambda e: (e["name"], e["url"]))
    save_manifest(manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("names", nargs="*", help="sources to fetch (default: all)")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    if args.list:
        for name, (version, license_, files) in SOURCES.items():
            print(f"{name}\t{version}\t{license_}\t{' '.join(url for url, _ in files)}")
        return
    unknown = [name for name in args.names if name not in SOURCES]
    if unknown:
        sys.exit(f"unknown sources {unknown}; known: {sorted(SOURCES)}")
    fetch(args.names or list(SOURCES))


if __name__ == "__main__":
    main()
