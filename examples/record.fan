# A small binary record: three kinds, an optional packing, a length and a checksum.
import zlib

<start>    ::= <record>
<record>   ::= <magic> <kind> <packed> <length> <payload> <checksum>
<magic>    ::= b"REC"
<kind>     ::= b"\x00" | b"\x01" | b"\x02"
<packed>   ::= b"\x00" | b"\x01"
<length>   ::= <byte>
<payload>  ::= <byte>*
<checksum> ::= <byte>{4}
<byte>     ::= rb"[\x00-\xff]"

where bytes(<length>) == bytes([len(bytes(<payload>))])
where bytes(<checksum>) == zlib.crc32(bytes(<payload>)).to_bytes(4, "big")
# Records of kind 2 cannot be packed.
where bytes(<kind>) != b"\x02" or bytes(<packed>) == b"\x00"
