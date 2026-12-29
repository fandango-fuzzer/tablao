#!/usr/bin/env python3
"""Record every third-party piece of the differential harness in data/differential/MANIFEST.json.

fetch.py records the downloaded sources. This script adds what came from package registries and
the system: the packages of the Python implementations' environment, the Go modules and Rust
crates with the checksums of drivers/go/go.sum and drivers/rust/Cargo.lock, the system packages
the adapters use (Debian packages in the Docker image, Homebrew formulae on macOS), and the
toolchains. The JSON programs add drivers/godata/go.sum, drivers/rsdata/Cargo.lock and the
npm packages of drivers/node/package-lock.json.

    .venv/bin/python -I harness/differential/manifest.py
"""
from __future__ import annotations

import json
import platform
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build" / "differential"
DRIVERS = ROOT / "harness" / "differential" / "drivers"
MANIFEST = ROOT / "data" / "differential" / "MANIFEST.json"
BREW_FORMULAE = ["gd", "gdk-pixbuf", "json-c", "simdjson", "imagemagick", "netpbm", "ffmpeg",
                 "gnu-tar", "p7zip", "unar", "openjdk", "libpng", "go", "rust", "llvm", "node"]
# The same tools as Debian packages (Dockerfile).
DEBIAN_PACKAGES = ["libgd3", "libgdk-pixbuf-2.0-0", "libjson-c5", "libsimdjson-dev",
                   "imagemagick", "netpbm", "ffmpeg", "tar", "p7zip-full", "unar",
                   "openjdk-21-jdk-headless", "clang", "llvm"]


def _run(*command: str, whole: bool = False) -> str:
    """The first line a command prints on stdout, or on stderr when stdout is empty
    (`java -version`); with `whole`, all of stdout."""
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=120,
                              env={"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:"
                                           "/usr/local/go/bin:/opt/rust/bin:/opt/node/bin",
                                   "HOME": str(Path.home()),
                                   "HOMEBREW_NO_AUTO_UPDATE": "1"})
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if whole:
        return done.stdout
    text = done.stdout.strip() or done.stderr.strip()
    return text.splitlines()[0] if text else ""


def wheels() -> list[dict]:
    """The packages of the Python implementations' environment (build/differential/venv)."""
    text = _run(str(BUILD / "venv" / "bin" / "python"), "-m", "pip", "list", "--format=json",
                whole=True)
    try:
        packages = json.loads(text)
    except ValueError:
        return []
    return [{"name": entry["name"].lower(), "version": entry["version"],
             "url": f"https://pypi.org/project/{entry['name']}/{entry['version']}/"}
            for entry in sorted(packages, key=lambda e: e["name"].lower())
            if entry["name"].lower() not in ("pip", "setuptools")]


def go_modules(source: str | Path = "go") -> list[dict]:
    """The modules of a Go driver program's go.sum, by program name or by path."""
    go_sum = DRIVERS / source / "go.sum" if isinstance(source, str) else source
    entries = []
    for line in go_sum.read_text().splitlines():
        module, version, digest = line.split()
        if version.endswith("/go.mod"):
            continue
        entries.append({"module": module, "version": version, "h1": digest,
                        "url": f"https://proxy.golang.org/{module.lower()}/@v/{version}.zip"})
    return entries


def crates(source: str | Path | None = None) -> list[dict]:
    """The crates of one Rust driver program (by name or by the path of its Cargo.lock), or of
    every one (drivers/rust, drivers/rsdata, drivers/rsmedia and the crates kept apart for
    single formats, drivers/rust-*), without duplicates."""
    if isinstance(source, Path):
        locks = [source]
    elif source is not None:
        locks = [DRIVERS / source / "Cargo.lock"]
    else:
        locks = [DRIVERS / "rust" / "Cargo.lock", DRIVERS / "rsdata" / "Cargo.lock",
                 DRIVERS / "rsmedia" / "Cargo.lock", *sorted(DRIVERS.glob("rust-*/Cargo.lock"))]
    entries, seen = [], set()
    for lock in locks:
        if not lock.exists():
            continue
        for block in lock.read_text().split("[[package]]")[1:]:
            fields = dict(re.findall(r'^(\w+) = "([^"]*)"', block, re.M))
            if "checksum" in fields and (fields["name"], fields["version"]) not in seen:
                seen.add((fields["name"], fields["version"]))
                entries.append({"name": fields["name"], "version": fields["version"],
                                "sha256": fields["checksum"],
                                "url": f"https://crates.io/api/v1/crates/{fields['name']}/"
                                       f"{fields['version']}/download"})
    return entries


def npm_packages() -> list[dict]:
    """The npm packages of drivers/node/package-lock.json (registry URL and SRI hash)."""
    lock = DRIVERS / "node" / "package-lock.json"
    if not lock.exists():
        return []
    packages = json.loads(lock.read_text()).get("packages", {})
    return [{"name": path.removeprefix("node_modules/"), "version": entry["version"],
             "url": entry["resolved"], "integrity": entry["integrity"]}
            for path, entry in sorted(packages.items()) if path.startswith("node_modules/")]


def system_packages() -> list[dict]:
    """The installed versions of the system packages: Debian's, else Homebrew's."""
    if Path("/usr/bin/dpkg-query").exists():
        text = _run("dpkg-query", "-W", "-f", "${Package}\t${Version}\t${Homepage}\n",
                    *DEBIAN_PACKAGES, whole=True)
        return [{"name": name, "version": version, "url": url}
                for name, version, url in (line.split("\t") for line in text.splitlines())]
    return homebrew()


def homebrew() -> list[dict]:
    text = _run("brew", "info", "--json=v2", *BREW_FORMULAE, whole=True)
    try:
        formulae = json.loads(text)["formulae"]
    except (ValueError, KeyError):
        return []
    entries = []
    for formula in formulae:
        installed = formula.get("installed") or [{}]
        entries.append({"name": formula["name"], "version": installed[0].get("version"),
                        "url": formula.get("homepage")})
    return entries


def toolchains() -> dict:
    import sys

    sys.path[:0] = [str(ROOT)]
    from harness.differential.registry import JAVA
    from harness.formats.base import llvm_bin

    return {
        "platform": platform.platform(),
        "clang": _run(f"{llvm_bin()}/clang", "--version") or None,
        "go": _run("go", "version"),
        "rustc": _run("rustc", "--version"),
        "java": (_run(str(JAVA), "-version") or None),
        "python (implementations)": _run(str(BUILD / "venv" / "bin" / "python"), "--version"),
        "node": _run("node", "--version"),
    }


def main() -> None:
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    manifest["pypi"] = wheels()
    manifest["go_modules"] = go_modules()
    manifest["crates"] = crates()  # every Rust driver program, rsdata and rust-* included
    # The JSON programs pin their own modules and npm packages.
    manifest["go_modules"] += go_modules("godata")
    manifest["npm"] = npm_packages()
    # The WAVE drivers' own Go module (drivers/gomedia); their crates are in crates().
    for entry in go_modules(DRIVERS / "gomedia" / "go.sum"):
        if entry not in manifest["go_modules"]:
            manifest["go_modules"].append(entry)
    manifest.pop("homebrew", None)
    manifest["system"] = system_packages()
    manifest["toolchains"] = toolchains()
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"{MANIFEST}: {len(manifest.get('sources', []))} sources, {len(manifest['pypi'])} "
          f"wheels, {len(manifest['go_modules'])} Go modules, {len(manifest['crates'])} crates, "
          f"{len(manifest['system'])} system packages")


if __name__ == "__main__":
    main()
