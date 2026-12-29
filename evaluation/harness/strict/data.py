"""Whether a data-format input is valid under its format's standard, beyond its specification.

`violations(family, raw)` names the rules an input breaks, for the families cbor, json and xml.
A message names the rule and its section. One
that starts with "uncertain:" names a rule whose force is unclear (the comment where it is raised
says why); one that starts with "unchecked:" says the input could not be walked. An input with
no message is strictly valid. `notes(family, raw)` names what the standard allows but discourages
(SHOULD-level rules, deprecated forms, behaviour it leaves open); a note is never a violation.

  cbor     RFC 8949: well-formedness (3); validity (5.3): duplicate map keys (5.6, 5.6.1), UTF-8
           text (3.1), tag content of tags 0 to 5, 24 and 32 to 37 (3.4, 5.3.2).
  json     RFC 8259: the JSON-text grammar (2 to 7), UTF-8 (8.1), no byte order mark (8.1).
  xml      XML 1.0 Fifth Edition and Namespaces in XML 1.0 Third Edition: the encoding (4.3.3),
           characters (2.2), the grammar, the well-formedness constraints, entity replacement
           texts (4.3.2), the namespace constraints and namespace names (2.2).

Each check is a decoder written from the standard; no reader's leniency decides a verdict. A
grammar error stops the walk, so an input reports the first one only.
"""
from __future__ import annotations

import math
import re
import struct
from collections import defaultdict


class _Malformed(Exception):
    """The input leaves the format's grammar here; the message is the rule."""


class _Unchecked(Exception):
    """A structure the check does not walk."""


def violations(family: str, raw: bytes) -> list[str]:
    return _run(family, raw)[0]


def notes(family: str, raw: bytes) -> list[str]:
    return _run(family, raw)[1]


def _run(family: str, raw: bytes) -> tuple[list[str], list[str]]:
    check = CHECKS.get(family)
    if check is None:
        return [], []
    try:
        found, noted = check(raw)
    except _Unchecked as exc:
        return [f"unchecked: {exc}"], []
    except RecursionError:
        return ["unchecked: nesting too deep"], []
    except Exception as exc:  # a structure the check cannot walk is not judged strictly valid
        return [f"unchecked: {type(exc).__name__}"], []
    return sorted(set(found)), sorted(set(noted))


# --- shared ------------------------------------------------------------------------------------

def _utf8(data: bytes) -> bool:
    """Whether data is UTF-8 (RFC 3629: no surrogates, no overlong forms, nothing above
    U+10FFFF), which is what Python's codec accepts."""
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


# RFC 3986 appendix A.
_UNRES = r"A-Za-z0-9\-._~"
_SUB = r"!$&'()*+,;="
_PCT = r"%[0-9A-Fa-f]{2}"
_PCHAR = rf"(?:[{_UNRES}{_SUB}:@]|{_PCT})"
_SEG = rf"{_PCHAR}*"
_SEGNZ = rf"{_PCHAR}+"
_SEGNZNC = rf"(?:[{_UNRES}{_SUB}@]|{_PCT})+"
_QF = rf"(?:{_PCHAR}|[/?])*"
_DEC = r"(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])"
_IPV4 = rf"{_DEC}\.{_DEC}\.{_DEC}\.{_DEC}"
_H16 = r"[0-9A-Fa-f]{1,4}"
_LS32 = rf"(?:{_H16}:{_H16}|{_IPV4})"
_IPV6 = "(?:" + "|".join([
    rf"(?:{_H16}:){{6}}{_LS32}",
    rf"::(?:{_H16}:){{5}}{_LS32}",
    rf"(?:{_H16})?::(?:{_H16}:){{4}}{_LS32}",
    rf"(?:(?:{_H16}:){{0,1}}{_H16})?::(?:{_H16}:){{3}}{_LS32}",
    rf"(?:(?:{_H16}:){{0,2}}{_H16})?::(?:{_H16}:){{2}}{_LS32}",
    rf"(?:(?:{_H16}:){{0,3}}{_H16})?::{_H16}:{_LS32}",
    rf"(?:(?:{_H16}:){{0,4}}{_H16})?::{_LS32}",
    rf"(?:(?:{_H16}:){{0,5}}{_H16})?::{_H16}",
    rf"(?:(?:{_H16}:){{0,6}}{_H16})?::",
]) + ")"
_HOST = rf"(?:\[(?:{_IPV6}|v[0-9A-Fa-f]+\.[{_UNRES}{_SUB}:]+)\]|{_IPV4}|(?:[{_UNRES}{_SUB}]|{_PCT})*)"
_AUTH = rf"(?:(?:[{_UNRES}{_SUB}:]|{_PCT})*@)?{_HOST}(?::[0-9]*)?"
_URI = (rf"[A-Za-z][A-Za-z0-9+\-.]*:(?://{_AUTH}(?:/{_SEG})*|/(?:{_SEGNZ}(?:/{_SEG})*)?"
        rf"|{_SEGNZ}(?:/{_SEG})*|)(?:\?{_QF})?(?:#{_QF})?")
_REL = (rf"(?://{_AUTH}(?:/{_SEG})*|/(?:{_SEGNZ}(?:/{_SEG})*)?|{_SEGNZNC}(?:/{_SEG})*|)"
        rf"(?:\?{_QF})?(?:#{_QF})?")
URI = re.compile(_URI)
URI_REFERENCE = re.compile(rf"{_URI}|{_REL}")

# Leap seconds (IERS Bulletin C): the months whose last minute had 61 seconds.
_LEAP = {(1972, 6), (1972, 12), (1973, 12), (1974, 12), (1975, 12), (1976, 12), (1977, 12),
         (1978, 12), (1979, 12), (1981, 6), (1982, 6), (1983, 6), (1985, 6), (1987, 12),
         (1989, 12), (1990, 12), (1992, 6), (1993, 6), (1994, 6), (1995, 12), (1997, 6),
         (1998, 12), (2005, 12), (2008, 12), (2012, 6), (2015, 6), (2016, 12)}


def _days(year: int, month: int) -> int:
    if month == 2:
        return 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def _datetime(date, hour, minute, second, offset) -> str:
    """'ok', 'bad' (outside RFC 3339 5.7) or 'leap' (second 60 that is not a published leap
    second, or one whose UTC instant is unknown). date is (y, m, d) or None, offset minutes or
    None for a local time."""
    if date is not None and not (1 <= date[1] <= 12 and 1 <= date[2] <= _days(date[0], date[1])):
        return "bad"
    if hour > 23 or minute > 59 or second > 60:
        return "bad"
    if second == 60:
        if date is None or offset is None:
            return "leap"
        y, m, d = date
        minutes = hour * 60 + minute - offset
        if minutes < 0:
            d -= 1
            if d == 0:
                m, y = (m - 1, y) if m > 1 else (12, y - 1)
                d = _days(y, m)
        elif minutes >= 1440:
            d += 1
            if d > _days(y, m):
                d, (m, y) = 1, ((m + 1, y) if m < 12 else (1, y + 1))
        if minutes % 1440 != 1439 or d != _days(y, m) or (y, m) not in _LEAP:
            return "leap"
    return "ok"


