#!/usr/bin/env python3
"""Write MANIFEST.json: the hashes and versions behind a campaign's records.

For every subject: its specification, the instrumented parser binary, and the plug-in module
(oracle, labeller). A plug-in imports other modules of the harness, so one digest covers every
Python file of `harness/`, next to the per-plug-in hashes. For the code: one digest over every
Python file of the vendored fork (`fandango/src`) and one over the evaluation scripts, plus the
commit when Git metadata is available (it is excluded from the Docker image). For the tools:
the LLVM and Python versions, and the machine. Usage:

    .venv/bin/python scripts/manifest.py --output results/campaign/MANIFEST.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from harness import formats  # noqa: E402
from harness.formats.base import llvm_bin, sha256  # noqa: E402

ANALYSIS = ("harness/arms.py", "harness/effects.py", "harness/metrics.py",
            "harness/generation.py", "harness/subjects.py", "scripts/unit.py",
            "scripts/campaign.py", "scripts/defects.py",
            "harness/specvariants.py", "scripts/specrq.py", "scripts/specs_analysis.py",
            "scripts/analyze.py", "scripts/figures.py", "scripts/paper_figures.py",
            "scripts/paper.py", "scripts/bug_catalog.py", "../BUGS.md", "peach/run.py",
            "peach/analyze.py", "peach/coverage.py", "peach/branches.py", "peach/rq4.py",
            "scripts/paper_tables.py", "scripts/prose_values.py", "scripts/verify.py", "scripts/render_assets.py",
            "scripts/claims.py",
            "peach/express.py", "peach/make_pits.py", "Dockerfile",
            "evaluate.sh")


def digest(paths: list[Path]) -> str:
    """SHA-256 over sorted (relative path, content) pairs."""
    hasher = hashlib.sha256()
    for path in sorted(paths):
        hasher.update(str(path.relative_to(ROOT.parent)).encode() + b"\0" + path.read_bytes())
    return hasher.hexdigest()


def run(*command: str) -> str:
    try:
        return subprocess.run(command, capture_output=True, text=True, cwd=ROOT).stdout.strip()
    except FileNotFoundError:  # no git in a copy without history
        return ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    entries = {}
    for name in formats.names():
        spec = formats.load(name)
        module = ROOT / "harness" / "formats" / f"{name}.py"
        entries[name] = {
            "specification": spec.fan, "specification_sha256": sha256(spec.fan_path),
            "parser": spec.parser,
            "parser_binary_sha256": sha256(spec.harness_path) if spec.harness_path.exists() else None,
            "plugin_sha256": sha256(module),
            "declared_classes": len(spec.classes),
        }
    commit = run("git", "rev-parse", "HEAD") or None
    manifest = {
        "commit": commit,
        "dirty": bool(run("git", "status", "--porcelain", "--untracked-files=no"))
        if commit else None,
        "fork_source_sha256": digest(list((ROOT.parent / "fandango" / "src").rglob("*.py"))),
        "analysis_sha256": digest([ROOT / p for p in ANALYSIS]),
        "analysis_files": list(ANALYSIS),
        "templates_sha256": digest([p for p in (ROOT / "templates").rglob("*") if p.is_file()]),
        "peach_pits_sha256": digest(list((ROOT / "peach/pits").glob("*.xml"))),
        "harness_source_sha256": digest(list((ROOT / "harness").rglob("*.py"))),
        "formats": entries,
        "llvm": (run(f"{llvm_bin()}/clang", "--version").splitlines() or [None])[0],
        "python": sys.version.split()[0],
        "packages_sha256": hashlib.sha256(run(sys.executable, "-m", "pip", "freeze").encode())
                                  .hexdigest(),
        "machine": {"platform": platform.platform(), "processor": platform.processor(),
                    "cores": os.cpu_count(), "architecture": platform.machine(),
                    "workers": os.environ.get("WORKERS")},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(entries)} formats; fork {manifest['fork_source_sha256'][:12]}; "
          f"analysis {manifest['analysis_sha256'][:12]}; commit {(commit or 'unavailable')[:12]}"
          f"{' (dirty)' if manifest['dirty'] else ''}")


if __name__ == "__main__":
    main()
