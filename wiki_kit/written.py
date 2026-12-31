"""Find a method or a database object by its written form, where the index has none (541).

``Object.name = function``, a method in an object literal, a definition in a file the index left
out. The form decides only where the text starts; one that cannot be read to its end is "not
compared". The language patterns stand here because the core holds none (R1.1).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from pathlib import Path

from code_atlas import curated, gitutil
from code_atlas.containment import UnsafeRead, read_bytes
from code_atlas.curated import NOT_COMPARED, NOT_FOUND, UNCHANGED, Print

NO_END = "the end of its text could not be found"
_GIT_TIMEOUT_S = 60.0
# Files as an earlier commit held them, None for one it did not have.
Old = Mapping[str, bytes | None]
_ASSIGNED = (
    r"(?<![\w$]){0}[\"']?\s*(?:=|:)\s*(?:async\s+)?"
    r"(?:function\b|\([^()]*\)\s*=>|[\w$]+\s*=>)"
)
_DECLARED = r"(?<![\w$.])(?:function\s*\*?|def|func|fun|fn|sub)\s+{0}(?![\w$])"
_SHORT = r"^[ \t]*(?:(?:async|static|get|set|public|private|protected)\s+)*{0}\s*\([^()]*\)\s*\{{"
_COMMENT = ("//", "/*", "*", "--", "#")
_OBJECT = (
    r"\b(?:CREATE(?:\s+OR\s+(?:ALTER|REPLACE))?|ALTER)\s+"
    r"(?:VIEW|PROC(?:EDURE)?|FUNCTION|TRIGGER)\s+((?:[\[\]\w$#@]+\s*\.\s*)*[\[\]\w$#@]+)"
)
_BATCH_END = re.compile(r"^[ \t]*GO[ \t]*;?[ \t\r]*$", re.I | re.M)
_VERSION = re.compile(r"^V(\d+(?:[._]\d+)*)__", re.I)


def member_print(text: str, name: str, assigned_only: bool = False) -> Print | None:
    """Every written form of ``name`` in ``text``; ``None`` when there is none."""
    bare = re.escape(name.split("::")[-1].strip())
    if not bare:
        return None
    forms = [_ASSIGNED] if assigned_only else [_ASSIGNED, _DECLARED, _SHORT]
    starts = sorted({
        text.rfind("\n", 0, found.start()) + 1
        for form in forms for found in re.finditer(form.format(bare), text, re.M)
        if not _commented(text, found.start())
    })  # fmt: skip
    if not starts:
        return None
    parts = [_whole(text, start) for start in starts]
    if None in parts:
        return Print(NOT_COMPARED, why=NO_END)
    return Print(UNCHANGED, curated.sha_of("\n".join(part or "" for part in parts)))


def _commented(text: str, at: int) -> bool:
    return text[text.rfind("\n", 0, at) + 1 : at].lstrip().startswith(_COMMENT) or (
        text[at:].startswith(_COMMENT)
    )


def _whole(text: str, start: int) -> str | None:
    """From the line at ``start`` to the end of its body: the closing brace, or the indent."""
    end = text.find("\n", start)
    first = text[start : end if end >= 0 else len(text)]
    if re.match(r"\s*(?:async\s+)?def\b", first):
        return _indented(text[start:])
    if "=>" in first and "{" not in first.partition("=>")[2]:
        return first
    close = _closed(text, start)
    if close is None:
        return None
    end = text.find("\n", close)
    return text[start : end if end >= 0 else len(text)]


def _indented(text: str) -> str:
    lines = text.split("\n")
    depth = len(lines[0]) - len(lines[0].lstrip())
    held = [lines[0]]
    for line in lines[1:]:
        if line.strip() and len(line) - len(line.lstrip()) <= depth and line.strip()[0] not in ")]":
            break
        held.append(line)
    return "\n".join(held)


# A string, a comment, or a regular expression where a value may start: braces in them are text.
_SKIPPED = re.compile(
    r"""//[^\n]*|/\*.*?\*/|"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|`(?:[^`\\]|\\.)*`"""
    r"""|(?<=[(,=:\[!&|?{};\n])[ \t]*/(?![/*])(?:[^/\\\[\n]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/""",
    re.S,
)


def _closed(text: str, start: int) -> int | None:
    """Where the first brace after ``start`` closes, or ``None``."""
    depth, at = 0, start
    while at < len(text):
        skipped = _SKIPPED.match(text, at)
        if skipped:
            at = skipped.end()
            continue
        if text[at] in "\"'`" or text.startswith("/*", at):
            return None  # a text or comment that never closes: what follows cannot be read
        if text[at] == "{":
            depth += 1
        elif text[at] == "}":
            depth -= 1
            if depth <= 0:
                return at if depth == 0 else None
        at += 1
    return None


def is_sql(path: str) -> bool:
    return path.casefold().endswith(".sql")


def text_of(root: Path, path: str, old: Old | None = None) -> str | None:
    """The file's text, from ``old`` when that names it; ``None`` when there is none to read."""
    try:
        data = old[path] if old is not None and path in old else read_bytes(root, root / path)
    except (UnsafeRead, OSError):
        return None
    return None if data is None else curated.decoded(data)


def object_print(root: Path, name: str, old: Old | None = None) -> Print:
    """The latest definition of a database object that the text of an SQL file holds."""
    bare = name.replace("[", "").replace("]", "").rpartition(".")[2].strip()
    if not bare:
        return Print(NOT_FOUND)
    named = gitutil.files_naming(root, bare, "HEAD", timeout=_GIT_TIMEOUT_S)
    new = gitutil.ls_untracked(root)
    if named is None or new is None:
        return Print(NOT_COMPARED, why="git cannot list the SQL files")
    held: dict[tuple[int, ...], set[str]] = {}
    for path in {*named, *new, *(gitutil.dirty_paths(root) or ()), *(old or ())}:
        if is_sql(path):
            for text in _definitions(text_of(root, path, old) or "", name):
                held.setdefault(_version(path), set()).add(curated.sha_of(text))
    if not held:
        return Print(NOT_FOUND)
    latest = held[max(held)]
    if len(latest) > 1:
        return Print(NOT_COMPARED, why="several files define it, none the latest")
    return Print(UNCHANGED, next(iter(latest)))


def _version(path: str) -> tuple[int, ...]:
    found = _VERSION.match(path.rpartition("/")[2])
    return tuple(int(part) for part in re.split(r"[._]", found[1])) if found else ()


def _definitions(text: str, name: str) -> Iterable[str]:
    for found in re.finditer(_OBJECT, text, re.I):
        if curated.same_name("".join(found[1].split()), name) and not _commented(
            text, found.start()
        ):
            end = _BATCH_END.search(text, found.end())
            yield text[found.start() : end.start() if end else len(text)]
