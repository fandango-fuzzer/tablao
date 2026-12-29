"""XML: adapters and the canonical infoset they are compared on.

Every driver reports the document as a tree (drivers/xml.h): elements with their attributes
and children, character data, comments and processing instructions. `normalize_xml` turns it
into this canonical infoset:

- Names are expanded names, `{namespace URI}local` or `local` for no namespace. Prefixes are
  not compared (roxmltree and Go's Token API do not report them); namespace declarations are
  not compared as attributes (xml-rs and roxmltree report only the namespaces in scope), only
  through the names they bind. For the parsers without namespace processing (pugixml,
  tinyxml2) the normalizer resolves the qualified names they report with the xmlns
  attributes they report; a prefix that nothing declares is kept as `p:local`, so such a
  parser accepting a document that is not namespace-well-formed shows as a difference.
- Attributes are sorted by expanded name; values are compared as reported, so the parser's
  attribute-value normalization (XML 1.0 section 3.3.3: literal tab, CR and LF become spaces)
  is compared.
- Character data: adjacent text and CDATA sections are merged (CDATA boundaries are not part
  of the infoset) and empty text is dropped. Inside the root element every character is kept,
  whitespace-only text included; line ends are compared as reported, so the parser's
  line-end normalization (section 2.11) is compared. Outside the root element whitespace is
  not character data and is dropped; any other text there is kept.
- Comments are compared exactly; processing instructions by target and data, the data
  without the whitespace that separates it from the target (some parsers hand it out).
- The XML declaration and the DOCTYPE are not part of the value; neither are comments and
  processing instructions inside the DTD.

DTD and entities. The bounded language of harness/formats/xml.py has no DOCTYPE; that of
xml_large.py has one with an internal subset (element, attribute-list, entity and notation
declarations). The adapters are configured as
non-validating processors that never read an external DTD or external entity. Where the
parser reads the internal subset by default or as its documented non-validating behaviour
(Expat, libxml2 with XML_PARSE_NOENT and XML_PARSE_DTDATTR, the JDK's Xerces, roxmltree with
DTDs allowed), internal entities are expanded and default attributes reported. Go,
quick-xml, xml-rs, pugixml and tinyxml2 do not read DTDs: an entity an internal subset
declares is undefined for them, or (pugixml, tinyxml2) left as text.
"""
from __future__ import annotations

from harness.differential import registry
from harness.differential.core import BatchDriver, Comparator, Implementation

XML_NAMESPACE = "http://www.w3.org/XML/1998/namespace"
XMLNS_NAMESPACE = "http://www.w3.org/2000/xmlns/"
_SPACE = " \t\r\n"

# Normalization -------------------------------------------------------------------------------


def _text(hex_text: str) -> str:
    return bytes.fromhex(hex_text).decode("utf-8", "surrogateescape")


def _expanded(uri: str | None, local: str) -> str:
    return f"{{{uri}}}{local}" if uri else local


def _resolve(qname: str, scope: dict[str, str], element: bool) -> str:
    """The expanded name of a qualified name reported by a parser without namespace
    processing; an undeclared prefix leaves the qualified name as it is."""
    prefix, colon, local = qname.partition(":")
    if not colon or not prefix or not local or ":" in local:
        return _expanded(scope.get("") if element else None, qname)
    if prefix == "xml":
        return _expanded(XML_NAMESPACE, local)
    if prefix in scope and scope[prefix]:
        return _expanded(scope[prefix], local)
    return qname


def _is_declaration(uri: str, local: str) -> bool:
    return uri == XMLNS_NAMESPACE or (not uri and (local == "xmlns" or local.startswith("xmlns:")))


def _element(node: dict, scope: dict[str, str]) -> dict:
    attributes: list[list[str]] = []
    if "q" in node:  # a parser without namespace processing
        scope = dict(scope)
        raw = [(_text(local), _text(value)) for _, local, value in node["a"]]
        for qname, value in raw:
            if qname == "xmlns":
                scope[""] = value
            elif qname.startswith("xmlns:"):
                scope[qname[len("xmlns:"):]] = value
        name = _resolve(_text(node["q"]), scope, element=True)
        for qname, value in raw:
            if not _is_declaration("", qname):
                attributes.append([_resolve(qname, scope, element=False), value])
    else:
        name = _expanded(_text(node["e"][0]), _text(node["e"][1]))
        for uri, local, value in node["a"]:
            uri, local = _text(uri), _text(local)
            if not _is_declaration(uri, local):
                attributes.append([_expanded(uri, local), _text(value)])
    return {"element": name, "attributes": sorted(attributes),
            "children": _nodes(node["c"], scope, top=False)}