# --- cbor --------------------------------------------------------------------------------------

_RFC3339 = re.compile(rb"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})"
                      rb"(?:\.[0-9]+)?(Z|([+-])([0-9]{2}):([0-9]{2}))")
_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def _rfc3339(text: bytes) -> str:
    """RFC 3339's date-time as refined by RFC 4287 3.3 (an uppercase T and Z)."""
    m = _RFC3339.fullmatch(text)
    if not m:
        return "bad"
    y, mo, d, h, mi, s = (int(g) for g in m.groups()[:6])
    offset = 0
    if m.group(7) != b"Z":
        oh, om = int(m.group(9)), int(m.group(10))
        if oh > 23 or om > 59:
            return "bad"
        offset = (oh * 60 + om) * (1 if m.group(8) == b"+" else -1)
    return _datetime((y, mo, d), h, mi, s, offset)


def _base64(text: str, url: bool) -> bool:
    """RFC 8949 3.4.5.3 for tags 33 (base64url, no padding) and 34 (base64, padded)."""
    alphabet = _B64 + ("-_" if url else "+/")
    body = text.rstrip("=")
    pad = len(text) - len(body)
    if url and pad:
        return False
    if not url and (len(text) % 4 or pad > 2 or (pad and len(body) % 4 != 4 - pad)):
        return False
    if any(c not in alphabet for c in body) or len(body) % 4 == 1:
        return False
    if len(body) % 4:
        last = alphabet.index(body[-1])
        if (len(body) % 4 == 2 and last & 0x0F) or (len(body) % 4 == 3 and last & 0x03):
            return False
    return True


def _cbor_key(item):
    """A data item as a value that is equal exactly when RFC 8949 5.6.1 makes two keys equal."""
    major, _, value = item
    if major in (0, 1):
        return ("int", value)
    if major == 2:
        return ("bytes", value)
    if major == 3:
        return ("text", value)
    if major == 4:
        return ("array", tuple(_cbor_key(x) for x in value))
    if major == 5:
        return ("map", frozenset((_cbor_key(k), _cbor_key(v)) for k, v in value))
    if major == 6:
        return ("tag", value[0], _cbor_key(value[1]))
    if value[0] == "simple":
        return ("simple", value[1])
    number, significand = value[1], value[2]
    if math.isnan(number):  # NaNs are equal if their significands, zero-extended, are
        return ("nan", significand)
    return ("float", number + 0.0)  # -0.0 equals 0.0


def _float(bits: int, width: int) -> tuple[float, int]:
    """A float's value and its significand left-aligned in 64 bits."""
    if width == 2:
        return struct.unpack(">e", bits.to_bytes(2, "big"))[0], (bits & 0x3FF) << 54
    if width == 4:
        return struct.unpack(">f", bits.to_bytes(4, "big"))[0], (bits & 0x7FFFFF) << 41
    return struct.unpack(">d", bits.to_bytes(8, "big"))[0], (bits & (1 << 52) - 1) << 12


class _Cbor:
    """A decoder that checks well-formedness (any error raises) and validity (collected).
    An item is (major type, additional information, value)."""

    def __init__(self, raw: bytes):
        self.raw, self.found, self.noted = raw, [], []

    def need(self, pos: int, n: int) -> None:
        if pos + n > len(self.raw):
            raise _Malformed("cbor: truncated data item (3)")

    def head(self, pos: int):
        self.need(pos, 1)
        major, ai = self.raw[pos] >> 5, self.raw[pos] & 0x1F
        if ai < 24:
            return major, ai, ai, pos + 1
        if ai < 28:
            width = 1 << (ai - 24)
            self.need(pos + 1, width)
            return major, ai, int.from_bytes(self.raw[pos + 1:pos + 1 + width], "big"), pos + 1 + width
        if ai < 31:
            raise _Malformed("cbor: reserved additional information 28 to 30 (3)")
        return major, ai, None, pos + 1

    def text(self, data: bytes) -> None:
        if not _utf8(data):
            self.found.append("cbor: text string not valid UTF-8 (3.1, 5.3.1)")

    def item(self, pos: int):
        raw = self.raw
        major, ai, arg, pos = self.head(pos)
        if ai == 31 and major in (0, 1, 6):
            raise _Malformed(f"cbor: indefinite length on major type {major} (3.2)")
        if major == 0:
            return (0, ai, arg), pos
        if major == 1:
            return (1, ai, -1 - arg), pos
        if major in (2, 3):
            if ai != 31:
                self.need(pos, arg)
                data = raw[pos:pos + arg]
                if major == 3:
                    self.text(data)
                return (major, ai, data), pos + arg
            chunks = []
            while True:
                self.need(pos, 1)
                if raw[pos] == 0xFF:
                    break
                m, a, n, pos = self.head(pos)
                if m != major or a == 31:
                    raise _Malformed("cbor: chunk not a definite string of its string's type (3.2.3)")
                self.need(pos, n)
                chunks.append(raw[pos:pos + n])
                pos += n
            for chunk in chunks if major == 3 else ():
                self.text(chunk)  # each chunk is a text string of its own (3.2.3)
            return (major, ai, b"".join(chunks)), pos + 1
        if major in (4, 5):
            per = 1 if major == 4 else 2
            children = []
            if ai == 31:
                while True:
                    self.need(pos, 1)
                    if raw[pos] == 0xFF:
                        pos += 1
                        break
                    for _ in range(per):
                        child, pos = self.item(pos)
                        children.append(child)
            else:
                self.need(pos, arg * per)  # every item takes a byte at least
                for _ in range(arg * per):
                    child, pos = self.item(pos)
                    children.append(child)
            if major == 4:
                return (4, ai, children), pos
            pairs = list(zip(children[::2], children[1::2]))
            if len(pairs) * 2 != len(children):
                raise _Malformed("cbor: indefinite-length map with an odd number of items (3.2.2)")
            keys = [_cbor_key(k) for k, _ in pairs]
            if len(set(keys)) != len(keys):
                self.found.append("cbor: duplicate map keys (5.6)")
            return (5, ai, pairs), pos
        if major == 6:
            content, pos = self.item(pos)
            self.tag(arg, content)
            return (6, ai, (arg, content)), pos
        if ai == 31:
            raise _Malformed("cbor: break outside an indefinite-length item (3.2.1)")
        if ai < 24:
            if ai < 20:
                self.noted.append("cbor: unassigned simple value (3.3)")
            return (7, ai, ("simple", ai)), pos
        if ai == 24:
            if arg < 32:
                raise _Malformed("cbor: two-byte simple value below 32 (3.3)")
            self.noted.append("cbor: unassigned simple value (3.3)")
            return (7, ai, ("simple", arg)), pos
        return (7, ai, ("float",) + _float(arg, {25: 2, 26: 4, 27: 8}[ai])), pos

    def tag(self, number: int, content) -> None:
        """Tag validity (5.3.2) for the tags whose content RFC 8949 or the registry fixes."""
        major, ai, value = content
        if number == 0:
            state = _rfc3339(value) if major == 3 else "bad"
            if state == "bad":
                self.found.append("cbor: tag 0 content not an RFC 3339 date-time text (3.4.1)")
            elif state == "leap":  # RFC 3339 allows 60 only "based on leap second rules"
                self.found.append("uncertain: cbor: tag 0 second 60 not at a published leap second")
        elif number == 1:
            if not (major in (0, 1) or (major == 7 and ai in (25, 26, 27))):
                self.found.append("cbor: tag 1 content not an integer or float (3.4.2)")
            elif major == 7 and not math.isfinite(value[1]):
                self.noted.append("cbor: tag 1 with a non-finite float (3.4.2, discouraged)")
        elif number in (2, 3):
            if major != 2:
                self.found.append(f"cbor: tag {number} content not a byte string (3.4.3)")
        elif number in (4, 5):
            ok = major == 4 and len(value) == 2 and value[0][0] in (0, 1) and (
                value[1][0] in (0, 1) or (value[1][0] == 6 and value[1][2][0] in (2, 3)
                                          and value[1][2][1][0] == 2))
            if not ok:
                self.found.append(f"cbor: tag {number} content not [exponent, mantissa] (3.4.4)")
        elif number == 24:
            if major != 2:
                self.found.append("cbor: tag 24 content not a byte string (3.4.5.1)")
                return
            inner = _Cbor(value)
            try:
                _, end = inner.item(0)
                if end != len(value):
                    raise _Malformed("trailing bytes")
            except (_Malformed, RecursionError):
                self.found.append("cbor: tag 24 byte string not one well-formed data item (3.4.5.1)")
                return
            if inner.found:  # validity of the embedded item is not required (3.4.5.1)
                self.noted.append("cbor: tag 24 item well-formed but invalid")
        elif number == 32:
            if major != 3 or not _utf8(value) or not URI_REFERENCE.fullmatch(value.decode()):
                self.found.append("cbor: tag 32 content not a URI reference (3.4.5.3)")
        elif number in (33, 34):
            if major != 3 or not _utf8(value) or not _base64(value.decode(), number == 33):
                self.found.append(f"cbor: tag {number} content not base64 text by 3.4.5.3")
        elif number in (35, 36):
            if major != 3:
                self.found.append(f"cbor: tag {number} content not a text string (3.4.5.3)")
        elif number == 37:  # IANA CBOR tags: binary UUID, RFC 9562
            if major != 2 or len(value) != 16:
                self.found.append("cbor: tag 37 content not a 16-byte string (RFC 9562)")
        # 21 to 23 and 55799 take any data item; other tag numbers are not checked here.


