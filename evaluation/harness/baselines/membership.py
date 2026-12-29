"""Exact membership tests for bounded languages the fork's parser cannot (practically) parse back.

png.fan (and its variants png25.fan and png_rich.fan) define a field through a `:=` generator
(zlib). `grammar.parse` returns no tree for such a specification, even for the fork's own
outputs.
tar.fan and bmp_rich.fan parse, but at minutes per input (bmp_rich: ten images took more than
ten minutes and 40 GB), and tar_large.fan's archives are larger than tar.fan's. For these
formats "the output lies in the bounded language" is decided here instead: each function
splits the bytes at the positions the specification fixes, checks every literal, alternative
and repetition bound of the grammar and every `where` constraint, and recomputes
generator-defined fields with the specification's own Python code (exec'd from the .fan file),
requiring byte equality.

These tests decide membership only and give no derivation tree.
"""

from __future__ import annotations

import functools
import re
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@functools.cache
def _spec_functions(relative: str) -> dict:
    """The Python definitions at the end of a .fan file (from its first top-level `def`)."""
    text = (ROOT / relative).read_text()
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("def "))
    namespace: dict = {"zlib": zlib}
    exec("\n".join(lines[start:]), namespace)  # noqa: S102 - the repository's own spec code
    return namespace


def png(raw: bytes) -> bool:
    """specs/png.fan."""
    if raw[:8] != b"\x89PNG\r\n\x1a\n" or len(raw) < 8 + 25 + 12 + 12:
        return False
    ihdr = raw[8:33]
    data = ihdr[8:21]
    if ihdr[:8] != b"\x00\x00\x00\rIHDR" or ihdr[21:] != zlib.crc32(b"IHDR" + data).to_bytes(4, "big"):
        return False
    if data[:9] != b"\x00\x00\x00\x01\x00\x00\x00\x01\x08" or data[10:] != b"\x00\x00\x00":
        return False
    colour = data[9]
    rest = raw[33:]
    plte = b"\x00\x00\x00\x03PLTE\x00\x00\x00\xa7z=\xda"
    has_plte = rest.startswith(plte)
    if has_plte:
        rest = rest[len(plte):]
    if rest[-12:] != b"\x00\x00\x00\x00IEND\xaeB`\x82":
        return False
    idat = rest[:-12]
    if len(idat) < 12 or idat[4:8] != b"IDAT":
        return False
    idat_data = idat[8:-4]
    if idat[:4] != len(idat_data).to_bytes(4, "big"):
        return False
    if idat[-4:] != zlib.crc32(b"IDAT" + idat_data).to_bytes(4, "big"):
        return False
    try:
        scanline = zlib.decompress(idat_data)
    except zlib.error:
        return False
    if zlib.compress(scanline) != idat_data or scanline[:1] != b"\x00":
        return False
    pixel = scanline[1:]
    if not (pixel == b"\x00" or 1 <= len(pixel) <= 4):
        return False
    modes = {0: (False, 1), 4: (False, 2), 2: (False, 3), 6: (False, 4)}
    if colour == 3:
        return has_plte and pixel == b"\x00"
    return colour in modes and modes[colour] == (has_plte, len(pixel))


def tar(raw: bytes) -> bool:
    """specs/tar.fan. Parseable in principle, but the fork's Earley parser needs minutes per
    archive (2-3 KB of `<byte>` terminals), so membership is decided here as well."""
    if len(raw) < 512 + 1024:
        return False
    header = raw[:512]
    fixed = {
        0: b"f" + b"\x00" * 99, 100: b"0000644\x00", 108: b"0000000\x00", 116: b"0000000\x00",
        136: b"00000000000\x00", 157: b"\x00" * 100, 257: b"ustar\x00", 263: b"00",
        265: b"\x00" * 32, 297: b"\x00" * 32, 329: b"\x00" * 8, 337: b"\x00" * 8,
        345: b"\x00" * 155, 500: b"\x00" * 12,
    }
    if any(header[offset:offset + len(value)] != value for offset, value in fixed.items()):
        return False
    size_field, typeflag = header[124:136], header[156:157]
    # The size field must be exactly "%011o\0" of a length <= 512 that the layout then confirms.
    try:
        length = int(size_field[:11], 8)
    except ValueError:
        return False
    if size_field != b"%011o\x00" % length or length > 512:
        return False
    if typeflag == b"0":
        if length < 1:
            return False
    elif typeflag != b"5" or length != 0:
        return False
    pad = (-length) % 512
    if len(raw) != 512 + length + pad + 1024:
        return False
    if raw[512 + length:] != b"\x00" * (pad + 1024):
        return False
    checksum = sum(header[:148]) + 256 + sum(header[156:])
    return header[148:156] == b"%06o\x00 " % checksum


_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_IEND = b"\x00\x00\x00\x00IEND\xaeB`\x82"
_PLTE_ONE_ENTRY = b"\x00\x00\x00\x03PLTE\x00\x00\x00\xa7z=\xda"
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def _png_chunks(raw: bytes) -> list[tuple[bytes, bytes]] | None:
    """The (type, data) chunks after the signature, each with its length and CRC-32 checked."""
    if raw[:8] != _PNG_SIGNATURE:
        return None
    chunks, offset = [], 8
    while offset < len(raw):
        length = int.from_bytes(raw[offset:offset + 4], "big")
        kind, data = raw[offset + 4:offset + 8], raw[offset + 8:offset + 8 + length]
        end = offset + 12 + length
        if end > len(raw) or raw[end - 4:end] != zlib.crc32(kind + data).to_bytes(4, "big"):
            return None
        chunks.append((kind, data))
        offset = end
    return chunks


def _png_scanlines(idat_data: bytes) -> bytes | None:
    """The scanlines whose zlib.compress is exactly `idat_data` (the `:=` pair of the spec)."""
    try:
        scanlines = zlib.decompress(idat_data)
    except zlib.error:
        return None
    return scanlines if zlib.compress(scanlines) == idat_data else None


