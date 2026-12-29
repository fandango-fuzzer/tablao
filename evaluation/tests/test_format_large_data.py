"""Oracles and labellers of the large data formats, on hand-built inputs.

The specifications are cbor_large, json_large and xml_large, all of the benchmark. The inputs
are built here byte by byte, without the generators, so the tests pin the language each oracle
accepts: every declared class has a valid member, the bounds of the language are enforced, and
single corruptions of a valid member or inputs outside the bounds are rejected. Every class
witness also parses with the specification and satisfies all its constraints, so every declared
class is non-empty in the specification's language. The C harness checks run only where
`csubjects/<fmt>/<fmt>_harness` is built (scripts/build_parsers.sh).
"""

import subprocess
import sys

import pytest

from harness import formats
from harness.baselines import parse_back

CBOR = formats.load("cbor_large")


def test_variants_share_the_parsers():
    assert CBOR.binary == "cbor"


# ---------------------------------------------------------------- CBOR

def text(value: str, head: bytes | None = None) -> bytes:
    data = value.encode()
    return (head if head is not None else bytes([0x60 + len(data)])) + data


DATETIME = b"\x74" + b"2013-03-21T20:04:00Z"

CBOR_WITNESSES = {
    "uint": b"\x1b\xff\xff\xff\xff\xff\xff\xff\xff",
    "nint": b"\x38\x63",
    "float": b"\xf9\x7e\x00",
    "simple": b"\xf8\x20",
    "bytes/definite": b"\x43abc",
    "bytes/indefinite": b"\x5f\x42ab\x58\x01c\xff",
    "text/definite": text("ét\U0001f600"),
    "text/indefinite": b"\x7f" + text("a") + text("中", b"\x79\x00\x03") + b"\xff",
    "array/1/definite": b"\x80",
    "array/1/indefinite": b"\x9f\x01\xf5\xff",
    "array/2/definite": b"\x82\x01\x80",
    "array/2/indefinite": b"\x81\x9f\xff",
    "array/3/definite": b"\x98\x01\x81\x99\x00\x00",
    "array/3/indefinite": b"\x81\x9f\x9f\xff\xff",
    "array/4/definite": b"\x81\x81\x81\x84\x01\x02\x03\x04",
    "array/4/indefinite": b"\x81\x81\x81\x9f\x5f\xff\xff",
    "map/1/definite": b"\xa2\x01\x02\x61k\xf6",
    "map/1/indefinite": b"\xbf\x61a\x01\xff",
    "map/2/definite": b"\xa1\x20\xa0",
    "map/2/indefinite": b"\xa1\x01\xbf\xff",
    "map/3/definite": b"\xa1\x01\xa1\x02\x80",
    "map/3/indefinite": b"\xbf\x01\x81\x9f\xff\xff",
    "map/4/definite": b"\xa1\x01\xa1\x02\xa1\x03\xa1\x04\x05",
    "map/4/indefinite": b"\xa1\x01\xa1\x02\xa1\x03\xbf\x04\x05\xff",
    "tag/datetime": b"\xc0" + DATETIME,
    "tag/epoch": b"\xc1\x1a\x51\x4b\x67\xb0",
    "tag/bignum": b"\xc2\x48\x01\x00\x00\x00\x00\x00\x00\x00",
    "tag/decimal": b"\xc4\x82\x21\x19\x6a\xb3",
    "tag/conversion": b"\xd5\x43abc",
    "tag/embedded": b"\xd8\x18\x58\x02\x18\x64",
    "tag/uri": b"\xd8\x20" + text("http://example.org/"),
    "tag/self-described": b"\xd9\xd9\xf7\x80",
}


def test_cbor_declares_32_classes():
    assert len(CBOR.classes) == len(set(CBOR.classes)) == 32
    assert set(CBOR_WITNESSES) == set(CBOR.classes)


@pytest.mark.parametrize("label", CBOR.classes)
def test_cbor_every_class_has_a_valid_member(label):
    raw = CBOR_WITNESSES[label]
    assert CBOR.valid(raw)
    assert CBOR.class_of(raw) == label


