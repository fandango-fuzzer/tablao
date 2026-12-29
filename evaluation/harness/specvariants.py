"""Variants of a specification for the specification-dependence research question.

Do Tablao's classes come from the format or from how the specification is written? Two kinds
of variant answer it, both derived from the categories Tablao splits on the original
(`InferenceReport.split_symbols`):

- Rewrites keep the language and change how a choice is written: its alternatives reversed
  (`reorder`), a literal choice as a wider rule with a membership constraint (`membership`) or
  an `or` of equalities (`disjunction`), helper nonterminals inlined or added (`inline`), and
  all of these at once (`combined`). If the classes come from the format, every rewrite infers
  the same classes.
- Widenings remove one distinction: a literal choice is replaced by every other byte string of
  its lengths (`complement`), and a choice between layouts selected by a literal discriminator
  gets each layout under another layout's discriminator (`decouple`). Every input a widening
  adds differs from a valid one in that distinction only. If the format's rules or its
  readers reject those inputs, no correct specification can leave the distinction out.

Fandango keeps no printer that round-trips a specification (the grammar's repr drops the
Python code, generators and comments), so variants are made on the text: a rule is a line
`<name> ::= rhs` with backslash continuations, its alternatives the top-level `|` operands.
"""
from __future__ import annotations

import ast
import hashlib
import io
import re
from dataclasses import dataclass
from typing import Callable

# ------------------------------------------------------------------------------ rule text


def _rule_span(text: str, name: str) -> tuple[int, int, str]:
    """(start, end, rhs) of the rule of `name` (a nonterminal like '<encoding>')."""
    match = re.compile(r"^" + re.escape(name) + r"\s*::=", re.M).search(text)
    if match is None:
        raise KeyError(name)
    end = match.end()
    while True:
        line_end = text.find("\n", end)
        line_end = len(text) if line_end < 0 else line_end
        if text[end:line_end].rstrip().endswith("\\"):
            end = line_end + 1
            continue
        return match.start(), line_end, text[match.end():line_end]


def has_rule(text: str, name: str) -> bool:
    try:
        _rule_span(text, name)
    except KeyError:
        return False
    return True


def rule(text: str, name: str) -> str:
    """The right-hand side of `name`'s rule on one line."""
    rhs = _rule_span(text, name)[2]
    return " ".join(part.strip().rstrip("\\").strip() for part in rhs.split("\n")).strip()


def set_rule(text: str, name: str, rhs: str) -> str:
    start, end, _ = _rule_span(text, name)
    return text[:start] + f"{name} ::= {rhs}" + text[end:]


def alternatives(rhs: str) -> list[str]:
    """Top-level `|` operands, outside quotes, brackets and parentheses."""
    parts, depth, quote, current, i = [], 0, None, "", 0
    while i < len(rhs):
        ch = rhs[i]
        if quote:
            current += ch
            if ch == "\\" and i + 1 < len(rhs):
                current += rhs[i + 1]
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            current += ch
        elif ch in "([{":
            depth += 1
            current += ch
        elif ch in ")]}":
            depth -= 1
            current += ch
        elif ch == "|" and depth == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += ch
        i += 1
    parts.append(current.strip())
    return parts


def literal(alternative: str):
    """The bytes or str value of an alternative that is one literal, else None."""
    if not re.fullmatch(r"[bB]?'(?:[^'\\]|\\.)*'|[bB]?\"(?:[^\"\\]|\\.)*\"", alternative):
        return None
    try:
        return ast.literal_eval(alternative)
    except (ValueError, SyntaxError):
        return None


def _is_name(alternative: str) -> bool:
    return re.fullmatch(r"<[\w\-]+>", alternative) is not None


def flatten(text: str, name: str, seen: frozenset = frozenset()) -> list | None:
    """The literal values a choice derives, through helper nonterminals that are themselves
    literal choices (TGA's `<image_type> ::= <colour_mapped> | ...`), else None."""
    if name in seen or not has_rule(text, name):
        return None
    values = []
    for alternative in alternatives(rule(text, name)):
        value = literal(alternative)
        if value is not None:
            values.append(value)
        elif _is_name(alternative):
            inner = flatten(text, alternative, seen | {name})
            if inner is None:
                return None
            values.extend(inner)
        else:
            return None
    return values


