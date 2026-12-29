"""Core of the differential harness: outcomes, implementations, batch execution, comparison.

An implementation maps a batch of inputs to one outcome per input. An outcome is `ok` with a
normalized decoded value, `reject` (the implementation reported an error), `crash` (the process
died, or a memory-safe language raised an unexpected panic or exception), `timeout`, or
`sanitizer` (AddressSanitizer or UndefinedBehaviorSanitizer stopped the process).

Drivers that decode many inputs in one process speak a line protocol on stdout, one line per
input in argument order:

    <index> TAB ok TAB <json value>
    <index> TAB reject TAB <message>
    <index> TAB crash TAB <message>       (a panic or exception the driver caught)

When the process dies or stops answering, the first input without a line is charged with a
crash, a sanitizer report or a timeout, and the batch restarts after it. Each input therefore
gets its own outcome and its own timeout although most inputs share a process.

The comparison groups the `ok` values that agree (a format-specific relation, so tolerances
such as 16-to-8-bit rounding can be allowed), takes the largest group as the majority, and
describes every other implementation by how it differs. The set of dissenting implementations
with their kinds is the signature of a disagreement; inputs with the same signature are one
disagreement class.
"""
from __future__ import annotations

import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

OK, REJECT, CRASH, TIMEOUT, SANITIZER = "ok", "reject", "crash", "timeout", "sanitizer"
FAILURES = (CRASH, TIMEOUT, SANITIZER)


@dataclass(frozen=True)
class Outcome:
    kind: str
    value: Any = None
    detail: str = ""

    def to_json(self) -> dict:
        record = {"kind": self.kind}
        if self.value is not None:
            record["value"] = self.value
        if self.detail:
            record["detail"] = self.detail
        return record


class Implementation:
    """One decoder of one format. Subclasses implement `_run` and `available`."""

    def __init__(self, name: str, version: str, language: str, *,
                 normalize: Callable[[Any], Any] | None = None, timeout: float = 10.0,
                 note: str = ""):
        self.name = name
        self.version = version
        self.language = language
        self.normalize = normalize
        self.timeout = timeout
        self.note = note

    @property
    def slug(self) -> str:
        return re.sub(r"[^A-Za-z0-9_.-]", "_", self.name)

    def available(self) -> bool:
        raise NotImplementedError

    def _run(self, paths: Sequence[Path]) -> list[Outcome]:
        raise NotImplementedError

    def run(self, inputs: Sequence[bytes], extension: str = "bin") -> list[Outcome]:
        """Decode every input; the result has one outcome per input, in order."""
        with tempfile.TemporaryDirectory(prefix=f"diff_{self.slug}_") as directory:
            paths = []
            for index, raw in enumerate(inputs):
                path = Path(directory) / f"{index}.{extension}"
                path.write_bytes(raw)
                paths.append(path)
            outcomes = self._run(paths)
        if self.normalize is None:
            return outcomes
        normalized = []
        for outcome in outcomes:
            if outcome.kind == OK:
                try:
                    outcome = Outcome(OK, self.normalize(outcome.value))
                except Exception as error:  # a driver value the normalizer cannot read
                    outcome = Outcome(CRASH, detail=f"normalize: {type(error).__name__}: {error}")
            normalized.append(outcome)
        return normalized

    def describe(self) -> dict:
        return {"name": self.name, "version": self.version, "language": self.language,
                **({"note": self.note} if self.note else {})}


# A crashing driver must not raise a macOS crash report (and a "quit unexpectedly" dialog),
# which abort() does. Sanitizer reports therefore end in _exit: ASan keeps its own SIGSEGV,
# SIGBUS and SIGFPE handlers and names the bug, and the drivers' own handlers
# (drivers/crash.h, the Rust and Python drivers) turn the other fatal signals into
# "diff-driver: fatal signal N" and an exit.
SANITIZER_ENV = {
    "ASAN_OPTIONS": "abort_on_error=0:detect_leaks=0:allow_user_segv_handler=0:symbolize=1",
    "UBSAN_OPTIONS": "halt_on_error=1:abort_on_error=0:print_stacktrace=1",
}
_FATAL_SIGNAL = re.compile(r"diff-driver: fatal signal (\d+)")

_SANITIZER = re.compile(
    r"(ERROR: AddressSanitizer[^\n]*|SUMMARY: \w+Sanitizer[^\n]*|[^\n]*runtime error:[^\n]*)")


