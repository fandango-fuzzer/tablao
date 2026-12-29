#!/usr/bin/env python3
"""Check that a pit can express classes other than its default's.

    PYTHONPATH=. .venv/bin/python peach/express.py [SUBJECT ...]

For each case below, the pit's free fields are set to the values of one class (the `value` of
named elements, and optional blocks made present with minOccurs="1"), Peach renders the
resulting defaults once (its control iteration), and the subject's oracle and labeller must
accept the input as that class. A class Peach never produces is then Peach's choice, not a
gap of the port.
"""

from __future__ import annotations

import argparse
import re
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from harness import formats

ROOT = Path(__file__).resolve().parent
PEACH_EXE = Path(os.environ.get("PEACH_EXE", "/opt/peach/Peach.exe"))

# subject, pit, expected class, {element name: value}, [optional blocks made present]
CASES = [
    ("wave_large", "wave.xml", "pcm16/waveformatex/stereo",
     {"bits": "16", "channels": "2"}, ["cb_size"]),
    ("wave_large", "wave.xml", "float32/extensible/multichannel",
     {"format_tag": "65534", "channels": "6", "bits": "32", "cb_size": "22", "valid_bits": "32",
      "sub_format": "3", "channel_mask": "63"}, ["cb_size", "extension", "fact"]),
    ("wave_large", "wave.xml", "alaw/waveformatex/mono",
     {"format_tag": "6"}, ["cb_size", "fact", "info_list", "cue_chunk"]),
    ("png_large", "png.xml", "3/8/1", {"colour_type": "3", "bit_depth": "8", "interlace": "1",
                                       "width": "5", "height": "7"}, ["plte"]),
    ("png_large", "png.xml", "6/16/0", {"colour_type": "6", "bit_depth": "16", "width": "16",
                                        "height": "16"}, []),
    ("bmp_large", "bmp.xml", "124/32/bitfields-alpha/top-down",
     {"bit_count": "32", "compression": "3", "height": "-3", "width": "2",
      "red_mask": "16711680", "green_mask": "65280", "blue_mask": "255",
      "alpha_mask": "4278190080", "cs_type": "1934772034"}, ["header_extension"]),
    ("bmp_large", "bmp.xml", "40/8/rle8/bottom-up",
     {"bit_count": "8", "compression": "1", "width": "4", "height": "3"}, []),
    ("bmp_large", "bmp.xml", "108/16/bitfields-555/bottom-up",
     {"bit_count": "16", "compression": "3", "red_mask": "31744", "green_mask": "992",
      "blue_mask": "31"}, ["header_extension"]),
    ("bmp_large", "bmp.xml", "40/16/bitfields-565/top-down",
     {"bit_count": "16", "compression": "3", "height": "-2"}, ["bitfields"]),
    ("tga_large", "tga.xml", "10/32a/tl/id",
     {"image_type": "10", "cmap_entry_size": "0", "pixel_depth": "32", "descriptor": "40",
      "width": "3", "image_id": "ab"}, []),
    ("tga_large", "tga.xml", "9/cm24/bl/noid",
     {"image_type": "9", "cmap_entry_size": "24", "width": "2", "height": "2"}, []),
    ("tar_large", "tar.xml", "ustar/chardev/long",
     {"magic": "8463236086632558640", "typeflag": "3", "prefix": "dir"}, []),
    ("tar_large", "tar.xml", "gnu/symlink/long",
     {"magic": "8463236086634651648", "typeflag": "2", "linkname": "b"}, ["long_name_header"]),
    ("tar_large", "tar.xml", "pax/directory/long",
     {"magic": "8463236086632558640", "typeflag": "5", "pax_keyword": "path", "pax_value": "d"},
     ["pax_extension"]),
    ("tar_large", "tar.xml", "v7/symlink/short", {"typeflag": "2", "linkname": "b"}, []),
]


# JSON's names repeat across its depth models, so its cases are pits that make_pits.py writes
# with other defaults: subject, expected class, keyword arguments of make_pits.json_models.
JSON_CASES = [
    ("array/4/escaped", {"kinds": {1: "array", 2: "array", 3: "array", 4: "array"},
                         "filled": True, "escape": "\\n"}),
    ("object/3/plain", {"kinds": {1: "object", 2: "object", 3: "object", 4: "number"},
                        "filled": True}),
    ("string/surrogate-pair", {"kinds": {1: "string"}, "escape": "\\ud83d\\ude00"}),
    ("string/utf8", {"kinds": {1: "string"}, "escape": "\u20ac"}),
    ("literal/true", {"kinds": {1: "literal"}}),
]


