"""Shared pieces of the WAVE adapters (harness/differential/wave.py).

The drivers live in drivers/: C drivers built by build.sh (group `media`), drivers/pymedia.py
in build/differential/venv, drivers/gomedia (`gomedia`), drivers/rsmedia (`rsmedia`) and
drivers/java/MediaDriver.java. Their value shape is described in drivers/media.h.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from harness.differential.core import BatchDriver, PerInput
from harness.differential.registry import BIN, BUILD, JAVA, PYTHON, ROOT, SYSTEM

PYMEDIA = ROOT / "harness" / "differential" / "drivers" / "pymedia.py"

JDK = FFMPEG = SYSTEM


def c(name: str, version: str, binary: str, normalize, note: str = "") -> BatchDriver:
    return BatchDriver(name, version, "C (ASan+UBSan)", [BIN / binary], normalize=normalize,
                       note=note)


def py(name: str, version: str, implementation: str, normalize, note: str = "") -> BatchDriver:
    return BatchDriver(name, version, "Python", [PYTHON, "-I", PYMEDIA, implementation],
                       normalize=normalize, note=note, startup=20.0)


def go(name: str, version: str, implementation: str, normalize, note: str = "") -> BatchDriver:
    return BatchDriver(name, version, "Go", [BIN / "gomedia", implementation],
                       normalize=normalize, note=note)


def rust(name: str, version: str, implementation: str, normalize, note: str = "") -> BatchDriver:
    return BatchDriver(name, version, "Rust", [BIN / "rsmedia", implementation],
                       normalize=normalize, note=note)


def java(name: str, version: str, fmt: str, normalize, note: str = "") -> BatchDriver:
    # Without a core dump a fatal JVM error ends in _exit(1), not abort() and a crash report.
    driver = BatchDriver(name, version, "Java", [JAVA, "-XX:-CreateCoredumpOnCrash", "-cp",
                                                 BUILD / "java", "MediaDriver", fmt],
                         normalize=normalize, note=note, startup=20.0)
    driver.available = lambda: JAVA.exists() and (BUILD / "java" / "MediaDriver.class").exists()
    return driver


def tool(name: str, version: str, program: str, argv: Callable[[Path, Path], list[str]],
         parse: Callable, normalize, note: str = "", timeout: float = 30.0) -> PerInput:
    return PerInput(name, version, "C (system build)", program, argv, parse,
                    normalize=normalize, note=note, timeout=timeout)
