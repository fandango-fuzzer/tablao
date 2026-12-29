"""Small BMP specification (for the tests): class = BITMAPINFOHEADER bit count.

The oracle is Pillow's full decode (`harness/validators.py`) and no MUST-level rule of the BMP
structures broken (`harness.strict`), such as a nonzero RGBQUAD reserved byte, which Pillow
accepts.
"""

import dataclasses

from harness import strict
from harness.formats._small import small_spec
from harness.validators import valid_bmp


def class_of(raw: bytes) -> str | None:
    return str(int.from_bytes(raw[28:30], "little")) if len(raw) >= 30 else None


def valid(raw: bytes) -> bool:
    """Pillow fully decodes the image, and it breaks no MUST-level rule of the standard."""
    return valid_bmp(raw) and not strict.must("bmp", raw)


SPEC = dataclasses.replace(small_spec("bmp", ("1", "4", "8", "24", "32"), class_of), valid=valid,
                           oracle="Pillow full decode + strict BMP rules")
