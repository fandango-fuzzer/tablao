"""TAR archives of one to four members in the v7, ustar, GNU and pax forms (39 classes).

A large specification of the benchmark: `specs/tar_large.fan` describes archives in one header
form each. A v7 archive has headers without magic and holds regular files, hard and symbolic
links and directories. A ustar archive adds character and block devices and FIFOs, owner names
and a name prefix. A GNU archive has the magic "ustar " and may put a long name ('L') header
before any member and a long link ('K') header before a link. A pax archive has ustar headers,
an extended ('x') header before every member, and an optional global ('g') header with comment
records first. An extended header holds one to four records (path, mtime, atime, uid, gid, uname,
gname, comment, hdrcharset, SCHILY.xattr.user.*, SCHILY.dev, SCHILY.ino, SCHILY.nlink,
SCHILY.devmajor, SCHILY.devminor, SCHILY.fflags, RHT.security.selinux, LIBARCHIVE.creationtime,
LIBARCHIVE.symlinktype, LIBARCHIVE.xattr.*) and then at most one access control list record
(SCHILY.acl.access or SCHILY.acl.default, a valid POSIX.1e ACL in text form with the short,
named, numeric, default and Solaris spellings, or SCHILY.acl.ace in NFSv4 text); before a link
it may instead start with a linkpath record. Times have up to 18 digits and a fraction of up to
12, and only LIBARCHIVE.creationtime may be negative. Regular files hold 0 to 1100 bytes (up
to three data blocks); names have one to four components of one to eight characters; a hard
link names a member before it. Numeric fields are octal text, zero-filled and ending in a NUL
or a space and a NUL, in v7 headers with the Version 7 terminators (a space and a NUL after
mode, uid and gid, a space after size and mtime) and optionally leading spaces; GNU headers may
hold uid, gid and mtime in base-256 for the values octal cannot hold (user and group IDs from
2^21 below 2^32, times from 2^33 or negative, within 64 bits). Two zero blocks end the archive.
It shares the TAR parser (libarchive 3.8.7) and coverage scope.

Left out: GNU sparse files ('S' and the GNU.sparse records), multivolume and volume headers
('M', 'V'), Solaris ACLs ('A'), the pax size record (it would tie a header to the next member's
data), the pax keyword ctime (POSIX.1-2024 reserves but does not define it), negative POSIX
times, times and numbers that overflow 64 bits (libarchive warns and stops), nonzero GNU atime
and ctime fields (tarfile reads those bytes as a ustar name prefix), hard links with data,
base-256 size fields, mixed POSIX.1e and NFSv4 ACLs on one member (libarchive rejects them), and
names longer than 35 characters. A member whose last name component starts with "._" is in the
language; libarchive built on macOS reads it as AppleDouble metadata of the member that follows
it.

The oracle has two parts that must both pass. A structural parser written here checks every
header field against the specification's language (checksum, octal and base-256 fields, padding
of text fields and data, extension header bodies, pax record lengths and values, ACL syntax, the
order of headers and records the form allows, hard links to earlier members, the two end
blocks) and derives each member as a tar reader sees it, with pax records, long names and the
ustar prefix applied. Python's `tarfile` must then read the archive and report the same
members: name, typeflag, size, link name, mode, uid, gid, owner names, mtime, device numbers and
the data of every regular file. Neither part shares code with libarchive or with the
specification. The input must also break no MUST-level rule `harness.strict` checks for TAR,
nor the rules it reports as uncertain that the language keeps (the v7 terminators, valid
POSIX.1e ACLs, mtime within 64 bits, no negative pax time, no ctime record).

Classes: `<form>/<kind>/<name form>` of the archive's first member.
  form       v7, ustar, gnu, pax
  kind       file (typeflag '0', NUL or '7'), symlink, chardev, blockdev, directory, fifo;
             a v7 archive holds only file, symlink and directory first; a hard link, which
             names an earlier member, is never first
  name form  long when the first member's name comes from the long-name mechanism of its
             form (a non-empty ustar prefix, a GNU 'L' header, a pax path record), else short;
             v7 has no long names
That is 3 v7 classes and 3 x 6 x 2 for the other forms, 39 in all.
"""

from __future__ import annotations

import io
import re
import tarfile
from dataclasses import dataclass, field

from harness import strict
from harness.formats.base import FormatSpec

