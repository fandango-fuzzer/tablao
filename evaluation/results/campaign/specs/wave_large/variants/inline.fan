# WAVE as dr_wav reads it without metadata: integer PCM of 8, 16, 24 and 32 bits, IEEE float of
# 32 and 64 bits, A-law and mu-law, in a WAVEFORMAT (PCM only), WAVEFORMATEX or
# WAVEFORMATEXTENSIBLE fmt chunk, with 1 to 8 channels, a fact chunk (optional for plain PCM),
# an optional LIST INFO and cue chunk, and 1 to 96 frames of at most 1,024 bytes in all.
# Layouts: Microsoft's RIFF specification (Multimedia Programming Interface and Data
# Specifications 1.0), the 1994 Multimedia Data Standards Update (fact chunk, cbSize) and the
# WAVEFORMATEX and WAVEFORMATEXTENSIBLE structures (mmreg.h).
<start>       ::= b'RIFF' <riff_size> b'WAVE' <fmt_chunk> <fact> <info_list>? <cue_chunk>? <data_chunk>
<riff_size>   ::= <u4>
where <riff_size> == (len(bytes(<start>)) - 8).to_bytes(4, 'little')

# The fmt chunk ends after the sample width (WAVEFORMAT, 16 bytes, PCM only), after an empty
# extension (WAVEFORMATEX, 18 bytes), or with the 22-byte extension of WAVE_FORMAT_EXTENSIBLE
# (40 bytes), whose SubFormat GUID starts with the encoding's format tag.
<fmt_chunk>   ::= b'fmt ' <fmt_size> <fmt_body>
<fmt_size>    ::= <u4>
<fmt_body>    ::= <waveformat> | <extensible>
<waveformat>  ::= <encoding> <fmt_fields> <cb_size>
<cb_size> ::= <cb_size_v0> | <cb_size_v1>
<cb_size_v0> ::= b''
<cb_size_v1> ::= b'\x00\x00'
<extensible>  ::= b'\xfe\xff' <fmt_fields> b'\x16\x00' <valid_bits> <channel_mask> <subformat>
<subformat>   ::= <encoding> b'\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71'
# WAVE_FORMAT_PCM, WAVE_FORMAT_IEEE_FLOAT, WAVE_FORMAT_ALAW, WAVE_FORMAT_MULAW
<encoding> ::= <encoding_v0> | <encoding_v1> | <encoding_v2> | <encoding_v3>
<encoding_v0> ::= b'\x01\x00'
<encoding_v1> ::= b'\x03\x00'
<encoding_v2> ::= b'\x06\x00'
<encoding_v3> ::= b'\x07\x00'
<fmt_fields>  ::= <channels> <sample_rate> <byte_rate> <block_align> <bits>
<channels>    ::= b'\x01\x00' | b'\x02\x00' | b'\x03\x00' | b'\x04\x00' | b'\x05\x00' | b'\x06\x00' | b'\x07\x00' | b'\x08\x00'
<sample_rate> ::= <byte> <byte> <byte> b'\x00'
<byte_rate>   ::= <u4>
<block_align> ::= <u2>
<bits> ::= <bits_v0> | <bits_v1> | <bits_v2> | <bits_v3> | <bits_v4>
<bits_v0> ::= b'\x08\x00'
<bits_v1> ::= b'\x10\x00'
<bits_v2> ::= b'\x18\x00'
<bits_v3> ::= b'\x20\x00'
<bits_v4> ::= b'\x40\x00'
<valid_bits>  ::= <u2>
<channel_mask> ::= b'\x00\x00\x00\x00' | <speaker_mask>
<speaker_mask> ::= <u4>
where <fmt_size> == len(bytes(<fmt_body>)).to_bytes(4, 'little')
# Any rate up to dr_wav's maximum of 384 kHz.
where int.from_bytes(bytes(<sample_rate>), 'little') >= 1
where int.from_bytes(bytes(<sample_rate>), 'little') <= 384000
where bytes(<bits>) in WIDTHS[bytes(<encoding>)]
where <block_align> == (int.from_bytes(bytes(<channels>), 'little') * int.from_bytes(bytes(<bits>), 'little') // 8).to_bytes(2, 'little')
where <byte_rate> == (int.from_bytes(bytes(<sample_rate>), 'little') * int.from_bytes(bytes(<channels>), 'little') * int.from_bytes(bytes(<bits>), 'little') // 8).to_bytes(4, 'little')
# PCM may hold fewer valid bits than its container; float and companded samples use them all.
where int.from_bytes(bytes(<valid_bits>), 'little') >= 1
where int.from_bytes(bytes(<valid_bits>), 'little') <= int.from_bytes(bytes(<bits>), 'little')
where (bytes(<valid_bits>) == bytes(<bits>)) if bytes(<encoding>) != b'\x01\x00' else True
# No speaker assignment, or the usual layout of the channel count.
where <speaker_mask> == SPEAKERS[int.from_bytes(bytes(<channels>), 'little')]
# A format other than PCM has the cbSize field.
where (len(bytes(<cb_size>)) == 2) if bytes(<encoding>) != b'\x01\x00' else True

# The number of frames in the data chunk. Every format but plain PCM (format tag 1) has it.
<fact>        ::= <fact_chunk>?
<fact_chunk>  ::= b'fact' b'\x04\x00\x00\x00' <sample_length>
<sample_length> ::= <u4>
where (len(bytes(<fact>)) == 12) if bytes(<fmt_body>)[:2] != b'\x01\x00' else True
where <sample_length> == (len(bytes(<samples>)) // (int.from_bytes(bytes(<channels>), 'little') * int.from_bytes(bytes(<bits>), 'little') // 8)).to_bytes(4, 'little')

# Text items under the INFO IDs of the RIFF specification; an item's size counts its text and
# NUL, and an odd item is followed by a pad byte. The creation date (ICRD) is written
# year-month-day, as 1553-05-03.
<info_list>   ::= b'LIST' <list_size> b'INFO' <info_items>
<list_size>   ::= <u4>
<info_items>  ::= <info_item>{1,4}
<info_item>   ::= <text_item> | <date_item>
<text_item>   ::= <info_id> <info_size> <info_text> b'\x00' <info_pad>
<info_id>     ::= b'IARL' | b'IART' | b'ICMS' | b'ICMT' | b'ICOP' | b'ICRP' | b'IDIM' | b'IDPI' | b'IENG' | b'IGNR' | b'IKEY' | b'ILGT' | b'IMED' | b'INAM' | b'IPLT' | b'IPRD' | b'ISBJ' | b'ISFT' | b'ISHP' | b'ISRC' | b'ISRF' | b'ITCH'
<info_size>   ::= <u4>
<info_text>   ::= <info_char>{0,24}
<info_char>   ::= rb'[\x20-\x7e]'
<info_pad>    ::= b'\x00'?
<date_item>   ::= b'ICRD' b'\x0b\x00\x00\x00' <year> b'-' <month> b'-' <day> b'\x00' b'\x00'
<year>        ::= rb'[0-9]{4}'
<month>       ::= b'0' rb'[1-9]' | b'1' rb'[0-2]'
<day>         ::= b'0' rb'[1-9]' | rb'[12][0-9]' | b'3' rb'[01]'
where <list_size> == (4 + len(bytes(<info_items>))).to_bytes(4, 'little')
where forall <item> in <text_item>: <item>.<info_size> == (len(bytes(<item>.<info_text>)) + 1).to_bytes(4, 'little')
where forall <item> in <text_item>: <item>.<info_pad> == (b'' if len(bytes(<item>.<info_text>)) % 2 else b'\x00')

# Cue points with distinct IDs, each at a frame of the data chunk: the position equals the
# sample offset, and the chunk and block starts are 0 (no playlist, no wave list). In A-law and
# mu-law data, which the RIFF specification counts as compressed, a cue point at a later frame
# would give the block that holds it; there every cue point is at the first frame.
<cue_chunk>   ::= b'cue ' <cue_size> <cue_count> <cue_points>
<cue_size>    ::= <u4>
<cue_count>   ::= <u4>
<cue_points>  ::= <cue_point>{1,4}
<cue_point>   ::= <cue_id> <cue_position> b'data' b'\x00\x00\x00\x00' b'\x00\x00\x00\x00' <cue_offset>
<cue_id>      ::= <u4>
<cue_position> ::= <u4>
<cue_offset>  ::= <u4>
where <cue_size> == (4 + len(bytes(<cue_points>))).to_bytes(4, 'little')
where <cue_count> == (len(bytes(<cue_points>)) // 24).to_bytes(4, 'little')
where forall <point> in <cue_point>: <point>.<cue_position> == int.from_bytes(bytes(<point>.<cue_offset>), 'little').to_bytes(4, 'little')
where int.from_bytes(bytes(<cue_offset>), 'little') < (1 if bytes(<encoding>) in (b'\x06\x00', b'\x07\x00') else 16)
where distinct_cue_ids(bytes(<cue_points>))

# Whole frames of samples, at most 1,024 bytes; any bytes are valid samples in every encoding.
# There are 1 to 16 frames and up to 80 more, as many as the 96 one-byte frames of the base
# WAVE specification's largest payload (specs/wave.fan). The data holds the frame of the last
# cue point, and an odd data length is followed by a pad byte.
<data_chunk>  ::= b'data' <data_size> <samples> <data_pad>
<data_size>   ::= <u4>
<samples>     ::= <frame>{1,16} <frame>{0,80}
<frame>       ::= <byte>{1,64}
<data_pad>    ::= b'\x00'?
where <data_size> == len(bytes(<samples>)).to_bytes(4, 'little')
where len(bytes(<samples>)) <= 1024
where len(bytes(<frame>)) == int.from_bytes(bytes(<channels>), 'little') * int.from_bytes(bytes(<bits>), 'little') // 8
where len(bytes(<samples>)) >= (last_cue(bytes(<cue_points>)) + 1) * (int.from_bytes(bytes(<channels>), 'little') * int.from_bytes(bytes(<bits>), 'little') // 8)
where len(bytes(<data_pad>)) == len(bytes(<samples>)) % 2

<u2> ::= <byte> <byte>
<u4> ::= <byte> <byte> <byte> <byte>

# Sample widths per encoding.
WIDTHS = {
    b'\x01\x00': [b'\x08\x00', b'\x10\x00', b'\x18\x00', b'\x20\x00'],
    b'\x03\x00': [b'\x20\x00', b'\x40\x00'],
    b'\x06\x00': [b'\x08\x00'],
    b'\x07\x00': [b'\x08\x00'],
}
# Channel masks: mono (front centre), stereo, 3.0, quad, 5.0, 5.1, 6.1 and 7.1 surround.
SPEAKERS = {
    1: b'\x04\x00\x00\x00',
    2: b'\x03\x00\x00\x00',
    3: b'\x07\x00\x00\x00',
    4: b'\x33\x00\x00\x00',
    5: b'\x37\x00\x00\x00',
    6: b'\x3f\x00\x00\x00',
    7: b'\x3f\x01\x00\x00',
    8: b'\x3f\x06\x00\x00',
}


def last_cue(points):
    """The largest sample offset of the cue points (24 bytes each, the offset last)."""
    return max(int.from_bytes(points[i + 20:i + 24], 'little') for i in range(0, len(points), 24))


def distinct_cue_ids(points):
    """Whether the cue points (24 bytes each, the ID first) have distinct IDs."""
    ids = [points[i:i + 4] for i in range(0, len(points), 24)]
    return len(set(ids)) == len(ids)
