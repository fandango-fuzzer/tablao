"""XML 1.0 + Namespaces (Expat 2.6.4): small specification for the tests, classes = content
class of the root.

Oracle: lxml (libxml2), never Expat. Python's xml.etree / xml.dom.minidom / xml.sax all wrap
pyexpat, the parser under test, so they are not used anywhere here. The lxml parser has DTD
loading, entity resolution and network access disabled, and a DOCTYPE is rejected because the
bounded subset has none.

On top of libxml2's verdict, an input is invalid if `harness.strict` finds a MUST-level
violation of XML 1.0 or Namespaces in XML in it, or a name beginning with 'xml' (reserved by
XML 1.0 2.3; `harness.strict` counts this rule as uncertain, and the specification avoids it).

Labeller: a small hand-written lexical scanner (no parser library). It finds the root element,
records its attributes and namespace declarations, and classifies the root's direct content
(depth 1) into element / character data / whitespace / CDATA / comment / PI tokens. A valid input
belongs to exactly one class (see `class_of`) or to none.
"""

from __future__ import annotations

from harness import strict
from harness.formats.base import FormatSpec

CLASSES = ("attr", "text", "child", "cdata", "comment", "pi", "ns")
# Rules `harness.strict` counts as uncertain that the specification avoids, so the oracle
# rejects them (the endings of its messages).
UNCERTAIN_REJECTED = ("name beginning with xml, reserved (2.3)",)

_WS = b" \t\r\n"
_BOM = b"\xef\xbb\xbf"


def _parser():
    from lxml import etree

    return etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        dtd_validation=False,
        attribute_defaults=False,
        huge_tree=False,
        recover=False,
        remove_comments=False,
        remove_pis=False,
        strip_cdata=False,
    )


def strictly_valid(raw: bytes, uncertain: tuple[str, ...] = UNCERTAIN_REJECTED) -> bool:
    """No MUST-level violation that `harness.strict` finds, and none of its uncertain rules
    whose message ends in one of `uncertain`."""
    for message in strict.violations("xml", raw):
        if message.startswith("uncertain:"):
            if message.endswith(uncertain):
                return False
        elif not message.startswith(("unchecked:", "should:")):
            return False
    return True


def valid(raw: bytes) -> bool:
    """Well-formed, namespace-well-formed XML 1.0 according to libxml2, with no DOCTYPE, and
    strictly valid (`strictly_valid`)."""
    if not raw:
        return False
    try:
        from lxml import etree

        root = etree.fromstring(raw, _parser())
    except Exception:
        return False
    info = root.getroottree().docinfo
    if info.doctype or info.internalDTD is not None or info.externalDTD is not None:
        return False
    return strictly_valid(raw)


class _Scan:
    """Cursor over the document bytes; every method raises ValueError on unexpected input."""

    def __init__(self, raw: bytes) -> None:
        self.raw = raw
        self.i = 0

    def at(self, token: bytes) -> bool:
        return self.raw.startswith(token, self.i)

    def eof(self) -> bool:
        return self.i >= len(self.raw)

    def skip_ws(self) -> bool:
        start = self.i
        while self.i < len(self.raw) and self.raw[self.i] in _WS:
            self.i += 1
        return self.i > start

    def until(self, terminator: bytes) -> bytes:
        end = self.raw.find(terminator, self.i)
        if end < 0:
            raise ValueError(f"missing {terminator!r}")
        body = self.raw[self.i:end]
        self.i = end + len(terminator)
        return body

    def name(self) -> bytes:
        start = self.i
        while self.i < len(self.raw) and self.raw[self.i] not in _WS + b"=/>":
            self.i += 1
        if self.i == start:
            raise ValueError("expected a name")
        return self.raw[start:self.i]

    def expect(self, token: bytes) -> None:
        if not self.at(token):
            raise ValueError(f"expected {token!r}")
        self.i += len(token)

    def misc(self) -> None:
        """Skip whitespace, comments and processing instructions (prolog/epilog Misc)."""
        while True:
            if self.skip_ws():
                continue
            if self.at(b"<!--"):
                self.i += 4
                self.until(b"-->")
            elif self.at(b"<?"):
                self.i += 2
                self.until(b"?>")
            else:
                return

    def start_tag(self) -> tuple[bytes, list[bytes], bool]:
        """Parse `<name attr="v" ...>` or `.../>`; return (name, attribute names, empty)."""
        self.expect(b"<")
        name = self.name()
        attributes = []
        while True:
            self.skip_ws()
            if self.at(b"/>"):
                self.i += 2
                return name, attributes, True
            if self.at(b">"):
                self.i += 1
                return name, attributes, False
            attribute = self.name()
            self.skip_ws()
            self.expect(b"=")
            self.skip_ws()
            quote = self.raw[self.i:self.i + 1]
            if quote not in (b'"', b"'"):
                raise ValueError("unquoted attribute value")
            self.i += 1
            self.until(quote)
            attributes.append(attribute)


