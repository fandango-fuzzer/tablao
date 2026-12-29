# PNG with every legal pairing of colour type and bit depth, with and without Adam7
# interlacing: images of 1 to 16 pixels each way, a filter type per scanline, a palette for
# indexed colour (one entry per index value, or one entry for an image of index 0 only) and
# suggested palettes of every size for truecolour, the ancillary chunks libspng reads before
# the image data (all but iCCP), a private ancillary chunk, and the zlib stream of the
# scanlines at any compression level, split over several IDAT chunks. The chunks appear in one
# fixed order, each at most once, except for up to three text chunks. The language keeps the
# rules of the PNG Third Edition that a lenient decoder does not check: pixels index only
# palette entries (11.2.2); with sRGB, gAMA and cHRM hold the sRGB values (Table 17); a used
# palette entry has a nonzero hIST frequency (11.3.4.2); sPLT entries come in decreasing order
# of frequency (11.3.4.4); each Exif directory has an entry (TIFF 6.0); and tIME is a calendar
# date and time (11.3.5.1).
# Chunk layouts and ordering rules: https://www.w3.org/TR/png-3/ and the PNG extensions
# (oFFs, eXIf): https://ftp-osl.osuosl.org/pub/libpng/documents/pngext-1.5.0.html
<start> ::= <signature> <ihdr> <colour_space>? <sbit>? <palette> <colour_key> <alpha_table> <background> <histogram> <phys>? <offs>? <splt>? <time>? <exif>? <private>? <text_chunk>{0,3} <idat_chunks> <iend>
<signature> ::= b'\x89PNG\r\n\x1a\n'

<ihdr>        ::= <ihdr_len> b'IHDR' <ihdr_data> <ihdr_crc>
<ihdr_len>    ::= <u4>
<ihdr_data>   ::= <width> <height> <bit_depth> <colour_type> <compression> <filter_method> <interlace>
<width>       ::= <u4>
<height>      ::= <u4>
<bit_depth> ::= <bit_depth_v0> | <bit_depth_v1> | <bit_depth_v2> | <bit_depth_v3> | <bit_depth_v4>
<bit_depth_v0> ::= b'\x01'
<bit_depth_v1> ::= b'\x02'
<bit_depth_v2> ::= b'\x04'
<bit_depth_v3> ::= b'\x08'
<bit_depth_v4> ::= b'\x10'
<colour_type> ::= <colour_type_v0> | <colour_type_v1> | <colour_type_v2> | <colour_type_v3> | <colour_type_v4>
<colour_type_v0> ::= b'\x00'
<colour_type_v1> ::= b'\x02'
<colour_type_v2> ::= b'\x03'
<colour_type_v3> ::= b'\x04'
<colour_type_v4> ::= b'\x06'
<compression> ::= b'\x00'
<filter_method> ::= b'\x00'
<interlace> ::= <interlace_v0> | <interlace_v1>
<interlace_v0> ::= b'\x00'
<interlace_v1> ::= b'\x01'
<ihdr_crc>    ::= <u4>
where <ihdr_len> == len(bytes(<ihdr_data>)).to_bytes(4, 'big')
where <ihdr_crc> == zlib.crc32(b'IHDR' + bytes(<ihdr_data>)).to_bytes(4, 'big')
where int.from_bytes(bytes(<width>), 'big') >= 1
where int.from_bytes(bytes(<width>), 'big') <= 16
where int.from_bytes(bytes(<height>), 'big') >= 1
where int.from_bytes(bytes(<height>), 'big') <= 16
# Greyscale allows depths 1 to 16, indexed colour 1 to 8, the other colour types 8 and 16.
where bytes(<bit_depth>)[0] in {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}[bytes(<colour_type>)[0]]

# Colour space chunks: chromaticities and gamma; or sRGB, with which a cHRM or gAMA chunk holds
# the sRGB values of Table 17 (fixed chunks here).
<colour_space> ::= <chrm> <gama>? | <gama> | <srgb_chrm>? <srgb_gama>? <srgb>
<srgb_chrm> ::= b'\x00\x00\x00\x20cHRM' b'\x00\x00\x7a\x26\x00\x00\x80\x84\x00\x00\xfa\x00\x00\x00\x80\xe8\x00\x00\x75\x30\x00\x00\xea\x60\x00\x00\x3a\x98\x00\x00\x17\x70' b'\x9c\xba\x51\x3c'
<srgb_gama> ::= b'\x00\x00\x00\x04gAMA' b'\x00\x00\xb1\x8f' b'\x0b\xfc\x61\x05'

