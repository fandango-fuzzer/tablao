# CBOR (RFC 8949): one data item of every major type, nested arrays, maps and tags up to four
# levels deep. Development format; the parser is tinycbor 0.6.0.
#
# What the language holds:
#   - unsigned and negative integers with the argument in the initial byte or in 1, 2, 4 or 8
#     following bytes, any value (an argument need not use its shortest form);
#   - byte and text strings of definite length, in the same five widths, and of indefinite
#     length: 0 to 3 definite chunks of the same major type and a break byte; text is UTF-8
#     (RFC 3629: every well-formed 1 to 4 byte sequence, so no surrogates, no overlong forms);
#   - half, single and double precision floats (any bit pattern, NaNs and infinities included),
#     false, true, null, undefined, and the unassigned simple values 0 to 19 and 32 to 255 (24 to
#     31 in the two-byte form are not well formed);
#   - arrays of 0 to 4 items and maps of 0 to 4 pairs, with the count in each of the five widths,
#     or of indefinite length (0 to 4 items or pairs and a break byte); at level 1 also an array
#     of 5 to 200 unsigned integers 0 to 23 with a four-byte count, so that the language holds
#     that of specs/cbor.fan (an array of 0 to 200 such integers, headed 0x9a);
#   - tags with their registered content (RFC 8949 s3.4), each tag number in every width that
#     can hold it: 0 a date-time text (RFC 3339, Z or a numeric offset, optional milliseconds),
#     1 an integer or float, 2 and 3 a byte string, 4 and 5 an array of two integers whose
#     second may be a bignum, 24 a byte string that holds one encoded data item, 32 a URI text,
#     and 21, 22, 23 and 55799 (self-described CBOR) any data item.
#
# Bounds:
#   - nesting: an item is at level 1 to 4; arrays, maps and tags at level 4 hold level-5 items,
#     which are scalars (integers, strings, floats and simple values); a tag's content is one
#     level below the tag, and a decimal fraction or bigfloat (tags 4 and 5, whose content is an
#     array) occurs at levels 1 to 3 only, so arrays and maps nest at most four deep;
#   - map keys are integers, byte strings or text strings, and the keys of one map are distinct
#     data items (RFC 8949 s5.6): an integer equals an integer of the same value however it is
#     encoded, and a string equals a string of the same type and content, chunked or not;
#   - a definite string holds 0 to 8 bytes or 0 to 5 characters; the item inside tag 24 is a
#     scalar.
#
# A count, a tag number or a simple value is a literal of the grammar, one alternative per
# encoding. A string's length is a constraint over the string it heads.

<start>   ::= <item1>

# One item per level. The scalar kinds are listed where the item is chosen, so that a container
# is one choice of nine.
<item1> ::= <tag1> | <map1> | <array1> | <simple> | <float> | <text> | <bytes> | <nint> | <uint>
<item2>   ::= <uint> | <nint> | <bytes> | <text> | <float> | <simple> | <array2> | <map2> | <tag2>
<item3>   ::= <uint> | <nint> | <bytes> | <text> | <float> | <simple> | <array3> | <map3> | <tag3>
<item4>   ::= <uint> | <nint> | <bytes> | <text> | <float> | <simple> | <array4> | <map4> | <tag4>
<scalar>  ::= <uint> | <nint> | <bytes> | <text> | <float> | <simple>

# ---------------------------------------------------------------- integers
# Major types 0 and 1: the argument in the initial byte (0 to 23) or in 1, 2, 4 or 8 bytes.
<uint>    ::= rb'[\x00-\x17]' | b'\x18' <b1> | b'\x19' <b2> | b'\x1a' <b4> | b'\x1b' <b8>
<nint>    ::= rb'[\x20-\x37]' | b'\x38' <b1> | b'\x39' <b2> | b'\x3a' <b4> | b'\x3b' <b8>
<b1>      ::= rb'[\x00-\xff]'
<b2>      ::= rb'[\x00-\xff]{2}'
<b4>      ::= rb'[\x00-\xff]{4}'
<b8>      ::= rb'[\x00-\xff]{8}'

