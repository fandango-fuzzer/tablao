"""Strict validity of tar and WAVE inputs under their standards.

`violations(family, raw)` names the rules of the format's standard that an input breaks, beyond
what its specification and its lenient oracle check. An input with no message is strictly valid.
A message "<family>: <rule>" names a MUST-level or grammar rule; a message that starts with
"uncertain: " names a rule whose force is unclear (no normative keyword, a withdrawn or draft
document, a historical convention, or a rule about data rather than encoding). Families other
than tar and wave have no checks here. The function never raises: a structure the checks cannot
walk gives "unchecked: <reason>".

  tar   POSIX.1-2024 pax (ustar and pax interchange formats), the GNU tar manual, tar(5).
  wave  RIFF (Multimedia Programming Interface and Data Specifications 1.0), the 1994 Multimedia
        Data Standards Update (rev. 3), WAVEFORMATEX (mmreg.h), WAVEFORMATEXTENSIBLE (ksmedia.h).

Readings where the sources leave room: an mtime beyond int64 is uncertain (tar(5) gives GNU
base-256 time fields 95 bits, and no standard bounds mtime to time_t); of the uid and gid range
only negative values break a rule (POSIX defines user and group IDs as non-negative integers;
the bound 2^32-1 has no source); base-256 fields decode as the GNU manual says for every leading
byte.
"""
from __future__ import annotations

import re
import struct

U = "uncertain: "


def violations(family: str, raw: bytes) -> list[str]:
    check = {"tar": tar, "wave": wave}.get(family)
    if check is None:
        return []
    try:
        return sorted(set(check(bytes(raw))))
    except Exception as exc:  # a structure the checks cannot walk is not judged strictly valid
        truncated = isinstance(exc, (struct.error, IndexError))
        return [f"unchecked: {'truncated or malformed structure' if truncated else type(exc).__name__}"]


# --- tar ---------------------------------------------------------------------------------------

ZERO_BLOCK = bytes(512)
OCTAL = re.compile(rb"([0-7]+)([ \0]+)")          # POSIX ustar: leading zero-filled, terminated
OCTAL_V7 = re.compile(rb" *([0-7]+)([ \0]+)")     # v7: leading spaces were common (tar(5))
V7_ENDS = {"mode": b" \0", "uid": b" \0", "gid": b" \0", "size": b" ", "mtime": b" "}
PAX_TIME = re.compile(rb"-?[0-9]+(?:\.[0-9]+)?")


def _cstr(field: bytes) -> bytes:
    return field.split(b"\0", 1)[0]


def _tar_number(field: bytes, name: str, form: str, found: list[str]) -> int | None:
    """The value of a numeric header field; its encoding problems go to `found`."""
    if field[0] & 0x80:  # base-256: high bit set, the rest a two's-complement number
        if form != "gnu":
            found.append(f"tar: base-256 {name} outside a GNU header")
        bits = 8 * len(field) - 1
        value = int.from_bytes(field, "big") & ((1 << bits) - 1)
        value = value - (1 << bits) if value >> (bits - 1) else value
        if form == "gnu" and field[0] not in (0x80, 0xFF):
            found.append("tar: base-256 leading byte other than 0x80 or 0xff (reserved, GNU manual)")
        if form == "gnu" and 0 <= value < 8 ** (len(field) - 1):
            found.append(f"tar: base-256 {name} that fits the octal field (reserved, GNU manual)")
        return value
    match = (OCTAL_V7 if form == "v7" else OCTAL).fullmatch(field)
    if not match:
        found.append(f"tar: {name} field not {'octal' if form == 'v7' else 'leading zero-filled octal'}"
                     " with space or NUL terminators")
        digits = re.search(rb"[0-7]+", field)
        return int(digits.group(), 8) if digits else None
    if form == "v7" and name in V7_ENDS and not field.endswith(V7_ENDS[name]):
        found.append(U + "tar: v7 numeric field terminators differ from the Version 7 convention")
    return int(match.group(1), 8)


