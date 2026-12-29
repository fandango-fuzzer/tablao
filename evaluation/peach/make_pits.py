#!/usr/bin/env python3
"""Write the Peach pits of the nested formats (json.xml, cbor.xml, xml.xml) into peach/pits.

    python3 peach/make_pits.py

Peach 3 data models do not recurse and Peach has no mutator that switches a Choice, so a pit
unrolls the specification's nesting to its bound, one data model per level, and writes each
alternative between kinds of value as an optional block: the specification's first
alternative is present (minOccurs 0, occurs 1), the others absent (minOccurs 0). An input is
valid when exactly one is present; Peach's array mutators add and remove them. The rest
follows the port of the binary formats (peach/README.md): free choices are mutable, with
ValidValues hints for alternatives between values, and fixed or derived parts are immutable.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import quoteattr

PITS = Path(__file__).resolve().parent / "pits"

FREE_TEST = """
  <!-- Peach restricted to the choices the specification leaves free: without the mutators
       that remove, duplicate or swap elements, which break the structure the specification
       fixes (optional parts still come and go through the array mutators). -->
  <Test name="Free">
    <StateModel ref="Write"/>
    <Mutators mode="exclude">
      <Mutator class="DataElementRemoveMutator"/>
      <Mutator class="DataElementDuplicateMutator"/>
      <Mutator class="DataElementSwapNearNodesMutator"/>
    </Mutators>
    <Publisher class="FilePerIteration">
      <Param name="FileName" value="##OUT##/{0}.%(ext)s"/>
    </Publisher>
  </Test>"""


def pit(comment: str, models: list[str], root: str, ext: str, imports: bool = False) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!--
{comment.strip()}
-->
<Peach xmlns="http://peachfuzzer.com/2012/Peach">
{'  <Import import="fixups"/>' if imports else ''}
{chr(10).join(models)}
  <StateModel name="Write" initialState="Write">
    <State name="Write">
      <Action type="output">
        <DataModel ref="{root}"/>
      </Action>
    </State>
  </StateModel>

  <Test name="Default">
    <StateModel ref="Write"/>
    <Publisher class="FilePerIteration">
      <Param name="FileName" value="##OUT##/{{0}}.{ext}"/>
    </Publisher>
  </Test>
{FREE_TEST % {"ext": ext}}
</Peach>
"""


def const(text: str, name: str = "") -> str:
    named = f" name={quoteattr(name)}" if name else ""
    return f'<String{named} value={quoteattr(text)} mutable="false"/>'


def hinted(name: str, values: list[str], kind: str = "String", extra: str = "",
           default: str | None = None) -> str:
    """A field whose ValidValues hint lists `values`, its default the first of them (or
    `default`, the same value as Peach must read it)."""
    default = values[0] if default is None else default
    return (f'<{kind} name={quoteattr(name)} value={quoteattr(default)}{extra}>'
            f'<Hint name="ValidValues" value={quoteattr(";".join(values))}/></{kind}>')


def option(name: str, body: str, present: bool = False, most: int = 1) -> str:
    occurs = ' occurs="1"' if present else ""
    return (f'<Block name={quoteattr(name)} minOccurs="0" maxOccurs="{most}"{occurs}>'
            f'{body}</Block>')


def model(name: str, body: list[str]) -> str:
    return f'  <DataModel name="{name}">\n' + "\n".join(f"    {line}" for line in body) + \
        "\n  </DataModel>\n"


# --- JSON --------------------------------------------------------------------------------------

JSON_COMMENT = """
JSON as specs/json_large.fan describes it, as a Peach 3 pit written by peach/make_pits.py.

A value at depth d (Value1 to Value4, then Scalar) is an object, an array, a string, a number
or a literal, each an optional block: the specification's first alternative, an empty object
(a string among scalars), is present, the others absent. A container at depth 1 holds up to 4
members or elements, at depths 2 and 3 up to 3, at depth 4 up to 2: a first one and further
ones after a comma, all optional. A string is a free run of characters after an optional escape
or non-ASCII character (a hinted field with one value of each form: the short escapes, a \\u
escape, a surrogate pair and raw UTF-8). A number is a free integer part with an optional
fraction and exponent; a literal is a hinted field. Insignificant whitespace, which decides no
class, is left out.
"""

