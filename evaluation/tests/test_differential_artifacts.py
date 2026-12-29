"""The harness artifacts the triage of RQ4's deviations found, one test each.

The comparison and parsing tests need no implementation. The adapter tests run the drivers
that are built here (in the Docker image, all of them) and skip the ones that are missing.
"""
from __future__ import annotations

import io
import json
import struct
import subprocess
import tarfile

import pytest

from harness.differential import registry, values
from harness.differential.core import OK, REJECT, Comparator, Outcome, compare


def adapter(fmt: str, name: str):
    found = next(i for i in registry.implementations(fmt) if i.name == name)
    if not found.available():
        pytest.skip(f"{name} is not installed (harness/differential/build.sh)")
    return found


def decode(fmt: str, name: str, inputs: list[bytes], extension: str | None = None):
    return adapter(fmt, name).run(inputs, extension or fmt)


# Ties ---------------------------------------------------------------------------------------


def test_tied_value_groups_do_not_dissent():
    two = {"a": Outcome(OK, 1), "b": Outcome(OK, 1), "c": Outcome(OK, 2), "d": Outcome(OK, 2)}
    verdict = compare(two, b"", Comparator())
    assert verdict.tie and verdict.majority == ("a", "b") and verdict.dissent == ()
    # A smaller group, a rejection and a failure still dissent on a tie.
    three = {**two, "e": Outcome(OK, 3), "f": Outcome(REJECT)}
    verdict = compare(three, b"", Comparator())
    assert verdict.tie and dict(verdict.dissent) == {"e": "value", "f": REJECT}


# CBOR -----------------------------------------------------------------------------------------


def test_self_described_cbor_tag_is_left_out():
    tagged = {"tag": "55799", "item": {"array": [{"tag": "55799", "item": {"int": "1"}}]}}
    assert values.normalize_tree(tagged) == {"array": [{"int": "1"}]}


# Tags 1 (an integer and a float), 0, 4 with a bignum mantissa, 2, 258 and 55799, an unknown
# tag holding a map, and a byte-string map key: kept as tags, as the generic drivers report them.
CBOR_TAGS = [
    (bytes.fromhex("c11a5f5e1000"), {"tag": "1", "item": {"int": "1600000000"}}),
    (bytes.fromhex("c1fb41d7d78400000000"),
     {"tag": "1", "item": {"float": struct.pack(">d", 1600000000.0).hex()}}),
    (bytes.fromhex("c07819") + b"2020-09-13T12:26:40+00:00",
     {"tag": "0", "item": {"text": b"2020-09-13T12:26:40+00:00".hex()}}),
    (bytes.fromhex("c48221c24101"),
     {"tag": "4", "item": {"array": [{"int": "-2"}, {"int": "1"}]}}),
    (bytes.fromhex("c2420100"), {"int": "256"}),
    (bytes.fromhex("d9010282f401"), {"tag": "258", "item": {"array": [{"bool": False},
                                                                      {"int": "1"}]}}),
    (bytes.fromhex("d9d9f701"), {"int": "1"}),
    (bytes.fromhex("d9012ca1616101"),
     {"tag": "300", "item": {"map": [[{"text": "61"}, {"int": "1"}]]}}),
    (bytes.fromhex("a14101f5"), {"map": [[{"bytes": "01"}, {"bool": True}]]}),
]


@pytest.mark.parametrize("name", ["cbor2", "go-fxamacker/cbor", "qcbor", "tinycbor", "libcbor"])
def test_cbor_tags_are_reported_as_tags(name):
    outcomes = adapter("cbor", name).run([raw for raw, _ in CBOR_TAGS], "cbor")
    for (raw, tree), outcome in zip(CBOR_TAGS, outcomes):
        assert outcome.kind == OK, (raw.hex(), outcome)
        assert values.normalize_tree(outcome.value) == values.normalize_tree(tree), raw.hex()


def test_cbor2_rejects_bytes_after_the_item():
    outcomes = decode("cbor", "cbor2", [bytes.fromhex("5fff3c"), bytes.fromhex("5fff")])
    assert outcomes[0].kind == REJECT and outcomes[1].kind == OK


# TAR ------------------------------------------------------------------------------------------


def _tar(*members, fmt=tarfile.PAX_FORMAT, pax_headers=None) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=fmt,
                      pax_headers=pax_headers or {}) as archive:
        for info, data in members:
            archive.addfile(info, io.BytesIO(data) if data else None)
    return buffer.getvalue()


def _file(name: str, data: bytes = b"", kind=tarfile.REGTYPE) -> tuple[tarfile.TarInfo, bytes]:
    info = tarfile.TarInfo(name)
    info.size, info.type = len(data), kind
    return info, data


