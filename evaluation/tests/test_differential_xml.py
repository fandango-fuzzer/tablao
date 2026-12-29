"""The XML adapters of the differential harness: the canonical infoset, the
W3C canonical form used to check adapters against the conformance suite, and every installed
adapter on hand-built documents, with the known differences of single parsers.
Adapters whose tool is missing are skipped (harness/differential/build.sh)."""
from __future__ import annotations

import pytest

from harness.differential import handbuilt_xml as handbuilt, registry, xmldiff
from harness.differential.xmldiff import canonical
from harness.differential.core import OK, REJECT
from harness.formats import xml as oracle


def h(text: str) -> str:
    return text.encode().hex()


def element(local, children=(), attributes=(), uri=""):
    return {"e": [h(uri), h(local)], "a": [[h(u), h(n), h(v)] for u, n, v in attributes],
            "c": list(children)}


def test_text_is_merged_and_document_whitespace_dropped():
    value = xmldiff.normalize_xml({"doc": [
        {"t": h("\n")}, {"m": h(" c ")},
        element("r", [{"t": h("a")}, {"t": h("")}, {"t": h("b")}, {"p": [h("t"), h("  d ")]}]),
        {"t": h(" \t")}]})
    assert value == {"doc": [{"comment": " c "}, {"element": "r", "attributes": [], "children": [
        {"text": "ab"}, {"pi": ["t", "d "]}]}]}


def test_names_are_expanded_and_declarations_are_not_attributes():
    aware = xmldiff.normalize_xml({"doc": [element("e", [], [("urn:p", "a", "1"), ("", "b", "2"),
                                                             (xmldiff.XMLNS_NAMESPACE, "p", "u")],
                                                   uri="urn:d")]})
    unaware = xmldiff.normalize_xml({"doc": [{"q": h("e"), "a": [
        ["", h("xmlns"), h("urn:d")], ["", h("xmlns:p"), h("urn:p")], ["", h("p:a"), h("1")],
        ["", h("b"), h("2")]], "c": []}]})
    assert aware == unaware == {"doc": [{"element": "{urn:d}e", "attributes": [
        ["b", "2"], ["{urn:p}a", "1"]], "children": []}]}


def test_resolution_scopes_and_undeclared_prefixes():
    value = xmldiff.normalize_xml({"doc": [{"q": h("r"), "a": [["", h("xmlns:p"), h("urn:1")]],
                                            "c": [{"q": h("p:e"), "a": [
                                                ["", h("xmlns:p"), h("urn:2")],
                                                ["", h("xml:lang"), h("en")]], "c": []},
                                                  {"q": h("p:f"), "a": [], "c": []},
                                                  {"q": h("q:g"), "a": [], "c": []}]}]})
    children = value["doc"][0]["children"]
    assert [c["element"] for c in children] == ["{urn:2}e", "{urn:1}f", "q:g"]
    assert children[0]["attributes"] == [[f"{{{xmldiff.XML_NAMESPACE}}}lang", "en"]]


def test_explanations():
    explain = xmldiff.xml_comparator().explain
    base = xmldiff.normalize_xml({"doc": [element("r", [{"t": h("a")}], [("", "x", "1")])]})
    other_text = xmldiff.normalize_xml({"doc": [element("r", [{"t": h("b")}], [("", "x", "1")])]})
    other_value = xmldiff.normalize_xml({"doc": [element("r", [{"t": h("a")}], [("", "x", "2")])]})
    no_text = xmldiff.normalize_xml({"doc": [element("r", [], [("", "x", "1")])]})
    assert explain(base, other_text, b"") == "text"
    assert explain(base, other_value, b"") == "attribute value"
    assert explain(base, no_text, b"") == "node count"


def test_w3c_canonical_form():
    value = {"doc": [{"pi": ["p", "x"]}, {"element": "doc", "attributes": [["b", "<\"\t"],
                                                                            ["a", "&"]],
                                           "children": [{"text": "\r\n>"}, {"comment": "c"},
                                                        {"pi": ["q", ""]}]}]}
    assert canonical(value) == ('<?p x?><doc a="&amp;" b="&lt;&quot;&#9;">&#13;&#10;&gt;'
                                '<?q ?></doc>')
    assert canonical({"doc": [{"element": "{u}e", "attributes": [], "children": []}]}) is None