def _cbor(raw: bytes):
    decoder = _Cbor(raw)
    try:
        _, end = decoder.item(0)
        if end != len(raw):
            decoder.found.append("cbor: bytes after the data item (not one well-formed item)")
    except _Malformed as exc:
        decoder.found.append(str(exc))
    return decoder.found, decoder.noted


# --- json --------------------------------------------------------------------------------------

_JSON_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
_HEX4 = re.compile(r"[0-9A-Fa-f]{4}")


class _Json:
    def __init__(self, text: str):
        self.s, self.found, self.noted = text, [], []

    def ws(self, i: int) -> int:
        while i < len(self.s) and self.s[i] in " \t\n\r":
            i += 1
        return i

    def value(self, i: int) -> int:
        s = self.s
        c = s[i:i + 1]
        if c == "{":
            return self.container(i, "}")
        if c == "[":
            return self.container(i, "]")
        if c == '"':
            return self.string(i)[0]
        if c == "-" or c in "0123456789" and c:
            m = _JSON_NUMBER.match(s, i)
            if not m or s[m.end():m.end() + 1] in tuple("0123456789.eE+-"):
                raise _Malformed("json: number outside its grammar (6)")
            if math.isinf(float(m.group())):
                self.noted.append("json: number beyond binary64 (6, interoperability)")
            return m.end()
        for literal in ("true", "false", "null"):
            if s.startswith(literal, i):
                return i + len(literal)
        raise _Malformed("json: text outside the JSON-text grammar (2)")

    def container(self, i: int, close: str) -> int:
        s, names = self.s, []
        i = self.ws(i + 1)
        if s.startswith(close, i):
            return i + 1
        while True:
            if close == "}":
                if not s.startswith('"', i):
                    raise _Malformed("json: object member name not a string (4)")
                i, name = self.string(i)
                names.append(name)
                i = self.ws(i)
                if not s.startswith(":", i):
                    raise _Malformed("json: object member without a name separator (4)")
                i = self.ws(i + 1)
            i = self.ws(self.value(i))
            if s.startswith(",", i):
                i = self.ws(i + 1)
                continue
            if s.startswith(close, i):
                if len(set(names)) != len(names):
                    self.noted.append("json: repeated object member names (4, SHOULD be unique)")
                return i + 1
            raise _Malformed("json: text outside the JSON-text grammar (2)")

    def string(self, i: int) -> tuple[int, str]:
        s, out = self.s, []
        i += 1
        while True:
            if i >= len(s):
                raise _Malformed("json: string not closed (7)")
            c = s[i]
            if c == '"':
                return i + 1, "".join(out)
            if c == "\\":
                e = s[i + 1:i + 2]
                if e and e in '"\\/bfnrt':
                    out.append(e)
                    i += 2
                    continue
                if e != "u" or not _HEX4.fullmatch(s, i + 2, i + 6):
                    raise _Malformed("json: escape outside the grammar (7)")
                code = int(s[i + 2:i + 6], 16)
                i += 6
                if 0xD800 <= code <= 0xDBFF and s.startswith("\\u", i) and \
                        _HEX4.fullmatch(s, i + 2, i + 6) and 0xDC00 <= int(s[i + 2:i + 6], 16) <= 0xDFFF:
                    code = 0x10000 + ((code - 0xD800) << 10) + int(s[i + 2:i + 6], 16) - 0xDC00
                    i += 6
                elif 0xD800 <= code <= 0xDFFF:
                    # grammatical, but the behaviour of software that receives it is
                    # unpredictable (8.2)
                    self.noted.append("json: unpaired surrogate escape (8.2)")
                self.character(code)
                out.append(chr(code))
                continue
            if ord(c) < 0x20:
                raise _Malformed("json: control character not escaped in a string (7)")
            self.character(ord(c))
            out.append(c)
            i += 1

    def character(self, code: int) -> None:
        if 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE:  # I-JSON (RFC 7493 2.1) forbids them
            self.noted.append("json: noncharacter in a string (allowed by RFC 8259)")


