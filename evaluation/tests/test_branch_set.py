"""The covered-branch set and the hit counts read from a full llvm-cov export, and their
agreement with _measure."""

import os
import struct
import zlib
from collections import Counter
from pathlib import Path

import pytest

from harness.c_coverage import Branch, _export_branches, _export_counts, afl_bucket

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "/repo/csubjects/demo/parser.c"
HEADER = "/repo/csubjects/demo/util.h"


def branch(line, column, true_count, false_count, file_id=0):
    return [line, column, line, column + 5, true_count, false_count, file_id, 0, 4]


def export(functions, files=(SOURCE, HEADER)):
    return {"data": [{"files": [{"filename": name} for name in files],
                      "functions": functions, "totals": {}}]}


def test_sides_macros_and_scope():
    functions = [
        {   # A branch with one side taken, and a macro expanded at 12:3 with a branch inside.
            "name": "parse", "filenames": [SOURCE, HEADER],
            "regions": [[12, 3, 12, 9, 4, 0, 1, 1]],
            "branches": [branch(10, 7, 3, 0), branch(40, 5, 0, 4, file_id=1)],
        },
        {   # The conditions of an assert() argument are all mapped to the macro's name.
            "name": "parser.c:check", "filenames": [SOURCE],
            "regions": [], "branches": [[20, 4, 20, 4, 2, 2, 0, 0, 4], [20, 4, 20, 4, 2, 0, 0, 0, 4]],
        },
        {   # The harness is outside the scope.
            "name": "main", "filenames": ["/repo/csubjects/demo/harness.c"],
            "regions": [], "branches": [branch(1, 1, 1, 1)],
        },
    ]
    covered = _export_branches(export(functions), root="/repo")
    assert covered == {
        Branch("csubjects/demo/parser.c", 10, 7, True, "", 0, "parse"),
        Branch("csubjects/demo/util.h", 40, 5, False, "csubjects/demo/parser.c:12:3", 0, "parse"),
        Branch("csubjects/demo/parser.c", 20, 4, True, "", 0, "check"),
        Branch("csubjects/demo/parser.c", 20, 4, False, "", 0, "check"),
        Branch("csubjects/demo/parser.c", 20, 4, True, "", 1, "check"),
    }


def test_a_header_function_in_two_units_is_merged_by_position():
    functions = [
        {"name": f"{unit}:read_u16", "filenames": [HEADER], "regions": [],
         "branches": [branch(5, 9, *counts)]}
        for unit, counts in (("a.c", (1, 0)), ("b.c", (0, 1)), ("c.c", (0, 0)))
    ]
    covered = _export_branches(export(functions), root="/repo")
    assert covered == {Branch("csubjects/demo/util.h", 5, 9, True, "", 0, "read_u16"),
                       Branch("csubjects/demo/util.h", 5, 9, False, "", 0, "read_u16")}


def test_the_instantiations_of_an_included_file_are_merged_by_position():
    # expat's xmltok.c includes xmltok_impl.c once per encoding: the functions start at one
    # position, and each has a second file no expansion region expands. The first such file
    # is the main one, as llvm-cov chooses it.
    impl = "/repo/csubjects/demo/impl.c"
    functions = [
        {"name": f"parser.c:{prefix}_scan", "filenames": [impl, SOURCE, impl],
         "regions": [[30, 1, 60, 2, 1, 0, 0, 0], [31, 5, 31, 9, 1, 0, 1, 1]],
         "branches": [branch(33, 7, *counts), branch(50, 3, 1, 0, file_id=2)]}
        for prefix, counts in (("normal", (1, 0)), ("little2", (0, 1)), ("big2", (0, 0)))
    ]
    covered = _export_branches(export(functions, files=(SOURCE, impl)), root="/repo")
    assert covered == {Branch("csubjects/demo/impl.c", 33, 7, True, "", 0, "big2_scan"),
                       Branch("csubjects/demo/impl.c", 33, 7, False, "", 0, "big2_scan"),
                       Branch("csubjects/demo/impl.c", 50, 3, True, "", 0, "big2_scan")}


