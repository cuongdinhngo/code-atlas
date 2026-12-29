"""Markdown records of earlier tickets, cut into the pieces a page can quote."""

from __future__ import annotations

import re
from collections.abc import Iterator

from wiki_kit.briefing.settings import Settings

_NOT_PROSE = re.compile(r"```.*?```|<!--.*?-->|<a (?:id|name)=[^>]*>\s*</a>", re.S)
_RULE = re.compile(r"\s*-{3,}\s*$")
_HEADING = re.compile(r"#{1,6} ")
_CELLS = re.compile(r"(?<!\\)\|")
_ITEM = re.compile(r"\s*(?:[-*]|\d+\.) ")
_MARKUP = re.compile(r"\*\*|\[([^\]]*)\]\([^)]*\)")
_WORD = re.compile(r"[^\W\d_]{3,}")
_LONG_ITEM, _TELLING_CELL, _FEWEST_WORDS = 500, 25, 6


def field(text: str, name: str) -> str:
    """The value of a ``**Name:** value`` or ``Name(s): value`` line of a record, or ``""``."""
    found = re.search(rf"^[^\w\n]*{name}(?:\(?s\)?)?[^\w\n]*:([^\n]*)", text, re.I | re.M)
    return found[1].strip("* ") if found else ""


def title(text: str) -> str:
    return text.lstrip().split("\n", 1)[0].lstrip("# ").strip()


def _split(text: str, settings: Settings) -> Iterator[tuple[str, str]]:
    heading, skipped = "", settings.patterns.skipped_lines
    for block in re.split(r"\n\s*\n", _NOT_PROSE.sub("", text)):
        lines = [line for line in block.split("\n") if line.strip() and not _RULE.match(line)]
        lines = [line for line in lines if not skipped.match(line.replace("**", ""))]
        while lines and _HEADING.match(lines[0]):
            heading = lines.pop(0).lstrip("#").strip()
        if not lines or settings.patterns.skipped_headings.search(heading):
            continue
        if lines[0].lstrip().startswith("|"):
            for line in lines[2:]:
                cells = [cell.strip() for cell in _CELLS.split(line)[1:-1]]
                if any(len(cell) > _TELLING_CELL for cell in cells):
                    yield heading, " | ".join(cell for cell in cells if cell)
            continue
        piece = ""
        for line in lines:
            if piece and (_ITEM.match(line) or len(piece) > _LONG_ITEM):
                yield heading, piece
                piece = ""
            piece = f"{piece} {line.strip()}".strip()
        yield heading, piece


def pieces(text: str, settings: Settings) -> list[tuple[str, str]]:
    """``(heading, text)`` of each paragraph, list item and telling table row."""
    out = []
    for heading, piece in _split(text, settings):
        plain = _MARKUP.sub(lambda match: match[1] or "", piece)
        if len(_WORD.findall(plain)) >= _FEWEST_WORDS:
            out.append((heading, plain))
    return out
