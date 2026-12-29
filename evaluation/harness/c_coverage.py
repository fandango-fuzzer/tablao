"""Branch coverage of instrumented production C parsers.

Each C subject ships an instrumented harness binary (csubjects/<name>/<name>_harness) built
from the parser's source with `-fprofile-instr-generate -fcoverage-mapping`
(scripts/build_parsers.sh). The harness reads the files named on its command line and runs the
parser on each; a suite is written to files, run once, and the merged profile is read with
`llvm-cov export` over the parser's source scope. Format plug-ins measure through `_measure`,
`_branch_set` and `_branch_counts` (harness/formats/base.py).
"""
from __future__ import annotations

import collections
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from typing import NamedTuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSUBJECTS = os.path.join(ROOT, "csubjects")
LLVM = os.environ.get("LLVM", "/opt/homebrew/opt/llvm/bin")  # override on Linux (e.g. /usr/lib/llvm-18/bin)
# Inputs per run of a harness (`_profile`).
BATCH = 5000
# The upper ends of AFL's hit-count buckets 0 to 6 (1, 2, 3, 4-7, 8-15, 16-31, 32-127); bucket 7
# is 128 and more.
AFL_BUCKETS = (1, 2, 3, 7, 15, 31, 127)

# name -> (grammar basename, validator key, harness subdir, coverage source file)
SUBJECTS = {
    "png": ("png", "png", "png", "spng.c"),
    "bmp": ("bmp", "bmp", "bmp", "stb_image.h"),
    "tga": ("tga", "tga", "tga", "stb_image.h"),
    "cbor": ("cbor", "cbor", "cbor", "cborparser.c"),
    "tar": ("tar", "tar", "tar", "libarchive-3.8.7/libarchive"),  # coverage scope = libarchive src tree
}


@contextmanager
def _profile(name: str, raws, ext: str) -> Iterator[tuple[str, str, str]]:
    """Run the suite through the subject's harness in its own temporary directory, so that
    concurrent measurements never collide; yield (harness, source, merged profile)."""
    sub = os.path.join(CSUBJECTS, SUBJECTS[name][2])
    harness = os.path.join(sub, f"{name}_harness")
    source = os.path.join(sub, SUBJECTS[name][3])
    work = tempfile.mkdtemp(prefix=f"coverage_{name}_")
    try:
        suite = os.path.join(work, "suite")
        os.makedirs(suite)
        files = []
        for i, raw in enumerate(raws):
            path = os.path.join(suite, f"{i}.{ext}")
            with open(path, "wb") as stream:
                stream.write(raw)
            files.append(path)
        profdata = os.path.join(work, "cov.profdata")
        # One profile per harness process; the suite runs in batches, since a command line has
        # room for some tens of thousands of paths and an equal-time suite holds millions.
        env = dict(os.environ, LLVM_PROFILE_FILE=os.path.join(work, "cov-%p.profraw"))
        for start in range(0, max(len(files), 1), BATCH):
            subprocess.run([harness, *files[start:start + BATCH]], env=env, capture_output=True,
                           timeout=600)
        profraws = sorted(glob.glob(os.path.join(work, "cov-*.profraw")))
        subprocess.run([f"{LLVM}/llvm-profdata", "merge", "-sparse", *profraws, "-o", profdata],
                       check=True)
        yield harness, source, profdata
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _measure(name, raws, ext):
    """Covered lines, branches, regions and functions of the subject's parser for one suite."""
    with _profile(name, raws, ext) as (harness, source, profdata):
        out = subprocess.run([f"{LLVM}/llvm-cov", "export", "-summary-only", "-instr-profile",
                              profdata, harness, source], capture_output=True, text=True)
    tot = scoped(json.loads(out.stdout)["data"][0], source)["totals"]
    return {k: tot[k]["covered"] for k in ("lines", "branches", "regions", "functions")}


def scoped(data: dict, source: str) -> dict:
    """An export's data, after checking that it covers only the source scope.

    llvm-cov restricts an export to the source arguments by the paths compiled into the binary.
    For a binary built in another directory (another checkout or worktree) no path matches, and
    llvm-cov then reports every file instead, the harness's own code among them, which changes
    every count. A file outside the scope therefore stops the measurement."""
    root = os.path.realpath(source)
    outside = [entry["filename"] for entry in data["files"]
               if not (os.path.realpath(entry["filename"]) == root
                       or os.path.realpath(entry["filename"]).startswith(root + os.sep))]
    if outside:
        raise RuntimeError(f"coverage export outside {source} ({len(outside)} files, e.g. "
                           f"{outside[0]}): the instrumented binary was built in another "
                           "directory; build it in this one")
    return data


class Branch(NamedTuple):
    """One covered side of one branch of the parser.

    `file`, `line` and `column` are where the condition is spelled, with `file` relative to the
    repository root. `outcome` is True for the side taken when the condition holds. Inside a
    macro, the spelling is in the macro's definition, so `site` names the expansion sites of the
    enclosing macros, outermost first ("file:line:column>..."); it is empty outside macros.
    `occurrence` numbers the branches of one function that share all of these, in the order of
    the coverage mapping: the conditions inside the argument of a system-header macro, such as
    `assert(a == 8 || a == 16)`, are all mapped to the macro's name. `function` is the
    enclosing function, without the translation-unit prefix that a static function carries;
    functions that start at one position are instantiations of one source function and share
    the first of their names. It follows from the position, so it never splits one branch in
    two.
    """

    file: str
    line: int
    column: int
    outcome: bool
    site: str = ""
    occurrence: int = 0
    function: str = ""


