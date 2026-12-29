# XML 1.0 + Namespaces, a large bounded subset (parser Expat 2.6.4).
#
# The language covers what Expat parses and libxml2 checks as well-formed without loading
# anything from outside the document:
#   - the XML declaration (version 1.0; encoding UTF-8, ISO-8859-1 or US-ASCII; standalone yes
#     or no; either quote style), an optional UTF-8 byte order mark, and comments, processing
#     instructions and white space before and after the root;
#   - a document type declaration without an external subset (which would lie outside the
#     document) and with an optional internal subset holding element type declarations (EMPTY,
#     ANY, mixed content and nested choice/sequence models with ?, * and +, every model
#     deterministic as XML 1.0 3.2.1 requires), attribute-list declarations (CDATA, ID,
#     IDREF(S), ENTITY, ENTITIES, NMTOKEN(S), NOTATION and enumerated types with #REQUIRED,
#     #IMPLIED, #FIXED and plain defaults), notation declarations (SYSTEM, PUBLIC), internal
#     general entities, an external parsed and an unparsed entity, one internal parameter
#     entity holding a markup declaration and its reference, comments and processing
#     instructions;
#   - elements nested to depth 4 with attributes in either quote style, character data with
#     line ends (LF, CR LF, CR), UTF-8 characters of 2 to 4 bytes, the five predefined entity
#     references, decimal and hexadecimal character references (supplementary planes included),
#     references to the declared entities, CDATA sections, comments and processing
#     instructions;
#   - namespaces: a prefix p and a default namespace declared on the root, elements and
#     attributes in p, a prefix q declared where it is used, a default namespace declared
#     inside the tree and undeclared again (xmlns=""), and the reserved xml:lang and xml:space
#     attributes;
#   - a small UTF-16 document in either byte order (byte order mark, optional declaration,
#     root element with attributes, text with characters outside ASCII and a surrogate pair,
#     character references, comments and child elements).
#
# The language holds that of specs/xml.fan: every document of that specification is an 8-bit
# document here (its elements are among the ones below, and its bounds within these).
#
# Bounds:
#   - The root name is a generated ASCII name of 1 to 6 characters that never starts with
#     'xml' in any case (XML 1.0 2.3 reserves such names); its end tag and the DOCTYPE name are
#     def-use constraints. Elements below the root have fixed names whose start
#     and end tags are written in one production, so they always match.
#   - At most 4 elements, CDATA sections, comments or processing instructions in the root's
#     content and 3 in every other element's, each after an optional text run, and an optional
#     text run after the last. A text run has 1 to 16 items in the root and 1 to 6 below it, an
#     attribute value up to 8, a CDATA section, a comment and PI data up to 10; an item is a
#     character, a UTF-8 character, a reference or a line end (a CR LF pair is one item). White
#     space runs have 1 to 6 characters.
#   - Attribute names are unique by construction: an element has at most one attribute from
#     each of the slots a, b and c (the name starts with the slot letter), one xml:lang or
#     xml:space attribute and at most one attribute in p. Declarations in the internal subset
#     come in a fixed order, one per name (libxml2 rejects a redeclared element type or
#     notation; a redeclared entity would be ignored), and attribute-list declarations name
#     their attributes d1, d2 and d3, of which only d1 may have type ID (libxml2 rejects an
#     element type with two ID attributes). A default value has the lexical form its type
#     requires (a name, names, a name token or name tokens), which libxml2 checks.
#   - Entity references: ea holds text only (no '<', so it may be referenced in attribute
#     values); eb holds markup (an element, an empty element, ea) and is referenced only in
#     content; ex is an external parsed entity and un an unparsed entity, and neither is ever
#     referenced (ex's text lies outside the document). Every reference names an entity that
#     the internal subset declares. Replacement texts never contain '%' or ']]>' (their
#     characters leave out '>', which only ends eb's tags), and their character references
#     never denote '<', '&' or '>'. A system identifier is never empty (an empty one names the
#     document itself).
#   - Every prefixed name (p:...) is bound by an xmlns:p declaration on the root. q is declared
#     on the element that uses it. Prefixed attributes never collide after expansion (an
#     element carries at most one).
#   - A document that declares US-ASCII contains no byte above 0x7F. ISO-8859-1 documents use
#     the same bytes as UTF-8 ones: read as Latin-1 they are still legal XML characters, and
#     names stay ASCII so both readings agree on them. A document with a byte order mark
#     declares UTF-8 or no encoding.
#   - Text excludes '<', a bare '&' and ']]>' (']' is always followed by another character).
#     CDATA excludes '>', comments never contain '--' or end in '-', PI data excludes '?', and
#     PI targets never start with x or X.
#   - A UTF-16 document has a root element named r, at most one attribute and 4 content items
#     (depth 2 at most), no DOCTYPE and no namespace declaration.
#
# Optional white space is written as explicit alternatives over a non-nullable <s>, or as a
# slot that is empty or ends in one: Fandango's Earley parser loses parses in which one
# nullable nonterminal is needed by two items at the same input position
# (specs/xml.fan). A white space run <s> is one regex terminal of 1 to 6 characters, and a
# line end <wsc> one of a CR LF pair or one white space character; the parser matches both
# greedily. The parser keeps every derivation of an input, so the grammar gives a document one
# derivation where it can: text runs never adjoin, a space is a <wsc> and no character of
# text, attribute values, CDATA, comments or PI data, and a reference to an undeclared entity
# is no &amp; (<tref>). With <s> ::= <wsc>{1,3} an output of 300 bytes with many CR LF runs took
# more than 20 s and gigabytes to parse back; with a reference to ea or eb that may also be
# &amp;, outputs with 15 such references took more than 20 s each.