COUNTS = {1: 4, 2: 3, 3: 3, 4: 2}
ESCAPES = ['\\"', "\\\\", "\\/", "\\b", "\\f", "\\n", "\\r", "\\t", "\\u00e9", "\\ud83d\\ude00",
           "é", "€"]


def json_models(kinds: dict[int, str] | None = None, filled: bool = False,
                escape: str | None = None) -> list[str]:
    """The JSON data models; `kinds`, `filled` and `escape` set other defaults (a kind of
    value per depth, a first member or element in every container, an escape in every
    string), for peach/express.py."""
    kinds = kinds or {}
    escapes = [escape] + [e for e in ESCAPES if e != escape] if escape else ESCAPES
    string = model("Str", [
        const('"'),
        # Peach reads a backslash pair in a default value as one backslash (and backslash n
        # as a newline) but takes the hint's values as they are, so only the default's
        # backslashes are doubled.
        option("escape", hinted("escape_char", escapes, extra=' type="utf8"',
                                default=escapes[0].replace("\\", "\\\\")),
               present=bool(escape)),
        '<String name="chars" value="" type="utf8"/>',
        const('"'),
    ])
    number = model("Num", [
        '<String name="int_part" value="0"><Hint name="NumericalString" value="true"/></String>',
        option("frac", const(".") + '<String name="frac_digits" value="0">'
               '<Hint name="NumericalString" value="true"/></String>'),
        option("exp", hinted("exp_mark", ["e", "E"]) + option("exp_sign", hinted("sign", ["+", "-"]))
               + '<String name="exp_digits" value="1">'
               '<Hint name="NumericalString" value="true"/></String>'),
    ])
    literal = model("Lit", [hinted("literal", ["true", "false", "null"])])
    scalar = model("Scalar", [
        option("string", '<Block name="s" ref="Str"/>', present=True),
        option("number", '<Block name="n" ref="Num"/>'),
        option("literal", '<Block name="l" ref="Lit"/>'),
    ])
    values = []
    for depth in (4, 3, 2, 1):
        inner = "Scalar" if depth == 4 else f"Value{depth + 1}"
        more = COUNTS[depth] - 1
        member = (f'<Block name="key" ref="Str"/>{const(":")}<Block name="member_value" ref="{inner}"/>')
        obj = (const("{") + option("first_member", member, present=filled)
               + option("more_members", const(",") + member, most=more) + const("}"))
        arr = (const("[") + option("first_element", f'<Block name="element" ref="{inner}"/>',
                                   present=filled)
               + option("more_elements", const(",") + f'<Block name="element" ref="{inner}"/>',
                        most=more) + const("]"))
        kind = kinds.get(depth, "object")
        values.append(model(f"Value{depth}", [
            option("object", obj, present=kind == "object"),
            option("array", arr, present=kind == "array"),
            option("string", '<Block name="s" ref="Str"/>', present=kind == "string"),
            option("number", '<Block name="n" ref="Num"/>', present=kind == "number"),
            option("literal", '<Block name="l" ref="Lit"/>', present=kind == "literal"),
        ]))
    return [string, number, literal, scalar] + values + [model("Json", ['<Block name="top" ref="Value1"/>'])]


# --- CBOR --------------------------------------------------------------------------------------

CBOR_COMMENT = """
CBOR as specs/cbor_large.fan describes it, as a Peach 3 pit written by peach/make_pits.py.

An item at level L (Item1 to Item4, then Scalar) is an unsigned or negative integer, a byte or
text string, a float, a simple value, an array, a map or a tag, each an optional block: the
specification's first alternative, an unsigned integer, is present, the others absent. A
string, array or map is definite or indefinite, two optional blocks (definite present); an
indefinite one holds 0 to 3 chunks or 0 to 4 items or pairs and a break. Heads are fixups
(fixups.py) from the length or count they head. A tag is one optional block per content: a
date-time text (tag 0, present), an epoch time (1), a bignum (2 or 3, hinted), a decimal
fraction or bigfloat (4 or 5, hinted; levels 1 to 3), an embedded scalar (24), a URI (32), or
any item one level below (21 to 23, hinted, or 55799). Integers are one free byte, floats a
hinted head with zero bits, simple values a hinted byte. A map's key is an integer or a string.

Left out: arguments in 1, 2, 4 and 8 following bytes, the float bits, and the long array of
5 to 200 integers at level 1, none of which decides a class.
"""