_EXPANSION_REGION = 1  # llvm::coverage::CounterMappingRegion::ExpansionRegion


def _export_counts(export, root=ROOT) -> collections.Counter:
    """The hit count of every branch side of a full `llvm-cov export` (JSON), as a Counter of
    Branch: each side of a function in scope, zero for a side no input took.

    The scope is the export's own file list, which llvm-cov restricts to the source arguments,
    and a function counts when its main file is in that scope, as in the summary. The main file
    is the first file no expansion region expands, as llvm-cov chooses it: a function defined
    in a file that another includes several times (expat's xmltok_impl.c) has further such
    files. Functions that start at one position are instantiations of one source function: a
    static inline function of a header compiled into several translation units, or the
    functions of a file included once per encoding (expat's xmltok_impl.c). Their branches are
    merged by position, and a side's count is the sum over the instantiations."""
    data = export["data"][0]
    scope = {entry["filename"] for entry in data["files"]}

    def relative(path):
        return os.path.relpath(path, root)

    def start(function):
        # Region: [line, column, end line, end column, count, file id, expanded file id, kind].
        if not function["regions"]:
            return function["filenames"][0], 0, 0
        region = function["regions"][0]
        return function["filenames"][region[5]], region[0], region[1]

    # The export lists every function of the binary, executed or not, so the name of an
    # instantiation group is the same in every export.
    group: dict[tuple, str] = {}
    for function in data["functions"]:
        name = re.split(r"[:;]", function["name"])[-1]
        key = start(function)
        group[key] = min(group.get(key, name), name)

    counts: collections.Counter = collections.Counter()
    for function in data["functions"]:
        filenames = function["filenames"]
        parent = {region[6]: region for region in function["regions"]
                  if region[7] == _EXPANSION_REGION}
        main = [index for index in range(len(filenames)) if index not in parent]
        if not main or filenames[main[0]] not in scope:
            continue
        name = group[start(function)]
        sites = {}
        seen = collections.Counter()
        for branch in function["branches"]:
            # Branch: [line, column, end line, end column, true count, false count, file id,
            #          expanded file id, kind].
            line, column, end_line, end_column, true_count, false_count, file_id = branch[:7]
            if file_id not in sites:
                chain, current = [], file_id
                while current in parent:
                    region = parent[current]
                    chain.append(f"{relative(filenames[region[5]])}:{region[0]}:{region[1]}")
                    current = region[5]
                sites[file_id] = ">".join(reversed(chain))
            position = (relative(filenames[file_id]), line, column, sites[file_id])
            occurrence = seen[position, end_line, end_column]
            seen[position, end_line, end_column] += 1
            for outcome, count in ((True, true_count), (False, false_count)):
                counts[Branch(position[0], line, column, outcome, position[3], occurrence,
                              name)] += count
    return counts


def _export_branches(export, root=ROOT):
    """The covered branch sides of a full `llvm-cov export` (JSON), as a frozenset of Branch:
    the sides of `_export_counts` with a count above zero, so a side merged by position counts
    if any instantiation took it. llvm-cov's summary counts such a function by the
    instantiation that covered the most sides, so the set can be larger than the summary's
    count if two instantiations take different sides."""
    return frozenset(side for side, count in _export_counts(export, root).items() if count > 0)


def afl_bucket(count: int) -> int:
    """AFL's bucket of a side's hit count: 1, 2, 3, 4-7, 8-15, 16-31, 32-127 and 128 or more are
    buckets 0 to 7. A count of zero is no covered side and has no bucket."""
    if count < 1:
        raise ValueError(f"a hit count of {count} has no bucket")
    for bucket, top in enumerate(AFL_BUCKETS):
        if count <= top:
            return bucket
    return len(AFL_BUCKETS)


def _export(name, raws, ext):
    """The full `llvm-cov export` (JSON) of one suite over the source scope of `_measure`."""
    with _profile(name, raws, ext) as (harness, source, profdata):
        out = subprocess.run([f"{LLVM}/llvm-cov", "export", "-skip-expansions", "-instr-profile",
                              profdata, harness, source], capture_output=True, text=True,
                             check=True)
    export = json.loads(out.stdout)
    scoped(export["data"][0], source)
    return export


def _branch_set(name, raws, ext):
    """Like _measure, but the SET of covered branch sides (Branch) instead of covered totals,
    from a full `llvm-cov export` over the same source scope. Its size equals _measure's
    covered branches, except possibly where a header function is compiled into several
    translation units (see _export_branches)."""
    return _export_branches(_export(name, raws, ext))


def _branch_counts(name, raws, ext):
    """Like _branch_set, but the hit count of every branch side of the scope (`_export_counts`;
    zero for a side the suite did not take)."""
    return _export_counts(_export(name, raws, ext))
