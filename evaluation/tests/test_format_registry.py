"""The plug-in format registry and every registered FormatSpec are well formed."""

import pytest

from harness import formats
from harness.formats.base import FormatSpec

# A 2x2 uncompressed 8-bit greyscale TGA: an 18-byte header, then four pixels.
TGA_GREY = bytes([0, 0, 3]) + bytes(9) + b"\x02\x00\x02\x00\x08\x00" + b"\x00\x40\x80\xff"


def test_registry_lists_and_loads_tga():
    assert "tga" in formats.names()
    spec = formats.load("tga")
    assert isinstance(spec, FormatSpec)
    assert len(spec.classes) == 8


def test_unknown_format_is_rejected():
    with pytest.raises(KeyError):
        formats.load("no-such-format")


def test_tga_oracle_and_labeller_agree_on_known_inputs():
    spec = formats.load("tga")
    assert spec.class_of(TGA_GREY) == "3/8"
    assert spec.valid(TGA_GREY)
    assert not spec.valid(TGA_GREY[:-1])
    header = TGA_GREY[:16]
    assert spec.class_of(header) is None and not spec.valid(header)


@pytest.mark.parametrize("name", formats.names())
def test_every_spec_is_well_formed(name):
    spec = formats.load(name)
    assert spec.name == name
    assert spec.fan_path.is_file()
    assert len(set(spec.classes)) == len(spec.classes) >= 1
    assert spec.extension and spec.parser and spec.oracle
