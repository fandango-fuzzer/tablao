"""Independent validity oracles of PNG, BMP, TGA, CBOR and TAR.

Each takes the raw bytes of one generated output and returns True iff it is a genuinely well-formed
instance, judged by an INDEPENDENT checker: a real image loader (Pillow), a real archive reader
(stdlib tarfile), or a hand-written structural decoder that re-derives lengths/CRCs from the serialized
bytes. Deliberately stricter than Fandango's own constraint check, so "valid per the grammar but
malformed on disk" is caught.
"""

from __future__ import annotations

import io
import struct
import tarfile
import zlib


def valid_png(raw: bytes) -> bool:
    """Validate a non-interlaced PNG, including its colour/palette and image data rules.

    This is independent of both the Fandango constraints and the parser under test.  The
    campaign's PNG grammar emits non-interlaced images; returning False for Adam7 keeps
    the oracle explicit rather than silently accepting an image it has not checked.
    """
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        return False
    i, chunks = 8, []
    while i + 12 <= len(raw):
        length = int.from_bytes(raw[i:i + 4], "big")
        end = i + 12 + length
        if end > len(raw):
            return False
        ctype, data = raw[i + 4:i + 8], raw[i + 8:i + 8 + length]
        if raw[i + 8 + length:end] != zlib.crc32(ctype + data).to_bytes(4, "big"):
            return False
        chunks.append((ctype, data))
        i = end
        if ctype == b"IEND":
            break
    if i != len(raw) or len(chunks) < 3 or chunks[0][0] != b"IHDR":
        return False
    if chunks[-1] != (b"IEND", b"") or sum(t == b"IHDR" for t, _ in chunks) != 1:
        return False
    ihdr = chunks[0][1]
    if len(ihdr) != 13:
        return False
    width, height = struct.unpack(">II", ihdr[:8])
    depth, colour, compression, filtering, interlace = ihdr[8:]
    allowed = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8),
               4: (8, 16), 6: (8, 16)}
    if (not width or not height or depth not in allowed.get(colour, ())
            or compression != 0 or filtering != 0 or interlace != 0):
        return False

    pltes = [(j, data) for j, (t, data) in enumerate(chunks) if t == b"PLTE"]
    idats = [j for j, (t, _) in enumerate(chunks) if t == b"IDAT"]
    if not idats or idats != list(range(idats[0], idats[-1] + 1)):
        return False
    if len(pltes) > 1 or (pltes and pltes[0][0] >= idats[0]):
        return False
    if (colour == 3 and not pltes) or (colour in (0, 4) and pltes):
        return False
    nentries = 0
    if pltes:
        nbytes = len(pltes[0][1])
        if not 3 <= nbytes <= 768 or nbytes % 3:
            return False
        nentries = nbytes // 3
        if colour == 3 and nentries > 1 << depth:
            return False

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    row_bytes = (width * channels * depth + 7) // 8
    bpp = max(1, (channels * depth + 7) // 8)
    try:
        decompressor = zlib.decompressobj()
        pixels = decompressor.decompress(b"".join(chunks[j][1] for j in idats))
        pixels += decompressor.flush()
    except zlib.error:
        return False
    if (not decompressor.eof or decompressor.unused_data or decompressor.unconsumed_tail
            or len(pixels) != height * (row_bytes + 1)):
        return False

    prior = bytearray(row_bytes)
    for y in range(height):
        row = pixels[y * (row_bytes + 1):(y + 1) * (row_bytes + 1)]
        filt, encoded = row[0], row[1:]
        if filt > 4:
            return False
        decoded = bytearray(row_bytes)
        for x, value in enumerate(encoded):
            left = decoded[x - bpp] if x >= bpp else 0
            above = prior[x]
            upper_left = prior[x - bpp] if x >= bpp else 0
            if filt == 1:
                value += left
            elif filt == 2:
                value += above
            elif filt == 3:
                value += (left + above) // 2
            elif filt == 4:
                p = left + above - upper_left
                distances = (abs(p - left), abs(p - above), abs(p - upper_left))
                value += (left, above, upper_left)[distances.index(min(distances))]
            decoded[x] = value & 0xff
        if colour == 3:
            mask = (1 << depth) - 1
            for x in range(width):
                index = (decoded[x * depth // 8] >> (8 - depth - (x * depth % 8))) & mask
                if index >= nentries:
                    return False
        prior = decoded
    return True


def valid_bmp(raw: bytes) -> bool:
    """A genuine BMP: a real image loader (Pillow) opens and fully decodes it."""
    try:
        from PIL import Image
        Image.open(io.BytesIO(raw)).load()
        return True
    except Exception:
        return False


def valid_tga(raw: bytes) -> bool:
    """A genuine TGA: a real image loader (Pillow) opens and fully decodes it."""
    try:
        from PIL import Image
        Image.open(io.BytesIO(raw), formats=["TGA"]).load()
        return True
    except Exception:
        return False


def valid_cbor(raw: bytes) -> bool:
    """A single well-formed CBOR data item consuming ALL bytes (RFC 8949, definite lengths).

    Independent recursive decoder (no cbor2): parses exactly one item, checks it ends at len(raw)."""
    def item(b, i):
        if i >= len(b):
            raise ValueError
        ib = b[i]; mt = ib >> 5; ai = ib & 0x1F; i += 1
        if ai < 24:
            arg = ai
        elif ai == 24:
            arg = b[i]; i += 1
        elif ai == 25:
            arg = struct.unpack(">H", b[i:i + 2])[0]; i += 2
        elif ai == 26:
            arg = struct.unpack(">I", b[i:i + 4])[0]; i += 4
        elif ai == 27:
            arg = struct.unpack(">Q", b[i:i + 8])[0]; i += 8
        else:
            raise ValueError
        if mt in (0, 1, 7):
            return i
        if mt in (2, 3):
            end = i + arg
            if end > len(b):
                raise ValueError
            return end
        if mt == 4:
            for _ in range(arg):
                i = item(b, i)
            return i
        if mt == 5:
            for _ in range(arg * 2):
                i = item(b, i)
            return i
        if mt == 6:
            return item(b, i)
        raise ValueError

    try:
        return item(raw, 0) == len(raw)
    except Exception:
        return False


def valid_tar(raw: bytes) -> bool:
    """Valid iff a real tar parser reads >=1 entry with a matching header checksum (stdlib
    `tarfile` validates the checksum + octal size in TarInfo._frombuf)."""
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tf:  # 'r:' = uncompressed
            return sum(1 for _ in tf) >= 1
    except (tarfile.TarError, OSError, ValueError):
        return False


VALIDATORS = {
    "png": valid_png,
    "bmp": valid_bmp,
    "tga": valid_tga,
    "cbor": valid_cbor,
    "tar": valid_tar,
}
