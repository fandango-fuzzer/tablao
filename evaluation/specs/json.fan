# JSON text (RFC 8259), bounded valid subset.
#
# Bounds of the subset (all enforced by the grammar itself):
#   - container nesting depth <= 2: a top-level object/array holds values whose containers
#     (<object1>/<array1>) hold scalars only;
#   - at most 4 members/elements in a top-level container, at most 3 in a nested one;
#   - strings hold 0..6 characters; raw characters are printable ASCII only (U+0020..U+007E
#     minus '"' and '\'); every other code point is written as an escape. Escapes cover the
#     eight short forms, \uXXXX outside the surrogate range, and a \uD8xx\uDCxx surrogate pair.
#     No unpaired surrogate is generated (RFC 8259 s8.2 / I-JSON RFC 7493 s2.1);
#   - numbers: optional '-', integer part '0' or 1..6 digits without a leading zero, optional
#     fraction of 1..4 digits, optional exponent of 1..3 digits with optional sign (<= 17 chars,
#     well inside cJSON's 63-character number buffer);
#   - insignificant whitespace is 0..2 of space, tab, LF, CR wherever RFC 8259 allows it;
#   - no byte order mark, no NaN/Infinity, no comments.
# JSON has no size/offset/checksum fields, so there is nothing to construct: the constraint
# below only partitions the grammar's language into classes.

<start>    ::= <ws> <top> <ws>
<top>      ::= <object> | <array> | <string> | <number> | <literal>

# Depth 1: top-level containers.
<object>   ::= b'{' <ws> b'}' | b'{' <member> (b',' <member>){0,3} b'}'
<member>   ::= <ws> <string> <ws> b':' <ws> <value1> <ws>
<array>    ::= b'[' <ws> b']' | b'[' <element> (b',' <element>){0,3} b']'
<element>  ::= <ws> <value1> <ws>

# Depth 2: nested containers hold scalars only.
<value1>   ::= <object1> | <array1> | <string> | <number> | <literal>
<object1>  ::= b'{' <ws> b'}' | b'{' <member1> (b',' <member1>){0,2} b'}'
<member1>  ::= <ws> <string> <ws> b':' <ws> <value2> <ws>
<array1>   ::= b'[' <ws> b']' | b'[' <element1> (b',' <element1>){0,2} b']'
<element1> ::= <ws> <value2> <ws>
<value2>   ::= <string> | <number> | <literal>

<string>   ::= b'"' <char>{0,6} b'"'
<char>     ::= <unescaped> | <escape>
<unescaped> ::= rb'[\x20\x21\x23-\x5b\x5d-\x7e]'
<escape>   ::= b'\\' <short> | b'\\u' <bmp> | b'\\u' <high> b'\\u' <low>
<short>    ::= b'"' | b'\\' | b'/' | b'b' | b'f' | b'n' | b'r' | b't'
<bmp>      ::= rb'[0-9a-cA-CeEfF]' <hex> <hex> <hex> | rb'[dD]' rb'[0-7]' <hex> <hex>
<high>     ::= rb'[dD]' rb'[89abAB]' <hex> <hex>
<low>      ::= rb'[dD]' rb'[c-fC-F]' <hex> <hex>
<hex>      ::= rb'[0-9a-fA-F]'

<number>   ::= <int> <frac>? <exp>?
<int>      ::= b'-'? <uint>
<uint>     ::= b'0' | rb'[1-9]' <digit>{0,5}
<frac>     ::= b'.' <digit>{1,4}
<exp>      ::= rb'[eE]' rb'[+-]'? <digit>{1,3}
<digit>    ::= rb'[0-9]'

<literal>  ::= b'true' | b'false' | b'null'

<ws>       ::= <wsc>{0,2}
<wsc>      ::= b' ' | b'\t' | b'\n' | b'\r'
