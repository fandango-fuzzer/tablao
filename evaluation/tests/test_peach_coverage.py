"""Peach coverage reuses measured bytes and preserves branch identities across caches."""
import gzip
import hashlib
import json
from types import SimpleNamespace

from harness.c_coverage import Branch
from peach import coverage


def test_cached_measurements_survive_reordered_shared_branch_indices(tmp_path, monkeypatch):
    folder = tmp_path / "png_large"
    folder.mkdir()
    raw = b"peach-input"
    digest = hashlib.sha1(raw).hexdigest()
    with gzip.open(folder / "seed_0.valid.json.gz", "wt") as stream:
        json.dump([[0, "a", raw.hex()]], stream)
    first, second = Branch("parser.c", 1, 1, True), Branch("parser.c", 2, 1, False)
    monkeypatch.setattr(coverage.formats, "load", lambda name: SimpleNamespace(classes=("a",)))
    monkeypatch.setattr(coverage.coverage_cache, "_harness", lambda spec: "binary-hash")
    measured = []
    monkeypatch.setattr(coverage.coverage_cache, "_buckets",
                        lambda spec, data: measured.append(data) or {first: 1, second: 2})
    sides, masks = [second], {}
    runs = coverage.peach_runs("png_large", tmp_path, sides, masks, workers=2)
    assert measured == [raw]
    assert runs[0]["sha1"] == [digest] and masks[digest] == 3
    # A new analysis has different indices for its shared-engine branches.
    sides, masks = [first], {}
    coverage.peach_runs("png_large", tmp_path, sides, masks, workers=2)
    assert measured == [raw]
    assert sides == [first, second] and masks[digest] == 3
    # A changed parser must measure the bytes again.
    monkeypatch.setattr(coverage.coverage_cache, "_harness", lambda spec: "new-binary")
    coverage.peach_runs("png_large", tmp_path, [], {}, workers=2)
    assert measured == [raw, raw]