# ---------------------------------------------------------------- strings
# Major type 2 (bytes) and 3 (UTF-8 text). A definite string's argument is its length in bytes;
# an indefinite one is 0x5f or 0x7f, definite chunks of its own type, and the break 0xff.
<bytes> ::= b'\x5f' <bstr>{0,3} b'\xff' | <bstr>
<bstr>    ::= <bs0> | <bs1> | <bs2> | <bs4> | <bs8>
<bs0>     ::= <bs0_len> <bdata>
<bs0_len> ::= rb'[\x40-\x57]'
<bs1>     ::= b'\x58' <bs1_len> <bdata>
<bs1_len> ::= <b1>
<bs2>     ::= b'\x59' <bs2_len> <bdata>
<bs2_len> ::= <b2>
<bs4>     ::= b'\x5a' <bs4_len> <bdata>
<bs4_len> ::= <b4>
<bs8>     ::= b'\x5b' <bs8_len> <bdata>
<bs8_len> ::= <b8>
<bdata>   ::= <byte>{0,8}

<text> ::= b'\x7f' <tstr>{0,3} b'\xff' | <tstr>
<tstr>    ::= <ts0> | <ts1> | <ts2> | <ts4> | <ts8>
<ts0>     ::= <ts0_len> <tdata>
<ts0_len> ::= rb'[\x60-\x77]'
<ts1>     ::= b'\x78' <ts1_len> <tdata>
<ts1_len> ::= <b1>
<ts2>     ::= b'\x79' <ts2_len> <tdata>
<ts2_len> ::= <b2>
<ts4>     ::= b'\x7a' <ts4_len> <tdata>
<ts4_len> ::= <b4>
<ts8>     ::= b'\x7b' <ts8_len> <tdata>
<ts8_len> ::= <b8>
<tdata>   ::= <uchar>{0,5}
<uchar>   ::= rb'[\x00-\x7f]' | rb'[\xc2-\xdf]' <cont> | b'\xe0' rb'[\xa0-\xbf]' <cont> | rb'[\xe1-\xec\xee\xef]' <cont> <cont> | b'\xed' rb'[\x80-\x9f]' <cont> | b'\xf0' rb'[\x90-\xbf]' <cont> <cont> | rb'[\xf1-\xf3]' <cont> <cont> <cont> | b'\xf4' rb'[\x80-\x8f]' <cont> <cont>
<cont>    ::= rb'[\x80-\xbf]'

where forall <s> in <bs0>: bytes(<s>.<bs0_len>) == bytes([0x40 + len(bytes(<s>.<bdata>))])
where forall <s> in <bs1>: bytes(<s>.<bs1_len>) == len(bytes(<s>.<bdata>)).to_bytes(1, 'big')
where forall <s> in <bs2>: bytes(<s>.<bs2_len>) == len(bytes(<s>.<bdata>)).to_bytes(2, 'big')
where forall <s> in <bs4>: bytes(<s>.<bs4_len>) == len(bytes(<s>.<bdata>)).to_bytes(4, 'big')
where forall <s> in <bs8>: bytes(<s>.<bs8_len>) == len(bytes(<s>.<bdata>)).to_bytes(8, 'big')
where forall <s> in <ts0>: bytes(<s>.<ts0_len>) == bytes([0x60 + len(bytes(<s>.<tdata>))])
where forall <s> in <ts1>: bytes(<s>.<ts1_len>) == len(bytes(<s>.<tdata>)).to_bytes(1, 'big')
where forall <s> in <ts2>: bytes(<s>.<ts2_len>) == len(bytes(<s>.<tdata>)).to_bytes(2, 'big')
where forall <s> in <ts4>: bytes(<s>.<ts4_len>) == len(bytes(<s>.<tdata>)).to_bytes(4, 'big')
where forall <s> in <ts8>: bytes(<s>.<ts8_len>) == len(bytes(<s>.<tdata>)).to_bytes(8, 'big')