def _json(raw: bytes):
    found = []
    if raw.startswith(b"\xef\xbb\xbf"):
        # 8.1: implementations MUST NOT add a byte order mark, and JSON-text (2) has none; a
        # parser MAY ignore one, which does not make the text valid
        found.append("json: byte order mark (8.1)")
        raw = raw[3:]
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff") or (len(raw) > 1 and 0 in raw[:2]):
        return found + ["json: not UTF-8 (8.1)"], []
    if not _utf8(raw):
        found.append("json: not valid UTF-8 (8.1)")
    checker = _Json(raw.decode("utf-8", "replace"))
    try:
        if checker.ws(checker.value(checker.ws(0))) != len(checker.s):
            raise _Malformed("json: text after the value (2)")
    except _Malformed as exc:
        found.append(str(exc))
    return found + checker.found, checker.noted


# --- xml ---------------------------------------------------------------------------------------

XML_NS = "http://www.w3.org/XML/1998/namespace"
XMLNS_NS = "http://www.w3.org/2000/xmlns/"
_NCSTART = ("A-Z_a-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u02ff\u0370-\u037d\u037f-\u1fff"
            "\u200c-\u200d\u2070-\u218f\u2c00-\u2fef\u3001-\ud7ff\uf900-\ufdcf\ufdf0-\ufffd"
            "\U00010000-\U000effff")
_NCCHAR = _NCSTART + "\\-.0-9\u00b7\u0300-\u036f\u203f-\u2040"
_NAME = re.compile(f"[:{_NCSTART}][:{_NCCHAR}]*")
_NCNAME = re.compile(f"[{_NCSTART}][{_NCCHAR}]*")
_NMTOKEN = re.compile(f"[:{_NCCHAR}]+")
_CHAR = re.compile("[\t\n\r\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]*")
_DISCOURAGED = re.compile("[\u007f-\u0084\u0086-\u009f\ufdd0-\ufdef]")
_PUBID = re.compile(r"[ \r\na-zA-Z0-9\-'()+,./:=?;!*#@$_%]*")
_XMLDECL = re.compile(
    r"<\?xml[ \t\n]+version[ \t\n]*=[ \t\n]*(?:\"(1\.[0-9]+)\"|'(1\.[0-9]+)')"
    r"(?:[ \t\n]+encoding[ \t\n]*=[ \t\n]*(?:\"[A-Za-z][A-Za-z0-9._\-]*\"|'[A-Za-z][A-Za-z0-9._\-]*'))?"
    r"(?:[ \t\n]+standalone[ \t\n]*=[ \t\n]*(?:\"(yes|no)\"|'(yes|no)'))?[ \t\n]*\?>")
_ENCODING = re.compile(r"<\?xml[ \t\r\n][^>]*?encoding[ \t\r\n]*=[ \t\r\n]*([\"'])([A-Za-z][A-Za-z0-9._\-]*)\1")
_LATIN1 = {"ISO-8859-1", "ISO_8859-1", "ISO_8859-1:1987", "LATIN1", "LATIN-1", "L1", "ISO-IR-100",
           "IBM819", "CP819", "CSISOLATIN1"}
_ASCII = {"US-ASCII", "ASCII", "ANSI_X3.4-1968", "ANSI_X3.4-1986", "ISO646-US", "US", "IBM367",
          "CP367", "CSASCII", "ISO-IR-6", "ISO_646.IRV:1991"}
_BCP47 = re.compile(
    r"(?:(?:[A-Za-z]{2,3}(?:-[A-Za-z]{3}){0,3}|[A-Za-z]{4,8})(?:-[A-Za-z]{4})?"
    r"(?:-(?:[A-Za-z]{2}|[0-9]{3}))?(?:-(?:[A-Za-z0-9]{5,8}|[0-9][A-Za-z0-9]{3}))*"
    r"(?:-[0-9A-WY-Za-wy-z](?:-[A-Za-z0-9]{2,8})+)*(?:-[Xx](?:-[A-Za-z0-9]{1,8})+)?"
    r"|[Xx](?:-[A-Za-z0-9]{1,8})+|[Ii]-[A-Za-z]{2,8}|[A-Za-z]{2,3}-[A-Za-z]{2,8}(?:-[A-Za-z]{2,8})?)")
_PREDEFINED = {"amp": "&", "lt": "<", "gt": ">", "apos": "'", "quot": '"'}


