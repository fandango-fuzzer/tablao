"""The language of each large data specification holds that of its small one.

For cbor, json and xml, hand-built members of the small specification's language at its bounds
(counts, lengths, white space, header and key forms) parse with the small specification, parse
with the large one under all its constraints, and the large plug-in's oracle accepts them and its
labeller names a declared class.
"""

import pytest

from harness import formats
from harness.baselines import parse_back


def cbor_array(items: bytes) -> bytes:
    return b"\x9a" + len(items).to_bytes(4, "big") + items


CRLF3 = b"\r\n\r\n\r\n"  # the longest white space run of specs/xml.fan


SMALL_MEMBERS = {
    "cbor": [
        cbor_array(b""),
        cbor_array(bytes([0, 1, 2, 23])),
        cbor_array(bytes(range(5))),
        cbor_array(bytes(i % 24 for i in range(200))),
    ],
    "json": [
        b' \t{"a\\u00e9b\\ud83d\\ude00c" \n:\r [ 123456.1234e+123 , "x" ] ,'
        b'"b":{"c":null,"d":false,"e":"\\n\\t\\"\\\\\\/\\b"},"c":-0,"d":[]}\n\r',
        b'[-999999.9999E-999,[1,2,3],{"":"","a":0},"\\uD83D\\uDE00\\uffff"]',
        b'"\\u0041bcdef"',
    ],
    "xml": [
        b"<r>a\r\nb&amp;c&#x41;\r\r\n\td]e&lt;f\xc3\xa9\xf0\x9f\x98\x80g</r>",
        b'<r a="\r\n\r\nabcd&amp;\'" b=\'"&#x7E;\'></r>',
        b"<?xml version='1.0' encoding='iso-8859-1'?>\r\n\r\n\n<!--c-->\n \t<r><!-- x --></r>\n\t  ",
        b"<r>\n <a>\n<e/>\n<f />\n<g></g>\n</a>\n<b><h>x</h></b>"
        b"\n<list><i-1.x_ >y</i-1.x_></list>\t<e/>\n</r>",
        b'<r\txmlns:p="urn:x" xmlns=\'http://example.org/\'>\n<p:e/>\n<p:list> <e xmlns=""/> </p:list>'
        b'<q:e xmlns:q="urn:q"/><p:e p:a="v"/></r>',
        b"\xef\xbb\xbf<?xml version='1.0' standalone='yes' ?><r><?pi   x?><?t?></r>",
        b"<r><![CDATA[a]]]]><![CDATA[\r\n]]></r>",
        # White space runs of three CR LF pairs, attribute values and text runs at their longest,
        # and the elements that xml_large.fan has for xml.fan (f, h, i-1.x_ with text, p:list,
        # empty p:e and q:e, e undeclaring the default namespace).
        CRLF3 * 3 + b'<r a="' + b"\r\n" * 8 + b'"' + CRLF3 + b"></r>" + CRLF3 * 3,
        b"<r>" + CRLF3 + b"<a>" + CRLF3 + b"<e/>" + CRLF3 + b"<h>" + b"&amp;" * 6 + b"</h>" + CRLF3
        + b"<g></g>" + CRLF3 + b"</a>" + CRLF3 + b"<f />" + CRLF3 + b"<i-1.x_ >x</i-1.x_>" + CRLF3
        + b"<list></list>" + CRLF3 + b"</r>",
        b'<r xmlns:p="urn:p">' + CRLF3 + b"<p:list>" + CRLF3 + b'<p:e p:a="' + b"&#x41;" * 8
        + b'"/>' + CRLF3 + b"</p:list>" + CRLF3 + b'<q:e xmlns:q="urn:q"/>' + CRLF3
        + b'<e xmlns=""/>' + CRLF3 + b"<p:e>" + b"\r\n" * 6 + b"</p:e>" + CRLF3 + b"</r>",
    ],
}


@pytest.mark.parametrize("small", sorted(SMALL_MEMBERS))
def test_small_members_are_in_the_large_language(small):
    raws = SMALL_MEMBERS[small]
    large = formats.load(f"{small}_large")
    assert [raw for raw in raws if not formats.load(small).valid(raw)] == []
    assert [raw for raw, member in parse_back(small, raws).member.items() if not member] == []
    assert [raw for raw, member in parse_back(f"{small}_large", raws).member.items()
            if not member] == []
    assert [raw for raw in raws if not large.valid(raw)] == []
    assert [raw for raw in raws if large.class_of(raw) not in large.classes] == []


def test_long_arrays_are_bounded():
    """The long arrays of cbor_large hold small unsigned integers only, at level 1 only, and at
    most 200."""
    cbor = formats.load("cbor_large")
    assert cbor.class_of(cbor_array(bytes(5))) == "array/1/definite"
    outside = {
        "cbor_large": [cbor_array(bytes(201)), cbor_array(b"\x01\x02\x03\x04\x20"),
                       b"\x81" + cbor_array(bytes(5)), b"\x98\x05" + bytes(5)],
    }
    for name, raws in outside.items():
        spec = formats.load(name)
        assert [raw.hex() for raw in raws if spec.valid(raw)] == []
        assert [raw.hex() for raw, member in parse_back(name, raws).member.items() if member] == []
