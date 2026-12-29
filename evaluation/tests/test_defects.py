"""RQ4's implementations stage (scripts/defects.py): jobs split by inputs and resuming."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

from harness.differential.core import OK, REJECT, Implementation, Outcome, run_implementations

ROOT = Path(__file__).resolve().parents[1]


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


defects = _script("defects")


class Recording(Implementation):
    """Decodes an input to its length, rejects empty ones, and records the batches it gets."""

    def __init__(self, name: str):
        super().__init__(name, "1", "Python")
        self.batches: list[int] = []
        self.lock = threading.Lock()

    def available(self) -> bool:
        return True

    def _run(self, paths):
        with self.lock:
            self.batches.append(len(paths))
        return [Outcome(OK, {"n": path.stat().st_size}) if path.stat().st_size
                else Outcome(REJECT, detail="empty") for path in paths]


def test_jobs_split_by_inputs_give_the_results_of_whole_runs(monkeypatch):
    monkeypatch.setattr(defects, "CHUNK", 3)
    inputs = [b"x" * n for n in range(8)]
    whole = run_implementations([Recording("a"), Recording("b")], inputs, "bin")
    split = [Recording("a"), Recording("b")]
    results, seconds = defects.run_parallel(split, inputs, "bin", workers=4)
    assert list(results) == inputs
    assert {raw: list(outcomes.items()) for raw, outcomes in results.items()} == \
        {raw: list(outcomes.items()) for raw, outcomes in whole.items()}
    assert [sorted(i.batches) for i in split] == [[2, 3, 3], [2, 3, 3]]
    assert set(seconds) == {"a", "b"}


def _unit_folder(tmp_path: Path, seeds=(0, 1), failed=()) -> Path:
    folder = tmp_path / "png_large"
    (folder / "differential").mkdir(parents=True)
    for seed in seeds:
        record = {"seed": seed, **({"unit_error": "x"} if seed in failed else {})}
        (folder / f"seed_{seed}.json").write_text(json.dumps(record))
        if seed not in failed:
            (folder / f"seed_{seed}.suites.json.gz").write_bytes(b"")
            (folder / "differential" / f"seed_{seed}.json").write_text("{}")
    summary = {"units": len(seeds) - len(failed), "failed_units": sorted(failed),
               "implementations": [{"name": "a"}, {"name": "b"}], "harness_sha256": "h"}
    (folder / "differential" / "SUMMARY.json").write_text(json.dumps(summary))
    return folder


def _touch_later(path: Path) -> None:
    later = (path.parent / "differential" / "SUMMARY.json").stat().st_mtime + 10
    os.utime(path, (later, later))


def test_a_current_summary_is_not_run_again(tmp_path, monkeypatch):
    monkeypatch.setattr(defects.formats, "load", lambda name: SimpleNamespace(binary=None,
                                                                                name=name))
    built = [Recording("a"), Recording("b")]
    monkeypatch.setattr(defects.registry, "implementations", lambda name: built)
    monkeypatch.setattr(defects, "harness_digest", lambda: "h")
    folder = _unit_folder(tmp_path, seeds=(0, 1, 2), failed=(2,))
    assert defects.up_to_date(folder)
    # Another harness (a driver, an adapter or the comparison changed), a record newer than
    # the summary, a record the summary does not cover, another set of implementations, and
    # no summary at all each run the format again.
    assert not defects.up_to_date(folder, "another")
    _touch_later(folder / "seed_1.json")
    assert not defects.up_to_date(folder)
    folder = _unit_folder(tmp_path / "new")
    (folder / "seed_3.json").write_text(json.dumps({"seed": 3}))
    os.utime(folder / "seed_3.json", (0, 0))
    assert not defects.up_to_date(folder)
    folder = _unit_folder(tmp_path / "implementations")
    monkeypatch.setattr(defects.registry, "implementations", lambda name: built[:1])
    assert not defects.up_to_date(folder)
    (folder / "differential" / "SUMMARY.json").unlink()
    assert not defects.up_to_date(folder)


def test_the_harness_digest_follows_its_sources(tmp_path, monkeypatch):
    sources, builds = tmp_path / "harness" / "differential", tmp_path / "build" / "bin"
    (sources / "drivers").mkdir(parents=True)
    builds.mkdir(parents=True)
    monkeypatch.setattr(defects, "ROOT", tmp_path)
    monkeypatch.setattr(defects, "HARNESS_SOURCES", sources)
    monkeypatch.setattr(defects, "HARNESS_BUILDS", builds)
    (sources / "drivers" / "a.c").write_text("int main(void) { return 0; }")
    (builds / "a").write_bytes(b"one")
    first = defects.harness_digest()
    assert defects.harness_digest() == first
    (sources / "drivers" / "a.c").write_text("int main(void) { return 1; }")
    second = defects.harness_digest()
    (builds / "a").write_bytes(b"two")
    assert len({first, second, defects.harness_digest()}) == 3