# White point and primary chromaticities, each x or y coordinate times 100000.
<chrm>      ::= <chrm_len> b'cHRM' <chrm_data> <chrm_crc>
<chrm_len>  ::= <u4>
<chrm_data> ::= <white_x> <white_y> <red_x> <red_y> <green_x> <green_y> <blue_x> <blue_y>
<white_x>   ::= <u4>
<white_y>   ::= <u4>
<red_x>     ::= <u4>
<red_y>     ::= <u4>
<green_x>   ::= <u4>
<green_y>   ::= <u4>
<blue_x>    ::= <u4>
<blue_y>    ::= <u4>
<chrm_crc>  ::= <u4>
where <chrm_len> == len(bytes(<chrm_data>)).to_bytes(4, 'big')
where <chrm_crc> == zlib.crc32(b'cHRM' + bytes(<chrm_data>)).to_bytes(4, 'big')
where int.from_bytes(bytes(<white_x>), 'big') <= 100000
where int.from_bytes(bytes(<white_y>), 'big') <= 100000
where int.from_bytes(bytes(<red_x>), 'big') <= 100000
where int.from_bytes(bytes(<red_y>), 'big') <= 100000
where int.from_bytes(bytes(<green_x>), 'big') <= 100000
where int.from_bytes(bytes(<green_y>), 'big') <= 100000
where int.from_bytes(bytes(<blue_x>), 'big') <= 100000
where int.from_bytes(bytes(<blue_y>), 'big') <= 100000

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
<rendering_intent> ::= b'\x00' | b'\x01' | b'\x02' | b'\x03'
<srgb_crc>  ::= <u4>
where <srgb_len> == len(bytes(<rendering_intent>)).to_bytes(4, 'big')
where <srgb_crc> == zlib.crc32(b'sRGB' + bytes(<rendering_intent>)).to_bytes(4, 'big')

# Significant bits: one value per channel of the colour type (indexed colour: red, green and
# blue of the palette), each from 1 to the sample depth (8 for indexed colour).
<sbit>      ::= <sbit_len> b'sBIT' <sbit_data> <sbit_crc>
<sbit_len>  ::= <u4>
<sbit_data> ::= <significant_bits>{1,4}
<significant_bits> ::= <byte>
<sbit_crc>  ::= <u4>
where <sbit_len> == len(bytes(<sbit_data>)).to_bytes(4, 'big')
where <sbit_crc> == zlib.crc32(b'sBIT' + bytes(<sbit_data>)).to_bytes(4, 'big')
where len(bytes(<sbit_data>)) == {0: 1, 2: 3, 3: 3, 4: 2, 6: 4}[bytes(<colour_type>)[0]]
where int.from_bytes(bytes(<significant_bits>), 'big') >= 1
where int.from_bytes(bytes(<significant_bits>), 'big') <= (8 if bytes(<colour_type>) == b'\x03' else bytes(<bit_depth>)[0])

# Indexed colour has a palette with one entry per index value, or a palette of one entry and
# blank scanlines (below), so every pixel names a palette entry (11.2.2); greyscale images have
# no palette; truecolour images may carry a suggested palette of 1 to 256 entries.
<palette>   ::= <plte>? | <one_entry_plte>
<one_entry_plte> ::= b'\x00\x00\x00\x03' b'PLTE' <one_rgb> <one_crc>
<one_rgb>   ::= <rgb>
<one_crc>   ::= <u4>
<plte>      ::= <plte_len> b'PLTE' <plte_data> <plte_crc>
<plte_len>  ::= <u4>
<plte_data> ::= <rgb>{1,256}
<rgb>       ::= rb'[\x00-\xff]{3}'
<plte_crc>  ::= <u4>
where <plte_len> == len(bytes(<plte_data>)).to_bytes(4, 'big')
where <plte_crc> == zlib.crc32(b'PLTE' + bytes(<plte_data>)).to_bytes(4, 'big')
where <one_crc> == zlib.crc32(b'PLTE' + bytes(<one_rgb>)).to_bytes(4, 'big')
where (len(bytes(<palette>)) > 0) if bytes(<colour_type>) == b'\x03' else ((len(bytes(<palette>)) == 0) if bytes(<colour_type>) in (b'\x00', b'\x04') else True)
where (len(bytes(<plte_data>)) == 3 * 2 ** bytes(<bit_depth>)[0]) if bytes(<colour_type>) == b'\x03' else True