<start>     ::= <doc8> | <doc16le> | <doc16be>

# ---------------------------------------------------------------- 8-bit documents
<doc8>      ::= <prolog> <root> <epilog>
<prolog>    ::= <decl> <misc>{0,3} <dtdpart>
<epilog>    ::= <misc>{0,3}
<misc>      ::= <comment> | <pi> | <s>

<decl>      ::= b'' | <bom> | <xmldecl8> | <bom> <xmldecl8> | <xmldecl1>
<bom>       ::= b'\xef\xbb\xbf'
<xmldecl8>  ::= b'<?xml' <version> <enc8>? <sddecl>? <declend>
<xmldecl1>  ::= b'<?xml' <version> <s> b'encoding' <eq> <qother> <sddecl>? <declend>
<version>   ::= <s> b'version' <eq> <q10>
<q10>       ::= b'"1.0"' | b'\x271.0\x27'
<enc8>      ::= <s> b'encoding' <eq> <qutf8>
<qutf8>     ::= b'"UTF-8"' | b'"utf-8"' | b'\x27UTF-8\x27'
<qother>    ::= b'"ISO-8859-1"' | b'\x27iso-8859-1\x27' | b'"US-ASCII"' | b'\x27us-ascii\x27'
<sddecl>    ::= <s> b'standalone' <eq> <qsd>
<qsd>       ::= b'"yes"' | b'"no"' | b'\x27yes\x27' | b'\x27no\x27'
<declend>   ::= b'?>' | <s> b'?>'

# ---------------------------------------------------------------- document type declaration
<dtdpart>   ::= b'' | <doctype> <misc>{0,2}
<doctype>   ::= b'<!DOCTYPE' <s> <dname> <mdend> \
              | b'<!DOCTYPE' <s> <dname> b'[' <intsub> b']' <mdend> \
              | b'<!DOCTYPE' <s> <dname> <s> b'[' <intsub> b']' <mdend>
<dname>     ::= <dnstart> <dnchar>{0,5}
<dnstart>   ::= rb'[A-Za-z_]'
<dnchar>    ::= rb'[A-Za-z0-9._\-]'
<extid1>    ::= b'SYSTEM' <s> <sysid> | b'PUBLIC' <s> <pubid> <s> <sysid>
<sysid>     ::= b'"' <sysc>{1,8} b'"' | b'\x27' <sysc>{1,8} b'\x27'
<sysc>      ::= rb'[A-Za-z0-9._/:\-]'
<pubid>     ::= b'"' <pubc>{0,10} b'"' | b'\x27' <pubc>{0,10} b'\x27'
<pubc>      ::= rb'[A-Za-z0-9 ()+,./:=?;!*#@$_%\-]'
<mdend>     ::= b'>' | <s> b'>'

# The internal subset: one slot per declaration, in a fixed order, each empty or a declaration
# followed by optional white space.
<intsub>    ::= <isp> <el_a> <el_b> <el_e> <en_a> <en_b> <en_x> <en_u> <al_a> <al_e> <no_1> <no_2> <pe> <dmisc>
<isp>       ::= b'' | <s>
<dmisc>     ::= <ditem>{0,2}
<ditem>     ::= <comment> <isp> | <pi> <isp>

