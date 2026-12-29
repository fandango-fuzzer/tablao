#!/usr/bin/env python3
"""Generate equivalent specification rewrites and measure their partitions.

The full study uses seeds 0-29; --smoke uses WAVE and seeds 0-1. Results are saved below
<campaign>/specs/<format>/ with the rewritten grammars, their hashes, inferred classes,
and independent labels. --widening additionally runs the optional widening checks.

Usage: python scripts/specrq.py CAMPAIGN [--smoke] [--jobs N]
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from harness import specvariants as sv  # noqa: E402

LARGE = ("bmp_large", "cbor_large", "json_large", "png_large", "tar_large", "tga_large",
         "wave_large", "xml_large")
QUICK = ("wave_large", "png_large")
SMOKE = ("wave_large",)
SEEDS = tuple(range(30))
WIDEN_INPUTS = 100


# ------------------------------------------------------------------------- tree helpers


def _first_node(tree, name: str):
    stack = [tree]
    while stack:
        node = stack.pop()
        if node.symbol.is_non_terminal and node.symbol.name() == name:
            return node
        stack.extend(reversed(node.children))
    return None


def _has_node(tree, names: set[str]) -> bool:
    stack = [tree]
    while stack:
        node = stack.pop()
        if node.symbol.is_non_terminal and node.symbol.name() in names:
            return True
        stack.extend(node.children)
    return False


def signature(tree, fields: list[tuple[str, bool]]) -> list:
    """The values of the original's split categories in one input: the bytes (hex) of a literal
    choice, the alternative (child nonterminal) of a structural one; None if absent."""
    values = []
    for name, is_literal in fields:
        node = _first_node(tree, name)
        if node is None:
            values.append(None)
            continue
        if not is_literal and node.children and node.children[0].symbol.is_non_terminal:
            values.append(node.children[0].symbol.name())
        else:
            values.append(node.to_bytes().hex())
    return values


# ------------------------------------------------------------------------------ units


def unit_run(subject: str, fan: Path, seed: int, n: int, limit: float, fields, out: Path):
    """Tablao on one variant until `n` valid inputs: declared labels, classes, signatures.
    With `fields` None (the original) the signature fields are the run's own split
    categories."""
    from harness import formats
    from harness.generation import collect
    spec = formats.load(subject)
    started = time.perf_counter()
    run = collect(str(fan), "tablao", seed, limit, spec.valid, target=n)
    if fields is None:
        text = fan.read_text()
        fields = [(s, sv.flatten(text, s) is not None)
                  for s in (run.inference or {}).get("split_symbols") or []
                  if sv.has_rule(text, s)]
    labels = []
    for raw in run.raws[:n]:
        try:
            labels.append(str(spec.class_of(raw)))
        except Exception:
            labels.append("None")
    record = {
        "subject": subject, "fan": fan.name, "seed": seed, "n": n, "labels": labels,
        "generator_classes": run.generator_classes[:n], "class_labels": run.class_labels,
        "fields": fields,
        "signatures": [signature(t, fields) if t is not None else None
                       for t in run.trees[:n]],
        "inferred": len(run.class_labels) if run.class_labels else None,
        "inference": run.inference, "setup_seconds": run.setup_seconds,
        "generated": run.generated, "error": run.error, "declared": list(spec.classes),
        "wall": time.perf_counter() - started,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, default=str))
    if record["error"] or record["inferred"] is None:
        raise RuntimeError(f"rewrite run did not complete: {out}")


def _verdicts(spec, raws: list[bytes], harness_path) -> list[dict]:
    from harness import strict
    rows = []
    for raw in raws:
        try:
            must = strict.must(spec.harness_dir, raw)
        except Exception as exc:
            must = [f"strict check failed: {type(exc).__name__}"]
        try:
            valid = bool(spec.valid(raw))
        except Exception:
            valid = False
        rows.append({"must": must[:3], "rejected_standard": bool(must),
                     "rejected_reader": not sv.reader_accepts(spec, raw, harness_path),
                     "valid": valid})
    return rows


def unit_widen(subject: str, fan: Path, widening: dict, n: int, limit: float, out: Path,
               harness_path):
    """Tablao on one widening (seed 0, every output kept) and each output's verdicts. When
    fewer than a quarter of Tablao's outputs use the widened distinction within the
    widening's constraints (its classes cannot be built), Fandango's own generator adds
    `n` more, so that every split category is measured."""
    import logging

    from fandango.api import Fandango
    from fandango.constraints.constraint import Constraint
    from harness import formats
    from harness.generation import collect
    spec = formats.load(subject)
    started = time.perf_counter()
    with open(fan) as handle:
        hard = [c for c in Fandango(handle, logging_level=logging.CRITICAL).constraints
                if isinstance(c, Constraint)]

    def verdicts(run, generator: str) -> list[dict]:
        rows = _verdicts(spec, run.raws, harness_path)
        for row, tree, raw in zip(rows, run.trees, run.raws):
            if widening["kind"] == "complement":
                node = _first_node(tree, widening["symbol"])
                row["exercised"] = (node is not None
                                    and node.to_bytes().hex() not in widening["values"])
            else:
                row["exercised"] = _has_node(tree, set(widening["markers"]))
            try:
                row["in_language"] = all(c.check(tree) for c in hard)
            except Exception:
                row["in_language"] = False
            row["generator"], row["input"] = generator, raw.hex()
        return rows

    run = collect(str(fan), "tablao", 0, limit, lambda raw: True, target=n)
    rows = verdicts(run, "tablao")
    errors = {"tablao": run.error}
    if sum(r["exercised"] and r["in_language"] for r in rows) < n / 4:
        fallback = collect(str(fan), "fandango", 0, limit, lambda raw: True, target=n)
        rows += verdicts(fallback, "fandango")
        errors["fandango"] = fallback.error
    record = {"subject": subject, "widening": widening["name"], "kind": widening["kind"],
              "symbol": widening["symbol"], "reader": sv.reader_name(spec), "inputs": rows,
              "setup_seconds": run.setup_seconds, "generated": run.generated,
              "error": "; ".join(f"{k}: {v}" for k, v in errors.items() if v) or None,
              "generators": sorted({r["generator"] for r in rows}),
              "wall": time.perf_counter() - started}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record))


def unit_control(subject: str, fan: Path, n: int, limit: float, out: Path, campaign: Path,
                 harness_path):
    """The same verdicts on `n` inputs of the original (P1's Tablao inputs if present)."""
    from harness import formats
    from harness.generation import collect
    spec = formats.load(subject)
    suites = campaign / "p1" / subject / "seed_0.suites.json.gz"
    source = "p1"
    try:
        raws = [bytes.fromhex(h) for h in json.loads(gzip.open(suites).read())["tablao"][:n]]
    except (OSError, KeyError, ValueError):
        raws, source = collect(str(fan), "tablao", 0, limit, lambda raw: True, target=n).raws, \
            "generated"
    rows = _verdicts(spec, raws, harness_path)
    for row in rows:
        row["exercised"], row["in_language"] = True, True
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"subject": subject, "widening": "control", "source": source,
                               "reader": sv.reader_name(spec), "inputs": rows}))


