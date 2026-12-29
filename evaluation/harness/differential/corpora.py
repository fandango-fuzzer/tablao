#!/usr/bin/env python3
"""Assemble the public WAVE test files that fetch.py downloaded into corpus directories for
`run.py --corpus`, one subdirectory per source:

    .venv/bin/python -m harness.differential.corpora build/differential/corpus

writes (as copies)
    wave/public/<source>/  the decoders' sample files and Kabal's WAVE samples
    wave/fuzz/hound/       hound's fuzzing regressions (malformed files)
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "build" / "differential" / "src"


def sources() -> dict[str, list[Path]]:
    """corpus subdirectory -> files."""
    def files(directory: Path, pattern: str) -> list[Path]:
        return sorted(directory.glob(pattern)) if directory.is_dir() else []

    hound = files(SRC / "hound-tests", "*.wav")
    return {
        "wave/public/hound": [p for p in hound if not p.name.startswith(("crash-", "oom-"))],
        "wave/public/scipy": files(SRC / "scipy-wav-tests", "*.wav"),
        "wave/public/go-audio": files(SRC / "go-audio-wav-tests", "*.wav"),
        "wave/public/cpython": files(SRC / "cpython-audiodata", "*.wav"),
        "wave/public/afsp": files(SRC / "afsp-wave-samples", "*.wav"),
        "wave/fuzz/hound": [p for p in hound if p.name.startswith(("crash-", "oom-"))],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    for name, paths in sources().items():
        target = args.directory / name
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)
        for path in paths:
            shutil.copyfile(path, target / path.name)
        print(f"{name}: {len(paths)} files")


if __name__ == "__main__":
    main()
