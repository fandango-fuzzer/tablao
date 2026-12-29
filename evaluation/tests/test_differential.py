"""The differential harness: batch execution, comparison, normalization, adapters.

The core tests use small Python stand-ins for drivers, so they need none of the external
implementations. The adapter tests at the end run whatever implementations are installed
on a few known-valid inputs and skip the ones that are missing.
"""
from __future__ import annotations

import io
import os
import struct
import subprocess
import sys
import tarfile
import zlib
from pathlib import Path

import pytest

from harness.differential import core, registry, values
from harness.differential.core import (
    CRASH, OK, REJECT, SANITIZER, TIMEOUT, BatchDriver, Comparator, Outcome, PerInput,
    classify, compare, sanitizer_summary,
)

ROOT = Path(__file__).resolve().parents[1]

# A stand-in driver: decodes each file as text and behaves according to its content. Crashes
# end in _exit, as the real drivers' handlers do (drivers/crash.h): os.abort() would raise a
# macOS crash report and a dialog.
FAKE_DRIVER = r'''
import os, sys, time
for index, path in enumerate(sys.argv[1:]):
    text = open(path, "rb").read().decode()
    if text == "crash":
        os._exit(134)
    if text == "segv":
        sys.stderr.write("diff-driver: fatal signal 11\n")
        sys.stderr.flush()
        os._exit(139)
    if text == "hang":
        time.sleep(60)
    if text == "asan":
        sys.stderr.write("==1==ERROR: AddressSanitizer: heap-buffer-overflow on address "
                         "0x602000000011\nSUMMARY: AddressSanitizer: heap-buffer-overflow "
                         "/src/lib/decode.c:42:7 in read_row\n")
        sys.stderr.flush()
        os._exit(1)
    if text.startswith("bad"):
        print(f"{index}\treject\tno good", flush=True)
    elif text == "panic":
        print(f"{index}\tcrash\tgo panic: index out of range", flush=True)
    else:
        print(f'{index}\tok\t{{"text": "{text}"}}', flush=True)
'''


@pytest.fixture
def fake(tmp_path):
    script = tmp_path / "fake_driver.py"
    script.write_text(FAKE_DRIVER)
    return BatchDriver("fake", "1", "Python", [sys.executable, script], timeout=2.0,
                       startup=5.0, batch=50)


def test_line_protocol_parses_every_kind():
    assert core._parse_line(b'3\tok\t{"a": 1}\n') == (3, Outcome(OK, {"a": 1}))
    assert core._parse_line(b"0\treject\tbad header\n") == (0, Outcome(REJECT, detail="bad header"))
    assert core._parse_line(b"1\tcrash\tpanic\n")[1].kind == CRASH
    assert core._parse_line(b"2\tok\tnot json\n")[1].kind == CRASH
    assert core._parse_line(b"warning: something\n") is None


def test_sanitizer_summary_drops_paths_and_addresses():
    report = ("==7==ERROR: AddressSanitizer: SEGV on unknown address 0x000000000010\n"
              "SUMMARY: AddressSanitizer: SEGV /a/b/c/spng.c:1234:5 in spng__inflate\n")
    assert sanitizer_summary(report) == \
        "SUMMARY: AddressSanitizer: SEGV spng.c:1234:5 in spng__inflate"
    ubsan = "x.c:10:3: runtime error: shift exponent 32 is too large\n"
    assert "runtime error: shift exponent" in sanitizer_summary(ubsan)
    assert sanitizer_summary("all fine\n") is None


def test_batch_driver_gives_each_input_its_own_outcome(fake):
    inputs = [b"one", b"bad1", b"crash", b"two", b"panic", b"asan", b"three", b"hang", b"four",
              b"segv", b"five"]
    outcomes = fake.run(inputs, "txt")
    kinds = [outcome.kind for outcome in outcomes]
    assert kinds == [OK, REJECT, CRASH, OK, CRASH, SANITIZER, OK, TIMEOUT, OK, CRASH, OK]
    assert outcomes[0].value == {"text": "one"}
    assert outcomes[8].value == {"text": "four"}
    assert outcomes[2].detail.startswith("exit 134")
    assert "heap-buffer-overflow decode.c:42:7 in read_row" in outcomes[5].detail
    assert outcomes[9].detail == "signal 11"


