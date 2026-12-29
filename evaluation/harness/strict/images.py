"""Whether an image input is valid under its format's standard, beyond its specification.

`violations(family, raw)` names the rules an input breaks, for the families png, bmp and tga;
an input with none is strictly valid. A message without a prefix is a MUST-level rule
of the standard. A message starting "uncertain:" is a rule whose documentation is ambiguous. A
structure the check cannot walk gives "unchecked: ...". With `should=True` the result also
holds SHOULD-level rules, prefixed "should:", which do not make an input invalid.

  png  ISO/IEC 15948, W3C PNG Third Edition: chunk layout, naming, CRC, order and
       multiplicity (5.3, 5.4, 5.6), IHDR (11.2.1), PLTE (11.2.2), IDAT and the zlib stream
       (10.1, 11.2.3), filter types (9.2), palette indices (4.5), the ancillary chunks of
       11.3, and oFFs of the PNG extensions 1.5.0. The contents of iCCP, cICP, mDCV, cLLI and
       the APNG chunks are reported unchecked.
  bmp  Microsoft BITMAPFILEHEADER, BITMAPINFOHEADER, BITMAPV4HEADER, BITMAPV5HEADER and
       RGBQUAD, "Bitmap Storage" and "Bitmap Compression".
  tga  Truevision TGA 2.0: header fields, image types, colour map, run-length packets, footer.
"""
from __future__ import annotations

import re
import struct
import zlib


def violations(family: str, raw: bytes, should: bool = False) -> list[str]:
    check = {"png": png, "bmp": bmp, "tga": tga}.get(family)
    if check is None:
        return []
    found: list[str] = []
    try:
        check(raw, found)
    except Exception as exc:  # a structure the check cannot walk is not judged strictly valid
        kind = type(exc)
        name = kind.__name__
        if kind.__module__ != "builtins":
            name = f"{kind.__module__}.{name}"
        found.append(f"unchecked: {family}: {name}")
    if not should:
        found = [m for m in found if not m.startswith("should:")]
    return sorted(set(found))


# --- png ---------------------------------------------------------------------------------------

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
# Public chunk types defined by the Third Edition and the registered extensions.
PNG_KNOWN = {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"cHRM", b"gAMA", b"iCCP", b"sBIT",
             b"sRGB", b"cICP", b"mDCV", b"cLLI", b"tEXt", b"zTXt", b"iTXt", b"bKGD", b"hIST",
             b"pHYs", b"sPLT", b"eXIf", b"tIME", b"acTL", b"fcTL", b"fdAT", b"oFFs", b"pCAL",
             b"sCAL", b"gIFg", b"gIFx", b"gIFt", b"fRAc", b"sTER", b"dSIG"}
BEFORE_PLTE = {b"cHRM", b"gAMA", b"iCCP", b"sBIT", b"sRGB", b"cICP", b"mDCV", b"cLLI"}
AFTER_PLTE = {b"bKGD", b"hIST", b"tRNS"}
BEFORE_IDAT = BEFORE_PLTE | AFTER_PLTE | {b"PLTE", b"acTL", b"eXIf", b"pHYs", b"sPLT", b"oFFs",
                                          b"pCAL", b"sCAL", b"sTER"}
ONCE = BEFORE_PLTE | AFTER_PLTE | {b"IHDR", b"PLTE", b"IEND", b"acTL", b"eXIf", b"pHYs", b"tIME",
                                   b"oFFs", b"pCAL", b"sCAL", b"sTER"}
# Table 17: the only gAMA and cHRM values that accompany sRGB.
SRGB_GAMA = 45455
SRGB_CHRM = (31270, 32900, 64000, 33000, 30000, 60000, 15000, 6000)
ADAM7 = ((0, 8, 0, 8), (4, 8, 0, 8), (0, 4, 4, 8), (2, 4, 0, 4), (0, 2, 2, 4), (1, 2, 0, 2),
         (0, 1, 1, 2))
BCP47 = re.compile(
    r"^(?:(?:[a-z]{2,3}(?:-[a-z]{3}){0,3}|[a-z]{4}|[a-z]{5,8})(?:-[a-z]{4})?"
    r"(?:-(?:[a-z]{2}|[0-9]{3}))?(?:-(?:[a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*"
    r"(?:-[0-9a-wy-z](?:-[a-z0-9]{2,8})+)*(?:-x(?:-[a-z0-9]{1,8})+)?"
    r"|x(?:-[a-z0-9]{1,8})+)$")


