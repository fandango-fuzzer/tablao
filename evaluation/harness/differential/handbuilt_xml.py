"""Hand-built XML documents for checking the adapters of XML.

Every document here is written byte by byte from the format's bounded language (specs/xml.fan,
with its oracle in harness/formats/xml.py) and the format's specification (XML 1.0 and
Namespaces in XML 1.0); no generator is involved. `xml_samples()` maps a descriptive file name
to its bytes. Most files are inside the bounded language (one per class and per feature:
references, whitespace, encodings, namespaces); the others, named `outside-...`, use a feature
next to it (mixed content, a DOCTYPE, UTF-16) to show how the adapters behave there.
"""
from __future__ import annotations

_EMOJI = "\U0001f600"


def xml_samples() -> dict[str, bytes]:
    samples: dict[str, bytes] = {}

    def add(name: str, document: str | bytes) -> None:
        samples[f"{name}.xml"] = document.encode() if isinstance(document, str) else document

    # attr: the root has attributes and no content.
    add("attr-double", '<r a="1"/>')
    add("attr-single", "<r a='1'/>")
    add("attr-three", '<doc a="x" b=\'y\' c="z"></doc>')
    add("attr-whitespace", '<r a="1\t2\n3\r4\r\n5  6"/>')
    add("attr-references", '<r a="&lt;&gt;&amp;&apos;&quot;" b="&#100;&#999;&#x41;&#x7F;"'
                           ' c="&#x100;&#xFFF;&#9;&#10;&#13;"/>')
    add("attr-quotes-inside", "<r a='say \"hi\"' b=\"it's\"/>")
    add("attr-utf8", f'<r a="é߿䀀俿{_EMOJI}"/>')
    add("attr-empty", '<r a=""/>')
    add("attr-space-around-equals", '<r a = "1"  b\t=\n"2" />')
    # text: character data and references only.
    add("text-plain", "<r>hello world</r>")
    add("text-references", "<r>&lt;&gt;&amp;&apos;&quot;&#100;&#999;&#x20;&#x7F;&#x100;&#xFFF;</r>")
    add("text-whitespace-only", "<r> \t\n </r>")
    add("text-crlf", "<r>a\r\nb\rc\nd\r\n</r>")
    add("text-cr-before-reference", "<r>a\r&#10;b&#13;\nc</r>")
    add("text-cr-before-entity", "<r>a\r&lt;b\r&#100;c\r\r\nd</r>")
    add("text-cr-at-end", "<r>a\r</r>")
    add("cdata-crlf", "<r><![CDATA[a\r\nb\rc\r]]></r>")
    add("attr-cr-before-reference", '<r a="x\r&lt;y\r&#100;z"/>')
    add("text-utf8", f"<r>\u0080߿䀀俿{_EMOJI}\U0001f67f</r>")
    add("text-gt-and-bracket", "<r>a > b ]] c</r>")
    add("text-empty-root", "<r></r>")
    add("text-empty-element", "<r/>")
    # child: nested elements, no attributes.
    add("child-one", "<r><a/></r>")
    add("child-nested", "<r><a><b>leaf</b></a><c/></r>")
    add("child-depth-three", "<r>\n  <a>\n    <b>x</b>\n    <b>y</b>\n  </a>\n  <a/>\n</r>\n")
    add("child-four", "<r><a/><b></b><c>t</c><d/></r>")
    add("child-end-tag-space", "<r><a></a ></r >")
    # cdata, comment, pi: the root holds only these.
    add("cdata-one", "<r><![CDATA[x < y & z]]></r>")
    add("cdata-two", "<r><![CDATA[a]]><![CDATA[]]><![CDATA[b]]]]></r>")
    add("cdata-whitespace", "<r><![CDATA[ \t\r\n ]]></r>")
    add("cdata-markup", "<r><![CDATA[<a href='x'>&amp;</a>]]></r>")
    add("comment-one", "<r><!-- a comment --></r>")
    add("comment-empty", "<r><!----></r>")
    add("comment-several", "<r><!--a--><!-- b - c --><!--\r\nd\r\n--></r>")
    add("comment-utf8", f"<r><!--é{_EMOJI}--></r>")
    add("pi-one", "<r><?target data?></r>")
    add("pi-no-data", "<r><?target?></r>")
    add("pi-spaces", "<r><?t   spaced  data ?></r>")
    add("pi-several", "<r><?a 1?><?b?><?c-d e f?></r>")
    add("pi-crlf", "<r><?t line\r\nend?></r>")
    add("pi-xml-in-name", "<r><?txml a?><?t-xml b?></r>")
    # ns: namespace declarations on the root, prefixed children.
    add("ns-prefix", '<r xmlns:p="urn:p"><p:e/></r>')
    add("ns-default-and-prefix", '<r xmlns="urn:d" xmlns:p="urn:p"><e/><p:e/></r>')
    add("ns-local-declaration", '<r xmlns:p="urn:p"><q:e xmlns:q="urn:q"/><p:e/></r>')
    add("ns-undeclare-default", '<r xmlns="urn:d" xmlns:p="urn:p"><e xmlns=""/><p:e/></r>')
    add("ns-empty-default-on-child", '<r xmlns:p="urn:p"><e xmlns=""/></r>')
    add("ns-prefixed-attributes", '<r xmlns:p="urn:p"><p:e p:a="1" b="2"/></r>')
    add("ns-same-uri-two-prefixes", '<r xmlns:p="urn:x" xmlns:q="urn:x"><p:e/><q:e/></r>')
    add("ns-redeclare", '<r xmlns:p="urn:1"><p:e xmlns:p="urn:2"><p:f/></p:e><p:g/></r>')
    add("ns-xml-prefix", '<r xmlns:p="urn:p"><p:e xml:lang="en" xml:space="preserve"/></r>')
    add("ns-whitespace", '<r xmlns:p="urn:p">\n  <p:e/>\n  <p:f>t</p:f>\n</r>')
    add("ns-default-only-children", '<r xmlns="urn:d"><a><b/></a></r>')
    # Prolog and epilog: BOM, declaration, Misc.
    add("prolog-declaration", '<?xml version="1.0"?><r/>')
    add("prolog-declaration-encoding", '<?xml version="1.0" encoding="UTF-8"?>\n<r/>')
    add("prolog-declaration-encoding-lower", "<?xml version='1.0' encoding='utf-8'?><r/>")
    add("prolog-declaration-standalone", '<?xml version="1.0" standalone="yes"?><r/>')
    add("prolog-declaration-all", '<?xml version="1.0" encoding="UTF-8" standalone="no" ?><r/>')
    add("prolog-declaration-newline", '<?xml\nversion="1.0"\n?><r/>')
    add("prolog-declaration-tab", '<?xml\tversion="1.0"\tencoding="UTF-8"?><r/>')
    add("prolog-bom", b"\xef\xbb\xbf<r>bom</r>")
    add("prolog-bom-declaration", b'\xef\xbb\xbf<?xml version="1.0" encoding="UTF-8"?><r/>')
    add("prolog-misc", "<!--before--><?p1 x?>\n \t<r/>\n<!--after--><?p2?>\n")
    add("prolog-misc-three", "<!--1--><!--2--><?p3?>\r\n<r>t</r> <!--4--> <?p5 q?>  \n")
    add("prolog-declaration-misc", '<?xml version="1.0"?>\n<!--c-->\n<r/>\n')
    # ISO-8859-1: names ASCII, other bytes in 0x80-0xFF read as Latin-1 characters.
    latin = b'<?xml version="1.0" encoding="ISO-8859-1"?>\n'
    add("latin1-text", latin + b"<r>caf\xe9 \xa0\xff</r>")
    add("latin1-attribute", latin + b'<r a="\xc3\xa9\xe9"/>')
    add("latin1-utf8-bytes", latin + "<r>é䀀</r>".encode())
    add("latin1-comment-pi", latin + b"<r><!--\xe9--><?t \xe9?></r>")
    add("latin1-lower", b"<?xml version='1.0' encoding='iso-8859-1'?><r>\xe9</r>")
    # Next to the subset.
    add("outside-mixed-content", '<r a="1">text<e/>more<![CDATA[c]]><!--m--><?p?></r>')
    add("outside-deep", "<a><b><c><d><e>deep</e></d></c></b></a>")
    add("outside-doctype", "<!DOCTYPE r><r/>")
    add("outside-doctype-entity", '<!DOCTYPE r [<!ENTITY e "expanded">]><r>&e;</r>')
    add("outside-doctype-default-attribute",
        '<!DOCTYPE r [<!ATTLIST r a CDATA "dflt">]><r/>')
    add("outside-doctype-id-attribute",
        '<!DOCTYPE r [<!ATTLIST r a ID #IMPLIED>]><r a="  x  "/>')
    add("outside-undeclared-prefix", "<p:r/>")
    add("outside-two-roots", "<r/><s/>")
    add("outside-text-after-root", "<r/>text")
    add("outside-duplicate-attribute", '<r a="1" a="2"/>')
    add("outside-duplicate-expanded-attribute",
        '<r xmlns:p="urn:x" xmlns:q="urn:x" p:a="1" q:a="2"/>')
    add("outside-utf16-bom", "﻿<r>utf-16</r>".encode("utf-16-le"))
    add("outside-xml11", '<?xml version="1.1"?><r/>')
    add("outside-colon-name", "<a:b:c/>")
    add("outside-pi-target-xml", "<r><?xml version='1.0'?></r>")
    add("outside-comment-double-hyphen", "<r><!-- a -- b --></r>")
    add("outside-unknown-entity", "<r>&nbsp;</r>")
    add("outside-lt-in-attribute", '<r a="<"/>')
    add("outside-char-ref-zero", "<r>&#0;</r>")
    add("outside-mismatched-tag", "<r><a></b></r>")
    return samples