CBOR_FORMS = {
    # every argument width of an integer, string, count and tag number
    b"\x18\x00": "uint", b"\x19\xff\xff": "uint", b"\x1a\x00\x00\x00\x00": "uint",
    b"\x3b\xff\xff\xff\xff\xff\xff\xff\xff": "nint",
    b"\x5b\x00\x00\x00\x00\x00\x00\x00\x01\x00": "bytes/definite",
    b"\x7a\x00\x00\x00\x02\xc3\xa9": "text/definite",
    b"\x9b\x00\x00\x00\x00\x00\x00\x00\x01\x00": "array/1/definite",
    b"\xbb\x00\x00\x00\x00\x00\x00\x00\x00": "map/1/definite",
    b"\xdb\x00\x00\x00\x00\x00\x00\x00\x01\xfb\x7f\xf0\x00\x00\x00\x00\x00\x00": "tag/epoch",
    b"\xdb\x00\x00\x00\x00\x00\x00\xd9\xf7\x01": "tag/self-described",
    # floats and simple values
    b"\xfa\x7f\x80\x00\x00": "float", b"\xfb\x00\x00\x00\x00\x00\x00\x00\x00": "float",
    b"\xe0": "simple", b"\xf3": "simple", b"\xf4": "simple", b"\xf7": "simple",
    b"\xf8\xff": "simple",
    # empty strings, chunk counts 0 and 3, keys of every kind, distinct in the data model
    b"\x5f\xff": "bytes/indefinite", b"\x7f\x60\x60\x60\xff": "text/indefinite",
    b"\xa4\x00\x01\x20\x01\x40\x01\x60\x01": "map/1/definite",
    b"\xa2\x5f\x41a\xff\x01\x7f\x61a\xff\x01": "map/1/indefinite",
    # tag forms: date-time with milliseconds and with an offset, a bignum mantissa, tags in
    # tags, the four tags with any content
    b"\xd8\x00\x78\x18" + b"2013-03-21T20:04:00.250Z": "tag/datetime",
    b"\xc0\x78\x19" + b"0000-12-28T23:59:59-23:59": "tag/datetime",
    b"\xc5\x98\x02\x00\xc3\x5f\x41\x01\xff": "tag/decimal",
    b"\xd9\xd9\xf7\xd6\xd7\xa1\x00\x40": "tag/self-described",
    b"\xd8\x18\x58\x05\x7f\x61a\x60\xff": "tag/embedded",
    b"\xd8\x20" + text("http://example.org/a0z9"): "tag/uri",
    # a map at level 4, whose values are scalars, and a level-4 tag around a scalar
    b"\x81\x81\x81\xa1\x01\x02": "array/4/definite",
    b"\x81\x81\x81\xd5\x02": "array/3/definite",
}


def test_cbor_forms_are_accepted():
    for raw, label in CBOR_FORMS.items():
        assert CBOR.valid(raw), raw.hex()
        assert CBOR.class_of(raw) == label, raw.hex()


CBOR_INVALID = {
    "empty": b"",
    "truncated": b"\x82\x01",
    "trailing byte": b"\x01\x01",
    "reserved additional information": b"\x1c",
    "indefinite integer": b"\x1f",
    "indefinite tag": b"\xdf\x01",
    "break outside an indefinite item": b"\xff",
    "two-byte simple value below 32": b"\xf8\x10",
    "chunk of another type": b"\x5f\x61a\xff",
    "indefinite chunk": b"\x5f\x5f\xff\xff",
    "invalid UTF-8": b"\x61\xff",
    "encoded surrogate": b"\x63\xed\xa0\x80",
    "UTF-8 split across chunks": b"\x7f\x61\xc3\x61\xa9\xff",
    "duplicate key in two widths": b"\xa2\x01\x00\x18\x01\x00",
    "duplicate chunked key": b"\xa2\x62ab\x00\x7f\x61a\x61b\xff\x00",
    "array as a key": b"\xa1\x80\x00",
    "float as a key": b"\xa1\xf9\x00\x00\x00",
    "map with a key and no value": b"\xbf\x01\xff",
    "five items": b"\x85\x01\x02\x03\x04\x05",
    "five pairs": b"\xa5\x00\x00\x01\x00\x02\x00\x03\x00\x04\x00",
    "array at level 5": b"\x81\x81\x81\x81\x80",
    "tag at level 5": b"\x81\x81\x81\x81\xd5\x01",
    "decimal fraction at level 4": b"\x81\x81\x81\xc4\x82\x01\x02",
    "byte string of 9 bytes": b"\x49" + bytes(9),
    "text of 6 characters": text("abcdef"),
    "four chunks": b"\x5f\x40\x40\x40\x40\xff",
    "unregistered tag": b"\xc6\x01",
    "tag 0 holding an integer": b"\xc0\x01",
    "tag 0 on 29 February": b"\xc0\x74" + b"2013-02-29T20:04:00Z",
    "tag 0 in a two-byte width": b"\xc0\x79\x00\x14" + b"2013-03-21T20:04:00Z",
    "tag 1 holding text": b"\xc1\x61a",
    "tag 2 holding text": b"\xc2\x61a",
    "tag 4 holding three items": b"\xc4\x83\x01\x02\x03",
    "tag 4 holding an indefinite pair": b"\xc4\x9f\x01\x02\xff",
    "tag 4 with a float mantissa": b"\xc4\x82\x01\xf9\x00\x00",
    "tag 24 holding two items": b"\xd8\x18\x58\x02\x01\x02",
    "tag 24 with a two-byte length": b"\xd8\x18\x59\x00\x01\x01",
    "tag 24 holding an array": b"\xd8\x18\x58\x01\x80",
    "tag 32 with another URI": b"\xd8\x20" + text("https://example.org"),
}


