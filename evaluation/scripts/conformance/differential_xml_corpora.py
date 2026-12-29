#!/usr/bin/env python3
"""Build the sample corpora of XML for the differential harness.

Nothing here comes from a generator. The sources are the W3C suite's XML 1.0 tests whose
entities are all internal (ENTITIES="none"; the suite is fetched by
harness/differential/fetch.py), CPython's Lib/test/xmltestdata (with the C14N 2.0 test
files), libxml2's own test documents (test/*.xml of the fetched release) and the hand-built
documents of harness/differential/handbuilt_xml.py.

Each file is sorted by the oracle of harness/formats/xml.py into a group:

    build/differential/corpus/xml/valid/      oracle-valid documents (no DOCTYPE)
    build/differential/corpus/xml/dtd/        W3C well-formed documents with an internal DTD
    build/differential/corpus/xml/notwf/      W3C not-well-formed documents and the other
                                              files the oracle rejects, without a DOCTYPE
    build/differential/corpus/xml/notwf-dtd/  the same with a DOCTYPE

and `index.json` beside them records every file's source, oracle verdict, class and, for
the W3C files, the test's type and expected canonical output.

    .venv/bin/python scripts/conformance/differential_xml_corpora.py
"""
from __future__ import annotations

import json
import re
import shutil
import sysconfig
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
import sys  # noqa: E402

sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]

from harness import formats  # noqa: E402
from harness.differential import handbuilt_xml as handbuilt  # noqa: E402

BUILD = ROOT / "build" / "differential"
OUT = BUILD / "corpus"
XMLTS = BUILD / "src" / "xmlts"
W3C_CATALOGS = [  # the XML 1.0 and Namespaces 1.0 catalogs (the 1.1 ones are left out)
    "xmltest/xmltest.xml", "sun/sun-valid.xml", "sun/sun-invalid.xml", "sun/sun-not-wf.xml",
    "sun/sun-error.xml", "oasis/oasis.xml", "japanese/japanese.xml",
    "ibm/ibm_oasis_valid.xml", "ibm/ibm_oasis_invalid.xml", "ibm/ibm_oasis_not-wf.xml",
    "eduni/errata-2e/errata2e.xml", "eduni/errata-3e/errata3e.xml",
    "eduni/errata-4e/errata4e.xml", "eduni/misc/ht-bh.xml",
    "eduni/namespaces/1.0/rmt-ns10.xml", "eduni/namespaces/errata-1e/errata1e.xml",
]


def _safe(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", text)


def w3c_tests() -> list[dict]:
    tests = []
    for catalog in W3C_CATALOGS:
        path = XMLTS / catalog
        text = path.read_text(encoding="utf-8", errors="replace")
        text = re.sub(r"<!DOCTYPE[^\[>]*(\[.*?\])?\s*>", "", text, flags=re.S)
        text = re.sub(r"^\s*<\?xml[^>]*\?>", "", text)
        root = ElementTree.fromstring(f"<catalog>{text}</catalog>")  # some are fragments
        for test in root.iter("TEST"):
            entry = dict(test.attrib)
            entry["catalog"] = catalog
            entry["path"] = str((path.parent / entry["URI"]).relative_to(XMLTS))
            if "OUTPUT" in entry:
                entry["output_path"] = str((path.parent / entry["OUTPUT"]).relative_to(XMLTS))
            tests.append(entry)
    return tests


def _applies(test: dict) -> bool:
    """XML 1.0 (fifth edition) and Namespaces 1.0 tests with internal entities only, for
    processors with namespace processing (NAMESPACE="no" marks tests for the others)."""
    if test.get("VERSION", "1.0") not in ("1.0",) or test.get("RECOMMENDATION", "XML1.0") in (
            "XML1.1", "NS1.1"):
        return False
    if test.get("NAMESPACE") == "no":
        return False
    if test.get("ENTITIES", "none") != "none":
        return False
    edition = test.get("EDITION")
    return edition is None or "5" in edition.split()


def xml_sources() -> tuple[dict[str, bytes], dict[str, dict]]:
    files: dict[str, bytes] = {}
    meta: dict[str, dict] = {}
    for test in w3c_tests():
        source = XMLTS / test["path"]
        if not _applies(test) or not source.is_file():
            continue
        name = f"w3c__{_safe(test['ID'])}.xml"
        files[name] = source.read_bytes()
        meta[name] = {key: test[key] for key in ("ID", "TYPE", "ENTITIES", "SECTIONS",
                                                 "NAMESPACE", "EDITION", "RECOMMENDATION",
                                                 "path", "output_path", "catalog")
                      if key in test}
    stdlib = Path(sysconfig.get_paths()["stdlib"]) / "test" / "xmltestdata"
    for path in sorted(stdlib.rglob("*.xml")):
        files[f"cpython__{_safe(str(path.relative_to(stdlib)))}"] = path.read_bytes()
    for path in sorted((BUILD / "src" / "libxml2" / "test").glob("*.xml")):
        files[f"libxml2__{path.name}"] = path.read_bytes()
    for name, raw in handbuilt.xml_samples().items():
        files[f"handbuilt__{name}"] = raw
    return files, meta


def _has_doctype(raw: bytes) -> bool:
    """Whether a document has a DOCTYPE, reading UTF-16 documents (with a byte-order mark or
    the pattern of `<?`) as such."""
    if raw.startswith((b"\xff\xfe", b"<\x00?\x00")):
        raw = raw.decode("utf-16-le", "replace").encode()
    elif raw.startswith((b"\xfe\xff", b"\x00<\x00?")):
        raw = raw.decode("utf-16-be", "replace").encode()
    return b"<!DOCTYPE" in raw


def _write(directory: Path, name: str, raw: bytes) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_bytes(raw)


def main() -> None:
    index: dict[str, dict] = {"xml": {}}
    spec = formats.load("xml")
    target = OUT / "xml"
    shutil.rmtree(target, ignore_errors=True)
    files, meta = xml_sources()
    for name, raw in files.items():
        valid = spec.valid(raw)
        test = meta.get(name)
        if valid:
            group = "valid"
        elif test and test["TYPE"] in ("valid", "invalid") and _has_doctype(raw):
            group = "dtd"
        elif _has_doctype(raw):
            group = "notwf-dtd"
        else:
            group = "notwf"
        _write(target / group, name, raw)
        record = {"valid": valid, "class": spec.class_of(raw) if valid else None,
                  "bytes": len(raw)}
        if test:
            record["w3c"] = test
        index["xml"][f"{group}/{name}"] = record
    (OUT / "index.json").write_text(json.dumps(index, indent=1, sort_keys=True) + "\n")
    for fmt, entries in index.items():
        groups: dict[str, int] = {}
        for key in entries:
            groups[key.split("/")[0]] = groups.get(key.split("/")[0], 0) + 1
        print(fmt, groups)


if __name__ == "__main__":
    main()