def test_drivers_run_with_sanitizers_that_exit_instead_of_aborting():
    assert "abort_on_error=0" in core.SANITIZER_ENV["ASAN_OPTIONS"]
    assert "abort_on_error=0" in core.SANITIZER_ENV["UBSAN_OPTIONS"]
    assert "allow_user_segv_handler=0" in core.SANITIZER_ENV["ASAN_OPTIONS"]


def test_batch_driver_splits_long_batches(fake):
    inputs = [f"x{i}".encode() for i in range(120)]
    outcomes = fake.run(inputs, "txt")
    assert [o.value["text"] for o in outcomes] == [f"x{i}" for i in range(120)]


def test_batch_driver_normalizes_and_contains_normalizer_errors(tmp_path, fake):
    fake.normalize = lambda value: value["text"].upper() if value["text"] != "odd" else 1 / 0
    outcomes = fake.run([b"abc", b"odd"], "txt")
    assert outcomes[0] == Outcome(OK, "ABC")
    assert outcomes[1].kind == CRASH and "normalize" in outcomes[1].detail


def test_missing_driver_is_unavailable(tmp_path):
    driver = BatchDriver("none", "0", "C", [tmp_path / "does-not-exist"])
    assert not driver.available()


def test_per_input_tool_maps_exit_status_and_timeouts(tmp_path):
    def argv(path, workdir):
        return [sys.executable, "-c",
                "import sys, time\n"
                "data = open(sys.argv[1], 'rb').read()\n"
                "if data == b'slow': time.sleep(30)\n"
                "sys.exit(3 if data == b'no' else 0)", str(path)]

    def parse(completed, path, workdir):
        if completed.returncode:
            raise ValueError(f"exit {completed.returncode}")
        return Outcome(OK, path.read_bytes().decode())

    tool = PerInput("tool", "1", "Python", sys.executable, argv, parse, timeout=2.0)
    outcomes = tool.run([b"yes", b"no", b"slow"], "bin")
    assert [o.kind for o in outcomes] == [OK, REJECT, TIMEOUT]
    assert outcomes[0].value == "yes"


# Comparison -----------------------------------------------------------------------------------


def outcomes(**kinds):
    result = {}
    for name, spec in kinds.items():
        result[name] = spec if isinstance(spec, Outcome) else Outcome(OK, spec)
    return result


def test_unanimous_inputs_have_no_signature():
    verdict = compare(outcomes(a=1, b=1, c=1), b"", Comparator())
    assert verdict.dissent == () and verdict.signature == ""


def test_minority_value_and_rejection_dissent():
    verdict = compare(outcomes(a=1, b=1, c=2, d=Outcome(REJECT, detail="x")), b"",
                      Comparator(explain=lambda r, o, raw: f"{r}->{o}"))
    assert verdict.majority == ("a", "b") and verdict.majority_kind == OK
    assert verdict.dissent == (("c", "1->2"), ("d", REJECT))
    assert not verdict.tie


def test_failures_always_dissent_and_sanitizer_detail_is_kept():
    verdict = compare(outcomes(a=1, b=Outcome(SANITIZER, detail="SUMMARY: heap"),
                               c=Outcome(TIMEOUT)), b"", Comparator())
    assert verdict.majority == ("a",)
    assert dict(verdict.dissent) == {"b": "sanitizer [SUMMARY: heap]", "c": TIMEOUT}


def test_crash_signatures_keep_the_kind_of_crash_but_not_varying_numbers():
    one = compare(outcomes(a=1, b=1, c=Outcome(CRASH, detail="go panic: index 5 out of range")),
                  b"", Comparator())
    two = compare(outcomes(a=2, b=2, c=Outcome(CRASH, detail="go panic: index 9 out of range")),
                  b"", Comparator())
    assert one.signature == two.signature == "c: crash [go panic: index # out of range]"
    signal = compare(outcomes(a=1, b=1, c=Outcome(CRASH, detail="signal 11")), b"", Comparator())
    assert signal.signature == "c: crash [signal 11]"


