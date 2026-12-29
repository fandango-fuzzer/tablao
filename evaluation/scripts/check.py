#!/usr/bin/env python3
"""Check that every component of the evaluation is installed and works (`evaluate.sh check`).

    Python packages   the engine, the harness and the analysis import
    generators        Tablao and Fandango each build a few valid inputs from a specification
    parsers           every subject's instrumented parser exists and coverage can be measured
    differential      every subject's registered implementations are built

Prints one line per check and exits with status 1 if any fails.
"""
from __future__ import annotations

import importlib
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]

FAILED: list[str] = []


def check(name: str, function) -> None:
    try:
        detail = function()
        print(f"  ok      {name}{f': {detail}' if detail else ''}", flush=True)
    except Exception as exc:  # report every failure, not only the first
        FAILED.append(name)
        print(f"  FAILED  {name}: {type(exc).__name__}: {exc}", flush=True)
        if "-v" in sys.argv:
            traceback.print_exc()


def packages() -> str:
    for module in ("fandango", "fandango.evolution.algorithm.tablao", "harness.formats",
                   "harness.differential.registry", "matplotlib", "PIL", "png"):
        importlib.import_module(module)
    import fandango

    return f"fandango {fandango.version()}, Python {sys.version.split()[0]}"


def generator(arm: str):
    def run() -> str:
        from harness import formats
        from harness.generation import collect

        spec = formats.load("png")
        result = collect(str(spec.fan_path), arm, 0, 120.0, spec.valid, target=5)
        if len(result.raws) < 5:
            raise RuntimeError(f"{len(result.raws)} of 5 valid inputs ({result.error})")
        return "5 valid PNG inputs"
    return run


def parsers() -> str:
    from harness import formats
    from harness.generation import collect
    from harness.subjects import BENCHMARK

    missing = [name for name in formats.names() if not formats.load(name).harness_path.exists()]
    if missing:
        raise RuntimeError(f"not built: {', '.join(missing)} (scripts/build_parsers.sh)")
    spec = formats.load("png_large")
    suite = collect(str(spec.fan_path), "tablao", 0, 120.0, spec.valid, target=3).raws
    covered = spec.measure(suite)["branches"]
    if covered <= 0:
        raise RuntimeError("no branch covered on png_large")
    return f"{len(BENCHMARK)} subjects; png_large covers {covered} branches on 3 inputs"


def differential() -> str:
    from harness import formats
    from harness.differential import registry

    count, missing = 0, []
    bases = sorted({formats.load(n).binary or n for n in formats.names()})
    for base in bases:
        for implementation in registry.implementations(base):
            count += 1
            if not implementation.available():
                missing.append(f"{base}/{implementation.name}")
    if missing:
        raise RuntimeError(f"not built: {', '.join(missing)} (harness/differential/build.sh)")
    return f"{count} implementations"


def peach() -> str:
    from peach.run import PEACH_EXE, run_seed

    if not PEACH_EXE.is_file():
        raise FileNotFoundError(PEACH_EXE)
    with tempfile.TemporaryDirectory() as folder:
        record = run_seed("png_large", 0, 2.0, Path(folder) / "Free", False, "Free")
        if not record["inputs"]:
            raise RuntimeError("Peach produced no PNG input")
    return "Mono and Peach produce PNG inputs"


def main() -> None:
    print("Checking the evaluation's components:", flush=True)
    check("Python packages", packages)
    check("Tablao generates", generator("tablao"))
    check("Fandango generates", generator("fandango"))
    check("instrumented parsers", parsers)
    check("differential implementations", differential)
    check("Peach", peach)
    print("all checks passed" if not FAILED else f"{len(FAILED)} checks failed: "
          + ", ".join(FAILED))
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