def sanitizer_summary(stderr: str) -> str | None:
    """The one-line summary of a sanitizer report in `stderr`, or None.

    The SUMMARY line names the bug kind and the top frame, which is what deduplication needs;
    a UBSan `runtime error` line is used when no SUMMARY was printed.
    """
    lines = _SANITIZER.findall(stderr)
    if not lines:
        return None
    summaries = [line for line in lines if line.startswith("SUMMARY:")]
    chosen = summaries[0] if summaries else lines[0]
    # Strip absolute paths and addresses so equal bugs get equal summaries.
    chosen = re.sub(r"0x[0-9a-f]+", "0x?", chosen)
    chosen = re.sub(r"(/[^\s:/]+)+/([^\s:/]+)", r"\2", chosen)
    return chosen.strip()


class BatchDriver(Implementation):
    """An executable that decodes the files named on its command line (line protocol above)."""

    def __init__(self, name: str, version: str, language: str, command: Sequence[str], *,
                 batch: int = 200, startup: float = 5.0, env: dict | None = None,
                 cwd: Path | None = None, **options):
        super().__init__(name, version, language, **options)
        self.command = [str(part) for part in command]
        self.batch = batch
        self.startup = startup
        self.env = env
        self.cwd = cwd

    def available(self) -> bool:
        program = self.command[0]
        return bool(shutil.which(program)) or Path(program).is_file()

    def _run(self, paths: Sequence[Path]) -> list[Outcome]:
        outcomes: list[Outcome] = []
        for start in range(0, len(paths), self.batch):
            outcomes.extend(self._run_chunk(list(paths[start:start + self.batch])))
        return outcomes

    def _run_chunk(self, paths: list[Path]) -> list[Outcome]:
        results: dict[int, Outcome] = {}
        position = 0
        while position < len(paths):
            pending = paths[position:]
            got, failure = self._invoke(pending)
            for offset, outcome in got.items():
                results[position + offset] = outcome
            answered = 0
            while answered in got:
                answered += 1
            if failure is None and answered == len(pending):
                break
            # The first unanswered input is charged with the failure; restart after it.
            results[position + answered] = failure or Outcome(CRASH, detail="no result")
            position += answered + 1
        return [results[index] for index in range(len(paths))]

    def _invoke(self, paths: list[Path]) -> tuple[dict[int, Outcome], Outcome | None]:
        env = dict(os.environ, **SANITIZER_ENV, **(self.env or {}))
        with tempfile.TemporaryFile() as stderr_file:
            process = subprocess.Popen(
                [*self.command, *map(str, paths)], stdout=subprocess.PIPE,
                stderr=stderr_file, stdin=subprocess.DEVNULL, env=env, cwd=self.cwd,
            )
            lines: queue.Queue = queue.Queue()

            def pump() -> None:
                assert process.stdout is not None
                for raw_line in process.stdout:
                    lines.put(raw_line)
                lines.put(None)

            threading.Thread(target=pump, daemon=True).start()
            got: dict[int, Outcome] = {}
            failure: Outcome | None = None
            deadline = time.monotonic() + self.startup + self.timeout
            while True:
                try:
                    raw_line = lines.get(timeout=max(0.0, deadline - time.monotonic()))
                except queue.Empty:
                    process.kill()
                    process.wait()
                    failure = Outcome(TIMEOUT, detail=f"no answer within {self.timeout:g} s")
                    break
                if raw_line is None:
                    break
                parsed = _parse_line(raw_line)
                if parsed is None:
                    continue
                index, outcome = parsed
                if 0 <= index < len(paths):
                    got[index] = outcome
                deadline = time.monotonic() + self.timeout
            returncode = process.wait()
            stderr_file.seek(0)
            stderr = stderr_file.read().decode("utf-8", "replace")
        if failure is None and len(got) < len(paths):
            summary = sanitizer_summary(stderr)
            fatal = _FATAL_SIGNAL.search(stderr)
            if summary:
                failure = Outcome(SANITIZER, detail=summary)
            elif fatal:
                failure = Outcome(CRASH, detail=f"signal {fatal.group(1)}")
            else:
                tail = stderr.strip().splitlines()[-1:] or [""]
                failure = Outcome(CRASH, detail=f"exit {returncode}: {tail[0][:200]}")
        return got, failure


def _parse_line(raw_line: bytes) -> tuple[int, Outcome] | None:
    text = raw_line.decode("utf-8", "replace").rstrip("\n")
    parts = text.split("\t", 2)
    if len(parts) < 2 or not parts[0].isdigit():
        return None
    index, kind = int(parts[0]), parts[1]
    payload = parts[2] if len(parts) > 2 else ""
    if kind == OK:
        try:
            return index, Outcome(OK, json.loads(payload))
        except json.JSONDecodeError as error:
            return index, Outcome(CRASH, detail=f"bad driver output: {error}")
    if kind in (REJECT, CRASH):
        return index, Outcome(kind, detail=payload[:300])
    return None


