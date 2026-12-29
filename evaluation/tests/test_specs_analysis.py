"""The specification-dependence tables from synthetic stage records."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import specs_analysis as sa  # noqa: E402


def _run(path: Path, labels, classes, class_labels, signatures, inferred=None, lifted=()):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "labels": labels, "generator_classes": classes, "class_labels": class_labels,
        "signatures": signatures, "inferred": inferred or len(class_labels),
        "inference": {"split_symbols": ["<x>"], "lifted_symbols": list(lifted),
                      "constraint_modes": 1},
        "setup_seconds": 1.0, "error": None, "declared": ["a", "b", "c"]}))


def _campaign(tmp_path: Path) -> Path:
    directory = tmp_path / "specs" / "toy"
    (directory / "widen").mkdir(parents=True)
    (directory / "variants.json").write_text(json.dumps({
        "k": 3, "not_widened": ["<y>"],
        "variants": {"original": {}, "reorder": {}, "membership": {}, "inline": {},
                     "disjunction": {"skipped": "no change"}, "combined": {}}}))
    sigs = [["61"], ["62"], ["63"]]
    for seed in (0, 1):
        _run(directory / "runs" / f"original_seed{seed}.json", ["a", "b", "c"], [0, 1, 2],
             ["<x>#0", "<x>#1", "<x>#2"], sigs)
        # The same partition under other names and in another order.
        _run(directory / "runs" / f"reorder_seed{seed}.json", ["c", "b", "a"], [0, 1, 2],
             ["<x>#0", "<x>#1", "<x>#2"], sigs[::-1])
        _run(directory / "runs" / f"membership_seed{seed}.json", ["a", "b", "c"], [0, 1, 2],
             ["<x>#0", "<x>#1", "<x>#2"], sigs, lifted=["<x>"])
        # One class for everything, and one declared class within k.
        _run(directory / "runs" / f"inline_seed{seed}.json", ["a", "a", "a"], [0, 0, 0],
             ["single"], [["61"], ["61"], ["62"]])
    inputs = [{"exercised": True, "in_language": True, "must": ["MUST: bad value"],
               "rejected_standard": True, "rejected_reader": i < 9, "valid": False}
              for i in range(10)]
    inputs.append({"exercised": False, "in_language": True, "must": [],
                   "rejected_standard": False, "rejected_reader": False, "valid": True})
    (directory / "widen" / "x.json").write_text(json.dumps(
        {"kind": "complement", "symbol": "<x>", "reader": "pillow", "inputs": inputs}))
    (directory / "widen" / "control.json").write_text(json.dumps({"reader": "pillow", "inputs": [
        {"exercised": True, "in_language": True, "must": [], "rejected_standard": False,
         "rejected_reader": False, "valid": True}] * 5}))
    return tmp_path


def test_measures():
    assert sa.adjusted_rand([(1, "a"), (1, "a"), (2, "b"), (2, "b")]) == 1.0
    assert sa.a12([3, 3], [1, 1]) == 1.0 and sa.a12([2], [2]) == 0.5
    low, high = sa.wilson(10, 10)
    assert abs(high - 1.0) < 1e-9 and 0.65 < low < 0.75


def test_necessity_shares_count_exercised_inputs_only(tmp_path):
    result = sa.specification_dependence(_campaign(tmp_path))
    row = result["necessity"]["toy"]["x"]
    assert row["inputs"] == 11 and row["measured"] == 10
    assert abs(row["exercised"] - 10 / 11) < 1e-9
    assert row["rejected_standard"]["share"] == 1.0
    assert row["rejected_reader"]["share"] == 0.9
    assert row["rejected_either"]["share"] == 1.0
    assert result["necessity"]["toy"]["control"]["rejected_either"]["share"] == 0.0
    assert result["not_widened"]["toy"] == ["<y>"]


def test_invariance_compares_partitions_by_signature(tmp_path):
    rows = sa.specification_dependence(_campaign(tmp_path))["invariance"]["toy"]
    assert rows["original"]["ari"] == 1.0 and rows["original"]["a12"] == 0.5
    assert rows["reorder"]["ari"] == 1.0 and rows["reorder"]["within_k_median"] == 3
    assert rows["membership"]["lifted"] == ["<x>"]
    assert rows["inline"]["within_k_median"] == 1 and rows["inline"]["a12"] == 0.0
    assert rows["inline"]["ari"] == 0.0 or rows["inline"]["ari"] < 0.5
    assert rows["disjunction"] == {"skipped": "no change"}
    text = sa.markdown(sa.specification_dependence(tmp_path))
    assert "| toy | x | complement | 11 | 91 | 10 |" in text
    assert "| toy | reorder | 3 |" in text