def _latin1_name(name: bytes) -> bool:
    """Keyword and palette-name rule (11.3.3.1): 1 to 79 bytes of 0x20-7E and 0xA1-FF, with no
    leading, trailing or consecutive spaces."""
    return (1 <= len(name) <= 79 and all(0x20 <= c <= 0x7E or 0xA1 <= c for c in name)
            and not name.startswith(b" ") and not name.endswith(b" ") and b"  " not in name)


def _zlib(data: bytes, where: str, found: list[str]):
    """The decompressed zlib datastream, checking 10.1: method 8, window at most 32768, no
    preset dictionary, header check, a complete stream. None if it cannot be read."""
    if len(data) < 2:
        found.append(f"png: {where} zlib stream truncated")
        return None
    cmf, flg = data[0], data[1]
    if cmf & 0x0F != 8 or cmf >> 4 > 7:
        found.append(f"png: {where} zlib method not deflate with a 32K window")
    if flg & 0x20:
        found.append(f"png: {where} zlib preset dictionary")
    if (cmf * 256 + flg) % 31:
        found.append(f"png: {where} zlib header check")
    d = zlib.decompressobj()
    try:
        out = d.decompress(data)
    except zlib.error:
        found.append(f"png: {where} zlib stream invalid")
        return None
    if not d.eof:
        found.append(f"png: {where} zlib stream incomplete")
        return None
    if d.unused_data:
        tag = "should: png" if where == "IDAT" else "uncertain: png"
        found.append(f"{tag}: {where} data after the zlib stream")
    return out


def _row_bytes(width: int, colour: int, depth: int) -> int:
    return (width * CHANNELS[colour] * depth + 7) // 8


