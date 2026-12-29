#!/usr/bin/env python3
"""Tables of the specification-dependence research question, from `<campaign>/specs/`.

`specification_dependence(campaign)` reads what `scripts/specrq.py` wrote and returns a
dictionary with one part per question:

- necessity, per subject and widening: the share of the widening's inputs that use the widened
  distinction (`exercised`), and of those that also satisfy the widening's own constraints the
  shares rejected by the standard's MUST rules, by the format's third-party reader, and by
  either, with Wilson 95% intervals; the same shares on the original's inputs (`control`).
- invariance, per subject and rewrite: the inferred classes, the fields lifted into the
  grammar, the adjusted Rand index of the rewrite's partition against the original's over the
  split-field signatures (1 when the classes are the same up to their names), and the
  declared classes within the first k inputs per seed, their median and the Vargha-Delaney
  A12 against the original's (0.5 when neither is larger).

`markdown(result)` renders one table per part. Usage:

    .venv/bin/python scripts/specs_analysis.py results/campaign
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

REWRITES = ("reorder", "membership", "disjunction", "inline", "combined")


def wilson(successes: int, total: int, z: float = 1.959964) -> tuple[float, float] | None:
    """The Wilson score interval of a binomial proportion."""
    if total == 0:
        return None
    p = successes / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return max(0.0, centre - half), min(1.0, centre + half)


def a12(xs: list[float], ys: list[float]) -> float | None:
    """Vargha-Delaney A12: the probability that a value of `xs` exceeds one of `ys`."""
    if not xs or not ys:
        return None
    greater = sum(1.0 if x > y else 0.5 if x == y else 0.0 for x in xs for y in ys)
    return greater / (len(xs) * len(ys))


def adjusted_rand(pairs: list[tuple]) -> float | None:
    """The adjusted Rand index of two labellings of the same items, given as (a, b) pairs."""
    total = len(pairs)
    if total < 2:
        return None

    def choose(n: int) -> float:
        return n * (n - 1) / 2

    index = sum(choose(n) for n in Counter(pairs).values())
    rows = sum(choose(n) for n in Counter(a for a, _b in pairs).values())
    columns = sum(choose(n) for n in Counter(b for _a, b in pairs).values())
    expected = rows * columns / choose(total)
    maximum = (rows + columns) / 2
    return 1.0 if maximum == expected else (index - expected) / (maximum - expected)


def _share(rows: list[dict], key: str) -> dict:
    hits = sum(bool(r[key]) for r in rows)
    return {"n": len(rows), "count": hits, "share": hits / len(rows) if rows else None,
            "ci": wilson(hits, len(rows))}


def _verdicts(record: dict) -> dict:
    rows = record.get("inputs", [])
    measured = [r for r in rows if r.get("exercised") and r.get("in_language", True)]
    for r in measured:
        r["rejected_either"] = r["rejected_standard"] or r["rejected_reader"]
    reasons = Counter(r["must"][0][:80] for r in measured if r.get("must"))
    return {
        "inputs": len(rows), "kind": record.get("kind"), "symbol": record.get("symbol"),
        "generators": record.get("generators") or ["tablao"],
        "reader": record.get("reader"), "error": record.get("error"),
        "exercised": (sum(bool(r.get("exercised")) for r in rows) / len(rows)) if rows else None,
        "measured": len(measured),
        "rejected_standard": _share(measured, "rejected_standard"),
        "rejected_reader": _share(measured, "rejected_reader"),
        "rejected_either": _share(measured, "rejected_either"),
        "rejected_oracle": _share([dict(r, rejected_oracle=not r["valid"]) for r in measured],
                                  "rejected_oracle"),
        "top_standard_messages": reasons.most_common(3),
    }


def _within_k(run: dict, k: int) -> int:
    return len({label for label in run["labels"][:k] if label != "None"})


def _runs(directory: Path, variant: str) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted((directory / "runs").glob(
        f"{variant}_seed*.json"))]


def _agreement(original: list[dict], variant: list[dict]) -> dict:
    """ARI of the variant's classes against the original's over the inputs whose signature
    the original's runs produced (fields absent from every variant input left out)."""
    signatures = [s for run in variant for s in (run.get("signatures") or []) if s]
    if not signatures:
        return {"ari": None, "matched": 0, "inputs": 0}
    keep = [i for i in range(len(signatures[0])) if any(s[i] is not None for s in signatures)]

    def project(sig):
        return json.dumps([sig[i] for i in keep])

    owners: dict = {}
    for run in original:
        labels = run.get("class_labels") or []
        for sig, cls in zip(run.get("signatures") or [], run.get("generator_classes") or []):
            if sig is not None and cls is not None:
                owners.setdefault(project(sig), Counter())[labels[cls]] += 1
    owner = {sig: counter.most_common(1)[0][0] for sig, counter in owners.items()}
    pairs, inputs = [], 0
    for run in variant:
        labels = run.get("class_labels") or []
        for sig, cls in zip(run.get("signatures") or [], run.get("generator_classes") or []):
            if sig is None or cls is None:
                continue
            inputs += 1
            if project(sig) in owner:
                pairs.append((owner[project(sig)], labels[cls]))
    return {"ari": adjusted_rand(pairs), "matched": len(pairs), "inputs": inputs,
            "determined": all(len(c) == 1 for c in owners.values())}


