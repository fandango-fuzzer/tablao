#!/usr/bin/env python3
"""Check a completed campaign's records and paper outputs, without rerunning generators."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from scripts import campaign, specrq


def verify(out: Path, mode: str) -> dict:
    stages = campaign.SMOKE if mode == "smoke" else campaign.STAGES
    subjects = campaign.BENCHMARK
    errors, counts = [], {}

    def read(path: Path):
        try:
            return json.loads(path.read_text())
        except (OSError, ValueError) as exc:
            errors.append(f"{path.relative_to(out)}: {exc}")
            return {}

    def require(condition, message):
        if not condition:
            errors.append(message)

    for stage_name, stage in stages.items():
        count = 0
        for subject in subjects:
            for seed in stage.seeds:
                path = out / stage_name / subject / f"seed_{seed}.json"
                record = read(path)
                planned = campaign.arms_for(subject, stage, seed)
                require(record.get("seed") == seed,
                        f"{stage_name}/{subject}/{seed}: seed metadata differs")
                require(not record.get("unit_error"), f"{stage_name}/{subject}/{seed}: unit failed")
                require(set(record.get("arm_order", [])) == set(planned),
                        f"{stage_name}/{subject}/{seed}: missing or unexpected configurations")
                for arm in planned:
                    require(arm in record, f"{stage_name}/{subject}/{seed}: no {arm} record")
                require(path.with_suffix(".suites.json.gz").is_file(),
                        f"{stage_name}/{subject}/{seed}: input corpus missing")
                count += bool(record)
        counts[stage_name] = count

    expected_seeds = stages["p1"].seeds
    for subject in subjects:
        for seed in expected_seeds:
            base = out / "peach/Free" / subject / f"seed_{seed}"
            record = read(base.with_suffix(".json"))
            require(record.get("test") == "Free", f"Peach/{subject}/{seed}: wrong test")
            require(base.with_suffix(".valid.json.gz").is_file(),
                    f"Peach/{subject}/{seed}: valid-input corpus missing")
        impl = read(out / "peach/Free/RQ4/implementations" / f"{subject}.json")
        require(set(impl.get("seeds", [])) == set(expected_seeds),
                f"Peach implementation replay/{subject}: incomplete seeds")
        read(out / "p1" / subject / "differential/SUMMARY.json")

    for subject in specrq.SMOKE if mode == "smoke" else subjects:
        directory = out / "specs" / subject
        manifest = read(directory / "variants.json")
        require(set(manifest.get("seeds", [])) == set(expected_seeds),
                f"specs/{subject}: incomplete seeds")
        require(set(manifest.get("variants", {})) >= {"original", *specrq.sv.REWRITES},
                f"specs/{subject}: missing rewrite variants")
        for name, entry in manifest.get("variants", {}).items():
            if entry["kind"] not in ("original", "rewrite") or "skipped" in entry:
                continue
            for seed in expected_seeds:
                record = read(directory / "runs" / f"{name}_seed{seed}.json")
                require(record.get("inferred") is not None,
                        f"specs/{subject}/{name}/{seed}: inference did not complete")
                require(not record.get("error"),
                        f"specs/{subject}/{name}/{seed}: rewrite run failed")

    paper = out / "analysis/paper"
    for filename in ("numbers.tex", "paper-values.json", "bugs-summary.json",
                     "tables/table1-subjects.tex", "tables/table2-coverage.tex",
                     "tables/table3-ablation.tex", "tables/table4-defects.tex",
                     "figures/eval_discovery.pdf", "figures/eval_codeclasses.pdf",
                     "figures/eval_ablation.pdf", "figures/figure1-specification.pdf",
                     "figures/figure2-approach.pdf", "tables/table1-subjects.pdf",
                     "tables/table2-coverage.pdf", "tables/table3-ablation.pdf",
                     "tables/table4-defects.pdf"):
        path = paper / filename
        require(path.is_file() and path.stat().st_size > 0, f"missing paper output: {filename}")
    keys = read(paper / "paper-values.json")
    # The reader population has recorded results only: a new campaign has no numbers of it.
    missing = [key for key in keys.get("missing", []) if not key.startswith("rq4/readers/")]
    require(not missing, f"missing numeric keys: {missing}")
    if mode == "full":
        unavailable = [key for key, value in keys.get("available", {}).items() if value == "--"]
        require(not unavailable, f"unavailable measurements: {unavailable}")
    analysis = read(out / "analysis/DECISION.json")
    checks = analysis.get("testing", {})
    require(not checks.get("labels_check", {}).get("mismatches"),
            "stored labels differ from the independent labeler")
    for subject, check in (checks.get("sides_check") or {}).items():
        require(not check.get("not_measured") and not check.get("failures"),
                f"{subject}: parser coverage measurements failed")
    report = {"mode": mode, "expected_seeds": list(expected_seeds), "units": counts,
              "errors": errors, "passed": not errors}
    (out / "VERIFICATION.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--mode", choices=("smoke", "full"), required=True)
    args = parser.parse_args()
    result = verify(args.campaign.resolve(), args.mode)
    for error in result["errors"]:
        print(error, file=sys.stderr)
    print("verification passed" if result["passed"] else "verification failed")
    raise SystemExit(0 if result["passed"] else 1)
