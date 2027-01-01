"""Find a method or a database object by its written form, where the index has none (541).

``Object.name = function``, a method in an object literal, a definition in a file the index left
out. The form decides only where the text starts; one that cannot be read to its end is "not
compared". The language patterns stand here because the core holds none (R1.1).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from itertools import chain
from pathlib import Path

from code_atlas import curated, gitutil
from code_atlas.containment import MAX_READ_BYTES, UnsafeRead, read_bytes
from code_atlas.curated import NOT_COMPARED, NOT_FOUND, UNCHANGED, Print

NO_END = "the end of its text could not be found"
_GIT_TIMEOUT_S = 60.0
_AT_ONCE = 4  # files opened side by side: Windows scans each new one for about 0.1 s
_HELD = 64  # texts in memory at a time
_BLOBS = 500  # texts one git command gives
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
_COMMENT_LINE = re.compile(rf"\s*(?:{'|'.join(map(re.escape, _COMMENT))})")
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
# What stands before the name of an object that SQL makes, in lower case: wider than ``_OBJECT``,
# for a file without it is not parsed. A quoted name and a comment are passed whole; the body
# starts at AS or `(`. A comment inside a comment is not followed: there a parse decides.
MAKES = (
    r"\b(?:create|alter)\b(?>\s+|/\*(?s:.*?)\*/|--[^\n]*|\[(?:[^\]]|\]\])*\]"
    r"""|"[^"]*"|`[^`]*`|\(\s*\)|(?!\bas\b)[^;(]){0,400}?"""
    r"(?:(?:[\[\"`]\s*)?(?<![\w$#@])NAME(?![\w$#@])|/\*(?:(?!\*/)(?s:.))*?/\*)"
)
_FIRST = re.compile("create|alter")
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
    # Nothing is copied here: a large file holds thousands of definitions (555).
    return text.startswith(_COMMENT, at) or bool(
        _COMMENT_LINE.match(text, text.rfind("\n", 0, at) + 1, at)
    )


def _whole(text: str, start: int) -> str | None:
    """From the line at ``start`` to the end of its body: the closing brace, or the indent."""
    end = text.find("\n", start)
    first = text[start : end if end >= 0 else len(text)]
    if re.match(r"\s*(?:async\s+)?def\b", first):
        return _indented(text, start)
    if "=>" in first and "{" not in first.partition("=>")[2]:
        return first
    close = _closed(text, start)
    if close is None:
        return None
    end = text.find("\n", close)
    return text[start : end if end >= 0 else len(text)]


def _indented(text: str, start: int) -> str:
    """From the line at ``start`` to the last one that stands deeper than it."""
    end = _line_end(text, start)
    first = text[start:end]
    depth = len(first) - len(first.lstrip())
    while end < len(text):
        after = _line_end(text, end + 1)
        line = text[end + 1 : after]
        if line.strip() and len(line) - len(line.lstrip()) <= depth and line.strip()[0] not in ")]":
            break
        end = after
    return text[start:end]


def _line_end(text: str, start: int) -> int:
    end = text.find("\n", start)
    return end if end >= 0 else len(text)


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
    same = sorted({*filter(is_sql, named)} - edited)
    blobs = (gitutil.entries_at(root, (".",), "HEAD") or {}) if same else {}
    for path, read in chain(
        zip(same, _held_texts(root, {path: blobs.get(path, "") for path in same}), strict=True),
        texts_of(root, filter(is_sql, edited), old),
    ):
        text = read or ""
        # A file is asked about the names git found in it, never those found in another file.
        # The plain search comes first: the pattern is slow, and most names are not in most files.
        spoken = [
            name for name in held
            if path in edited or (bare[name] in text and _word(bare[name]).search(text))
        ]  # fmt: skip
        found = list(_definitions(text, spoken))
        if found and path not in edited:  # git may hold another body, as with ``ident``
            found = list(_definitions(text_of(root, path) or "", spoken))
        for name, body in found:
            held[name].setdefault(_version(path), set()).add(curated.sha_of(body))
    return out | {name: _latest(versions) for name, versions in held.items() if versions}


