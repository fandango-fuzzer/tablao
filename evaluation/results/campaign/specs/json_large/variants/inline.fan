# JSON text (RFC 8259), a large bounded valid subset (parser cJSON 1.7.18).
#
# The subset covers every JSON value kind at the top and inside containers, objects and arrays
# nested four deep, strings with every escape form and with raw non-ASCII UTF-8, and numbers
# with signs, fractions and exponents. JSON has no length, offset or checksum fields, so the
# language is the grammar alone and there is nothing to construct.
#
# Bounds of the subset (all enforced by the grammar itself):
#   - container nesting depth <= 4 (a top-level container counts as depth 1); a container at
#     depth 4 holds scalars only;
#   - at most 4 members or elements in a container at depth 1, 3 at depths 2 and 3, 2 at depth
#     4; object member names are strings and may repeat (RFC 8259 s4: names SHOULD be unique);
#   - strings hold 0 to 8 characters. A character is a raw printable ASCII character other
#     than '"' and '\', a raw non-ASCII character in well-formed UTF-8 (any scalar value from
#     U+0080 to U+10FFFF), a short escape (\" \\ \/ \b \f \n \r \t), a \uXXXX escape outside
#     the surrogate range (hex digits in either case), or a surrogate pair \uD8xx\uDCxx, which
#     counts as one character. No unpaired surrogate is generated (RFC 8259 s8.2, I-JSON RFC
#     7493 s2.1);
#   - numbers: optional '-', integer part '0' or 1 to 12 digits without a leading zero
#     (beyond the C int range, where cJSON saturates its integer view), optional fraction of 1
#     to 6 digits, optional exponent of 1 to 3 digits with optional sign; at most 25
#     characters, inside cJSON's 63-character number buffer;
#   - insignificant whitespace is 0 to 2 of space, tab, LF and CR wherever RFC 8259 allows it;
#   - no byte order mark, no NaN or Infinity, no comments.
#
# Lexical tokens (non-ASCII characters, escapes, number parts) are single regex terminals: one
# derivation node per token. Fandango matches a regex terminal with one greedy re.match, and
# each of these ends where its context needs (a number part before '.', 'e', a delimiter or
# whitespace; a fixed-width escape or UTF-8 sequence).

<start>    ::= <ws> <top> <ws>
<top>      ::= <object1> | <array1> | <string> | <number> | <literal>

# Depth 1: top-level containers, up to 4 members or elements.
<object1>  ::= b'{' <ws> b'}' | b'{' <member1> (b',' <member1>){0,3} b'}'
<member1>  ::= <ws> <string> <ws> b':' <ws> <value2> <ws>
<array1>   ::= b'[' <ws> b']' | b'[' <element1> (b',' <element1>){0,3} b']'
<element1> ::= <ws> <value2> <ws>

# Depth 2: up to 3 members or elements.
<value2>   ::= <object2> | <array2> | <string> | <number> | <literal>
<object2>  ::= b'{' <ws> b'}' | b'{' <member2> (b',' <member2>){0,2} b'}'
<member2>  ::= <ws> <string> <ws> b':' <ws> <value3> <ws>
<array2>   ::= b'[' <ws> b']' | b'[' <element2> (b',' <element2>){0,2} b']'
<element2> ::= <ws> <value3> <ws>

# Depth 3: up to 3 members or elements.
<value3>   ::= <object3> | <array3> | <string> | <number> | <literal>
<object3>  ::= b'{' <ws> b'}' | b'{' <member3> (b',' <member3>){0,2} b'}'
<member3>  ::= <ws> <string> <ws> b':' <ws> <value4> <ws>
<array3>   ::= b'[' <ws> b']' | b'[' <element3> (b',' <element3>){0,2} b']'
<element3> ::= <ws> <value4> <ws>

# Depth 4: up to 2 members or elements, scalars only.
<value4>   ::= <object4> | <array4> | <string> | <number> | <literal>
<object4>  ::= b'{' <ws> b'}' | b'{' <member4> (b',' <member4>){0,1} b'}'
<member4>  ::= <ws> <string> <ws> b':' <ws> <scalar> <ws>
<array4>   ::= b'[' <ws> b']' | b'[' <element4> (b',' <element4>){0,1} b']'
<element4> ::= <ws> <scalar> <ws>
<scalar>   ::= <string> | <number> | <literal>

# Strings.
<string>   ::= b'"' <char>{0,8} b'"'
<char>     ::= <unescaped> | <utf8> | <escape>
<unescaped> ::= rb'[\x20\x21\x23-\x5b\x5d-\x7e]'
<utf8>     ::= rb'[\xc2-\xdf][\x80-\xbf]' | rb'\xe0[\xa0-\xbf][\x80-\xbf]' | rb'[\xe1-\xec\xee\xef][\x80-\xbf][\x80-\xbf]' | rb'\xed[\x80-\x9f][\x80-\xbf]' | rb'\xf0[\x90-\xbf][\x80-\xbf][\x80-\xbf]' | rb'[\xf1-\xf3][\x80-\xbf][\x80-\xbf][\x80-\xbf]' | rb'\xf4[\x80-\x8f][\x80-\xbf][\x80-\xbf]'
<escape>   ::= <short> | <bmp> | <pair>
<short>    ::= b'\\"' | b'\\\\' | b'\\/' | b'\\b' | b'\\f' | b'\\n' | b'\\r' | b'\\t'
<bmp>      ::= rb'\\u([0-9a-cA-CeEfF][0-9a-fA-F]{3}|[dD][0-7][0-9a-fA-F]{2})'
<pair>     ::= rb'\\u[dD][89abAB][0-9a-fA-F]{2}\\u[dD][c-fC-F][0-9a-fA-F]{2}'

# Numbers.
<number>   ::= <int> | <int> <frac> | <int> <exp> | <int> <frac> <exp>
<int>      ::= rb'-?(0|[1-9][0-9]{0,11})'
<frac>     ::= rb'\.[0-9]{1,6}'
<exp>      ::= rb'[eE][+\-]?[0-9]{1,3}'

<literal> ::= <literal_v0> | <literal_v1> | <literal_v2>
<literal_v0> ::= b'true'
<literal_v1> ::= b'false'
<literal_v2> ::= b'null'

<ws>       ::= <wsc>{0,2}
<wsc>      ::= b' ' | b'\t' | b'\n' | b'\r'
