"""Oracles, labellers and membership tests of the large TAR and WAVE formats.

The inputs are built here byte by byte, without the generator, so the tests pin the language
each oracle accepts: every declared class has a valid member that the labeller assigns to it
and the exact membership test accepts, and single corruptions of a valid member are rejected.
For wave_large the tests use only hand-built inputs, and they count no classes of any
generator's outputs.
"""

import io
import struct
import wave

import pytest

from harness import formats
from harness.baselines import membership
from harness.formats.wave_large import GUID_TAIL, SPEAKERS

# --- TAR -------------------------------------------------------------------------------------

TAR = formats.load("tar_large")

TAR_TYPEFLAGS = {"file": b"0", "hardlink": b"1", "symlink": b"2", "chardev": b"3",
                 "blockdev": b"4", "directory": b"5", "fifo": b"6"}


# Numeric fields of the header forms: zero-filled octal with a NUL in ustar, GNU and pax
# headers, the Version 7 terminators in v7 headers.
TAR_NUMBERS = {
    "ustar": dict(mode=b"0000644\x00", uid=b"0001750\x00", gid=b"0001750\x00",
                  mtime=b"14567012345\x00"),
    "v7": dict(mode=b"000644 \x00", uid=b"001750 \x00", gid=b"001750 \x00", mtime=b"14567012345 "),
}


def tar_header(typeflag=b"0", *, form="ustar", name=b"dir/file", size=0, linkname=b"",
               mode=None, uid=None, gid=None, mtime=None, uname=b"user", gname=b"staff",
               devices=None, prefix=b"", checksum=None):
    numbers = TAR_NUMBERS["v7" if form == "v7" else "ustar"]
    mode, uid, gid, mtime = (numbers[key] if value is None else value for key, value in
                             (("mode", mode), ("uid", uid), ("gid", gid), ("mtime", mtime)))
    size_field = b"%011o " % size if form == "v7" else b"%011o\x00" % size
    pre = name.ljust(100, b"\x00") + mode + uid + gid + size_field + mtime
    post = typeflag + linkname.ljust(100, b"\x00")
    if form == "v7":
        post += bytes(255)
    else:
        post += b"ustar  \x00" if form == "gnu" else b"ustar\x0000"
        post += uname.ljust(32, b"\x00") + gname.ljust(32, b"\x00")
        post += devices if devices is not None else bytes(16)
        post += bytes(167) if form == "gnu" else prefix.ljust(155, b"\x00") + bytes(12)
    if checksum is None:
        checksum = b"%06o\x00 " % (sum(pre) + 8 * 32 + sum(post))
    return pre + checksum + post


def tar_padded(data: bytes) -> bytes:
    return data + bytes(-len(data) % 512)


def tar_member(kind="file", *, form="ustar", data=b"hello\n", **fields):
    """A member of the given kind: a header and, for a regular file, its padded data."""
    typeflag = fields.pop("typeflag", TAR_TYPEFLAGS[kind])
    if kind in ("hardlink", "symlink"):
        fields.setdefault("linkname", b"target/file")
    if kind in ("chardev", "blockdev"):
        fields.setdefault("devices", b"0000001\x000000003\x00")
    size = len(data) if kind == "file" else 0
    header = tar_header(typeflag, form=form, size=fields.pop("size", size), **fields)
    return header + (tar_padded(data) if kind == "file" else b"")


def tar_record(keyword: bytes, value: bytes) -> bytes:
    rest = len(keyword) + len(value) + 3
    length = next(n for n in range(rest + 1, rest + 5) if n == len(str(n)) + rest)
    return b"%d %s=%s\n" % (length, keyword, value)


def tar_pax(*records, typeflag=b"x"):
    body = b"".join(tar_record(k, v) for k, v in records)
    return tar_header(typeflag, name=b"PaxHdr/f", size=len(body), uname=b"", gname=b"") \
        + tar_padded(body)


def tar_long(path: bytes, typeflag=b"L"):
    body = path + b"\x00"
    return tar_header(typeflag, form="gnu", name=b"././@LongLink", size=len(body),
                      uid=b"0000000\x00", gid=b"0000000\x00", mtime=b"00000000000\x00",
                      uname=b"root", gname=b"root") + tar_padded(body)


def tar_archive(*parts: bytes) -> bytes:
    return b"".join(parts) + bytes(1024)


