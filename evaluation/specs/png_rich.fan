# PNG with every legal pairing of colour type and bit depth: images of 1 to 4 pixels each way,
# not interlaced, with a filter type per scanline, a palette for indexed colour, the forms of
# tRNS the standard allows per colour type, and optional gAMA, sRGB, pHYs and tEXt chunks. With
# sRGB, a gAMA chunk holds the sRGB value 45455, the only one the standard allows (11.3.2.5).
# Chunk layouts and ordering rules: https://www.w3.org/TR/png-3/
<start> ::= <signature> <ihdr> <gama>? <srgb>? <palette> <colour_key> <alpha_table> <phys>? <text>? <idat> <iend>
<signature> ::= b'\x89PNG\r\n\x1a\n'

<ihdr>        ::= <ihdr_len> b'IHDR' <ihdr_data> <ihdr_crc>
<ihdr_len>    ::= <u4>
<ihdr_data>   ::= <width> <height> <bit_depth> <colour_type> <compression> <filter_method> <interlace>
<width>       ::= <u4>
<height>      ::= <u4>
<bit_depth>   ::= b'\x01' | b'\x02' | b'\x04' | b'\x08' | b'\x10'
<colour_type> ::= b'\x00' | b'\x02' | b'\x03' | b'\x04' | b'\x06'
<compression> ::= b'\x00'
<filter_method> ::= b'\x00'
<interlace>   ::= b'\x00'
<ihdr_crc>    ::= <u4>
where <ihdr_len> == len(bytes(<ihdr_data>)).to_bytes(4, 'big')
where <ihdr_crc> == zlib.crc32(b'IHDR' + bytes(<ihdr_data>)).to_bytes(4, 'big')
where int.from_bytes(bytes(<width>), 'big') >= 1
where int.from_bytes(bytes(<width>), 'big') <= 4
where int.from_bytes(bytes(<height>), 'big') >= 1
where int.from_bytes(bytes(<height>), 'big') <= 4
# Greyscale allows depths 1 to 16, indexed colour 1 to 8, the other colour types 8 and 16.
where bytes(<bit_depth>)[0] in {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}[bytes(<colour_type>)[0]]

# Image gamma times 100000, positive and below 2^31.
<gama>      ::= <gama_len> b'gAMA' <gamma> <gama_crc>
<gama_len>  ::= <u4>
<gamma>     ::= <u4>
<gama_crc>  ::= <u4>
where <gama_len> == len(bytes(<gamma>)).to_bytes(4, 'big')
where <gama_crc> == zlib.crc32(b'gAMA' + bytes(<gamma>)).to_bytes(4, 'big')
where int.from_bytes(bytes(<gamma>), 'big') >= 1
where int.from_bytes(bytes(<gamma>), 'big') <= 2147483647

# Standard RGB colour space with a rendering intent from 0 to 3.
<srgb>      ::= <srgb_len> b'sRGB' <rendering_intent> <srgb_crc>
<srgb_len>  ::= <u4>
<rendering_intent> ::= <byte>
<srgb_crc>  ::= <u4>
where <srgb_len> == len(bytes(<rendering_intent>)).to_bytes(4, 'big')
where <srgb_crc> == zlib.crc32(b'sRGB' + bytes(<rendering_intent>)).to_bytes(4, 'big')
where int.from_bytes(bytes(<rendering_intent>), 'big') <= 3
# Table 17: an image with sRGB has the gamma of sRGB, 45455, if it has a gAMA chunk at all (the
# constraint holds vacuously without either chunk).
where (int.from_bytes(bytes(<gamma>), 'big') == 45455) if bytes(<srgb>) else True

# Indexed colour needs a palette, here with one entry per index value; greyscale images have no
# palette; truecolour images may carry a suggested palette of up to 256 entries.
<palette>   ::= <plte>?
<plte>      ::= <plte_len> b'PLTE' <plte_data> <plte_crc>
<plte_len>  ::= <u4>
<plte_data> ::= <rgb>{1,256}
<rgb>       ::= <byte> <byte> <byte>
<plte_crc>  ::= <u4>
where <plte_len> == len(bytes(<plte_data>)).to_bytes(4, 'big')
where <plte_crc> == zlib.crc32(b'PLTE' + bytes(<plte_data>)).to_bytes(4, 'big')
where (len(bytes(<palette>)) > 0) if bytes(<colour_type>) == b'\x03' else ((len(bytes(<palette>)) == 0) if bytes(<colour_type>) in (b'\x00', b'\x04') else True)
where (len(bytes(<plte_data>)) == 3 * 2 ** bytes(<bit_depth>)[0]) if bytes(<colour_type>) == b'\x03' else True

