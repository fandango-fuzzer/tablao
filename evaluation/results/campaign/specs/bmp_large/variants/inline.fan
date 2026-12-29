# BMP with the three Windows info header versions (BITMAPINFOHEADER, BITMAPV4HEADER,
# BITMAPV5HEADER), 1 to 32 bits per pixel, uncompressed, run-length (RLE8 for 8-bit, RLE4 for
# 4-bit, with encoded, absolute, delta, end-of-line and end-of-bitmap codes) and bit-field (16
# and 32-bit, 5-6-5 and 5-5-5 masks, with and without an alpha channel) compression, bottom-up
# and top-down rows, and images of 1 to 16 pixels each way, with a full colour table for 1, 4
# and 8 bits or, uncompressed, a two-entry one at any bit count. It follows the rules the Windows
# GDI documentation states for these structures: colour-table entries have a zero reserved
# byte (RGBQUAD), pixels index only the table's entries, a version 4 header names the colour
# space LCS_CALIBRATED_RGB (BITMAPV4HEADER), and an absolute run is padded with a zero byte
# (Bitmap Compression).
# Layouts: https://learn.microsoft.com/en-us/windows/win32/gdi/bitmap-storage
<start> ::= <file_header> <info_header> <bitfields> <colour_table> <pixel_array>

# File size and the offset of the pixel array, both from the start of the file.
<file_header>  ::= b'BM' <file_size> b'\x00\x00\x00\x00' <pixel_offset>
<file_size>    ::= <u4>
<pixel_offset> ::= <u4>
where bytes(<file_size>) == len(bytes(<start>)).to_bytes(4, 'little')
where bytes(<pixel_offset>) == (14 + len(bytes(<info_header>)) + len(bytes(<bitfields>)) + len(bytes(<colour_table>))).to_bytes(4, 'little')

<info_header>      ::= <bitmapinfoheader> | <bitmapv4header> | <bitmapv5header>
<bitmapinfoheader> ::= b'\x28\x00\x00\x00' <info_fields>
<bitmapv4header>   ::= b'\x6c\x00\x00\x00' <info_fields> <v4_fields> <calibrated_rgb>
<bitmapv5header>   ::= b'\x7c\x00\x00\x00' <info_fields> <v4_fields> <srgb> <v5_fields>

<info_fields> ::= <width> <height> b'\x01\x00' <bit_count> <compression> <image_size> <x_pels_per_metre> <y_pels_per_metre> <colours_used> b'\x00\x00\x00\x00'
<width>       ::= <u4>
<height>      ::= <u4>
<bit_count> ::= <bit_count_v0> | <bit_count_v1> | <bit_count_v2> | <bit_count_v3> | <bit_count_v4> | <bit_count_v5>
<bit_count_v0> ::= b'\x01\x00'
<bit_count_v1> ::= b'\x04\x00'
<bit_count_v2> ::= b'\x08\x00'
<bit_count_v3> ::= b'\x10\x00'
<bit_count_v4> ::= b'\x18\x00'
<bit_count_v5> ::= b'\x20\x00'
<compression> ::= <compression_v0> | <compression_v1> | <compression_v2> | <compression_v3>
<compression_v0> ::= b'\x00\x00\x00\x00'
<compression_v1> ::= b'\x01\x00\x00\x00'
<compression_v2> ::= b'\x02\x00\x00\x00'
<compression_v3> ::= b'\x03\x00\x00\x00'
<image_size>  ::= <u4>
<x_pels_per_metre> ::= <u4>
<y_pels_per_metre> ::= <u4>
<colours_used> ::= <u4>