# ---------------------------------------------------------------- floats and simple values
# Major type 7: half (0xf9), single (0xfa) and double (0xfb) precision; false, true, null,
# undefined (0xf4 to 0xf7); simple values 0 to 19 in the initial byte and 32 to 255 in the
# next byte (0xf8).
<float>   ::= b'\xf9' <b2> | b'\xfa' <b4> | b'\xfb' <b8>
<simple>  ::= rb'[\xe0-\xf3]' | b'\xf4' | b'\xf5' | b'\xf6' | b'\xf7' | b'\xf8' rb'[\x20-\xff]'

# ---------------------------------------------------------------- arrays and maps
# A definite container starts with one of the five encodings of its count; an indefinite one
# with 0x9f or 0xbf and ends with the break 0xff.
<array1> ::= <long> | b'\x9f' <item2>{0,4} b'\xff' | <ah4> <item2>{4} | <ah3> <item2>{3} | <ah2> <item2>{2} | <ah1> <item2> | <ah0>
<array2>  ::= <ah0> | <ah1> <item3> | <ah2> <item3>{2} | <ah3> <item3>{3} | <ah4> <item3>{4} | b'\x9f' <item3>{0,4} b'\xff'
<array3>  ::= <ah0> | <ah1> <item4> | <ah2> <item4>{2} | <ah3> <item4>{3} | <ah4> <item4>{4} | b'\x9f' <item4>{0,4} b'\xff'
<array4>  ::= <ah0> | <ah1> <scalar> | <ah2> <scalar>{2} | <ah3> <scalar>{3} | <ah4> <scalar>{4} | b'\x9f' <scalar>{0,4} b'\xff'

<map1> ::= b'\xbf' <pair2>{0,4} b'\xff' | <mh4> <pair2>{4} | <mh3> <pair2>{3} | <mh2> <pair2>{2} | <mh1> <pair2> | <mh0>
<map2>    ::= <mh0> | <mh1> <pair3> | <mh2> <pair3>{2} | <mh3> <pair3>{3} | <mh4> <pair3>{4} | b'\xbf' <pair3>{0,4} b'\xff'
<map3>    ::= <mh0> | <mh1> <pair4> | <mh2> <pair4>{2} | <mh3> <pair4>{3} | <mh4> <pair4>{4} | b'\xbf' <pair4>{0,4} b'\xff'
<map4>    ::= <mh0> | <mh1> <pair5> | <mh2> <pair5>{2} | <mh3> <pair5>{3} | <mh4> <pair5>{4} | b'\xbf' <pair5>{0,4} b'\xff'
<pair2>   ::= <key> <item2>
<pair3>   ::= <key> <item3>
<pair4>   ::= <key> <item4>
<pair5>   ::= <key> <scalar>
<key>     ::= <uint> | <nint> | <bytes> | <text>

<ah0>     ::= b'\x80' | b'\x98\x00' | b'\x99\x00\x00' | b'\x9a\x00\x00\x00\x00' | b'\x9b\x00\x00\x00\x00\x00\x00\x00\x00'
<ah1>     ::= b'\x81' | b'\x98\x01' | b'\x99\x00\x01' | b'\x9a\x00\x00\x00\x01' | b'\x9b\x00\x00\x00\x00\x00\x00\x00\x01'
<ah2>     ::= b'\x82' | b'\x98\x02' | b'\x99\x00\x02' | b'\x9a\x00\x00\x00\x02' | b'\x9b\x00\x00\x00\x00\x00\x00\x00\x02'
<ah3>     ::= b'\x83' | b'\x98\x03' | b'\x99\x00\x03' | b'\x9a\x00\x00\x00\x03' | b'\x9b\x00\x00\x00\x00\x00\x00\x00\x03'
<ah4>     ::= b'\x84' | b'\x98\x04' | b'\x99\x00\x04' | b'\x9a\x00\x00\x00\x04' | b'\x9b\x00\x00\x00\x00\x00\x00\x00\x04'
<mh0>     ::= b'\xa0' | b'\xb8\x00' | b'\xb9\x00\x00' | b'\xba\x00\x00\x00\x00' | b'\xbb\x00\x00\x00\x00\x00\x00\x00\x00'
<mh1>     ::= b'\xa1' | b'\xb8\x01' | b'\xb9\x00\x01' | b'\xba\x00\x00\x00\x01' | b'\xbb\x00\x00\x00\x00\x00\x00\x00\x01'
<mh2>     ::= b'\xa2' | b'\xb8\x02' | b'\xb9\x00\x02' | b'\xba\x00\x00\x00\x02' | b'\xbb\x00\x00\x00\x00\x00\x00\x00\x02'
<mh3>     ::= b'\xa3' | b'\xb8\x03' | b'\xb9\x00\x03' | b'\xba\x00\x00\x00\x03' | b'\xbb\x00\x00\x00\x00\x00\x00\x00\x03'
<mh4>     ::= b'\xa4' | b'\xb8\x04' | b'\xb9\x00\x04' | b'\xba\x00\x00\x00\x04' | b'\xbb\x00\x00\x00\x00\x00\x00\x00\x04'