def bstr(definite_present: bool = True) -> str:
    chunk = (f'<Number name="bhead" size="8" mutable="false">'
             f'<Fixup class="ScriptFixup"><Param name="class" value="fixups.CborBytesHead"/>'
             f'<Param name="ref" value="bdata"/></Fixup></Number><Blob name="bdata" value=""/>')
    return (option("bytes_definite", chunk, present=definite_present)
            + option("bytes_indefinite", '<Blob value="5f" valueType="hex" mutable="false"/>'
                     + option("bchunk", chunk, most=3)
                     + '<Blob value="ff" valueType="hex" mutable="false"/>'))


def tstr(definite_present: bool = True) -> str:
    chunk = (f'<Number name="thead" size="8" mutable="false">'
             f'<Fixup class="ScriptFixup"><Param name="class" value="fixups.CborTextHead"/>'
             f'<Param name="ref" value="tdata"/></Fixup></Number>'
             f'<String name="tdata" value="" type="utf8"/>')
    return (option("text_definite", chunk, present=definite_present)
            + option("text_indefinite", '<Blob value="7f" valueType="hex" mutable="false"/>'
                     + option("tchunk", chunk, most=3)
                     + '<Blob value="ff" valueType="hex" mutable="false"/>'))


def hexconst(hexbytes: str) -> str:
    return f'<Blob value="{hexbytes}" valueType="hex" mutable="false"/>'


def container(kind: str, inner: str, present: str = "definite") -> str:
    """A definite and an indefinite array or map of up to 4 items or pairs of `inner`."""
    head = "CborArrayHead" if kind == "array" else "CborMapHead"
    members = "items" if kind == "array" else "pairs"
    body = (f'<Block name="item" ref="{inner}"/>' if kind == "array"
            else f'<Block name="key" ref="Key"/><Block name="value" ref="{inner}"/>')
    open_byte = "9f" if kind == "array" else "bf"
    return (option(f"{kind}_definite",
                   f'<Number name="{kind}_head" size="8" mutable="false">'
                   f'<Fixup class="ScriptFixup"><Param name="class" value="fixups.{head}"/>'
                   f'<Param name="ref" value="{members}"/></Fixup></Number>'
                   + option(members, body, most=4), present=present == "definite")
            + option(f"{kind}_indefinite", hexconst(open_byte)
                     + option(members, body, most=4) + hexconst("ff"),
                     present=present == "indefinite"))


def scalar_blocks(present: str = "uint") -> list[str]:
    return [
        option("uint", '<Number name="uint" size="8" value="0"/>', present=present == "uint"),
        option("nint", '<Number name="nint" size="8" value="32"/>', present=present == "nint"),
        option("bytes", bstr(), present=present == "bytes"),
        option("text", tstr(), present=present == "text"),
        option("float", hinted("float_head", ["249", "250", "251"], kind="Number",
                               extra=' size="8"')
               + '<Blob name="float_bits" mutable="false"><Fixup class="ScriptFixup">'
                 '<Param name="class" value="fixups.CborFloatBits"/>'
                 '<Param name="ref" value="float_head"/></Fixup></Blob>',
               present=present == "float"),
        option("simple", hinted("simple", ["244", "245", "246", "247", "224"], kind="Number",
                                extra=' size="8"'), present=present == "simple"),
    ]