def tar_for(label: str) -> bytes:
    """An archive in the class `label`, and a hard link to its first member after it."""
    form, kind, name = label.split("/")
    if form == "pax":
        record = (b"path", b"long/path/name") if name == "long" else (b"mtime", b"1700000000.5")
        target = b"long/path/name" if name == "long" else b"dir/file"
        return tar_archive(tar_pax(record), tar_member(kind), tar_pax((b"uid", b"7")),
                           tar_member("hardlink", name=b"copy", linkname=target))
    if form == "gnu":
        before = tar_long(b"long/path/name") if name == "long" else b""
        target = b"long/path/name" if name == "long" else b"dir/file"
        return tar_archive(before + tar_member(kind, form="gnu"),
                           tar_member("hardlink", form="gnu", name=b"copy", linkname=target))
    prefix = b"long/prefix" if name == "long" else b""
    target = b"long/prefix/dir/file" if name == "long" else b"dir/file"
    return tar_archive(tar_member(kind, form=form, prefix=prefix),
                       tar_member("hardlink", form=form, name=b"copy", linkname=target))


def test_tar_declares_39_classes():
    """The first member's kind is never a hard link, which names an earlier member."""
    assert len(TAR.classes) == len(set(TAR.classes)) == 39
    assert not any("/hardlink/" in label for label in TAR.classes)


@pytest.mark.parametrize("label", TAR.classes)
def test_tar_every_class_has_a_valid_member(label):
    raw = tar_for(label)
    assert TAR.valid(raw)
    assert TAR.class_of(raw) == label
    assert membership.tar_large(raw)


def test_tar_forms_fields_and_extension_headers():
    big = bytes(range(256)) * 4 + b"tail" * 19  # 1100 bytes: three data blocks
    cases = {
        "ustar/file/short": tar_archive(
            tar_member("file", data=big, mode=b"000755 \x00", uid=b"001750 \x00",
                       gid=b"7654321\x00", mtime=b"77777777777\x00"),
            tar_member("file", data=b"", typeflag=b"\x00"),
            tar_member("file", typeflag=b"7"),
            tar_member("fifo", name=b"a/._b", devices=b"0000000\x000000000\x00")),
        # GNU base-256: the smallest user ID and time octal cannot hold, a large group ID, the
        # most negative and the least negative 64-bit time.
        "gnu/symlink/long": tar_archive(
            tar_long(b"target/of/long/link", b"K") + tar_long(b"name/of/the/link")
            + tar_member("symlink", form="gnu", linkname=b"ignored",
                         uid=b"\x80\x00\x00\x00\x00\x20\x00\x00",
                         gid=b"\x80\x00\x00\x00\xff\xff\xff\xff",
                         mtime=b"\x80\x00\x00\x00\x00\x00\x00\x02" + bytes(4)),
            tar_long(b"name/of/the/link", b"K") + tar_member(
                "hardlink", form="gnu", mtime=b"\xff\xff\xff\xff\x80" + bytes(7)),
            tar_member("file", form="gnu", mtime=b"\xff" * 12,
                       uid=b"\x80\x00\x00\x00\x7f\xff\xff\xff")),
        "pax/directory/short": tar_archive(
            tar_pax((b"comment", b"archive comment"), typeflag=b"g"),
            tar_pax((b"uid", b"123456789"), (b"gname", b"wheel"),
                    (b"SCHILY.xattr.user.tag", b"v=1"), (b"hdrcharset", b"BINARY")),
            tar_member("directory"),
            tar_pax((b"atime", b"12.000000001"), (b"SCHILY.dev", b"0"),
                    (b"LIBARCHIVE.creationtime", b"-1"), (b"SCHILY.nlink", b"2")),
            tar_member("chardev")),
        "v7/file/short": tar_archive(
            tar_member("file", form="v7", data=b"x" * 600, mode=b"  0644 \x00",
                       uid=b" 01750 \x00"),
            tar_member("hardlink", form="v7", name=b"copy", linkname=b"dir/file")),
        "pax/symlink/long": tar_archive(
            tar_pax((b"linkpath", b"to/the/target"), (b"path", b"a/link"),
                    (b"LIBARCHIVE.symlinktype", b"dir"),
                    (b"SCHILY.acl.ace", b"owner@:rwxpDdaARWcCos:fd:allow,user:bob:r-:-:deny:501,"
                                        b"everyone@:-::audit,group:7:w:SFI:alarm")),
            tar_member("symlink"),
            tar_pax((b"SCHILY.fflags", b"uchg,nodump"), (b"SCHILY.devmajor", b"8"),
                    (b"SCHILY.devminor", b"123456789012345678"),
                    (b"SCHILY.acl.access", b"u::rwx,user:alice:rw-:1001,g::r-x,m::rw,o::---")),
            tar_member("blockdev"),
            tar_pax((b"LIBARCHIVE.xattr.user.%41b", b"QUJD"), (b"RHT.security.selinux", b"x_u:r"),
                    (b"mtime", b"123456789012345678.000000000001"),
                    (b"SCHILY.acl.default", b"default:user::rwx,group:wheel:-wx,d:g::r,"
                                            b"mask:x,d:other::-")),
            tar_member("directory"),
            tar_pax((b"linkpath", b"a/link"), (b"LIBARCHIVE.xattr.a.b", b"QQ=="),
                    (b"LIBARCHIVE.xattr.c", b""),
                    (b"SCHILY.acl.access", b"user::r,group::w,other:x")),
            tar_member("hardlink", name=b"h", linkname=b"ignored")),
    }
    for label, raw in cases.items():
        assert TAR.valid(raw), label
        assert TAR.class_of(raw) == label
        assert membership.tar_large(raw), label


