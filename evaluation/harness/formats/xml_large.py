"""XML 1.0 + Namespaces with document type declarations, four encodings and depth 4 (76 classes).

A large specification of the benchmark: `specs/xml_large.fan` describes documents with an XML
declaration (UTF-8, ISO-8859-1 or US-ASCII, standalone), a DOCTYPE with an internal subset
(element, attribute-list, entity and notation declarations, an internal parameter entity and its
reference), elements nested to depth 4 with attributes, namespaces, character and entity
references, CDATA, comments and processing instructions, small UTF-16 documents in either byte
order, and the documents of `specs/xml.fan`, whose language it holds. It shares the
XML parser (Expat) and coverage scope.

Oracle: lxml (libxml2), never Expat; Python's xml.etree, xml.dom.minidom and xml.sax wrap
pyexpat, the parser under test, and are not used here. The lxml parser loads no external DTD,
resolves no entities and has network access disabled; it still checks the internal subset and
the well-formedness of every internal entity a document references. On top of libxml2's
verdict the oracle checks the bounds of the specification's language that libxml2 does not
enforce, with the scanner below: the encoding is one of the four (a byte order mark only with
UTF-8 or UTF-16, and the declaration agrees with it), the DOCTYPE names the root element,
every entity reference outside the five predefined ones names a parsed general entity that the
internal subset itself declares (libxml2 accepts undeclared references when an external subset
is named), elements nest at most 4 deep (2 in a UTF-16 document), and a UTF-16 document has no
DOCTYPE and no namespace declaration. Last, an input is invalid if `harness.strict` finds a
MUST-level violation of XML 1.0 or Namespaces in XML in it, or one of the rules it counts as
uncertain that the specification avoids: an external DTD subset, an empty system identifier,
a reference to an external parsed entity (all three outside the document), a content model
that is not deterministic (3.2.1) and a name beginning with 'xml' (reserved, 2.3).

Labeller: a small hand-written scanner (no XML library). It reads the byte order mark and the
XML declaration, decodes the text, walks the DOCTYPE and its internal subset, and walks the
element tree of the literal markup (entity replacement texts are not expanded). A valid input
belongs to exactly one class:

    <encoding>/<doctype>/depth<d>/<namespaces>     72 classes for the 8-bit documents
        encoding    utf8 (no encoding declared, or UTF-8), latin1 (ISO-8859-1), ascii
                    (US-ASCII)
        doctype     none, doctype (a DOCTYPE without internal subset), subset (a DOCTYPE with
                    an internal subset, possibly empty)
        d           the element nesting depth of the literal markup, 1 (the root alone) to 4
        namespaces  ns if any element declares a namespace (an xmlns or xmlns:* attribute),
                    plain otherwise (xml:lang and xml:space alone are plain)
    utf16le/depth<d>, utf16be/depth<d>              4 classes for the UTF-16 documents, d 1 or 2
"""

from __future__ import annotations

import re

from harness.formats.base import FormatSpec
from harness.formats.xml import UNCERTAIN_REJECTED as _RESERVED_NAMES
from harness.formats.xml import strictly_valid

ENCODINGS = ("utf8", "latin1", "ascii")
DOCTYPES = ("none", "doctype", "subset")
DEPTHS = (1, 2, 3, 4)
NAMESPACES = ("plain", "ns")
UTF16 = ("utf16le", "utf16be")
MAX_DEPTH = 4
MAX_DEPTH_UTF16 = 2

CLASSES = tuple(
    f"{encoding}/{doctype}/depth{depth}/{namespaces}"
    for encoding in ENCODINGS for doctype in DOCTYPES for depth in DEPTHS
    for namespaces in NAMESPACES
) + tuple(f"{order}/depth{depth}" for order in UTF16 for depth in (1, 2))