@pytest.mark.parametrize("name", sorted(CBOR_INVALID))
def test_cbor_outside_the_language_is_rejected(name):
    raw = CBOR_INVALID[name]
    assert not CBOR.valid(raw)
    assert CBOR.class_of(raw) is None


def test_cbor_witnesses_are_in_the_specification_language():
    raws = list(CBOR_WITNESSES.values()) + list(CBOR_FORMS)
    back = parse_back("cbor_large", raws + list(CBOR_INVALID.values()))
    assert [raw.hex() for raw in raws if not back.member[raw]] == []
    assert [name for name, raw in CBOR_INVALID.items() if back.member[raw]] == []


# ---------------------------------------------------------------- JSON

JSON = formats.load("json_large")

# One member per declared class, written by hand.
JSON_WITNESSES = {
    "object/1/plain": b"{}",
    "object/1/escaped": b'{ "k\\n": 1, "x": "\xc3\xa9" }',
    "object/2/plain": b'{"a":[1,2,3],"b":{},"c":null,"d":true}',
    "object/2/escaped": b'{"a":{"\\u00e9":false}}',
    "object/3/plain": b'{"a":[[1],[2,3]],"b":"q"}',
    "object/3/escaped": b'{"a":[{"b":"\\ud83d\\ude00"}]}',
    "object/4/plain": b'{"a":{"b":{"c":{"d":0,"e":-1.5e3}}}}',
    "object/4/escaped": b'{"a":[[[ "\\t", "\xf0\x9f\x98\x80" ]]]}',
    "array/1/plain": b"[ ]",
    "array/1/escaped": b'["\\/",1,true,null]',
    "array/2/plain": b"[[],{}]",
    "array/2/escaped": b'[{"\\"":"x"}]',
    "array/3/plain": b"[[[]]]",
    "array/3/escaped": b'[[{"a":"\xe4\xb8\xad"}]]',
    "array/4/plain": b"\t[[[[1,2]]]]\r\n",
    "array/4/escaped": b'[[[{"\\b":"\\f"}]]]',
    "string/plain": b'"hello /!"',
    "string/utf8": b'"\xc3\xa9\xe2\x82\xac\xf4\x8f\xbf\xbf"',
    "string/short-escape": b'"a\\r\\\\\xc3\xa9"',
    "string/u-escape": b'"\\u0000\\uFFFF\\n"',
    "string/surrogate-pair": b'"\\uDBFF\\uDFFF\\u0041"',
    "number/int": b"-123456789012",
    "number/frac": b"0.000001",
    "number/exp": b"9E-999",
    "number/frac-exp": b"-0.5e+12",
    "literal/true": b"true",
    "literal/false": b"  false",
    "literal/null": b"null\n\n",
}


def test_json_declares_28_classes():
    assert len(JSON.classes) == len(set(JSON.classes)) == 28
    assert set(JSON_WITNESSES) == set(JSON.classes)