BLOCK = 512
KINDS = {b"0": "file", b"\x00": "file", b"7": "file", b"1": "hardlink", b"2": "symlink",
         b"3": "chardev", b"4": "blockdev", b"5": "directory", b"6": "fifo"}
V7_KINDS = ("file", "hardlink", "symlink", "directory")
ALL_KINDS = ("file", "hardlink", "symlink", "chardev", "blockdev", "directory", "fifo")
# The kinds a first member can have: a hard link names an earlier member.
V7_FIRST_KINDS = tuple(kind for kind in V7_KINDS if kind != "hardlink")
FIRST_KINDS = tuple(kind for kind in ALL_KINDS if kind != "hardlink")
FORMS = ("v7", "ustar", "gnu", "pax")
USTAR_MAGIC = b"ustar\x0000"
GNU_MAGIC = b"ustar  \x00"
MAX_DATA = 1100

_PATH = re.compile(rb"[a-zA-Z0-9._-]{1,8}(?:/[a-zA-Z0-9._-]{1,8}){0,3}")
_USER = re.compile(rb"[a-z0-9_]{0,8}")
# Numeric fields per header form: octal text in ustar and pax headers, v7 terminators in v7
# headers, and in GNU headers also base-256 for the IDs and times octal cannot hold.
_MODE = re.compile(rb"000[0-7]{4}\x00|00[0-7]{4} \x00")
_ID = re.compile(rb"[0-7]{7}\x00|[0-7]{6} \x00")
_MTIME = re.compile(rb"[0-7]{11}\x00")
_V7_MODE = re.compile(rb"00[0-7]{4} \x00|  [0-7]{4} \x00")
_V7_ID = re.compile(rb"[0-7]{6} \x00| [0-7]{5} \x00")
_V7_OCTAL12 = re.compile(rb"[0-7]{11} ")
_OCTAL12 = re.compile(rb"[0-7]{11}\x00")
_FIELDS = {"v7": (_V7_MODE, _V7_ID, _V7_OCTAL12, _V7_OCTAL12),
           "ustar": (_MODE, _ID, _OCTAL12, _MTIME), "gnu": (_MODE, _ID, _OCTAL12, _MTIME)}
NO_SIZE = {"v7": b"00000000000 ", "ustar": b"00000000000\x00", "gnu": b"00000000000\x00"}
_DEVICES = re.compile(rb"[0-7]{7}\x00[0-7]{7}\x00")
_NO_DEVICES = (bytes(16), b"0000000\x000000000\x00")
_TIME = rb"[0-9]{1,18}(?:\.[0-9]{1,12})?"
_DECIMAL = rb"[0-9]{1,18}"
_TEXT = rb"[\x20-\x7e]{0,16}"
# Keyword and value forms of a pax extended record.
_PAX_VALUES = {
    b"path": _PATH.pattern, b"mtime": _TIME, b"atime": _TIME,
    b"uid": _DECIMAL, b"gid": _DECIMAL, b"uname": _USER.pattern, b"gname": _USER.pattern,
    b"comment": _TEXT, b"hdrcharset": rb"ISO-IR 10646 2000 UTF-8|BINARY",
    b"SCHILY.dev": _DECIMAL, b"SCHILY.ino": _DECIMAL, b"SCHILY.nlink": _DECIMAL,
    b"SCHILY.devmajor": _DECIMAL, b"SCHILY.devminor": _DECIMAL,
    b"SCHILY.fflags": rb"(?:FLAG)(?:,(?:FLAG)){0,2}".replace(
        b"FLAG", b"uchg|nouchg|schg|noschg|uappnd|sappnd|nodump|dump|opaque|hidden|arch|uunlnk"),
    b"RHT.security.selinux": _TEXT, b"LIBARCHIVE.creationtime": b"-?" + _TIME,
    b"LIBARCHIVE.symlinktype": rb"file|dir",
}
# Keywords with a name part, and the forms of their values.
_NAMED_VALUES = (
    (re.compile(rb"SCHILY\.xattr\.user\.[a-z]{1,8}"), _TEXT),
    (re.compile(rb"LIBARCHIVE\.xattr\.(?:[a-z.]|%[0-9A-F]{2}){1,8}"),
     rb"(?:[A-Za-z0-9+/]{4}){0,3}(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?"),
)
# Access control list records: POSIX.1e text (access and default lists, each a valid ACL: the
# owner, group and other entries, a mask when an entry is named) and NFSv4 text.
_QUALIFIER = rb"(?:[a-z_][a-z0-9_]{0,7}|[0-9]{1,6})"
_ACL_MODE = rb"(?:[r-][w-]?[x-]?|[w-][x-]?|[x-])"
_POSIX_ENTRIES = {
    "user": rb"(?:user|u)::" + _ACL_MODE, "group": rb"(?:group|g)::" + _ACL_MODE,
    "named": rb"(?:user|u|group|g):" + _QUALIFIER + b":" + _ACL_MODE + rb"(?::[0-9]{1,6})?",
    "mask": rb"(?:mask|m)::?" + _ACL_MODE, "other": rb"(?:other|o)::?" + _ACL_MODE,
}
_POSIX_LISTS = (("user", "group", "other"), ("user", "group", "mask", "other"),
                ("user", "named", "group", "mask", "other"))