def test_rejecting_majority_turns_acceptance_into_dissent():
    verdict = compare(outcomes(a=Outcome(REJECT), b=Outcome(REJECT), c=5), b"", Comparator())
    assert verdict.majority_kind == REJECT and verdict.dissent == (("c", "accepts"),)


def test_ties_prefer_values_over_rejections_and_are_marked():
    verdict = compare(outcomes(a=1, b=Outcome(REJECT)), b"", Comparator())
    assert verdict.majority == ("a",) and verdict.tie
    assert verdict.signature == "b: reject (tie)"


def test_agreement_relation_can_be_tolerant():
    near = Comparator(agree=lambda x, y, raw: abs(x - y) <= 1)
    verdict = compare(outcomes(a=10, b=11, c=10, d=20), b"", near)
    assert verdict.majority == ("a", "b", "c")
    assert [name for name, _ in verdict.dissent] == ["d"]


def test_classify_deduplicates_by_signature_and_picks_the_smallest_example():
    results = {
        b"long input": outcomes(a=1, b=1, c=2),
        b"short": outcomes(a=3, b=3, c=4),
        b"zz": outcomes(a=1, b=1, c=1),
        b"q": outcomes(a=1, b=Outcome(REJECT), c=1),
    }
    classes, verdicts = classify(results, Comparator())
    assert [(c.signature, len(c.inputs)) for c in classes] == [("c: value", 2), ("b: reject", 1)]
    assert classes[0].example() == b"short"
    assert verdicts[b"zz"].dissent == ()


# Normalization --------------------------------------------------------------------------------


def image(width, height, channels, bits, samples):
    data = (struct.pack(f">{len(samples)}H", *samples) if bits == 16 else bytes(samples))
    return values.normalize_image({"w": width, "h": height, "c": channels, "bits": bits,
                                   "data": data.hex()})


def test_images_expand_to_rgba():
    assert image(1, 1, 1, 8, [7])["rgba"] == [7, 7, 7, 255]
    assert image(1, 1, 2, 8, [7, 9])["rgba"] == [7, 7, 7, 9]
    assert image(1, 1, 3, 16, [1, 2, 3])["rgba"] == [1, 2, 3, 65535]
    with pytest.raises(ValueError):
        image(2, 1, 3, 8, [1, 2, 3])


def test_image_agreement_respects_the_source_depth():
    eight = values.image_comparator(lambda raw: "8")
    deep = values.image_comparator(lambda raw: "16")
    a = image(1, 1, 4, 8, [10, 20, 30, 255])
    widened = image(1, 1, 4, 16, [10 * 257, 20 * 257, 30 * 257, 65535])
    off_by_one = image(1, 1, 4, 8, [11, 20, 30, 255])
    assert eight.agree(a, widened, b"")
    assert not eight.agree(a, off_by_one, b"")
    assert deep.agree(a, off_by_one, b"")
    exact = image(1, 1, 1, 16, [1000])
    nearly = image(1, 1, 1, 16, [1001])
    assert not deep.agree(exact, nearly, b"")
    assert deep.explain(exact, nearly, b"") == "16-bit samples"



def test_channels_stored_with_fewer_bits_compare_at_their_stored_width():
    # A 16-bit 565 BMP pixel: green has 6 bits, red and blue 5, no alpha.
    narrow = values.image_comparator(lambda raw: (5, 6, 5, 8))
    shifted = image(1, 1, 3, 8, [31 << 3, 63 << 2, 31 << 3])        # 248, 252, 248
    replicated = image(1, 1, 3, 8, [255, 255, 255])                 # bit replication
    one_step_lower = image(1, 1, 3, 8, [30 << 3, 63 << 2, 31 << 3])  # red 30 of 31
    assert narrow.agree(shifted, replicated, b"")
    assert not narrow.agree(shifted, one_step_lower, b"")
    assert narrow.explain(shifted, one_step_lower, b"") == "pixels"
    # 8-bit files stay exact.
    eight = values.image_comparator(lambda raw: "8")
    assert not eight.agree(shifted, replicated, b"")


