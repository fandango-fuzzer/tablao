"""Small TGA specification (for the tests): class = image type / pixel depth.

The oracle is Pillow's full decode (`harness/validators.py`) and no MUST-level rule of TGA 2.0
broken (`harness.strict`).
"""

import dataclasses

from harness import strict
from harness.formats._small import small_spec
from harness.validators import valid_tga


def class_of(raw: bytes) -> str | None:
    return f"{raw[2]}/{raw[16]}" if len(raw) > 16 else None


def valid(raw: bytes) -> bool:
    """Pillow fully decodes the image, and it breaks no MUST-level rule of the standard."""
    return valid_tga(raw) and not strict.must("tga", raw)


SPEC = dataclasses.replace(small_spec(
    "tga", ("3/8", "11/8", "2/16", "10/16", "2/24", "10/24", "2/32", "10/32"), class_of
), valid=valid, oracle="Pillow full decode + strict TGA rules")
