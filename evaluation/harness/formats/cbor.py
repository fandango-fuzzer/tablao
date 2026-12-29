"""Small CBOR specification (for the tests): a single class.

The oracle is the RFC 8949 item parser of `harness/validators.py`; an input with a MUST-level
violation of RFC 8949 that `harness.strict` finds is invalid too.
"""

import dataclasses

from harness import strict
from harness.formats._small import small_spec

_SPEC = small_spec("cbor", ("single",), lambda raw: "single")


def valid(raw: bytes) -> bool:
    return _SPEC.valid(raw) and not strict.must("cbor", raw)


SPEC = dataclasses.replace(_SPEC, valid=valid,
                           oracle=_SPEC.oracle + "; harness.strict's RFC 8949 MUST rules")