def png25(raw: bytes) -> bool:
    """specs/png25.fan."""
    if raw[:8] != _PNG_SIGNATURE or raw[8:16] != b"\x00\x00\x00\rIHDR":
        return False
    data = raw[16:29]
    if raw[29:33] != zlib.crc32(b"IHDR" + data).to_bytes(4, "big"):
        return False
    if data[:9] != b"\x00\x00\x00\x02\x00\x00\x00\x02\x08" or data[10:] != b"\x00\x00\x00":
        return False
    colour = data[9]
    if colour not in _CHANNELS or not raw.endswith(_IEND):
        return False
    rest = raw[33:-len(_IEND)]
    if colour == 3:
        if not rest.startswith(_PLTE_ONE_ENTRY):
            return False
        rest = rest[len(_PLTE_ONE_ENTRY):]
    idat_data = rest[8:-4]
    if (len(rest) < 12 or rest[4:8] != b"IDAT" or rest[:4] != len(idat_data).to_bytes(4, "big")
            or rest[-4:] != zlib.crc32(b"IDAT" + idat_data).to_bytes(4, "big")):
        return False
    scanlines = _png_scanlines(idat_data)
    row = 2 * _CHANNELS[colour]
    if scanlines is None or len(scanlines) != 2 * (1 + row):
        return False
    rows = (scanlines[1:1 + row], scanlines[2 + row:])
    if scanlines[0] > 4 or scanlines[1 + row] > 4:
        return False
    return colour != 3 or rows == (b"\x00\x00", b"\x00\x00")


_PNG_RICH_ORDER = re.compile(r"IHDR (gAMA )?(sRGB )?(PLTE )?(tRNS )?(pHYs )?(tEXt )?IDAT IEND ")
_PNG_RICH_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_PNG_RICH_KEYWORDS = (b"Title", b"Author", b"Description", b"Comment", b"Software")
_U31 = 2**31 - 1


def png_rich(raw: bytes) -> bool:
    """specs/png_rich.fan. The colour-key and alpha-table tRNS slots are one chunk, because the
    colour type admits at most one of them."""
    chunks = _png_chunks(raw)
    if chunks is None or chunks[-1] != (b"IEND", b""):
        return False
    if not _PNG_RICH_ORDER.fullmatch("".join(k.decode("latin-1") + " " for k, _ in chunks)):
        return False
    data = dict(chunks)
    ihdr = data[b"IHDR"]
    if len(ihdr) != 13 or ihdr[10:] != b"\x00\x00\x00":
        return False
    width, height, depth, colour = struct.unpack_from(">IIBB", ihdr)
    if not (1 <= width <= 4 and 1 <= height <= 4) or depth not in _PNG_RICH_DEPTHS.get(colour, ()):
        return False
    gama, srgb, phys = data.get(b"gAMA"), data.get(b"sRGB"), data.get(b"pHYs")
    if gama is not None and (len(gama) != 4 or not 1 <= int.from_bytes(gama, "big") <= _U31):
        return False
    if srgb is not None and (len(srgb) != 1 or srgb[0] > 3):
        return False
    if srgb is not None and gama is not None and int.from_bytes(gama, "big") != 45455:
        return False
    if phys is not None:
        if len(phys) != 9:
            return False
        ppu_x, ppu_y, unit = struct.unpack(">IIB", phys)
        if ppu_x > _U31 or ppu_y > _U31 or unit > 1:
            return False
    text = data.get(b"tEXt")
    if text is not None:
        keyword, separator, words = text.partition(b"\x00")
        if keyword not in _PNG_RICH_KEYWORDS or not separator:
            return False
        if len(words) > 24 or any(not 0x20 <= byte <= 0x7E for byte in words):
            return False
    plte, trns = data.get(b"PLTE"), data.get(b"tRNS")
    if plte is not None and (not plte or len(plte) % 3 or len(plte) > 768):
        return False
    if colour == 3 and (plte is None or len(plte) != 3 * 2**depth):
        return False
    if colour in (0, 4) and plte is not None:
        return False
    if trns is not None:
        if colour in (4, 6):
            return False
        if colour == 3:
            if not 1 <= len(trns) <= 2**depth:
                return False
        elif len(trns) != (2 if colour == 0 else 6) or any(
                sample >= 2**depth for sample in struct.unpack(f">{len(trns) // 2}H", trns)):
            return False
    scanlines = _png_scanlines(data[b"IDAT"])
    row = (width * _CHANNELS[colour] * depth + 7) // 8
    if scanlines is None or len(scanlines) != height * (1 + row):
        return False
    return all(scanlines[y * (1 + row)] <= 4 for y in range(height))


_BMP_VERSIONS = (40, 108, 124)
_BMP_COMPRESSIONS = {1: (0,), 4: (0, 2), 8: (0, 1), 16: (0, 3), 24: (0,), 32: (0, 3)}
_BMP_MASKS = {16: (b"\x00\xf8\x00\x00\xe0\x07\x00\x00\x1f\x00\x00\x00",
                   b"\x00\x7c\x00\x00\xe0\x03\x00\x00\x1f\x00\x00\x00"),
              32: (b"\x00\x00\xff\x00\x00\xff\x00\x00\xff\x00\x00\x00",)}
# <calibrated_rgb> of a version 4 header and <srgb> of a version 5 header.
_BMP_V4_COLOUR_SPACE = struct.pack("<I9I3I", 0, 442811128, 228277512, 20723217, 383970076,
                                   767940153, 127990025, 193810399, 77524160, 1020591604,
                                   0x23333, 0x23333, 0x23333)
_BMP_V5_COLOUR_SPACE = b"BGRs" + bytes(48)


