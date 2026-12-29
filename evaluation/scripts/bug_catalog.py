#!/usr/bin/env python3
"""Validate the paper's adjudicated BUGS.md catalog and export its RQ4 counts.

The catalog records human judgments about deviations, so it is an input to this step, not
something inferred from a fresh smoke campaign. Usage:

    .venv/bin/python scripts/bug_catalog.py ../BUGS.md --output DIR
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ARMS = {"Tablao": "tablao", "no turns": "noturns", "no partition": "nopartition",
        "Fandango": "fandango", "Peach": "peach"}
SHARED_ARMS = {"Tablao", "no turns", "no partition", "Fandango"}
UNPARTITIONED_ARMS = {"no partition", "Fandango", "Peach"}
PARTITIONED_ARMS = {"Tablao", "no turns"}
HEADINGS = ("bugs", "vulnerabilities")
STATUS = ("Fixed in", "Fixed, not released", "Declined", "No fix yet")


def catalog(path: Path) -> dict:
    section = None
    declared = {}
    rows = []
    formats = {}
    status = {kind: Counter() for kind in HEADINGS}
    ids = set()
    columns = []
    for line in path.read_text().splitlines():
        heading = re.fullmatch(r"## (Bugs|Vulnerabilities) \((\d+)\)", line)
        if heading:
            section = heading[1].lower()
            declared[section] = int(heading[2])
            continue
        if not section or not line.startswith("| "):
            continue
        cells = [cell.strip().replace("\x00", "|")
                 for cell in line.strip("|").replace(r"\|", "\x00").split("|")]
        if cells[0] == "ID":
            columns = cells
            continue
        if not re.fullmatch(r"[A-Z]\d+", cells[0]):
            continue
        if len(cells) != len(columns):
            raise ValueError(f"{cells[0]} has {len(cells)} columns, expected {len(columns)}")
        row = dict(zip(columns, cells))
        identity = (section, cells[0])
        if identity in ids:
            raise ValueError(f"duplicate catalog row: {identity}")
        ids.add(identity)
        names = set(row["Found by"].split(", "))
        if not names or names - ARMS.keys():
            raise ValueError(f"{cells[0]} has unknown generators: {names - ARMS.keys()}")
        partition_only = row["Partition only"] == "yes"
        if partition_only != names.isdisjoint(UNPARTITIONED_ARMS):
            raise ValueError(f"{cells[0]} has inconsistent Partition only value")
        rows.append((section, cells[0], names))
        formats[section, cells[0]] = row["Format"]
        state = [s for s in STATUS if row["Status"].lstrip("[").startswith(s)]
        if not state:
            raise ValueError(f"{cells[0]} has an unknown status: {row['Status']}")
        status[section][state[0]] += 1
    if set(declared) != set(HEADINGS):
        raise ValueError("BUGS.md must contain bugs and vulnerabilities tables")
    counts = Counter(kind for kind, _id, _names in rows)
    if any(counts[kind] != declared[kind] for kind in HEADINGS):
        raise ValueError(f"catalog heading counts {declared} differ from rows {dict(counts)}")
    by_arm = {}
    for name, key in ARMS.items():
        # The defects no other generator exposes. Tablao and Tablao without turns share the
        # partition, so each is compared with the three generators without one.
        others = UNPARTITIONED_ARMS if name in PARTITIONED_ARMS else ARMS.keys() - {name}
        by_arm[key] = {kind: sum(s == kind and name in names for s, _id, names in rows)
                       for kind in HEADINGS}
        by_arm[key]["unique"] = sum(name in names and names.isdisjoint(others)
                                    for _kind, _id, names in rows)
        by_arm[key]["missed"] = sum(name not in names for _kind, _id, names in rows)
    # What only the partition adds to the shared engine: missed by Tablao without a partition
    # and by Fandango.
    added = [row for row in rows if row[2].isdisjoint({"no partition", "Fandango"})]
    partition = {
        **{kind: sum(s == kind for s, _id, _names in added) for kind in HEADINGS},
        "total": len(added), "peach_also": sum("Peach" in names for _kind, _id, names in added),
        "exclusive": {kind: sum(s == kind and "Peach" not in names for s, _id, names in added)
                      for kind in HEADINGS},
        "formats": dict(Counter(formats[kind, identity] for kind, identity, _names in added)),
        "nopartition_missed_fandango_exposed": sum(
            "no partition" not in names and "Fandango" in names for _kind, _id, names in rows)}
    return {"source": str(path), "bugs": counts["bugs"],
            "vulnerabilities": counts["vulnerabilities"], "total": len(rows),
            "all_four": sum(SHARED_ARMS <= names for _kind, _id, names in rows),
            "partition_only": sum(names.isdisjoint(UNPARTITIONED_ARMS)
                                  for _kind, _id, names in rows),
            "arms": by_arm, "partition": partition,
            "status": {kind: dict(status[kind]) for kind in HEADINGS},
            "found_by": {identity: sorted(names) for kind, identity, names in rows
                         if kind == "bugs"}}


def latex(summary: dict) -> str:
    lines = ["% Generated from the human-adjudicated BUGS.md catalog; do not edit."]

    def put(key: str, value: int) -> None:
        lines.append(f"\\expandafter\\def\\csname tn@rq4/catalog/{key}\\endcsname{{{value}}}")

    for key in ("bugs", "vulnerabilities", "total", "all_four", "partition_only"):
        put(key, summary[key])
    for arm, counts in summary["arms"].items():
        for kind, count in counts.items():
            put(f"{arm}/{kind}", count)
        put(f"{arm}/total", sum(counts[kind] for kind in HEADINGS))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    summary = catalog(args.catalog)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "bugs-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (args.output / "bugs-numbers.tex").write_text(latex(summary))
    print(f"catalog: {summary['bugs']} bugs, {summary['vulnerabilities']} vulnerabilities, "
          f"{summary['all_four']} exposed by all four shared-engine generators")


if __name__ == "__main__":
    main()
