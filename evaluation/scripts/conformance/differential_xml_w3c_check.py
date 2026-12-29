#!/usr/bin/env python3
"""Check every XML adapter against the expected output of the W3C XML Conformance Test Suite.

Many W3C tests of well-formed documents come with the document's canonical form (James
Clark's canonical XML: no declaration, DOCTYPE or comments, attributes sorted, `& < > "`,
tab, LF and CR written as references, processing instructions as `<?target data?>`). This
script runs each adapter on those documents (from the corpora of
scripts/conformance/differential_xml_corpora.py), writes the canonical form of its normalized value
and compares it with the expected file, so each adapter is checked against the suite's own
answer rather than against the other adapters. Documents whose names carry a namespace URI
are left out, because the canonical form keeps prefixes, which the normalized value drops.
Some expected files are in the second canonical form, which begins with the notation
declarations (`<!DOCTYPE ... [<!NOTATION ...>]>`); that part is removed before the
comparison, since notations are not part of the normalized value.

    .venv/bin/python scripts/conformance/differential_xml_w3c_check.py [--output <json>]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
import sys  # noqa: E402

sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]

from harness.differential import registry  # noqa: E402
from harness.differential.xmldiff import canonical  # noqa: E402
from harness.differential.core import OK  # noqa: E402

CORPUS = ROOT / "build" / "differential" / "corpus"
XMLTS = ROOT / "build" / "differential" / "src" / "xmlts"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    index = json.loads((CORPUS / "index.json").read_text())["xml"]
    cases = [(key, record) for key, record in sorted(index.items())
             if record.get("w3c", {}).get("output_path")]
    raws = [(CORPUS / "xml" / key).read_bytes() for key, _ in cases]
    expected = [re.sub(r"^<!DOCTYPE [^\[]*\[\n(<!NOTATION [^>]*>\n)*\]>\n", "",
                       (XMLTS / record["w3c"]["output_path"]).read_bytes().decode("utf-8"))
                for _, record in cases]
    report: dict[str, dict] = {}
    for adapter in registry.implementations("xml"):
        if not adapter.available():
            continue
        outcomes = adapter.run(raws, "xml")
        counts: Counter = Counter()
        mismatches: dict[str, list[str]] = defaultdict(list)
        for (key, record), outcome, want in zip(cases, outcomes, expected):
            group = key.split("/")[0]
            if outcome.kind != OK:
                counts[f"{group}: {outcome.kind}"] += 1
                mismatches[f"{group}: {outcome.kind}"].append(record["w3c"]["ID"])
                continue
            got = canonical(outcome.value)
            if got is None:
                counts[f"{group}: namespaces, not compared"] += 1
            elif got == want:
                counts[f"{group}: matches"] += 1
            else:
                counts[f"{group}: differs"] += 1
                mismatches[f"{group}: differs"].append(record["w3c"]["ID"])
        report[adapter.name] = {"counts": dict(sorted(counts.items())),
                                "tests": {k: sorted(v) for k, v in sorted(mismatches.items())}}
        print(adapter.name, dict(sorted(counts.items())), flush=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"tests": len(cases), "adapters": report}, indent=1)
                               + "\n")


if __name__ == "__main__":
    main()