# --------------------------------------------------------------------------- planning


def _complete_run(path: Path) -> bool:
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    return (isinstance(record, dict) and record.get("inferred") is not None
            and not record.get("error"))


def _split_symbols(subject: str, directory: Path, text: str, limit: float, seed: int = 0
                   ) -> list[str]:
    """The original's split categories, from its seed-0 run (run first if needed)."""
    record = directory / "runs" / f"original_seed{seed}.json"
    if not _complete_run(record):
        _spawn(["run", subject, str(directory / "variants" / "original.fan"), str(seed),
                str(len(_declared(subject))), str(limit), "auto", str(record)], seed)
    if not _complete_run(record):
        raise RuntimeError(f"original inference did not complete: {record}")
    inference = json.loads(record.read_text()).get("inference") or {}
    return list(inference.get("split_symbols") or [])


def _declared(subject: str) -> tuple:
    from harness import formats
    return formats.load(subject).classes


def _spawn(arguments: list[str], seed: int) -> None:
    """Run one unit in a process of its own. Fandango prints every constraint evaluation that
    raises, which a widened specification does all the time (a value outside a lookup table),
    so the unit's stderr is kept and shown only, in its last lines, if the unit fails."""
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    done = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--unit", *arguments],
                          env=env, check=False, cwd=str(ROOT), stderr=subprocess.PIPE,
                          text=True, errors="replace")
    if done.returncode != 0:
        tail = "\n".join(done.stderr.strip().splitlines()[-20:])
        raise RuntimeError(f"unit {' '.join(arguments)} exited {done.returncode}:\n{tail}")