CBOR_CASES = [
    ("array/4/indefinite", {"kinds": {1: "array", 2: "array", 3: "array", 4: "array"},
                            "filled": True, "indefinite": True}),
    ("map/2/definite", {"kinds": {1: "map", 2: "map"}, "filled": True}),
    ("array/1/definite", {"kinds": {1: "array"}}),
    ("text/definite", {"kinds": {1: "text"}}),
    ("float", {"kinds": {1: "float"}}),
    ("simple", {"kinds": {1: "simple"}}),
    ("nint", {"kinds": {1: "nint"}}),
] + [(f"tag/{name.replace('_', '-')}", {"kinds": {1: "tag"}, "family": name})
     for name in ("datetime", "epoch", "bignum", "decimal", "embedded", "uri", "conversion",
                  "self_described")]


XML_CASES = [
    ("latin1/subset/depth4/ns", {"depth": 4, "declaration": "ISO-8859-1", "doctype": "subset",
                                 "namespace": True}),
    ("ascii/doctype/depth2/plain", {"depth": 2, "declaration": "US-ASCII", "doctype": "doctype"}),
    ("utf8/none/depth3/plain", {"depth": 3}),
    ("utf16le/depth2", {"utf16": "le2"}),
    ("utf16be/depth1", {"utf16": "be1"}),
]


def variant(pit: str, values: dict[str, str], present: list[str]) -> str:
    for name, value in values.items():
        pattern = re.compile(r'(<(?:Number|String|Blob) name="%s"[^>]*?) value="[^"]*"' % name)
        text, count = pattern.subn(r'\1 value="%s"' % value, pit)
        if not count:
            text, count = re.subn(r'(<(?:Number|String|Blob) name="%s")' % name,
                                  r'\1 value="%s"' % value, pit)
        assert count == 1, name
        pit = text
    for name in present:
        pit, count = re.subn(r'(<(?:Block|Number) name="%s"[^>]*?)minOccurs="0"' % name,
                             r'\1minOccurs="1"', pit)
        assert count == 1, name
    return pit


def render(pit_name: str, text: str) -> bytes | None:
    """Peach's control iteration of a pit: its defaults rendered once."""
    with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as out:
        for path in (ROOT / "pits").iterdir():
            shutil.copy(path, work)
        Path(work, pit_name).write_text(text)
        if not PEACH_EXE.is_file():
            raise FileNotFoundError(f"Peach is not installed: {PEACH_EXE}")
        command = ["mono", str(PEACH_EXE), f"-DOUT={out}", "--range", "1,1", pit_name]
        cwd = work
        subprocess.run(command, cwd=cwd, capture_output=True, timeout=300)
        controls = sorted(Path(out).glob("*.Control"))
        return controls[0].read_bytes() if controls else None


def main() -> int:
    sys.path.insert(0, str(ROOT))
    import make_pits

    failed = 0
    cases = [(subject, pit, expected, variant((ROOT / "pits" / pit).read_text(), values, present))
             for subject, pit, expected, values, present in CASES]
    cases += [("json_large", "json.xml", expected,
               make_pits.pit(make_pits.JSON_COMMENT, make_pits.json_models(**kwargs), "Json", "json"))
              for expected, kwargs in JSON_CASES]
    cases += [("cbor_large", "cbor.xml", expected,
               make_pits.pit(make_pits.CBOR_COMMENT, make_pits.cbor_models(**kwargs), "Cbor", "cbor",
                             imports=True))
              for expected, kwargs in CBOR_CASES]
    cases += [("xml_large", "xml.xml", expected,
               make_pits.pit(make_pits.XML_COMMENT, make_pits.xml_models(**kwargs), "Xml", "xml",
                             imports=True))
              for expected, kwargs in XML_CASES]
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("subjects", nargs="*")
    parser.add_argument("--smoke", action="store_true", help="one non-default class per format")
    args = parser.parse_args()
    if args.subjects:
        cases = [case for case in cases if case[0] in args.subjects]
    if args.smoke:
        selected = {}
        for case in cases:
            selected.setdefault(case[0], case)
        cases = list(selected.values())
    for subject, pit, expected, text in cases:
        raw = render(pit, text)
        spec = formats.load(subject)
        label = spec.class_of(raw) if raw is not None and spec.valid(raw) else None
        ok = label == expected
        failed += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {subject:11} {expected:34} got {label}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
