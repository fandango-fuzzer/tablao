"""TGA, eight type and depth modes crossed with both origins and an optional image ID (32
classes).

A rich specification for the tests, `specs/tga32.fan` (2x2 pixels). It shares the
TGA oracle, parser and coverage scope; the oracle also requires that no MUST-level rule of TGA
2.0 is broken (`harness.strict`).
"""

from __future__ import annotations

from harness import strict
from harness.formats.base import FormatSpec

_MODES = ("3/8", "11/8", "2/16", "10/16", "2/24", "10/24", "2/32", "10/32")


def class_of(raw: bytes) -> str | None:
    """`<image type>/<depth>/<origin>/<ID length>`; origin 1 is top-left (descriptor bit 5)."""
    if len(raw) < 18:
        return None
    label = f"{raw[2]}/{raw[16]}/{(raw[17] >> 5) & 1}/{raw[0]}"
    return label if label in CLASSES else None


def _valid(raw: bytes) -> bool:
    from harness.validators import valid_tga

    return valid_tga(raw) and not strict.must("tga", raw)


CLASSES = tuple(f"{mode}/{origin}/{id_length}"
                for mode in _MODES for origin in (0, 1) for id_length in (0, 4))

SPEC = FormatSpec(
    name="tga32",
    fan="specs/tga32.fan",
    harness_dir="tga",
    coverage_source="stb_image.h",
    classes=CLASSES,
    valid=_valid,
    class_of=class_of,
    extension="tga",
    parser="stb_image 2.30",
    oracle="Pillow full decode + strict TGA rules",
    binary="tga",
)