def test_hit_counts_are_summed_over_the_instantiations():
    # A header function in three units: the first side is taken once in a.c and twice in b.c,
    # the second five times in b.c; the branch at line 7 is never taken. A count of zero
    # keeps the side, and the set is the sides with a count.
    functions = [
        {"name": f"{unit}:read_u16", "filenames": [HEADER], "regions": [],
         "branches": [branch(5, 9, *counts), branch(7, 2, 0, 0)]}
        for unit, counts in (("a.c", (1, 0)), ("b.c", (2, 5)), ("c.c", (0, 0)))
    ]
    counts = _export_counts(export(functions), root="/repo")

    def side(line, column, outcome):
        return Branch("csubjects/demo/util.h", line, column, outcome, "", 0, "read_u16")

    assert dict(counts) == {side(5, 9, True): 3, side(5, 9, False): 5, side(7, 2, True): 0,
                            side(7, 2, False): 0}
    assert _export_branches(export(functions), root="/repo") == {side(5, 9, True),
                                                                 side(5, 9, False)}


def test_afl_buckets_of_hit_counts():
    edges = {1: 0, 2: 1, 3: 2, 4: 3, 7: 3, 8: 4, 15: 4, 16: 5, 31: 5, 32: 6, 127: 6, 128: 7,
             10 ** 9: 7}
    assert {count: afl_bucket(count) for count in edges} == edges
    with pytest.raises(ValueError):
        afl_bucket(0)


def _chunk(kind: bytes, data: bytes) -> bytes:
    return len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")


def _png(colour: int, depth: int) -> bytes:
    """A 2x2 PNG of one colour type and bit depth, palette included for colour type 3."""
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    row = b"\x00" + bytes(-(-2 * channels * depth // 8))
    ihdr = struct.pack(">IIBBBBB", 2, 2, depth, colour, 0, 0, 0)
    palette = _chunk(b"PLTE", bytes(3 * 2)) if colour == 3 else b""
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + palette
            + _chunk(b"IDAT", zlib.compress(row * 2)) + _chunk(b"IEND", b""))


@pytest.mark.skipif(not os.access(ROOT / "csubjects/png/png_harness", os.X_OK),
                    reason="instrumented PNG harness not built (scripts/build_parsers.sh)")
def test_png_set_size_equals_measured_branches():
    from harness import formats

    spec = formats.load("png")
    suite = [_png(colour, depth) for colour, depth in
             ((0, 1), (0, 8), (0, 16), (2, 8), (2, 16), (3, 1), (3, 8), (4, 8), (4, 16), (6, 8),
              (6, 16), (0, 4))]
    covered = spec.branch_set(suite)
    assert len(covered) == spec.measure(suite)["branches"] > 0
    assert all(b.file == "csubjects/png/spng.c" for b in covered)
    # Coverage of a suite is the union of its inputs' coverage.
    halves = spec.branch_set(suite[:6]) | spec.branch_set(suite[6:])
    assert halves == covered


@pytest.mark.skipif(not os.access(ROOT / "csubjects/png/png_harness", os.X_OK),
                    reason="instrumented PNG harness not built (scripts/build_parsers.sh)")
def test_png_hit_counts_add_up_over_inputs():
    from harness import formats

    spec = formats.load("png")
    suite = [_png(colour, depth) for colour, depth in ((0, 1), (2, 8), (3, 8), (6, 16))]
    counts = spec.branch_counts(suite)
    assert {side for side, count in counts.items() if count} == spec.branch_set(suite)
    # A suite's hit counts are the sums of its inputs' (the merged profile adds them).
    assert +counts == sum((Counter(spec.branch_counts([raw])) for raw in suite), Counter())


def test_an_export_outside_the_source_scope_stops_the_measurement(tmp_path):
    # llvm-cov reports every file when the binary was built in another directory; the guard
    # turns that into an error instead of a larger count.
    from harness.c_coverage import scoped

    source = tmp_path / "csubjects" / "bmp" / "stb_image.h"
    elsewhere = "/elsewhere/csubjects/bmp/stb_image.h"
    with pytest.raises(RuntimeError, match="another directory"):
        scoped({"files": [{"filename": elsewhere}]}, str(source))
    tree = tmp_path / "csubjects" / "tar" / "libarchive"
    inside = {"files": [{"filename": str(tree / "archive_read.c")},
                        {"filename": str(tree / "sub" / "x.c")}]}
    assert scoped(inside, str(tree)) is inside
    assert scoped({"files": [{"filename": str(source)}]}, str(source))
