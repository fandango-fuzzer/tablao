"""Strict validity: the rules of each format's standard that a lenient parser does not enforce.

`violations(family, raw)` lists the rules an input breaks, one short message each. A message
starting "uncertain:" names a rule whose force the standard leaves unclear, "unchecked:" a
structure the check cannot walk, "should:" a recommendation; `must(family, raw)` keeps the rest,
the MUST-level violations a validity oracle rejects. Families without checks here have none.

  images.py    png, bmp, tga: PNG 3rd ed., the BMP header and compression pages, TGA 2.0
  data.py      cbor, json, xml: RFC 8949, RFC 8259, XML 1.0 and Namespaces in XML
  archives.py  tar, wave: POSIX pax and the GNU tar manual, RIFF and WAVEFORMATEX
"""
from __future__ import annotations

from . import archives, data, images

FAMILIES = {**{f: images for f in ("png", "bmp", "tga")},
            **{f: data for f in ("cbor", "json", "xml")},
            **{f: archives for f in ("tar", "wave")}}


def violations(family: str, raw: bytes) -> list[str]:
    module = FAMILIES.get(family)
    return [] if module is None else module.violations(family, raw)


def must(family: str, raw: bytes) -> list[str]:
    return [m for m in violations(family, raw)
            if not m.startswith(("uncertain:", "unchecked:", "should:"))]