# A positive height stores the rows bottom-up, a negative one top-down; run-length images are
# always bottom-up. Uncompressed and bit-field images are 1 to 16 pixels each way; run-length
# images are bounded to 1 to 4 pixels each way, so the search for a run stream of the exact
# width stays fast (as it is for bmp_rich).
where int.from_bytes(bytes(<width>), 'little', signed=True) >= 1
where int.from_bytes(bytes(<width>), 'little', signed=True) <= (4 if bytes(<compression>) in [BI_RLE8, BI_RLE4] else 16)
where abs(int.from_bytes(bytes(<height>), 'little', signed=True)) >= 1
where abs(int.from_bytes(bytes(<height>), 'little', signed=True)) <= (4 if bytes(<compression>) in [BI_RLE8, BI_RLE4] else 16)
where (int.from_bytes(bytes(<height>), 'little', signed=True) > 0) if bytes(<compression>) in [BI_RLE8, BI_RLE4] else True
# BI_RGB for every bit count, BI_RLE8 for 8 bits, BI_RLE4 for 4 bits, BI_BITFIELDS for 16 and 32.
where bytes(<compression>) in {1: [BI_RGB], 4: [BI_RGB, BI_RLE4], 8: [BI_RGB, BI_RLE8], 16: [BI_RGB, BI_BITFIELDS], 24: [BI_RGB], 32: [BI_RGB, BI_BITFIELDS]}[int.from_bytes(bytes(<bit_count>), 'little')]
where bytes(<image_size>) == len(bytes(<pixel_array>)).to_bytes(4, 'little')
# Zero, or the full palette size for 1, 4 and 8 bits per pixel; or 2: an uncompressed (BI_RGB)
# image of any bit count may carry a two-entry colour table instead (BITMAPINFOHEADER: 16 to
# 32-bit images carry it for palette optimization).
where bytes(<colours_used>) in ([bytes(4), (2 ** int.from_bytes(bytes(<bit_count>), 'little')).to_bytes(4, 'little')] if int.from_bytes(bytes(<bit_count>), 'little') <= 8 else [bytes(4)]) + ([TWO_COLOURS] if bytes(<compression>) == BI_RGB else [])

# Channel masks, then the colour space. Version 4 documents only LCS_CALIBRATED_RGB (0) for
# bV4CSType, with the endpoints and gamma it then uses: the sRGB primaries in CIEXYZ (2.30 fixed
# point) and a gamma of 2.2 per channel (16.16 fixed point). Version 5 names LCS_sRGB ('BGRs'),
# which ignores the endpoints and gamma (zero), and the rendering intent (pictures) with no ICC
# profile.
<v4_fields>  ::= <rgb_masks> <alpha_mask>
<rgb_masks>  ::= <u4> <u4> <u4>
<alpha_mask> ::= <u4>
<calibrated_rgb> ::= b'\x00\x00\x00\x00' <srgb_endpoints> <gamma_22>
<srgb_endpoints> ::= b'\xf8\xc2\x64\x1a\x08\x3d\x9b\x0d\x11\x36\x3c\x01' b'\x1c\xeb\xe2\x16\x39\xd6\xc5\x2d\x09\xf9\xa0\x07' b'\xdf\x4f\x8d\x0b\xc0\xec\x9e\x04\xf4\xfd\xd4\x3c'
<gamma_22>   ::= b'\x33\x33\x02\x00' b'\x33\x33\x02\x00' b'\x33\x33\x02\x00'
<srgb>       ::= b'BGRs' b'\x00'{48}
<v5_fields>  ::= b'\x04\x00\x00\x00' b'\x00'{12}

# BI_BITFIELDS reads its masks from the header in versions 4 and 5 and from three words after
# a BITMAPINFOHEADER: 5-6-5 or 5-5-5 for 16 bits, 8-8-8 for 32 bits, with or without an alpha
# mask in versions 4 and 5. Other compressions leave the version 4 and 5 masks zero.
<bitfields> ::= <rgb_masks>?
where len(bytes(<bitfields>)) == (12 if (len(bytes(<info_header>)) == 40 and bytes(<compression>) == BI_BITFIELDS) else 0)
where (bytes(<rgb_masks>) in ([MASKS_565, MASKS_555] if bytes(<bit_count>) == b'\x10\x00' else [MASKS_888])) if bytes(<compression>) == BI_BITFIELDS else (bytes(<rgb_masks>) == bytes(12))
where (bytes(<alpha_mask>) in [bytes(4), b'\x00\x00\x00\xff']) if (bytes(<compression>) == BI_BITFIELDS and bytes(<bit_count>) == b'\x20\x00') else (bytes(<alpha_mask>) == bytes(4))