def tag_block(level: int, inner: str, family: str = "datetime") -> str:
    integer = (option("uint", '<Number name="uint" size="8" value="0"/>', present=True)
               + option("nint", '<Number name="nint" size="8" value="32"/>'))
    families = [
        ("datetime", hexconst("c0") + hexconst("74")
         + '<String name="datetime" value="2013-03-21T20:04:00Z"/>'),
        ("epoch", hexconst("c1") + integer + option("float", hinted(
            "float_head", ["249", "250", "251"], kind="Number", extra=' size="8"')
            + '<Blob name="float_bits" mutable="false"><Fixup class="ScriptFixup">'
              '<Param name="class" value="fixups.CborFloatBits"/>'
              '<Param name="ref" value="float_head"/></Fixup></Blob>')),
        ("bignum", hinted("bignum_tag", ["194", "195"], kind="Number", extra=' size="8"')
         + bstr()),
        ("decimal", hinted("decimal_tag", ["196", "197"], kind="Number", extra=' size="8"')
         + hexconst("82") + f'<Block name="exponent">{integer}</Block>'
         + f'<Block name="mantissa">{integer}</Block>'),
        ("embedded", hexconst("d818") + hexconst("58")
         + '<Number name="embedded_length" size="8" mutable="false">'
           '<Relation type="size" of="embedded"/></Number>'
         + '<Block name="embedded" ref="Scalar"/>'),
        ("uri", hexconst("d820")
         + '<Number name="uri_head" size="8" mutable="false"><Fixup class="ScriptFixup">'
           '<Param name="class" value="fixups.CborTextHead"/><Param name="ref" value="uri_body"/>'
           '</Fixup></Number>'
         + '<Block name="uri_body"><String value="http://example.org/" mutable="false"/>'
           '<String name="uri_chars" value=""/></Block>'),
        ("conversion", hinted("conversion_tag", ["213", "214", "215"], kind="Number",
                              extra=' size="8"') + f'<Block name="content" ref="{inner}"/>'),
        ("self_described", hexconst("d9d9f7") + f'<Block name="content" ref="{inner}"/>'),
    ]
    if level == 4:
        families = [f for f in families if f[0] != "decimal"]
    return "".join(option(f"tag_{name}", body, present=name == family) for name, body in families)


def cbor_models(kinds: dict[int, str] | None = None, filled: bool = False,
                indefinite: bool = False, family: str = "datetime") -> list[str]:
    """The CBOR data models; `kinds`, `filled`, `indefinite` and `family` set other defaults
    (a kind of item per level, one item or pair in every container, indefinite containers,
    a tag family), for peach/express.py."""
    kinds = kinds or {}
    form = "indefinite" if indefinite else "definite"
    models = [
        model("Key", [option("uint", '<Number name="uint" size="8" value="0"/>', present=True),
                      option("nint", '<Number name="nint" size="8" value="32"/>'),
                      option("bytes", bstr()), option("text", tstr())]),
        model("Scalar", scalar_blocks(kinds.get(5, "uint"))),
    ]
    for level in (4, 3, 2, 1):
        inner = "Scalar" if level == 4 else f"Item{level + 1}"
        kind = kinds.get(level, "uint")
        array = container("array", inner, form)
        mapping = container("map", inner, form)
        if filled:
            array = array.replace('name="items" minOccurs="0" maxOccurs="4"',
                                  'name="items" minOccurs="0" maxOccurs="4" occurs="1"')
            mapping = mapping.replace('name="pairs" minOccurs="0" maxOccurs="4"',
                                      'name="pairs" minOccurs="0" maxOccurs="4" occurs="1"')
        models.append(model(f"Item{level}", scalar_blocks(kind) + [
            option("array", array, present=kind == "array"),
            option("map", mapping, present=kind == "map"),
            option("tag", tag_block(level, inner, family), present=kind == "tag"),
        ]))
    return models + [model("Cbor", ['<Block name="top" ref="Item1"/>'])]


# --- XML ---------------------------------------------------------------------------------------

