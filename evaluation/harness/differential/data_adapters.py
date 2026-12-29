"""Adapter constructors of the JSON policy (json_policy.py).

Besides the C drivers of registry.py, JSON uses C++ drivers (drivers/cxx.h), a second
Python driver (drivers/pydata.py), a second Go program (drivers/godata), a second Rust program
(drivers/rsdata) and a Node.js driver (drivers/node/driver.mjs) whose npm packages are
installed into build/differential/node by build.sh.
"""
from __future__ import annotations

import shutil

from harness.differential.core import BatchDriver
from harness.differential.registry import BIN, BUILD, PYTHON, ROOT

PYDATA = ROOT / "harness" / "differential" / "drivers" / "pydata.py"
NODE_DRIVER = ROOT / "harness" / "differential" / "drivers" / "node" / "driver.mjs"
NODE_MODULES = BUILD / "node" / "node_modules"
NODE = shutil.which("node") or "/opt/homebrew/bin/node"
NODE_VERSION = "system package"


def cxx(name: str, version: str, binary: str, normalize, note: str = "") -> BatchDriver:
    return BatchDriver(name, version, "C++ (ASan+UBSan)", [BIN / binary], normalize=normalize,
                       note=note)


def pydata(name: str, version: str, implementation: str, normalize, note: str = "",
           language: str = "Python") -> BatchDriver:
    return BatchDriver(name, version, language, [PYTHON, "-I", PYDATA, implementation],
                       normalize=normalize, note=note, startup=20.0)


def godata(name: str, version: str, implementation: str, normalize, note: str = ""
           ) -> BatchDriver:
    return BatchDriver(name, version, "Go", [BIN / "godata", implementation],
                       normalize=normalize, note=note)


def rsdata(name: str, version: str, implementation: str, normalize, note: str = ""
           ) -> BatchDriver:
    return BatchDriver(name, version, "Rust", [BIN / "rsdata", implementation],
                       normalize=normalize, note=note)


def node(name: str, version: str, implementation: str, normalize, package: str | None = None,
         note: str = "") -> BatchDriver:
    """A Node.js implementation; `package` names the npm package it needs, if any."""
    driver = BatchDriver(name, version, "JavaScript", [NODE, NODE_DRIVER, implementation],
                         normalize=normalize, note=note, startup=20.0,
                         env={"DIFF_NODE_MODULES": str(NODE_MODULES)})

    def available() -> bool:
        return bool(shutil.which(NODE)) and (package is None or (NODE_MODULES / package).is_dir())

    driver.available = available
    return driver