def bmp_rich(raw: bytes) -> bool:
    """specs/bmp_rich.fan. The run-length stream is checked with the specification's
    own rle_line_widths (zero padding included). With at most 4 pixels per line, a stream it accepts is also a
    derivation of <rle_stream>: at most 4 lines of at most 4 runs, encoded runs of count >= 1,
    absolute runs of 3 or 4 pixels whose data is 2 or 4 bytes."""
    spec = _spec_functions("specs/bmp_rich.fan")
    if len(raw) < 54 or raw[:2] != b"BM" or raw[6:10] != b"\x00" * 4:
        return False
    file_size, offset, size = struct.unpack_from("<I4xII", raw, 2)
    if file_size != len(raw) or size not in _BMP_VERSIONS or len(raw) < 14 + size:
        return False
    width, height, planes, bits, compression, image_size = struct.unpack_from("<iiHHII", raw, 18)
    used, important = struct.unpack_from("<II", raw, 46)
    if planes != 1 or bits not in _BMP_COMPRESSIONS or compression not in _BMP_COMPRESSIONS[bits]:
        return False
    rle = compression in (1, 2)
    if not (1 <= width <= 4 and 1 <= abs(height) <= 4) or (rle and height < 0) or important:
        return False
    if used not in ((0, 2**bits) if bits <= 8 else (0,)):
        return False
    position = 14 + size
    masks = None
    if size > 40:
        masks, alpha = raw[54:66], raw[66:70]
        if raw[70:122] != (_BMP_V4_COLOUR_SPACE if size == 108 else _BMP_V5_COLOUR_SPACE):
            return False
        if size == 124 and raw[122:138] != b"\x04" + b"\x00" * 15:
            return False
        if alpha not in ((bytes(4), b"\x00\x00\x00\xff") if compression == 3 and bits == 32
                         else (bytes(4),)):
            return False
    elif compression == 3:
        masks = raw[54:66]
        position += 12
    if masks is not None and masks not in (_BMP_MASKS[bits] if compression == 3 else (bytes(12),)):
        return False
    table = 4 * 2**bits if bits <= 8 else 0
    palette = raw[position:position + table]
    if len(palette) != table or any(palette[3::4]):
        return False
    position += table
    pixels = raw[position:]
    if offset != position or image_size != len(pixels) or not pixels:
        return False
    if rle:
        return spec["rle_line_widths"](pixels, compression == 2) == [width] * height
    packed = (width * bits + 7) // 8
    stride = (width * bits + 31) // 32 * 4
    if len(pixels) != abs(height) * stride:
        return False
    rows = range(abs(height))
    return not any(any(pixels[row * stride + packed:(row + 1) * stride]) for row in rows)


_WAVE_LARGE_WIDTHS = {1: (8, 16, 24, 32), 3: (32, 64), 6: (8,), 7: (8,)}
_WAVE_LARGE_GUID_TAIL = b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71"
_WAVE_LARGE_SPEAKERS = {1: 0x4, 2: 0x3, 3: 0x7, 4: 0x33, 5: 0x37, 6: 0x3F, 7: 0x13F, 8: 0x63F}
_WAVE_LARGE_INFO_IDS = frozenset(
    b"IARL IART ICMS ICMT ICOP ICRD ICRP IDIM IDPI IENG IGNR IKEY ILGT IMED INAM IPLT IPRD "
    b"ISBJ ISFT ISHP ISRC ISRF ITCH".split())
_WAVE_LARGE_TEXT = re.compile(rb"[\x20-\x7e]{0,24}")
_WAVE_LARGE_DATE = re.compile(rb"[0-9]{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])")


def _wave_large_fmt(body: bytes) -> tuple[int, int, int] | None:
    """(encoding, channels, block align) of a <fmt_body>, else None."""
    if len(body) not in (16, 18, 40):
        return None
    tag, channels, rate, byte_rate, block_align, bits = struct.unpack_from("<HHIIHH", body)
    if len(body) == 40:
        if tag != 0xFFFE or body[16:18] != b"\x16\x00" or body[26:] != _WAVE_LARGE_GUID_TAIL:
            return None
        valid_bits, mask, encoding = struct.unpack_from("<HIH", body, 18)
        if not 1 <= valid_bits <= bits or (encoding != 1 and valid_bits != bits):
            return None
        if mask not in (0, _WAVE_LARGE_SPEAKERS.get(channels)):
            return None
    else:
        encoding = tag
        if body[16:] not in ((b"", b"\x00\x00") if encoding == 1 else (b"\x00\x00",)):
            return None
    if bits not in _WAVE_LARGE_WIDTHS.get(encoding, ()) or not 1 <= channels <= 8:
        return None
    if body[7] != 0 or not 1 <= rate <= 384000:
        return None
    if block_align != channels * bits // 8 or byte_rate != rate * block_align:
        return None
    return encoding, channels, block_align


def _wave_large_info(items: bytes) -> bool:
    """Whether `items` is <info_item>{1,4}: text items, and ICRD items holding a date."""
    count, offset = 0, 0
    while offset < len(items):
        if offset + 8 > len(items) or items[offset:offset + 4] not in _WAVE_LARGE_INFO_IDS:
            return False
        size = int.from_bytes(items[offset + 4:offset + 8], "little")
        text = items[offset + 8:offset + 8 + size]
        pad = b"" if size % 2 == 0 else b"\x00"
        if len(text) != size or not text.endswith(b"\x00"):
            return False
        if not _WAVE_LARGE_TEXT.fullmatch(text[:-1]):
            return False
        if items[offset:offset + 4] == b"ICRD" and not _WAVE_LARGE_DATE.fullmatch(text[:-1]):
            return False
        if items[offset + 8 + size:offset + 8 + size + len(pad)] != pad:
            return False
        offset += 8 + size + len(pad)
        count += 1
    return 1 <= count <= 4