@pytest.mark.parametrize("name", ["go-archive/tar", "rust-tar", "libarchive", "python-tarfile"])
def test_a_pax_global_header_is_not_an_entry(name):
    raw = _tar(_file("f", b"abc"), pax_headers={"comment": "x"})
    assert raw[156:157] == b"g"
    outcomes = decode("tar", name, [raw])
    assert outcomes[0].kind == OK
    assert [entry["name"] for entry in outcomes[0].value["entries"]] == ["f"]


def test_microtar_reads_old_typeflags_as_files_and_directories():
    v7 = _tar(_file("f", b"abc", tarfile.AREGTYPE), _file("d/", b"", tarfile.AREGTYPE),
              _file("c", b"xy", tarfile.CONTTYPE), fmt=tarfile.GNU_FORMAT)
    outcomes = decode("tar", "microtar", [v7])
    assert outcomes[0].kind == OK
    assert [e["type"] for e in outcomes[0].value["entries"]] == ["file", "dir", "file"]


def _completed(stdout: str, code: int = 0) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess([], code, stdout.encode(), b"")


def test_7zip_and_unar_devices_and_dot_names_come_from_their_listings(tmp_path):
    root = tmp_path / "x"
    (root / "d").mkdir(parents=True)
    (root / "dev").write_bytes(b"")  # what a tool that cannot create a device leaves
    (root / "f").write_bytes(b"abc")
    listing = ("----------\nPath = dev\nMode = crw-r--r--\n\nPath = f\nMode = -rw-r--r--\n\n"
               "Path = d/.\nMode = lrwxrwxrwx\nSymbolic Link = target\n")
    entries = registry._sevenzip(_completed(listing), tmp_path / "a.tar", tmp_path).value
    assert [(e["type"], bytes.fromhex(e["link"])) for e in entries["entries"]] == \
        [("char", b""), ("file", b""), ("symlink", b"target")]
    # unar: a FIFO named `.` it failed to extract, and a device it listed.
    (tmp_path / "errors").write_text(".  (0 B)... Failed! (Opening file failed)\n"
                                     "Extraction to directory \"x\" failed (1 file failed.)\n")
    (tmp_path / "status").write_text("1\n")
    lsar = {"lsarContents": [{"XADFileName": "dev", "XADIsCharacterDevice": 1},
                             {"XADFileName": ".", "XADIsFIFO": 1},
                             {"XADFileName": "f"}]}
    entries = registry._unar(_completed(json.dumps(lsar)), tmp_path / "a.tar", tmp_path).value
    assert [e["type"] for e in entries["entries"]] == ["char", "fifo", "file"]
    # Any other failure is a rejection.
    (tmp_path / "errors").write_text("f  (3 B)... Failed! (Wrong checksum)\n")
    with pytest.raises(ValueError, match="checksum"):
        registry._unar(_completed(json.dumps(lsar)), tmp_path / "a.tar", tmp_path)


def test_gnu_tar_collisions_on_dot_names_are_not_rejections(tmp_path):
    (tmp_path / "x" / "d").mkdir(parents=True)
    (tmp_path / "status").write_text("2\n")
    (tmp_path / "errors").write_text(
        "tar: d/.: Cannot create symlink to 'target': File exists\n"
        "tar: Exiting with failure status due to previous errors\n")
    (tmp_path / "verbose").write_text(
        "drwxr-xr-x 0/0 0 2020-01-01 00:00 d/\nlrwxrwxrwx 0/0 0 2020-01-01 00:00 d/. -> target\n")
    outcome = registry._gnu_tar(_completed("d/\nd/.\n"), tmp_path / "a.tar", tmp_path)
    assert [(e["type"], bytes.fromhex(e["link"])) for e in outcome.value["entries"]] == \
        [("dir", b""), ("symlink", b"target")]
    (tmp_path / "errors").write_text("tar: f: Cannot open: Permission denied\n")
    with pytest.raises(ValueError, match="Permission"):
        registry._gnu_tar(_completed("d/\nd/.\n"), tmp_path / "a.tar", tmp_path)


# XML ------------------------------------------------------------------------------------------


ROXML_INPUTS = [
    "﻿<?xml version='1.0' encoding='UTF-16'?><r>é</r>".encode("utf-16-le"),
    "<?xml version='1.0' encoding='UTF-16'?><r>é</r>".encode("utf-16-be"),
    b"<?xml version='1.0' encoding='ISO-8859-1'?><r>\xe9\x80</r>",
    b"<?xml version='1.0' encoding='US-ASCII'?><r>a</r>",
    b"<!DOCTYPE r [<!-- c --><?p d?><!ENTITY e 'x>y'>]><!-- after --><r>&e;</r>",
]