VALID_TAR = tar_for("ustar/file/short")
_TAR_HEADER = VALID_TAR[:512]


def _tar_flip(raw: bytes, position: int) -> bytes:
    return raw[:position] + bytes([raw[position] ^ 0x01]) + raw[position + 1:]


TAR_INVALID = {
    "bad checksum": tar_archive(tar_header(checksum=b"000000\x00 ")),
    "checksum as seven digits": tar_archive(
        tar_header(checksum=b"%07o\x00" % (sum(_TAR_HEADER) - sum(_TAR_HEADER[148:156]) + 256))),
    "size field past the data block": tar_archive(tar_member(size=513)),
    "nonzero data padding": VALID_TAR[:512 + 6] + b"\x01" + VALID_TAR[512 + 7:],
    "one end block": VALID_TAR[:-512],
    "three end blocks": VALID_TAR + bytes(512),
    "five members": tar_archive(*[tar_member("directory")] * 5),
    "data of 1101 bytes": tar_archive(tar_member(data=b"x" * 1101)),
    "name not NUL-padded": tar_archive(tar_member(name=b"dir/file".ljust(99, b"\x00") + b"x")),
    "name with a space": tar_archive(tar_member(name=b"dir/my file")),
    "name of five components": tar_archive(tar_member(name=b"a/b/c/d/e")),
    "trailing slash": tar_archive(tar_member("directory", name=b"dir/")),
    "mode with type bits": tar_archive(tar_member(mode=b"0100644\x00")),
    "device numbers on a directory": tar_archive(
        tar_member("directory", devices=b"0000001\x000000003\x00")),
    "link name on a file": tar_archive(tar_member(linkname=b"x")),
    "empty link name": tar_archive(tar_member("symlink", linkname=b"")),
    "size on a directory": tar_archive(tar_member("directory", size=1)),
    "v7 device": tar_archive(tar_member("chardev", form="v7")),
    "v7 FIFO": tar_archive(tar_member("fifo", form="v7")),
    "mixed forms": tar_archive(tar_member(), tar_member(form="gnu")),
    "long name in a ustar archive": tar_archive(tar_long(b"a"), tar_member()),
    "long link before a file": tar_archive(tar_long(b"a", b"K") + tar_member(form="gnu")),
    "long name before long link": tar_archive(
        tar_long(b"a") + tar_long(b"b", b"K") + tar_member("symlink", form="gnu")),
    "GNU atime": tar_archive(tar_member(form="gnu")[:345] + b"14567012345\x00"
                             + tar_member(form="gnu")[357:]),
    "pax member without extended header": tar_archive(tar_pax((b"mtime", b"1")), tar_member(),
                                                      tar_member()),
    "pax record length off by one": tar_archive(
        tar_header(b"x", name=b"PaxHdr/f", size=13) + tar_padded(b"13 mtime=12\n\n"),
        tar_member()),
    "unknown pax keyword": tar_archive(tar_pax((b"size", b"6")), tar_member()),
    "five pax records": tar_archive(tar_pax(*[(b"mtime", b"1")] * 5), tar_member()),
    "global header in the middle": tar_archive(tar_pax((b"mtime", b"1")), tar_member(),
                                               tar_pax((b"comment", b"c"), typeflag=b"g"),
                                               tar_member()),
    "sparse typeflag": tar_archive(tar_member(typeflag=b"S")),
    "linkpath before a file": tar_archive(tar_pax((b"linkpath", b"x")), tar_member()),
    "linkpath not first": tar_archive(tar_pax((b"mtime", b"1"), (b"linkpath", b"x")),
                                      tar_member("symlink")),
    "ACL record not last": tar_archive(tar_pax((b"SCHILY.acl.access", b"u::rwx"), (b"uid", b"1")),
                                       tar_member()),
    "two ACL records": tar_archive(tar_pax((b"mtime", b"1"), (b"SCHILY.acl.access", b"u::rwx"),
                                           (b"SCHILY.acl.ace", b"owner@:r::allow")), tar_member()),
    "ACL record alone": tar_archive(tar_pax((b"SCHILY.acl.access", b"u::rwx")), tar_member()),
    "ACL with an unknown tag": tar_archive(tar_pax((b"mtime", b"1"),
                                                   (b"SCHILY.acl.access", b"world::rwx")),
                                           tar_member()),
    "NFSv4 ACL type permit": tar_archive(tar_pax((b"mtime", b"1"),
                                                 (b"SCHILY.acl.ace", b"owner@:r::permit")),
                                         tar_member()),
    "time of 19 digits": tar_archive(tar_pax((b"mtime", b"1" * 19)), tar_member()),
    "unknown file flag": tar_archive(tar_pax((b"SCHILY.fflags", b"sticky")), tar_member()),
    "symlink type link": tar_archive(tar_pax((b"LIBARCHIVE.symlinktype", b"link")), tar_member()),
    "xattr value not base64": tar_archive(tar_pax((b"LIBARCHIVE.xattr.a", b"QQ")), tar_member()),
    "empty archive": bytes(1024),
    # Rules of the standards (harness.strict) the language keeps.
    "base-256 uid in a ustar header": tar_archive(
        tar_member(uid=b"\x80\x00\x00\x00\x12\x34\x56\x78")),
    "base-256 mtime in a v7 header": tar_archive(
        tar_member(form="v7", mtime=b"\x80\x00\x00\x00\x00\x00\x00\x02" + bytes(4))),
    "space-filled mode in a ustar header": tar_archive(tar_member(mode=b"  0644 \x00")),
    "space-filled uid in a GNU header": tar_archive(tar_member(form="gnu", uid=b" 01750 \x00")),
    "v7 mode ending in a NUL": tar_archive(tar_member(form="v7", mode=b"0000644\x00")),
    "v7 mtime ending in a NUL": tar_archive(tar_member(form="v7", mtime=b"14567012345\x00")),
    "hard link first": tar_archive(tar_member("hardlink", linkname=b"dir/file")),
    "hard link to a later member": tar_archive(
        tar_member("directory"), tar_member("hardlink", linkname=b"later"),
        tar_member(name=b"later")),
    "hard link to itself": tar_archive(tar_member("directory"),
                                       tar_member("hardlink", name=b"h", linkname=b"h")),
    "negative uid in a GNU header": tar_archive(tar_member(form="gnu", uid=b"\xff" * 8)),
    "base-256 uid that octal holds": tar_archive(
        tar_member(form="gnu", uid=b"\x80\x00\x00\x00\x00\x1f\xff\xff")),
    "base-256 mtime that octal holds": tar_archive(
        tar_member(form="gnu", mtime=b"\x80\x00\x00\x00\x00\x00\x00\x01" + b"\xff" * 4)),
    "mtime below the 64-bit range": tar_archive(
        tar_member(form="gnu", mtime=b"\xff\xff\xff\xff\x7f" + b"\xff" * 7)),
    "negative pax mtime": tar_archive(tar_pax((b"mtime", b"-1")), tar_member()),
    "pax ctime record": tar_archive(tar_pax((b"ctime", b"0")), tar_member()),
    "ACL without the group entry": tar_archive(
        tar_pax((b"mtime", b"1"), (b"SCHILY.acl.access", b"u::rwx,o::---")), tar_member()),
    "named ACL entry without a mask": tar_archive(
        tar_pax((b"mtime", b"1"), (b"SCHILY.acl.access", b"u::rwx,u:bob:r,g::r,o::r")),
        tar_member()),
    "default entry in an access ACL": tar_archive(
        tar_pax((b"mtime", b"1"), (b"SCHILY.acl.access", b"d:u::rwx,g::r,o::r")), tar_member()),
    "repeated ACL permission": tar_archive(
        tar_pax((b"mtime", b"1"), (b"SCHILY.acl.access", b"u::rr,g::r,o::r")), tar_member()),
}