def plan(subject: str, campaign: Path, seeds, widen_n: int, limit: float,
         harness_root: Path | None, *, include_widening: bool = False) -> list[list[str]]:
    """Write the variants of one subject and return the units still to run."""
    from harness import formats
    spec = formats.load(subject)
    directory = campaign / "specs" / subject
    (directory / "variants").mkdir(parents=True, exist_ok=True)
    text = spec.fan_path.read_text()
    (directory / "variants" / "original.fan").write_text(text)
    symbols = _split_symbols(subject, directory, text, limit)
    fields = [(s, sv.flatten(text, s) is not None) for s in symbols if sv.has_rule(text, s)]
    manifest = {"subject": subject, "split_symbols": symbols, "fields": fields,
                "k": len(spec.classes), "seeds": list(seeds),
                "variants": {"original": {"kind": "original", "sha256": sv.sha256(text)}}}
    for name, rewrite in sv.REWRITES.items():
        variant = rewrite(text, symbols)
        if variant == text:
            manifest["variants"][name] = {"kind": "rewrite", "skipped": "no change"}
            continue
        (directory / "variants" / f"{name}.fan").write_text(variant)
        manifest["variants"][name] = {"kind": "rewrite", "sha256": sv.sha256(variant)}
    widenings = sv.widenings(text, symbols, subject) if include_widening else []
    for widening in widenings:
        (directory / "variants" / f"widen_{widening.name}.fan").write_text(widening.text)
        manifest["variants"][f"widen_{widening.name}"] = {
            "kind": "widening", "sha256": sv.sha256(widening.text), "how": widening.kind,
            "symbol": widening.symbol}
    # A complement widens the helpers its values are derived through as well.
    covered = {w.symbol for w in widenings} | {
        h for w in widenings if w.kind == "complement" for h in sv.helpers(text, w.symbol)}
    manifest["not_widened"] = [s for s in symbols if s not in covered]
    (directory / "variants.json").write_text(json.dumps(manifest, indent=1))
    harness = (harness_root / spec.harness_dir / f"{spec.binary or spec.name}_harness"
               if harness_root else spec.harness_path)
    units: list[list[str]] = []
    k = str(len(spec.classes))
    for name, entry in manifest["variants"].items():
        if entry["kind"] not in ("original", "rewrite") or "skipped" in entry:
            continue
        for seed in seeds:
            out = directory / "runs" / f"{name}_seed{seed}.json"
            if not _complete_run(out):
                units.append(["run", subject, str(directory / "variants" / f"{name}.fan"),
                              str(seed), k, str(limit),
                              "auto" if name == "original" else json.dumps(fields), str(out)])
    for widening in widenings:
        out = directory / "widen" / f"{widening.name}.json"
        if not out.exists():
            description = {"name": widening.name, "kind": widening.kind,
                           "symbol": widening.symbol, "values": list(widening.values),
                           "markers": list(widening.markers)}
            units.append(["widen", subject,
                          str(directory / "variants" / f"widen_{widening.name}.fan"),
                          json.dumps(description), str(widen_n), str(limit), str(out),
                          str(harness)])
    control = directory / "widen" / "control.json"
    if widenings and not control.exists():
        units.append(["control", subject, str(directory / "variants" / "original.fan"),
                      str(widen_n), str(limit), str(control), str(campaign), str(harness)])
    return units


def _unit_main(arguments: list[str]) -> None:
    kind, subject = arguments[0], arguments[1]
    if kind == "run":
        fan, seed, n, limit, fields, out = arguments[2:8]
        unit_run(subject, Path(fan), int(seed), int(n), float(limit),
                 None if fields == "auto" else [tuple(f) for f in json.loads(fields)], Path(out))
    elif kind == "widen":
        fan, widening, n, limit, out, harness = arguments[2:8]
        unit_widen(subject, Path(fan), json.loads(widening), int(n), float(limit), Path(out),
                   Path(harness))
    elif kind == "control":
        fan, n, limit, out, campaign, harness = arguments[2:8]
        unit_control(subject, Path(fan), int(n), float(limit), Path(out), Path(campaign),
                     Path(harness))


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--unit":
        _unit_main(sys.argv[2:])
        return
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--subjects", help="comma list (default: the large specs)")
    scale = parser.add_mutually_exclusive_group()
    scale.add_argument("--quick", action="store_true", help="wave and png, seed 0 only")
    scale.add_argument("--smoke", action="store_true",
                       help="wave, seeds 0-1, 20 inputs per widening, 30 s per run")
    parser.add_argument("--seeds", default=",".join(map(str, SEEDS)))
    parser.add_argument("--widening", action="store_true", help="also run the optional widening experiment")
    parser.add_argument("--widen-inputs", type=int, default=WIDEN_INPUTS)
    parser.add_argument("--limit", type=float, default=600.0, help="seconds per run")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--harness-root", type=Path,
                        help="csubjects directory holding built harnesses (default: ROOT)")
    args = parser.parse_args()
    subjects = (args.subjects.split(",") if args.subjects else
                list(SMOKE) if args.smoke else list(QUICK) if args.quick else list(LARGE))
    seeds = [0, 1] if args.smoke else [0] if args.quick else [int(s) for s in args.seeds.split(",")]
    if args.smoke:
        args.widen_inputs, args.limit = min(args.widen_inputs, 20), min(args.limit, 30.0)
    units = []
    failures = []
    for subject in subjects:
        try:
            units += plan(subject, args.campaign, seeds, args.widen_inputs, args.limit,
                          args.harness_root, include_widening=args.widening)
        except Exception as exc:  # a subject whose variants cannot be made is reported
            failures.append(subject)
            print(f"{subject}: {type(exc).__name__}: {exc}", flush=True)
    print(f"{len(units)} units", flush=True)

    def one(unit):
        started = time.perf_counter()
        seed = int(unit[3]) if unit[0] == "run" else 0
        _spawn(unit, seed)
        print(f"  {unit[0]} {unit[1]} {Path(unit[2]).stem}"
              f"{' seed ' + unit[3] if unit[0] == 'run' else ''}"
              f" {time.perf_counter() - started:.0f} s", flush=True)

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        list(pool.map(one, units))
    if failures:
        raise SystemExit("could not prepare variants: " + ", ".join(failures))


if __name__ == "__main__":
    main()
