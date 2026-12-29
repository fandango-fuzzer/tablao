"""Plug-ins of five small specifications, used by the tests.

They reuse the oracles of `harness/validators.py` and the coverage scopes of
`harness.c_coverage.SUBJECTS`.
"""

from __future__ import annotations

from collections.abc import Callable

from harness.formats.base import FormatSpec

_PARSER = {"png": "libspng 0.7.4", "bmp": "stb_image 2.30", "tga": "stb_image 2.30",
           "cbor": "tinycbor 0.6.0", "tar": "libarchive 3.8.7"}
_ORACLE = {"png": "stdlib zlib/struct PNG checker", "bmp": "Pillow full decode",
           "tga": "Pillow full decode", "cbor": "pure-Python RFC 8949 item parser",
           "tar": "stdlib tarfile with checksum check"}


def small_spec(
    name: str, classes: tuple[str, ...], class_of: Callable[[bytes], str | None]
) -> FormatSpec:
    from harness.c_coverage import SUBJECTS
    from harness.validators import VALIDATORS

    _grammar, _vkey, harness_dir, coverage_source = SUBJECTS[name]
    return FormatSpec(
        name=name,
        fan=f"specs/{name}.fan",
        harness_dir=harness_dir,
        coverage_source=coverage_source,
        classes=classes,
        valid=VALIDATORS[name],
        class_of=class_of,
        extension=name,
        parser=_PARSER[name],
        oracle=_ORACLE[name],
    )
