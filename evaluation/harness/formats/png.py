"""Small PNG specification (for the tests): class = IHDR colour type.

The oracle is the stdlib PNG checker of `harness/validators.py` and no MUST-level rule of the
PNG Third Edition broken (`harness.strict`).
"""

import dataclasses

from harness import strict
from harness.formats._small import small_spec
from harness.validators import valid_png


def class_of(raw: bytes) -> str | None:
    return str(raw[25]) if len(raw) > 25 else None


def valid(raw: bytes) -> bool:
    """The PNG checker accepts the image, and it breaks no MUST-level rule of the standard."""
    return valid_png(raw) and not strict.must("png", raw)


SPEC = dataclasses.replace(small_spec("png", ("0", "2", "3", "4", "6"), class_of), valid=valid,
                           oracle="stdlib zlib/struct PNG checker + strict PNG rules")