def test_roxmltree_reads_utf16_and_8_bit_encodings_and_leaves_the_dtd_out():
    # As Expat reads them: UTF-16 with and without a byte-order mark, ISO-8859-1 (0x80 is
    # U+0080, not windows-1252's euro sign), US-ASCII, and a DOCTYPE whose internal subset
    # holds a comment and a PI, which are not document nodes.
    comparator = registry.comparator("xml")
    outcomes = decode("xml", "rust-roxmltree", ROXML_INPUTS)
    references = decode("xml", "expat", ROXML_INPUTS)
    for raw, outcome, reference in zip(ROXML_INPUTS, outcomes, references):
        assert outcome.kind == reference.kind == OK, (raw, outcome, reference)
        assert comparator.agree(outcome.value, reference.value, raw), raw
    ascii_outcome = decode("xml", "rust-roxmltree",
                           [b"<?xml version='1.0' encoding='US-ASCII'?><r>\xe9</r>"])[0]
    assert ascii_outcome.kind == REJECT


# WAVE and images ------------------------------------------------------------------------------


def _wav(format_tag: int, sub_format: int | None, bits: int = 8) -> bytes:
    fmt = struct.pack("<HHIIHH", format_tag, 1, 8000, 8000 * bits // 8, bits // 8, bits)
    if sub_format is not None:
        guid = struct.pack("<H", sub_format) + bytes.fromhex("000000001000800000aa00389b71")
        fmt += struct.pack("<HHI", 22, bits, 0) + guid
    data = bytes(range(4))
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack(
        "<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body


def test_go_audio_rejects_an_extensible_file_that_is_not_pcm():
    outcomes = decode("wave", "go-audio/wav", [_wav(0xFFFE, 6), _wav(0xFFFE, 1)], "wav")
    assert outcomes[0].kind == REJECT and "SubFormat" in outcomes[0].detail
    assert outcomes[1].kind == OK


def test_tga_16_bit_colour_maps_compare_at_their_stored_width():
    header = bytes([0, 1, 9, 0, 0, 2, 0, 16, 0, 0, 0, 0, 1, 0, 1, 0, 8, 0])
    assert registry._tga_native(header) == (5, 5, 5, 1)
    assert registry._tga_native(header[:7] + b"\x18" + header[8:]) == "8"
    comparator = registry.comparator("tga")
    replicated = {"w": 1, "h": 1, "bits": 8, "rgba": [33, 255, 0, 255]}
    shifted = {"w": 1, "h": 1, "bits": 8, "rgba": [32, 248, 0, 255]}
    assert comparator.agree(replicated, shifted, header)


def test_gd_alpha_compares_at_7_bits():
    comparator = registry.comparator("tga")
    raw = bytes([0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 32, 8])
    gd = {"w": 1, "h": 1, "bits": 8, "rgba": [1, 2, 3, 187], "alpha_bits": 7}
    other = {"w": 1, "h": 1, "bits": 8, "rgba": [1, 2, 3, 186]}
    assert comparator.agree(gd, other, raw) and not comparator.agree(
        {**other, "rgba": [1, 2, 3, 187]}, other, raw)
    assert not comparator.agree({**gd, "rgba": [1, 2, 3, 180]}, other, raw)


def _rle8(width: int, height: int, stream: bytes) -> bytes:
    palette = bytes([0, 0, 0, 0, 0, 0, 255, 0])
    info = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 8, 1, len(stream), 0, 0, 2, 0)
    offset = 14 + len(info) + len(palette)
    return b"BM" + struct.pack("<IHHI", offset + len(stream), 0, 0, offset) + info + palette \
        + stream


def test_bmp_rle_pixels_the_stream_skips_are_not_compared():
    # 3x2, bottom-up: row 0 (the bottom one) gets one pixel, a delta skips to row 1, x 2.
    raw = _rle8(3, 2, bytes([1, 1, 0, 2, 1, 1, 1, 1, 0, 1]))
    assert registry._bmp_written(raw) == [False, False, True, True, False, False]
    comparator = registry.comparator("bmp")
    red, black, clear = [255, 0, 0, 255], [0, 0, 0, 255], [0, 0, 0, 0]
    a = {"w": 3, "h": 2, "bits": 8, "rgba": black + black + red + red + black + black}
    b = {"w": 3, "h": 2, "bits": 8, "rgba": clear + clear + red + red + clear + clear}
    assert comparator.agree(a, b, raw)
    assert not comparator.agree(a, {**b, "rgba": clear + clear + black + red + clear + clear},
                                raw)
    assert registry._bmp_written(raw[:30] + b"\x00\x00\x00\x00" + raw[34:]) is None