_BOM8 = b"\xef\xbb\xbf"
_WS = " \t\r\n"
_PREDEFINED = frozenset({"amp", "lt", "gt", "quot", "apos"})
_NAME = re.compile(r"[A-Za-z_:][A-Za-z0-9._:\-]*")
_DECL = re.compile(rb"<\?xml[ \t\r\n]")
_PSEUDO = re.compile(rb"(version|encoding|standalone)[ \t\r\n]*=[ \t\r\n]*(\"[^\"]*\"|'[^']*')")
_REF = re.compile(r"&([^;&<]*);")
_ENCODING_NAMES = {b"utf-8": "utf8", b"iso-8859-1": "latin1", b"us-ascii": "ascii"}
# Rules `harness.strict` counts as uncertain that the specification avoids, so the oracle
# rejects them (the endings of its messages).
UNCERTAIN_REJECTED = (
    *_RESERVED_NAMES,
    "external DTD subset, outside the document",
    "empty system identifier, which names the document itself",
    "external parsed entity referenced, outside the document",
    "content model not deterministic (3.2.1)",
)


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


def _well_formed(raw: bytes) -> bool:
    """Well-formed and namespace-well-formed according to libxml2."""
    if not raw:
        return False
    try:
        from lxml import etree

        etree.fromstring(raw, _parser())
    except Exception:
        return False
    return True


class _Scan:
    """Cursor over the decoded document; every method raises ValueError on unexpected input."""

    def __init__(self, text: str) -> None:
        self.s = text
        self.i = 0

    def at(self, token: str) -> bool:
        return self.s.startswith(token, self.i)

    def eof(self) -> bool:
        return self.i >= len(self.s)

    def skip_ws(self) -> bool:
        start = self.i
        while self.i < len(self.s) and self.s[self.i] in _WS:
            self.i += 1
        return self.i > start

    def require_ws(self) -> None:
        if not self.skip_ws():
            raise ValueError("expected white space")

    def until(self, terminator: str) -> str:
        end = self.s.find(terminator, self.i)
        if end < 0:
            raise ValueError(f"missing {terminator!r}")
        body = self.s[self.i:end]
        self.i = end + len(terminator)
        return body

    def expect(self, token: str) -> None:
        if not self.at(token):
            raise ValueError(f"expected {token!r}")
        self.i += len(token)

    def name(self) -> str:
        match = _NAME.match(self.s, self.i)
        if match is None:
            raise ValueError("expected a name")
        self.i = match.end()
        return match.group()

    def literal(self) -> str:
        quote = self.s[self.i:self.i + 1]
        if quote not in ("'", '"'):
            raise ValueError("expected a quoted literal")
        self.i += 1
        return self.until(quote)

    def misc(self) -> None:
        """Skip white space, comments and processing instructions."""
        while True:
            if self.skip_ws():
                continue
            if self.at("<!--"):
                self.i += 4
                self.until("-->")
            elif self.at("<?"):
                self.i += 2
                self.until("?>")
            else:
                return


def _skip_declaration(scan: _Scan) -> None:
    """Skip a markup declaration up to its closing '>', stepping over quoted literals."""
    while not scan.eof():
        char = scan.s[scan.i]
        if char in "'\"":
            scan.literal()
        elif char == ">":
            scan.i += 1
            return
        else:
            scan.i += 1
    raise ValueError("unterminated declaration")


def _external_id(scan: _Scan) -> None:
    if scan.at("SYSTEM"):
        scan.i += 6
        scan.require_ws()
        scan.literal()
    elif scan.at("PUBLIC"):
        scan.i += 6
        scan.require_ws()
        scan.literal()
        scan.require_ws()
        scan.literal()
    else:
        raise ValueError("expected an external identifier")


def _entity(scan: _Scan, parsed: dict[str, str]) -> None:
    """An ENTITY declaration after '<!ENTITY'; records parsed general entities and their
    internal replacement texts (an external one has an empty text here)."""
    scan.require_ws()
    parameter = scan.at("%")
    if parameter:
        scan.i += 1
        scan.require_ws()
    name = scan.name()
    scan.require_ws()
    if scan.at('"') or scan.at("'"):
        value, unparsed = scan.literal(), False
    else:
        _external_id(scan)
        value = ""
        mark = scan.i
        scan.skip_ws()
        unparsed = scan.at("NDATA")
        if unparsed:
            scan.i += 5
            scan.require_ws()
            scan.name()
        else:
            scan.i = mark
    scan.skip_ws()
    scan.expect(">")
    if not parameter and not unparsed and name not in parsed:
        parsed[name] = value