def test_a_value_without_alpha_never_merges_groups_that_differ_in_alpha():
    compare_images = values.image_comparator(lambda raw: "8")
    opaque = image(1, 1, 4, 8, [10, 20, 30, 255])
    translucent = image(1, 1, 4, 8, [10, 20, 30, 0x80])
    no_alpha = values.without_alpha(image(1, 1, 3, 8, [10, 20, 30]))
    other_colour = values.without_alpha(image(1, 1, 3, 8, [99, 20, 30]))
    verdict = compare(outcomes(a=opaque, b=opaque, c=translucent, d=translucent, e=translucent,
                               ppm=no_alpha), b"", compare_images)
    # The colour-only value joins the largest group it agrees with; the alpha split stays.
    assert verdict.majority == ("c", "d", "e", "ppm")
    assert dict(verdict.dissent) == {"a": "alpha", "b": "alpha"}
    verdict = compare(outcomes(a=opaque, b=opaque, ppm=other_colour), b"", compare_images)
    assert dict(verdict.dissent) == {"ppm": "pixels"}


def test_image_explanations():
    compare_images = values.image_comparator(lambda raw: "8")
    top_bottom = image(1, 2, 3, 8, [1, 2, 3, 4, 5, 6])
    assert compare_images.explain(top_bottom, image(1, 2, 3, 8, [4, 5, 6, 1, 2, 3]), b"") == \
        "rows flipped"
    assert compare_images.explain(top_bottom, image(1, 2, 3, 8, [3, 2, 1, 6, 5, 4]), b"") == \
        "red and blue swapped"
    transparent = image(1, 2, 4, 8, [1, 2, 3, 0, 4, 5, 6, 0])
    assert compare_images.explain(top_bottom, transparent, b"") == "alpha"
    assert compare_images.explain(top_bottom, image(2, 1, 3, 8, [1, 2, 3, 4, 5, 6]), b"") == \
        "dimensions"
    assert compare_images.explain(top_bottom, image(1, 2, 3, 8, [9, 2, 3, 4, 5, 6]), b"") == \
        "pixels"


def test_trees_normalize_integers_nan_bignums_and_map_order():
    nan_a = struct.pack(">d", float("nan")).hex()
    nan_b = "7ff8000000000001"
    assert values.normalize_tree({"float": nan_a}) == values.normalize_tree({"float": nan_b})
    assert values.normalize_tree({"int": "007"}) == {"int": "7"}
    bignum = {"tag": "2", "item": {"bytes": "010000000000000000"}}
    assert values.normalize_tree(bignum) == {"int": str(1 << 64)}
    negative = {"tag": "3", "item": {"bytes": "00"}}
    assert values.normalize_tree(negative) == {"int": "-1"}
    one = {"map": [[{"int": "2"}, {"null": True}], [{"int": "1"}, {"bool": True}]]}
    two = {"map": [[{"int": "1"}, {"bool": True}], [{"int": "2"}, {"null": True}]]}
    assert values.normalize_tree(one) == values.normalize_tree(two)


def test_tree_explanation_names_the_differing_kind():
    explain = values.tree_comparator().explain
    a = {"array": [{"int": "1"}, {"null": True}]}
    b = {"array": [{"int": "1"}, {"undefined": True}]}
    assert explain(a, b, b"") == "array.kind"
    assert explain(a, {"array": [{"int": "2"}, {"null": True}]}, b"") == "array.int"


def hexed(text):
    return text.encode().hex()


def test_archive_normalization():
    listing = {"entries": [{"name": hexed("./f/"), "type": "dir", "size": 512, "data": ""},
                           {"name": hexed("f/a"), "type": "file", "size": 3,
                            "data": b"abc".hex()}]}
    normalized = values.normalize_archive(listing)
    assert normalized["entries"][0] == {"name": "f", "type": "dir", "size": 0}
    assert normalized["entries"][1]["sha256"].startswith("ba7816bf")