<el_a>      ::= b'' | b'<!ELEMENT' <s> b'a' <s> <cspec> <mdend> <isp>
<el_b>      ::= b'' | b'<!ELEMENT' <s> b'b' <s> <cspec> <mdend> <isp>
<el_e>      ::= b'' | b'<!ELEMENT' <s> b'e' <s> b'EMPTY' <mdend> <isp>
<cspec>     ::= b'EMPTY' | b'ANY' | <mixed> | <cgroup> <cq>
<mixed>     ::= b'(#PCDATA)' | b'(#PCDATA)*' | b'(' <isp> b'#PCDATA' <mixnames> <isp> b')*'
<mixnames>  ::= <isp> b'|' <isp> <cname> | <isp> b'|' <isp> b'a' <isp> b'|' <isp> b'list' | <isp> b'|' <isp> b'e' <isp> b'|' <isp> b'b' <isp> b'|' <isp> b'g'
<cgroup>    ::= b'(' <isp> <cp> <isp> b')' \
              | b'(' <isp> <cp> (<isp> b'|' <isp> <cp>){1,2} <isp> b')' \
              | b'(' <isp> <cp> (<isp> b',' <isp> <cp>){1,2} <isp> b')'
<cp>        ::= <cname> <cq> | <cgroup1> <cq>
<cgroup1>   ::= b'(' <cname> <cq> (b'|' <cname> <cq>){1,2} b')' | b'(' <cname> <cq> (b',' <cname> <cq>){1,2} b')'
<cname>     ::= b'a' | b'b' | b'e' | b'list' | b'g' | b'p:e'
<cq>        ::= b'' | b'?' | b'*' | b'+'

<en_a>      ::= b'' | b'<!ENTITY' <s> b'ea' <s> <tval> <mdend> <isp>
<en_b>      ::= b'' | b'<!ENTITY' <s> b'eb' <s> <mval> <mdend> <isp>
<en_x>      ::= b'' | b'<!ENTITY' <s> b'ex' <s> <extid1> <mdend> <isp>
<en_u>      ::= b'' | b'<!ENTITY' <s> b'un' <s> <extid1> <s> b'NDATA' <s> <notname> <mdend> <isp>
<notname>   ::= b'n1' | b'n2'
# ea's replacement text: characters and references that never form markup ('>' left out, so
# that no replacement text holds ']]>', which is not character data).
<tval>      ::= b'"' <tvd>{0,6} b'"' | b'\x27' <tvs>{0,6} b'\x27'
<tvd>       ::= <evchar> | b'\x27' | <wsc> | <u8> | <entref> | <echarref>
<tvs>       ::= <evchar> | b'"' | <wsc> | <u8> | <entref> | <echarref>
<evchar>    ::= rb'[\x20\x21\x23\x24\x28-\x3b\x3d\x3f-\x7e]'
<echarref>  ::= b'&#' rb'[1-9][0-9][0-9]' b';' | b'&#x' rb'[1-9a-fA-F][0-9a-fA-F][0-9a-fA-F]' b';'
# eb's replacement text: content with an element, an empty element and a reference to ea.
<mval>      ::= b'"' <mvi>{0,4} b'"'
<mvi>       ::= <evchar> | b'\x27' | <entref> | <echarref> | <vref> | b'<i>' <evchar>{0,3} b'</i>' | b'<e/>'

<al_a>      ::= b'' | b'<!ATTLIST' <s> b'a' <ad1> <mdend> <isp> | b'<!ATTLIST' <s> b'a' <ad1> <ad2> <mdend> <isp> | b'<!ATTLIST' <s> b'a' <ad1> <ad2> <ad3> <mdend> <isp>
<al_e>      ::= b'' | b'<!ATTLIST' <s> b'e' <ad1> <mdend> <isp> | b'<!ATTLIST' <s> b'e' <ad1> <ad2> <mdend> <isp>
<ad1>       ::= <s> b'd1' <nmchar>{0,2} <s> <adef>
<ad2>       ::= <s> b'd2' <nmchar>{0,2} <s> <adef23>
<ad3>       ::= <s> b'd3' <nmchar>{0,2} <s> <adef23>
# Attribute types and defaults; a default value has the lexical form its type requires. Only d1
# may have type ID (libxml2 rejects an element type with two ID attributes).
<adef>      ::= b'CDATA' <s> <cdef> | <tname1> <s> <ndef> | <tnames> <s> <nsdef> \
              | b'NMTOKEN' <s> <kdef> | b'NMTOKENS' <s> <ksdef> | <tenum> <s> <kdef>