def specification_dependence(campaign: Path | str) -> dict:
    """Both parts for every subject under `<campaign>/specs` (see the module docstring)."""
    root = Path(campaign) / "specs"
    result: dict = {"necessity": {}, "invariance": {}, "not_widened": {}}
    for directory in sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else []:
        subject = directory.name
        manifest_path = directory / "variants.json"
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        k = manifest.get("k")
        result["not_widened"][subject] = manifest.get("not_widened", [])
        widen = {}
        for path in sorted((directory / "widen").glob("*.json")):
            widen[path.stem] = _verdicts(json.loads(path.read_text()))
        if widen:
            result["necessity"][subject] = widen
        original = _runs(directory, "original")
        if not original:
            continue
        k = k or len(original[0].get("declared") or [])
        base = [_within_k(r, k) for r in original]
        rows = {}
        for variant in ("original",) + REWRITES:
            entry = manifest.get("variants", {}).get(variant, {})
            if "skipped" in entry:
                rows[variant] = {"skipped": entry["skipped"]}
                continue
            runs = original if variant == "original" else _runs(directory, variant)
            if not runs:
                continue
            within = [_within_k(r, k) for r in runs]
            inference = runs[0].get("inference") or {}
            rows[variant] = {
                "seeds": len(runs), "k": k,
                "classes": statistics.median([r["inferred"] or 0 for r in runs]),
                "split": inference.get("split_symbols"),
                "lifted": inference.get("lifted_symbols"),
                "modes": inference.get("constraint_modes"),
                "within_k": within, "within_k_median": statistics.median(within),
                "a12": a12(within, base), "setup_seconds": statistics.median(
                    [r.get("setup_seconds") or 0 for r in runs]),
                "errors": [r["error"] for r in runs if r.get("error")],
                **_agreement(original, runs),
            }
        result["invariance"][subject] = rows
    return result


def _percent(share: dict) -> str:
    if not share or share.get("share") is None:
        return "n/a"
    low, high = share["ci"]
    return f"{100 * share['share']:.0f} [{100 * low:.0f}, {100 * high:.0f}]"


def markdown(result: dict) -> str:
    """One table per part."""
    lines = ["### Necessity: widening a distinction Tablao splits on", "",
             "| Subject | Widening | How | Inputs | Exercised % | Measured | "
             "Rejected by standard % | Rejected by reader % | Rejected by either % | "
             "Control, either % |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for subject, widen in result["necessity"].items():
        control = widen.get("control", {})
        for name, row in widen.items():
            if name == "control":
                continue
            exercised = "n/a" if row["exercised"] is None else f"{100 * row['exercised']:.0f}"
            how = row["kind"] + (" (+fandango)" if "fandango" in row["generators"] else "")
            lines.append(
                f"| {subject} | {name} | {how} | {row['inputs']} | {exercised} | "
                f"{row['measured']} | {_percent(row['rejected_standard'])} | "
                f"{_percent(row['rejected_reader'])} ({row['reader']}) | "
                f"{_percent(row['rejected_either'])} | "
                f"{_percent(control.get('rejected_either'))} |")
    lines += ["", "Shares of the measured inputs: those that use the widened distinction and "
                  "satisfy the widening's own constraints. (+fandango): Tablao built under a "
                  "quarter of them, so Fandango's generator added as many inputs again."]
    missing = {s: v for s, v in result.get("not_widened", {}).items() if v}
    if missing:
        lines += ["", "Split categories without a widening (structural choices with no literal "
                      "discriminator): " + "; ".join(f"{s}: {', '.join(v)}"
                                                    for s, v in missing.items())]
    if not any(result["necessity"].values()):
        lines = []
    lines += ["", "### Invariance: the same distinctions written another way", "",
              "ARI marked * is a lower bound: the original's split-field signature does not "
              "determine its class there (repeated or nested choices), so even the original "
              "against itself scores below 1.", "",
              "| Subject | Variant | Inferred classes | Lifted | ARI vs original | "
              "Classes within k (median) | Per seed | A12 vs original |",
              "|---|---|---|---|---|---|---|---|"]
    for subject, rows in result["invariance"].items():
        for name, row in rows.items():
            if "skipped" in row:
                lines.append(f"| {subject} | {name} | {row['skipped']} | | | | | |")
                continue
            ari = "n/a" if row["ari"] is None else f"{row['ari']:.2f}"
            if row["ari"] is not None and not row.get("determined", True):
                ari += "*"
            a = "n/a" if row["a12"] is None else f"{row['a12']:.2f}"
            lifted = ", ".join(row["lifted"] or []) or "-"
            lines.append(
                f"| {subject} | {name} | {row['classes']:g} | {lifted} | {ari} | "
                f"{row['within_k_median']:g} of {row['k']} | "
                f"{' '.join(map(str, row['within_k']))} | {a} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(markdown(specification_dependence(Path(sys.argv[1]))))