@pytest.mark.parametrize("label", JSON.classes)
def test_json_every_class_has_a_valid_member(label):
    raw = JSON_WITNESSES[label]
    assert JSON.valid(raw)
    assert JSON.class_of(raw) == label


def test_json_bounds_at_their_limits_are_accepted():
    cases = [
        b'{"a":1,"b":2,"c":3,"d":4}',  # 4 members at depth 1
        b"[[1,2,3],[4,5,6],[7,8,9],[0,0,0]]",  # 3 elements at depth 2
        b"[[[1,2,3]]]",  # 3 elements at depth 3
        b'"12345678"',  # 8 characters
        b'"\\uD834\\uDD1E\\uD834\\uDD1E\\uD834\\uDD1E\\uD834\\uDD1E\\uD834\\uDD1E'
        b'\\uD834\\uDD1E\\uD834\\uDD1E\\uD834\\uDD1E"',  # 8 pairs: 8 characters
        b"-999999999999.999999E-999",
        b"  [  1  ,  2  ]  ",  # two blanks in every gap
    ]
    assert all(JSON.valid(raw) for raw in cases)


JSON_INVALID = {
    "empty": b"",
    "truncated": b'{"a":[1,2]',
    "trailing comma": b"[1,2,]",
    "text after the value": b"{} x",
    "NaN": b"NaN",
    "byte order mark": b"\xef\xbb\xbf{}",
    "unpaired surrogate": b'"\\ud800"',
    "invalid UTF-8": b'"\xff"',
    "depth 5": b"[[[[[]]]]]",
    "5 members at depth 1": b'{"a":1,"b":2,"c":3,"d":4,"e":5}',
    "4 elements at depth 2": b"[[1,2,3,4]]",
    "3 elements at depth 4": b"[[[[1,2,3]]]]",
    "string of 9 characters": b'"123456789"',
    "three blanks": b"[   1]",
    "raw DEL": b'"\x7f"',
    "13 integer digits": b"1234567890123",
    "7 fraction digits": b"0.1234567",
    "4 exponent digits": b"1e1000",
    "leading zero": b"01",
}


@pytest.mark.parametrize("name", sorted(JSON_INVALID))
def test_json_outside_the_language_is_rejected(name):
    raw = JSON_INVALID[name]
    assert not JSON.valid(raw)
    assert JSON.class_of(raw) is None


needs_json_harness = pytest.mark.skipif(
    not JSON.harness_path.exists(), reason="run scripts/build_parsers.sh to build json_harness"
)


@needs_json_harness
def test_json_witnesses_decode_with_cjson():
    raws = list(JSON_WITNESSES.values())
    assert JSON.decoded_count(raws) == len(raws)


def test_json_witnesses_are_in_the_specification_language():
    raws = list(JSON_WITNESSES.values())
    back = parse_back("json_large", raws + list(JSON_INVALID.values()))
    assert [raw for raw in raws if not back.member[raw]] == []
    assert [name for name, raw in JSON_INVALID.items() if back.member[raw]] == []


# ---------------------------------------------------------------- XML

XML = formats.load("xml_large")

XML_DECLARATIONS = {
    "utf8": b'<?xml version="1.0" encoding="UTF-8"?>',
    "latin1": b'<?xml version="1.0" encoding="ISO-8859-1"?>',
    "ascii": b"<?xml version='1.0' encoding='us-ascii' standalone='no'?>",
}
XML_DOCTYPES = {
    "none": b"",
    "doctype": b"<!DOCTYPE r>\n",
    "subset": b'<!DOCTYPE r [<!ENTITY ea "x&#233;">]>',
}
# The root's content by element depth; depth 1 is the root alone.
XML_CONTENT = {
    1: b" &lt;",
    2: b"<a b='1'>t</a><e/>",
    3: b"<a><b>t</b></a>",
    4: b"<list><a><e/></a></list>",
}
XML_NS_CONTENT = {
    1: b"t",
    2: b"<p:e p:a='1'>t</p:e>",
    3: b"<a><p:f/></a>",
    4: b"<a><b><p:f/></b></a>",
}