class PerInput(Implementation):
    """A command-line tool run once per input.

    `argv(path, workdir)` gives the command; `parse(completed, path, workdir)` turns the
    finished process into an outcome (or raises ValueError for a rejection).
    """

    def __init__(self, name: str, version: str, language: str, program: str,
                 argv: Callable[[Path, Path], list[str]],
                 parse: Callable[[subprocess.CompletedProcess, Path, Path], Outcome], **options):
        super().__init__(name, version, language, **options)
        self.program = program
        self.argv = argv
        self.parse = parse

    def available(self) -> bool:
        return bool(shutil.which(self.program)) or Path(self.program).is_file()

    def _run(self, paths: Sequence[Path]) -> list[Outcome]:
        outcomes = []
        for path in paths:
            with tempfile.TemporaryDirectory(prefix=f"diff_{self.slug}_one_") as workdir:
                try:
                    completed = subprocess.run(
                        self.argv(path, Path(workdir)), capture_output=True,
                        timeout=self.timeout, stdin=subprocess.DEVNULL,
                    )
                except subprocess.TimeoutExpired:
                    outcomes.append(Outcome(TIMEOUT, detail=f"over {self.timeout:g} s"))
                    continue
                if completed.returncode < 0:
                    outcomes.append(Outcome(CRASH, detail=f"signal {-completed.returncode}"))
                    continue
                try:
                    outcomes.append(self.parse(completed, path, Path(workdir)))
                except ValueError as error:
                    outcomes.append(Outcome(REJECT, detail=str(error)[:300]))
        return outcomes


# Comparison ---------------------------------------------------------------------------------


@dataclass
class Comparator:
    """How the values of one format are compared.

    `agree(a, b, raw)` decides whether two normalized values are the same decoding of input
    `raw`; `explain(reference, other, raw)` names how `other` differs from the majority value
    (for example `pixels`, `alpha` or `answer.ttl`). `partial(value)` is true for a value that
    leaves part of the decoding unreported (an image decoder whose output has no alpha); such
    a value agrees with others on what it reports.
    """

    agree: Callable[[Any, Any, bytes], bool] = lambda a, b, raw: a == b
    explain: Callable[[Any, Any, bytes], str] = lambda a, b, raw: "value"
    partial: Callable[[Any], bool] = lambda value: False


@dataclass(frozen=True)
class Verdict:
    """The comparison of all outcomes of one input."""

    majority: tuple[str, ...]
    majority_kind: str
    dissent: tuple[tuple[str, str], ...]  # (implementation, how it differs), sorted
    tie: bool = False

    @property
    def signature(self) -> str:
        if not self.dissent:
            return ""
        body = "; ".join(f"{name}: {how}" for name, how in self.dissent)
        return f"{body}{' (tie)' if self.tie else ''}"