def add_constraint(text: str, constraint: str) -> str:
    """Append a hard constraint after the grammar (before the first Python definition)."""
    match = re.search(r"^(def |class |import |from |[A-Za-z_][\w]* = )", text, re.M)
    position = match.start() if match else len(text)
    return text[:position] + f"where {constraint}\n\n" + text[position:]


def _any(values: list) -> str:
    """A grammar expression for any string of the values' lengths (a contiguous range)."""
    unit = "<byte>" if isinstance(values[0], bytes) else "<char>"
    low, high = min(map(len, values)), max(map(len, values))
    if low == high:
        return unit if low == 1 else f"{unit}{{{low}}}"
    return f"{unit}{{{low},{high}}}"


def _function(values: list) -> str:
    return "bytes" if isinstance(values[0], bytes) else "str"


def _py(values: list) -> str:
    return "[" + ", ".join(repr(v) for v in values) + "]"


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _enumeration(text: str, symbol: str) -> list | None:
    """The values of a literal choice of one type with distinct values, else None."""
    if not has_rule(text, symbol):
        return None
    values = [literal(a) for a in alternatives(rule(text, symbol))]
    if len(values) < 2 or None in values or len({type(v) for v in values}) != 1:
        return None
    return values if len(set(values)) == len(values) else None


# ---------------------------------------------------------------- rewrites (same language)


def reorder(text: str, symbols: list[str]) -> str:
    """Every split choice's alternatives in reverse order."""
    for symbol in symbols:
        if has_rule(text, symbol):
            text = set_rule(text, symbol, " | ".join(reversed(alternatives(rule(text, symbol)))))
    return text


def _as_constraint(text: str, symbols: list[str], form: str) -> str:
    for symbol in symbols:
        values = _enumeration(text, symbol)
        if values is None:
            continue
        subject = f"{_function(values)}({symbol})"
        text = set_rule(text, symbol, _any(values))
        if form == "in":
            text = add_constraint(text, f"{subject} in {_py(values)}")
        else:
            text = add_constraint(text, " or ".join(f"{subject} == {v!r}" for v in values))
    return text


def membership(text: str, symbols: list[str]) -> str:
    """Every literal choice as a wider rule with `where f(<x>) in [...]`."""
    return _as_constraint(text, symbols, "in")


def disjunction(text: str, symbols: list[str]) -> str:
    """Every literal choice as a wider rule with `where f(<x>) == a or ...`."""
    return _as_constraint(text, symbols, "or")


def inline(text: str, symbols: list[str]) -> str:
    """A split choice between helper nonterminals that are literal choices replaced by their
    literals (TGA's image types); without such a choice, each alternative of a literal choice
    moved into a helper of its own (`outline`)."""
    changed = False
    for symbol in symbols:
        if not has_rule(text, symbol):
            continue
        names = [a for a in alternatives(rule(text, symbol)) if _is_name(a)]
        values = flatten(text, symbol)
        if names and values is not None and len(set(values)) == len(values):
            text = set_rule(text, symbol, " | ".join(repr(v) for v in values))
            changed = True
    return text if changed else outline(text, symbols)


def outline(text: str, symbols: list[str]) -> str:
    """Each alternative of a literal choice moved into a helper nonterminal of its own."""
    for symbol in symbols:
        if _enumeration(text, symbol) is None:
            continue
        alts = alternatives(rule(text, symbol))
        names = [f"<{symbol.strip('<>')}_v{i}>" for i in range(len(alts))]
        text = set_rule(text, symbol, " | ".join(names))
        _start, end, _rhs = _rule_span(text, symbol)
        text = text[:end] + "".join(f"\n{n} ::= {a}" for n, a in zip(names, alts)) + text[end:]
    return text


def combined(text: str, symbols: list[str]) -> str:
    """Reversed order, helpers inlined or outlined, then literal choices as memberships."""
    return membership(inline(reorder(text, symbols), symbols), symbols)


