"""What a commit changed, read from its diff: files, functions, tables and SQL objects."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from wiki_kit.briefing.settings import Settings

_COMMENT = re.compile(r"\s*(?:/?\*|//|--|#(?!\[)|$)")
_SQL_NOTE = re.compile(r"\s--\s.*")
_NEXT_DECLARED = re.compile(r"\s*/\*\*")
_NAMED_TABLE = re.compile(r"\b(?:from|join|update|into)\s+[\[`\"]?([a-z_]\w*)", re.I)
_DEFINED = re.compile(
    r"\b(?:create|alter)(?:\s+or\s+(?:alter|replace))?\s+(?:proc|procedure|view|function|trigger)\s+"
    r"(?:[\[`\"]?\w+[\]`\"]?\s*\.\s*)?[\[`\"]?(\w+)",
    re.I,
)
_SQL_PROSE = re.compile(r"\s*(?:--|PRINT\b)", re.I)
_VERSION = re.compile(r"^[A-Z]?\d[\d.\-]*_+")


@dataclass
class Touched:
    files: list[str] = field(default_factory=list)
    methods: set[tuple[str, str]] = field(default_factory=set)
    tables: set[str] = field(default_factory=set)


def under(path: str, dirs: Iterable[str]) -> bool:
    return any(path == one or path.startswith(f"{one.rstrip('/')}/") for one in dirs)


def _path(line: str) -> str:
    """The path of a ``diff --git a/X b/X`` line; git pairs no renames here, so both are one."""
    rest = line.removeprefix("diff --git ")
    size = (len(rest) - 5) // 2
    return rest[2 : 2 + size] if rest.startswith("a/") else ""


def touched(diff: str, settings: Settings) -> Touched:
    """Files, ``(file, function)`` pairs and lower-case tables. A comment line counts for nothing.

    A changed line belongs to the function git names above its hunk, or to the one it declares.
    """
    declares, schema = settings.patterns.declares, settings.sql.schema
    table = re.compile(rf"\b{re.escape(schema)}\.(\w+)", re.I) if schema else _NAMED_TABLE
    out = Touched()
    path, inside, function = "", False, ""
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            path, inside, function = _path(line), False, ""
            if path:
                out.files.append(path)
        elif line == "+++ /dev/null" and not inside:
            path = ""  # deleted: it changed, but none of its functions is left to look at
        elif line.startswith("@@"):
            inside = True
            found = declares.match(line.split("@@", 2)[-1])
            function = found["name"] if found else ""
        elif inside and path and line[:1] in ("+", "-"):
            text = line[1:]
            if _NEXT_DECLARED.match(text):
                function = ""  # what follows a new docblock is not in the function above it
            if _COMMENT.match(text):
                continue
            if found := declares.match(text):
                function = ""
                out.methods.add((path, found["name"]))
            elif function:
                out.methods.add((path, function))
            if not under(path, settings.test_dirs):
                out.tables |= {name.lower() for name in table.findall(_SQL_NOTE.sub("", text))}
    return out


def defined(text: str) -> list[str]:
    """The procedures, functions, views and triggers a SQL text creates or alters."""
    lines = (line for line in text.split("\n") if not _SQL_PROSE.match(line))
    return [name for line in lines for name in _DEFINED.findall(line)]


def unversioned(path: str) -> str:
    """A migration's file name without its number: a renumbered one stays the same migration."""
    return _VERSION.sub("", path.rsplit("/", 1)[-1])