@pytest.mark.parametrize("name", sorted(TAR_INVALID))
def test_tar_corruptions_are_rejected(name):
    raw = TAR_INVALID[name]
    assert not TAR.valid(raw)
    assert TAR.class_of(raw) is None
    assert not membership.tar_large(raw)


# --- WAVE ------------------------------------------------------------------------------------

WAVE_SPEC = formats.load("wave_large")

WAVE_TAGS = {"pcm": 0x0001, "float": 0x0003, "alaw": 0x0006, "mulaw": 0x0007}
WAVE_SAMPLES = {"pcm8": ("pcm", 8), "pcm16": ("pcm", 16), "pcm24": ("pcm", 24),
                "pcm32": ("pcm", 32),
           "float32": ("float", 32), "float64": ("float", 64), "alaw": ("alaw", 8),
           "mulaw": ("mulaw", 8)}
WAVE_GROUPS = {"mono": 1, "stereo": 2, "multichannel": 6}


def wave_fmt_body(encoding="pcm", bits=16, channels=2, rate=44100, layout="waveformat", *,
             valid_bits=None, mask=0, block_align=None, byte_rate=None, cb_size=None, tag=None,
             guid_tail=GUID_TAIL):
    block_align = channels * bits // 8 if block_align is None else block_align
    byte_rate = rate * block_align if byte_rate is None else byte_rate
    if tag is None:
        tag = 0xFFFE if layout == "extensible" else WAVE_TAGS[encoding]
    body = struct.pack("<HHIIHH", tag, channels, rate, byte_rate, block_align, bits)
    if layout == "waveformatex":
        body += struct.pack("<H", 0 if cb_size is None else cb_size)
    elif layout == "extensible":
        body += struct.pack("<HHIH", 22 if cb_size is None else cb_size,
                            bits if valid_bits is None else valid_bits, mask, WAVE_TAGS[encoding])
        body += guid_tail
    return body