def xml_document(encoding="utf8", doctype="none", depth=1, ns=False):
    """An 8-bit document of the given class."""
    text = b"" if encoding == "ascii" else b"caf\xc3\xa9"
    reference = b"&ea;" if doctype == "subset" else b""
    content = (XML_NS_CONTENT if ns else XML_CONTENT)[depth]
    attributes = b' xmlns:p="urn:p"' if ns else b""
    return (XML_DECLARATIONS[encoding] + XML_DOCTYPES[doctype] + b"<r" + attributes + b">" + text
            + reference + content + b"</r>")


def xml_utf16(order, depth):
    text = '<?xml version="1.0" encoding="UTF-16"?><r a="\u00e9">\u4e2d\U0001f600&#x4E2;'
    text += "<k>t</k>" if depth == 2 else "<!--c-->"
    text += "</r>"
    if order == "utf16le":
        return b"\xff\xfe" + text.encode("utf-16-le")
    return b"\xfe\xff" + text.encode("utf-16-be")


def xml_member(label):
    parts = label.split("/")
    if parts[0] in ("utf16le", "utf16be"):
        return xml_utf16(parts[0], int(parts[1][5:]))
    encoding, doctype, depth, namespaces = parts
    return xml_document(encoding, doctype, int(depth[5:]), namespaces == "ns")


def test_xml_declares_76_classes():
    assert len(XML.classes) == len(set(XML.classes)) == 76
    assert XML.binary == "xml"


@pytest.mark.parametrize("label", XML.classes)
def test_xml_every_class_has_a_valid_member(label):
    raw = xml_member(label)
    assert XML.valid(raw)
    assert XML.class_of(raw) == label


XML_FULL_SUBSET = (
    b'<?xml version="1.0" standalone="yes"?>\n<!-- head -->'
    b"<!DOCTYPE doc [\n"
    b"  <!ELEMENT a (#PCDATA|a|list)*>\n  <!ELEMENT b ((e,list?)|(g|a)+)*>\n"
    b"  <!ELEMENT e EMPTY>\n"
    b'  <!ENTITY ea "&#233;&amp;x">\n  <!ENTITY eb "<i>t</i>&ea;<e/>">\n'
    b'  <!ENTITY ex SYSTEM "ex.xml">\n  <!ENTITY un SYSTEM "u.bin" NDATA n1>\n'
    b"  <!ATTLIST a d1 CDATA #FIXED 'v' d2 (v1|v2) \"v2\" d3 IDREFS #IMPLIED>\n"
    b'  <!ATTLIST e d1x NOTATION (n1|n2) "n1" d2 NMTOKENS "1 x.">\n'
    b'  <!NOTATION n1 SYSTEM "n1.bin">\n  <!NOTATION n2 PUBLIC "-//N//x">\n'
    b"  <!ENTITY % pd \"<!ELEMENT z EMPTY>\"> %pd;\n  <?tool data?><!-- end -->\n]>\n"
    b'<doc xmlns:p="urn:p" xmlns="http://example.org/d" a1="&ea;" xml:lang="en">'
    b"&eb;<a>x<![CDATA[<raw & ]]>&amp;</a>"
    b"<q:e xmlns:q='urn:q'><u xmlns=\"\"><e a='n2'/></u></q:e>"
    b"<d xmlns='urn:d'><p:f xml:space=\"preserve\" p:a='1'/></d></doc>\n<!-- tail -->"
)


def test_xml_full_internal_subset_entities_and_namespaces():
    assert XML.valid(XML_FULL_SUBSET)
    assert XML.class_of(XML_FULL_SUBSET) == "utf8/subset/depth4/ns"


def test_xml_more_features_and_labels():
    cases = {
        b"\xef\xbb\xbf<r/>": "utf8/none/depth1/plain",
        b"\xef\xbb\xbf<?xml version='1.0'?>\r\n<r>a\r\nb\rc</r>": "utf8/none/depth1/plain",
        b'<?xml version="1.0" encoding="ISO-8859-1"?><!DOCTYPE r [<!ENTITY ea "\xc3\xa9">]>'
        b'<r a="&ea;">&ea;\x80</r>': "latin1/subset/depth1/plain",
        b"<!DOCTYPE r []><r xml:lang='de-CH'><u xmlns=''/></r>": "utf8/subset/depth2/ns",
        b"<?xml version='1.0' encoding='US-ASCII'?><!DOCTYPE r [<!ENTITY eb \"<i>t</i>\">]>"
        b"<r>&eb;&#x1F600;&#38;</r>": "ascii/subset/depth1/plain",
        b"<r xml:space='preserve'><a><b><e/></b></a></r>": "utf8/none/depth4/plain",
    }
    for raw, label in cases.items():
        assert XML.valid(raw), raw
        assert XML.class_of(raw) == label, raw