def _tar_form(block: bytes) -> str | None:
    if block[257:263] == b"ustar\0" and block[263:265] == b"00":
        return "ustar"
    if block[257:265] == b"ustar  \0":
        return "gnu"
    if not block[257:].strip(b"\0"):
        return "v7"
    return None


def _norm(path: bytes) -> bytes:
    while path.startswith(b"./"):
        path = path[2:]
    return path.rstrip(b"/")


def _pax_records(data: bytes, found: list[str]) -> list[tuple[bytes, bytes]]:
    records, pos = [], 0
    while pos < len(data):
        match = re.match(rb"([0-9]+) ", data[pos:pos + 32])
        if not match:
            found.append("tar: pax extended header data not a sequence of records")
            break
        length = int(match.group(1))
        record = data[pos:pos + length]
        if length < len(match.group()) + 2 or pos + length > len(data) or record[-1:] != b"\n":
            found.append("tar: pax record length does not end the record at its newline")
            break
        if match.group(1).startswith(b"0"):
            found.append(U + "tar: pax record length with leading zeros")
        body = record[len(match.group()):-1]
        keyword, equals, value = body.partition(b"=")
        if not equals or not keyword:
            found.append("tar: pax record without keyword=value")
        records.append((keyword, value))
        pos += length
    return records


def _acl_invalid(kind: str, text: str) -> bool:
    """Whether a SCHILY.acl.access or .default value is not a valid POSIX.1e ACL in text form."""
    owner = group = other = mask = 0
    named = set()
    for entry in text.split(","):
        parts = entry.split(":")
        if parts[0] in ("default", "d"):
            if kind == "access":
                return True
            parts = parts[1:]
        if not parts:
            return True
        tag = {"u": "user", "g": "group", "o": "other", "m": "mask"}.get(parts[0], parts[0])
        if tag in ("user", "group"):
            if len(parts) not in (3, 4):
                return True
            qualifier, perms = parts[1], parts[2]
            if qualifier:
                if (tag, qualifier) in named:
                    return True
                named.add((tag, qualifier))
            elif tag == "user":
                owner += 1
            else:
                group += 1
        elif tag in ("other", "mask"):
            if len(parts) == 3 and parts[1] == "":
                perms = parts[2]
            elif len(parts) == 2:
                perms = parts[1]
            else:
                return True
            if tag == "other":
                other += 1
            else:
                mask += 1
        else:
            return True
        letters = perms.replace("-", "")
        if not re.fullmatch(r"[rwx-]{1,3}", perms) or len(set(letters)) != len(letters):
            return True
    return owner != 1 or group != 1 or other != 1 or mask > 1 or (named and mask != 1)


def _pax_check(records, found, globals_: dict) -> dict[bytes, bytes]:
    """Check the values of one extended header's records; return keyword -> value."""
    values = {}
    binary = globals_.get(b"hdrcharset") == b"BINARY"
    for keyword, value in records:
        if keyword == b"hdrcharset":
            binary = value == b"BINARY"
        try:
            keyword.decode("utf-8")
            if not (binary and keyword in (b"path", b"linkpath", b"uname", b"gname")):
                value.decode("utf-8")
        except UnicodeDecodeError:
            found.append("tar: pax record not UTF-8")
        if keyword in (b"mtime", b"atime", b"ctime") and value:
            if not PAX_TIME.fullmatch(value):
                found.append("tar: pax time not a decimal number of seconds")
            elif value.startswith(b"-"):
                found.append(U + "tar: negative pax time (non-portable, POSIX rationale)")
        if keyword == b"ctime":
            found.append(U + "tar: pax keyword ctime, not defined by POSIX.1-2024 (reserved name)")
        if keyword in (b"uid", b"gid", b"size") and value and not re.fullmatch(rb"[0-9]+", value):
            found.append(f"tar: pax {keyword.decode()} not a decimal number")
        if keyword in (b"SCHILY.acl.access", b"SCHILY.acl.default") and value:
            if _acl_invalid(keyword.decode()[11:], value.decode("utf-8", "replace")):
                found.append(U + "tar: SCHILY.acl value not a valid POSIX.1e ACL")
        values[keyword] = value
    return values


