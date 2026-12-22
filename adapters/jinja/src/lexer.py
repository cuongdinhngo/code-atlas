"""Split a template into data and the three tag kinds by the default delimiters (designer docs).

``{{ }}`` prints, ``{% %}`` is a statement, ``{# #}`` a comment; ``-`` / ``+`` beside a delimiter
is whitespace control and never part of the expression. A delimiter inside a string literal or a
dict literal ends nothing, and ``{% raw %}`` content is data. Offsets are character offsets.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_OPEN = re.compile(r"\{[{%#]")
_ENDRAW = re.compile(r"\{%[-+]?\s*(?P<w>endraw)\s*[-+]?%\}")
_WORD = re.compile(r"\s*(\w+)")


class TemplateError(Exception):
    """A template the lexer cannot split: the message and the 1-based line it starts on."""

    def __init__(self, message: str, line: int) -> None:
        super().__init__(message)
        self.message = message
        self.line = line


@dataclass(frozen=True)
class Tok:
    kind: str  # "data" | "var" | "block" | "comment"
    start: int
    end: int
    inner_start: int
    inner_end: int


def _find_close(text: str, at: int, delimiter: str) -> int:
    """The first ``delimiter`` outside a string literal and outside a ``{ }`` literal, or -1."""
    depth = 0
    i = at
    n = len(text)
    while i < n:
        char = text[i]
        if char in "\"'":
            i += 1
            while i < n and text[i] != char:
                i += 2 if text[i] == "\\" else 1
        elif char == "{":
            depth += 1
        elif depth and char == "}":
            depth -= 1
        elif not depth and text.startswith(delimiter, i):
            return i
        i += 1
    return -1


def _line(text: str, at: int) -> int:
    return text.count("\n", 0, at) + 1


def lex(text: str) -> list[Tok]:
    toks: list[Tok] = []
    pos = 0
    size = len(text)
    while pos < size:
        found = _OPEN.search(text, pos)
        if found is None:
            toks.append(Tok("data", pos, size, pos, size))
            break
        start = found.start()
        if start > pos:
            toks.append(Tok("data", pos, start, pos, start))
        mark = text[start + 1]
        if mark == "#":
            close = text.find("#}", start + 2)
            if close < 0:
                raise TemplateError("unterminated comment", _line(text, start))
            toks.append(Tok("comment", start, close + 2, start + 2, close))
            pos = close + 2
            continue
        inner_start = start + 2
        if inner_start < size and text[inner_start] in "-+":
            inner_start += 1
        delimiter = "}}" if mark == "{" else "%}"
        close = _find_close(text, inner_start, delimiter)
        if close < 0:
            what = "expression" if mark == "{" else "block"
            raise TemplateError(f"unterminated {what} tag", _line(text, start))
        inner_end = close
        if inner_end > inner_start and text[inner_end - 1] in "-+":
            inner_end -= 1
        kind = "var" if mark == "{" else "block"
        toks.append(Tok(kind, start, close + 2, inner_start, inner_end))
        pos = close + 2
        word = _WORD.match(text, inner_start, inner_end)
        if kind == "block" and word is not None and word.group(1) == "raw":
            stop = _ENDRAW.search(text, pos)
            if stop is None:
                raise TemplateError("unterminated raw block", _line(text, start))
            if stop.start() > pos:
                toks.append(Tok("data", pos, stop.start(), pos, stop.start()))
            toks.append(Tok("block", stop.start(), stop.end(), stop.start("w"), stop.end("w")))
            pos = stop.end()
    return toks
