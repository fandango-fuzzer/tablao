# TGA with every image type stb_image reads: colour-mapped (1), true-colour (2) and grayscale
# (3), each raw or run-length (9, 10, 11); colour maps of 256 entries at 16 or 24 bits;
# true-colour at 16, 24 or 32 bits and grayscale at 8; both origins (image-descriptor bit 5);
# an image ID of up to 4 bytes; an alpha attribute for 32-bit true-colour; and images of 1 to
# 16 pixels each way (run-length images up to 4). Run-length packets mix raw and repeated runs,
# no run crossing a scanline.
# TGA 2.0 fields: https://www.gamers.org/dEngine/quake3/TGA.txt
<start> ::= <id_length> <colourmap_type> <image_type> <cmap_first> <cmap_length> <cmap_entry_size> <x_origin> <y_origin> <width> <height> <pixel_depth> <descriptor> <image_id> <colour_map> <pixels>

<id_length>       ::= <byte>
<colourmap_type>  ::= <byte>
# Image types by kind, each raw or run-length: colour-mapped (1, 9), true-colour (2, 10),
# grayscale (3, 11).
<image_type>      ::= <colour_mapped> | <true_colour> | <grayscale>
<colour_mapped> ::= <byte>
<true_colour> ::= <byte>
<grayscale> ::= <byte>
<cmap_first>      ::= b'\x00\x00'
<cmap_length>     ::= <byte> <byte>
<cmap_entry_size> ::= <byte>
<x_origin>        ::= b'\x00\x00'
<y_origin>        ::= b'\x00\x00'
<width>           ::= <byte> <byte>
<height>          ::= <byte> <byte>
<pixel_depth> ::= <byte>
# Image-descriptor byte: the low four bits are the alpha-channel depth (0, or 8 for a 32-bit
# true-colour image), bit 5 the origin (0 bottom-left, 1 top-left).
<descriptor> ::= <byte>
<image_id>        ::= <byte>{0,4}
<colour_map>      ::= <byte>*
<pixels>          ::= <byte>+

# Colour-mapped images (types 1 and 9) have colour-map type 1, a 256-entry colour map at 16 or
# 24 bits and an 8-bit index, so every index is in range; the other types have colour-map type
# 0 and no map.
where bytes(<colourmap_type>) == (b'\x01' if bytes(<image_type>) in (b'\x01', b'\x09') else b'\x00')
where bytes(<cmap_length>) == (b'\x00\x01' if bytes(<image_type>) in (b'\x01', b'\x09') else b'\x00\x00')
where (bytes(<cmap_entry_size>) != b'\x00') if bytes(<image_type>) in (b'\x01', b'\x09') else (bytes(<cmap_entry_size>) == b'\x00')
where len(bytes(<colour_map>)) == ((256 * tga_sample_bytes(bytes(<cmap_entry_size>)[0])) if bytes(<image_type>) in (b'\x01', b'\x09') else 0)

# The pixel depth is 16, 24 or 32 for true-colour and 8 otherwise (the index size for a
# colour-mapped image).
where (bytes(<pixel_depth>) != b'\x08') if bytes(<image_type>) in (b'\x02', b'\x0a') else (bytes(<pixel_depth>) == b'\x08')
where (bytes(<descriptor>)[0] & 0x0f == 0) if not (bytes(<image_type>) in (b'\x02', b'\x0a') and bytes(<pixel_depth>) == b'\x20') else True

# The ID length byte counts the image ID's bytes (0 to 4).
where int.from_bytes(bytes(<id_length>), 'little') <= 4
where len(bytes(<image_id>)) == int.from_bytes(bytes(<id_length>), 'little')

# Raw and colour-mapped images are 1 to 16 pixels each way; run-length images are bounded to 1
# to 4 pixels each way, so the search for a packet stream of the exact width stays fast.
where int.from_bytes(bytes(<width>), 'little') >= 1
where int.from_bytes(bytes(<width>), 'little') <= (4 if bytes(<image_type>) in (b'\x09', b'\x0a', b'\x0b') else 16)
where int.from_bytes(bytes(<height>), 'little') >= 1
where int.from_bytes(bytes(<height>), 'little') <= (4 if bytes(<image_type>) in (b'\x09', b'\x0a', b'\x0b') else 16)

# Raw images (types 1, 2, 3) store width x height pixels of one sample size; run-length images
# (types 9, 10, 11) store a packet stream whose raw and repeated runs fill each scanline in
# turn, no run crossing a scanline boundary (TGA 2.0). `tga_rle_rows` reads the stream back to
# the pixels filled per scanline.
where (len(bytes(<pixels>)) == int.from_bytes(bytes(<width>), 'little') * int.from_bytes(bytes(<height>), 'little') * tga_sample_bytes(bytes(<pixel_depth>)[0])) if bytes(<image_type>) in (b'\x01', b'\x02', b'\x03') else (tga_rle_rows(bytes(<pixels>), tga_sample_bytes(bytes(<pixel_depth>)[0]), int.from_bytes(bytes(<width>), 'little')) == [int.from_bytes(bytes(<width>), 'little')] * int.from_bytes(bytes(<height>), 'little'))


where bytes(<pixel_depth>) == b'\x08' or bytes(<pixel_depth>) == b'\x10' or bytes(<pixel_depth>) == b'\x18' or bytes(<pixel_depth>) == b' '

where bytes(<cmap_entry_size>) == b'\x00' or bytes(<cmap_entry_size>) == b'\x10' or bytes(<cmap_entry_size>) == b'\x18'

where bytes(<colour_mapped>) == b'\x01' or bytes(<colour_mapped>) == b'\t'

where bytes(<true_colour>) == b'\x02' or bytes(<true_colour>) == b'\n'

where bytes(<grayscale>) == b'\x03' or bytes(<grayscale>) == b'\x0b'

where bytes(<descriptor>) == b'\x00' or bytes(<descriptor>) == b' ' or bytes(<descriptor>) == b'\x08' or bytes(<descriptor>) == b'('

def tga_sample_bytes(depth):
    """Bytes per stored sample for a pixel or colour-map entry depth (16 bits round up to 2)."""
    return (depth + 7) // 8


def tga_rle_rows(stream, sample_bytes, width):
    """Pixels per scanline of a TGA run-length packet stream, or None if it is malformed.

    Each packet starts with a header byte: the high bit marks a repeated run (one sample
    follows, repeated count+1 times), otherwise a raw run (count+1 samples follow); the low
    seven bits are count. No run crosses a scanline (TGA 2.0), so a packet that would overrun
    the current line of `width` pixels is rejected; a line closes exactly when it reaches
    `width`. The stream must end exactly at a packet boundary, at the end of a line.
    """
    widths, line, i = [], 0, 0
    while i < len(stream):
        header = stream[i]
        i += 1
        count = (header & 0x7F) + 1
        i += sample_bytes if header & 0x80 else count * sample_bytes
        if i > len(stream):
            return None
        line += count
        if line > width:
            return None
        if line == width:
            widths.append(line)
            line = 0
    return widths if i == len(stream) and line == 0 else None