# tRNS takes one of two forms. Greyscale and truecolour images may name a transparent colour,
# one two-byte sample per channel below 2^depth; indexed images may give alpha values for
# the first palette entries, at most one per entry. Colour types with an alpha channel have no
# tRNS chunk.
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
where len(bytes(<alpha_table>)) <= (13 if one_entry(bytes(<colour_type>), bytes(<palette>)) else 268)

# Background colour: a grey sample (colour types 0 and 4), three samples (2 and 6), each below
# 2^depth, or the index of a palette entry (3); none with a one-entry palette.
<background>  ::= <bkgd>?
<bkgd>        ::= <bkgd_len> b'bKGD' <bkgd_data> <bkgd_crc>
<bkgd_len>    ::= <u4>
<bkgd_data>   ::= <bkgd_samples> <bkgd_index>
<bkgd_samples> ::= <sample>{0,3}
<bkgd_index>  ::= <palette_index>?
<palette_index> ::= <byte>
<bkgd_crc>    ::= <u4>
where <bkgd_len> == len(bytes(<bkgd_data>)).to_bytes(4, 'big')
where <bkgd_crc> == zlib.crc32(b'bKGD' + bytes(<bkgd_data>)).to_bytes(4, 'big')
where len(bytes(<bkgd_samples>)) == {0: 2, 2: 6, 3: 0, 4: 2, 6: 6}[bytes(<colour_type>)[0]]
where len(bytes(<bkgd_index>)) == (1 if bytes(<colour_type>) == b'\x03' else 0)
where int.from_bytes(bytes(<palette_index>), 'big') < 2 ** bytes(<bit_depth>)[0]
where len(bytes(<background>)) <= (0 if one_entry(bytes(<colour_type>), bytes(<palette>)) else 15)

# Palette histogram of an indexed image: one two-byte frequency per palette entry, nonzero here
# for every entry (the frequency of an entry the image uses shall be nonzero).
<histogram> ::= <hist>?
<hist>      ::= <hist_len> b'hIST' <frequencies> <hist_crc>
<hist_len>  ::= <u4>
<frequencies> ::= <frequency>{1,256}
<frequency> ::= <byte> <byte>
<hist_crc>  ::= <u4>
where <hist_len> == len(bytes(<frequencies>)).to_bytes(4, 'big')
where <hist_crc> == zlib.crc32(b'hIST' + bytes(<frequencies>)).to_bytes(4, 'big')
where (len(bytes(<histogram>)) == 0) if bytes(<colour_type>) != b'\x03' else True
where len(bytes(<frequencies>)) == 2 * palette_entries(bytes(<colour_type>), bytes(<palette>), bytes(<bit_depth>)[0])
where int.from_bytes(bytes(<frequency>), 'big') >= 1

# Physical pixel dimensions: pixels per unit on each axis below 2^31, unit unknown (0) or
# metre (1).
<phys>      ::= <phys_len> b'pHYs' <phys_data> <phys_crc>
<phys_len>  ::= <u4>
<phys_data> ::= <ppu_x> <ppu_y> <unit>
<ppu_x>     ::= <u4>
<ppu_y>     ::= <u4>
<unit>      ::= b'\x00' | b'\x01'
<phys_crc>  ::= <u4>
where <phys_len> == len(bytes(<phys_data>)).to_bytes(4, 'big')
where <phys_crc> == zlib.crc32(b'pHYs' + bytes(<phys_data>)).to_bytes(4, 'big')
where int.from_bytes(bytes(<ppu_x>), 'big') <= 2147483647
where int.from_bytes(bytes(<ppu_y>), 'big') <= 2147483647