# The long array of specs/cbor.fan beyond four items: 5 to 200 unsigned integers in the initial
# byte, after a four-byte count.
<long>    ::= b'\x9a' <long_len> <long_items>
<long_len> ::= <b4>
<long_items> ::= <tiny>{5,200}
<tiny>    ::= rb'[\x00-\x17]'
where forall <a> in <long>: bytes(<a>.<long_len>) == len(bytes(<a>.<long_items>)).to_bytes(4, 'big')

# The keys of each map are distinct data items (`distinct_keys` decodes them).
where distinct_keys(<start>)

# ---------------------------------------------------------------- tags
# Major type 6: the tag number in each width that can hold it, then the tagged content.
<tag1> ::= <th_any> <item2> | <tag_decimal> | <tag_fixed>
<tag2>    ::= <tag_fixed> | <tag_decimal> | <th_any> <item3>
<tag3>    ::= <tag_fixed> | <tag_decimal> | <th_any> <item4>
<tag4>    ::= <tag_fixed> | <th_any> <scalar>
<tag_fixed> ::= <th0> <datetime> | <th1> <epoch> | <bignum> | <th24> <embedded> | <th32> <uri>
<th_any> ::= <byte>{1,9}

# Tag 0: an RFC 3339 date-time, 20 characters with Z, 24 with milliseconds and Z, 25 with a
# numeric offset.
<datetime> ::= b'\x74' <date> <time> b'Z' | b'\x78\x18' <date> <time> rb'\.[0-9]{3}' b'Z' | b'\x78\x19' <date> <time> <offset>
<date>    ::= rb'[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|1[0-9]|2[0-8])'
<time>    ::= rb'T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]'
<offset>  ::= rb'[+\-]([01][0-9]|2[0-3]):[0-5][0-9]'
# Tag 1: seconds since the epoch, an integer or a float.
<epoch>   ::= <uint> | <nint> | <float>
# Tags 2 and 3: an unsigned or negative bignum, a byte string.
<bignum>  ::= <th2> <bytes> | <th3> <bytes>
# Tags 4 and 5: a decimal fraction or bigfloat, [exponent, mantissa].
<tag_decimal> ::= <th4> <ah2> <exponent> <mantissa> | <th5> <ah2> <exponent> <mantissa>
<exponent> ::= <uint> | <nint>
<mantissa> ::= <uint> | <nint> | <bignum>
# Tag 24: a byte string holding one encoded data item, here a scalar.
<embedded> ::= b'\x58' <emb_len> <scalar>
<emb_len> ::= <b1>
where forall <e> in <embedded>: bytes(<e>.<emb_len>) == len(bytes(<e>.<scalar>)).to_bytes(1, 'big')
# Tag 32: a URI, a text string.
<uri>     ::= <uri_len> <uri_body>
<uri_len> ::= rb'[\x73-\x77]'
<uri_body> ::= b'http://example.org/' <uri_char>{0,4}
<uri_char> ::= rb'[a-z0-9]'
where forall <u> in <uri>: bytes(<u>.<uri_len>) == bytes([0x60 + len(bytes(<u>.<uri_body>))])