def tar(raw: bytes) -> list[str]:
    found: list[str] = []
    offset = 0
    archived: set[bytes] = set()
    global_values: dict[bytes, bytes] = {}
    pending: dict[bytes, bytes] | None = None   # 'x' records for the next member
    long_name = long_link = None                # GNU 'L' and 'K' bodies for the next member
    ended = False
    while offset + 512 <= len(raw):
        block = raw[offset:offset + 512]
        if block == ZERO_BLOCK:
            if raw[offset + 512:offset + 1024] != ZERO_BLOCK:
                found.append("tar: archive does not end in two zero blocks")
            ended = True
            break
        form = _tar_form(block)
        if form is None:
            found.append("tar: magic and version neither ustar 00, GNU nor v7")
            form = "ustar"
        typeflag = block[156:157]
        nums = {}
        for name, lo, hi in (("mode", 100, 108), ("uid", 108, 116), ("gid", 116, 124),
                             ("size", 124, 136), ("mtime", 136, 148)):
            nums[name] = _tar_number(block[lo:hi], name, form, found)
        if typeflag in (b"3", b"4") and form != "v7":
            for name, lo, hi in (("devmajor", 329, 337), ("devminor", 337, 345)):
                _tar_number(block[lo:hi], name, form, found)
        # Checksum: the octal sum of the header with the checksum field read as spaces.
        chk = block[148:156]
        match = (OCTAL_V7 if form == "v7" else OCTAL).fullmatch(chk)
        total = sum(block[:148]) + 8 * 32 + sum(block[156:])
        if not match:
            found.append("tar: checksum field not octal with terminators")
        elif int(match.group(1), 8) != total:
            found.append("tar: header checksum wrong")
        if form == "gnu":
            for name in ("uid", "gid"):
                if nums[name] is not None and nums[name] < 0:
                    found.append(f"tar: negative {name} (POSIX user and group IDs are non-negative)")
            if nums["mtime"] is not None and not -(1 << 63) <= nums["mtime"] < (1 << 63):
                found.append(U + "tar: mtime beyond int64 (time_t range)")
        if form != "v7":
            for name, lo, hi in (("uname", 265, 297), ("gname", 297, 329)):
                if b"\0" not in block[lo:hi]:
                    found.append(f"tar: {name} not NUL-terminated")
        if form == "ustar" and not (typeflag in b"01234567xg" or b"A" <= typeflag <= b"Z"
                                    or typeflag == b"\0"):
            found.append("tar: reserved typeflag")
        size = nums["size"] if nums["size"] and nums["size"] > 0 else 0
        has_data = typeflag not in (b"1", b"2", b"3", b"4", b"5", b"6")
        data_end = offset + 512 + (-(-size // 512) * 512 if has_data else 0)
        data = raw[offset + 512:offset + 512 + size] if has_data else b""
        if has_data and data_end > len(raw):
            found.append("tar: member data runs past the archive")
        if typeflag in (b"x", b"g"):
            if pending is not None:
                found.append("tar: pax extended header not followed by a file header")
            records = _pax_records(data, found)
            values = _pax_check(records, found, global_values)
            if typeflag == b"g":
                global_values.update(values)
            else:
                pending = values
            offset = data_end
            continue
        if typeflag in (b"L", b"K") and form == "gnu":
            body = _cstr(data)
            if typeflag == b"L":
                long_name = body
            else:
                long_link = body
            offset = data_end
            continue
        # A member header: its path and link name after the extensions.
        name, link = _cstr(block[0:100]), _cstr(block[157:257])
        if form == "ustar" and block[345:346] != b"\0":
            name = _cstr(block[345:500]) + b"/" + name
        overrides = dict(global_values)
        overrides.update(pending or {})
        if long_name is not None:
            name = long_name
        if long_link is not None:
            if typeflag not in (b"1", b"2"):
                found.append(U + "tar: GNU long link header before a member that is not a link")
            link = long_link
        if overrides.get(b"path"):
            name = overrides[b"path"]
        if overrides.get(b"linkpath"):
            link = overrides[b"linkpath"]
        if typeflag in (b"1", b"2"):
            if nums["size"]:
                found.append(("tar: " if form != "v7" else U + "tar: ") + "link with nonzero size")
            if not link:
                found.append("tar: link without a link name")
            if typeflag == b"1" and _norm(link) not in archived:
                found.append("tar: hard link to a file not previously archived")
        archived.add(_norm(name))
        pending, long_name, long_link = None, None, None
        offset = data_end
    if not ended:
        found.append("tar: archive does not end in two zero blocks")
    if pending is not None or long_name is not None or long_link is not None:
        found.append("tar: extension header without a following member")
    return found


# --- wave --------------------------------------------------------------------------------------

PCM_GUID_TAIL = b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71"
DATE = re.compile(rb"[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])")


def wave(raw: bytes) -> list[str]:
    found: list[str] = []
    if raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        return ["wave: not a RIFF WAVE form"]
    riff_size = struct.unpack_from("<I", raw, 4)[0]
    if 8 + riff_size > len(raw):
        found.append("wave: RIFF size beyond the file")
    elif 8 + riff_size < len(raw):
        found.append(U + "wave: bytes after the RIFF chunk")
    chunks, offset, limit = [], 12, min(len(raw), 8 + riff_size)
    while offset + 8 <= limit:
        cid, size = raw[offset:offset + 4], struct.unpack_from("<I", raw, offset + 4)[0]
        body = raw[offset + 8:offset + 8 + size]
        if len(body) < size:
            found.append("wave: chunk runs past the RIFF chunk")
        if size & 1 and raw[offset + 8 + size:offset + 9 + size] != b"\x00":
            found.append("wave: odd chunk without a zero pad byte")
        chunks.append((cid, body))
        offset += 8 + size + (size & 1)
    ids = [c for c, _ in chunks]
    for cid in (b"fmt ", b"data"):
        if ids.count(cid) != 1:
            found.append(f"wave: not exactly one {cid.decode().strip()} chunk")
    if b"fmt " not in ids or b"data" not in ids:
        return found
    if ids.index(b"fmt ") > ids.index(b"data"):
        found.append("wave: fmt chunk after the data chunk")
    if any(cid in ids and not ids.index(b"fmt ") < ids.index(cid) < ids.index(b"data")
           for cid in (b"fact", b"cue ")):
        found.append(U + "wave: fact or cue chunk outside the WAVE form order")
    fmt = dict(chunks)[b"fmt "]
    data = dict(chunks)[b"data"]
    if len(fmt) < 16:
        return found + ["wave: fmt chunk shorter than 16 bytes"]
    tag, channels, rate, avg, align, bits = struct.unpack_from("<HHIIHH", fmt, 0)
    encoding, valid = tag, bits
    if tag == 0xFFFE:
        if len(fmt) < 40 or struct.unpack_from("<H", fmt, 16)[0] < 22:
            found.append("wave: WAVE_FORMAT_EXTENSIBLE without its 22-byte extension")
            return found
        valid = struct.unpack_from("<H", fmt, 18)[0]
        mask = struct.unpack_from("<I", fmt, 20)[0]
        guid = fmt[24:40]
        encoding = struct.unpack_from("<H", guid, 0)[0] if guid[2:] == PCM_GUID_TAIL[:14] else None
        if bits % 8:
            found.append("wave: WAVE_FORMAT_EXTENSIBLE container size not a multiple of 8")
        if valid > bits:
            found.append("wave: wValidBitsPerSample above wBitsPerSample")
        if mask and bin(mask).count("1") != channels:
            found.append(U + "wave: channel mask bits differ from the channel count")
    pcm = encoding == 1
    if len(fmt) >= 18:
        cb = struct.unpack_from("<H", fmt, 16)[0]
        if tag != 1 and len(fmt) != 18 + cb:
            found.append("wave: fmt chunk size differs from 18 + cbSize")
        if encoding in (3, 6, 7) and tag != 0xFFFE and cb:
            found.append("wave: cbSize not zero for a format without extra information")
    elif tag != 1:
        found.append("wave: non-PCM fmt chunk without cbSize")
    if encoding in (1, 3, 6, 7):
        frame = channels * ((bits + 7) // 8)
        if not channels or not bits:
            found.append("wave: zero channels or bits per sample")
        if align != frame:
            found.append("wave: nBlockAlign not nChannels x bytes per sample")
        if avg != rate * align:
            found.append(U + "wave: nAvgBytesPerSec not nSamplesPerSec x nBlockAlign (a should)")
        if encoding in (6, 7) and bits != 8:
            found.append(U + "wave: A-law or mu-law sample size not 8 bits")
        if align and len(data) % align:
            found.append(U + "wave: data not a whole number of blocks")
    if not pcm and b"fact" not in ids:
        found.append("wave: non-PCM data without a fact chunk")
    if pcm and tag == 0xFFFE and b"fact" not in ids:
        found.append(U + "wave: WAVE_FORMAT_EXTENSIBLE data without a fact chunk")
    for cid, body in chunks:
        if cid == b"fact":
            if len(body) < 4:
                found.append("wave: fact chunk shorter than dwSampleLength")
            elif encoding in (1, 3, 6, 7) and align and struct.unpack_from("<I", body, 0)[0] != len(data) // align:
                found.append("wave: fact dwSampleLength not the number of frames")
        elif cid == b"LIST" and body[:4] == b"INFO":
            pos = 4
            while pos + 8 <= len(body):
                iid, isize = body[pos:pos + 4], struct.unpack_from("<I", body, pos + 4)[0]
                text = body[pos + 8:pos + 8 + isize]
                if len(text) < isize:
                    found.append("wave: INFO item runs past its list")
                    break
                if not text.endswith(b"\x00"):
                    found.append("wave: INFO item not a NUL-terminated string")
                if isize & 1 and body[pos + 8 + isize:pos + 9 + isize] != b"\x00":
                    found.append("wave: odd INFO item without a zero pad byte")
                if iid == b"ICRD" and not DATE.fullmatch(text.rstrip(b"\x00")):
                    found.append(U + "wave: ICRD not a year-month-day date")
                pos += 8 + isize + (isize & 1)
            if pos != len(body):
                found.append("wave: INFO list size does not match its items")
        elif cid == b"cue ":
            count = struct.unpack_from("<I", body, 0)[0] if len(body) >= 4 else -1
            if len(body) != 4 + 24 * count:
                found.append("wave: cue chunk size does not match its point count")
                continue
            names = set()
            frames = len(data) // align if align else 0
            for i in range(count):
                name, position, chunk, chunk_start, block_start, sample = struct.unpack_from(
                    "<II4sIII", body, 4 + 24 * i)
                if name in names:
                    found.append("wave: cue point names not unique")
                names.add(name)
                if chunk != b"data":
                    continue
                if chunk_start:
                    found.append("wave: cue point dwChunkStart not 0 for the data chunk")
                if encoding in (1, 3):  # uncompressed: block start 0, offset a frame of the data
                    if block_start or sample >= frames:
                        found.append("wave: cue point not a frame of uncompressed data")
                elif sample and not block_start:
                    found.append(U + "wave: cue point in compressed data with dwBlockStart 0")
                if b"plst" not in ids and position != sample:
                    found.append(U + "wave: cue point position differs from its sample offset")
    return found
