"""Tokens of a template expression, and the call sites in them (Jinja designer docs, expressions).

A call is a name, or ``a.b.c``, followed by ``(``. The name after ``|`` is a filter and the one
after ``is`` a test; neither is a call, though their arguments may hold calls.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_TOKEN = re.compile(
    r"""\s+
    |(?P<string>'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")
    |(?P<number>\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)
    |(?P<name>[^\W\d]\w*)
    |(?P<op>\*\*|//|==|!=|<=|>=|.)""",
    re.VERBOSE | re.DOTALL,
)
_ESCAPE = re.compile(r"\\(.)", re.DOTALL)
_ESCAPED = {"n": "\n", "t": "\t", "r": "\r"}
_OPENERS = {"(": ")", "[": "]", "{": "}"}
_BRACKETS = frozenset("()[]{}")
_KEYWORDS = frozenset(
    {"and", "or", "not", "in", "is", "if", "else", "elif", "for", "true", "false", "none"}
    | {"True", "False", "None"}
)
STRING_MAX = 256


@dataclass(frozen=True)
class Ex:
    kind: str  # "name" | "string" | "number" | "op"
    value: str  # a string's decoded content; the text otherwise
    at: int  # character offset in the template


@dataclass(frozen=True)
class Call:
    chain: tuple[str, ...]
    at: int
    positional: tuple[tuple[Ex, ...], ...]
    keywords: tuple[tuple[str, tuple[Ex, ...]], ...]


def tokens(text: str, start: int, end: int) -> list[Ex]:
    out: list[Ex] = []
    pos = start
    while pos < end:
        found = _TOKEN.match(text, pos, end)
        if found is None:  # unreachable: the op branch takes any character
            break
        pos = found.end()
        kind = found.lastgroup
        if kind is None:
            continue
        value = found.group(kind)
        if kind == "string":
            value = _ESCAPE.sub(lambda m: _ESCAPED.get(m.group(1), m.group(1)), value[1:-1])
        out.append(Ex(kind, value, found.start()))
    return out


def is_op(token: Ex | None, value: str) -> bool:
    return token is not None and token.kind == "op" and token.value == value


def closing(toks: list[Ex], opening: int) -> int:
    """Index of the bracket closing the one at ``opening``; the last index when none does."""
    depth = 0
    for i in range(opening, len(toks)):
        if toks[i].kind == "op" and toks[i].value in _BRACKETS:
            depth += 1 if toks[i].value in _OPENERS else -1
            if depth == 0:
                return i
    return len(toks) - 1


def split_top(toks: list[Ex], separator: str = ",") -> list[list[Ex]]:
    """Non-empty slices of ``toks`` between top-level ``separator`` tokens."""
    parts: list[list[Ex]] = [[]]
    depth = 0
    for token in toks:
        if token.kind == "op" and token.value in _OPENERS:
            depth += 1
        elif token.kind == "op" and token.value in _OPENERS.values():
            depth -= 1
        if depth == 0 and is_op(token, separator):
            parts.append([])
        else:
            parts[-1].append(token)
    return [part for part in parts if part]


def literal(toks: list[Ex]) -> tuple[str | None, str | None]:
    """A slice's contract category (``ARG_LITERALS``) and, for a string, its value."""
    if not toks:
        return None, None
    if all(token.kind == "string" for token in toks):
        value = "".join(token.value for token in toks)
        return "string", value if len(value) <= STRING_MAX else None
    body = toks[1:] if toks[0].kind == "op" and toks[0].value in "+-" else toks
    if len(body) == 1 and body[0].kind == "number":
        return "number", None
    if len(toks) == 1 and toks[0].kind == "name":
        named = {"true": "true", "True": "true", "false": "false", "False": "false"}
        if toks[0].value in named:
            return named[toks[0].value], None
        if toks[0].value in ("none", "None"):
            return "null", None
    if is_op(toks[0], "[") and closing(toks, 0) == len(toks) - 1:
        return "array", None
    return None, None


def _call_args(
    toks: list[Ex],
) -> tuple[tuple[tuple[Ex, ...], ...], tuple[tuple[str, tuple[Ex, ...]], ...]]:
    positional: list[tuple[Ex, ...]] = []
    keywords: list[tuple[str, tuple[Ex, ...]]] = []
    for part in split_top(toks):
        if len(part) > 1 and part[0].kind == "name" and is_op(part[1], "="):
            keywords.append((part[0].value, tuple(part[2:])))
        else:
            positional.append(tuple(part))
    return tuple(positional), tuple(keywords)


def _name_chain(toks: list[Ex], i: int) -> int:
    """Index of the last name of the dotted chain starting at ``i``."""
    while i + 2 < len(toks) and is_op(toks[i + 1], ".") and toks[i + 2].kind == "name":
        i += 2
    return i


def find_calls(toks: list[Ex]) -> list[Call]:
    calls: list[Call] = []
    i = 0
    while i < len(toks):
        token = toks[i]
        after_dot = i > 0 and is_op(toks[i - 1], ".")
        if is_op(token, "|") or (token.kind == "name" and token.value == "is"):
            # The filter or test name is no call, but its arguments are scanned on.
            i += 1
            if token.kind == "name" and i < len(toks) and toks[i].value == "not":
                i += 1
            if i < len(toks) and toks[i].kind == "name":
                i = _name_chain(toks, i)
            else:
                i -= 1
        elif token.kind == "name" and token.value not in _KEYWORDS and not after_dot:
            last = _name_chain(toks, i)
            opening = last + 1
            if opening < len(toks) and is_op(toks[opening], "("):
                end = closing(toks, opening)
                positional, keywords = _call_args(toks[opening + 1 : end])
                chain = tuple(t.value for t in toks[i : last + 1] if t.kind == "name")
                calls.append(Call(chain, token.at, positional, keywords))
            i = last
        i += 1
    return calls