<th0>     ::= b'\xc0' | b'\xd8\x00' | b'\xd9\x00\x00' | b'\xda\x00\x00\x00\x00' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x00'
<th1>     ::= b'\xc1' | b'\xd8\x01' | b'\xd9\x00\x01' | b'\xda\x00\x00\x00\x01' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x01'
<th2>     ::= b'\xc2' | b'\xd8\x02' | b'\xd9\x00\x02' | b'\xda\x00\x00\x00\x02' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x02'
<th3>     ::= b'\xc3' | b'\xd8\x03' | b'\xd9\x00\x03' | b'\xda\x00\x00\x00\x03' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x03'
<th4>     ::= b'\xc4' | b'\xd8\x04' | b'\xd9\x00\x04' | b'\xda\x00\x00\x00\x04' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x04'
<th5>     ::= b'\xc5' | b'\xd8\x05' | b'\xd9\x00\x05' | b'\xda\x00\x00\x00\x05' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x05'
<th21>    ::= b'\xd5' | b'\xd8\x15' | b'\xd9\x00\x15' | b'\xda\x00\x00\x00\x15' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x15'
<th22>    ::= b'\xd6' | b'\xd8\x16' | b'\xd9\x00\x16' | b'\xda\x00\x00\x00\x16' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x16'
<th23>    ::= b'\xd7' | b'\xd8\x17' | b'\xd9\x00\x17' | b'\xda\x00\x00\x00\x17' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x17'
<th24>    ::= b'\xd8\x18' | b'\xd9\x00\x18' | b'\xda\x00\x00\x00\x18' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x18'
<th32>    ::= b'\xd8\x20' | b'\xd9\x00\x20' | b'\xda\x00\x00\x00\x20' | b'\xdb\x00\x00\x00\x00\x00\x00\x00\x20'
<th55799> ::= b'\xd9\xd9\xf7' | b'\xda\x00\x00\xd9\xf7' | b'\xdb\x00\x00\x00\x00\x00\x00\xd9\xf7'


where bytes(<th_any>) in [b'\xd9\xd9\xf7', b'\xda\x00\x00\xd9\xf7', b'\xdb\x00\x00\x00\x00\x00\x00\xd9\xf7', b'\xd7', b'\xd8\x17', b'\xd9\x00\x17', b'\xda\x00\x00\x00\x17', b'\xdb\x00\x00\x00\x00\x00\x00\x00\x17', b'\xd6', b'\xd8\x16', b'\xd9\x00\x16', b'\xda\x00\x00\x00\x16', b'\xdb\x00\x00\x00\x00\x00\x00\x00\x16', b'\xd5', b'\xd8\x15', b'\xd9\x00\x15', b'\xda\x00\x00\x00\x15', b'\xdb\x00\x00\x00\x00\x00\x00\x00\x15']

def _argument(raw, i):
    """The argument of the head at raw[i] and the index after it."""
    info = raw[i] & 0x1F
    if info < 24:
        return info, i + 1
    width = 1 << (info - 24)
    return int.from_bytes(raw[i + 1:i + 1 + width], 'big'), i + 1 + width


def _key(raw):
    """A map key (integer, byte or text string) as a comparable data item; the raw bytes for a
    key whose lengths do not frame it yet (a tree under construction)."""
    major = raw[0] >> 5
    try:
        if major in (0, 1):
            value, _ = _argument(raw, 0)
            return ('int', value if major == 0 else -1 - value)
        if raw[0] & 0x1F == 31:  # indefinite: the concatenated chunks
            content, i = b'', 1
            while raw[i] != 0xFF:
                length, i = _argument(raw, i)
                content, i = content + raw[i:i + length], i + length
        else:
            length, i = _argument(raw, 0)
            content = raw[i:i + length]
    except (IndexError, OverflowError):
        return ('raw', raw)
    return (major, content)


def distinct_keys(tree):
    """Whether the keys of every map in the tree are distinct (a pair still without its key,
    as in a tree under construction, is skipped)."""
    stack = [tree]
    while stack:
        node = stack.pop()
        stack.extend(node.children)
        if str(node.symbol).startswith('<map'):
            keys = [_key(bytes(pair.children[0])) for pair in node.children
                    if str(pair.symbol).startswith('<pair') and pair.children
                    and bytes(pair.children[0])]
            if len(set(keys)) != len(keys):
                return False
    return True