XML_COMMENT = """
XML as specs/xml_large.fan describes it, as a Peach 3 pit written by peach/make_pits.py.

A document is an 8-bit document, present, or a UTF-16 document in little- or big-endian order
with its byte order mark, absent (optional blocks). An 8-bit document has an optional XML
declaration with an optional encoding declaration (a hinted field: UTF-8, ISO-8859-1,
US-ASCII), an optional DOCTYPE with an optional internal subset, and the root element. An
element at depth d (Element1 to Element4) has a free name, an optional namespace declaration
(hinted: a default namespace or a prefix), free text and, above depth 4, up to 3 child
elements, all optional; its end tag repeats its name and the DOCTYPE names the root element
(fixups). A UTF-16 document is the root alone or with one child (the specification's depth 2).
The defaults are the specification's first alternatives: no declaration, no DOCTYPE, the root
alone without namespace.

Left out: the byte order mark of 8-bit documents, the version and standalone forms, the
declarations of the internal subset, attributes, references, CDATA, comments, processing
instructions and whitespace, none of which decides a class.
"""


def copy_of(name: str, ref: str) -> str:
    return (f'<Blob name="{name}" mutable="false"><Fixup class="ScriptFixup">'
            f'<Param name="class" value="fixups.CopyBytes"/><Param name="ref" value="{ref}"/>'
            f'</Fixup></Blob>')


def xml_models(depth: int = 1, declaration: str | None = None, doctype: str = "none",
               namespace: bool = False, utf16: str | None = None) -> list[str]:
    """The XML data models; the arguments set other defaults (elements nested `depth` deep,
    an encoding declaration, a DOCTYPE with or without subset, a namespace on the root, a
    UTF-16 document), for peach/express.py."""
    models = []
    for level in (4, 3, 2, 1):
        children = ""
        if level < 4:
            children = option(f"children{level}", f'<Block name="child" ref="Element{level + 1}"/>',
                              present=level < depth, most=3)
        ns = option(f"ns{level}", hinted(f"ns_attr{level}", [' xmlns="urn:a"', ' xmlns:p="urn:a"']),
                    present=namespace and level == 1)
        models.append(model(f"Element{level}", [
            const("<"), f'<String name="name{level}" value="{"r" if level == 1 else "c"}"/>', ns,
            const(">"), f'<String name="text{level}" value=""/>', children,
            const("</"), copy_of(f"end{level}", f"name{level}"), const(">"),
        ]))
    encodings = ["UTF-8", "ISO-8859-1", "US-ASCII"]
    if declaration:
        encodings = [declaration] + [e for e in encodings if e != declaration]
    decl = option("xmldecl", const('<?xml version="1.0"')
                  + option("encoding_decl", const(' encoding="') + hinted("encoding", encodings)
                           + const('"'), present=bool(declaration))
                  + const("?>"), present=bool(declaration))
    dtd = option("doctype", const("<!DOCTYPE ") + copy_of("doctype_name", "name1")
                 + option("subset", const(" []"), present=doctype == "subset") + const(">"),
                 present=doctype != "none")
    doc8 = decl + dtd + '<Block name="root" ref="Element1"/>'

    def doc16(order: str) -> str:
        kind = "utf16" if order == "le" else "utf16be"
        bom = "ff fe" if order == "le" else "fe ff"
        return (f'<Blob value="{bom}" valueType="hex" mutable="false"/>'
                f'<String value="&lt;r&gt;" type="{kind}" mutable="false"/>'
                + option(f"child16{order}", f'<String value="&lt;c/&gt;" type="{kind}" mutable="false"/>',
                         present=utf16 is not None and utf16.endswith("2"))
                + f'<String value="&lt;/r&gt;" type="{kind}" mutable="false"/>')

    return models + [model("Xml", [
        option("doc8", doc8, present=utf16 is None),
        option("doc16le", doc16("le"), present=utf16 is not None and utf16.startswith("le")),
        option("doc16be", doc16("be"), present=utf16 is not None and utf16.startswith("be")),
    ])]


def main() -> None:
    (PITS / "json.xml").write_text(pit(JSON_COMMENT, json_models(), "Json", "json"))
    (PITS / "cbor.xml").write_text(pit(CBOR_COMMENT, cbor_models(), "Cbor", "cbor", imports=True))
    (PITS / "xml.xml").write_text(pit(XML_COMMENT, xml_models(), "Xml", "xml", imports=True))


if __name__ == "__main__":
    main()
