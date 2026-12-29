#!/usr/bin/env python3
"""Run a format's implementations on a corpus of files and report the disagreement classes:
the adapter checks on implementations' own test files and public conformance suites.

    .venv/bin/python -m harness.differential.run --format png --corpus some/dir/ \
        --output data/differential/corpus/png.json

The generated inputs of the evaluation go through scripts/defects.py instead. The record lists
the implementations (with versions, and which were missing), the outcome counts per
implementation, and one entry per disagreement class: the signature, the implementations in the
majority, how many inputs fall in the class, their declared classes, which corpus files they
are, and the smallest input with every implementation's outcome on it. For JSON each class
also lists the input features of the format's policy (registry.features): the
implementation-defined readings its inputs exercise.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]

from harness import formats  # noqa: E402
from harness.differential import registry  # noqa: E402
from harness.differential.core import OK, classify, run_implementations  # noqa: E402


def load_corpus(directory: Path
                ) -> tuple[list[bytes], dict[bytes, set[str]], dict[bytes, set[str]], dict]:
    arms: dict[bytes, set[str]] = defaultdict(set)
    for path in sorted(p for p in directory.rglob("*") if p.is_file()):
        arms[path.read_bytes()].add(f"corpus:{path.relative_to(directory)}")
    return list(arms), arms, arms, {"corpus": {"files": sum(len(v) for v in arms.values()),
                                               "distinct": len(arms)}}


def class_(spec, raw: bytes) -> str:
    """The declared class of an input. Corpus files lie outside the bounded language the
    labeller was written for, so a labeller that fails gives "None"."""
    try:
        return str(spec.class_of(raw))
    except (Exception, RecursionError):
        return "None"


EXAMPLE_LIMIT = 4096


def _brief(outcome) -> dict:
    """An outcome as stored with an example: image samples are cut to the first 16 pixels,
    and any other value longer than EXAMPLE_LIMIT characters of JSON is kept as a prefix."""
    record = outcome.to_json()
    value = record.get("value")
    if isinstance(value, dict) and "rgba" in value:
        record["value"] = {"w": value["w"], "h": value["h"], "bits": value["bits"],
                           "rgba": value["rgba"][:64]}
    elif value is not None:
        text = json.dumps(value)
        if len(text) > EXAMPLE_LIMIT:
            record["value"] = {"truncated": text[:EXAMPLE_LIMIT]}
    return record


def _example(raw: bytes) -> dict:
    """The example input as hex, or for a large one its SHA-256, size and a prefix."""
    if len(raw) <= EXAMPLE_LIMIT:
        return {"example_hex": raw.hex()}
    return {"example_sha256": hashlib.sha256(raw).hexdigest(), "example_bytes": len(raw),
            "example_hex_prefix": raw[:256].hex()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--format", required=True, choices=formats.names())
    parser.add_argument("--corpus", type=Path, required=True,
                        help="directory of conformance or test files")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--only", help="comma list of implementations to run")
    args = parser.parse_args()

    spec = formats.load(args.format)
    inputs, arms, units, stats = load_corpus(args.corpus)
    candidates = registry.implementations(args.format)
    if args.only:
        wanted = set(args.only.split(","))
        candidates = [i for i in candidates if i.name in wanted]
    available = [i for i in candidates if i.available()]
    missing = [i.name for i in candidates if not i.available()]
    print(f"{args.format}: {len(inputs)} distinct inputs, {len(available)} implementations"
          + (f" ({', '.join(missing)} missing)" if missing else ""), flush=True)

    started = time.perf_counter()
    results = {}
    timings = {}
    for implementation in available:
        begun = time.perf_counter()
        part = run_implementations([implementation], inputs, spec.extension)
        timings[implementation.name] = round(time.perf_counter() - begun, 2)
        for raw, outcomes in part.items():
            results.setdefault(raw, {}).update(outcomes)
        kinds = Counter(part[raw][implementation.name].kind for raw in part)
        print(f"  {implementation.name}: {dict(kinds)} in {timings[implementation.name]} s",
              flush=True)
    comparator = registry.comparator(args.format)
    classes, verdicts = classify(results, comparator)

    per_implementation = {
        i.name: dict(Counter(results[raw][i.name].kind for raw in inputs)) for i in available}
    report = {
        "format": args.format,
        "source": str(args.corpus),
        "inputs": len(inputs),
        "input_sources": stats,
        "implementations": [{**i.describe(), "seconds": timings[i.name]} for i in available],
        "missing": missing,
        "outcomes": per_implementation,
        "agreeing_inputs": sum(1 for v in verdicts.values() if not v.dissent),
        "seconds": round(time.perf_counter() - started, 1),
        "classes": [],
    }
    for entry in classes:
        example = entry.example()
        report["classes"].append({
            "signature": entry.signature,
            "dissent": [list(pair) for pair in entry.dissent],
            "majority": list(entry.majority),
            "majority_kind": entry.majority_kind,
            "inputs": len(entry.inputs),
            "classes": dict(Counter(class_(spec, raw) for raw in entry.inputs)),
            "arms": dict(Counter(arm for raw in entry.inputs for arm in arms[raw])),
            "suites": dict(Counter(unit for raw in entry.inputs for unit in units[raw])),
            **_example(example),
            "example_class": class_(spec, example),
            "example_outcomes": {name: _brief(outcome)
                                 for name, outcome in sorted(results[example].items())},
        })
        tagger = registry.features(args.format)
        if tagger is not None:  # implementation-defined readings the class's inputs exercise
            report["classes"][-1]["features"] = dict(Counter(
                feature for raw in entry.inputs for feature in tagger(raw)))
    report["inputs_per_arm"] = dict(Counter(arm for raw in inputs for arm in arms[raw]))
    report["inputs_per_suite"] = dict(Counter(unit for raw in inputs for unit in units[raw]))
    disagreeing = {raw for raw, verdict in verdicts.items() if verdict.dissent}
    report["disagreeing_per_arm"] = dict(Counter(
        arm for raw in disagreeing for arm in arms[raw]))
    classes: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for raw in inputs:
        label = class_(spec, raw)
        classes[label][0] += 1
        classes[label][1] += raw in disagreeing
    report["classes"] = {label: {"inputs": n, "disagreeing": k}
                         for label, (n, k) in sorted(classes.items())}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print(f"{len(classes)} disagreement classes; {report['agreeing_inputs']} of {len(inputs)} "
          f"inputs with full agreement -> {args.output}")
    for entry in report["classes"]:
        print(f"  [{entry['inputs']:4d}] {entry['signature']}")


if __name__ == "__main__":
    main()