def wave_chunk(chunk_id, body, size=None, pad=None):
    size = len(body) if size is None else size
    if pad is None:
        pad = b"\x00" if len(body) % 2 else b""
    return chunk_id + struct.pack("<I", size) + body + pad


def wave_riff(*chunks, riff_size=None):
    body = b"WAVE" + b"".join(chunks)
    return b"RIFF" + struct.pack("<I", len(body) if riff_size is None else riff_size) + body


def wave_info(*items):
    """A LIST/INFO body from (info ID, text) pairs."""
    return b"INFO" + b"".join(wave_chunk(item_id, text + b"\x00") for item_id, text in items)


def wave_cue(*points):
    """A cue chunk body from (cue ID, sample offset) pairs."""
    return struct.pack("<I", len(points)) + b"".join(
        struct.pack("<II4sIII", cue_id, offset, b"data", 0, 0, offset) for cue_id, offset in points)


def wave_build(encoding="pcm", bits=16, channels=2, layout="waveformat", frames=3, *,
          fact="needed", list_body=None, cue_body=None, payload=None, **fmt):
    """A file in the language; `fact=True` adds a fact chunk with the right frame count, the
    default "needed" adds it where the language requires it (every format but plain PCM)."""
    if fact == "needed":
        fact = True if encoding != "pcm" or layout == "extensible" else None
    block = channels * bits // 8
    if payload is None:
        payload = bytes((7 * i + 1) % 256 for i in range(block * frames))
    chunks = [wave_chunk(b"fmt ", wave_fmt_body(encoding, bits, channels, layout=layout, **fmt))]
    if fact is not None:
        chunks.append(wave_chunk(b"fact", struct.pack("<I", frames) if fact is True else fact))
    if list_body is not None:
        chunks.append(wave_chunk(b"LIST", list_body))
    if cue_body is not None:
        chunks.append(wave_chunk(b"cue ", cue_body))
    chunks.append(wave_chunk(b"data", payload))
    return wave_riff(*chunks)


def _wave_member(label):
    sample, layout, group = label.split("/")
    encoding, bits = WAVE_SAMPLES[sample]
    return wave_build(encoding, bits, WAVE_GROUPS[group], layout)


def test_wave_spec_shares_the_wave_parser():
    assert WAVE_SPEC.binary == "wave"
    assert WAVE_SPEC.harness_path == formats.load("wave").harness_path
    assert len(WAVE_SPEC.classes) == len(set(WAVE_SPEC.classes)) == 60
    # A format other than PCM has cbSize, so no 16-byte fmt.
    assert not any(label.split("/")[1] == "waveformat" for label in WAVE_SPEC.classes
                   if not label.startswith("pcm"))


@pytest.mark.parametrize("label", WAVE_SPEC.classes)
def test_wave_every_class_has_a_valid_member(label):
    raw = _wave_member(label)
    assert WAVE_SPEC.valid(raw)
    assert WAVE_SPEC.class_of(raw) == label
    assert membership.wave_large(raw)