def defined(root: Path, names: Iterable[str]) -> set[str]:
    """What SQL files create, tables included, that is one of ``names``: as written there (549)."""
    return search(root, names)[0]


def search(root: Path, names: Iterable[str]) -> tuple[set[str], bool]:
    """As ``defined``, and whether git could name every file to read."""
    asked = list(names)
    words = sorted({word for word in map(_bare, asked) if word})
    if not words:
        return set(), True
    with ThreadPoolExecutor(_AT_ONCE) as pool:  # four questions to git, none needs another
        naming, new = pool.submit(_naming, root, words), pool.submit(gitutil.ls_untracked, root)
        unlike = pool.submit(gitutil.unlike_head, root, ("filter", "working-tree-encoding"))
        ids = pool.submit(gitutil.entries_at, root, (".",), "HEAD")
    edited = {*(new.result() or ()), *(unlike.result() or ())}
    same = set(filter(is_sql, naming.result() or ())) - edited
    blobs = {} if unlike.result() is None else ids.result() or {}
    out: set[str] = set()
    for text in chain(
        _held_texts(root, {path: blobs.get(path, "") for path in sorted(same)}),
        (text or "" for _, text in texts_of(root, filter(is_sql, edited))),
    ):
        made = [
            re.sub(r'[\s`"]', "", found[1]) for found in _every(text, _TABLE, _MADE)
            if not _commented(text, found.start())
        ]  # fmt: skip
        out |= {one for one in made if any(curated.same_name(one, name) for name in asked)}
    return out, None not in (naming.result(), new.result(), unlike.result())


def _held_texts(root: Path, ids: Mapping[str, str]) -> Iterator[str]:
    """The text of each unchanged file, by its blob id: one git process reads hundreds of them in
    the time that opening a few takes (555). A file git cannot give, or too large, is opened."""
    for paths, size in _in_parts(root, ids):
        fits = size <= MAX_READ_BYTES
        held = gitutil.blob_contents(root, [ids[path] for path in paths]) if fits else None
        if held is None:
            yield from (text or "" for _, text in texts_of(root, paths))
        else:
            yield from (curated.decoded(held[ids[path]]) for path in paths)


def _in_parts(root: Path, paths: Iterable[str]) -> Iterator[tuple[list[str], int]]:
    """``paths`` in the order given, in parts small enough to hold at once, each with its bytes; a
    file that is larger than that stands alone."""
    part: list[str] = []
    size = 0
    for path in paths:
        try:
            one = (root / path).stat().st_size
        except OSError:
            one = 0
        if part and (len(part) == _BLOBS or size + one > MAX_READ_BYTES):
            yield part, size
            part, size = [], 0
        part.append(path)
        size += one
    if part:
        yield part, size


def _every(text: str, *patterns: re.Pattern[str]) -> Iterator[re.Match[str]]:
    """What ``finditer`` of each pattern finds. They begin with CREATE or ALTER, and that word is
    looked for first: a pattern that ignores case is tried at every letter (555)."""
    low = text.lower()
    if len(low) != len(text):  # a letter that is two in lower case moves every place behind it
        yield from chain.from_iterable(pattern.finditer(text) for pattern in patterns)
        return
    starts = [found.start() for found in _FIRST.finditer(low)]
    for pattern in patterns:
        end = 0
        for at in starts:
            found = pattern.match(text, at) if at >= end else None
            if found:
                end = found.end()
                yield found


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
    for found in _every(text, _MADE) if names else ():
        defined = "".join(found[1].split())
        same = [name for name in names if curated.same_name(defined, name)]
        if same and not _commented(text, found.start()):
            end = _BATCH_END.search(text, found.end())
            body = text[found.start() : end.start() if end else len(text)]
            yield from ((name, body) for name in same)
