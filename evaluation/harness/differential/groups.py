#!/usr/bin/env python3
"""Per-file agreement groups of a format's adapters on directories of test files.

run.py reports disagreement classes against the majority. For checking adapters on public test
files, which are often deliberately broken, the useful view is per file: which
implementations decode it to the same value (each group of agreeing values), which reject it,
and which fail. A file is

- `unanimous` when every implementation decodes it to one value,
- `all reject` when every implementation rejects it,
- `split acceptance` when the implementations that decode it agree and the others reject,
- `split values` when two implementations decode it to different values.

    .venv/bin/python -m harness.differential.groups --format wave \
        --corpus build/differential/corpus/wave/public --output data/differential/corpus/wave-public.json

writes a JSON record (one entry per distinct file) and prints a summary.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]

from harness import formats  # noqa: E402
from harness.differential import registry  # noqa: E402
from harness.differential.core import FAILURES, OK, REJECT, run_implementations  # noqa: E402


def partition(outcomes: dict, raw: bytes, comparator) -> dict:
    """Groups of agreeing `ok` values (largest first), the rejecting and the failing
    implementations, and the file's kind.

    Groups are formed as core.compare forms the majority: the value that agrees with the most
    remaining values is the pivot, and its group is every remaining value it agrees with. How
    another group differs is the explanation most members of the largest group give, as in
    core.compare (the agreement relation may be tolerant)."""
    ok = sorted(name for name, outcome in outcomes.items() if outcome.kind == OK)
    agreements = {name: {other for other in ok if other == name or comparator.agree(
        outcomes[name].value, outcomes[other].value, raw)} for name in ok}
    groups: list[list[str]] = []
    remaining = set(ok)
    while remaining:
        pivot = max(sorted(remaining), key=lambda name: len(agreements[name] & remaining))
        members = sorted((agreements[pivot] & remaining) - {pivot})
        groups.append([pivot, *members])
        remaining -= agreements[pivot]
    groups.sort(key=lambda group: -len(group))

    def reason(group: list[str]) -> str:
        reasons = Counter(comparator.explain(outcomes[member].value, outcomes[group[0]].value,
                                             raw) for member in groups[0])
        return sorted(reasons.items(), key=lambda item: (-item[1], item[0]))[0][0]

    rejected = sorted(name for name, outcome in outcomes.items() if outcome.kind == REJECT)
    failed = {name: f"{outcome.kind}: {outcome.detail}"[:200]
              for name, outcome in sorted(outcomes.items()) if outcome.kind in FAILURES}
    if len(groups) > 1:
        kind = "split values"
    elif groups and not rejected and not failed:
        kind = "unanimous"
    elif not groups and not failed:
        kind = "all reject"
    elif failed and not groups and not rejected:
        kind = "all fail"
    else:
        kind = "split acceptance"
    differences = []
    for group in groups[1:]:
        differences.append({"group": sorted(group),
                            "differs from the largest group in": reason(group)})
    return {"kind": kind, "groups": [sorted(group) for group in groups],
            "differences": differences, "rejected": rejected,
            "reject_messages": {name: outcomes[name].detail[:160] for name in rejected},
            "failed": failed}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--format", required=True, choices=formats.names())
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--only", help="comma list of implementations to run")
    args = parser.parse_args()

    spec = formats.load(args.format)
    files: dict[bytes, list[str]] = {}
    for path in sorted(p for p in args.corpus.rglob("*") if p.is_file()):
        files.setdefault(path.read_bytes(), []).append(str(path.relative_to(args.corpus)))
    candidates = registry.implementations(args.format)
    if args.only:
        candidates = [i for i in candidates if i.name in set(args.only.split(","))]
    available = [i for i in candidates if i.available()]
    missing = [i.name for i in candidates if not i.available()]
    results = run_implementations(available, list(files), spec.extension)
    comparator = registry.comparator(args.format)
    entries = []
    for raw, names in files.items():
        entry = {"files": names, "bytes": len(raw), **partition(results[raw], raw, comparator)}
        entries.append(entry)
    entries.sort(key=lambda e: e["files"][0])
    kinds = Counter(entry["kind"] for entry in entries)
    record = {"format": args.format, "corpus": str(args.corpus),
              "implementations": [i.describe() for i in available], "missing": missing,
              "distinct_files": len(entries), "kinds": dict(kinds), "files": entries}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=1) + "\n")
    print(f"{args.format}: {len(entries)} distinct files, {len(available)} implementations"
          + (f" ({', '.join(missing)} missing)" if missing else ""))
    for kind, count in kinds.most_common():
        print(f"  {count:4d} {kind}")
    for entry in entries:
        if entry["kind"] in ("split values", "split acceptance", "all fail") or entry["failed"]:
            groups = " | ".join(",".join(group) for group in entry["groups"])
            print(f"- {entry['files'][0]}: {entry['kind']}; groups [{groups}]"
                  + (f"; reject {','.join(entry['rejected'])}" if entry["rejected"] else "")
                  + (f"; failed {entry['failed']}" if entry["failed"] else ""))
            for difference in entry["differences"]:
                print(f"      {','.join(difference['group'])}: "
                      f"{difference['differs from the largest group in']}")


if __name__ == "__main__":
    main()
