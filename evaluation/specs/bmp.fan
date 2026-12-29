# BMP, a bounded valid subset: 1x1 images of five bit counts with a two-entry colour table.
# Each colour-table entry (RGBQUAD) is blue, green, red and a reserved byte that must be zero:
# https://learn.microsoft.com/en-us/windows/win32/api/wingdi/ns-wingdi-rgbquad
<start> ::= <fileheader> <infoheader> <palette> <pixels>

<fileheader> ::= b'BM' b'\x42\x00\x00\x00' b'\x00\x00\x00\x00' b'\x3e\x00\x00\x00'

<infoheader> ::= b'\x28\x00\x00\x00' b'\x01\x00\x00\x00' b'\x01\x00\x00\x00' b'\x01\x00' <bitcount> b'\x00\x00\x00\x00' <sizeimage> b'\x00\x00\x00\x00' b'\x00\x00\x00\x00' b'\x02\x00\x00\x00' b'\x00\x00\x00\x00'
<bitcount>   ::= <byte> <byte>

<sizeimage>  ::= <byte> <byte> <byte> <byte>

<palette> ::= <bgra> <bgra>
<bgra>    ::= <byte> <byte> <byte> b'\x00'

<pixels> ::= b'\x00\x00\x00\x00'

where bytes(<bitcount>) in [b'\x01\x00', b'\x04\x00', b'\x08\x00', b'\x18\x00', b'\x20\x00']

where bytes(<sizeimage>) == len(bytes(<pixels>)).to_bytes(4, 'little')