def wave_large(raw: bytes) -> bool:
    """specs/wave_large.fan. Its frames are a repetition of free bytes whose length
    each frame constraint fixes, which the fork's parser splits in many ways; this test reads
    the frame count from the data size instead."""
    if raw[:4] != b"RIFF" or raw[8:16] != b"WAVEfmt " or len(raw) < 20:
        return False
    if int.from_bytes(raw[4:8], "little") != len(raw) - 8:
        return False
    fmt_size = int.from_bytes(raw[16:20], "little")
    fmt = _wave_large_fmt(raw[20:20 + fmt_size])
    if fmt is None:
        return False
    encoding, _channels, block_align = fmt
    position = 20 + fmt_size
    chunks: dict[bytes, bytes] = {}
    for chunk_id in (b"fact", b"LIST", b"cue "):
        if raw[position:position + 4] == chunk_id:
            size = int.from_bytes(raw[position + 4:position + 8], "little")
            chunks[chunk_id] = raw[position + 8:position + 8 + size]
            if len(chunks[chunk_id]) != size or size % 2:  # these chunks are always even
                return False
            position += 8 + size
    if raw[position:position + 4] != b"data":
        return False
    size = int.from_bytes(raw[position + 4:position + 8], "little")
    samples = raw[position + 8:position + 8 + size]
    if len(samples) != size or raw[position + 8 + size:] != b"\x00" * (size % 2):
        return False
    frames, partial = divmod(size, block_align)
    if partial or not 1 <= frames <= 96 or size > 1024:
        return False
    if b"fact" in chunks and chunks[b"fact"] != frames.to_bytes(4, "little"):
        return False
    if b"fact" not in chunks and raw[20:22] != b"\x01\x00":  # all but plain PCM have it
        return False
    if b"LIST" in chunks:
        body = chunks[b"LIST"]
        if body[:4] != b"INFO" or not _wave_large_info(body[4:]):
            return False
    if b"cue " in chunks:
        body = chunks[b"cue "]
        count = int.from_bytes(body[:4], "little")
        if not 1 <= count <= 4 or len(body) != 4 + 24 * count:
            return False
        points = [struct.unpack_from("<II4sIII", body, 4 + 24 * i) for i in range(count)]
        if len({point[0] for point in points}) != count:
            return False
        for _cue_id, cue_position, data_id, chunk_start, block_start, offset in points:
            if (cue_position, data_id, chunk_start, block_start) != (offset, b"data", 0, 0):
                return False
            if offset >= (1 if encoding in (6, 7) else 16) or offset >= frames:
                return False
    return True


_PNG_LARGE_ORDER = re.compile(r"IHDR (cHRM )?(gAMA )?(sRGB )?(sBIT )?(PLTE )?(tRNS )?(bKGD )?"
                              r"(hIST )?(pHYs )?(oFFs )?(sPLT )?(tIME )?(eXIf )?"
                              r"((prVt|abCd|teSt) )?((tEXt|zTXt|iTXt) ){0,3}(IDAT )+IEND ")
# <exif_data>: the 0th directory's one entry points to the Exif directory, whose one entry is
# the Exif version 0232.
_PNG_LARGE_EXIF = tuple(head + struct.pack(order + "HHHII", 1, 0x8769, 4, 1, 26) + bytes(4)
                        + struct.pack(order + "HHHI", 1, 0x9000, 7, 4) + b"0232" + bytes(4)
                        for head, order in ((b"II*\x00\x08\x00\x00\x00", "<"),
                                            (b"MM\x00*\x00\x00\x00\x08", ">")))
_PNG_LARGE_SRGB_CHRM = (31270, 32900, 64000, 33000, 30000, 60000, 15000, 6000)
_PNG_LARGE_KEYWORDS = (b"Title", b"Author", b"Description", b"Copyright", b"Creation Time",
                       b"Software", b"Disclaimer", b"Warning", b"Source", b"Comment")
_PNG_LARGE_TEXT = re.compile(rb"[\x20-\x7e]{0,24}")
_PNG_LARGE_TRANSLATED = re.compile(rb"[\x20-\x7e]{0,8}")
_PNG_LARGE_LANGUAGES = (b"", b"en", b"de", b"x-klingon")


def _png_large_compressed_text(data: bytes) -> bool:
    """`zlib.compress(<text_string>)`: the stream of 0 to 24 printable characters."""
    try:
        text = zlib.decompress(data)
    except zlib.error:
        return False
    return bool(_PNG_LARGE_TEXT.fullmatch(text)) and zlib.compress(text) == data


def _png_large_text(kind: bytes, data: bytes) -> bool:
    """One <text_chunk> body: tEXt, zTXt, or iTXt without or with compression."""
    keyword, separator, rest = data.partition(b"\x00")
    if keyword not in _PNG_LARGE_KEYWORDS or not separator:
        return False
    if kind == b"tEXt":
        return bool(_PNG_LARGE_TEXT.fullmatch(rest))
    if kind == b"zTXt":
        return rest[:1] == b"\x00" and _png_large_compressed_text(rest[1:])
    if rest[:2] not in (b"\x00\x00", b"\x01\x00"):
        return False
    language, separator, rest = rest[2:].partition(b"\x00")
    translated, separator2, text = rest.partition(b"\x00")
    if language not in _PNG_LARGE_LANGUAGES or not separator or not separator2:
        return False
    if not _PNG_LARGE_TRANSLATED.fullmatch(translated):
        return False
    if data[len(keyword) + 1] == 1:
        return _png_large_compressed_text(text)
    return bool(_PNG_LARGE_TEXT.fullmatch(text))


