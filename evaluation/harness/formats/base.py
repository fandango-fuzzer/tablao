"""Plug-in description of one evaluation subject: specification, C parser, independent oracle.

Each subject lives in `harness/formats/<name>.py` and exposes `SPEC = FormatSpec(...)`. The
evaluation scripts use only this interface, so adding a subject edits no other file. Coverage
is measured by `harness.c_coverage`.
"""

from __future__ import annotations

import functools
import hashlib
import os
import subprocess
import tempfile
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Inputs per parser run. A run names every input on its command line, and macOS caps a
# command line at 1 MB, about 14,000 temporary paths; equal-time suites of fast generators are
# larger. A suite up to this size is measured in one run.
BATCH = 2000


@functools.cache
def llvm_bin() -> str:
    """The LLVM bin directory: $LLVM, else what scripts/llvm_toolchain.sh detects."""
    if os.environ.get("LLVM"):
        return os.environ["LLVM"]
    return subprocess.run(
        ["bash", "-c", "source scripts/llvm_toolchain.sh && find_llvm"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class FormatSpec:
    """Everything the generic runners need to evaluate one format.

    Attributes:
        name: Registry key. The instrumented binary is `csubjects/<harness_dir>/<name>_harness`
            and must exit nonzero if ANY input named on argv fails a full decode.
        fan: The `.fan` specification, relative to the repository root.
        harness_dir: Directory under `csubjects/` holding the harness and parser source.
        coverage_source: llvm-cov source scope, relative to `csubjects/<harness_dir>`.
        classes: The labels `class_of` returns, one per declared class of the spec.
        valid: Independent validity oracle; must not share code with the C parser.
        class_of: Independent labeller for a valid input (None if it fits no declared class).
        extension: File extension for suite files.
        parser: C parser library and version.
        oracle: Short description of the independent oracle.
        binary: Name of the instrumented harness and coverage subject when a variant shares
            another format's parser (`csubjects/<harness_dir>/<binary>_harness`); defaults to
            `name`.
    """

    name: str
    fan: str
    harness_dir: str
    coverage_source: str
    classes: tuple[str, ...]
    valid: Callable[[bytes], bool]
    class_of: Callable[[bytes], str | None]
    extension: str
    parser: str
    oracle: str
    binary: str | None = None

    @property
    def fan_path(self) -> Path:
        return ROOT / self.fan

    @property
    def harness_path(self) -> Path:
        return ROOT / "csubjects" / self.harness_dir / f"{self.binary or self.name}_harness"

    def hashes(self) -> dict[str, str]:
        return {
            "fan_sha256": sha256(self.fan_path),
            "parser_binary_sha256": sha256(self.harness_path),
        }

    def _run_harness(self, raws: Sequence[bytes]) -> int:
        with tempfile.TemporaryDirectory(prefix=f"{self.name}_decode_") as directory:
            paths = []
            for index, raw in enumerate(raws):
                path = Path(directory) / f"{index}.{self.extension}"
                path.write_bytes(raw)
                paths.append(str(path))
            # Coverage profiles are irrelevant here; keep them out of the working directory.
            env = dict(os.environ, LLVM_PROFILE_FILE=str(Path(directory) / "decode.profraw"))
            return subprocess.run(
                [str(self.harness_path), *paths], capture_output=True, timeout=600, env=env
            ).returncode

    def decoded_count(self, raws: Sequence[bytes]) -> int:
        """How many inputs the strict C harness fully decodes (in batches of `BATCH`, per input
        within a batch that fails)."""
        total = 0
        for start in range(0, len(raws), BATCH):
            chunk = list(raws[start:start + BATCH])
            if self._run_harness(chunk) == 0:
                total += len(chunk)
            else:
                total += sum(self._run_harness([raw]) == 0 for raw in chunk)
        return total

    def _coverage_subject(self) -> str:
        """The subject's name in `harness.c_coverage`, registered there with the LLVM tools."""
        from harness import c_coverage

        # c_coverage reads this module global at call time; its own default is Homebrew's.
        c_coverage.LLVM = llvm_bin()
        subject = self.binary or self.name
        c_coverage.SUBJECTS.setdefault(
            subject,
            (Path(self.fan).stem, subject, self.harness_dir, self.coverage_source),
        )
        return subject

    def measure(self, raws: Sequence[bytes]) -> dict[str, int]:
        """Covered lines/branches/regions/functions of the parser for one suite."""
        from harness.c_coverage import _measure

        subject = self._coverage_subject()
        if len(raws) <= BATCH:
            return _measure(subject, list(raws), self.extension)
        return self._measure_batched(subject, list(raws))

    def _measure_batched(self, subject: str, raws: list[bytes]) -> dict[str, int]:
        """`measure` for suites larger than `BATCH`: one profile per batch, merged."""
        import json

        llvm = llvm_bin()
        harness = str(self.harness_path)
        source = str(ROOT / "csubjects" / self.harness_dir / self.coverage_source)
        with tempfile.TemporaryDirectory(prefix=f"{self.name}_cov_") as directory:
            work = Path(directory)
            profiles = []
            for index, start in enumerate(range(0, len(raws), BATCH)):
                suite = work / f"batch{index}"
                suite.mkdir()
                files = []
                for number, raw in enumerate(raws[start:start + BATCH]):
                    path = suite / f"{number}.{self.extension}"
                    path.write_bytes(raw)
                    files.append(str(path))
                profile = work / f"batch{index}.profraw"
                subprocess.run([harness, *files], capture_output=True, timeout=600,
                               env=dict(os.environ, LLVM_PROFILE_FILE=str(profile)))
                if profile.exists():
                    profiles.append(str(profile))
            merged = work / "cov.profdata"
            subprocess.run([f"{llvm}/llvm-profdata", "merge", "-sparse", *profiles, "-o",
                            str(merged)], check=True)
            out = subprocess.run([f"{llvm}/llvm-cov", "export", "-summary-only",
                                  "-instr-profile", str(merged), harness, source],
                                 capture_output=True, text=True)
            from harness.c_coverage import scoped

            totals = scoped(json.loads(out.stdout)["data"][0], source)["totals"]
            return {k: totals[k]["covered"] for k in ("lines", "branches", "regions", "functions")}

    def branch_set(self, raws: Sequence[bytes]) -> frozenset:
        """The covered branch sides (`harness.c_coverage.Branch`) of the parser for one suite,
        over the same harness and source scope as `measure`."""
        from harness.c_coverage import _branch_set

        return _branch_set(self._coverage_subject(), list(raws), self.extension)

    def branch_counts(self, raws: Sequence[bytes]) -> Counter:
        """The hit count of every branch side (`harness.c_coverage.Branch`) of the parser for one
        suite, zero for a side it did not take; the sides with a count are `branch_set`."""
        from harness.c_coverage import _branch_counts

        return _branch_counts(self._coverage_subject(), list(raws), self.extension)