<adef23>    ::= b'CDATA' <s> <cdef> | <tname> <s> <ndef> | <tnames> <s> <nsdef> \
              | b'NMTOKEN' <s> <kdef> | b'NMTOKENS' <s> <ksdef> | <tenum> <s> <kdef>
<tname1>    ::= b'ID' | b'IDREF' | b'ENTITY' | b'NOTATION' <s> b'(' <isp> b'n1' <isp> b')' | b'NOTATION' <s> b'(n1|n2)'
<tname>     ::= b'IDREF' | b'ENTITY' | b'NOTATION' <s> b'(' <isp> b'n1' <isp> b')' | b'NOTATION' <s> b'(n1|n2)'
<tnames>    ::= b'IDREFS' | b'ENTITIES'
<tenum>     ::= b'(' <isp> b'v1' <isp> b')' | b'(v1|v2)' | b'(' <isp> b'v1' <isp> b'|' <isp> b'v2' <isp> b'|' <isp> b'3' <isp> b')'
<cdef>      ::= b'#REQUIRED' | b'#IMPLIED' | b'#FIXED' <s> <cval> | <cval>
<ndef>      ::= b'#REQUIRED' | b'#IMPLIED' | b'#FIXED' <s> <nval> | <nval>
<nsdef>     ::= b'#REQUIRED' | b'#IMPLIED' | b'#FIXED' <s> <nsval> | <nsval>
<kdef>      ::= b'#REQUIRED' | b'#IMPLIED' | b'#FIXED' <s> <kval> | <kval>
<ksdef>     ::= b'#REQUIRED' | b'#IMPLIED' | b'#FIXED' <s> <ksval> | <ksval>
<cval>      ::= b'"' <dvc>{0,6} b'"' | b'\x27' <dvc>{0,6} b'\x27'
<dvc>       ::= rb'[A-Za-z0-9 ._\-]' | <entref>
<nval>      ::= b'"' <dtok> b'"' | b'\x27' <dtok> b'\x27'
<nsval>     ::= b'"' <dtok> (b' ' <dtok>){0,2} b'"'
<kval>      ::= b'"' <nmchar>{1,4} b'"' | b'\x27' <nmchar>{1,4} b'\x27'
<ksval>     ::= b'"' <nmchar>{1,4} (b' ' <nmchar>{1,4}){0,2} b'"'
<dtok>      ::= <nmstart> <nmchar>{0,3}

<no_1>      ::= b'' | b'<!NOTATION' <s> b'n1' <s> b'SYSTEM' <s> <sysid> <mdend> <isp>
<no_2>      ::= b'' | b'<!NOTATION' <s> b'n2' <s> b'PUBLIC' <s> <pubid> <mdend> <isp> | b'<!NOTATION' <s> b'n2' <s> b'PUBLIC' <s> <pubid> <s> <sysid> <mdend> <isp>
# The parameter entity pd: its replacement text is one markup declaration (or nothing), and
# its reference, if any, directly follows the declaration.
<pe>        ::= b'' | <pedecl> <isp> | <pedecl> <isp> b'%pd;' <isp>
<pedecl>    ::= b'<!ENTITY' <s> b'%' <s> b'pd' <s> b'"' <pemd> b'"' <mdend>
<pemd>      ::= b'' | b'<!ELEMENT z EMPTY>' | b'<!ELEMENT z ANY>' | b'<!ATTLIST z w CDATA \x27v\x27>' | b'<!NOTATION nz SYSTEM \x27nz\x27>' | b'<!ENTITY ez \x27v\x27>'

# ---------------------------------------------------------------- the root element
<root>      ::= b'<' <rname> <rattrs> <stagend> <content1> b'</' <ename> <etagend> \
              | b'<' <rname> <rattrs> <emptyend>
<rname>     ::= <nmstart> <nmchar>{0,5}
<ename>     ::= <nmstart> <nmchar>{0,5}
<rattrs>    ::= <rns> <atts>
<rns>       ::= b'' | <s> b'xmlns:p' <eq> <uri> | <s> b'xmlns' <eq> <uri> | <s> b'xmlns:p' <eq> <uri> <s> b'xmlns' <eq> <uri>
<uri>       ::= b'"' <uribody> b'"' | b'\x27' <uribody> b'\x27'
<uribody>   ::= b'urn:' rb'[A-Za-z0-9._~:\-]' <uc>{0,7} | b'http://example.org/' <uc>{0,8}
<uc>        ::= rb'[A-Za-z0-9._~:/\-]'