def png_large(raw: bytes) -> bool:
    """specs/png_large.fan. The IDAT chunks are recomputed with the specification's
    own `idat_chunks` from the scanlines, a compression level from 0 to 9 and a chunk size from
    1 to 256 bytes, and the scanline layout with its `row_bytes` and `pass_size`. An indexed
    image's palette has one entry per index value, or one entry with blank scanlines (zero bytes
    after each filter type, zero bytes only with Adam7) and no bKGD chunk."""
    spec = _spec_functions("specs/png_large.fan")
    chunks = _png_chunks(raw)
    if chunks is None or chunks[-1] != (b"IEND", b""):
        return False
    if not _PNG_LARGE_ORDER.fullmatch("".join(k.decode("latin-1") + " " for k, _ in chunks)):
        return False
    data = {kind: body for kind, body in chunks}  # chunks other than IDAT and text occur once
    ihdr = data[b"IHDR"]
    if len(ihdr) != 13 or ihdr[10:12] != b"\x00\x00" or ihdr[12] > 1:
        return False
    width, height, depth, colour, interlace = struct.unpack_from(">IIBB2xB", ihdr)
    if not (1 <= width <= 16 and 1 <= height <= 16) or depth not in _PNG_RICH_DEPTHS.get(colour, ()):
        return False
    below = 2**depth
    chrm, gama, srgb, sbit = (data.get(k) for k in (b"cHRM", b"gAMA", b"sRGB", b"sBIT"))
    if chrm is not None and (len(chrm) != 32 or max(struct.unpack(">8I", chrm)) > 100000):
        return False
    if gama is not None and (len(gama) != 4 or not 1 <= int.from_bytes(gama, "big") <= _U31):
        return False
    if srgb is not None and (len(srgb) != 1 or srgb[0] > 3):
        return False
    if srgb is not None and gama is not None and int.from_bytes(gama, "big") != 45455:
        return False
    if srgb is not None and chrm is not None and struct.unpack(">8I", chrm) != _PNG_LARGE_SRGB_CHRM:
        return False
    if sbit is not None and (len(sbit) != {0: 1, 2: 3, 3: 3, 4: 2, 6: 4}[colour] or any(
            not 1 <= bits <= (8 if colour == 3 else depth) for bits in sbit)):
        return False
    plte, trns, bkgd, hist = (data.get(k) for k in (b"PLTE", b"tRNS", b"bKGD", b"hIST"))
    if colour == 3 and (plte is None or len(plte) not in (3, 3 * below)):
        return False
    if colour in (0, 4) and plte is not None:
        return False
    if plte is not None and (not 3 <= len(plte) <= 768 or len(plte) % 3):
        return False
    entries = len(plte) // 3 if plte is not None else 0
    samples = lambda body: all(s < below for s in struct.unpack(f">{len(body) // 2}H", body))
    if trns is not None:
        if colour == 3:
            if not 1 <= len(trns) <= entries:
                return False
        elif colour in (4, 6) or len(trns) != (2 if colour == 0 else 6) or not samples(trns):
            return False
    if bkgd is not None:
        if len(bkgd) != {0: 2, 2: 6, 3: 1, 4: 2, 6: 6}[colour]:
            return False
        if (bkgd[0] >= below or entries == 1) if colour == 3 else not samples(bkgd):
            return False
    if hist is not None and (colour != 3 or len(hist) != 2 * entries
                             or 0 in struct.unpack(f">{entries}H", hist)):
        return False
    phys, offs, splt, time, exif = (data.get(k) for k in (b"pHYs", b"oFFs", b"sPLT", b"tIME",
                                                           b"eXIf"))
    if offs is not None and (len(offs) != 9 or offs[8] > 1):
        return False
    if exif is not None and exif not in _PNG_LARGE_EXIF:
        return False
    if any(len(data.get(kind, b"")) > 16 for kind in (b"prVt", b"abCd", b"teSt")):
        return False
    if phys is not None:
        if len(phys) != 9:
            return False
        ppu_x, ppu_y, unit = struct.unpack(">IIB", phys)
        if ppu_x > _U31 or ppu_y > _U31 or unit > 1:
            return False
    if splt is not None:
        name, separator, rest = splt.partition(b"\x00")
        if name not in (b"Default", b"Web safe", b"Greys") or not separator or not rest:
            return False
        entry = {8: 6, 16: 10}.get(rest[0])
        if entry is None or len(rest) - 1 not in range(entry, 4 * entry + 1, entry):
            return False
        if any(rest[k - 2:k] != b"\x00\x00" for k in range(1 + 2 * entry, len(rest) + 1, entry)):
            return False  # the entries after the first have frequency zero
    if time is not None:
        if len(time) != 7:
            return False
        month, day, hour, minute, second = time[2:]
        days = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
        if not (1 <= month <= 12 and 1 <= day <= days[month - 1] and hour <= 23
                and minute <= 59 and second <= 59):
            return False
    if not all(_png_large_text(kind, body) for kind, body in chunks
               if kind in (b"tEXt", b"zTXt", b"iTXt")):
        return False

    parts = [body for kind, body in chunks if kind == b"IDAT"]
    idat = b"".join(len(body).to_bytes(4, "big") + b"IDAT" + body
                    + zlib.crc32(b"IDAT" + body).to_bytes(4, "big") for body in parts)
    try:
        scanlines = zlib.decompress(b"".join(parts))
    except zlib.error:
        return False
    # Every chunk but the last has the chunk size; a single chunk fits the largest size.
    size = len(parts[0]) if len(parts) > 1 else 256
    if not 1 <= size <= 256 or not any(
            spec["idat_chunks"](bytes([level, size - 1]) + scanlines) == idat
            for level in range(10)):
        return False
    layout = ([(width, height)] if not interlace else
              [(spec["pass_width"](n, width), spec["pass_height"](n, height)) for n in range(1, 8)])
    offset = 0
    for columns, rows in layout:
        if not columns or not rows:
            continue
        stride = 1 + spec["row_bytes"](columns, colour, depth)
        for _ in range(rows):
            if offset + stride > len(scanlines) or scanlines[offset] > 4:
                return False
            offset += stride
    if offset != len(scanlines):
        return False
    if colour == 3 and entries == 1:  # blank scanlines
        if interlace:
            return not any(scanlines)
        stride = 1 + spec["row_bytes"](width, colour, depth)
        return not any(any(scanlines[k + 1:k + stride]) for k in range(0, len(scanlines), stride))
    return True


_BMP_LARGE_VERSIONS = (40, 108, 124)
_BMP_LARGE_COMPRESSIONS = {1: (0,), 4: (0, 2), 8: (0, 1), 16: (0, 3), 24: (0,), 32: (0, 3)}
_BMP_LARGE_MASKS = {16: (b"\x00\xf8\x00\x00\xe0\x07\x00\x00\x1f\x00\x00\x00",
                        b"\x00\x7c\x00\x00\xe0\x03\x00\x00\x1f\x00\x00\x00"),
                   32: (b"\x00\x00\xff\x00\x00\xff\x00\x00\xff\x00\x00\x00",)}