def _doctype(scan: _Scan) -> tuple[str, bool, dict[str, str]]:
    """(name, has an internal subset, parsed general entities) of a DOCTYPE after '<!DOCTYPE'."""
    scan.require_ws()
    name = scan.name()
    mark = scan.i
    if scan.skip_ws() and (scan.at("SYSTEM") or scan.at("PUBLIC")):
        _external_id(scan)
    else:
        scan.i = mark
    scan.skip_ws()
    entities: dict[str, str] = {}
    subset = scan.at("[")
    if subset:
        scan.i += 1
        while True:
            scan.skip_ws()
            if scan.at("]"):
                scan.i += 1
                break
            if scan.at("<!--"):
                scan.i += 4
                scan.until("-->")
            elif scan.at("<?"):
                scan.i += 2
                scan.until("?>")
            elif scan.at("%"):
                scan.i += 1
                scan.name()
                scan.expect(";")
            elif scan.at("<!ENTITY"):
                scan.i += 8
                _entity(scan, entities)
            elif scan.at("<!ELEMENT") or scan.at("<!ATTLIST") or scan.at("<!NOTATION"):
                _skip_declaration(scan)
            else:
                raise ValueError("unexpected markup in the internal subset")
        scan.skip_ws()
    scan.expect(">")
    return name, subset, entities


def _references(text: str) -> set[str]:
    """Names of the entity references in a stretch of text (character references excluded)."""
    names = set()
    for match in _REF.finditer(text):
        name = match.group(1)
        if not name.startswith("#"):
            names.add(name)
    return names


def _start_tag(scan: _Scan, refs: set[str]) -> tuple[str, bool, bool]:
    """(name, empty-element tag, declares a namespace) of a start tag after '<'."""
    name = scan.name()
    namespace = False
    while True:
        spaced = scan.skip_ws()
        if scan.at("/>"):
            scan.i += 2
            return name, True, namespace
        if scan.at(">"):
            scan.i += 1
            return name, False, namespace
        if not spaced:
            raise ValueError("attributes need white space before them")
        attribute = scan.name()
        scan.skip_ws()
        scan.expect("=")
        scan.skip_ws()
        refs |= _references(scan.literal())
        namespace = namespace or attribute == "xmlns" or attribute.startswith("xmlns:")


def _tree(scan: _Scan, refs: set[str]) -> tuple[str, int, bool]:
    """(root name, element depth, any namespace declaration) of the root element at '<'."""
    scan.expect("<")
    root, empty, namespace = _start_tag(scan, refs)
    stack = [] if empty else [root]
    depth = 1
    while stack:
        if scan.at("<!--"):
            scan.i += 4
            scan.until("-->")
        elif scan.at("<![CDATA["):
            scan.i += 9
            scan.until("]]>")
        elif scan.at("<?"):
            scan.i += 2
            scan.until("?>")
        elif scan.at("</"):
            scan.i += 2
            if scan.name() != stack.pop():
                raise ValueError("end tag does not match")
            scan.skip_ws()
            scan.expect(">")
        elif scan.at("<"):
            scan.i += 1
            name, empty, declares = _start_tag(scan, refs)
            namespace = namespace or declares
            depth = max(depth, len(stack) + 1)
            if not empty:
                stack.append(name)
        else:
            end = scan.s.find("<", scan.i)
            if end < 0:
                raise ValueError("unterminated content")
            refs |= _references(scan.s[scan.i:end])
            scan.i = end
    return root, depth, namespace