def test_handbuilt_documents_are_valid_and_cover_every_class():
    classes = set()
    for name, raw in handbuilt.xml_samples().items():
        if name.startswith("outside-"):
            continue
        assert oracle.valid(raw), name
        classes.add(oracle.class_of(raw))
    assert set(oracle.CLASSES) <= classes


def test_the_registry_has_at_least_five_parsers():
    adapters = registry.implementations("xml")
    assert len(adapters) >= 5 and len({a.name for a in adapters}) == len(adapters)


# Installed adapters ---------------------------------------------------------------------------

SAMPLES = handbuilt.xml_samples()
# Documents every adapter reads alike: no whitespace between elements (tinyxml2 drops it), no
# processing instruction in content (tinyxml2 rejects it), no literal whitespace in attribute
# values (Go and tinyxml2 keep it), no CR (Go, quick-xml and roxmltree keep it in places),
# UTF-8 only (quick-xml, roxmltree and tinyxml2 read nothing else correctly).
COMMON = ["attr-double", "attr-single", "attr-three", "attr-references", "attr-utf8",
          "text-plain", "text-references", "text-utf8", "child-nested", "child-four",
          "cdata-one", "cdata-two", "comment-one", "comment-several", "ns-prefix",
          "ns-default-and-prefix", "ns-local-declaration", "ns-undeclare-default",
          "ns-prefixed-attributes", "ns-redeclare", "ns-xml-prefix", "prolog-declaration",
          "prolog-declaration-encoding"]
COMMON = [f"{name}.xml" for name in COMMON if name != "comment-several"]


def _reference() -> dict[str, dict]:
    expat = next(a for a in registry.implementations("xml") if a.name == "expat")
    if not expat.available():
        pytest.skip("expat is not built (harness/differential/build.sh)")
    outcomes = expat.run([SAMPLES[name] for name in COMMON], "xml")
    assert all(o.kind == OK for o in outcomes)
    return {name: o.value for name, o in zip(COMMON, outcomes)}


@pytest.mark.parametrize("adapter", registry.implementations("xml"), ids=lambda a: a.name)
def test_installed_adapters_agree_on_common_documents(adapter):
    if not adapter.available():
        pytest.skip(f"{adapter.name} is not installed (harness/differential/build.sh)")
    reference = _reference()
    outcomes = adapter.run([SAMPLES[name] for name in COMMON], "xml")
    for name, outcome in zip(COMMON, outcomes):
        assert outcome.kind == OK, (name, outcome)
        assert outcome.value == reference[name], name


# Differences of single parsers that the validation found, on hand-built documents of the
# bounded language: the parser, the document, its outcome and how its value differs from
# Expat's.
DOCUMENTED = [
    ("tinyxml2", "pi-one.xml", REJECT, None),
    ("tinyxml2", "child-depth-three.xml", OK, "structure"),
    ("go-encoding/xml", "attr-whitespace.xml", OK, "attribute value"),
    ("go-encoding/xml", "prolog-bom.xml", OK, "document structure"),
    ("go-encoding/xml", "comment-several.xml", OK, "comment"),
    ("rust-roxmltree", "text-cr-before-entity.xml", OK, "text"),
    ("rust-roxmltree", "prolog-declaration-newline.xml", OK, "document structure"),
    ("rust-quick-xml", "latin1-text.xml", REJECT, None),
    ("rust-quick-xml", "latin1-utf8-bytes.xml", OK, "text"),
]


@pytest.mark.parametrize("name,sample,kind,how", DOCUMENTED,
                         ids=[f"{n}-{s}" for n, s, _, _ in DOCUMENTED])
def test_documented_differences(name, sample, kind, how):
    adapters = {a.name: a for a in registry.implementations("xml")}
    adapter, expat = adapters[name], adapters["expat"]
    if not adapter.available() or not expat.available():
        pytest.skip("adapter not built")
    reference = expat.run([SAMPLES[sample]], "xml")[0]
    outcome = adapter.run([SAMPLES[sample]], "xml")[0]
    assert reference.kind == OK and outcome.kind == kind, outcome
    if how is not None:
        assert xmldiff.xml_comparator().explain(reference.value, outcome.value, b"") == how