def _is_ns_attribute(name: bytes) -> bool:
    return name == b"xmlns" or name.startswith(b"xmlns:")


def _uses_namespaces(name: bytes, attributes: list[bytes]) -> bool:
    return b":" in name or any(_is_ns_attribute(a) or b":" in a for a in attributes)


def _structure(raw: bytes) -> tuple[list[bytes], set[str], bool]:
    """(root attribute names, depth-1 content kinds, namespaces used anywhere)."""
    scan = _Scan(raw[len(_BOM):] if raw.startswith(_BOM) else raw)
    scan.misc()  # the XML declaration is skipped like a processing instruction
    if scan.at(b"<!DOCTYPE"):
        raise ValueError("DOCTYPE is outside the subset")
    name, root_attributes, empty = scan.start_tag()
    namespaces = _uses_namespaces(name, root_attributes)
    kinds: set[str] = set()
    depth = 0 if empty else 1
    while depth:
        if scan.at(b"<!--"):
            scan.i += 4
            scan.until(b"-->")
            kind = "comment"
        elif scan.at(b"<?"):
            scan.i += 2
            scan.until(b"?>")
            kind = "pi"
        elif scan.at(b"<![CDATA["):
            scan.i += 9
            scan.until(b"]]>")
            kind = "cdata"
        elif scan.at(b"</"):
            scan.i += 2
            scan.name()
            scan.skip_ws()
            scan.expect(b">")
            depth -= 1
            continue
        elif scan.at(b"<"):
            child, attributes, child_empty = scan.start_tag()
            namespaces = namespaces or _uses_namespaces(child, attributes)
            kind = "element"
            if depth == 1:
                kinds.add(kind)
            if not child_empty:
                depth += 1
            continue
        else:
            end = scan.raw.find(b"<", scan.i)
            if end < 0:
                raise ValueError("unterminated content")
            data = scan.raw[scan.i:end]
            scan.i = end
            kind = "text" if data.strip(_WS) else "ws"
        if depth == 1:
            kinds.add(kind)
    scan.misc()
    if not scan.eof():
        raise ValueError("content after the root element")
    return root_attributes, kinds, namespaces


def class_of(raw: bytes) -> str | None:
    """The root content class of a well-formed document, or None outside the declared classes.

    attr: the root has attributes (no namespace declarations) and no content at all.
    text: only character data/references (possibly whitespace-only) in the root.
    child: at least one child element and otherwise only whitespace in the root.
    cdata / comment / pi: the root holds only CDATA sections / comments / PIs.
    ns: the root declares namespaces, has no other attributes, and holds child elements (plus
        whitespace), which may use prefixes and their own declarations. Namespace use under any
        other root shape makes the input unlabelled.
    """
    if not strictly_valid(raw):
        return None
    try:
        root_attributes, kinds, namespaces = _structure(raw)
    except (ValueError, IndexError):
        return None
    declarations = [a for a in root_attributes if _is_ns_attribute(a)]
    regular = [a for a in root_attributes if not _is_ns_attribute(a)]
    if namespaces:
        if declarations and not regular and "element" in kinds and kinds <= {"element", "ws"}:
            return "ns"
        return None
    if regular:
        return "attr" if not kinds else None
    if kinds and kinds <= {"text", "ws"}:
        return "text"
    if "element" in kinds and kinds <= {"element", "ws"}:
        return "child"
    for kind in ("cdata", "comment", "pi"):
        if kinds == {kind}:
            return kind
    return None


SPEC = FormatSpec(
    name="xml",
    fan="specs/xml.fan",
    harness_dir="xml",
    coverage_source="expat",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="xml",
    parser="Expat 2.6.4 (libexpat; xmlparse.c, xmlrole.c, xmltok.c)",
    oracle="lxml (libxml2) well-formedness with namespaces, DTD/entities/network disabled, "
    "no DOCTYPE; harness.strict's XML 1.0 and Namespaces MUST rules, no reserved xml names; "
    "hand-written lexical root-content labeller",
)