# Attributes of any element: the slots a, b and c, one reserved xml: attribute, one attribute
# in p.
<atts>      ::= <att_a> <att_b> <att_c> <att_x> <att_p>
<att_a>     ::= b'' | <s> b'a' <nmchar>{0,3} <eq> <attval>
<att_b>     ::= b'' | <s> b'b' <nmchar>{0,3} <eq> <attval>
<att_c>     ::= b'' | <s> b'c' <nmchar>{0,3} <eq> <attval>
<att_x>     ::= b'' | <s> b'xml:lang' <eq> <langval> | <s> b'xml:space' <eq> <spaceval>
<att_p>     ::= b'' | <s> <pfx> b'a' <nmchar>{0,2} <eq> <attval>
<langval>   ::= b'"en"' | b'\x27de-CH\x27' | b'""'
<spaceval>  ::= b'"preserve"' | b'\x27default\x27'
<attval>    ::= b'"' <avd>{0,8} b'"' | b'\x27' <avs>{0,8} b'\x27'
<avd>       ::= <avchar> | b'\x27' | <wsc> | <u8> | <ref> | <tref>
<avs>       ::= <avchar> | b'"' | <wsc> | <u8> | <ref> | <tref>
<avchar>    ::= rb'[\x21\x23-\x25\x28-\x3b\x3d-\x7e]'
<pfx>       ::= b'p:'

# ---------------------------------------------------------------- content, by depth
# Elements, CDATA sections, comments and PIs, each after an optional text run, then an optional
# text run: text runs never adjoin.
<content1>  ::= <c1>{0,4} <rtext>?
<c1>        ::= <i1> | <rtext> <i1>
<i1>        ::= <cdsect> | <comment> | <pi> | <el2>
<content2>  ::= <c2>{0,3} <text>?
<c2>        ::= <i2> | <text> <i2>
<i2>        ::= <cdsect> | <comment> | <pi> | <el3>
<content3>  ::= <c3>{0,3} <text>?
<c3>        ::= <i3> | <text> <i3>
<i3>        ::= <cdsect> | <comment> | <pi> | <el4>
<content4>  ::= <c4>{0,3} <text>?
<c4>        ::= <i4> | <text> <i4>
<i4>        ::= <cdsect> | <comment> | <pi>

<el2>       ::= b'<a' <atts> <stagend> <content2> b'</a' <etagend> \
              | b'<b' <atts> <stagend> <content2> b'</b' <etagend> \
              | b'<list' <atts> <stagend> <content2> b'</list' <etagend> \
              | b'<' <pfx> b'e' <atts> <stagend> <content2> b'</p:e' <etagend> \
              | b'<q:e' <s> b'xmlns:q' <eq> <uri> <atts> <stagend> <content2> b'</q:e' <etagend> \
              | b'<d' <s> b'xmlns' <eq> <uri> <atts> <stagend> <content2> b'</d' <etagend> \
              | b'<u' <s> b'xmlns=""' <atts> <stagend> <content2> b'</u' <etagend> \
              | b'<h' <atts> <stagend> <content2> b'</h' <etagend> \
              | b'<i-1.x_' <atts> <stagend> <content2> b'</i-1.x_' <etagend> \
              | b'<' <pfx> b'list' <atts> <stagend> <content2> b'</p:list' <etagend> \
              | <leaf>
<el3>       ::= b'<a' <atts> <stagend> <content3> b'</a' <etagend> \
              | b'<b' <atts> <stagend> <content3> b'</b' <etagend> \
              | b'<list' <atts> <stagend> <content3> b'</list' <etagend> \
              | b'<' <pfx> b'e' <atts> <stagend> <content3> b'</p:e' <etagend> \
              | b'<q:e' <s> b'xmlns:q' <eq> <uri> <atts> <stagend> <content3> b'</q:e' <etagend> \
              | b'<d' <s> b'xmlns' <eq> <uri> <atts> <stagend> <content3> b'</d' <etagend> \
              | b'<u' <s> b'xmlns=""' <atts> <stagend> <content3> b'</u' <etagend> \
              | b'<h' <atts> <stagend> <content3> b'</h' <etagend> \
              | b'<i-1.x_' <atts> <stagend> <content3> b'</i-1.x_' <etagend> \
              | b'<' <pfx> b'list' <atts> <stagend> <content3> b'</p:list' <etagend> \
              | <leaf>
