"""Registry of plug-in formats: `load("tga")` imports `harness/formats/tga.py` and returns SPEC.

`harness/formats/base.py` defines the interface; the evaluation scripts use only that interface.
"""

from __future__ import annotations

import importlib
import pkgutil

from harness.formats.base import FormatSpec


def names() -> list[str]:
    """Every registered format, sorted."""
    return sorted(
        m.name for m in pkgutil.iter_modules(__path__)
        if m.name != "base" and not m.name.startswith("_")
    )


def load(name: str) -> FormatSpec:
    """The `SPEC` of the named format module."""
    if name not in names():
        raise KeyError(f"unknown format {name!r}; registered: {names()}")
    return importlib.import_module(f"harness.formats.{name}").SPEC
