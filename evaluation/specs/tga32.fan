# A 2x2 image with both origins and absent/present image ID. RLE packets cover one row each.
<start> ::= <id_length> b'\x00' <imagetype> b'\x00\x00\x00\x00\x00' b'\x00\x00' b'\x00\x00' b'\x02\x00' b'\x02\x00' <depth> <descriptor> <image_id> <row1_header> <row1_pixels> <row2_header> <row2_pixels>

<id_length> ::= b'\x00' | b'\x04'
<image_id> ::= b'' | b'TEST'
<imagetype> ::= b'\x02' | b'\x03' | b'\x0a' | b'\x0b'
<row1_header> ::= b'' | b'\x81'
<row2_header> ::= b'' | b'\x81'
<depth> ::= b'\x08' | b'\x10' | b'\x18' | b'\x20'
# Image descriptor bit 5 selects bottom-left or top-left origin (TGA 2.0, field 5.6).
<descriptor> ::= b'\x00' | b'\x20'
<row1_pixels> ::= <byte>{1,8}
<row2_pixels> ::= <byte>{1,8}

# The image ID length in byte zero equals the ID field's length (TGA 2.0, fields 5.1 and 5.2).
where bytes(<id_length>)[0] == len(bytes(<image_id>))
# Grayscale types (3, 11) are 8-bit and colour types (2, 10) are 16/24/32-bit; the run-length
# types (10, 11) put one packet header before each row, which then holds one pixel.
where (bytes(<imagetype>) in (b'\x03', b'\x0b')) == (bytes(<depth>) == b'\x08')
where bytes(<row1_header>) == bytes(<row2_header>)
where (bytes(<row1_header>) == b'\x81') == (bytes(<imagetype>) in (b'\x0a', b'\x0b'))
where len(bytes(<row1_pixels>)) == (1 if bytes(<row1_header>) else 2) * bytes(<depth>)[0] // 8
where len(bytes(<row2_pixels>)) == len(bytes(<row1_pixels>))