def _unfilter(data: bytes, width: int, height: int, colour: int, depth: int, interlace: int,
              found: list[str]):
    """The reconstructed rows of each pass as (pass width, rows), or None. Checks the filter
    types (9.2) and that the data holds exactly the scanlines the header implies."""
    passes = [(0, 1, 0, 1)] if interlace == 0 else ADAM7
    bpp = max(1, CHANNELS[colour] * depth // 8)
    out, pos = [], 0
    need = 0
    for x0, dx, y0, dy in passes:
        pw = max(0, (width - x0 + dx - 1) // dx)
        ph = max(0, (height - y0 + dy - 1) // dy)
        if pw and ph:
            need += ph * (1 + _row_bytes(pw, colour, depth))
    if need > len(data):
        found.append("png: image data shorter than the IHDR dimensions")
        return None
    for x0, dx, y0, dy in passes:
        pw = max(0, (width - x0 + dx - 1) // dx)
        ph = max(0, (height - y0 + dy - 1) // dy)
        if not pw or not ph:
            continue
        rb = _row_bytes(pw, colour, depth)
        prior, rows = bytearray(rb), []
        for _ in range(ph):
            if pos + 1 + rb > len(data):
                found.append("png: image data shorter than the IHDR dimensions")
                return None
            ftype, line = data[pos], bytearray(data[pos + 1:pos + 1 + rb])
            pos += 1 + rb
            if ftype > 4:
                found.append("png: filter type outside 0-4")
                return None
            for i in range(rb):
                a = line[i - bpp] if i >= bpp else 0
                b = prior[i]
                c = prior[i - bpp] if i >= bpp else 0
                if ftype == 1:
                    line[i] = (line[i] + a) & 0xFF
                elif ftype == 2:
                    line[i] = (line[i] + b) & 0xFF
                elif ftype == 3:
                    line[i] = (line[i] + ((a + b) >> 1)) & 0xFF
                elif ftype == 4:
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                    line[i] = (line[i] + pred) & 0xFF
            rows.append(bytes(line))
            prior = line
        out.append((pw, rows))
    if pos != len(data):
        found.append("png: image data longer than the IHDR dimensions")
    return out


def _indices(rows_by_pass, depth: int):
    """Palette indices of an indexed image's pixels."""
    used = set()
    for pw, rows in rows_by_pass:
        for row in rows:
            if depth == 8:
                used.update(row[:pw])
            else:
                per = 8 // depth
                mask = (1 << depth) - 1
                for x in range(pw):
                    used.add((row[x // per] >> (8 - depth * (x % per + 1))) & mask)
    return used


def _exif(data: bytes, found: list[str]) -> None:
    """eXIf (11.3.4.5): a TIFF header in either byte order and a walkable 0th IFD."""
    head = data[:4]
    if head not in (b"II*\x00", b"MM\x00*"):
        found.append("png: eXIf without a TIFF header")
        return
    order = "<" if head[:2] == b"II" else ">"
    if len(data) < 8:
        found.append("png: eXIf profile truncated")
        return
    ifd = struct.unpack(order + "I", data[4:8])[0]
    if ifd < 8 or ifd + 2 > len(data):
        found.append("png: eXIf 0th IFD outside the profile")
        return
    count = struct.unpack(order + "H", data[ifd:ifd + 2])[0]
    if ifd + 2 + 12 * count + 4 > len(data):
        found.append("png: eXIf 0th IFD overruns the profile")
        return
    if count == 0:
        # TIFF 6.0 (on which Exif rests): "each IFD must have at least one entry"; Exif 2.3
        # also marks tags of the 0th IFD mandatory. PNG only names the APP1 layout.
        found.append("uncertain: png: eXIf 0th IFD has no entries")
    nxt = struct.unpack(order + "I", data[ifd + 2 + 12 * count:ifd + 6 + 12 * count])[0]
    if nxt and nxt + 2 > len(data):
        found.append("png: eXIf next IFD outside the profile")


DAYS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def _time(data: bytes, found: list[str]) -> None:
    if len(data) != 7:
        found.append("png: tIME length not 7")
        return
    year, month, day, hour, minute, second = struct.unpack(">HBBBBB", data)
    if not (1 <= month <= 12 and 1 <= day <= 31 and hour <= 23 and minute <= 59 and second <= 60):
        found.append("png: tIME field out of range")
        return
    leap_year = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days = DAYS[month - 1] if month != 2 else (29 if leap_year else 28)
    if day > days:
        found.append("uncertain: png: tIME day beyond its month")
    if second == 60 and not (hour == 23 and minute == 59 and (month, day) in ((6, 30), (12, 31))):
        found.append("uncertain: png: tIME second 60 outside a leap second")


def _text(ctype: bytes, data: bytes, found: list[str]) -> None:
    name = ctype.decode()
    if b"\x00" not in data:
        found.append(f"png: {name} without a keyword separator")
        return
    keyword, rest = data.split(b"\x00", 1)
    if not _latin1_name(keyword):
        found.append(f"png: {name} keyword outside its rules")
    if ctype == b"tEXt":
        text = rest
        if b"\x00" in text:
            found.append("png: tEXt text holds a null")
    elif ctype == b"zTXt":
        if not rest:
            found.append("png: zTXt without a compression method")
            return
        if rest[0] != 0:
            found.append("png: zTXt compression method not 0")
            return
        text = _zlib(rest[1:], "zTXt", found)
        if text is None:
            return
        if b"\x00" in text:
            found.append("png: zTXt text holds a null")
    else:
        if len(rest) < 2:
            found.append("png: iTXt truncated")
            return
        flag, method, rest = rest[0], rest[1], rest[2:]
        if flag not in (0, 1):
            found.append("png: iTXt compression flag not 0 or 1")
        if method != 0:
            found.append("png: iTXt compression method not 0")
        parts = rest.split(b"\x00", 2)
        if len(parts) < 3:
            found.append("png: iTXt without its null separators")
            return
        language, translated, text = parts
        try:
            lang = language.decode("ascii").lower()
        except UnicodeDecodeError:
            lang = "\x00"
        if language and not BCP47.match(lang):
            found.append("png: iTXt language tag not a well-formed BCP 47 tag")
        try:
            translated.decode("utf-8")
        except UnicodeDecodeError:
            found.append("png: iTXt translated keyword not UTF-8")
        if flag == 1 and method == 0:
            text = _zlib(text, "iTXt", found)
            if text is None:
                return
        if b"\x00" in text:
            found.append("png: iTXt text holds a null")
        try:
            text.decode("utf-8")
        except UnicodeDecodeError:
            found.append("png: iTXt text not UTF-8")
        return
    if any(c < 0x20 and c != 0x0A or 0x7F <= c <= 0xA0 for c in text):
        # 11.3.3.1 restricts tEXt and zTXt to printable Latin-1 plus LF; 11.3.3.2 says
        # other characters "have no defined meaning".
        found.append(f"uncertain: png: {name} text outside printable Latin-1 and LF")


def png(raw: bytes, found: list[str]) -> None:
    if raw[:8] != PNG_SIGNATURE:
        found.append("png: no PNG signature")
        return
    pos, chunks = 8, []
    while pos < len(raw):
        if pos + 12 > len(raw):
            found.append("png: truncated chunk")
            break
        length = struct.unpack(">I", raw[pos:pos + 4])[0]
        ctype = raw[pos + 4:pos + 8]
        if length > 0x7FFFFFFF:
            found.append("png: chunk length above 2^31-1")
            return
        if pos + 12 + length > len(raw):
            found.append("png: chunk overruns the datastream")
            return
        data = raw[pos + 8:pos + 8 + length]
        crc = struct.unpack(">I", raw[pos + 8 + length:pos + 12 + length])[0]
        if zlib.crc32(ctype + data) != crc:
            found.append(f"png: {ctype!r} CRC mismatch")
        if not all(0x41 <= c <= 0x5A or 0x61 <= c <= 0x7A for c in ctype):
            found.append("png: chunk type not four ISO 646 letters")
            return
        chunks.append((ctype, data))
        pos += 12 + length
        if ctype == b"IEND":
            break
    if pos < len(raw):
        found.append("uncertain: png: bytes after IEND")
    if not chunks or chunks[0][0] != b"IHDR":
        found.append("png: IHDR not first")
        return
    if chunks[-1][0] != b"IEND":
        found.append("png: IEND not last")
    ihdr = chunks[0][1]
    if len(ihdr) != 13:
        found.append("png: IHDR length not 13")
        return
    width, height, depth, colour, comp, filt, inter = struct.unpack(">IIBBBBB", ihdr)
    if not (1 <= width <= 0x7FFFFFFF and 1 <= height <= 0x7FFFFFFF):
        found.append("png: IHDR width or height outside 1..2^31-1")
    if colour not in DEPTHS:
        found.append("png: IHDR colour type undefined")
        return
    if depth not in DEPTHS[colour]:
        found.append("png: bit depth not allowed for the colour type")
        return
    if comp != 0:
        found.append("png: IHDR compression method not 0")
    if filt != 0:
        found.append("png: IHDR filter method not 0")
    if inter not in (0, 1):
        found.append("png: IHDR interlace method not 0 or 1")
        return

    seen, counts = [], {}
    idat_done = plte_seen = False
    idat_data, palette, trns, hist, srgb, gama, chrm = [], None, None, None, None, None, None
    splt_names = set()
    plte_at = next((k for k, (t, _) in enumerate(chunks) if t == b"PLTE"), None)
    for index, (ctype, data) in enumerate(chunks):
        counts[ctype] = counts.get(ctype, 0) + 1
        name = ctype.decode()
        if index and ctype == b"IHDR":
            found.append("png: more than one IHDR")
        if ctype[2] & 0x20:
            found.append("png: chunk type with a lowercase third letter")
        if ctype not in PNG_KNOWN and not ctype[1] & 0x20:
            found.append(f"png: unregistered public chunk {name}")
        if ctype == b"IDAT":
            if idat_done:
                found.append("png: IDAT chunks not consecutive")
            idat_data.append(data)
        elif idat_data:
            idat_done = True
        if ctype in ONCE and counts[ctype] == 2:
            found.append(f"png: more than one {name}")
        if ctype in BEFORE_IDAT and idat_data:
            found.append(f"png: {name} after IDAT")
        if ctype in BEFORE_PLTE and plte_seen:
            found.append(f"png: {name} after PLTE")
        if ctype == b"PLTE":
            plte_seen = True
        if ctype in AFTER_PLTE and plte_at is not None and index < plte_at:
            found.append(f"png: {name} before PLTE")
        seen.append(ctype)

        if ctype == b"IEND" and data:
            found.append("png: IEND not empty")
        elif ctype == b"PLTE":
            if len(data) % 3 or not 3 <= len(data) <= 768:
                found.append("png: PLTE length not 3 to 768 in steps of 3")
            if colour in (0, 4):
                found.append("png: PLTE for a greyscale colour type")
            if colour == 3 and len(data) // 3 > 2 ** depth:
                found.append("png: PLTE more entries than the bit depth allows")
            if palette is None:
                palette = len(data) // 3
        elif ctype == b"tRNS":
            trns = data
            if colour in (4, 6):
                found.append("png: tRNS for a colour type with alpha")
            elif colour == 0 and len(data) != 2 or colour == 2 and len(data) != 6:
                found.append("png: tRNS length wrong for the colour type")
            elif colour in (0, 2):
                for k in range(0, len(data), 2):
                    if struct.unpack(">H", data[k:k + 2])[0] >= 2 ** depth:
                        found.append("should: png: tRNS sample above the bit depth")
            elif colour == 3 and palette is not None and len(data) > palette:
                found.append("png: tRNS more alpha values than palette entries")
        elif ctype == b"cHRM":
            if len(data) != 32:
                found.append("png: cHRM length not 32")
            else:
                chrm = struct.unpack(">8I", data)
                if max(chrm) > 0x7FFFFFFF:
                    found.append("png: cHRM value above 2^31-1")
        elif ctype == b"gAMA":
            if len(data) != 4:
                found.append("png: gAMA length not 4")
            else:
                gama = struct.unpack(">I", data)[0]
                if gama > 0x7FFFFFFF:
                    found.append("png: gAMA value above 2^31-1")
                if gama == 0:
                    found.append("uncertain: png: gAMA of zero")
        elif ctype == b"sRGB":
            if len(data) != 1:
                found.append("png: sRGB length not 1")
            else:
                srgb = data[0]
                if srgb > 3:
                    found.append("png: sRGB rendering intent outside 0-3")
        elif ctype == b"sBIT":
            want = {0: 1, 2: 3, 3: 3, 4: 2, 6: 4}[colour]
            top = 8 if colour == 3 else depth
            if len(data) != want:
                found.append("png: sBIT length wrong for the colour type")
            elif any(not 1 <= b <= top for b in data):
                found.append("png: sBIT depth outside 1..sample depth")
        elif ctype == b"bKGD":
            want = {0: 2, 4: 2, 2: 6, 6: 6, 3: 1}[colour]
            if len(data) != want:
                found.append("png: bKGD length wrong for the colour type")
            elif colour == 3:
                if palette is not None and data[0] >= palette:
                    found.append("uncertain: png: bKGD index beyond the palette")
            else:
                for k in range(0, len(data), 2):
                    if struct.unpack(">H", data[k:k + 2])[0] >= 2 ** depth:
                        found.append("should: png: bKGD sample above the bit depth")
        elif ctype == b"hIST":
            hist = data
            if palette is None:
                found.append("png: hIST without PLTE")
            elif len(data) != 2 * palette:
                found.append("png: hIST not one entry per palette entry")
        elif ctype == b"pHYs":
            if len(data) != 9:
                found.append("png: pHYs length not 9")
            else:
                ppx, ppy, unit = struct.unpack(">IIB", data)
                if max(ppx, ppy) > 0x7FFFFFFF:
                    found.append("png: pHYs value above 2^31-1")
                if unit > 1:
                    found.append("png: pHYs unit not 0 or 1")
                if ppx == 0 or ppy == 0:
                    found.append("uncertain: png: pHYs zero pixels per unit")
        elif ctype == b"sPLT":
            if b"\x00" not in data:
                found.append("png: sPLT without a name separator")
                continue
            pname, rest = data.split(b"\x00", 1)
            if not _latin1_name(pname):
                found.append("png: sPLT palette name outside its rules")
            if pname in splt_names:
                found.append("png: sPLT palette names not distinct")
            splt_names.add(pname)
            if not rest or rest[0] not in (8, 16):
                found.append("png: sPLT sample depth not 8 or 16")
                continue
            size = 6 if rest[0] == 8 else 10
            entries = rest[1:]
            if len(entries) % size:
                found.append("png: sPLT entries not whole")
                continue
            freqs = [struct.unpack(">H", entries[k + size - 2:k + size])[0]
                     for k in range(0, len(entries), size)]
            if any(a < b for a, b in zip(freqs, freqs[1:])):
                found.append("png: sPLT entries not in decreasing frequency")
        elif ctype == b"eXIf":
            _exif(data, found)
        elif ctype == b"tIME":
            _time(data, found)
        elif ctype in (b"tEXt", b"zTXt", b"iTXt"):
            _text(ctype, data, found)
        elif ctype == b"oFFs":
            if len(data) != 9:
                found.append("png: oFFs length not 9")
            else:
                x, y, unit = struct.unpack(">iiB", data)
                if -0x80000000 in (x, y):
                    # PNG 1.2 2.1, which pngext cites, limits signed integers to
                    # -(2^31-1)..2^31-1; the Third Edition no longer states it.
                    found.append("uncertain: png: oFFs position -2^31")
                if unit > 1:
                    found.append("png: oFFs unit not 0 or 1")
        elif ctype in (b"iCCP", b"cICP", b"mDCV", b"cLLI", b"acTL", b"fcTL", b"fdAT", b"pCAL",
                       b"sCAL", b"sTER", b"gIFg", b"gIFx", b"gIFt", b"fRAc", b"dSIG"):
            found.append(f"unchecked: png: {name} contents")

    if colour == 3 and palette is None:
        found.append("png: indexed colour without PLTE")
    if not idat_data:
        found.append("png: no IDAT")
        return
    if srgb is not None and gama is not None and gama != SRGB_GAMA:
        found.append("png: gAMA other than 45455 with sRGB")
    if srgb is not None and chrm is not None and tuple(chrm) != SRGB_CHRM:
        found.append("png: cHRM other than the sRGB values with sRGB")
    if counts.get(b"iCCP") and srgb is not None:
        found.append("should: png: sRGB and iCCP together")

    stream = _zlib(b"".join(idat_data), "IDAT", found)
    if stream is None:
        return
    rows = _unfilter(stream, width, height, colour, depth, inter, found)
    if rows is None or colour != 3 or palette is None:
        return
    used = _indices(rows, depth)
    if any(i >= palette for i in used):
        found.append("png: palette index beyond the PLTE entries")
    if hist is not None and len(hist) == 2 * palette:
        freqs = struct.unpack(f">{palette}H", hist)
        if any(freqs[i] == 0 for i in used if i < palette):
            found.append("png: hIST zero for a used palette entry")


# --- bmp ---------------------------------------------------------------------------------------

BI_RGB, BI_RLE8, BI_RLE4, BI_BITFIELDS, BI_JPEG, BI_PNG = 0, 1, 2, 3, 4, 5
LCS_CALIBRATED_RGB, LCS_SRGB, LCS_WINDOWS = 0, 0x73524742, 0x57696E20
PROFILE_LINKED, PROFILE_EMBEDDED = 0x4C494E4B, 0x4D424544
INTENTS = (1, 2, 4, 8)


def _contiguous(mask: int) -> bool:
    if mask == 0:
        return True
    low = mask & -mask
    return (mask + low) & mask == 0


def _rle(data: bytes, width: int, height: int, four: bool, colours: int,
         found: list[str]) -> None:
    """Walk an RLE8 or RLE4 stream (Bitmap Compression)."""
    x = y = i = 0
    beyond = past = False
    name = "RLE4" if four else "RLE8"

    def index_ok(value: int) -> None:
        if colours and value >= colours:
            found.append(f"bmp: {name} index beyond the colour table")

    while True:
        if i + 2 > len(data):
            found.append(f"uncertain: bmp: {name} stream without end of bitmap")
            return
        count, value = data[i], data[i + 1]
        i += 2
        if count:
            if four:
                index_ok(value >> 4)
                if count > 1:
                    index_ok(value & 0x0F)
            else:
                index_ok(value)
            x += count
            if x > width:
                past = True
            if y >= height:
                beyond = True
        elif value == 0:
            x, y = 0, y + 1
        elif value == 1:
            break
        elif value == 2:
            if i + 2 > len(data):
                found.append(f"bmp: {name} delta truncated")
                return
            x, y = x + data[i], y + data[i + 1]
            i += 2
            if x > width or y > height:
                past = True
        else:
            size = (value + 1) // 2 if four else value
            body = data[i:i + size]
            if len(body) < size:
                found.append(f"bmp: {name} absolute run truncated")
                return
            for k in range(value):
                index_ok((body[k // 2] >> (0 if k % 2 else 4)) & 0x0F if four else body[k])
            pad = data[i + size:i + size + (size & 1)]
            if size & 1:
                if len(pad) < 1:
                    found.append(f"bmp: {name} absolute run truncated")
                    return
                if pad != b"\x00":
                    # RLE8: "each run must be zero-padded to end on a 16-bit word boundary";
                    # RLE4: "each run must be aligned on a word boundary", no value given.
                    found.append("bmp: RLE8 absolute run padding not zero" if not four else
                                 "uncertain: bmp: RLE4 absolute run padding not zero")
            i += size + (size & 1)
            x += value
            if x > width:
                past = True
            if y >= height:
                beyond = True
    if past:
        found.append(f"uncertain: bmp: {name} run or delta past the line end")
    if beyond:
        found.append(f"uncertain: bmp: {name} pixels beyond the last row")
    if i < len(data):
        found.append(f"uncertain: bmp: {name} data after end of bitmap")


def bmp(raw: bytes, found: list[str]) -> None:
    if raw[:2] != b"BM":
        found.append("bmp: bfType not BM")
        return
    bf_size, r1, r2, off = struct.unpack_from("<IHHI", raw, 2)
    if bf_size != len(raw):
        found.append("bmp: bfSize not the file size")
    if r1 or r2:
        found.append("bmp: bfReserved not zero")
    size = struct.unpack_from("<I", raw, 14)[0]
    if size not in (40, 108, 124):
        found.append("unchecked: bmp: info header size not 40, 108 or 124")
        return
    (width, height, planes, bits, comp, size_image, _xppm, _yppm, used,
     important) = struct.unpack_from("<iiHHIIiiII", raw, 18)
    if planes != 1:
        found.append("bmp: biPlanes not 1")
    if bits not in (0, 1, 4, 8, 16, 24, 32):
        found.append("bmp: biBitCount not a defined value")
        return
    if comp not in (BI_RGB, BI_RLE8, BI_RLE4, BI_BITFIELDS, BI_JPEG, BI_PNG):
        found.append("bmp: biCompression undefined")
        return
    if comp in (BI_JPEG, BI_PNG):
        found.append("unchecked: bmp: JPEG or PNG payload")
        return
    if width <= 0:
        found.append("uncertain: bmp: biWidth not positive")
        return
    if height == 0:
        found.append("uncertain: bmp: biHeight zero")
        return
    if height < 0 and comp not in (BI_RGB, BI_BITFIELDS):
        found.append("bmp: top-down image compressed")
    if comp == BI_RLE8 and bits != 8 or comp == BI_RLE4 and bits != 4:
        found.append("bmp: RLE compression at the wrong bit count")
    if comp == BI_BITFIELDS and bits not in (16, 32):
        found.append("bmp: BI_BITFIELDS outside 16 and 32 bpp")
    if bits == 0:
        found.append("bmp: biBitCount 0 without a JPEG or PNG payload")
        return

    pos = 14 + size
    masks = None
    if size == 40 and comp == BI_BITFIELDS:
        masks = struct.unpack_from("<III", raw, pos) + (0,)
        pos += 12
    elif size >= 108:
        masks = struct.unpack_from("<IIII", raw, 54)
        cstype = struct.unpack_from("<I", raw, 70)[0]
        if size == 108 and cstype != LCS_CALIBRATED_RGB:
            # bV4CSType documents only LCS_CALIBRATED_RGB; LOGCOLORSPACE has more.
            found.append("uncertain: bmp: V4 bV4CSType other than LCS_CALIBRATED_RGB")
        if size == 124:
            if cstype not in (LCS_CALIBRATED_RGB, LCS_SRGB, LCS_WINDOWS, PROFILE_LINKED,
                              PROFILE_EMBEDDED):
                found.append("bmp: V5 bV5CSType undefined")
            intent, _data, _size, reserved = struct.unpack_from("<IIII", raw, 122)
            if intent not in INTENTS:
                found.append("bmp: V5 bV5Intent undefined")
            if reserved:
                found.append("should: bmp: V5 bV5Reserved not zero")
            if cstype in (PROFILE_LINKED, PROFILE_EMBEDDED):
                found.append("unchecked: bmp: V5 profile data")
    if comp == BI_BITFIELDS and masks is not None:
        rgb = masks[:3] if size == 40 else masks
        if not all(_contiguous(m) for m in rgb):
            found.append("bmp: BI_BITFIELDS mask bits not contiguous")
        if any(a & b for k, a in enumerate(rgb) for b in rgb[k + 1:]):
            found.append("should: bmp: BI_BITFIELDS masks overlap")
        if any(m >> bits for m in rgb):
            found.append("uncertain: bmp: BI_BITFIELDS mask beyond the bit count")

    if bits <= 8:
        if used > 2 ** bits:
            found.append("bmp: biClrUsed above 2^biBitCount")
        entries = used if used else 2 ** bits
    else:
        entries = used
    if important > (entries if entries else 2 ** min(bits, 24)):
        found.append("uncertain: bmp: biClrImportant above the colour count")
    table = raw[pos:pos + 4 * entries]
    if len(table) < 4 * entries:
        found.append("bmp: colour table truncated")
        return
    if any(table[k + 3] for k in range(0, len(table), 4)):
        found.append("bmp: RGBQUAD rgbReserved not zero")
    end_table = pos + 4 * entries
    if off < end_table:
        found.append("bmp: bfOffBits inside the headers or colour table")
        return
    if off > end_table:
        found.append("uncertain: bmp: gap between colour table and bitmap bits")
    pixels = raw[off:]
    rows = abs(height)
    stride = (width * bits + 31) // 32 * 4
    if comp in (BI_RGB, BI_BITFIELDS):
        need = stride * rows
        if size_image and size_image != need:
            found.append("bmp: biSizeImage not the image size")
        if comp == BI_BITFIELDS and size_image == 0:
            found.append("bmp: biSizeImage zero outside BI_RGB")
        if len(pixels) < need:
            found.append("bmp: pixel array shorter than the image")
            return
        if len(pixels) > need:
            found.append("uncertain: bmp: bytes after the pixel array")
        if bits <= 8:
            per = 8 // bits
            mask = (1 << bits) - 1
            for r in range(rows):
                row = pixels[r * stride:(r + 1) * stride]
                for x in range(width):
                    v = (row[x // per] >> (8 - bits * (x % per + 1))) & mask
                    if v >= entries:
                        found.append("bmp: pixel index beyond the colour table")
                        return
    else:
        if size_image == 0:
            found.append("bmp: biSizeImage zero outside BI_RGB")
        stream = pixels[:size_image] if size_image else pixels
        if size_image and len(pixels) != size_image:
            found.append("bmp: biSizeImage not the RLE stream size")
        _rle(stream, width, rows, comp == BI_RLE4, entries, found)


# --- tga ---------------------------------------------------------------------------------------

def tga(raw: bytes, found: list[str]) -> None:
    if len(raw) < 18:
        found.append("tga: header truncated")
        return
    (id_len, cmap_type, itype, cmap_first, cmap_len, cmap_size, x0, y0, width, height, depth,
     desc) = struct.unpack_from("<BBBHHBHHHHBB", raw, 0)
    if 2 <= cmap_type <= 127:
        found.append("tga: colour map type reserved")
    if itype not in (0, 1, 2, 3, 9, 10, 11, 32, 33) and itype < 128:
        found.append("tga: image type reserved")
        return
    if itype in (32, 33) or itype >= 128:
        found.append("unchecked: tga: image type outside 1-3 and 9-11")
        return
    if itype in (1, 9) and cmap_type != 1:
        found.append("tga: colour-mapped image without colour map type 1")
    if itype in (2, 3, 10, 11) and cmap_type != 0:
        found.append("tga: true-colour or black-and-white image with a colour map type")
    if cmap_type == 0 and (cmap_first or cmap_len or cmap_size):
        found.append("should: tga: colour map specification not zero without a map")
    if desc & 0xC0:
        found.append("tga: image descriptor bits 7-6 not zero")
    alpha = desc & 0x0F
    if cmap_type == 1 and cmap_size not in (15, 16, 24, 32):
        found.append("uncertain: tga: colour map entry size not 15, 16, 24 or 32")
    if itype in (2, 10):
        if depth == 24 and alpha:
            found.append("uncertain: tga: 24-bit pixels with attribute bits")
        if depth == 16 and alpha > 1:
            found.append("uncertain: tga: 16-bit pixels with more than one attribute bit")
        if depth == 32 and alpha != 8:
            found.append("should: tga: 32-bit pixels without 8 attribute bits")
    if alpha > depth:
        found.append("tga: more attribute bits than the pixel depth")
    pos = 18 + id_len
    if cmap_type == 1:
        entry = (cmap_size + 7) // 8
        pos += cmap_len * entry
    if pos > len(raw):
        found.append("tga: image ID or colour map truncated")
        return
    if itype == 0:
        return
    if width == 0 or height == 0:
        found.append("uncertain: tga: zero width or height")
        return
    sample = (depth + 7) // 8
    limit = cmap_first + cmap_len

    def check_index(value: bytes) -> None:
        if itype in (1, 9) and cmap_type == 1:
            idx = int.from_bytes(value, "little")
            if not cmap_first <= idx < limit:
                found.append("uncertain: tga: colour map index outside the map")

    total = width * height
    if itype in (1, 2, 3):
        need = total * sample
        if pos + need > len(raw):
            found.append("tga: image data shorter than width x height pixels")
            return
        if itype == 1:
            for k in range(total):
                check_index(raw[pos + k * sample:pos + (k + 1) * sample])
        pos += need
    else:
        done, crossed = 0, False
        while done < total:
            if pos >= len(raw):
                found.append("tga: run-length data shorter than width x height pixels")
                return
            head = raw[pos]
            pos += 1
            count = (head & 0x7F) + 1
            n = sample if head & 0x80 else count * sample
            if pos + n > len(raw):
                found.append("tga: run-length packet truncated")
                return
            for k in range(0, n, sample):
                check_index(raw[pos + k:pos + k + sample])
            pos += n
            if done // width != (done + count - 1) // width:
                crossed = True
            done += count
        if done > total:
            found.append("tga: run-length packets beyond width x height pixels")
        if crossed:
            found.append("should: tga: run-length packet crossing a scan line")
    rest = raw[pos:]
    if len(rest) >= 26 and rest[-18:-2] == b"TRUEVISION-XFILE":
        footer = rest[-26:]
        if footer[24:26] != b".\x00":
            found.append("tga: footer not ending in '.' and a null")
        ext, dev = struct.unpack_from("<II", footer, 0)
        if ext:
            if ext + 495 > len(raw) - 26:
                found.append("tga: extension area outside the file")
            elif struct.unpack_from("<H", raw, ext)[0] != 495:
                found.append("should: tga: extension size not 495")
            else:
                for start, n in ((2, 41), (43, 81), (124, 81), (205, 81), (286, 81),
                                 (379, 41), (426, 41)):
                    if raw[ext + start + n - 1] != 0:
                        found.append("tga: extension text field without a final null")
        if dev:
            found.append("unchecked: tga: developer area")
    elif rest:
        found.append("should: tga: bytes after the image data without a footer")
