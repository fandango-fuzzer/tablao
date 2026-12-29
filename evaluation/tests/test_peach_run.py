"""Peach must pass the same independent oracle as every shared-engine configuration."""
import gzip
import json
import os
from types import SimpleNamespace

from peach import run


def test_label_does_not_replace_independent_validity(tmp_path, monkeypatch):
    folder = tmp_path / "image" / "seed_0"
    folder.mkdir(parents=True)
    for name, raw in (("1.Control", b"default"), ("1.png", b"invalid"), ("2.png", b"valid")):
        path = folder / name
        path.write_bytes(raw)
        os.utime(path, (100, 100))
    spec = SimpleNamespace(valid=lambda raw: raw == b"valid", class_of=lambda raw: "class-a")
    monkeypatch.setattr(run.formats, "load", lambda subject: spec)
    record = run.label_seed("image", 0, 5, tmp_path, False)
    assert record["inputs"] == [[0.0, None], [0.0, "class-a"]]
    assert record["controls"] == 1
    with gzip.open(tmp_path / "image/seed_0.valid.json.gz", "rt") as stream:
        assert json.load(stream) == [[1, "class-a", b"valid".hex()]]
