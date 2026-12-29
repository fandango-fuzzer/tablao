# XML 1.0 + Namespaces: a bounded well-formed subset (parser Expat 2.6.4).
#
# Classes: the content class of the root element. Exactly one root part is non-empty
# (for ns: the root's namespace declarations and the namespace-qualified children):
#   attr     root attributes, empty content           <r a="v"></r>
#   text     character data and references only       <r>t &amp; &#233;</r>
#   child    child elements (no attributes)           <r><a><e/></a></r>
#   cdata    CDATA sections only                      <r><![CDATA[..]]></r>
#   comment  comments only                            <r><!--..--></r>
#   pi       processing instructions only             <r><?t d?></r>
#   ns       xmlns:p (+ optional default xmlns) on the root; children using p:/q: prefixes,
#            prefixed attributes, local xmlns:q and xmlns=""
#
# Bounds of the subset:
#   - No DOCTYPE, no DTD, no general or external entities; only the five predefined entity
#     references and character references with fixed-width digits (decimal 100-999, hex
#     0x20-0x7F and 0x100-0xFFF), which are always legal XML characters.
#   - Element nesting depth <= 3 (root > child > leaf; leaves hold at most text), at most 4
#     children per root and 3 leaves per child. Child element names are a fixed set whose start
#     and end tags are written in one production, so they always match. The root name is
#     generated (ASCII Name, 1-6 chars, never starting with 'xml' in any case, which XML 1.0
#     2.3 reserves) and its end tag is a def-use constraint.
#   - Root attributes come from three slots whose names start with distinct letters (a/b/c), so
#     attribute names are unique by construction; at most one prefixed attribute per element.
#   - Text excludes '<', bare '&' and ']]>' (']' only before a non-']' char). CDATA excludes '>'
#     (so ']]>' can only be the terminator), comments never contain '--' or end in '-', PI data
#     excludes '?', PI targets never start with x/X (so never the reserved 'xml').
#   - Non-ASCII text is UTF-8 (U+0080-U+07FF, U+4000-U+4FFF, U+1F600-U+1F67F). Optional UTF-8 BOM,
#     optional XML declaration (version 1.0; encoding UTF-8 or ISO-8859-1; standalone). An
#     ISO-8859-1 document never has a BOM; reinterpreting its UTF-8 bytes as Latin-1 still yields
#     legal XML 1.0 characters. Names stay ASCII so both encodings agree on them.
#   - Every repetition is explicitly bounded; at most three comments/PIs/whitespace runs before
#     and after the root.
#
# Optional whitespace is written as explicit alternatives (`b'>' | <s> b'>'`) rather than a
# shared nullable <ws> symbol: Fandango's Earley parser loses parses in which one nullable
# nonterminal is needed by two items at the same input position (e.g. a repeated
# `<ws> <x> <ws>` item cannot parse back "<x/><x/>"). The only nullable symbols left are the
# class parts below and bounded repetitions, each used in one context.

<start>    ::= <prolog> <root> <epilog>

<prolog>   ::= <decl> <misc>{0,3}
<epilog>   ::= <misc>{0,3}
<decl>     ::= <bom> <xmldecl8> | <xmldecl1>
<bom>      ::= b'' | b'\xef\xbb\xbf'
<xmldecl8> ::= b'' | b'<?xml' <version> <enc8> <sddecl> <declend>
<xmldecl1> ::= b'<?xml' <version> <s> b'encoding' <eq> <qlatin1> <sddecl> <declend>
<version>  ::= <s> b'version' <eq> <q10>
<q10>      ::= b'"1.0"' | b'\x271.0\x27'
<enc8>     ::= b'' | <s> b'encoding' <eq> <qutf8>
<qutf8>    ::= b'"UTF-8"' | b'"utf-8"' | b'\x27UTF-8\x27'
<qlatin1>  ::= b'"ISO-8859-1"' | b'\x27iso-8859-1\x27'
<sddecl>   ::= b'' | <s> b'standalone' <eq> <qsd>
<qsd>      ::= b'"yes"' | b'"no"' | b'\x27yes\x27'
<declend>  ::= b'?>' | <s> b'?>'
<misc>     ::= <comment> | <pi> | <s>

# The root's content class: attributes only, text, child elements, CDATA, comments, PIs, or
# namespace declarations with namespace-qualified children.
<root>     ::= b'<' <rname> <attrs> <stagend> b'</' <ename> <etagend> \
             | b'<' <rname> <stagend> <text> b'</' <ename> <etagend> \
             | b'<' <rname> <stagend> <kids> b'</' <ename> <etagend> \
             | b'<' <rname> <stagend> <cdatas> b'</' <ename> <etagend> \
             | b'<' <rname> <stagend> <comments> b'</' <ename> <etagend> \
             | b'<' <rname> <stagend> <pis> b'</' <ename> <etagend> \
             | b'<' <rname> <nsdecl> <stagend> <nskids> b'</' <ename> <etagend>
<rname>    ::= <nmstart> <nmchar>{0,5}
<ename>    ::= <nmstart> <nmchar>{0,5}
<stagend>  ::= b'>' | <s> b'>'
<etagend>  ::= b'>' | <s> b'>'
<nmstart>  ::= rb'[A-Za-z_]'
<nmchar>   ::= rb'[A-Za-z0-9._\-]'