<el4>       ::= b'<a' <atts> <stagend> <content4> b'</a' <etagend> \
              | b'<b' <atts> <stagend> <content4> b'</b' <etagend> \
              | b'<list' <atts> <stagend> <content4> b'</list' <etagend> \
              | b'<' <pfx> b'e' <atts> <stagend> <content4> b'</p:e' <etagend> \
              | b'<q:e' <s> b'xmlns:q' <eq> <uri> <atts> <stagend> <content4> b'</q:e' <etagend> \
              | b'<d' <s> b'xmlns' <eq> <uri> <atts> <stagend> <content4> b'</d' <etagend> \
              | b'<u' <s> b'xmlns=""' <atts> <stagend> <content4> b'</u' <etagend> \
              | b'<h' <atts> <stagend> <content4> b'</h' <etagend> \
              | b'<i-1.x_' <atts> <stagend> <content4> b'</i-1.x_' <etagend> \
              | b'<' <pfx> b'list' <atts> <stagend> <content4> b'</p:list' <etagend> \
              | <leaf>
<leaf>      ::= b'<e' <atts> <emptyend> | b'<e' <s> b'xmlns' <eq> b'""' <emptyend> \
              | b'<f' <atts> <emptyend> | b'<g></g>' | b'<i-1.x_' <atts> <emptyend> \
              | b'<' <pfx> b'e' <atts> <emptyend> | b'<' <pfx> b'f' <atts> <emptyend> \
              | b'<q:e' <s> b'xmlns:q' <eq> <uri> <emptyend> | b'<q:f' <s> b'xmlns:q' <eq> <uri> <emptyend>
<stagend>   ::= b'>' | <s> b'>'
<etagend>   ::= b'>' | <s> b'>'
<emptyend>  ::= b'/>' | <s> b'/>'

# ---------------------------------------------------------------- character-level pieces
# A text run below the root and in the root. A space is a <wsc> and never a <tchar>, so a ']'
# followed by a space is the item b'] '.
<text>      ::= <tchunk>{1,6}
<rtext>     ::= <tchunk>{1,16}
<tchunk>    ::= <tchar> | <wsc> | <u8> | <ref> | <tref> | <bref> | b']' <tchar> | b'] '
<tchar>     ::= rb'[\x21-\x25\x27-\x3b\x3d-\x5c\x5e-\x7e]'
<ref>       ::= <entref> | <charref>
<entref>    ::= b'&amp;' | b'&lt;' | b'&gt;' | b'&quot;' | b'&apos;'
<charref>   ::= b'&#' rb'(3[2-9]|[4-9][0-9])' b';' | b'&#' rb'[1-9][0-9][0-9]' b';' | b'&#x' rb'[2-7][0-9a-fA-F]' b';' \
              | b'&#x' rb'[1-9a-fA-F][0-9a-fA-F][0-9a-fA-F]' b';' | b'&#x1F' rb'[0-9A-F][0-9A-F][0-9A-F]' b';'
# References to the declared general entities: ea anywhere, eb only in content (ex, external,
# is never referenced). Each is a reference to its entity where the internal subset declares
# it, else a character reference to '&' with a leading zero, which <charref> never derives, so
# a reference parses one way. <vref> lies in eb's replacement text, where a character
# reference to '&' would leave a bare '&', so it falls back to &amp; (the predefined entity).
<tref>      ::= b'&ea;' | b'&#038;'
<bref>      ::= b'&eb;' | b'&#x026;'
<vref>      ::= b'&ea;' | b'&amp;'
<cdsect>    ::= b'<![CDATA[' <cdc>{0,10} b']]>'
<cdc>       ::= rb'[\x21-\x3d\x3f-\x7e]' | <wsc> | <u8>
<comment>   ::= b'<!--' <cmc>{0,10} b'-->'
<cmc>       ::= <cmchar> | b'-' <cmchar>
<cmchar>    ::= rb'[\x21-\x2c\x2e-\x7e]' | <wsc> | <u8>
<pi>        ::= b'<?' <pitarget> <pidata> b'?>'
<pitarget>  ::= rb'[A-WYZa-wyz_]' <nmchar>{0,4}
<pidata>    ::= b'' | <s> | <s> <pic>{1,10}
<pic>       ::= rb'[\x21-\x3e\x40-\x7e]' | <wsc> | <u8>
<nmstart>   ::= rb'[A-Za-z_]'
<nmchar>    ::= rb'[A-Za-z0-9._\-]'
<eq>        ::= b'=' | <s> b'=' | b'=' <s> | <s> b'=' <s>
<wsc>       ::= rb'\r\n|[ \t\n\r]'
<s>         ::= rb'[ \t\r\n]{1,6}'
<u8>        ::= rb'[\xc2-\xdf][\x80-\xbf]' | b'\xe4' rb'[\x80-\xbf][\x80-\xbf]' | b'\xf0\x9f' rb'[\x98\x99][\x80-\xbf]'