# Suggested palette: a name, a sample depth of 8 or 16, and 1 to 4 entries of red, green,
# blue, alpha and a two-byte frequency (6 or 10 bytes), in decreasing order of frequency: the
# entries after the first have frequency zero (colours the image does not use).
<splt>      ::= <splt_len> b'sPLT' <splt_data> <splt_crc>
<splt_len>  ::= <u4>
<splt_data> ::= <palette_name> b'\x00' <splt_depth> <splt_entries>
<palette_name> ::= b'Default' | b'Web safe' | b'Greys'
<splt_depth> ::= b'\x08' | b'\x10'
<splt_entries> ::= <splt_entry> <unused_entry>{0,3}
<splt_entry> ::= <byte>{6,10}
<unused_entry> ::= <splt_colour> b'\x00\x00'
<splt_colour> ::= <byte>{4,8}
<splt_crc>  ::= <u4>
where <splt_len> == len(bytes(<splt_data>)).to_bytes(4, 'big')
where <splt_crc> == zlib.crc32(b'sPLT' + bytes(<splt_data>)).to_bytes(4, 'big')
where len(bytes(<splt_entry>)) == (6 if bytes(<splt_depth>) == b'\x08' else 10)
where len(bytes(<splt_colour>)) == (4 if bytes(<splt_depth>) == b'\x08' else 8)

# Image offset: a signed position on each axis, in pixels (0) or micrometres (1).
<offs>      ::= <offs_len> b'oFFs' <offs_data> <offs_crc>
<offs_len>  ::= <u4>
<offs_data> ::= <position_x> <position_y> <offs_unit>
<position_x> ::= <u4>
<position_y> ::= <u4>
<offs_unit> ::= b'\x00' | b'\x01'
<offs_crc>  ::= <u4>
where <offs_len> == len(bytes(<offs_data>)).to_bytes(4, 'big')
where <offs_crc> == zlib.crc32(b'oFFs' + bytes(<offs_data>)).to_bytes(4, 'big')

# Last modification time: year, month 1-12, a day of that month, hour 0-23, minute 0-59 and
# second 0-59. February has 28 days here, and second 60 is left out: 29 February is a date
# only in a leap year and second 60 only at a leap second (23:59:60 on 30 June or 31 December).
<time>      ::= <time_len> b'tIME' <time_data> <time_crc>
<time_len>  ::= <u4>
<time_data> ::= <year> <month_day> <hour> <minute> <second>
<year>      ::= <byte> <byte>
<month_day> ::= <long_month> <day_31> | <short_month> <day_30> | b'\x02' <day_28>
<long_month> ::= b'\x01' | b'\x03' | b'\x05' | b'\x07' | b'\x08' | b'\x0a' | b'\x0c'
<short_month> ::= b'\x04' | b'\x06' | b'\x09' | b'\x0b'
<day_31>    ::= <byte>
<day_30>    ::= <byte>
<day_28>    ::= <byte>
<hour>      ::= <byte>
<minute>    ::= <byte>
<second>    ::= <byte>
<time_crc>  ::= <u4>
where <time_len> == len(bytes(<time_data>)).to_bytes(4, 'big')
where <time_crc> == zlib.crc32(b'tIME' + bytes(<time_data>)).to_bytes(4, 'big')
where int.from_bytes(bytes(<day_31>), 'big') >= 1
where int.from_bytes(bytes(<day_31>), 'big') <= 31
where int.from_bytes(bytes(<day_30>), 'big') >= 1
where int.from_bytes(bytes(<day_30>), 'big') <= 30
where int.from_bytes(bytes(<day_28>), 'big') >= 1
where int.from_bytes(bytes(<day_28>), 'big') <= 28
where int.from_bytes(bytes(<hour>), 'big') <= 23
where int.from_bytes(bytes(<minute>), 'big') <= 59
where int.from_bytes(bytes(<second>), 'big') <= 59