def test_json_numbers_and_duplicate_names():
    normalize = values.normalize_json
    assert normalize({"number": "1E2"}) == normalize({"number": "100"}) == {"int": "100"}
    assert normalize({"number": "0.1"}) == normalize({"number": "0.10000000000000001"})
    assert normalize({"number": "1e400"}) == {"float": "inf"}
    big = "123456789012345678901234567890"
    assert normalize({"number": big}) == normalize({"number": "1.2345678901234568e+29"})
    first = {"object": [["61", {"number": "1"}], ["62", {"null": True}], ["61", {"number": "2"}]]}
    last = {"object": [["62", {"null": True}], ["61", {"number": "2"}]]}
    assert normalize(first) == normalize(last)


# Registry and adapters ------------------------------------------------------------------------


def test_netpbm_output_parser():
    assert registry.parse_netpbm(b"P5\n2 1\n255\n\x01\x02") == \
        {"w": 2, "h": 1, "c": 1, "bits": 8, "data": "0102"}
    pam = b"P7\nWIDTH 1\nHEIGHT 1\nDEPTH 4\nMAXVAL 65535\nTUPLTYPE RGB_ALPHA\nENDHDR\n" + \
        bytes(range(8))
    assert registry.parse_netpbm(pam)["data"] == bytes(range(8)).hex()
    assert registry.parse_netpbm(b"P4\n3 1\n\xa0")["data"] == "00ff00"
    scaled = registry.parse_netpbm(b"P5\n# comment\n1 1\n15\n\x0f")
    assert scaled == {"w": 1, "h": 1, "c": 1, "bits": 8, "data": "ff"}
    # ImageMagick writes a TGA image ID as a comment of any bytes, with `#` after a CR or LF.
    commented = (b"P7\n#\x07\xba\x15\r#\n#ENDHDR\nWIDTH 1\nHEIGHT 1\nDEPTH 1\nMAXVAL 255\n"
                 b"TUPLTYPE GRAYSCALE\nENDHDR\n\x2a")
    assert registry.parse_netpbm(commented) == {"w": 1, "h": 1, "c": 1, "bits": 8, "data": "2a"}
    with pytest.raises(ValueError):
        registry.parse_netpbm(b"P7\nWIDTH 1\nHEIGHT 1\n")


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no FIFOs here")
def test_extracted_special_files_have_their_kind(tmp_path):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f").write_bytes(b"abc")
    os.mkfifo(tmp_path / "p")
    walked = registry._walk_extracted(tmp_path, ["d/", "d/f", "p"])
    assert [(e["type"], e["size"]) for e in walked["entries"]] == \
        [("dir", 0), ("file", 3), ("fifo", 0)]
    assert values.normalize_archive(walked)["entries"][2] == {"name": "p", "type": "fifo",
                                                               "size": 0}
    with pytest.raises(ValueError, match="not extracted"):
        registry._walk_extracted(tmp_path, ["missing"])


def test_gnu_tar_lists_the_devices_the_system_cannot_create(tmp_path):
    def parse(status: int, errors: str, verbose: str, listing: str):
        (tmp_path / "x").mkdir(exist_ok=True)
        (tmp_path / "status").write_text(f"{status}\n")
        (tmp_path / "errors").write_text(errors)
        (tmp_path / "verbose").write_text(verbose)
        completed = subprocess.CompletedProcess([], 0, listing.encode(), b"")
        return registry._gnu_tar(completed, tmp_path / "a.tar", tmp_path)

    (tmp_path / "x" / "f").parent.mkdir()
    (tmp_path / "x" / "f").write_bytes(b"abc")
    failed = "tar: Exiting with failure status due to previous errors\n"
    verbose = "-rw-r--r-- 0/0 3 2020-01-01 00:00 f\ncrw-r--r-- 0/0 5000,1 2020-01-01 00:00 d\n"
    outcome = parse(2, "tar: d: Cannot mknod: Invalid argument\n" + failed, verbose, "f\nd\n")
    assert [(e["type"], e["size"]) for e in outcome.value["entries"]] == \
        [("file", 3), ("char", 0)]
    # Homebrew's gtar, run by its path, names itself by that path.
    gtar = "/opt/homebrew/bin/gtar"
    outcome = parse(2, f"{gtar}: d: Cannot mknod: Operation not permitted\n{gtar}"
                       f": Exiting with failure status due to previous errors\n", verbose,
                    "f\nd\n")
    assert [e["type"] for e in outcome.value["entries"]] == ["file", "char"]
    with pytest.raises(ValueError, match="out of range"):
        parse(2, "tar: d: Cannot mknod: Invalid argument\n"
              "tar: Extended header uid=4294967296 is out of range 0..4294967295\n" + failed,
              verbose, "f\nd\n")
    with pytest.raises(ValueError, match="not extracted"):
        parse(0, "", verbose, "f\nd\n")