# ---------------------------------------------------------------- UTF-16 documents
# Every character is one 16-bit code unit (two for the surrogate pair of U+1F600), little
# endian after the mark FF FE, big endian after FE FF.
<doc16le>   ::= b'\xff\xfe' <decl16le> <root16le>
<decl16le>  ::= b'' | b'<\x00?\x00x\x00m\x00l\x00 \x00v\x00e\x00r\x00s\x00i\x00o\x00n\x00=\x00"\x001\x00.\x000\x00"\x00?\x00>\x00' \
              | b'<\x00?\x00x\x00m\x00l\x00 \x00v\x00e\x00r\x00s\x00i\x00o\x00n\x00=\x00"\x001\x00.\x000\x00"\x00 \x00e\x00n\x00c\x00o\x00d\x00i\x00n\x00g\x00=\x00"\x00U\x00T\x00F\x00-\x001\x006\x00"\x00?\x00>\x00'
<root16le>  ::= b'<\x00r\x00' <att16le> b'>\x00' <c16le>{0,4} b'<\x00/\x00r\x00>\x00' | b'<\x00r\x00' <att16le> b'/\x00>\x00'
<att16le>   ::= b'' | b' \x00a\x00=\x00"\x00' <t16le>{0,4} b'"\x00'
<c16le>     ::= <t16le> | <ref16le> | b'<\x00!\x00-\x00-\x00' <t16le>{0,4} b'-\x00-\x00>\x00' \
              | b'<\x00k\x00>\x00' <t16le>{0,4} b'<\x00/\x00k\x00>\x00' | b'<\x00e\x00/\x00>\x00'
<t16le>     ::= rb'[A-Za-z0-9 .,\n]\x00' | b'\xe9\x00' | b'\x2d\x4e' | b'\x3d\xd8\x00\xde'
<ref16le>   ::= b'&\x00a\x00m\x00p\x00;\x00' | b'&\x00#\x00x\x00' rb'[1-9A-F]\x00' rb'[0-9A-F]\x00' rb'[0-9A-F]\x00' b';\x00'

<doc16be>   ::= b'\xfe\xff' <decl16be> <root16be>
<decl16be>  ::= b'' | b'\x00<\x00?\x00x\x00m\x00l\x00 \x00v\x00e\x00r\x00s\x00i\x00o\x00n\x00=\x00"\x001\x00.\x000\x00"\x00?\x00>' \
              | b'\x00<\x00?\x00x\x00m\x00l\x00 \x00v\x00e\x00r\x00s\x00i\x00o\x00n\x00=\x00"\x001\x00.\x000\x00"\x00 \x00e\x00n\x00c\x00o\x00d\x00i\x00n\x00g\x00=\x00"\x00U\x00T\x00F\x00-\x001\x006\x00"\x00?\x00>'
<root16be>  ::= b'\x00<\x00r' <att16be> b'\x00>' <c16be>{0,4} b'\x00<\x00/\x00r\x00>' | b'\x00<\x00r' <att16be> b'\x00/\x00>'
<att16be>   ::= b'' | b'\x00 \x00a\x00=\x00"' <t16be>{0,4} b'\x00"'
<c16be>     ::= <t16be> | <ref16be> | b'\x00<\x00!\x00-\x00-' <t16be>{0,4} b'\x00-\x00-\x00>' \
              | b'\x00<\x00k\x00>' <t16be>{0,4} b'\x00<\x00/\x00k\x00>' | b'\x00<\x00e\x00/\x00>'
<t16be>     ::= rb'\x00[A-Za-z0-9 .,\n]' | b'\x00\xe9' | b'\x4e\x2d' | b'\xd8\x3d\xde\x00'
<ref16be>   ::= b'\x00&\x00a\x00m\x00p\x00;' | b'\x00&\x00#\x00x' rb'\x00[1-9A-F]' rb'\x00[0-9A-F]' rb'\x00[0-9A-F]' b'\x00;'

