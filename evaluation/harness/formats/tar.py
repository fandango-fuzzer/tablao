"""Small TAR specification (for the tests): class = header typeflag (regular file or directory).

The oracle is the stdlib `tarfile` read of `harness/validators.py`; an input that breaks a
MUST-level rule of POSIX pax or the GNU tar manual that `harness.strict` checks is invalid too.
"""

import dataclasses

from harness import strict
from harness.formats._small import small_spec


def class_of(raw: bytes) -> str | None:
    return chr(raw[156]) if len(raw) > 156 else None


_SPEC = small_spec("tar", ("0", "5"), class_of)


def valid(raw: bytes) -> bool:
    return _SPEC.valid(raw) and not strict.must("tar", raw)


SPEC = dataclasses.replace(
    _SPEC, valid=valid,
    oracle=_SPEC.oracle + "; harness.strict's POSIX pax and GNU tar MUST rules")
