#!/usr/bin/env python3
"""Conformance checks of the JSON adapters of the differential harness.

The adapters are checked on the public conformance suite of the format and on hand-built
files; the results are in data/differential/corpus/.

    # corpus directories from the fetched suites (harness/differential/fetch.py)
    .venv/bin/python scripts/conformance/differential_conformance.py corpora
    # every adapter on one corpus, with expected values where the corpus has them
    .venv/bin/python scripts/conformance/differential_conformance.py check --format json \
        --corpus build/differential/corpus/json-y \
        --output data/differential/corpus/json-y.json

`corpora` writes, under build/differential/corpus/:

- json-y, json-n, json-i: JSONTestSuite's test_parsing files by prefix; json-y-bounded: the
  y_ files the JSON oracle (harness/formats/json.py) accepts;
- json-handbuilt: the files of harness/differential/handbuilt.py.

`check` runs every available adapter, groups disagreements into classes as run.py does (with
the input features of the format's policy), and, where the corpus has expected values
(<corpus>.expected.json), compares every adapter's normalized value with the expected one.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]

from harness import formats  # noqa: E402
from harness.differential import handbuilt, registry  # noqa: E402
from harness.differential.core import OK, classify, run_implementations  # noqa: E402
from harness.differential.run import _brief, _example, class_, load_corpus  # noqa: E402

BUILD = ROOT / "build" / "differential"
SRC = BUILD / "src"
CORPUS = BUILD / "corpus"


def _fresh(name: str) -> Path:
    target = CORPUS / name
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    return target


# JSON -----------------------------------------------------------------------------------------


def json_corpora() -> None:
    spec = formats.load("json")
    suite = SRC / "JSONTestSuite" / "test_parsing"
    targets = {prefix: _fresh(f"json-{prefix}") for prefix in "yni"}
    bounded = _fresh("json-y-bounded")
    for path in sorted(suite.glob("*.json")):
        prefix = path.name[0]
        if prefix in targets:
            shutil.copyfile(path, targets[prefix] / path.name)
            if prefix == "y" and spec.valid(path.read_bytes()):
                shutil.copyfile(path, bounded / path.name)


def handbuilt_corpora() -> None:
    for fmt in ("json",):
        target = _fresh(f"{fmt}-handbuilt")
        for name, raw in handbuilt.cases(fmt).items():
            (target / f"{name}.{fmt}").write_bytes(raw)


# check ----------------------------------------------------------------------------------------


def check(fmt: str, corpus: Path, output: Path, expected_path: Path | None) -> None:
    spec = formats.load(fmt)
    inputs, arms, units, stats = load_corpus(corpus)
    names = {raw: sorted(label.removeprefix("corpus:") for label in arms[raw]) for raw in inputs}
    candidates = registry.implementations(fmt)
    available = [i for i in candidates if i.available()]
    missing = [i.name for i in candidates if not i.available()]
    print(f"{fmt} {corpus.name}: {len(inputs)} distinct inputs, {len(available)} "
          f"implementations" + (f" ({', '.join(missing)} missing)" if missing else ""),
          flush=True)
    started = time.perf_counter()
    results: dict[bytes, dict] = {}
    for implementation in available:
        part = run_implementations([implementation], inputs, spec.extension)
        for raw, outcomes in part.items():
            results.setdefault(raw, {}).update(outcomes)
    comparator = registry.comparator(fmt)
    tagger = registry.features(fmt)
    classes, verdicts = classify(results, comparator)
    report = {
        "format": fmt,
        "source": str(corpus.relative_to(ROOT) if corpus.is_relative_to(ROOT) else corpus),
        "inputs": len(inputs),
        "files": stats["corpus"]["files"],
        "implementations": [i.describe() for i in available],
        "missing": missing,
        "outcomes": {i.name: dict(Counter(results[raw][i.name].kind for raw in inputs))
                     for i in available},
        "agreeing_inputs": sum(1 for v in verdicts.values() if not v.dissent),
        "classes": [],
    }
    for entry in classes:
        example = entry.example()
        report["classes"].append({
            "signature": entry.signature,
            "majority": list(entry.majority),
            "majority_kind": entry.majority_kind,
            "inputs": len(entry.inputs),
            "features": dict(Counter(f for raw in entry.inputs for f in tagger(raw)))
            if tagger else {},
            "files": sorted(n for raw in entry.inputs for n in names[raw]),
            "classes": dict(Counter(class_(spec, raw) for raw in entry.inputs)),
            **_example(example),
            "example_outcomes": {name: _brief(outcome)
                                 for name, outcome in sorted(results[example].items())},
        })
    if expected_path is not None and expected_path.exists():
        expected = json.loads(expected_path.read_text())
        per_implementation: dict[str, dict] = {}
        for implementation in available:
            tally: dict = {"agree": 0, "differ": 0, "reject": 0, "failure": 0, "differing": []}
            for raw in inputs:
                answers = [expected[n] for n in names[raw] if n in expected]
                if not answers:
                    continue
                outcome = results[raw][implementation.name]
                if outcome.kind != OK:
                    tally["reject" if outcome.kind == "reject" else "failure"] += 1
                    tally["differing"].append({"file": names[raw][0], "kind": outcome.kind,
                                               "detail": outcome.detail[:120]})
                elif comparator.agree(answers[0], outcome.value, raw):
                    tally["agree"] += 1
                else:
                    tally["differ"] += 1
                    tally["differing"].append({
                        "file": names[raw][0],
                        "how": comparator.explain(answers[0], outcome.value, raw),
                        "expected": answers[0], "value": _brief(outcome).get("value")})
            per_implementation[implementation.name] = tally
        report["expected"] = per_implementation
    report["seconds"] = round(time.perf_counter() - started, 1)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=1) + "\n")
    print(f"{len(classes)} classes; {report['agreeing_inputs']} of {len(inputs)} inputs with "
          f"full agreement -> {output}")
    for entry in report["classes"]:
        print(f"  [{entry['inputs']:4d}] {entry['signature']}")
    for name, tally in report.get("expected", {}).items():
        if tally["differ"] or tally["reject"] or tally["failure"]:
            print(f"  expected value: {name}: {tally['agree']} agree, {tally['differ']} "
                  f"differ, {tally['reject']} reject, {tally['failure']} fail")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    corpora = sub.add_parser("corpora")
    corpora.add_argument("--formats", default="json")
    run = sub.add_parser("check")
    run.add_argument("--format", required=True, choices=registry.DATA_FORMATS)
    run.add_argument("--corpus", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--expected", type=Path,
                     help="expected values (default: <corpus>.expected.json if present)")
    args = parser.parse_args()
    if args.command == "corpora":
        wanted = args.formats.split(",")
        for fmt, build in (("json", json_corpora),):
            if fmt in wanted:
                build()
        handbuilt_corpora()
        for directory in sorted(p for p in CORPUS.iterdir() if p.is_dir()
                                and p.name.split("-")[0] in wanted):
            print(f"{directory.name}: {sum(1 for _ in directory.iterdir())} files")
        return
    expected = args.expected or args.corpus.parent / f"{args.corpus.name}.expected.json"
    check(args.format, args.corpus, args.output, expected)


if __name__ == "__main__":
    main()