WAVE_ALL_CHUNKS = dict(fact=True, list_body=wave_info((b"INAM", b"Take 1"), (b"IART", b"A"),
                                            (b"ICMT", b""), (b"ISFT", b"x" * 24)),
                  cue_body=wave_cue((1, 0), (7, 2), (0xFFFFFFFF, 1), (3, 2)))

WAVE_OTHER_MEMBERS = {
    "every optional chunk": wave_build(**WAVE_ALL_CHUNKS),
    "odd data with pad": wave_build("pcm", 8, 1, frames=3),
    "odd mu-law data with every chunk": wave_build(
        "mulaw", 8, 3, "waveformatex", frames=5,
        **dict(WAVE_ALL_CHUNKS, cue_body=wave_cue((1, 0), (7, 0)))),
    "24 valid bits in 32": wave_build("pcm", 32, 2, "extensible", valid_bits=24, mask=SPEAKERS[2]),
    "1 valid bit in 8": wave_build("pcm", 8, 7, "extensible", valid_bits=1, mask=SPEAKERS[7]),
    "eight channels, 7.1 mask": wave_build("float", 64, 8, "extensible", mask=SPEAKERS[8],
                                           frames=16),
    "three channels, 24-bit": wave_build("pcm", 24, 3, "waveformatex", frames=1),
    "A-law extensible": wave_build("alaw", 8, 1, "extensible", mask=SPEAKERS[1], fact=True),
    "lowest rate": wave_build(rate=1),
    "highest rate": wave_build(rate=384000, cue_body=wave_cue((5, 0))),
    "one item": wave_build("float", 32, 4, "waveformatex",
                           list_body=wave_info((b"ICRD", b"2026-10-23"))),
    "96 one-byte frames": wave_build("pcm", 8, 1, frames=96),
    "1,024 bytes of data": wave_build("float", 64, 8, "waveformatex", frames=16),
    "PCM in WAVEFORMATEX without fact": wave_build("pcm", 16, 1, "waveformatex", fact=None),
}


@pytest.mark.parametrize("name", sorted(WAVE_OTHER_MEMBERS))
def test_wave_optional_chunks_and_fmt_variants(name):
    raw = WAVE_OTHER_MEMBERS[name]
    assert WAVE_SPEC.valid(raw), name
    assert WAVE_SPEC.class_of(raw) is not None
    assert membership.wave_large(raw), name


def test_wave_labels_read_the_encoding_from_the_subformat():
    assert WAVE_SPEC.class_of(WAVE_OTHER_MEMBERS["A-law extensible"]) == "alaw/extensible/mono"
    assert WAVE_SPEC.class_of(WAVE_OTHER_MEMBERS["eight channels, 7.1 mask"]) == \
        "float64/extensible/multichannel"
    assert WAVE_SPEC.class_of(WAVE_OTHER_MEMBERS["odd mu-law data with every chunk"]) == \
        "mulaw/waveformatex/multichannel"


@pytest.mark.parametrize("channels", range(1, 9))
def test_wave_every_channel_count_and_speaker_mask(channels):
    for mask in (0, SPEAKERS[channels]):
        raw = wave_build("pcm", 16, channels, "extensible", mask=mask)
        assert WAVE_SPEC.valid(raw) and membership.wave_large(raw)


def test_wave_stdlib_written_pcm_is_a_member():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setnchannels(2)
        writer.setsampwidth(3)
        writer.setframerate(48000)
        writer.writeframes(bytes(range(60)))
    raw = buffer.getvalue()
    assert WAVE_SPEC.class_of(raw) == "pcm24/waveformat/stereo"
    assert membership.wave_large(raw)


WAVE_VALID = wave_build(**WAVE_ALL_CHUNKS)
_WAVE_DATA = wave_chunk(b"data", bytes(range(12)))
_WAVE_FMT = wave_chunk(b"fmt ", wave_fmt_body())