# Exif profile: a TIFF header in either byte order, a first image directory whose one entry
# points to the Exif directory, and that directory, whose one entry is the Exif version 0232
# (TIFF 6.0: each directory has at least one entry).
<exif>      ::= <exif_len> b'eXIf' <exif_data> <exif_crc>
<exif_len>  ::= <u4>
<exif_data> ::= b'II*\x00\x08\x00\x00\x00' b'\x01\x00' b'\x69\x87\x04\x00\x01\x00\x00\x00\x1a\x00\x00\x00' b'\x00\x00\x00\x00' b'\x01\x00' b'\x00\x90\x07\x00\x04\x00\x00\x00' b'0232' b'\x00\x00\x00\x00' | b'MM\x00*\x00\x00\x00\x08' b'\x00\x01' b'\x87\x69\x00\x04\x00\x00\x00\x01\x00\x00\x00\x1a' b'\x00\x00\x00\x00' b'\x00\x01' b'\x90\x00\x00\x07\x00\x00\x00\x04' b'0232' b'\x00\x00\x00\x00'
<exif_crc>  ::= <u4>
where <exif_len> == len(bytes(<exif_data>)).to_bytes(4, 'big')
where <exif_crc> == zlib.crc32(b'eXIf' + bytes(<exif_data>)).to_bytes(4, 'big')

# A private ancillary chunk (lowercase first and second letters, uppercase third letter) that
# decoders skip, with up to 16 bytes of data.
<private>   ::= <private_len> <private_body> <private_crc>
<private_len> ::= <u4>
<private_body> ::= <private_type> <private_data>
<private_type> ::= b'prVt' | b'abCd' | b'teSt'
<private_data> ::= <byte>{0,16}
<private_crc> ::= <u4>
where <private_len> == (len(bytes(<private_body>)) - 4).to_bytes(4, 'big')
where <private_crc> == zlib.crc32(bytes(<private_body>)).to_bytes(4, 'big')

# Textual data under a registered keyword: uncompressed Latin-1 (tEXt), zlib-compressed
# Latin-1 (zTXt), or UTF-8 with a language tag and translated keyword, compressed or not
# (iTXt). The texts here are printable ASCII.
<text_chunk> ::= <text_len> <text_body> <text_crc>
<text_len>   ::= <u4>
<text_body>  ::= b'tEXt' <keyword> b'\x00' <text_string> | b'zTXt' <keyword> b'\x00\x00' <compressed_text> | b'iTXt' <keyword> b'\x00\x00\x00' <language> b'\x00' <translated> b'\x00' <text_string> | b'iTXt' <keyword> b'\x00\x01\x00' <language> b'\x00' <translated> b'\x00' <compressed_text>
<keyword>    ::= b'Title' | b'Author' | b'Description' | b'Copyright' | b'Creation Time' | b'Software' | b'Disclaimer' | b'Warning' | b'Source' | b'Comment'
<text_string> ::= <text_char>{0,24}
<text_char>  ::= rb'[\x20-\x7e]'
<language>   ::= b'' | b'en' | b'de' | b'x-klingon'
<translated> ::= <text_char>{0,8}
<compressed_text> ::= rb'[\x00-\xff]+' := zlib.compress(bytes(<deflated_text>))
<deflated_text> ::= <text_string> := zlib.decompress(bytes(<compressed_text>))
<text_crc>   ::= <u4>
where <text_len> == (len(bytes(<text_body>)) - 4).to_bytes(4, 'big')
where <text_crc> == zlib.crc32(bytes(<text_body>)).to_bytes(4, 'big')

# The image data: the zlib stream of the filtered scanlines at a compression level from 0 to
# 9, split into IDAT chunks (length, type, data, CRC) of at most 1 to 256 bytes of data, every
# chunk but the last full. The chunks are computed from the scanlines by `idat_chunks`, as png.fan
# computes its one IDAT's data with zlib.compress.
<idat_chunks> ::= rb'[\x00-\xff]+' := idat_chunks(bytes(<image_data>))
<image_data> ::= <deflate_level> <idat_size> <scanlines> := image_data(bytes(<idat_chunks>))
<deflate_level> ::= b'\x00' | b'\x01' | b'\x02' | b'\x03' | b'\x04' | b'\x05' | b'\x06' | b'\x07' | b'\x08' | b'\x09'
<idat_size>  ::= <byte>

