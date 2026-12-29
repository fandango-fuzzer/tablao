# RIFF/WAVE, uncompressed integer PCM: a bounded valid subset (dr_wav subject).
#
# Bounds of the subset:
#   - the chunks after the RIFF header, in order: `fmt `, a `fact` chunk for the extensible
#     layout only, then `data` (no LIST/cue/...);
#   - fmt layout: plain WAVE_FORMAT_PCM (16-byte fmt) or WAVE_FORMAT_EXTENSIBLE (40-byte fmt:
#     cbSize 22, wValidBitsPerSample == wBitsPerSample, dwChannelMask 0 = no speaker assignment,
#     SubFormat KSDATAFORMAT_SUBTYPE_PCM); the 1994 Multimedia Data Standards Update asks every
#     format but WAVE_FORMAT_PCM for a fact chunk, which holds the number of frames;
#   - wBitsPerSample in {8, 16, 24, 32}; nChannels in {1, 2}; six standard sample rates;
#   - the sample payload is 1..4 blocks of 24 bytes. 24 is a multiple of every block align in
#     the subset (1, 2, 3, 4, 6, 8 bytes), so every payload holds a whole number of frames and
#     its length is even (no RIFF pad byte is needed).
#
# Constraint-determined fields: the RIFF size, the fmt chunk size, nBlockAlign, nAvgBytesPerSec,
# the fact chunk and the data chunk size are computed from the other fields.
#
# Classes: sample width x fmt layout (8). Width selects dr_wav's per-width sample
# converters (u8 / s16 / s24 / s32); the layout selects its WAVE_FORMAT_EXTENSIBLE fmt parsing
# and sub-format translation. Channel count stays a free choice inside every class.
<start>       ::= b'RIFF' <riff_size> b'WAVE' <fmt_chunk> <fact> <data_chunk>
<riff_size>   ::= <u4>

<fmt_chunk>   ::= b'fmt ' <fmt_size> <fmt_body>
<fmt_size>    ::= <u4>
<fmt_body>    ::= <format_tag> <channels> <sample_rate> <byte_rate> <block_align> <bits> <fmt_ext>
<format_tag>  ::= b'\x01\x00' | b'\xfe\xff'
<channels>    ::= b'\x01\x00' | b'\x02\x00'
# 8000, 11025, 16000, 22050, 44100, 48000 Hz
<sample_rate> ::= b'\x40\x1f\x00\x00' | b'\x11\x2b\x00\x00' | b'\x80\x3e\x00\x00' | b'\x22\x56\x00\x00' | b'\x44\xac\x00\x00' | b'\x80\xbb\x00\x00'
<byte_rate>   ::= <u4>
<block_align> ::= <u2>
<bits>        ::= b'\x08\x00' | b'\x10\x00' | b'\x18\x00' | b'\x20\x00'
# WAVE_FORMAT_EXTENSIBLE tail: cbSize, wValidBitsPerSample, dwChannelMask, SubFormat GUID.
<fmt_ext>     ::= b'' | b'\x16\x00' <valid_bits> b'\x00\x00\x00\x00' <subformat>
<valid_bits>  ::= b'\x08\x00' | b'\x10\x00' | b'\x18\x00' | b'\x20\x00'
<subformat>   ::= b'\x01\x00\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71'

# The number of frames in the data chunk.
<fact>        ::= <fact_chunk>?
<fact_chunk>  ::= b'fact' b'\x04\x00\x00\x00' <sample_length>
<sample_length> ::= <u4>

<data_chunk>  ::= b'data' <data_size> <samples>
<data_size>   ::= <u4>
<samples>     ::= <block>{1,4}
<block>       ::= <byte>{24}

<u2> ::= <byte> <byte>
<u4> ::= <byte> <byte> <byte> <byte>

where <riff_size> == (4 + len(bytes(<fmt_chunk>)) + len(bytes(<fact>)) + len(bytes(<data_chunk>))).to_bytes(4, 'little')
where <fmt_size> == len(bytes(<fmt_body>)).to_bytes(4, 'little')
where <block_align> == (int.from_bytes(bytes(<channels>), 'little') * int.from_bytes(bytes(<bits>), 'little') // 8).to_bytes(2, 'little')
where <byte_rate> == (int.from_bytes(bytes(<sample_rate>), 'little') * int.from_bytes(bytes(<channels>), 'little') * int.from_bytes(bytes(<bits>), 'little') // 8).to_bytes(4, 'little')
where <data_size> == len(bytes(<samples>)).to_bytes(4, 'little')

# WAVE_FORMAT_EXTENSIBLE (0xFFFE) carries the 24-byte extension, whose valid bits per sample
# equal the sample width, and a fact chunk; plain PCM has neither.
where (len(bytes(<fmt_ext>)) == 24) == (bytes(<format_tag>) == b'\xfe\xff')
where bytes(<valid_bits>) == bytes(<bits>)
where (len(bytes(<fact>)) == 12) == (bytes(<format_tag>) == b'\xfe\xff')
where <sample_length> == (len(bytes(<samples>)) // int.from_bytes(bytes(<block_align>), 'little')).to_bytes(4, 'little')