XML_VALID = xml_document("utf8", "subset", 3, True)

XML_INVALID = {
    "empty": b"",
    "truncated": XML_VALID[:-3],
    "mismatched tags": b"<r><a></b></r>",
    "two roots": b"<r/><r/>",
    "trailing text": b"<r/>x",
    "unbound prefix": b"<r><p:e/></r>",
    "duplicate attribute": b'<r a="1" a="2"/>',
    "duplicate expanded attribute": b'<r xmlns:p="u"><q:e xmlns:q="u" p:a="1" q:a="2"/></r>',
    "control character reference": b"<r>&#31;</r>",
    "cdata end in text": b"<r>x]]>y</r>",
    "double hyphen in comment": b"<r><!-- a -- b --></r>",
    "reserved pi target": b"<r><?xml x?></r>",
    "undeclared entity": b"<!DOCTYPE r [<!ENTITY ea 'x'>]><r>&eb;</r>",
    "undeclared entity with an external subset": b'<!DOCTYPE r SYSTEM "r.dtd"><r>&ea;</r>',
    "external DTD subset": b'<!DOCTYPE r PUBLIC "-//A//DTD" "r.dtd"><r/>',
    "empty system identifier": b'<!DOCTYPE r SYSTEM ""><r/>',
    "reference to the external parsed entity": b'<!DOCTYPE r [<!ENTITY ex SYSTEM "x">]><r>&ex;</r>',
    "content model that is not deterministic": b"<!DOCTYPE r [<!ELEMENT a (b?,b)>]><r/>",
    "]]> in an entity's replacement text": b'<!DOCTYPE r [<!ENTITY ea "]]>">]><r>&ea;</r>',
    "root name beginning with xml": b"<XmLr/>",
    "entity declared only in a parameter entity": b"<!DOCTYPE r [<!ENTITY % pd \"<!ENTITY ez 'v'>\">"
                                                  b" %pd;]><r>&ez;</r>",
    "reference to the unparsed entity": b'<!DOCTYPE r [<!ENTITY un SYSTEM "u" NDATA n1>]><r>&un;</r>',
    "external entity in an attribute": b'<!DOCTYPE r [<!ENTITY ex SYSTEM "x">]><r a="&ex;"/>',
    "markup entity in an attribute": b'<!DOCTYPE r [<!ENTITY eb "<i>t</i>">]><r a="&eb;"/>',
    "unbalanced entity": b'<!DOCTYPE r [<!ENTITY eb "<i>t">]><r>&eb;</r>',
    "entity loop": b'<!DOCTYPE r [<!ENTITY ea "&ea;">]><r>&ea;</r>',
    "percent in an entity value": b'<!DOCTYPE r [<!ENTITY ea "%">]><r/>',
    "redeclared element type": b"<!DOCTYPE r [<!ELEMENT a ANY><!ELEMENT a EMPTY>]><r/>",
    "redeclared notation": b"<!DOCTYPE r [<!NOTATION n1 SYSTEM 'x'><!NOTATION n1 SYSTEM 'y'>]><r/>",
    "ID default that is no name": b"<!DOCTYPE r [<!ATTLIST a d1 ID '1x'>]><r/>",
    "two ID attributes": b"<!DOCTYPE r [<!ATTLIST a d1 ID #IMPLIED d2 ID #IMPLIED>]><r/>",
    "DOCTYPE names another element": b"<!DOCTYPE s><r/>",
    "depth 5": b"<r><a><b><list><e><g/></e></list></b></a></r>",
    "non-ASCII byte in a US-ASCII document": b"<?xml version='1.0' encoding='US-ASCII'?><r>\xc3\xa9</r>",
    "unsupported encoding": b'<?xml version="1.0" encoding="windows-1252"?><r/>',
    "byte order mark with ISO-8859-1": b'\xef\xbb\xbf<?xml version="1.0" encoding="ISO-8859-1"?><r/>',
    "version 1.1": b'<?xml version="1.1"?><r/>',
    "invalid UTF-8": b"<r>\xc3</r>",
    "UTF-16 depth 3": b"\xff\xfe" + "<r><k><e/></k></r>".encode("utf-16-le"),
    "UTF-16 with a DOCTYPE": b"\xff\xfe" + "<!DOCTYPE r><r/>".encode("utf-16-le"),
    "UTF-16 with a namespace": b"\xfe\xff" + '<r xmlns="urn:x"/>'.encode("utf-16-be"),
    "UTF-16 declared as UTF-8": b"\xff\xfe" + '<?xml version="1.0" encoding="UTF-8"?><r/>'.encode(
        "utf-16-le"),
    "UTF-16 without a byte order mark": "<r/>".encode("utf-16-le"),
}