# ---------------------------------------------------------------- constraints
# Root start and end tags, and the document type name, are one name, and it does not begin
# with 'xml' in any case (reserved, XML 1.0 2.3).
where bytes(<ename>) == bytes(<rname>)
where bytes(<dname>) == bytes(<rname>)
where not bytes(<rname>).lower().startswith(b'xml')

# Every entity reference names a general entity the internal subset declares.
where bytes(<tref>) == entity_reference(b'ea', bytes(<dtdpart>), b'&#038;')
where bytes(<bref>) == entity_reference(b'eb', bytes(<dtdpart>), b'&#x026;')
where bytes(<vref>) == (b'&ea;' if len(bytes(<en_a>)) > 0 else b'&amp;')

# Every prefix is bound on the root.
where bytes(<pfx>) in declared_prefixes(bytes(<rns>))

# A document declared as US-ASCII has no character outside ASCII (<u8> is the only source of
# bytes above 0x7F apart from the byte order mark, which such a document never has).
where not (b'ascii' in bytes(<decl>).lower() and len(bytes(<u8>)) > 1)

# Every element content model is deterministic (XML 1.0 3.2.1, appendix E): no element of a
# child sequence can match two positions of the model.
where deterministic(bytes(<cspec>))


import re

def entity_reference(name, dtd, otherwise):
    """`&name;` if `dtd` declares the parsed general entity `name`, else `otherwise`."""
    return b'&' + name + b';' if name in declared_entities(dtd) else otherwise

def declared_entities(dtd):
    """The names of the parsed general entities declared in `dtd`."""
    names = re.findall(rb'<!ENTITY\s+([A-Za-z_][A-Za-z0-9._\-]*)\s+(?:"[^"]*"|\x27[^\x27]*\x27|(?:SYSTEM|PUBLIC)(?:\s+(?:"[^"]*"|\x27[^\x27]*\x27))+)\s*>', dtd)
    return set(names)

def deterministic(model):
    """Whether an element type's content specification `model` (bytes: EMPTY, ANY, mixed
    content or a choice/sequence group with its occurrence) is deterministic (XML 1.0 3.2.1,
    appendix E): in the Glushkov automaton of the model no two positions with one element name
    are in the first set or in one follow set."""
    text = model.decode('ascii', 'replace')
    if not text.startswith('(') or '#PCDATA' in text:
        return True
    names, follow = [], {}
    tokens = re.findall(r'[A-Za-z_][A-Za-z0-9._:\-]*|[()|,?*+]', text)
    position = [0]

    def occurrence():
        if position[0] < len(tokens) and tokens[position[0]] in ('?', '*', '+'):
            position[0] += 1
            return tokens[position[0] - 1]
        return ''

    def particle():
        """(nullable, first, last) of the particle at the cursor; fills names and follow."""
        token = tokens[position[0]]
        position[0] += 1
        if token != '(':
            names.append(token)
            here = {len(names) - 1}
            nullable, first, last = False, here, set(here)
        else:
            parts, separator = [particle()], None
            while tokens[position[0]] in ('|', ','):
                separator = tokens[position[0]]
                position[0] += 1
                parts.append(particle())
            position[0] += 1  # ')'
            if separator == ',':
                nullable, first, last = True, set(), set()
                for p_nullable, p_first, p_last in parts:
                    for p in last:
                        follow.setdefault(p, set()).update(p_first)
                    if nullable:
                        first = first | p_first
                    last = (last | p_last) if p_nullable else set(p_last)
                    nullable = nullable and p_nullable
            else:
                nullable = any(part[0] for part in parts)
                first = set().union(*(part[1] for part in parts))
                last = set().union(*(part[2] for part in parts))
        repeat = occurrence()
        if repeat in ('*', '+'):
            for p in last:
                follow.setdefault(p, set()).update(first)
        return nullable or repeat in ('?', '*'), first, last

    try:
        _nullable, first, _last = particle()
    except IndexError:
        return True  # an incomplete model (a tree under construction)

    def clash(positions):
        named = [names[p] for p in positions]
        return len(named) != len(set(named))

    return not clash(first) and not any(clash(f) for f in follow.values())

def declared_prefixes(declarations):
    """The prefixes `p:` that the namespace declarations `declarations` bind (xmlns:p)."""
    return {b'%s:' % name for name in re.findall(rb'xmlns:([A-Za-z_][A-Za-z0-9._\-]*)\s*=', declarations)}
