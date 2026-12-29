"""The specification-dependence stage on a tiny specification: variants, runs, verdicts."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import specrq  # noqa: E402

from harness import formats, specvariants, strict  # noqa: E402

TINY = "<start> ::= <kind> <size>\n<kind> ::= b'a' | b'b' | b'c'\n<size> ::= b'\\x01' | b'\\x02'\n"


def _valid(raw: bytes) -> bool:
    return len(raw) == 2 and raw[:1] in (b"a", b"b", b"c") and raw[1:] in (b"\x01", b"\x02")


@pytest.fixture
def tiny(tmp_path, monkeypatch):
    fan = tmp_path / "tiny.fan"
    fan.write_text(TINY)
    spec = SimpleNamespace(
        name="tiny", fan_path=fan, harness_dir="tiny", classes=("a", "b", "c"),
        valid=_valid, class_of=lambda raw: raw[:1].decode() if _valid(raw) else None,
        extension="bin", binary=None, harness_path=tmp_path / "missing_harness")
    monkeypatch.setattr(formats, "load", lambda name: spec)
    monkeypatch.setattr(strict, "must", lambda family, raw: [] if _valid(raw) else ["MUST x"])
    monkeypatch.setitem(specvariants.READERS, "tiny", lambda raw: raw[:1] in (b"a", b"b", b"c"))
    # Units run in this process, so that the fakes above apply.
    monkeypatch.setattr(specrq, "_spawn", lambda arguments, seed: specrq._unit_main(arguments))
    return spec


def test_plan_writes_the_variants_and_the_units_resume(tiny, tmp_path):
    campaign = tmp_path / "campaign"
    units = specrq.plan("tiny", campaign, [0], 20, 60.0, None, include_widening=True)
    directory = campaign / "specs" / "tiny"
    manifest = json.loads((directory / "variants.json").read_text())
    assert sorted(manifest["split_symbols"]) == ["<kind>", "<size>"]
    assert manifest["variants"]["membership"]["sha256"] == specvariants.sha256(
        (directory / "variants" / "membership.fan").read_text())
    kinds = [unit[0] for unit in units]
    assert kinds.count("widen") == 2 and kinds.count("control") == 1
    # The original's seed-0 run was made while planning: it is not planned again.
    runs = [Path(unit[2]).stem for unit in units if unit[0] == "run"]
    assert "original" not in runs and "membership" in runs
    original = json.loads((directory / "runs" / "original_seed0.json").read_text())
    assert len(original["labels"]) == 3 and len(original["signatures"]) == 3


def test_a_rewrite_run_and_a_widening_record_their_verdicts(tiny, tmp_path):
    campaign = tmp_path / "campaign"
    units = specrq.plan("tiny", campaign, [0], 20, 60.0, None, include_widening=True)
    chosen = [u for u in units if u[0] in ("widen", "control")
              or (u[0] == "run" and Path(u[2]).stem == "membership")]
    for unit in chosen:
        specrq._unit_main(unit)
    directory = campaign / "specs" / "tiny"
    membership = json.loads((directory / "runs" / "membership_seed0.json").read_text())
    assert sorted(membership["inference"]["lifted_symbols"]) == ["<kind>", "<size>"]
    assert len(membership["labels"]) == 3 and set(membership["labels"]) <= {"a", "b", "c"}
    widened = json.loads((directory / "widen" / "kind.json").read_text())
    measured = [r for r in widened["inputs"] if r["exercised"] and r["in_language"]]
    assert measured and all(r["rejected_standard"] and r["rejected_reader"] for r in measured)
    control = json.loads((directory / "widen" / "control.json").read_text())
    assert not any(r["rejected_standard"] for r in control["inputs"])
    assert specrq.plan("tiny", campaign, [0], 20, 60.0, None, include_widening=True) == [
        u for u in units if u not in chosen]


@pytest.mark.parametrize("damaged", ['{"inferred":', '{"inferred": null}',
                                     '{"inferred": 3, "error": "generation failed"}'])
def test_resume_retries_failed_and_truncated_rewrite_records(tiny, tmp_path, damaged):
    campaign = tmp_path / "campaign"
    units = specrq.plan("tiny", campaign, [0], 20, 60.0, None)
    membership = next(u for u in units if Path(u[2]).stem == "membership")
    specrq._unit_main(membership)
    assert membership not in specrq.plan("tiny", campaign, [0], 20, 60.0, None)
    directory = campaign / "specs/tiny/runs"
    (directory / "membership_seed0.json").write_text(damaged)
    (directory / "original_seed0.json").write_text(damaged)
    resumed = specrq.plan("tiny", campaign, [0], 20, 60.0, None)
    assert membership in resumed
    assert specrq._complete_run(directory / "original_seed0.json")


def test_failed_rewrite_keeps_diagnostics_and_reports_failure(tiny, tmp_path, monkeypatch):
    from harness import generation
    run = generation.collect(str(tiny.fan_path), "tablao", 0, 1.0, tiny.valid, target=3)
    failed = SimpleNamespace(**(vars(run) | {"error": "generation failed"}))
    monkeypatch.setattr(generation, "collect", lambda *args, **kwargs: failed)
    out = tmp_path / "failed.json"
    with pytest.raises(RuntimeError, match="rewrite run did not complete"):
        specrq.unit_run("tiny", tiny.fan_path, 0, 3, 1.0, None, out)
    assert json.loads(out.read_text())["error"]
    assert not specrq._complete_run(out)