def _posix_acl(default: bool) -> bytes:
    """The POSIX.1e lists of the language; a default list may mark each entry "default:" or
    "d:"."""
    mark = rb"(?:default:|d:)?" if default else b""
    return b"|".join(b",".join(mark + _POSIX_ENTRIES[entry] for entry in entries)
                     for entries in _POSIX_LISTS)


_NFS4_ENTRY = (rb"(?:owner@|group@|everyone@|(?:user|group):" + _QUALIFIER
               + rb"):[rwxpDdaARWcCos-]{1,14}:[fdinSFI-]{0,7}:(?:allow|deny|audit|alarm)"
               + rb"(?::[0-9]{1,6})?")
_ACL_VALUES = {
    b"SCHILY.acl.access": _posix_acl(default=False),
    b"SCHILY.acl.default": _posix_acl(default=True),
    b"SCHILY.acl.ace": _NFS4_ENTRY + rb"(?:," + _NFS4_ENTRY + rb"){0,3}",
}
_LONGLINK_PRE = b"././@LongLink" + bytes(87) + b"0000644\x000000000\x000000000\x00"
# Rules harness.strict reports as uncertain that the language keeps.
STRICT_UNCERTAIN = frozenset((
    "uncertain: tar: v7 numeric field terminators differ from the Version 7 convention",
    "uncertain: tar: SCHILY.acl value not a valid POSIX.1e ACL",
    "uncertain: tar: mtime beyond int64 (time_t range)",
    "uncertain: tar: negative pax time (non-portable, POSIX rationale)",
    "uncertain: tar: pax keyword ctime, not defined by POSIX.1-2024 (reserved name)",
))