# tRNS takes one of two forms. Greyscale and truecolour images may name a transparent colour,
# one two-byte sample per channel below 2^depth; indexed images may give alpha values for
# the first palette entries. Colour types with an alpha channel have no tRNS chunk.
<colour_key>  ::= <key_chunk>?
<key_chunk>   ::= <key_len> b'tRNS' <key_samples> <key_crc>
<key_len>     ::= <u4>
<key_samples> ::= <sample>{1,3}
<sample>      ::= <byte> <byte>
<key_crc>     ::= <u4>
where <key_len> == len(bytes(<key_samples>)).to_bytes(4, 'big')
where <key_crc> == zlib.crc32(b'tRNS' + bytes(<key_samples>)).to_bytes(4, 'big')
where (len(bytes(<colour_key>)) == 0) if bytes(<colour_type>) not in (b'\x00', b'\x02') else True
where len(bytes(<key_samples>)) == (2 if bytes(<colour_type>) == b'\x00' else 6)
where int.from_bytes(bytes(<sample>), 'big') < 2 ** bytes(<bit_depth>)[0]

<alpha_table> ::= <alpha_chunk>?
<alpha_chunk> ::= <alpha_len> b'tRNS' <alphas> <alpha_crc>
<alpha_len>   ::= <u4>
<alphas>      ::= <byte>{1,256}
<alpha_crc>   ::= <u4>
where <alpha_len> == len(bytes(<alphas>)).to_bytes(4, 'big')
where <alpha_crc> == zlib.crc32(b'tRNS' + bytes(<alphas>)).to_bytes(4, 'big')
where (len(bytes(<alpha_table>)) == 0) if bytes(<colour_type>) != b'\x03' else True
where len(bytes(<alphas>)) <= 2 ** bytes(<bit_depth>)[0]

# Physical pixel dimensions: pixels per unit on each axis below 2^31, unit unknown (0) or
# metre (1).
<phys>      ::= <phys_len> b'pHYs' <phys_data> <phys_crc>
<phys_len>  ::= <u4>
<phys_data> ::= <ppu_x> <ppu_y> <unit>
<ppu_x>     ::= <u4>
<ppu_y>     ::= <u4>
<unit>      ::= <byte>
<phys_crc>  ::= <u4>
where <phys_len> == len(bytes(<phys_data>)).to_bytes(4, 'big')
where <phys_crc> == zlib.crc32(b'pHYs' + bytes(<phys_data>)).to_bytes(4, 'big')
where int.from_bytes(bytes(<ppu_x>), 'big') <= 2147483647
where int.from_bytes(bytes(<ppu_y>), 'big') <= 2147483647
where int.from_bytes(bytes(<unit>), 'big') <= 1

# Up to 24 printable characters under a registered keyword (the bound of png_large.fan).
<text>      ::= <text_len> b'tEXt' <text_data> <text_crc>
<text_len>  ::= <u4>
<text_data> ::= <keyword> b'\x00' <text_string>
<keyword>   ::= b'Title' | b'Author' | b'Description' | b'Comment' | b'Software'
<text_string> ::= <text_char>{0,24}
<text_char> ::= rb'[\x20-\x7e]'
<text_crc>  ::= <u4>
where <text_len> == len(bytes(<text_data>)).to_bytes(4, 'big')
where <text_crc> == zlib.crc32(b'tEXt' + bytes(<text_data>)).to_bytes(4, 'big')

# One IDAT chunk holding the zlib stream of the filtered scanlines: one scanline per image
# row, each a filter type and the row's samples packed into whole bytes.
<idat>      ::= <idat_len> b'IDAT' <idat_data> <idat_crc>
<idat_len>  ::= <u4>
<idat_data> ::= rb'[\x00-\xff]*' := zlib.compress(bytes(<scanlines>))
<scanlines> ::= <scanline>{1,4} := zlib.decompress(bytes(<idat_data>))
<scanline>  ::= <filter_type> <row>
<filter_type> ::= b'\x00' | b'\x01' | b'\x02' | b'\x03' | b'\x04'
<row>       ::= <byte>{1,32}
<idat_crc>  ::= <u4>
where <idat_len> == len(bytes(<idat_data>)).to_bytes(4, 'big')
where <idat_crc> == zlib.crc32(b'IDAT' + bytes(<idat_data>)).to_bytes(4, 'big')

# A row holds width pixels of (1, 3, 1, 2, 4 samples by colour type) samples of the bit
# depth, rounded up to whole bytes; there are height scanlines.
where len(bytes(<row>)) == (int.from_bytes(bytes(<width>), 'big') * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[bytes(<colour_type>)[0]] * bytes(<bit_depth>)[0] + 7) // 8
where len(bytes(<scanlines>)) == int.from_bytes(bytes(<height>), 'big') * (1 + (int.from_bytes(bytes(<width>), 'big') * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[bytes(<colour_type>)[0]] * bytes(<bit_depth>)[0] + 7) // 8)

<iend> ::= b'\x00\x00\x00\x00' b'IEND' b'\xaeB`\x82'
<u4>   ::= <byte> <byte> <byte> <byte>

import zlib