WAVE_INVALID = {
    "riff size": WAVE_VALID[:4] + struct.pack("<I", len(WAVE_VALID) - 9) + WAVE_VALID[8:],
    "truncated": WAVE_VALID[:-1],
    "trailing byte": wave_riff(_WAVE_FMT, _WAVE_DATA + b"\x00"),
    "not WAVE": WAVE_VALID[:8] + b"AVI " + WAVE_VALID[12:],
    "data size overstated": wave_riff(_WAVE_FMT, wave_chunk(b"data", bytes(12), size=16)),
    "fmt size wrong": wave_riff(wave_chunk(b"fmt ", wave_fmt_body(), size=18), _WAVE_DATA),
    "fmt of 20 bytes": wave_riff(wave_chunk(b"fmt ", wave_fmt_body(layout="waveformatex", cb_size=2)
                                  + b"\x00\x00"), _WAVE_DATA),
    "cbSize 2 in 18 bytes": wave_build(layout="waveformatex", cb_size=2),
    "block align": wave_build(block_align=2),
    "byte rate": wave_build(byte_rate=44101),
    "12-bit PCM": wave_build(bits=12, block_align=4, byte_rate=176400),
    "40-bit PCM": wave_build(bits=40),
    "16-bit float": wave_build("float", 16),
    "16-bit A-law": wave_build("alaw", 16),
    "ADPCM tag": wave_build(tag=0x0002),
    "zero channels": wave_build(channels=0, block_align=0, byte_rate=0, payload=bytes(4)),
    "nine channels": wave_build("pcm", 8, 9),
    "zero rate": wave_build(rate=0),
    "rate above 384 kHz": wave_build(rate=384001),
    "partial frame": wave_build(payload=bytes(10)),
    "no frames": wave_build(payload=b""),
    "97 frames": wave_build("pcm", 8, 1, frames=97),
    "1,088 bytes of data": wave_build("float", 64, 8, "waveformatex", frames=17),
    "odd data without pad": wave_riff(wave_chunk(b"fmt ", wave_fmt_body("pcm", 8, 1)),
                                 wave_chunk(b"data", bytes(3), pad=b"")),
    "nonzero pad": wave_build("pcm", 8, 1, frames=3)[:-1] + b"\x01",
    "data before fmt": wave_riff(_WAVE_DATA, _WAVE_FMT),
    "missing data": wave_riff(_WAVE_FMT),
    "chunk after data": wave_riff(_WAVE_FMT, _WAVE_DATA,
                                  wave_chunk(b"LIST", wave_info((b"INAM", b"x")))),
    "JUNK chunk": wave_riff(_WAVE_FMT, wave_chunk(b"JUNK", bytes(4)), _WAVE_DATA),
    "LIST before fact": wave_riff(_WAVE_FMT, wave_chunk(b"LIST", wave_info((b"INAM", b"x"))),
                             wave_chunk(b"fact", struct.pack("<I", 3)), _WAVE_DATA),
    "two fact chunks": wave_riff(_WAVE_FMT, wave_chunk(b"fact", struct.pack("<I", 3)),
                            wave_chunk(b"fact", struct.pack("<I", 3)), _WAVE_DATA),
    "fact frame count": wave_build(fact=struct.pack("<I", 4)),
    "fact of 8 bytes": wave_build(fact=struct.pack("<II", 3, 0)),
    "extensible cbSize 20": wave_build(layout="extensible", cb_size=20),
    "extensible valid bits 0": wave_build(layout="extensible", valid_bits=0),
    "extensible valid bits above width": wave_build(layout="extensible", valid_bits=17),
    "float with 24 valid bits": wave_build("float", 32, layout="extensible", valid_bits=24),
    "ADPCM subformat": wave_riff(
        wave_chunk(b"fmt ", wave_fmt_body(layout="extensible")[:24] + b"\x02\x00" + GUID_TAIL),
        _WAVE_DATA),
    "foreign GUID": wave_build(layout="extensible", guid_tail=bytes(14)),
    "mask of another layout": wave_build(channels=2, layout="extensible", mask=SPEAKERS[6]),
    "PCM tag with 40-byte fmt": wave_build(layout="extensible", tag=0x0001),
    "extensible tag with 16-byte fmt": wave_build(tag=0xFFFE),
    "LIST of type adtl": wave_build(list_body=b"adtl" + wave_info((b"INAM", b"x"))[4:]),
    "empty INFO list": wave_build(list_body=b"INFO"),
    "five INFO items": wave_build(list_body=wave_info(*[(b"INAM", b"x")] * 5)),
    "unknown INFO ID": wave_build(list_body=wave_info((b"IXYZ", b"x"))),
    "INFO text of 25": wave_build(list_body=wave_info((b"INAM", b"x" * 25))),
    "INFO text without NUL": wave_build(list_body=b"INFO" + wave_chunk(b"INAM", b"ab")),
    "INFO text with a tab": wave_build(list_body=wave_info((b"INAM", b"a\tb"))),
    "INFO item without pad": wave_build(list_body=b"INFO" + wave_chunk(b"INAM", b"ab\x00", pad=b"")
                                   + wave_chunk(b"ISFT", b"x\x00")),
    "cue count": wave_build(cue_body=struct.pack("<I", 2) + wave_cue((1, 0))[4:]),
    "duplicate cue IDs": wave_build(cue_body=wave_cue((1, 0), (1, 1))),
    "cue beyond the data": wave_build(cue_body=wave_cue((1, 3))),
    "cue position differs": wave_build(
        cue_body=struct.pack("<III4sIII", 1, 1, 0, b"data", 0, 0, 1)),
    "cue in a playlist chunk": wave_build(
        cue_body=struct.pack("<III4sIII", 1, 1, 0, b"slnt", 0, 0, 0)),
    "five cue points": wave_build(frames=6, cue_body=wave_cue(*[(i, i) for i in range(5)])),
    # Rules of the RIFF specification and its 1994 update (harness.strict) the language keeps.
    "float in a 16-byte fmt": wave_build("float", 32),
    "A-law in a 16-byte fmt": wave_build("alaw", 8, 1),
    "float without fact": wave_build("float", 32, layout="waveformatex", fact=None),
    "mu-law without fact": wave_build("mulaw", 8, 1, "waveformatex", fact=None),
    "extensible PCM without fact": wave_build(layout="extensible", fact=None),
    "ICRD not a date": wave_build(list_body=wave_info((b"ICRD", b"23 October 2026"))),
    "ICRD month 13": wave_build(list_body=wave_info((b"ICRD", b"2026-13-01"))),
    "A-law cue point after the first frame": wave_build(
        "alaw", 8, 1, "waveformatex", cue_body=wave_cue((1, 1))),
}