REWRITES: dict[str, Callable[[str, list[str]], str]] = {
    "reorder": reorder, "membership": membership, "disjunction": disjunction,
    "inline": inline, "combined": combined,
}

# ----------------------------------------------------------- widenings (a wider language)

# Constraints that would fail on any value outside a widened choice (a lookup table indexed by
# it, a cross-field rule stated per value): a specification without the distinction would not
# have them either. Per subject and widened symbol: (old, new) text replacements, and a bound
# that keeps the widened field within what a reader could represent at all (a sample width a
# decoder can hold), so that rejections measure the distinction rather than an absurd value.
# Where the bounded complement is a short list of numbers, `values` writes it as the widened
# rule's literals, since a generator cannot build a field that only an arithmetic test bounds.
RELAX: dict[str, dict[str, dict]] = {
    "wave_large": {
        "<encoding>": {"relax": [(
            "bytes(<bits>) in WIDTHS[bytes(<encoding>)]",
            "bytes(<bits>) in WIDTHS.get(bytes(<encoding>), [bytes(<bits>)])")]},
        "<bits>": {"relax": [("bytes(<bits>) in WIDTHS[bytes(<encoding>)]", "True")],
                   "values": [n.to_bytes(2, "little") for n in (4, 12, 20, 28, 36, 40, 48, 56)]},
    },
    "tga_large": {
        "<cmap_entry_size>": {"bound": "bytes(<cmap_entry_size>)[0] <= 32"},
        "<pixel_depth>": {"bound": "bytes(<pixel_depth>)[0] <= 32"},
    },
    "png_large": {
        "<bit_depth>": {
            "relax": [("where bytes(<bit_depth>)[0] in {0: (1, 2, 4, 8, 16), 2: (8, 16), "
                       "3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}[bytes(<colour_type>)[0]]", "")],
            "values": [bytes([n]) for n in range(1, 17) if n not in (1, 2, 4, 8, 16)]},
        "<colour_type>": {"relax": [
            ("6: (8, 16)}[bytes(<colour_type>)[0]]",
             "6: (8, 16)}.get(bytes(<colour_type>)[0], (1, 2, 4, 8, 16))"),
            ("{0: 1, 2: 3, 3: 3, 4: 2, 6: 4}[bytes(<colour_type>)[0]]",
             "{0: 1, 2: 3, 3: 3, 4: 2, 6: 4}.get(bytes(<colour_type>)[0], "
             "len(bytes(<sbit_data>)))")]},
    },
}


@dataclass(frozen=True)
class Widening:
    """One distinction removed: the variant's text, and how to tell an input that uses it."""

    name: str
    kind: str  # "complement" or "decouple"
    symbol: str
    text: str
    # complement: the original's values of `symbol` (hex); decouple: the marker nonterminals.
    values: tuple[str, ...] = ()
    markers: tuple[str, ...] = ()


def complement(text: str, symbol: str, subject: str = "") -> tuple[str, list] | None:
    """`symbol`'s literal choice replaced by every other string of its lengths."""
    values = flatten(text, symbol)
    if not values or len({type(v) for v in values}) != 1:
        return None
    entry = RELAX.get(subject, {}).get(symbol, {})
    if entry.get("values"):
        assert not set(entry["values"]) & set(values), symbol
        text = set_rule(text, symbol, " | ".join(repr(v) for v in entry["values"]))
    else:
        text = set_rule(text, symbol, _any(values))
    for old, new in entry.get("relax", ()):
        if old not in text:
            raise ValueError(f"relaxation not found in {subject}: {old}")
        text = text.replace(old, new)
    if not entry.get("values"):
        text = add_constraint(text, f"{_function(values)}({symbol}) not in {_py(values)}")
    if entry.get("bound"):
        text = add_constraint(text, entry["bound"])
    return text, values


def _discriminator(text: str, alternative: str) -> str | None:
    """The literal an alternative's layout starts with (`<a_record> ::= b'\\x00\\x01' ...`)."""
    body = rule(text, alternative) if _is_name(alternative) and has_rule(text, alternative) \
        else alternative
    if len(alternatives(body)) != 1:
        return None
    first = body.split()[0] if body.split() else ""
    return first if literal(first) is not None else None