# Without interlacing there is one scanline per image row; with Adam7 the scanlines of the
# seven passes follow each other, each pass holding the rows of its subimage (an empty pass
# has none). A scanline is a filter type and the row's samples packed into whole bytes.
<scanlines>   ::= <progressive> <interlaced> <blank_lines> <blank_passes>
<progressive> ::= <scanline>{0,16}
<scanline>    ::= <filter_type> <row>
<row>         ::= <byte>{1,128}
<interlaced>  ::= <pass_1> <pass_2> <pass_3> <pass_4> <pass_5> <pass_6> <pass_7>
<pass_1>      ::= <line_1>{0,2}
<line_1>      ::= <filter_type> <row_1>
<row_1>       ::= <byte>{1,16}
<pass_2>      ::= <line_2>{0,2}
<line_2>      ::= <filter_type> <row_2>
<row_2>       ::= <byte>{1,16}
<pass_3>      ::= <line_3>{0,2}
<line_3>      ::= <filter_type> <row_3>
<row_3>       ::= <byte>{1,32}
<pass_4>      ::= <line_4>{0,4}
<line_4>      ::= <filter_type> <row_4>
<row_4>       ::= <byte>{1,32}
<pass_5>      ::= <line_5>{0,4}
<line_5>      ::= <filter_type> <row_5>
<row_5>       ::= <byte>{1,64}
<pass_6>      ::= <line_6>{0,8}
<line_6>      ::= <filter_type> <row_6>
<row_6>       ::= <byte>{1,64}
<pass_7>      ::= <line_7>{0,8}
<line_7>      ::= <filter_type> <row_7>
<row_7>       ::= <byte>{1,128}
<filter_type> ::= b'\x00' | b'\x01' | b'\x02' | b'\x03' | b'\x04'
# An indexed image with a one-entry palette has blank scanlines instead, which decode to index 0:
# without interlacing, a filter type and zero bytes per row; with Adam7, the scanlines of the
# passes as zero bytes only (filter type 0).
<blank_lines> ::= <blank_line>{0,16}
<blank_line>  ::= <filter_type> <blank_row>
<blank_row>   ::= <zero>{1,128}
<blank_passes> ::= <zero>*
<zero>        ::= b'\x00'