class TarStructureError(ValueError):
    """The input is outside the specification's language."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise TarStructureError(message)


@dataclass
class Member:
    """A member as a tar reader reports it, and how its header was written."""

    typeflag: bytes
    name: str
    size: int
    linkname: str
    mode: int
    uid: int
    gid: int
    uname: str
    gname: str
    mtime: float
    devmajor: int
    devminor: int
    data: bytes
    long_name: bool = False
    pax: dict = field(default_factory=dict)

    @property
    def kind(self) -> str:
        return KINDS[self.typeflag]


@dataclass
class Archive:
    form: str
    members: list[Member]
    global_records: list[tuple[bytes, bytes]]


def _number(value: bytes) -> int:
    """An octal (NUL or space terminated) or base-256 numeric field (0x80: positive, 0xff:
    negative)."""
    if value[0] == 0x80:
        return int.from_bytes(value[1:], "big")
    if value[0] == 0xFF:
        return int.from_bytes(value[1:], "big") - 256 ** (len(value) - 1)
    return int(value.replace(b"\x00", b" ").strip() or b"0", 8)


def _padded_text(value: bytes, pattern: re.Pattern, allow_empty: bool = False) -> str:
    """A NUL-padded text field whose text matches `pattern`."""
    text, _, rest = value.partition(b"\x00")
    _require(not any(rest), "text field not NUL-padded")
    _require(pattern.fullmatch(text) is not None and (allow_empty or text != b""),
             "text field outside the language")
    return text.decode("ascii")


def _checksum_ok(header: bytes) -> bool:
    total = sum(header[:148]) + 8 * 32 + sum(header[156:])
    return header[148:156] == b"%06o\x00 " % total


def _records(body: bytes, comments_only: bool) -> list[tuple[bytes, bytes]]:
    """The (keyword, value) records of a pax header body, each with its exact length."""
    records, position = [], 0
    while position < len(body):
        digits, space, _ = body[position:position + 4].partition(b" ")
        _require(space == b" " and re.fullmatch(rb"[0-9]{1,3}", digits) is not None,
                 "malformed pax record length")
        length = int(digits)
        record = body[position:position + length]
        _require(len(record) == length and record.endswith(b"\n"), "pax record length")
        _require(digits == str(length).encode(), "pax record length not minimal")
        keyword, equals, value = record[len(digits) + 1:-1].partition(b"=")
        _require(equals == b"=", "pax record without '='")
        if comments_only:
            _require(keyword == b"comment", "global record other than comment")
        if keyword in _PAX_VALUES:
            form = _PAX_VALUES[keyword]
        elif keyword in _ACL_VALUES:
            form = _ACL_VALUES[keyword]
        elif keyword == b"linkpath":
            form = _PATH.pattern
        else:
            form = next((value_form for pattern, value_form in _NAMED_VALUES
                         if pattern.fullmatch(keyword)), None)
            _require(form is not None, "unknown pax keyword")
        _require(re.fullmatch(form, value) is not None, "pax value")
        records.append((keyword, value))
        position += length
    return records


class _Reader:
    def __init__(self, raw: bytes) -> None:
        _require(len(raw) % BLOCK == 0 and len(raw) >= 3 * BLOCK, "not whole blocks")
        self.raw = raw
        self.position = 0

    def header(self) -> bytes:
        block = self.raw[self.position:self.position + BLOCK]
        _require(len(block) == BLOCK and any(block), "missing header")
        _require(_checksum_ok(block), "bad header checksum")
        self.position += BLOCK
        return block

    def body(self, size: int) -> bytes:
        padded = size + (-size % BLOCK)
        chunk = self.raw[self.position:self.position + padded]
        _require(len(chunk) == padded and not any(chunk[size:]), "data padding")
        self.position += padded
        return chunk[:size]

    def peek_typeflag(self) -> bytes:
        return self.raw[self.position + 156:self.position + 157]

    def at_end(self) -> bool:
        return self.raw[self.position:] == bytes(2 * BLOCK)


def _gnu_base256(field: bytes, low: int) -> bool:
    """A GNU base-256 field whose value octal cannot hold: from `low` (positive, below 2^63),
    or negative within 64 bits."""
    value = _number(field)
    if field[0] == 0x80:
        return field[1:4] == bytes(3) and low <= value < 2 ** 63
    return field[0] == 0xFF and -(2 ** 63) <= value < 0


def _common_pre(header: bytes, form: str) -> tuple[str, int, int, int, int, float]:
    """Name, mode, uid, gid, size and mtime of a header (the bytes before the checksum), in the
    numeric forms of the header form (v7, ustar or gnu)."""
    mode, number, size, time = _FIELDS[form]
    name = _padded_text(header[0:100], _PATH)
    _require(mode.fullmatch(header[100:108]) is not None, "mode")
    for field in (header[108:116], header[116:124]):
        _require(number.fullmatch(field) is not None
                 or (form == "gnu" and field[0] == 0x80 and _gnu_base256(field, 8 ** 7)), "uid/gid")
    _require(size.fullmatch(header[124:136]) is not None, "size")
    _require(time.fullmatch(header[136:148]) is not None
             or (form == "gnu" and _gnu_base256(header[136:148], 8 ** 11)), "mtime")
    return (name, _number(header[100:108]), _number(header[108:116]), _number(header[116:124]),
            int(header[124:135], 8), _number(header[136:148]))


def _tail(header: bytes, form: str, kind: str) -> tuple[str, str, int, int, str]:
    """Owner names, device numbers and prefix of a header after its link name field."""
    if form == "v7":
        _require(not any(header[257:]), "v7 header with data after the link name")
        return "", "", 0, 0, ""
    _require(header[257:265] == (GNU_MAGIC if form == "gnu" else USTAR_MAGIC), "magic")
    uname = _padded_text(header[265:297], _USER, allow_empty=True)
    gname = _padded_text(header[297:329], _USER, allow_empty=True)
    devices = header[329:345]
    if kind in ("chardev", "blockdev"):
        _require(_DEVICES.fullmatch(devices) is not None, "device numbers")
        devmajor, devminor = int(devices[:7], 8), int(devices[8:15], 8)
    else:
        _require(devices in _NO_DEVICES, "device numbers on a non-device")
        devmajor = devminor = 0
    if form == "gnu":
        _require(not any(header[345:]), "GNU header with nonzero times or sparse map")
        return uname, gname, devmajor, devminor, ""
    prefix = header[345:500]
    _require(not any(header[500:]), "ustar header padding")
    text = _padded_text(prefix, _PATH, allow_empty=True) if any(prefix) else ""
    return uname, gname, devmajor, devminor, text


def _member(reader: _Reader, form: str, long_name: str | None, long_link: str | None,
            pax: dict) -> Member:
    header = reader.header()
    typeflag = header[156:157]
    _require(typeflag in KINDS, "typeflag")
    kind = KINDS[typeflag]
    _require(form != "v7" or kind in V7_KINDS, "v7 archive with a device or FIFO")
    _require(long_link is None or kind in ("hardlink", "symlink"), "long link before a non-link")
    name, mode, uid, gid, size, mtime = _common_pre(header, form)
    if kind == "file":
        _require(size <= MAX_DATA, "data too long")
    else:
        _require(header[124:136] == NO_SIZE[form], "size of a member without data")
    if kind in ("hardlink", "symlink"):
        linkname = _padded_text(header[157:257], _PATH)
    else:
        _require(not any(header[157:257]), "link name on a non-link")
        linkname = ""
    uname, gname, devmajor, devminor, prefix = _tail(header, form, kind)
    data = reader.body(size) if kind == "file" else b""
    path = f"{prefix}/{name}" if prefix else name
    member = Member(typeflag, path, size, linkname, mode, uid, gid, uname, gname, mtime,
                    devmajor, devminor, data, long_name=bool(prefix))
    if long_name is not None:
        member.name, member.long_name = long_name, True
    if long_link is not None:
        member.linkname = long_link
    _apply_pax(member, pax)
    return member


def _apply_pax(member: Member, pax: dict) -> None:
    """The records of a member's pax header. In a pax archive the path record, not the ustar
    prefix, is the long-name mechanism."""
    member.pax = pax
    if pax:
        member.long_name = b"path" in pax
    if b"path" in pax:
        member.name = pax[b"path"].decode()
    if b"linkpath" in pax:
        member.linkname = pax[b"linkpath"].decode()
    for key, attribute, convert in ((b"uid", "uid", int), (b"gid", "gid", int),
                                    (b"mtime", "mtime", float)):
        if key in pax:
            setattr(member, attribute, convert(pax[key]))
    for key in (b"uname", b"gname"):
        if key in pax:
            setattr(member, key.decode(), pax[key].decode())


def _gnu_long(reader: _Reader, typeflag: bytes) -> str:
    header = reader.header()
    _require(header[:148].startswith(_LONGLINK_PRE), "long name header fields")
    _require(_OCTAL12.fullmatch(header[124:136]) is not None, "long name size")
    _require(header[136:148] == b"00000000000\x00", "long name mtime")
    _require(header[156:157] == typeflag and not any(header[157:257]), "long name typeflag")
    _tail(header, "gnu", "file")
    body = reader.body(int(header[124:135], 8))
    _require(body.endswith(b"\x00") and _PATH.fullmatch(body[:-1]) is not None, "long name body")
    return body[:-1].decode()


def _pax_header(reader: _Reader, typeflag: bytes) -> list[tuple[bytes, bytes]]:
    """The records of a 'g' or 'x' header. An 'x' header holds one to four plain records and
    then at most one ACL record, or, before a link, a linkpath record, up to three plain
    records and at most one ACL record."""
    header = reader.header()
    _require(header[156:157] == typeflag, "pax header typeflag")
    _common_pre(header, "ustar")
    _require(not any(header[157:257]), "pax header link name")
    _tail(header, "ustar", "file")
    body = reader.body(int(header[124:135], 8))
    records = _records(body, comments_only=typeflag == b"g")
    if typeflag == b"g":
        _require(1 <= len(records) <= 2, "number of global records")
        return records
    keywords = [keyword for keyword, _value in records]
    acl = sum(keyword in _ACL_VALUES for keyword in keywords)
    _require(acl <= 1 and (not acl or keywords[-1] in _ACL_VALUES), "ACL record not last")
    plain = len(keywords) - acl
    if keywords[0] == b"linkpath":
        _require(keywords.count(b"linkpath") == 1 and plain <= 4, "linkpath records")
    else:
        _require(b"linkpath" not in keywords and 1 <= plain <= 4, "number of pax records")
    return records


def parse_archive(raw: bytes) -> Archive:
    """Parse and check a whole archive; raise `TarStructureError` outside the language."""
    reader = _Reader(raw)
    first = raw[:BLOCK]
    magic = first[257:265]
    if first[156:157] in (b"x", b"g"):
        form = "pax"
    elif magic == GNU_MAGIC or first[156:157] in (b"L", b"K"):
        form = "gnu"
    elif magic == USTAR_MAGIC:
        form = "ustar"
    else:
        form = "v7"
    global_records = []
    if form == "pax" and reader.peek_typeflag() == b"g":
        global_records = _pax_header(reader, b"g")
    members, names = [], set()
    while not reader.at_end():
        _require(len(members) < 4, "more than four members")
        long_name = long_link = None
        pax: dict = {}
        if form == "pax":
            pax = dict(_pax_header(reader, b"x"))
            _require(b"linkpath" not in pax or KINDS.get(reader.peek_typeflag()) in (
                "hardlink", "symlink"), "linkpath before a member that is not a link")
        elif form == "gnu":
            if reader.peek_typeflag() == b"K":
                long_link = _gnu_long(reader, b"K")
            if reader.peek_typeflag() == b"L":
                long_name = _gnu_long(reader, b"L")
        member = _member(reader, "ustar" if form == "pax" else form, long_name, long_link, pax)
        _require(member.kind != "hardlink" or member.linkname in names,
                 "hard link to a member not archived before it")
        names.add(member.name)
        members.append(member)
    _require(bool(members), "no member")
    return Archive(form, members, global_records)


def _tarfile_agrees(raw: bytes, archive: Archive) -> bool:
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as reader:
        infos = list(reader)
        if len(infos) != len(archive.members):
            return False
        for info, member in zip(infos, archive.members):
            observed = (info.type, info.name, info.size, info.linkname, info.mode, info.uid,
                        info.gid, info.uname, info.gname, info.mtime, info.devmajor,
                        info.devminor)
            expected = (member.typeflag, member.name, member.size, member.linkname,
                        member.mode, member.uid, member.gid, member.uname, member.gname,
                        member.mtime, member.devmajor, member.devminor)
            if observed != expected:
                return False
            if info.isreg():
                stream = reader.extractfile(info)
                if stream is None or stream.read() != member.data:
                    return False
    return True


def strictly_valid(raw: bytes) -> bool:
    """No MUST-level rule of `harness.strict` broken, nor an uncertain one the language keeps."""
    return not any(message in STRICT_UNCERTAIN
                   or not message.startswith(("uncertain:", "unchecked:", "should:"))
                   for message in strict.violations("tar", raw))


def valid(raw: bytes) -> bool:
    """An archive in the specification's language that `tarfile` reads with the same members
    and that is strictly valid."""
    try:
        return _tarfile_agrees(raw, parse_archive(raw)) and strictly_valid(raw)
    except Exception:
        return False


def class_of(raw: bytes) -> str | None:
    """`<form>/<kind>/<short|long>` of the first member of an archive in the language."""
    try:
        archive = parse_archive(raw)
    except Exception:
        return None
    first = archive.members[0]
    return f"{archive.form}/{first.kind}/{'long' if first.long_name else 'short'}"


CLASSES = tuple(
    f"{form}/{kind}/{name}"
    for form in FORMS
    for kind in (V7_FIRST_KINDS if form == "v7" else FIRST_KINDS)
    for name in (("short",) if form == "v7" else ("short", "long"))
)

SPEC = FormatSpec(
    name="tar_large",
    fan="specs/tar_large.fan",
    harness_dir="tar",
    coverage_source="libarchive-3.8.7/libarchive",
    classes=CLASSES,
    valid=valid,
    class_of=class_of,
    extension="tar",
    parser="libarchive 3.8.7",
    oracle="stdlib tarfile read of every member and a stdlib structural check",
    binary="tar",
)