def _decoded(raw: bytes) -> tuple[str, str] | None:
    """(encoding class, decoded text after the byte order mark), or None outside the four."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        order = "utf16le" if raw[0] == 0xFF else "utf16be"
        try:
            text = raw[2:].decode("utf-16-le" if order == "utf16le" else "utf-16-be")
        except UnicodeDecodeError:
            return None
        if text.startswith("<?xml") and text[5:6] in tuple(_WS):
            declared = _PSEUDO.findall(text[:text.find("?>")].encode("ascii", "replace"))
            encoding = dict(declared).get(b"encoding")
            if encoding is not None and encoding[1:-1].lower() != b"utf-16":
                return None
        return order, text
    bom = raw.startswith(_BOM8)
    body = raw[len(_BOM8):] if bom else raw
    encoding = "utf8"
    if _DECL.match(body):
        end = body.find(b"?>")
        if end < 0:
            return None
        pseudo = dict(_PSEUDO.findall(body[:end]))
        if pseudo.get(b"version", b'"1.0"')[1:-1] != b"1.0":
            return None
        if b"encoding" in pseudo:
            encoding = _ENCODING_NAMES.get(pseudo[b"encoding"][1:-1].lower())
            if encoding is None or (bom and encoding != "utf8"):
                return None
    codec = {"utf8": "utf-8", "latin1": "latin-1", "ascii": "ascii"}[encoding]
    try:
        return encoding, body.decode(codec)
    except UnicodeDecodeError:
        return None


def _facts(raw: bytes) -> tuple[str, str, int, bool] | None:
    """(encoding class, doctype kind, element depth, namespaces) of a document inside the
    language's bounds, or None."""
    decoded = _decoded(raw)
    if decoded is None:
        return None
    encoding, text = decoded
    scan = _Scan(text)
    try:
        scan.misc()  # the XML declaration is skipped like a processing instruction
        kind, doctype_name, entities = "none", None, {}
        if scan.at("<!DOCTYPE"):
            scan.i += 9
            doctype_name, subset, entities = _doctype(scan)
            kind = "subset" if subset else "doctype"
            scan.misc()
        refs: set[str] = set()
        root, depth, namespace = _tree(scan, refs)
        scan.misc()
        if not scan.eof():
            raise ValueError("content after the root element")
    except (ValueError, IndexError):
        return None
    for value in entities.values():
        refs |= _references(value)
    if any(name not in _PREDEFINED and name not in entities for name in refs):
        return None
    if doctype_name is not None and doctype_name != root:
        return None
    if encoding in UTF16:
        if kind != "none" or namespace or depth > MAX_DEPTH_UTF16:
            return None
    elif depth > MAX_DEPTH:
        return None
    return encoding, kind, depth, namespace


def valid(raw: bytes) -> bool:
    """Well-formed XML according to libxml2, inside the bounds of the specification's
    language, and strictly valid (`harness.formats.xml.strictly_valid` with the uncertain rules
    above)."""
    return (_facts(raw) is not None and _well_formed(raw)
            and strictly_valid(raw, UNCERTAIN_REJECTED))


def class_of(raw: bytes) -> str | None:
    """The class of a valid document (see the module docstring), None for anything else."""
    if not valid(raw):
        return None
    encoding, kind, depth, namespace = _facts(raw)
    if encoding in UTF16:
        return f"{encoding}/depth{depth}"
    return f"{encoding}/{kind}/depth{depth}/{'ns' if namespace else 'plain'}"


SPEC = FormatSpec(
    name="xml_large",
    fan="specs/xml_large.fan",
    harness_dir="xml",
    coverage_source="expat",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="xml",
    parser="Expat 2.6.4 (libexpat; xmlparse.c, xmlrole.c, xmltok.c)",
    oracle="lxml (libxml2) well-formedness with namespaces, no external DTD, entities or "
    "network; own scanner for the language's bounds (encodings, DOCTYPE name, entities declared "
    "in the internal subset, depth); harness.strict's XML 1.0 and Namespaces MUST rules and the "
    "uncertain rules the specification avoids",
    binary="xml",
)