def bmp_large(raw: bytes) -> bool:
    """specs/bmp_large.fan. Images of 1 to 16 pixels each way; the run-length stream
    (encoded, absolute, delta, end-of-line and end-of-bitmap codes) is read with the
    specification's own rle_line_widths. Run-length images have full 2^bits palettes, so a
    stream rle_line_widths accepts is also a derivation of the grammar's bounded runs and lines.
    An uncompressed image may have a two-entry palette (biClrUsed 2), and its 4 or 8-bit index
    rows hold the bytes 0 and 1 only."""
    spec = _spec_functions("specs/bmp_large.fan")
    if len(raw) < 54 or raw[:2] != b"BM" or raw[6:10] != b"\x00" * 4:
        return False
    file_size, offset, size = struct.unpack_from("<I4xII", raw, 2)
    if file_size != len(raw) or size not in _BMP_LARGE_VERSIONS or len(raw) < 14 + size:
        return False
    width, height, planes, bits, compression, image_size = struct.unpack_from("<iiHHII", raw, 18)
    used, important = struct.unpack_from("<II", raw, 46)
    if planes != 1 or bits not in _BMP_LARGE_COMPRESSIONS or compression not in _BMP_LARGE_COMPRESSIONS[bits]:
        return False
    rle = compression in (1, 2)
    side = 4 if rle else 16
    if not (1 <= width <= side and 1 <= abs(height) <= side) or (rle and height < 0) or important:
        return False
    if used not in ((0, 2**bits) if bits <= 8 else (0,)) + ((2,) if compression == 0 else ()):
        return False
    position = 14 + size
    masks = None
    if size > 40:
        masks, alpha = raw[54:66], raw[66:70]
        if raw[70:122] != (_BMP_V4_COLOUR_SPACE if size == 108 else _BMP_V5_COLOUR_SPACE):
            return False
        if size == 124 and raw[122:138] != b"\x04" + b"\x00" * 15:
            return False
        if alpha not in ((bytes(4), b"\x00\x00\x00\xff") if compression == 3 and bits == 32
                         else (bytes(4),)):
            return False
    elif compression == 3:
        masks = raw[54:66]
        position += 12
    if masks is not None and masks not in (_BMP_LARGE_MASKS[bits] if compression == 3 else (bytes(12),)):
        return False
    table = 8 if used == 2 else (4 * 2**bits if bits <= 8 else 0)
    palette = raw[position:position + table]
    if len(palette) != table or any(palette[3::4]):
        return False
    position += table
    pixels = raw[position:]
    if offset != position or image_size != len(pixels) or not pixels:
        return False
    if rle:
        return spec["rle_line_widths"](pixels, compression == 2) == [width] * height
    packed = (width * bits + 7) // 8
    stride = (width * bits + 31) // 32 * 4
    if len(pixels) != abs(height) * stride:
        return False
    rows = range(abs(height))
    if used == 2 and bits in (4, 8) and any(
            byte > 1 for row in rows for byte in pixels[row * stride:row * stride + packed]):
        return False
    return not any(any(pixels[row * stride + packed:(row + 1) * stride]) for row in rows)


_TGA_LARGE_RAW = (1, 2, 3)
_TGA_LARGE_RLE = (9, 10, 11)
_TGA_LARGE_GREY = (3, 11)
_TGA_LARGE_TRUECOLOUR = (2, 10)
_TGA_LARGE_MAPPED = (1, 9)


def _tga_large_rle_rows(stream, sample_bytes, width):
    """Pixels per scanline of a run-length packet stream (no run crossing a line), or None."""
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