@pytest.mark.parametrize("name", sorted(XML_INVALID))
def test_xml_corruptions_and_documents_outside_the_bounds_are_rejected(name):
    raw = XML_INVALID[name]
    assert not XML.valid(raw)
    assert XML.class_of(raw) is None


def test_xml_witnesses_are_in_the_specification_language():
    """Every class witness and the feature document parse with the specification and
    satisfy all its constraints, so every declared class is non-empty in the language; none of
    the rejected documents does."""
    from harness.baselines import parse_back

    witnesses = [xml_member(label) for label in XML.classes] + [XML_FULL_SUBSET]
    back = parse_back("xml_large", witnesses + list(XML_INVALID.values()))
    assert [raw for raw in witnesses if not back.member[raw]] == []
    assert [name for name, raw in XML_INVALID.items() if back.member[raw]] == []


def test_xml_labeller_tolerates_garbage():
    for raw in (b"<", b"<r", b"<r a='1", b"<r><!--", b"<r></r><", b"<!DOCTYPE r [", b"\xff\xfe<\x00"):
        assert XML.class_of(raw) is None


def test_xml_oracle_does_not_use_expat():
    """The oracle still works when pyexpat (the parser under test) cannot be imported."""
    code = (
        "import sys; sys.modules['pyexpat'] = None; sys.modules['xml.parsers.expat'] = None\n"
        "from harness.formats import xml_large\n"
        f"assert xml_large.valid({XML_FULL_SUBSET!r})\n"
        "assert not xml_large.valid(b'<r></s>')\n"
        "assert 'pyexpat' not in [m for m, v in sys.modules.items() if v is not None]\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True, cwd=formats.base.ROOT)


needs_xml_harness = pytest.mark.skipif(
    not XML.harness_path.exists(), reason="run scripts/build_parsers.sh to build xml_harness"
)


@needs_xml_harness
def test_expat_accepts_every_class_member_and_feature_document():
    examples = [xml_member(label) for label in XML.classes] + [XML_FULL_SUBSET]
    assert XML.decoded_count(examples) == len(examples)


# Well-formed for Expat but outside the language: Expat does not check what libxml2 or the
# language's bounds add (redeclarations, default value forms, references a named external
# subset may declare, the DOCTYPE name, depth, encodings and UTF-16 shape), nor the rules
# outside the document or of uncertain force that the language avoids (an external subset or
# entity, an empty system identifier, a content model that is not deterministic, a reserved
# name).
EXPAT_ACCEPTS = {
    "undeclared entity with an external subset", "entity declared only in a parameter entity",
    "redeclared element type", "redeclared notation", "ID default that is no name",
    "two ID attributes",
    "DOCTYPE names another element", "depth 5", "version 1.1", "UTF-16 depth 3",
    "UTF-16 with a DOCTYPE", "UTF-16 with a namespace", "UTF-16 without a byte order mark",
    "byte order mark with ISO-8859-1", "external DTD subset", "empty system identifier",
    "reference to the external parsed entity", "content model that is not deterministic",
    "root name beginning with xml",
}


@needs_xml_harness
@pytest.mark.parametrize("name", sorted(set(XML_INVALID) - EXPAT_ACCEPTS))
def test_expat_rejects_malformed(name):
    assert XML.decoded_count([XML_INVALID[name]]) == 0