def _xml_text(raw: bytes, found: list, noted: list) -> str:
    """The document entity's characters, by 4.3.3 and appendix F."""
    if raw[:4] in (b"\x00\x00\xfe\xff", b"\xff\xfe\x00\x00", b"\x00\x00\x00\x3c", b"\x3c\x00\x00\x00"):
        raise _Unchecked("UTF-32 or UCS-4 entity")
    for bom, codec in ((b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be")):
        if raw.startswith(bom):
            try:
                text = raw[2:].decode(codec)
            except UnicodeDecodeError:
                raise _Malformed("xml: bytes not legal in UTF-16, the entity's encoding (4.3.3)") from None
            m = _ENCODING.match(text)
            if m and m.group(2).upper() != "UTF-16":
                if m.group(2).upper() in ("UTF-16LE", "UTF-16BE", "ISO-10646-UCS-2", "UCS-2"):
                    found.append("uncertain: xml: byte order mark with a byte-order specific encoding name")
                else:
                    raise _Malformed("xml: encoding declaration names another encoding than the entity's (4.3.3)")
            return text
    body = raw[3:] if raw.startswith(b"\xef\xbb\xbf") else raw
    if body[:4] in (b"\x3c\x00\x3f\x00", b"\x00\x3c\x00\x3f"):
        found.append("xml: UTF-16 entity without a byte order mark (4.3.3)")
        return body.decode("utf-16-le" if body[0] else "utf-16-be", "replace")
    m = _ENCODING.match(body.decode("latin-1"))
    name = m.group(2).upper() if m else "UTF-8"
    if raw.startswith(b"\xef\xbb\xbf") and name != "UTF-8":
        raise _Malformed("xml: encoding declaration names another encoding than the entity's (4.3.3)")
    if name == "UTF-8":
        if not _utf8(body):
            raise _Malformed("xml: bytes not legal in UTF-8, the entity's encoding (4.3.3)")
        return body.decode("utf-8")
    if name in _LATIN1:
        if max(body, default=0) > 0x7F and _utf8(body):
            noted.append("xml: ISO-8859-1 document whose bytes are also UTF-8 (read as Latin-1)")
        return body.decode("latin-1")
    if name in _ASCII:
        if max(body, default=0) > 0x7F:
            raise _Malformed("xml: bytes not legal in US-ASCII, the declared encoding (4.3.3)")
        return body.decode("ascii")
    if name.startswith("UTF-16") or name in ("UCS-2", "ISO-10646-UCS-2"):
        raise _Malformed("xml: encoding declaration names another encoding than the entity's (4.3.3)")
    raise _Unchecked(f"encoding {m.group(2)}")


def _deterministic(model) -> bool:
    """Whether a content model matches each element against one position at most (3.2.1, E):
    no two positions with one name in the first set or in one follow set (Glushkov)."""
    names, follow = [], defaultdict(set)

    def walk(node):
        kind, payload, occurrence = node
        if kind == "name":
            names.append(payload)
            nullable, first, last = False, {len(names) - 1}, {len(names) - 1}
        elif kind == "seq":
            nullable, first, last = True, set(), set()
            for child in payload:
                c_nullable, c_first, c_last = walk(child)
                for p in last:
                    follow[p] |= c_first
                if nullable:
                    first = first | c_first
                last = (last | c_last) if c_nullable else c_last
                nullable = nullable and c_nullable
        else:
            nullable, first, last = False, set(), set()
            for child in payload:
                c_nullable, c_first, c_last = walk(child)
                nullable, first, last = nullable or c_nullable, first | c_first, last | c_last
        if occurrence in "*+" and occurrence:
            for p in last:
                follow[p] |= first
        return nullable or occurrence in ("*", "?"), first, last

    _, first, _ = walk(model)

    def clash(positions):
        named = [names[p] for p in positions]
        return len(named) != len(set(named))

    return not clash(first) and not any(clash(f) for f in follow.values())


class _Xml:
    def __init__(self, text: str, found: list, noted: list):
        self.s, self.found, self.noted = text, found, noted
        self.ge, self.pe = {}, {}  # name -> (kind, replacement text, declared in a parameter entity)
        self.dtd = self.external = self.pe_refs = False
        self.standalone = None
        self.pe_stack, self.expansions = (), 0

    # lexical pieces
    def S(self, i: int) -> int:
        s = self.s
        while i < len(s) and s[i] in " \t\n":
            i += 1
        return i

    def bad(self, i: int, what: str):
        if self.s.startswith("%", i) and _NAME.match(self.s, i + 1):
            raise _Malformed("xml: parameter-entity reference inside a markup declaration "
                             "(WFC: PEs in Internal Subset)")
        raise _Malformed(f"xml: {what} outside its grammar")

    def need_S(self, i: int, what: str) -> int:
        j = self.S(i)
        if j == i:
            self.bad(i, what)
        return j

    def expect(self, i: int, text: str, what: str) -> int:
        if not self.s.startswith(text, i):
            self.bad(i, what)
        return i + len(text)

    def name(self, i: int, what: str):
        m = _NAME.match(self.s, i)
        if not m:
            self.bad(i, what)
        return m.end(), m.group()

    def reserved(self, name: str, what: str) -> None:
        """Names that begin with xml are reserved (2.3); prefixes that do are reserved too, which
        Namespaces 3 makes a SHOULD NOT."""
        prefix, _, local = name.rpartition(":")
        if prefix and prefix.lower().startswith("xml") and prefix not in ("xml", "xmlns"):
            self.noted.append("xml: prefix beginning with xml (Namespaces 3, SHOULD NOT)")
        if not prefix and local.lower().startswith("xml") and local != "xmlns":
            # 2.3 reserves the names "for standardization" without saying a document that uses
            # them is not well-formed
            self.found.append(f"uncertain: xml: {what} name beginning with xml, reserved (2.3)")

    def qname(self, name: str, what: str) -> None:
        """Namespaces 7: element and attribute names have zero or one colon, around NCNames."""
        if not all(_NCNAME.fullmatch(part) for part in name.split(":")) or name.count(":") > 1:
            self.found.append(f"xml: {what} name not a QName (Namespaces 7)")
        self.reserved(name, what)

    def ncname(self, name: str, what: str) -> None:
        if ":" in name:
            self.found.append(f"xml: colon in {what} name (Namespaces 7)")
        self.reserved(name, what)

    def charref(self, text: str, i: int):
        m = re.compile(r"&#(?:x([0-9a-fA-F]+)|([0-9]+));").match(text, i)
        if not m:
            raise _Malformed("xml: character reference outside its grammar (4.1)")
        code = int(m.group(1), 16) if m.group(1) else int(m.group(2))
        if code > 0x10FFFF or not _CHAR.fullmatch(chr(code)) or 0xD800 <= code <= 0xDFFF:
            raise _Malformed("xml: character reference to a character outside Char (WFC: Legal Character)")
        return m.end(), chr(code)

    def literal(self, i: int, what: str):
        q = self.s[i:i + 1]
        if q not in ('"', "'"):
            self.bad(i, what)
        end = self.s.find(q, i + 1)
        if end < 0:
            raise _Malformed(f"xml: {what} not closed")
        return end + 1, self.s[i + 1:end]

    def system_literal(self, i: int):
        i, value = self.literal(i, "system literal")
        if "#" in value:  # 4.2.2 calls it an error, which is neither a WFC nor a VC
            self.found.append("uncertain: xml: fragment identifier in a system identifier (4.2.2)")
        return i, value

    def pubid_literal(self, i: int):
        i, value = self.literal(i, "public identifier")
        if not _PUBID.fullmatch(value):
            raise _Malformed("xml: public identifier character outside PubidChar (2.3)")
        return i

    def external_id(self, i: int, system_required: bool):
        s = self.s
        if s.startswith("SYSTEM", i):
            return self.system_literal(self.need_S(i + 6, "external identifier"))
        i = self.pubid_literal(self.need_S(self.expect(i, "PUBLIC", "external identifier"), "external identifier"))
        j = self.S(i)
        if s[j:j + 1] in ('"', "'") and j > i:
            return self.system_literal(j)
        if system_required:
            self.bad(j, "external identifier")
        return i, None

    # markup shared by the prolog, the DTD and content
    def comment(self, i: int) -> int:
        end = self.s.find("--", i + 4)
        if end < 0:
            raise _Malformed("xml: comment not closed")
        if not self.s.startswith("-->", end):
            raise _Malformed("xml: -- inside a comment, or a comment ending in - (2.5)")
        return end + 3

    def pi(self, i: int) -> int:
        j, target = self.name(i + 2, "processing instruction")
        if target.lower() == "xml":
            raise _Malformed("xml: processing instruction target xml, or a misplaced XML declaration (2.6, 2.8)")
        self.ncname(target, "a PI target")
        if self.s.startswith("?>", j):
            return j + 2
        k = self.need_S(j, "processing instruction")
        end = self.s.find("?>", k)
        if end < 0:
            raise _Malformed("xml: processing instruction not closed")
        return end + 2

    def misc(self, i: int) -> int:
        while True:
            i = self.S(i)
            if self.s.startswith("<!--", i):
                i = self.comment(i)
            elif self.s.startswith("<?", i):
                i = self.pi(i)
            else:
                return i

    # the document type declaration
    def doctype(self, i: int) -> int:
        s = self.s
        i, name = self.name(self.need_S(i + 9, "document type declaration"), "document type declaration")
        self.qname(name, "the document type")
        self.dtd = True
        j = self.S(i)
        if j > i and (s.startswith("SYSTEM", j) or s.startswith("PUBLIC", j)):
            j, system = self.external_id(j, True)
            self.external = True
            # the external subset is a parsed entity the document references (2.1), which a
            # file on its own does not hold
            self.found.append("uncertain: xml: external DTD subset, outside the document")
            if system == "":
                self.found.append("uncertain: xml: empty system identifier, which names the document itself")
            j = self.S(j)
        if s.startswith("[", j):
            j = self.S(self.declarations(j + 1, top=True))
        return self.expect(j, ">", "document type declaration")

    def declarations(self, i: int, top: bool) -> int:
        s = self.s
        while True:
            i = self.S(i)
            if top and s.startswith("]", i):
                return i + 1
            if not top and i >= len(s):
                return i
            if s.startswith("%", i):
                i = self.pe_reference(i)
            elif s.startswith("<!--", i):
                i = self.comment(i)
            elif s.startswith("<?", i):
                i = self.pi(i)
            elif s.startswith("<!ELEMENT", i):
                i = self.element_decl(i)
            elif s.startswith("<!ATTLIST", i):
                i = self.attlist_decl(i)
            elif s.startswith("<!ENTITY", i):
                i = self.entity_decl(i, in_pe=not top)
            elif s.startswith("<!NOTATION", i):
                i = self.notation_decl(i)
            elif s.startswith("<![", i) and not top:
                raise _Unchecked("conditional section in a parameter entity")
            else:
                raise _Malformed("xml: internal subset outside its grammar (2.8)")

    def pe_reference(self, i: int) -> int:
        """A parameter-entity reference between declarations: its replacement text must match
        extSubsetDecl (WFC: PE Between Declarations)."""
        j, name = self.name(i + 1, "parameter-entity reference")
        j = self.expect(j, ";", "parameter-entity reference")
        self.pe_refs = True
        entity = self.pe.get(name)
        if entity is None:
            self.found.append("uncertain: xml: undeclared parameter entity (VC unless standalone)")
            return j
        if entity[0] != "internal":
            self.found.append("uncertain: xml: external parameter entity, outside the document")
            return j
        if name in self.pe_stack:
            raise _Malformed("xml: recursive parameter entity (WFC: No Recursion)")
        saved, self.s, self.pe_stack = self.s, entity[1], self.pe_stack + (name,)
        try:
            if self.declarations(0, top=False) != len(self.s):
                raise _Malformed("xml: parameter entity text not declarations (WFC: PE Between Declarations)")
        finally:
            self.s, self.pe_stack = saved, self.pe_stack[:-1]
        return j

    def element_decl(self, i: int) -> int:
        s = self.s
        i, name = self.name(self.need_S(i + 9, "element type declaration"), "element type declaration")
        self.qname(name, "an element type")
        i = self.need_S(i, "element type declaration")
        if s.startswith("EMPTY", i):
            i += 5
        elif s.startswith("ANY", i):
            i += 3
        elif s.startswith("(", i) and s.startswith("#PCDATA", self.S(i + 1)):
            i, names = self.S(i + 1) + 7, 0
            while True:
                j = self.S(i)
                if s.startswith("|", j):
                    i, child = self.name(self.S(j + 1), "mixed content declaration")
                    self.qname(child, "an element type")
                    names += 1
                elif s.startswith(")*", j):
                    i = j + 2
                    break
                elif s.startswith(")", j) and not names:
                    i = j + 1
                    break
                else:
                    self.bad(j, "mixed content declaration (3.2.2)")
        elif s.startswith("(", i):
            i, model = self.content_particle(i)
            if not _deterministic(model):
                # 3.2.1: "For compatibility, it is an error if the content model allows an
                # element to match more than one occurrence of an element type"; an error
                # (1.2) that is neither a well-formedness nor a validity constraint
                self.found.append("uncertain: xml: content model not deterministic (3.2.1)")
        else:
            self.bad(i, "element type declaration")
        return self.expect(self.S(i), ">", "element type declaration")

    def content_particle(self, i: int):
        s = self.s
        if s.startswith("(", i):
            i, first = self.content_particle(self.S(i + 1))
            items, separator = [first], None
            while True:
                i = self.S(i)
                if s.startswith(")", i):
                    i += 1
                    break
                if s[i:i + 1] in ("|", ",") and s[i:i + 1]:
                    if separator not in (None, s[i]):
                        raise _Malformed("xml: content model group mixes | and , (3.2.1)")
                    separator = s[i]
                    i, child = self.content_particle(self.S(i + 1))
                    items.append(child)
                else:
                    self.bad(i, "content model (3.2.1)")
            kind, payload = ("choice" if separator == "|" else "seq"), items
        else:
            i, name = self.name(i, "content model (3.2.1)")
            self.qname(name, "an element type")
            kind, payload = "name", name
        occurrence = s[i:i + 1] if s[i:i + 1] in ("?", "*", "+") and s[i:i + 1] else ""
        return i + len(occurrence), (kind, payload, occurrence)

    def enumeration(self, i: int, token, what: str) -> int:
        s = self.s
        i = self.expect(i, "(", what)
        while True:
            m = token.match(s, self.S(i))
            if not m:
                self.bad(self.S(i), what)
            if token is _NAME:
                self.ncname(m.group(), "a notation")
            i = self.S(m.end())
            if s.startswith(")", i):
                return i + 1
            i = self.expect(i, "|", what)

    def attlist_decl(self, i: int) -> int:
        s = self.s
        i, name = self.name(self.need_S(i + 9, "attribute-list declaration"), "attribute-list declaration")
        self.qname(name, "an element type")
        what = "attribute-list declaration (3.3)"
        while True:
            j = self.S(i)
            if s.startswith(">", j):
                return j + 1
            if j == i:
                self.bad(j, what)
            j, attribute = self.name(j, what)
            self.qname(attribute, "an attribute")
            j = self.need_S(j, what)
            for keyword in ("CDATA", "IDREFS", "IDREF", "ID", "ENTITIES", "ENTITY", "NMTOKENS", "NMTOKEN"):
                if s.startswith(keyword, j):
                    j += len(keyword)
                    break
            else:
                if s.startswith("NOTATION", j):
                    j = self.enumeration(self.need_S(j + 8, what), _NAME, what)
                elif s.startswith("(", j):
                    j = self.enumeration(j, _NMTOKEN, what)
                else:
                    self.bad(j, what)
            j = self.need_S(j, what)
            if s.startswith("#REQUIRED", j):
                i = j + 9
            elif s.startswith("#IMPLIED", j):
                i = j + 8
            else:
                if s.startswith("#FIXED", j):
                    j = self.need_S(j + 6, what)
                i, _ = self.attribute_value(j)

    def entity_decl(self, i: int, in_pe: bool) -> int:
        s = self.s
        what = "entity declaration (4.2)"
        i = self.need_S(i + 8, what)
        parameter = False
        if s.startswith("%", i):
            j = self.S(i + 1)
            if j == i + 1:
                self.bad(i, what)
            parameter, i = True, j
        i, name = self.name(i, what)
        self.ncname(name, "an entity")
        i = self.need_S(i, what)
        if s[i:i + 1] in ('"', "'") and s[i:i + 1]:
            i, value = self.entity_value(i)
            kind = "internal"
        else:
            i, value = self.external_id(i, True)  # an external entity keeps its system literal
            kind = "external"
            j = self.S(i)
            if s.startswith("NDATA", j):
                if parameter or j == i:
                    self.bad(j, what)
                i, _ = self.name(self.need_S(j + 5, what), what)
                kind = "unparsed"
        i = self.expect(self.S(i), ">", what)
        table = self.pe if parameter else self.ge
        if name in table:
            self.noted.append("xml: entity declared twice (the first is binding)")
            return i
        table[name] = (kind, value, in_pe)
        if not parameter and name in _PREDEFINED:
            char = _PREDEFINED[name]
            forms = {f"&#{ord(char)};", f"&#x{ord(char):x};", f"&#x{ord(char):X};"}
            if name not in ("lt", "amp"):
                forms.add(char)
            if kind != "internal" or not (value in forms or re.fullmatch(
                    rf"&#(?:0*{ord(char)}|x0*{ord(char):x});", value or "", re.I)):
                self.found.append("xml: predefined entity declared with another replacement text (4.6)")
        return i

    def entity_value(self, i: int):
        """The replacement text of an internal entity (4.5): character references expanded,
        general entity references bypassed; no parameter-entity reference in the internal
        subset (WFC: PEs in Internal Subset)."""
        i, raw = self.literal(i, "entity value")
        out, k = [], 0
        while k < len(raw):
            c = raw[k]
            if c == "%":
                if _NAME.match(raw, k + 1):
                    raise _Malformed("xml: parameter-entity reference in an entity value of the "
                                     "internal subset (WFC: PEs in Internal Subset)")
                raise _Malformed("xml: % in an entity value (4.3.2, EntityValue)")
            if c == "&":
                if raw.startswith("&#", k):
                    k, char = self.charref(raw, k)
                    out.append(char)
                    continue
                m = _NAME.match(raw, k + 1)
                if not m or not raw.startswith(";", m.end()):
                    raise _Malformed("xml: & not starting a reference in an entity value (4.1)")
                out.append(raw[k:m.end() + 1])
                k = m.end() + 1
                continue
            out.append(c)
            k += 1
        return i, "".join(out)

    def notation_decl(self, i: int) -> int:
        what = "notation declaration (4.7)"
        i, name = self.name(self.need_S(i + 10, what), what)
        self.ncname(name, "a notation")
        i, _ = self.external_id(self.need_S(i, what), False)
        return self.expect(self.S(i), ">", what)

    # entity references
    def entity(self, name: str, in_attribute: bool):
        """The declaration a general entity reference names, None for a predefined one, and
        the WFCs that hold for any reference to it."""
        if name in _PREDEFINED:
            return None
        entity = self.ge.get(name)
        if entity is None:
            if not self.dtd or not (self.external or self.pe_refs) or self.standalone == "yes":
                raise _Malformed("xml: reference to an undeclared entity (WFC: Entity Declared)")
            self.found.append("uncertain: xml: entity not declared in the document (it may be declared outside)")
            return ("unknown", None, False)
        if entity[2] and self.standalone == "yes":
            raise _Malformed("xml: entity declared in a parameter entity, referenced in a standalone "
                             "document (WFC: Entity Declared)")
        if entity[0] == "unparsed":
            raise _Malformed("xml: reference to an unparsed entity (WFC: Parsed Entity)")
        if entity[0] == "external" and in_attribute:
            raise _Malformed("xml: external entity referenced in an attribute value (WFC: No External Entity References)")
        self.expansions += 1
        if self.expansions > 10000:
            raise _Unchecked("too many entity expansions")
        return entity

    def attribute_value(self, i: int):
        """AttValue (3.1) and its normalized value (3.3.3), with the WFCs on its references."""
        i, raw = self.literal(i, "attribute value")
        if "<" in raw:
            raise _Malformed("xml: < in an attribute value (3.1)")
        return i, self.expand_attribute(raw, ())

    def expand_attribute(self, text: str, stack) -> str:
        out, k = [], 0
        while k < len(text):
            c = text[k]
            if c != "&":
                out.append(" " if c in "\t\n\r" else c)
                k += 1
                continue
            if text.startswith("&#", k):
                k, char = self.charref(text, k)
                out.append(char)
                continue
            m = _NAME.match(text, k + 1)
            if not m or not text.startswith(";", m.end()):
                raise _Malformed("xml: & not starting a reference (4.1)")
            name, k = m.group(), m.end() + 1
            entity = self.entity(name, True)
            if entity is None:
                out.append(_PREDEFINED[name])
            elif entity[0] == "internal":
                if name in stack:
                    raise _Malformed("xml: recursive entity reference (WFC: No Recursion)")
                if "<" in entity[1]:
                    raise _Malformed("xml: < in the replacement text of an entity referenced in an "
                                     "attribute value (WFC: No < in Attribute Values)")
                if "]]>" in entity[1]:
                    # every referenced parsed entity is well-formed (2.1), and an internal one
                    # is if its replacement text matches content (4.3.2), where ]]> is not
                    # character data (2.4), wherever the reference is
                    self.found.append("xml: ]]> in the replacement text of an entity referenced "
                                      "in an attribute value (2.1, 4.3.2)")
                out.append(self.expand_attribute(entity[1], stack + (name,)))
        return "".join(out)

    # elements
    def element(self, i: int, scope: dict, stack) -> int:
        s = self.s
        i, name = self.name(i + 1, "start tag (3.1)")
        attributes = []
        while True:
            j = self.S(i)
            if s.startswith(">", j) or s.startswith("/>", j):
                break
            if j == i:
                self.bad(j, "start tag (3.1)")
            j, attribute = self.name(j, "start tag (3.1)")
            j = self.expect(self.S(j), "=", "attribute (3.1)")
            i, value = self.attribute_value(self.S(j))
            attributes.append((attribute, value))
        if len({a for a, _ in attributes}) != len(attributes):
            raise _Malformed("xml: attribute specified twice (WFC: Unique Att Spec)")
        scope = self.namespaces(name, attributes, scope)
        if s.startswith("/>", j):
            return j + 2
        return self.content(j + 1, scope, stack, name)

    def namespaces(self, name: str, attributes, scope: dict) -> dict:
        scope = dict(scope)
        for attribute, value in attributes:
            if attribute != "xmlns" and not attribute.startswith("xmlns:"):
                continue
            prefix = attribute[6:]
            if attribute.count(":") > 1 or (prefix and not _NCNAME.fullmatch(prefix)):
                self.found.append("xml: attribute name not a QName (Namespaces 7)")
            if prefix == "xmlns":
                self.found.append("xml: prefix xmlns declared (Namespaces 3, Reserved Prefixes and Namespace Names)")
                continue
            if prefix == "xml":
                if value != XML_NS:
                    self.found.append("xml: prefix xml bound to another namespace (Namespaces 3, Reserved Prefixes and Namespace Names)")
                continue
            if prefix and value == "":
                self.found.append("xml: prefix undeclared by an empty value (Namespaces 3, No Prefix Undeclaring)")
                continue
            if value in (XML_NS, XMLNS_NS):
                self.found.append("xml: reserved namespace name bound (Namespaces 3, Reserved Prefixes and Namespace Names)")
            if value and not URI_REFERENCE.fullmatch(value):
                self.found.append("xml: namespace name not a URI reference (Namespaces 2.2)")
            elif value and not URI.fullmatch(value):
                self.noted.append("xml: relative namespace name (Namespaces 2.2, deprecated)")
            scope[prefix] = value
        self.qname(name, "an element")
        if ":" in name:
            prefix = name.split(":")[0]
            if prefix == "xmlns":
                self.found.append("xml: element name with the prefix xmlns (Namespaces 3)")
            elif not scope.get(prefix):
                self.found.append("xml: element prefix not declared (Namespaces 5, Prefix Declared)")
        expanded = set()
        for attribute, value in attributes:
            if attribute == "xmlns" or attribute.startswith("xmlns:"):
                continue
            self.qname(attribute, "an attribute")
            prefix, _, local = attribute.rpartition(":")
            if prefix and not scope.get(prefix):
                self.found.append("xml: attribute prefix not declared (Namespaces 5, Prefix Declared)")
            key = (scope.get(prefix), local) if prefix else (None, attribute)
            if key in expanded:
                self.found.append("xml: two attributes with one expanded name (Namespaces 6.3, Attributes Unique)")
            expanded.add(key)
            if attribute == "xml:lang" and value and not _BCP47.fullmatch(value):
                # 2.12 says the values "are language identifiers as defined by [IETF BCP 47]"
                # without a WFC or VC
                self.found.append("uncertain: xml: xml:lang value not a BCP 47 language tag (2.12)")
        return scope

    def content(self, i: int, scope: dict, stack, end_name) -> int:
        """content (3.1) up to the end tag of end_name, or to the end of an entity's
        replacement text when end_name is None (4.3.2)."""
        s = self.s
        while True:
            stops = [p for p in (s.find("<", i), s.find("&", i)) if p >= 0]
            stop = min(stops) if stops else len(s)
            if "]]>" in s[i:stop]:
                raise _Malformed("xml: ]]> in character data (2.4)")
            i = stop
            if i >= len(s):
                if end_name is None:
                    return i
                raise _Malformed("xml: element not closed (3)")
            if s[i] == "&":
                i = self.reference(i, scope, stack)
            elif s.startswith("</", i):
                if end_name is None:
                    raise _Malformed("xml: entity replacement text with an end tag but no start tag (4.3.2)")
                j, name = self.name(i + 2, "end tag (3.1)")
                j = self.expect(self.S(j), ">", "end tag (3.1)")
                if name != end_name:
                    raise _Malformed("xml: end tag not the start tag's name (WFC: Element Type Match)")
                return j
            elif s.startswith("<!--", i):
                i = self.comment(i)
            elif s.startswith("<![CDATA[", i):
                end = s.find("]]>", i + 9)
                if end < 0:
                    raise _Malformed("xml: CDATA section not closed (2.7)")
                i = end + 3
            elif s.startswith("<?", i):
                i = self.pi(i)
            elif s.startswith("<!", i):
                raise _Malformed("xml: markup declaration in content (3.1)")
            else:
                i = self.element(i, scope, stack)

    def reference(self, i: int, scope: dict, stack) -> int:
        s = self.s
        if s.startswith("&#", i):
            return self.charref(s, i)[0]
        m = _NAME.match(s, i + 1)
        if not m or not s.startswith(";", m.end()):
            raise _Malformed("xml: & not starting a reference (4.1)")
        name, end = m.group(), m.end() + 1
        entity = self.entity(name, False)
        if entity is None or entity[0] == "unknown":
            return end
        if entity[0] == "external":
            # an external parsed entity is part of the document (2.1) but not of this file
            self.found.append("uncertain: xml: external parsed entity referenced, outside the document")
            if entity[1] == "":
                self.found.append("uncertain: xml: empty system identifier, which names the document itself")
            return end
        if name in stack:
            raise _Malformed("xml: recursive entity reference (WFC: No Recursion)")
        saved, self.s = self.s, entity[1]
        try:  # an internal general entity is well-formed if its text matches content (4.3.2)
            self.content(0, scope, stack + (name,), None)
        finally:
            self.s = saved
        return end

    def document(self) -> None:
        s, i = self.s, 0
        if s.startswith("<?xml") and s[5:6] in (" ", "\t", "\n"):
            m = _XMLDECL.match(s)
            if not m:
                raise _Malformed("xml: XML declaration outside its grammar (2.8)")
            if (m.group(1) or m.group(2)) != "1.0":
                self.noted.append("xml: version other than 1.0 (read as 1.0)")
            self.standalone = m.group(3) or m.group(4)
            i = m.end()
        i = self.misc(i)
        if s.startswith("<!DOCTYPE", i):
            i = self.misc(self.doctype(i))
        if not s.startswith("<", i) or s[i + 1:i + 2] in ("!", "?", "/"):
            raise _Malformed("xml: document outside its grammar, no single root element (2.1)")
        i = self.misc(self.element(i, {"xml": XML_NS}, ()))
        if i != len(s):
            raise _Malformed("xml: content after the root element (2.1)")


def _xml(raw: bytes):
    found, noted = [], []
    try:
        text = _xml_text(raw, found, noted)
        if not _CHAR.fullmatch(text):
            raise _Malformed("xml: character outside the Char production (2.2)")
        if _DISCOURAGED.search(text):
            noted.append("xml: discouraged character (2.2)")
        text = text.replace("\r\n", "\n").replace("\r", "\n")  # 2.11
        _Xml(text, found, noted).document()
    except _Malformed as exc:
        found.append(str(exc))
    return found, noted


CHECKS = {"cbor": _cbor, "json": _json, "xml": _xml}
