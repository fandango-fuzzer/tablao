"""Derived measurements used directly in the evaluation's prose."""
from __future__ import annotations

import json
import statistics
from pathlib import Path


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def partitions_and_checks(campaign: Path, names: list[str]) -> dict:
    """Per format, over the first 300 valid inputs of Tablao's runs: the median adjusted Rand index
    of the inferred and the labeled classes, the labels whose inputs one run spreads over several
    inferred classes, and the parser branches against the variant without adaptive random testing.
    Over the ten-minute runs: Tablao's inputs and those that pass the independent checks."""
    from scripts.analyze import family, test
    from scripts.specs_analysis import adjusted_rand

    agreement, tests, checked = {}, [], {"inputs": 0, "valid": 0}
    for name in names:
        records = [json.loads(path.read_text())
                   for path in sorted((campaign / "p1" / name).glob("seed_*.json"))]
        indices, split = [], 0
        for record in records:
            table = record.get("tablao", {}).get("generator_vs_declared") or {}
            pairs = [(inferred, label) for inferred, row in table.items()
                     for label, count in row.items() for _ in range(count)]
            if pairs:
                indices.append(adjusted_rand(pairs))
                where = {}
                for inferred, label in pairs:
                    where.setdefault(label, set()).add(inferred)
                split += sum(len(classes) > 1 for classes in where.values())
        agreement[name] = {"ari_median": median(indices), "runs": len(indices),
                           "split_labels": split}
        both = [record for record in records if record.get("tablao", {}).get("branches") is not None
                and record.get("tablao-noart", {}).get("branches") is not None]
        if both:
            tests.append({"format": name, "metric": "branches@300", **test(
                *([record[arm]["branches"] for record in both]
                  for arm in ("tablao", "tablao-noart")), 10_000)})
        for path in (campaign / "long" / name).glob("seed_*.json"):
            run = json.loads(path.read_text()).get("tablao", {})
            checked["inputs"] += run.get("generated", 0)
            checked["valid"] += run.get("attained", 0)
    return {"partition_agreement": agreement, "noart_branches": family(tests),
            "independent_checks": checked}


def values(campaign: Path, decision: dict) -> dict:
    result = partitions_and_checks(campaign, [s["format"] for s in decision["subjects"]])
    result["rewrite_sensitivity"] = {}
    for name, variants in decision["rq1"].get("invariance", {}).items():
        original = variants.get("original", {}).get("within_k_median")
        measured = {key: row["within_k_median"] for key, row in variants.items()
                    if row.get("within_k_median") is not None}
        if original is not None and measured:
            result["rewrite_sensitivity"][name] = {
                "k": variants["original"]["k"], "class_counts": measured,
                "range": max(measured.values()) - min(measured.values()),
                "maximum_change_from_original": max(abs(value - original)
                                                    for value in measured.values())}
    k_total = sum(s["classes_producible"] for s in decision["subjects"])
    peach_path = campaign / "peach/Free/branches-numbers.json"
    peach = json.loads(peach_path.read_text()) if peach_path.exists() else {}
    if peach:
        result["peach_classes_at_k_pct"] = 100 * sum(
            row["classes_median"] for row in peach.values()) / k_total if k_total else None

    code = (decision["testing"].get("code_classes") or {}).get("subjects", {})
    result["class_prediction"] = {
        "accuracy_median": median(row.get("accuracy") for row in code.values()),
        "size_median": median(row.get("size") for row in code.values()),
        "permutation_max": max((row["null_max"] for row in code.values()
                                if row.get("null_max") is not None), default=None),
    }
    result["time_to_300_seconds"] = {}
    for subject in decision["subjects"]:
        name = subject["format"]
        records = [json.loads(path.read_text())
                   for path in (campaign / "p1" / name).glob("seed_*.json")]
        result["time_to_300_seconds"][name] = {}
        for arm in ("tablao", "tablao-noturns", "tablao-nopartition", "fandango"):
            entries = [record[arm] for record in records if arm in record]
            times = [entry["arrival_seconds"][299] for entry in entries
                     if len(entry.get("arrival_seconds", [])) >= 300]
            result["time_to_300_seconds"][name][arm] = {
                "median_after_setup": median(times), "reached_300": len(times),
                "runs": len(records), "setup_median": median(
                    entry.get("setup_seconds") for entry in entries)}

    result["long_class_totals"] = {
        arm: sum(row["k"] - row["arms"][arm]["missed_600"]
                 for row in decision["rq2"].values() if arm in row["arms"])
        for arm in ("tablao", "tablao-noturns", "tablao-nopartition", "fandango")}
    long = decision["testing"].get("long_coverage", {})
    result["long_branch_gains"] = {
        name: {arm: row["tablao"]["end"] - row[arm]["end"]
               for arm in row if arm != "tablao"}
        for name, row in long.items() if "tablao" in row}
    result["long_branch_tests"] = decision["testing"].get("long_tests", {})

    result["branch_gain_at_k"] = {}
    for other in ("fandango", "peach"):
        tests = (decision["testing"]["coverage"]["tests"][other]["branches@k"]["tests"]
                 if other == "fandango" else
                 [row["statistics"]["branches"] for row in peach.values()])
        ratios = {row["format"]: 100 * (row["median"] / row["median_other"] - 1)
                  for row in tests if row["median_other"] > 0}
        ours = sum(row["median"] for row in tests)
        theirs = sum(row["median_other"] for row in tests)
        result["branch_gain_at_k"][other] = {
            "per_format_relative_pct": ratios,
            "median_relative_pct": median(ratios.values()),
            "mean_relative_pct": statistics.mean(ratios.values()) if ratios else None,
            "maximum_relative_pct": max(ratios.values(), default=None),
            "aggregate_relative_pct": 100 * (ours / theirs - 1) if theirs else None,
            "zero_baseline_formats": [row["format"] for row in tests if not row["median_other"]],
            "tests": tests}

    best = {}
    for row in decision["testing"]["coverage"]["tests"]["fandango"]["branches@k"]["tests"]:
        name = row["format"]
        if name in peach:
            baseline = max(row["median_other"], peach[name]["median"])
            if baseline:
                best[name] = 100 * (row["median"] / baseline - 1)
    result["branch_gain_over_stronger_baseline_at_k"] = {
        "per_format_relative_pct": best,
        "mean_relative_pct": statistics.mean(best.values()) if best else None,
        "median_relative_pct": median(best.values()),
        "maximum_relative_pct": max(best.values(), default=None)}
    result["wave_discovery"] = {}
    wave = decision["rq3"]["curves"].get("wave_large")
    if wave:
        for arm, row in wave["arms"].items():
            result["wave_discovery"][arm] = {
                kind: 100 * row[kind][-1][1] / wave["k"] if row[kind] and wave["k"] else None
                for kind in ("observed", "predicted")}
    replay_path = campaign / "peach/Free/RQ4/COMPARISON.json"
    if replay_path.exists():
        replay = json.loads(replay_path.read_text())
        result["peach_deviation_comparison"] = {}
        for instrument, key in (("implementations", "implementation_deviations_median"),
                                ("readers", "reader_deviations_median")):
            shared = decision["rq4"].get(instrument, {}).get("medians", {})
            result["peach_deviation_comparison"][instrument] = {
                str(n): {name: {"tablao": shared[name]["tablao"][f"deviations@{n}"],
                                "peach": row[key][str(n)]}
                         for name, row in replay["formats"].items()
                         if name in shared and str(n) in row[key]}
                for n in (30, 300)}
    return result
