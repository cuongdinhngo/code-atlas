"""Find a method or a database object by its written form, where the index has none (541).

``Object.name = function``, a method in an object literal, a definition in a file the index left
out. The form decides only where the text starts; one that cannot be read to its end is "not
compared". The language patterns stand here because the core holds none (R1.1).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from code_atlas import curated, gitutil
from code_atlas.containment import UnsafeRead, read_bytes
from code_atlas.curated import NOT_COMPARED, NOT_FOUND, UNCHANGED, Print

NO_END = "the end of its text could not be found"
_GIT_TIMEOUT_S = 60.0
_AT_ONCE = 4  # files opened side by side: Windows scans each new one for about 0.1 s
_HELD = 64  # texts in memory at a time
_WORDS = 200  # in one git command: a command line on Windows holds 32,767 characters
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
_TABLE = re.compile(
    r"\bCREATE\s+(?:TEMPORARY\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"((?:[\[\]\w$#@`\"]+\s*\.\s*)*[\[\]\w$#@`\"]+)",
    re.I,
)
_MADE = re.compile(_OBJECT, re.I)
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


def texts_of(
    root: Path, paths: Iterable[str], old: Old | None = None
) -> Iterator[tuple[str, str | None]]:
    """Each file with its text, a few opened side by side."""
    todo = list(paths)
    with ThreadPoolExecutor(_AT_ONCE) as pool:
        for start in range(0, len(todo), _HELD):
            held = todo[start : start + _HELD]
            yield from zip(held, pool.map(lambda path: text_of(root, path, old), held), strict=True)


def object_prints(root: Path, names: Iterable[str], old: Old | None = None) -> dict[str, Print]:
    """By name, the latest definition of each database object that the text of an SQL file holds.

    One question to git for up to 200 names, and each file is read once (547).
    """
    bare = {name: _bare(name) for name in names}
    out = {name: Print(NOT_FOUND) for name in bare}
    words = sorted({word for word in bare.values() if word})
    if not words:
        return out
    named = _naming(root, words)
    # Another conversion changes no name in the text git holds, so git finds its files.
    new, unlike = gitutil.ls_untracked(root), gitutil.unlike_head(root, ("filter",))
    if named is None or new is None or unlike is None:
        unread = Print(NOT_COMPARED, why="git cannot list the SQL files")
        return {name: unread if bare[name] else out[name] for name in bare}
    edited = {*new, *unlike, *(old or ())}
    held: dict[str, dict[tuple[int, ...], set[str]]] = {name: {} for name in bare if bare[name]}
    for path, read in texts_of(root, filter(is_sql, {*named, *edited}), old):
        text = read or ""
        # A file is asked about the names git found in it, never those found in another file.
        # The plain search comes first: the pattern is slow, and most names are not in most files.
        spoken = [
            name for name in held
            if path in edited or (bare[name] in text and _word(bare[name]).search(text))
        ]  # fmt: skip
        for name, body in _definitions(text, spoken):
            held[name].setdefault(_version(path), set()).add(curated.sha_of(body))
    return out | {name: _latest(versions) for name, versions in held.items() if versions}


def defined(root: Path, names: Iterable[str]) -> set[str]:
    """Those of ``names`` that the text of an SQL file creates, tables included (549)."""
    bare = {name: _bare(name) for name in names}
    words = sorted({word for word in bare.values() if word})
    if not words:
        return set()
    named, new = _naming(root, words), gitutil.ls_untracked(root)
    unlike = gitutil.unlike_head(root, ("filter",))
    out: set[str] = set()
    for _, text in texts_of(root, filter(is_sql, {*(named or ()), *(new or ()), *(unlike or ())})):
        made = [
            re.sub(r'[\s`"]', "", found[1])
            for pattern in (_TABLE, _MADE) for found in pattern.finditer(text or "")
            if not _commented(text or "", found.start())
        ]  # fmt: skip
        out |= {name for name in bare if any(curated.same_name(one, name) for one in made)}
    return out


def _naming(root: Path, words: Sequence[str]) -> set[str] | None:
    out: set[str] = set()
    for at in range(0, len(words), _WORDS):
        some = words[at : at + _WORDS]
        named = gitutil.files_naming(root, *some, revision="HEAD", timeout=_GIT_TIMEOUT_S)
        if named is None:
            return None
        out.update(named)
    return out


def _latest(versions: Mapping[tuple[int, ...], set[str]]) -> Print:
    latest = versions[max(versions)]
    if len(latest) > 1:
        return Print(NOT_COMPARED, why="several files define it, none the latest")
    return Print(UNCHANGED, next(iter(latest)))


def _bare(name: str) -> str:
    return name.replace("[", "").replace("]", "").rpartition(".")[2].strip()


def _word(bare: str) -> re.Pattern[str]:
    """``bare`` as `git grep -w` finds it."""
    return re.compile(rf"(?<![A-Za-z0-9_]){re.escape(bare)}(?![A-Za-z0-9_])")


def _version(path: str) -> tuple[int, ...]:
    found = _VERSION.match(path.rpartition("/")[2])
    return tuple(int(part) for part in re.split(r"[._]", found[1])) if found else ()


def _definitions(text: str, names: Collection[str]) -> Iterable[tuple[str, str]]:
    for found in re.finditer(_OBJECT, text, re.I) if names else ():
        defined = "".join(found[1].split())
        same = [name for name in names if curated.same_name(defined, name)]
        if same and not _commented(text, found.start()):
            end = _BATCH_END.search(text, found.end())
            body = text[found.start() : end.start() if end else len(text)]
            yield from ((name, body) for name in same)