@pytest.mark.parametrize("name", registry.LISTED_FORMATS)
def test_every_listed_format_has_three_or_more_adapters(name):
    adapters = registry.implementations(name)
    assert len(adapters) >= 3
    assert len({a.name for a in adapters}) == len(adapters)
    assert registry.comparator(name) is not None


def _png(colour: int, pixel: bytes) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (len(data).to_bytes(4, "big") + kind + data
                + zlib.crc32(kind + data).to_bytes(4, "big"))
    header = struct.pack(">IIBBBBB", 1, 1, 8, colour, 0, 0, 0)
    palette = chunk(b"PLTE", b"\x10\x20\x30") if colour == 3 else b""
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + palette
            + chunk(b"IDAT", zlib.compress(b"\x00" + pixel)) + chunk(b"IEND", b""))


def test_pypng_reads_the_stored_samples_of_an_sbit_image():
    pypng = next(i for i in registry.implementations("png") if i.name == "pypng")
    if not pypng.available():
        pytest.skip("pypng is not installed (harness/differential/build.sh)")

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (len(data).to_bytes(4, "big") + kind + data
                + zlib.crc32(kind + data).to_bytes(4, "big"))

    def png(depth: int, colour: int, sbit: bytes, pixel: bytes) -> bytes:
        header = struct.pack(">IIBBBBB", 1, 1, depth, colour, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"sBIT", sbit)
                + chunk(b"IDAT", zlib.compress(b"\x00" + pixel)) + chunk(b"IEND", b""))

    rgb, grey = png(8, 2, b"\x05\x05\x05", b"\x81\x42\x23"), png(16, 0, b"\x0c", b"\x12\x34")
    outcomes = pypng.run([rgb, grey], "png")
    assert outcomes[0].kind == OK and outcomes[0].value["rgba"] == [0x81, 0x42, 0x23, 255]
    # pypng's own sBIT path fails on 16-bit grey (it assigns a list to an array slice): a
    # pypng defect, which stays its outcome.
    assert outcomes[1].kind == core.CRASH and "TypeError" in outcomes[1].detail


def _tar() -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        info = tarfile.TarInfo("f")
        info.size = 3
        archive.addfile(info, io.BytesIO(b"abc"))
    return buffer.getvalue()


KNOWN = {
    "png": [_png(0, b"\x80"), _png(2, b"\x01\x02\x03"), _png(3, b"\x00"),
            _png(6, b"\x01\x02\x03\x04")],
    "cbor": [b"\x83\x01\x02\x03", b"\xa1\x61a\xf5"],
    "tar": [_tar()],
}


def _adapters():
    for name, inputs in KNOWN.items():
        for adapter in registry.implementations(name):
            yield pytest.param(name, adapter, inputs, id=f"{name}-{adapter.name}")


@pytest.mark.parametrize("name,adapter,inputs", list(_adapters()))
def test_installed_adapters_decode_known_valid_inputs(name, adapter, inputs):
    if not adapter.available():
        pytest.skip(f"{adapter.name} is not installed (harness/differential/build.sh)")
    outcomes = adapter.run(inputs, name)
    assert [o.kind for o in outcomes] == [OK] * len(inputs), outcomes
    reference = {
        "png": None,
        "cbor": [{"array": [{"int": "1"}, {"int": "2"}, {"int": "3"}]},
                 {"map": [[{"text": "61"}, {"bool": True}]]}],
    }.get(name)
    if reference is not None:
        assert [o.value for o in outcomes] == reference
    if name == "png":
        assert outcomes[0].value["rgba"][:4] in ([128, 128, 128, 255],
                                                 [128 * 257] * 3 + [65535])
    if name == "tar":
        assert outcomes[0].value["entries"][0]["name"] == "f"