def _nodes(nodes: list[dict], scope: dict[str, str], top: bool) -> list[dict]:
    out: list[dict] = []
    for node in nodes:
        if "t" in node:
            text = _text(node["t"])
            if out and "text" in out[-1]:
                out[-1]["text"] += text
            elif text:
                out.append({"text": text})
        elif "m" in node:
            out.append({"comment": _text(node["m"])})
        elif "p" in node:
            out.append({"pi": [_text(node["p"][0]), _text(node["p"][1]).lstrip(_SPACE)]})
        else:
            out.append(_element(node, scope))
    if top:
        out = [node for node in out if "text" not in node or node["text"].strip(_SPACE)]
    return out


def normalize_xml(value: dict) -> dict:
    return {"doc": _nodes(value["doc"], {}, top=True)}


def _kind(node: dict) -> str:
    return next(iter(node))


def _difference(a: list[dict], b: list[dict], top: bool) -> str:
    where = "document " if top else ""
    for x, y in zip(a, b):
        if x == y:
            continue
        if _kind(x) != _kind(y):
            return f"{where}structure"
        kind = _kind(x)
        if kind == "element":
            if x["element"] != y["element"]:
                return "element name"
            if [n for n, _ in x["attributes"]] != [n for n, _ in y["attributes"]]:
                return "attribute names"
            if x["attributes"] != y["attributes"]:
                return "attribute value"
            return _difference(x["children"], y["children"], top=False)
        if kind == "text":
            both_space = not x["text"].strip(_SPACE) and not y["text"].strip(_SPACE)
            return f"{where}{'whitespace' if both_space else 'text'}"
        return f"{where}{'processing instruction' if kind == 'pi' else kind}"
    return f"{where}node count"


def xml_comparator() -> Comparator:
    return Comparator(lambda a, b, raw: a == b,
                      lambda reference, other, raw: _difference(reference["doc"], other["doc"],
                                                                top=True))


# The W3C suite's canonical form -------------------------------------------------------------


def _clark_escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("\t", "&#9;").replace("\n", "&#10;")
            .replace("\r", "&#13;"))


def canonical(value: dict) -> str | None:
    """James Clark's canonical form of a normalized document, or None when a name has a
    namespace URI."""
    out: list[str] = []

    def node(item: dict, top: bool) -> bool:
        if "element" in item:
            name = item["element"]
            if name.startswith("{") or any(n.startswith("{") for n, _ in item["attributes"]):
                return False
            out.append(f"<{name}")
            for attribute, text in sorted(item["attributes"]):
                out.append(f' {attribute}="{_clark_escape(text)}"')
            out.append(">")
            if not all(node(child, False) for child in item["children"]):
                return False
            out.append(f"</{name}>")
        elif "text" in item:
            if not top:
                out.append(_clark_escape(item["text"]))
        elif "pi" in item:
            out.append(f"<?{item['pi'][0]} {item['pi'][1]}?>")
        return True

    if not all(node(item, True) for item in value["doc"]):
        return None
    return "".join(out)


# The adapters --------------------------------------------------------------------------------


def _rust(name: str, version: str, implementation: str, note: str = "") -> Implementation:
    return BatchDriver(name, version, "Rust", [registry.BIN / "rsxml", implementation],
                       normalize=normalize_xml, note=note)


def implementations() -> list[Implementation]:
    xml = normalize_xml
    java = BatchDriver("java-sax", "system package, internal Xerces", "Java",
                       [registry.JAVA, "-XX:-CreateCoredumpOnCrash", "-cp",
                        registry.BUILD / "java", "XmlDriver"], normalize=xml, startup=20.0)
    java.available = lambda: registry.JAVA.exists() and \
        (registry.BUILD / "java" / "XmlDriver.class").exists()
    pugixml = registry._c("pugixml", "1.16", "xml_pugixml", xml,
                          note="no namespace processing; names resolved by the normalizer")
    tinyxml2 = registry._c("tinyxml2", "11.0.0", "xml_tinyxml2", xml,
                           note="no namespace processing; names resolved by the normalizer")
    for adapter in (pugixml, tinyxml2):
        adapter.language = "C++ (ASan+UBSan)"
    return [
        registry._c("expat", "2.6.4", "xml_expat", xml),
        registry._c("libxml2", "2.15.4", "xml_libxml2", xml),
        pugixml,
        tinyxml2,
        registry._go("go-encoding/xml", "Go 1.27.1", "encoding/xml", xml),
        _rust("rust-quick-xml", "0.42.0", "quick-xml"),
        _rust("rust-roxmltree", "0.21.1", "roxmltree"),
        _rust("rust-xml-rs", "xml 1.4.0", "xml-rs"),
        java,
    ]


def comparator() -> Comparator:
    return xml_comparator()