def tga_large(raw: bytes) -> bool:
    """specs/tga_large.fan. Header, colour map and pixel data checked field by field;
    run-length streams read with a scanline-bounded packet reader."""
    if len(raw) < 18:
        return False
    (id_length, colourmap_type, image_type, cmap_first, cmap_length, cmap_entry_size,
     x_origin, y_origin, width, height, pixel_depth, descriptor) = struct.unpack_from(
        "<BBBHHBHHHHBB", raw, 0)
    if image_type not in _TGA_LARGE_RAW + _TGA_LARGE_RLE:
        return False
    if cmap_first or x_origin or y_origin or id_length > 4:
        return False
    side = 4 if image_type in _TGA_LARGE_RLE else 16
    if not (1 <= width <= side and 1 <= height <= side):
        return False
    if descriptor & ~0x2F or (descriptor & 0x0F) not in (0, 8):
        return False
    alpha = bool(descriptor & 0x0F)
    mapped = image_type in _TGA_LARGE_MAPPED
    if (colourmap_type == 1) != mapped:
        return False
    if mapped:
        if cmap_length != 256 or cmap_entry_size not in (16, 24) or pixel_depth != 8:
            return False
    else:
        if cmap_length or cmap_entry_size:
            return False
        if image_type in _TGA_LARGE_GREY:
            if pixel_depth != 8:
                return False
        elif pixel_depth not in (16, 24, 32):
            return False
    if alpha and not (image_type in _TGA_LARGE_TRUECOLOUR and pixel_depth == 32):
        return False
    position = 18 + id_length
    if len(raw) < position:
        return False
    if mapped:
        position += 256 * ((cmap_entry_size + 7) // 8)
        if len(raw) < position:
            return False
    pixels = raw[position:]
    if not pixels:
        return False
    sample_bytes = (pixel_depth + 7) // 8
    if image_type in _TGA_LARGE_RAW:
        return len(pixels) == width * height * sample_bytes
    return _tga_large_rle_rows(pixels, sample_bytes, width) == [width] * height


_TAR_LARGE_PATH = re.compile(rb"[a-zA-Z0-9._-]{1,8}(?:/[a-zA-Z0-9._-]{1,8}){0,3}")
_TAR_LARGE_USER = re.compile(rb"[a-z0-9_]{0,8}")
# Name, mode, uid, gid, size and mtime (header bytes 0 to 147) of a v7, ustar (and pax) or GNU
# header: octal text, v7 terminators in v7 headers, base-256 for large IDs and times in GNU ones.
_TAR_LARGE_BIG_ID = rb"\x80\x00\x00\x00(?:[\x01-\xff][\x00-\xff]{3}|\x00[\x20-\xff][\x00-\xff]{2})"
_TAR_LARGE_BIG_TIME = (rb"\x80\x00\x00\x00(?:[\x01-\x7f][\x00-\xff]{7}|\x00[\x01-\xff][\x00-\xff]{6}"
                       rb"|\x00\x00[\x01-\xff][\x00-\xff]{5}|\x00\x00\x00[\x02-\xff][\x00-\xff]{4})"
                       rb"|\xff\xff\xff\xff[\x80-\xff][\x00-\xff]{7}")
_TAR_LARGE_PRE = {
    "v7": re.compile(rb"[\x00-\xff]{100}(?:00[0-7]{4} \x00|  [0-7]{4} \x00)"
                     rb"(?:[0-7]{6} \x00| [0-7]{5} \x00){2}[0-7]{11} [0-7]{11} ", re.S),
    "ustar": re.compile(rb"[\x00-\xff]{100}(?:000[0-7]{4}\x00|00[0-7]{4} \x00)"
                        rb"(?:[0-7]{7}\x00|[0-7]{6} \x00){2}[0-7]{11}\x00[0-7]{11}\x00", re.S),
    "gnu": re.compile(rb"[\x00-\xff]{100}(?:000[0-7]{4}\x00|00[0-7]{4} \x00)"
                      rb"(?:[0-7]{7}\x00|[0-7]{6} \x00|" + _TAR_LARGE_BIG_ID + rb"){2}"
                      rb"[0-7]{11}\x00(?:[0-7]{11}\x00|" + _TAR_LARGE_BIG_TIME + rb")", re.S),
}
_TAR_LARGE_TIME = rb"[0-9]{1,18}(?:\.[0-9]{1,12})?"
_TAR_LARGE_FLAG = rb"(?:uchg|nouchg|schg|noschg|uappnd|sappnd|nodump|dump|opaque|hidden|arch|uunlnk)"
_TAR_LARGE_RECORD = re.compile(  # <keyword_value>
    rb"(?:path=[a-zA-Z0-9._-]{1,8}(?:/[a-zA-Z0-9._-]{1,8}){0,3}"
    rb"|(?:mtime|atime)=" + _TAR_LARGE_TIME + rb"|LIBARCHIVE\.creationtime=-?" + _TAR_LARGE_TIME +
    rb"|(?:uid|gid|SCHILY\.dev|SCHILY\.ino|SCHILY\.nlink|SCHILY\.devmajor|SCHILY\.devminor)"
    rb"=[0-9]{1,18}"
    rb"|(?:uname|gname)=[a-z0-9_]{0,8}|(?:comment|RHT\.security\.selinux)=[\x20-\x7e]{0,16}"
    rb"|hdrcharset=(?:ISO-IR 10646 2000 UTF-8|BINARY)"
    rb"|SCHILY\.xattr\.user\.[a-z]{1,8}=[\x20-\x7e]{0,16}"
    rb"|SCHILY\.fflags=" + _TAR_LARGE_FLAG + rb"(?:," + _TAR_LARGE_FLAG + rb"){0,2}"
    rb"|LIBARCHIVE\.symlinktype=(?:file|dir)"
    rb"|LIBARCHIVE\.xattr\.(?:[a-z.]|%[0-9A-F]{2}){1,8}"
    rb"=(?:[A-Za-z0-9+/]{4}){0,3}(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?)")
_TAR_LARGE_QUALIFIER = rb"(?:[a-z_][a-z0-9_]{0,7}|[0-9]{1,6})"
_TAR_LARGE_MODE = rb"(?:[r-][w-]?[x-]?|[w-][x-]?|[x-])"
_TAR_LARGE_ENTRIES = {  # the entries of <posix_acl>
    "user": rb"(?:user|u)::" + _TAR_LARGE_MODE, "group": rb"(?:group|g)::" + _TAR_LARGE_MODE,
    "named": rb"(?:user|u|group|g):" + _TAR_LARGE_QUALIFIER + b":" + _TAR_LARGE_MODE
             + rb"(?::[0-9]{1,6})?",
    "mask": rb"(?:mask|m)::?" + _TAR_LARGE_MODE, "other": rb"(?:other|o)::?" + _TAR_LARGE_MODE,
}


def _tar_large_posix(mark: bytes) -> bytes:
    """<posix_acl> (no `mark`) or <default_acl> (each entry after an optional `mark`)."""
    return b"|".join(b",".join(mark + _TAR_LARGE_ENTRIES[entry] for entry in entries)
                     for entries in (("user", "group", "other"), ("user", "group", "mask", "other"),
                                     ("user", "named", "group", "mask", "other")))



_TAR_LARGE_NFS4 = (rb"(?:owner@|group@|everyone@|(?:user|group):" + _TAR_LARGE_QUALIFIER
                   + rb"):[rwxpDdaARWcCos-]{1,14}:[fdinSFI-]{0,7}:(?:allow|deny|audit|alarm)"
                   rb"(?::[0-9]{1,6})?")
_TAR_LARGE_ACL = re.compile(  # <acl_value>
    rb"SCHILY\.acl\.access=(?:" + _tar_large_posix(b"") + rb")|SCHILY\.acl\.default=(?:"
    + _tar_large_posix(rb"(?:default:|d:)?") + rb")|SCHILY\.acl\.ace=" + _TAR_LARGE_NFS4
    + rb"(?:," + _TAR_LARGE_NFS4 + rb"){0,3}")
_TAR_LARGE_LINKPATH = re.compile(rb"linkpath=[a-zA-Z0-9._-]{1,8}(?:/[a-zA-Z0-9._-]{1,8}){0,3}")
_TAR_LARGE_TYPES = {"file": b"0\x007", "link": b"12", "device": b"34", "node": b"56"}
_TAR_LARGE_LONGLINK = b"././@LongLink" + bytes(87) + b"0000644\x000000000\x000000000\x00"


def _tar_large_text(field: bytes, pattern: re.Pattern, optional: bool = False) -> bool:
    """A NUL-padded text field (`<path> <name_pad>` and the like)."""
    text = field.split(b"\x00", 1)[0]
    return (field == text + bytes(len(field) - len(text))
            and (optional and text == b"" or pattern.fullmatch(text) is not None))


def _tar_large_records(body: bytes, spec: dict, comments: bool) -> list[str] | None:
    """The kinds ("plain", "acl", "linkpath") of the records that make up `body` exactly:
    `<pax_record>`, `<acl_record>` and `<linkpath_record>` (only `<global_record>`s, which
    are plain comment records, with `comments`)."""
    kinds, position = [], 0
    while position < len(body):
        digits = re.match(rb"[0-9]{1,3}", body[position:])
        if digits is None or body[position + len(digits[0]):][:1] != b" ":
            return None
        start = position + len(digits[0]) + 1
        end = body.find(b"\n", start)
        if end < 0:
            return None
        value = body[start:end]
        if comments and not value.startswith(b"comment="):
            return None
        kind = next((name for name, pattern in (("plain", _TAR_LARGE_RECORD),
                                                ("acl", _TAR_LARGE_ACL),
                                                ("linkpath", _TAR_LARGE_LINKPATH))
                     if pattern.fullmatch(value)), None)
        if kind is None or digits[0] != spec["pax_record_length"](value):
            return None
        position = end + 1
        kinds.append(kind)
    return kinds


def tar_large(raw: bytes) -> bool:
    """specs/tar_large.fan. The size and padding fields, the pax record lengths, the checksums
    and the hard-link rule are recomputed with the specification's own functions."""
    spec = _spec_functions("specs/tar_large.fan")
    if not spec["hard_links_resolve"](raw):
        return False
    position = 0

    def take(size: int) -> bytes | None:
        nonlocal position
        chunk = raw[position:position + size]
        position += size
        return chunk if len(chunk) == size else None

    def header(form: str, shape: str | None, extension: bytes | None = None) -> bytes | None:
        """One 512-byte header of the form and shape (or an extension header's typeflag)."""
        block = take(512)
        if block is None or _TAR_LARGE_PRE[form if form != "pax" else "ustar"].fullmatch(
                block[:148]) is None:
            return None
        if block[148:156] != spec["header_checksum"](block[:148], block[156:]):
            return None
        typeflag = block[156:157]
        if extension is not None:
            if typeflag != extension or any(block[157:257]):
                return None
        elif typeflag == b"" or typeflag not in _TAR_LARGE_TYPES[shape]:
            return None
        if extension in (b"L", b"K"):
            if not block.startswith(_TAR_LARGE_LONGLINK) or block[136:148] != b"00000000000\x00":
                return None
        elif not _tar_large_text(block[:100], _TAR_LARGE_PATH):
            return None
        if shape != "file" and extension is None and block[124:136] != (
                b"00000000000 " if form == "v7" else b"00000000000\x00"):
            return None
        if shape == "link":
            if not _tar_large_text(block[157:257], _TAR_LARGE_PATH):
                return None
        elif any(block[157:257]):
            return None
        if form == "v7":
            return block if not any(block[257:]) else None
        if block[257:265] != (b"ustar  \x00" if form == "gnu" else b"ustar\x0000"):
            return None
        if not (_tar_large_text(block[265:297], _TAR_LARGE_USER, True)
                and _tar_large_text(block[297:329], _TAR_LARGE_USER, True)):
            return None
        devices = block[329:345]
        if shape == "device":
            if re.fullmatch(rb"[0-7]{7}\x00[0-7]{7}\x00", devices) is None:
                return None
        elif devices not in (bytes(16), b"0000000\x000000000\x00"):
            return None
        if form == "gnu":
            return block if not any(block[345:]) else None
        if any(block[500:]) or not _tar_large_text(block[345:500], _TAR_LARGE_PATH, True):
            return None
        return block

    def body(block: bytes, limit: int, form: str = "ustar") -> bytes | None:
        """The data after a header whose size field gives its length, and its zero padding."""
        size = int(block[124:135], 8)
        field = spec["v7_octal_size" if form == "v7" else "octal_size"](size)
        if size > limit or block[124:136] != field:
            return None
        data = take(size)
        padding = take(len(spec["block_padding"](size)))
        return data if data is not None and padding == spec["block_padding"](size) else None

    def extension(typeflag: bytes) -> str | None:
        """An extension header and its body: "gnu" ('L', 'K'), "global" ('g'), and for 'x'
        "pax" (`<pax_extension>`) or "link" (`<link_extension>`, before a link only)."""
        block = header("gnu" if typeflag in b"LK" else "ustar", None, typeflag)
        data = None if block is None else body(block, 512)
        if data is None:
            return None
        if typeflag in b"LK":
            ok = data.endswith(b"\x00") and _TAR_LARGE_PATH.fullmatch(data[:-1]) is not None
            return "gnu" if ok else None
        kinds = _tar_large_records(data, spec, comments=typeflag == b"g")
        if kinds is None:
            return None
        if typeflag == b"g":
            return "global" if 1 <= len(kinds) <= 2 else None
        if kinds[-1:] == ["acl"]:
            kinds = kinds[:-1]
        if kinds[:1] == ["linkpath"] and kinds[1:].count("plain") == len(kinds) - 1 <= 3:
            return "link"
        return "pax" if 1 <= len(kinds) <= 4 and kinds.count("plain") == len(kinds) else None

    def member(form: str) -> bool:
        if form == "pax":
            kind = extension(b"x")
            if kind is None or (kind == "link"
                                and raw[position + 156:position + 157] not in (b"1", b"2")):
                return False
            form = "ustar"
        typeflag = raw[position + 156:position + 157]
        shape = next((s for s, flags in _TAR_LARGE_TYPES.items() if typeflag and typeflag in flags),
                     None)
        if form == "gnu":
            if typeflag == b"K":
                if not extension(b"K"):
                    return False
                typeflag = raw[position + 156:position + 157]
                if typeflag == b"L" and not extension(b"L"):
                    return False
                shape = "link" if raw[position + 156:position + 157] in b"12" else None
            elif typeflag == b"L":
                if not extension(b"L"):
                    return False
                typeflag = raw[position + 156:position + 157]
                shape = next((s for s, flags in _TAR_LARGE_TYPES.items()
                              if typeflag and typeflag in flags), None)
        if shape is None or (form == "v7" and shape == "device") or (
                form == "v7" and shape == "node" and typeflag != b"5"):
            return False
        block = header(form, shape)
        if block is None:
            return False
        return shape != "file" or body(block, 1100, form) is not None

    first = raw[:512]
    if first[156:157] in (b"x", b"g"):
        form = "pax"
    elif first[257:265] == b"ustar  \x00" or first[156:157] in (b"L", b"K"):
        form = "gnu"
    elif first[257:265] == b"ustar\x0000":
        form = "ustar"
    else:
        form = "v7"
    if form == "pax" and first[156:157] == b"g" and extension(b"g") is None:
        return False
    count = 0
    while raw[position:] != bytes(1024):
        if count == 4 or position >= len(raw) or not member(form):
            return False
        count += 1
    return count >= 1


CHECKERS = {"png": png, "tar": tar, "png25": png25,
            "png_rich": png_rich, "bmp_rich": bmp_rich, "wave_large": wave_large,
            "png_large": png_large,
            "bmp_large": bmp_large,
            "tga_large": tga_large,
            "tar_large": tar_large}