# attr class
<attrs>    ::= <att_a> <att_b> <att_c>
<att_a>    ::= b'' | <s> b'a' <nmchar>{0,3} <eq> <attval>
<att_b>    ::= b'' | <s> b'b' <nmchar>{0,3} <eq> <attval>
<att_c>    ::= b'' | <s> b'c' <nmchar>{0,3} <eq> <attval>
<attval>   ::= b'"' <avd>{0,8} b'"' | b'\x27' <avs>{0,8} b'\x27'
<avd>      ::= <avchar> | b'\x27' | <wsc> | <u8> | <ref>
<avs>      ::= <avchar> | b'"' | <wsc> | <u8> | <ref>
<avchar>   ::= rb'[\x20\x21\x23-\x25\x28-\x3b\x3d-\x7e]'
<eq>       ::= b'=' | <s> b'=' | b'=' <s> | <s> b'=' <s>

# text class
<text>     ::= <tchunk>{1,16}
<tchunk>   ::= <tchar> | <wsc> | <u8> | <ref> | b']' <tchar>
<tchar>    ::= rb'[\x20-\x25\x27-\x3b\x3d-\x5c\x5e-\x7e]'
<ref>      ::= <entref> | <charref>
<entref>   ::= b'&amp;' | b'&lt;' | b'&gt;' | b'&quot;' | b'&apos;'
<charref>  ::= b'&#' rb'[1-9][0-9][0-9]' b';' | b'&#x' rb'[1-9a-fA-F][0-9a-fA-F][0-9a-fA-F]' b';' | b'&#x' rb'[2-7][0-9a-fA-F]' b';'

# child class
<kids>     ::= <kidi>{1,4} | <kidi>{1,4} <s>
<kidi>     ::= <kid> | <s> <kid>
<kid>      ::= <leaf> | b'<a>' <inner> b'</a>' | b'<b>' <inner> b'</b>' | b'<list>' <inner> b'</list>'
<inner>    ::= b'' | <ktext> | <leafi>{1,3} | <leafi>{1,3} <s>
<leafi>    ::= <leaf> | <s> <leaf>
<leaf>     ::= b'<e/>' | b'<f />' | b'<g></g>' | b'<h>' <ktext> b'</h>' | b'<i-1.x_ >' <ktext> b'</i-1.x_>'
<ktext>    ::= <tchunk>{1,6}

# cdata class
<cdatas>   ::= <cdsect>{1,3}
<cdsect>   ::= b'<![CDATA[' <cdc>{0,10} b']]>'
<cdc>      ::= rb'[\x20-\x3d\x3f-\x7e]' | <wsc> | <u8>

# comment class
<comments> ::= <comment>{1,3}
<comment>  ::= b'<!--' <cmc>{0,10} b'-->'
<cmc>      ::= <cmchar> | b'-' <cmchar>
<cmchar>   ::= rb'[\x20-\x2c\x2e-\x7e]' | <wsc> | <u8>

# pi class
<pis>      ::= <pi>{1,3}
<pi>       ::= b'<?' <pitarget> <pidata> b'?>'
<pitarget> ::= rb'[A-WYZa-wyz_]' <nmchar>{0,4}
<pidata>   ::= b'' | <s> | <s> <pic>{1,10}
<pic>      ::= rb'[\x20-\x3e\x40-\x7e]' | <wsc> | <u8>

# ns class
<nsdecl>   ::= <s> b'xmlns:p' <eq> <uri> | <s> b'xmlns:p' <eq> <uri> <s> b'xmlns' <eq> <uri>
<uri>      ::= b'"' <uribody> b'"' | b'\x27' <uribody> b'\x27'
<uribody>  ::= b'urn:' <uc>{1,8} | b'http://example.org/' <uc>{0,8}
<uc>       ::= rb'[A-Za-z0-9._~:/\-]'
<nskids>   ::= <nskidi>{1,4} | <nskidi>{1,4} <s>
<nskidi>   ::= <nskid> | <s> <nskid>
<nskid>    ::= b'<p:e/>' | b'<p:e>' <ktext> b'</p:e>' | b'<p:list>' <nsleaf> b'</p:list>' | b'<p:list>' <s> <nsleaf> <s> b'</p:list>' | <nsleaf> | b'<q:e' <s> b'xmlns:q' <eq> <uri> b'>' <ktext> b'</q:e>'
<nsleaf>   ::= b'<e' <s> b'p:a' <eq> <attval> <emptyend> | b'<p:e' <s> b'p:a' <eq> <attval> <emptyend> | b'<q:e' <s> b'xmlns:q' <eq> <uri> <emptyend> | b'<e' <s> b'xmlns' <eq> b'""' <emptyend> | b'<f/>'
<emptyend> ::= b'/>' | <s> b'/>'

# shared lexical pieces
<wsc>      ::= b' ' | b'\t' | b'\n' | b'\r\n' | b'\r'
<s>        ::= <wsc>{1,3}
<u8>       ::= rb'[\xc2-\xdf][\x80-\xbf]' | b'\xe4' rb'[\x80-\xbf][\x80-\xbf]' | b'\xf0\x9f' rb'[\x98\x99][\x80-\xbf]'

where bytes(<rname>) == bytes(<ename>)

# Names beginning with 'xml' (in any case) are reserved (XML 1.0 2.3).
where not bytes(<rname>).lower().startswith(b'xml')

# An attribute-only root has at least one attribute.
where len(bytes(<attrs>)) > 0