# One palette entry (blue, green, red, reserved) per index value for 1, 4 and 8 bits, or two
# entries when biClrUsed is 2.
<colour_table> ::= <rgbquad>*
<rgbquad>      ::= <byte> <byte> <byte> b'\x00'
where len(bytes(<colour_table>)) == 4 * (2 if bytes(<colours_used>) == TWO_COLOURS else (2 ** int.from_bytes(bytes(<bit_count>), 'little') if int.from_bytes(bytes(<bit_count>), 'little') <= 8 else 0))

# Uncompressed images store one row per scanline, padded with zeros to a multiple of four
# bytes; run-length images store a stream of runs. A 4 or 8-bit image with a two-entry colour
# table stores index rows, whose pixel bytes 0 and 1 name only those two entries.
<pixel_array> ::= <pixel_rows> <pixel_runs> <index_rows>
<pixel_rows>  ::= <rows>?
<pixel_runs>  ::= <rle_stream>?
where (len(bytes(<pixel_rows>)) == 0) if bytes(<compression>) in [BI_RLE8, BI_RLE4] else (len(bytes(<pixel_rows>)) == (0 if (bytes(<colours_used>) == TWO_COLOURS and int.from_bytes(bytes(<bit_count>), 'little') in (4, 8)) else abs(int.from_bytes(bytes(<height>), 'little', signed=True)) * ((int.from_bytes(bytes(<width>), 'little', signed=True) * int.from_bytes(bytes(<bit_count>), 'little') + 31) // 32 * 4)))
where (len(bytes(<pixel_runs>)) > 0) if bytes(<compression>) in [BI_RLE8, BI_RLE4] else (len(bytes(<pixel_runs>)) == 0)
where (len(bytes(<index_rows>)) == 0) if bytes(<compression>) in [BI_RLE8, BI_RLE4] else (len(bytes(<index_rows>)) == (abs(int.from_bytes(bytes(<height>), 'little', signed=True)) * ((int.from_bytes(bytes(<width>), 'little', signed=True) * int.from_bytes(bytes(<bit_count>), 'little') + 31) // 32 * 4) if (bytes(<colours_used>) == TWO_COLOURS and int.from_bytes(bytes(<bit_count>), 'little') in (4, 8)) else 0))

<rows>        ::= <row>{1,16}
<row>         ::= <row_pixels> <row_padding>
<row_pixels>  ::= <byte>{1,64}
<row_padding> ::= b'' | b'\x00' | b'\x00\x00' | b'\x00\x00\x00'
<index_rows>  ::= <index_row>{0,16}
<index_row>   ::= <index_pixels> <row_padding>
<index_pixels> ::= <index_byte>{1,64}
<index_byte>  ::= b'\x00' | b'\x01'
where len(bytes(<row_pixels>)) == (int.from_bytes(bytes(<width>), 'little', signed=True) * int.from_bytes(bytes(<bit_count>), 'little') + 7) // 8
where len(bytes(<index_pixels>)) == (int.from_bytes(bytes(<width>), 'little', signed=True) * int.from_bytes(bytes(<bit_count>), 'little') + 7) // 8
where len(bytes(<row_padding>)) == (4 - (int.from_bytes(bytes(<width>), 'little', signed=True) * int.from_bytes(bytes(<bit_count>), 'little') + 7) // 8 % 4) % 4
where len(bytes(<rows>)) == abs(int.from_bytes(bytes(<height>), 'little', signed=True)) * ((int.from_bytes(bytes(<width>), 'little', signed=True) * int.from_bytes(bytes(<bit_count>), 'little') + 31) // 32 * 4)

# Each line is a series of runs ending in an end-of-line code, and the stream ends with an
# end-of-bitmap code. A run repeats one value (RLE8) or alternates two (RLE4) for 1 to 255
# pixels; an absolute run lists 3 to 255 pixels, padded with a zero byte to a whole 16-bit word;
# a delta code skips forward within the line. Each line holds exactly width pixels and there is
# one line per row; `rle_line_widths` reads the stream back to the pixels filled per line.
<rle_stream>    ::= <rle_line>{1,16} b'\x00\x01'
<rle_line>      ::= <rle_run>{1,16} b'\x00\x00'
<rle_run>       ::= <encoded_run> | <absolute_run> | <delta_run>
<encoded_run>   ::= <run_length> <run_value>
<run_length>    ::= <byte>
<run_value>     ::= <byte>
<absolute_run>  ::= b'\x00' <absolute_length> <absolute_values>
<absolute_length> ::= <byte>
<absolute_values> ::= <byte>{2,128}
<delta_run>     ::= b'\x00\x02' <delta_x> b'\x00'
<delta_x>       ::= <byte>
where int.from_bytes(bytes(<run_length>), 'little') >= 1
where int.from_bytes(bytes(<absolute_length>), 'little') >= 3
where int.from_bytes(bytes(<delta_x>), 'little') >= 1
where rle_line_widths(bytes(<rle_stream>), bytes(<compression>) == BI_RLE4) == [int.from_bytes(bytes(<width>), 'little', signed=True)] * int.from_bytes(bytes(<height>), 'little', signed=True)

<u4> ::= <byte> <byte> <byte> <byte>

BI_RGB = b'\x00\x00\x00\x00'
BI_RLE8 = b'\x01\x00\x00\x00'
BI_RLE4 = b'\x02\x00\x00\x00'
BI_BITFIELDS = b'\x03\x00\x00\x00'
MASKS_565 = b'\x00\xf8\x00\x00\xe0\x07\x00\x00\x1f\x00\x00\x00'
MASKS_555 = b'\x00\x7c\x00\x00\xe0\x03\x00\x00\x1f\x00\x00\x00'
MASKS_888 = b'\x00\x00\xff\x00\x00\xff\x00\x00\xff\x00\x00\x00'
TWO_COLOURS = b'\x02\x00\x00\x00'


def rle_line_widths(stream, four_bit):
    """Pixels filled per line of a run-length stream, or None if it is malformed.

    A line ends at the end-of-line code (0, 0) and the stream at the end-of-bitmap code (0, 1)
    right after the last line. An absolute run (0, n) with n >= 3 lists n pixels, one byte each
    for RLE8 and two per byte for RLE4, padded with a zero byte to an even number of bytes. A
    delta code (0, 2, dx, 0) skips dx pixels forward in the current line; its dy byte is always
    zero here, so the image stays rectangular and every skipped pixel belongs to the same line.
    """
    widths, pixels, i = [], 0, 0
    while i + 1 < len(stream):
        count, value = stream[i], stream[i + 1]
        i += 2
        if count:
            pixels += count
        elif value == 0:
            widths.append(pixels)
            pixels = 0
        elif value == 1:
            return widths if i == len(stream) and pixels == 0 else None
        elif value == 2:
            if i + 2 > len(stream) or stream[i] < 1 or stream[i + 1] != 0:
                return None
            pixels += stream[i]
            i += 2
        elif value >= 3:
            size = (value + 1) // 2 if four_bit else value
            if size % 2 and stream[i + size:i + size + 1] != b'\x00':
                return None
            i += size + size % 2
            pixels += value
        else:
            return None
    return None
