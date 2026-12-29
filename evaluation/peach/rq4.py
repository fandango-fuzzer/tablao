#!/usr/bin/env python3
"""Run RQ4's implementations on Peach Free's valid inputs.

Use the first 300 valid inputs of each stored Peach run, as for the campaign's other arms.
This stage never reruns Peach or modifies the four-arm campaign. It can be resumed after more
Peach seeds arrive:

    .venv/bin/python peach/rq4.py all --seeds 0-29 --workers 4

The output defaults to results/campaign/peach/Free/RQ4. Run inside the evaluation image,
where all implementations are installed. The report adds the recorded results of the reader
population (RQ4.json), where they exist.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]

from harness import formats  # noqa: E402
from harness.differential import registry as implementations  # noqa: E402
from harness.differential.core import classify  # noqa: E402
from scripts import defects  # noqa: E402
from scripts.bug_catalog import catalog as adjudicated_catalog  # noqa: E402

SUBJECTS = ("png_large", "bmp_large", "tga_large", "wave_large", "tar_large",
            "cbor_large", "json_large", "xml_large")
PREFIXES = (30, 120, 300)


def seeds_of(text: str) -> tuple[int, ...]:
    seeds = []
    for part in text.split(","):
        lo, _, hi = part.strip().partition("-")
        seeds.extend(range(int(lo), int(hi or lo) + 1))
    return tuple(dict.fromkeys(seeds))


def inputs_of(peach: Path, subject: str, seed: int) -> list[tuple[bytes, str, float]]:
    folder = peach / subject
    with gzip.open(folder / f"seed_{seed}.valid.json.gz", "rt") as stream:
        valid = json.load(stream)[:PREFIXES[-1]]
    record = json.loads((folder / f"seed_{seed}.json").read_text())
    return [(bytes.fromhex(raw), label, record["inputs"][source_index][0])
            for source_index, label, raw in valid]


def run_implementations(peach: Path, out: Path, subjects: tuple[str, ...],
                        seeds: tuple[int, ...], workers: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for subject in subjects:
        path = out / f"{subject}.json"
        per_seed = {str(seed): inputs_of(peach, subject, seed) for seed in seeds}
        input_sha256 = hashlib.sha256(json.dumps({
            seed: [(raw.hex(), label, arrival) for raw, label, arrival in inputs]
            for seed, inputs in per_seed.items()}, separators=(",", ":")).encode()).hexdigest()
        if path.exists():
            old = json.loads(path.read_text())
            if (old.get("seeds") == list(seeds)
                    and old.get("harness_sha256") == defects.harness_digest()
                    and old.get("input_sha256") == input_sha256):
                print(f"{subject}: implementation results current", flush=True)
                continue
        spec = formats.load(subject)
        candidates = implementations.implementations(spec.binary or spec.name)
        missing = [item.name for item in candidates if not item.available()]
        if missing:
            raise RuntimeError(f"{subject}: implementations not built: {', '.join(missing)}")
        distinct = list(dict.fromkeys(raw for inputs in per_seed.values() for raw, _, _ in inputs))
        print(f"{subject}: running {len(candidates)} implementations on {len(distinct)} "
              "distinct Peach inputs", flush=True)
        outcomes, seconds = defects.run_parallel(candidates, distinct, spec.extension, workers)
        classes, verdicts = classify(outcomes, implementations.comparator(spec.binary or spec.name))
        runs = {}
        for seed, inputs in per_seed.items():
            first = {}
            for position, (raw, _label, arrival) in enumerate(inputs, 1):
                verdict = verdicts[raw]
                if verdict.dissent:
                    first.setdefault(verdict.signature, {"position": position, "seconds": arrival})
            runs[seed] = {"inputs": len(inputs), "first": first,
                          "within": {str(n): sorted(sig for sig, at in first.items()
                                                   if at["position"] <= n) for n in PREFIXES}}
        result = {"format": subject, "seeds": list(seeds),
                  "harness_sha256": defects.harness_digest(),
                  "input_sha256": input_sha256,
                  "implementations": [item.name for item in candidates],
                  "distinct_inputs": len(distinct), "seconds": seconds,
                  "classes": [{"signature": entry.signature,
                               "dissent": [list(pair) for pair in entry.dissent],
                               "inputs": len(entry.inputs)} for entry in classes],
                  "runs": runs}
        path.write_text(json.dumps(result, indent=1) + "\n")
        print(f"{subject}: {len(classes)} disagreement signatures", flush=True)


def report(peach: Path, out: Path, campaign: Path, subjects: tuple[str, ...]) -> dict:
    recorded = out / "RQ4.json"
    readers = json.loads(recorded.read_text())["results"] if recorded.exists() else {}
    catalog_summary = adjudicated_catalog(ROOT.parent / "BUGS.md")
    by_format = {}
    for subject in subjects:
        source = json.loads((out / "implementations" / f"{subject}.json").read_text())
        old = json.loads((campaign / "p1" / subject / "differential" / "SUMMARY.json").read_text())
        old_signatures = {entry["signature"] for entry in old["classes"]}
        new_signatures = {entry["signature"] for entry in source["classes"]}
        old_dissent = {entry["signature"]: tuple(": ".join(pair) for pair in entry["dissent"])
                       for entry in old["classes"]}
        new_dissent = {entry["signature"]: tuple(": ".join(pair) for pair in entry["dissent"])
                       for entry in source["classes"]}
        from scripts.analyze import deviations  # noqa: E402
        old_atoms = deviations(old_signatures, old_dissent)
        new_atoms = deviations(new_signatures, new_dissent)
        implementation_medians = {}
        for n in (30, 300):
            counts = [len(deviations(run["within"][str(n)], new_dissent))
                      for run in source["runs"].values()]
            implementation_medians[str(n)] = statistics.median(counts)
        reader_runs = readers.get(subject, {}).get("peach", {})
        reader_medians = {str(n): statistics.median(len(run["within"][str(n)])
                                                   for run in reader_runs.values())
                          for n in (30, 300)} if reader_runs else {}
        by_format[subject] = {
            "implementation_seeds": len(source["runs"]),
            "reader_seeds": len(reader_runs),
            "implementation_deviations_median": implementation_medians,
            "reader_deviations_median": reader_medians,
            "implementation_deviations_reached": len(new_atoms),
            "implementation_deviations_new_to_campaign": sorted(new_atoms - old_atoms),
            "implementation_signatures_new_to_campaign": sorted(new_signatures - old_signatures),
        }
    report = {
        "peach": str(peach), "implementation_seeds": max(v["implementation_seeds"]
                                                      for v in by_format.values()),
        "reader_seeds": max(v["reader_seeds"] for v in by_format.values()),
        "formats": by_format,
        "catalog_reference_peach": catalog_summary["arms"]["peach"],
        "catalog_reference_partition_only": catalog_summary["partition_only"],
    }
    (out / "COMPARISON.json").write_text(json.dumps(report, indent=1) + "\n")
    print(f"Peach replay: {len(by_format)} formats, {report['implementation_seeds']} seeds",
          flush=True)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("step", choices=("all", "implementations", "report"))
    parser.add_argument("--peach", type=Path, default=ROOT / "results/campaign/peach/Free")
    parser.add_argument("--campaign", type=Path, default=ROOT / "results/campaign")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--seeds", default="0-29", help="Peach seeds for implementations")
    parser.add_argument("--subjects", default=",".join(SUBJECTS))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    peach = args.peach.resolve()
    out = (args.out or peach / "RQ4").resolve()
    subjects = tuple(args.subjects.split(","))
    if args.step in ("all", "implementations"):
        run_implementations(peach, out / "implementations", subjects,
                            seeds_of(args.seeds), args.workers)
    if args.step in ("all", "report"):
        report(peach, out, args.campaign.resolve(), subjects)


if __name__ == "__main__":
    main()