where len(bytes(<row>)) == row_bytes(int.from_bytes(bytes(<width>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<progressive>)) == (0 if bytes(<interlace>) == b'\x01' or one_entry(bytes(<colour_type>), bytes(<palette>)) else int.from_bytes(bytes(<height>), 'big') * (1 + row_bytes(int.from_bytes(bytes(<width>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])))
where len(bytes(<blank_lines>)) == (int.from_bytes(bytes(<height>), 'big') * (1 + row_bytes(int.from_bytes(bytes(<width>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])) if one_entry(bytes(<colour_type>), bytes(<palette>)) and bytes(<interlace>) == b'\x00' else 0)
where len(bytes(<blank_passes>)) == (adam7_size(int.from_bytes(bytes(<width>), 'big'), int.from_bytes(bytes(<height>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0]) if one_entry(bytes(<colour_type>), bytes(<palette>)) and bytes(<interlace>) == b'\x01' else 0)
where len(bytes(<blank_row>)) == row_bytes(int.from_bytes(bytes(<width>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<row_1>)) == row_bytes(pass_width(1, int.from_bytes(bytes(<width>), 'big')), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<row_2>)) == row_bytes(pass_width(2, int.from_bytes(bytes(<width>), 'big')), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<row_3>)) == row_bytes(pass_width(3, int.from_bytes(bytes(<width>), 'big')), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<row_4>)) == row_bytes(pass_width(4, int.from_bytes(bytes(<width>), 'big')), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<row_5>)) == row_bytes(pass_width(5, int.from_bytes(bytes(<width>), 'big')), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<row_6>)) == row_bytes(pass_width(6, int.from_bytes(bytes(<width>), 'big')), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<row_7>)) == row_bytes(pass_width(7, int.from_bytes(bytes(<width>), 'big')), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<pass_1>)) == pass_size(1, bytes(<interlace>)[0] and not one_entry(bytes(<colour_type>), bytes(<palette>)), int.from_bytes(bytes(<width>), 'big'), int.from_bytes(bytes(<height>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<pass_2>)) == pass_size(2, bytes(<interlace>)[0] and not one_entry(bytes(<colour_type>), bytes(<palette>)), int.from_bytes(bytes(<width>), 'big'), int.from_bytes(bytes(<height>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<pass_3>)) == pass_size(3, bytes(<interlace>)[0] and not one_entry(bytes(<colour_type>), bytes(<palette>)), int.from_bytes(bytes(<width>), 'big'), int.from_bytes(bytes(<height>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<pass_4>)) == pass_size(4, bytes(<interlace>)[0] and not one_entry(bytes(<colour_type>), bytes(<palette>)), int.from_bytes(bytes(<width>), 'big'), int.from_bytes(bytes(<height>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<pass_5>)) == pass_size(5, bytes(<interlace>)[0] and not one_entry(bytes(<colour_type>), bytes(<palette>)), int.from_bytes(bytes(<width>), 'big'), int.from_bytes(bytes(<height>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<pass_6>)) == pass_size(6, bytes(<interlace>)[0] and not one_entry(bytes(<colour_type>), bytes(<palette>)), int.from_bytes(bytes(<width>), 'big'), int.from_bytes(bytes(<height>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])
where len(bytes(<pass_7>)) == pass_size(7, bytes(<interlace>)[0] and not one_entry(bytes(<colour_type>), bytes(<palette>)), int.from_bytes(bytes(<width>), 'big'), int.from_bytes(bytes(<height>), 'big'), bytes(<colour_type>)[0], bytes(<bit_depth>)[0])

<iend> ::= b'\x00\x00\x00\x00' b'IEND' b'\xaeB`\x82'
<u4>   ::= <byte> <byte> <byte> <byte>

import zlib

def row_bytes(width, colour, depth):
    """Bytes of a row of `width` pixels of the colour type's 1 to 4 samples, packed into whole
    bytes."""
    return (width * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour] * depth + 7) // 8


def adam7(number):
    """First column, column step, first row and row step of Adam7 pass `number` (1 to 7)."""
    return ((0, 8, 0, 8), (4, 8, 0, 8), (0, 4, 4, 8), (2, 4, 0, 4), (0, 2, 2, 4), (1, 2, 0, 2), (0, 1, 1, 2))[number - 1]


def pass_width(number, width):
    x0, dx, _y0, _dy = adam7(number)
    return max(0, (width - x0 + dx - 1) // dx)


def pass_height(number, height):
    _x0, _dx, y0, dy = adam7(number)
    return max(0, (height - y0 + dy - 1) // dy)


def adam7_size(width, height, colour, depth):
    """Bytes of the scanlines of all seven Adam7 passes."""
    return sum(pass_size(number, 1, width, height, colour, depth) for number in range(1, 8))


def pass_size(number, interlace, width, height, colour, depth):
    """Bytes of the scanlines of one Adam7 pass (none without interlacing or for an empty pass)."""
    columns, rows = pass_width(number, width), pass_height(number, height)
    if not interlace or not columns or not rows:
        return 0
    return rows * (1 + row_bytes(columns, colour, depth))


def idat_chunks(image_data):
    """IDAT chunks for (level, size byte, scanlines): the zlib stream at that level, split into
    chunks of at most 1 + size byte bytes."""
    level, size, scanlines = image_data[0], 1 + image_data[1], image_data[2:]
    stream = zlib.compress(scanlines, level)
    chunks = b''
    for start in range(0, len(stream), size):
        part = stream[start:start + size]
        chunks += len(part).to_bytes(4, 'big') + b'IDAT' + part + zlib.crc32(b'IDAT' + part).to_bytes(4, 'big')
    return chunks


def image_data(chunks):
    """The (level, size byte, scanlines) whose IDAT chunks are `chunks`."""
    stream, sizes, offset = b'', [], 0
    while offset < len(chunks):
        length = int.from_bytes(chunks[offset:offset + 4], 'big')
        stream += chunks[offset + 8:offset + 8 + length]
        sizes.append(length)
        offset += 12 + length
    scanlines = zlib.decompress(stream)
    for level in range(10):
        if zlib.compress(scanlines, level) == stream:
            size = sizes[0] if len(sizes) > 1 else 256
            if size <= 256 and all(length == size for length in sizes[:-1]) and 0 < sizes[-1] <= size:
                return bytes([level, size - 1]) + scanlines
    raise ValueError('not an IDAT sequence of this language')


def one_entry(colour, palette):
    """Whether an image is indexed with a one-entry palette (a PLTE chunk of 15 bytes)."""
    return colour == b'\x03' and len(palette) == 15


def palette_entries(colour, palette, depth):
    """Entries of an indexed image's palette: one, or one per index value."""
    return 1 if one_entry(colour, palette) else 2 ** depth