@pytest.mark.parametrize("name", sorted(WAVE_INVALID))
def test_wave_corruptions_are_rejected_and_unlabelled(name):
    raw = WAVE_INVALID[name]
    assert not WAVE_SPEC.valid(raw), name
    assert WAVE_SPEC.class_of(raw) is None, name
    assert not membership.wave_large(raw), name


def test_wave_base_harness_decodes_the_hand_built_members():
    if not WAVE_SPEC.harness_path.is_file():
        pytest.skip("wave_harness not built (scripts/build_parsers.sh)")
    members = ([_wave_member(label) for label in WAVE_SPEC.classes]
               + list(WAVE_OTHER_MEMBERS.values()))
    assert WAVE_SPEC.decoded_count(members) == len(members)
    rejected = [WAVE_INVALID["missing data"], WAVE_INVALID["16-bit A-law"]]
    assert WAVE_SPEC.decoded_count(rejected) == 0


# --- Small specifications in the large languages ----------------------------------------------

def _tar_small(typeflag: bytes, data: bytes) -> bytes:
    """A member of specs/tar.fan's language: one entry "f", a regular file or a directory."""
    header = tar_header(typeflag, name=b"f", size=len(data), mode=b"0000644\x00",
                        uid=b"0000000\x00", gid=b"0000000\x00", mtime=b"00000000000\x00",
                        uname=b"", gname=b"")
    return tar_archive(header + tar_padded(data))


def _wave_small(layout: str, bits: int, channels: int, rate: int, payload: bytes) -> bytes:
    """A member of specs/wave.fan's language: PCM, plain or extensible with a fact chunk."""
    frames = len(payload) // (channels * bits // 8)
    return wave_build("pcm", bits, channels, layout, frames, payload=payload, rate=rate)


# Members of the small languages at their bounds: data lengths, sample widths, rates and
# payload sizes (96 one-byte frames is the most frames).
ARCHIVE_SMALL_MEMBERS = {
    "tar": [_tar_small(b"0", b"x"), _tar_small(b"0", bytes(range(256)) * 2),
            _tar_small(b"5", b"")],
    "wave": [_wave_small("waveformat", 8, 1, 8000, bytes(96)),
             _wave_small("extensible", 8, 1, 11025, bytes(range(96))),
             _wave_small("extensible", 32, 2, 48000, bytes(range(24))),
             _wave_small("waveformat", 24, 2, 44100, bytes(range(48)))],
}


@pytest.mark.parametrize("small", sorted(ARCHIVE_SMALL_MEMBERS))
def test_small_members_are_in_the_large_language(small):
    """The language of tar_large and wave_large holds tar's and wave's."""
    from harness.baselines import parse_back

    raws = ARCHIVE_SMALL_MEMBERS[small]
    small_spec, large = formats.load(small), formats.load(f"{small}_large")
    assert [raw for raw in raws if not small_spec.valid(raw)] == []
    assert [raw for raw in raws if small_spec.class_of(raw) not in small_spec.classes] == []
    assert [raw for raw, member in parse_back(small, raws).member.items() if not member] == []
    assert [raw for raw, member in parse_back(f"{small}_large", raws).member.items()
            if not member] == []
    assert [raw for raw in raws if not large.valid(raw)] == []
    assert [raw for raw in raws if large.class_of(raw) not in large.classes] == []