def compare(outcomes: dict[str, Outcome], raw: bytes, comparator: Comparator,
            ties_dissent: bool = False) -> Verdict:
    """Group agreeing outcomes, find the majority and describe every dissenting implementation.

    Rejections form one group. `ok` values are grouped around the value that agrees with the
    most others. The largest group is the majority; on a tie an `ok` group wins over the
    rejections, then the group with the alphabetically first member, and the verdict is marked
    as a tie. The members of the other `ok` groups of the majority's size do not dissent: the
    vote cannot tell which of the tied values is right (with `ties_dissent` they do, for a
    comparison against a reference, which the alphabetically first member is). A failure
    (crash, timeout, sanitizer report) always dissents.

    A partial value (`comparator.partial`) is never a pivot. It joins the largest group whose
    pivot it agrees with, so it cannot join two groups that differ only in what it leaves
    unreported. Partial values that agree with no group are grouped among themselves.
    """
    ok = sorted(name for name, outcome in outcomes.items() if outcome.kind == OK)
    rejected = tuple(sorted(name for name, outcome in outcomes.items() if outcome.kind == REJECT))
    agreements = {name: {other for other in ok if other == name or comparator.agree(
        outcomes[name].value, outcomes[other].value, raw)} for name in ok}
    partial = {name for name in ok if comparator.partial(outcomes[name].value)}
    groups: list[list[str]] = []
    pivots: list[str] = []

    def group_around_pivots(remaining: set[str]) -> None:
        while remaining:
            pivot = max(sorted(remaining), key=lambda name: len(agreements[name] & remaining))
            groups.append(sorted(agreements[pivot] & remaining))
            pivots.append(pivot)
            remaining -= set(groups[-1])

    group_around_pivots(set(ok) - partial)
    unmatched = set()
    for name in sorted(partial):
        joined = [k for k, pivot in enumerate(pivots) if name in agreements[pivot]]
        if joined:
            k = max(joined, key=lambda k: len(groups[k]))
            groups[k] = sorted(groups[k] + [name])
        else:
            unmatched.add(name)
    group_around_pivots(unmatched)
    candidates = ([(tuple(group), OK) for group in groups]
                  + ([(rejected, REJECT)] if rejected else []))
    if not candidates:
        return Verdict((), "", tuple(sorted((n, o.kind if not o.detail else
                                             f"{o.kind}: {o.detail}")
                                            for n, o in outcomes.items())))
    best = max(len(group) for group, _ in candidates)
    leaders = [c for c in candidates if len(c[0]) == best]
    leaders.sort(key=lambda c: (c[1] != OK, c[0]))
    majority, majority_kind = leaders[0]
    tie = len(leaders) > 1
    # The alphabetical order that picks the majority among tied value groups decides nothing
    # about which value is right, so the other tied value groups do not dissent.
    tied = set() if ties_dissent else {name for group, kind in leaders[1:] if kind == OK
                                       for name in group}
    dissent = []
    for name, outcome in outcomes.items():
        if name in majority or name in tied:
            continue
        if outcome.kind == SANITIZER:
            how = f"{SANITIZER} [{outcome.detail}]"
        elif outcome.kind == CRASH:
            # The signal, exit status or exception, without the numbers in a message that
            # vary from input to input (indices, lengths).
            lead = re.match(r"(signal|exit) \d+", outcome.detail)
            text = lead.group(0) if lead else re.sub(r"\d+", "#", outcome.detail)[:60]
            how = f"{CRASH} [{text}]"
        elif outcome.kind == TIMEOUT:
            how = TIMEOUT
        elif outcome.kind == REJECT:
            how = REJECT
        elif majority_kind == REJECT:
            how = "accepts"
        else:
            # Agreement may be tolerant, so the majority's values can differ slightly; the
            # explanation most of them give is used, from its complete values if it has any.
            explainers = [member for member in majority if member not in partial] or majority
            reasons = Counter(comparator.explain(outcomes[member].value, outcome.value, raw)
                              for member in explainers)
            how = sorted(reasons.items(), key=lambda item: (-item[1], item[0]))[0][0]
        dissent.append((name, how))
    return Verdict(tuple(majority), majority_kind, tuple(sorted(dissent)), tie)


@dataclass
class DisagreementClass:
    signature: str
    dissent: tuple[tuple[str, str], ...]
    majority: tuple[str, ...]
    majority_kind: str
    inputs: list[bytes] = field(default_factory=list)

    def example(self) -> bytes:
        """The smallest input of the class (shortest, then lexicographically first)."""
        return min(self.inputs, key=lambda raw: (len(raw), raw))


def classify(results: dict[bytes, dict[str, Outcome]], comparator: Comparator
             ) -> tuple[list[DisagreementClass], dict[bytes, Verdict]]:
    """Deduplicate disagreements over a corpus: one class per signature, largest first."""
    classes: dict[str, DisagreementClass] = {}
    verdicts: dict[bytes, Verdict] = {}
    for raw, outcomes in results.items():
        verdict = compare(outcomes, raw, comparator)
        verdicts[raw] = verdict
        if not verdict.dissent:
            continue
        entry = classes.setdefault(verdict.signature, DisagreementClass(
            verdict.signature, verdict.dissent, verdict.majority, verdict.majority_kind))
        entry.inputs.append(raw)
    ordered = sorted(classes.values(), key=lambda c: (-len(c.inputs), c.signature))
    return ordered, verdicts


def run_implementations(implementations: Sequence[Implementation], inputs: Sequence[bytes],
                        extension: str) -> dict[bytes, dict[str, Outcome]]:
    """Every available implementation on every distinct input."""
    distinct = list(dict.fromkeys(inputs))
    results: dict[bytes, dict[str, Outcome]] = {raw: {} for raw in distinct}
    for implementation in implementations:
        outcomes = implementation.run(distinct, extension)
        for raw, outcome in zip(distinct, outcomes):
            results[raw][implementation.name] = outcome
    return results
