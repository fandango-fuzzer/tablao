"""XML plug-in: the lxml oracle and the lexical labeller on hand-built valid and invalid inputs.

The C harness checks at the bottom run only when `csubjects/xml/xml_harness` has been built
(`scripts/build_parsers.sh`); they pin that Expat and the oracle agree on the same documents.
"""

import subprocess
import sys

import pytest

from harness import formats
from harness.formats import xml

SPEC = formats.load("xml")

# One hand-written document per class, using the subset's surface forms.
CLASS_EXAMPLES = {
    "attr": b'<?xml version="1.0"?>\n<doc a="1 &amp; 2" b=\'&#233;\'></doc>\n',
    "text": b"<doc>caf\xc3\xa9 &lt;b&gt; &#x41;&#169; ]x</doc>",
    "child": b"\xef\xbb\xbf<doc>\n  <a><e/><h>t</h></a>\n  <list></list>\n</doc>",
    "cdata": b"<doc><![CDATA[<raw> & ]]><![CDATA[]]></doc>",
    "comment": b"<!-- head --><doc><!-- a-b --><!----></doc><?tail?>",
    "pi": b"<doc><?target data?><?t2?></doc>",
    "ns": b"<doc xmlns:p='urn:a' xmlns='urn:b'>\n<p:e p:a='1'/><q:e xmlns:q='urn:q'>x</q:e></doc>",
}

LATIN1 = b'<?xml version="1.0" encoding="ISO-8859-1"?><doc>\xc3\xa9\x80</doc>'

# Well-formed XML outside every declared class: valid, but labelled None.
VALID_UNLABELLED = {
    "mixed text and element": b"<doc>t<e/></doc>",
    "attributes and content": b'<doc a="1">t</doc>',
    "cdata and comment": b"<doc><![CDATA[x]]><!--c--></doc>",
    "empty root": b"<doc></doc>",
    "namespace without children": b"<doc xmlns:p='urn:a'></doc>",
    "namespace inside child class": b"<doc><e xmlns='urn:a'/></doc>",
    "namespace with root attribute": b"<doc xmlns:p='urn:a' a='1'><p:e/></doc>",
}

# Not well-formed (or outside the DTD-free subset): the oracle must reject every one.
INVALID = {
    "empty": b"",
    "mismatched tags": b"<a></b>",
    "unclosed root": b"<a>",
    "two roots": b"<a/><b/>",
    "trailing text": b"<a/>x",
    "unbound element prefix": b"<p:a/>",
    "unbound attribute prefix": b"<a p:x='1'/>",
    "empty prefix binding": b"<a xmlns:p=''/>",
    "duplicate attribute": b'<a x="1" x="2"/>',
    "duplicate expanded attribute": b'<a xmlns:p="u" xmlns:q="u" p:x="1" q:x="2"/>',
    "lt in attribute": b'<a x="<"/>',
    "cdata end in text": b"<a>x]]>y</a>",
    "double hyphen in comment": b"<a><!-- a -- b --></a>",
    "comment ends with hyphen": b"<a><!-- a ---></a>",
    "reserved pi target": b"<a><?xml x?></a>",
    "colon in pi target": b"<a><?p:q x?></a>",
    "undefined entity": b"<a>&foo;</a>",
    "char ref zero": b"<a>&#0;</a>",
    "control character": b"<a>\x01</a>",
    "truncated utf8": b"<a>\xc3</a>",
    "declaration not first": b' <?xml version="1.0"?><a/>',
    "doctype": b"<!DOCTYPE a><a/>",
    "internal entity": b'<!DOCTYPE a [<!ENTITY e "x">]><a>&e;</a>',
    "reserved root name": b"<xmlA a='1'></xmlA>",  # XML 1.0 2.3; Expat accepts it
}


@pytest.mark.parametrize("label", sorted(CLASS_EXAMPLES))
def test_class_examples_are_valid_and_labelled(label):
    raw = CLASS_EXAMPLES[label]
    assert SPEC.valid(raw)
    assert SPEC.class_of(raw) == label


def test_examples_cover_every_declared_class():
    assert set(CLASS_EXAMPLES) == set(SPEC.classes) == set(xml.CLASSES)


def test_latin1_document_is_valid_text():
    assert SPEC.valid(LATIN1)
    assert SPEC.class_of(LATIN1) == "text"


@pytest.mark.parametrize("name", sorted(VALID_UNLABELLED))
def test_valid_documents_outside_the_classes_are_unlabelled(name):
    raw = VALID_UNLABELLED[name]
    assert SPEC.valid(raw)
    assert SPEC.class_of(raw) is None


@pytest.mark.parametrize("name", sorted(INVALID))
def test_oracle_rejects_malformed_or_out_of_subset(name):
    assert not SPEC.valid(INVALID[name])


def test_labeller_tolerates_garbage():
    for raw in (b"", b"<", b"<a", b"<a b='1", b"<a><!--", b"<a></a><", b"\xff\xfe<\x00a\x00/>"):
        assert SPEC.class_of(raw) is None


def test_oracle_does_not_use_expat():
    """The oracle still works when pyexpat (the parser under test) cannot be imported."""
    code = (
        "import sys; sys.modules['pyexpat'] = None; sys.modules['xml.parsers.expat'] = None\n"
        "from harness.formats import xml\n"
        f"assert xml.valid({CLASS_EXAMPLES['ns']!r})\n"
        "assert not xml.valid(b'<a></b>')\n"
        "assert 'pyexpat' not in [m for m, v in sys.modules.items() if v is not None]\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True, cwd=formats.base.ROOT)


needs_harness = pytest.mark.skipif(
    not SPEC.harness_path.exists(), reason="run scripts/build_parsers.sh to build xml_harness"
)


@needs_harness
def test_expat_harness_accepts_every_class_example():
    examples = [*CLASS_EXAMPLES.values(), LATIN1, *VALID_UNLABELLED.values()]
    assert SPEC.decoded_count(examples) == len(examples)


@needs_harness
@pytest.mark.parametrize(
    "name", sorted(set(INVALID) - {"doctype", "internal entity", "reserved root name"})
)
def test_expat_harness_rejects_malformed(name):
    assert SPEC.decoded_count([INVALID[name]]) == 0


@needs_harness
def test_expat_harness_fails_batch_with_one_bad_input():
    good = CLASS_EXAMPLES["text"]
    assert SPEC._run_harness([good, good]) == 0
    assert SPEC._run_harness([good, INVALID["mismatched tags"], good]) != 0