def decouple(text: str, symbol: str) -> tuple[str, list[str]] | None:
    """Each layout of a structural choice under another layout's discriminator: the
    discriminator no longer selects the layout."""
    alts = alternatives(rule(text, symbol))
    codes = {a: _discriminator(text, a) for a in alts if _is_name(a)}
    codes = {a: c for a, c in codes.items() if c is not None}
    if len(set(codes.values())) < 2:
        return None
    markers = []
    for alternative, code in codes.items():
        others = sorted({c for c in codes.values() if literal(c) != literal(code)})
        marker = f"<{alternative.strip('<>')}_decoupled>"
        body = rule(text, alternative)
        text = set_rule(text, alternative, marker + body[body.index(code) + len(code):])
        _start, end, _rhs = _rule_span(text, alternative)
        text = text[:end] + f"\n{marker} ::= " + " | ".join(others) + text[end:]
        markers.append(marker)
    return text, markers


def widenings(text: str, symbols: list[str], subject: str = "") -> list[Widening]:
    """One widening per split category that has one: a literal choice's complement, or a
    structural choice's decoupling. Helpers of a widened choice are not widened again."""
    out: list[Widening] = []
    covered: set[str] = set()
    for symbol in symbols:
        if symbol in covered or not has_rule(text, symbol):
            continue
        name = symbol.strip("<>")
        found = complement(text, symbol, subject)
        if found is not None:
            variant, values = found
            covered |= set(helpers(text, symbol))
            out.append(Widening(name, "complement", symbol, variant,
                                values=tuple(v.hex() if isinstance(v, bytes) else
                                             v.encode().hex() for v in values)))
            continue
        decoupled = decouple(text, symbol)
        if decoupled is not None:
            variant, markers = decoupled
            out.append(Widening(name, "decouple", symbol, variant, markers=tuple(markers)))
    return out


def helpers(text: str, symbol: str, seen: frozenset = frozenset()) -> list[str]:
    """The helper nonterminals a literal choice derives its values through."""
    if symbol in seen or not has_rule(text, symbol):
        return []
    found = []
    for alternative in alternatives(rule(text, symbol)):
        if _is_name(alternative):
            found += [alternative] + helpers(text, alternative, seen | {symbol})
    return found


# ------------------------------------------------------------------------------ readers


def _pillow(raw: bytes) -> bool:
    from PIL import Image
    with Image.open(io.BytesIO(raw)) as image:
        image.load()
    return True


def _pypng(raw: bytes) -> bool:
    import png
    reader = png.Reader(bytes=raw)
    _w, _h, rows, _info = reader.read()
    for _row in rows:
        pass
    return True


def _tarfile(raw: bytes) -> bool:
    import tarfile
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for member in archive.getmembers():
            if member.isfile():
                archive.extractfile(member).read()
    return True


def _json(raw: bytes) -> bool:
    import json
    json.loads(raw)
    return True


def _expat(raw: bytes) -> bool:
    from xml.parsers import expat
    expat.ParserCreate().Parse(raw, True)
    return True


# A third-party reader of each format, from the libraries the format's oracle already uses;
# a format without one in Python is read by its C subject's harness (dr_wav, tinycbor).
READERS: dict[str, Callable[[bytes], bool]] = {
    "bmp": _pillow, "tga": _pillow, "png": _pypng, "tar": _tarfile, "json": _json,
    "xml": _expat,
}


def reader_name(spec) -> str:
    reader = READERS.get(spec.harness_dir)
    return reader.__name__.strip("_") if reader else f"{spec.harness_dir} harness"


def reader_accepts(spec, raw: bytes, harness_path=None) -> bool:
    """Whether the format's third-party reader decodes `raw` without an error."""
    reader = READERS.get(spec.harness_dir)
    try:
        if reader is not None:
            return bool(reader(raw))
        if harness_path is None:
            return spec._run_harness([raw]) == 0
        import subprocess
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / f"input.{spec.extension}"
            path.write_bytes(raw)
            return subprocess.run([str(harness_path), str(path)], capture_output=True,
                                  timeout=60).returncode == 0
    except Exception:
        return False
