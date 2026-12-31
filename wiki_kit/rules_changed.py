"""``code-atlas-wiki rules-changed``: the curated lines whose code this change touched (543).

The change is everything since the branch left the main branch, uncommitted and new files too. Each
anchor is read twice, as it was then and as it is now. A list to read, never a verdict: the
command exits 0 whatever happens, so a hook that runs it stops no push.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from code_atlas import curated, gitutil
from code_atlas.curated import (
    DECISION,
    GONE,
    MEMBER,
    NOT_COMPARED,
    OBJECT,
    UNCHANGED,
    Anchor,
    Line,
    Print,
)
from code_atlas.curated_lines import cut
from wiki_kit import graph, prints, written
from wiki_kit.rules import opened, plain

SHOWN = 50
NO_START = (
    "Nothing was compared: git does not know the commit this branch started from. "
    "Name it with --base REF."
)
NO_FILES = "Nothing was compared: git could not list what changed since then."
CLOSE = (
    "Read each line and its code again. Still right: `code-atlas-wiki rules-check --stamp=ID`. "
    "Not right any more: correct the line."
)
Old = Mapping[str, bytes | None]


@dataclass
class _Touched:
    """Per ``at`` why it is named, its text then and now, and why others were not compared."""

    why: dict[str, str] = field(default_factory=dict)
    then: dict[str, Print] = field(default_factory=dict)
    now: dict[str, Print] = field(default_factory=dict)
    left: dict[str, str] = field(default_factory=dict)


def changed(root: Path, base: str = "", quiet: bool = False) -> str:
    """What the command prints; ``quiet`` answers nothing when there is nothing to read."""
    try:
        wiki, hidden = opened(root)
    except curated.NoWiki as none:
        return "" if quiet else str(none)
    start = gitutil.branch_start(root, base)
    if start is None:
        return NO_START
    old = gitutil.texts_at(root, start)
    if old is None:
        return NO_FILES
    lines = (*wiki.lines, *hidden)
    got = _touched(root, start, old, [found for line in lines for found, _ in line.anchors])
    held = [line for line in wiki.lines if _names(line, got.why)]
    back = sum(_names(line, got.why) for line in hidden)
    left = Counter(got.left[f.at] for line in lines for f, _ in line.anchors if f.at in got.left)
    if quiet and not (held or back or left):
        return ""
    return "\n".join([
        _head(len(held), back, start, bool(left)),
        *_rows(held, got, _written_then(old)),
        *(plain(f"{_n(n, 'anchor')} not compared: {why}") for why, n in sorted(left.items())),
        *([CLOSE] if held else []),
    ])  # fmt: skip


def _names(line: Line, why: Mapping[str, str]) -> bool:
    return any(found.at in why for found, _ in line.anchors)


# --------------------------------------------------------------------------- the anchors


def _touched(root: Path, start: str, old: Old, anchors: Sequence[Anchor]) -> _Touched:
    got = _Touched()
    ask: list[Anchor] = []
    sql = {
        path: (curated.decoded(data or b""), prints.file_text(root, path))
        for path, data in old.items() if written.is_sql(path)
    }  # fmt: skip
    new = _new_sql(old, sql)
    for found in dict.fromkeys(anchors):
        if found.kind == OBJECT:
            if found.name and _mentioned(sql, found.name):
                ask.append(found)
        elif found.path in old:
            now, then = curated.fingerprint(root, found), _then(old[found.path], found)
            if found.kind == MEMBER and now.state != GONE:
                ask.append(found)
            else:
                _judge(got, found, then, now)
    for found, then, now in _asked(root, start, old, ask):
        _judge(got, found, then, now)
        if found.kind != OBJECT or found.at in got.why:
            continue
        naming = [path for path, text in new.items() if _word(found.name).search(text)]
        if naming:
            got.why[found.at] = f"a new file names it: {', '.join(sorted(naming))}: {found.at}"
            got.left.pop(found.at, None)
    return got


def _judge(got: _Touched, found: Anchor, then: Print, now: Print) -> None:
    got.then[found.at], got.now[found.at] = then, now
    unread = [side for side in (then, now) if side.state == NOT_COMPARED]
    if unread:
        got.left[found.at] = unread[0].why or "the file could not be read"
    elif now.state == UNCHANGED and now.sha != then.sha:
        got.why[found.at] = f"the code changed: {found.at}"
    elif now.state != UNCHANGED and then.state == UNCHANGED:
        got.why[found.at] = f"the code is gone: {found.at}"


def _then(data: bytes | None, found: Anchor) -> Print:
    """A file or text anchor as it was; a method only as far as its file was there."""
    if data is None:
        return Print(GONE)
    text = curated.decoded(data)
    if found.kind == curated.TEXT:
        return curated.text_print(text, found.name)
    return Print(UNCHANGED, curated.sha_of(text))


def _asked(
    root: Path, start: str, old: Old, asked: Sequence[Anchor]
) -> list[tuple[Anchor, Print, Print]]:
    """Methods and database objects, then and now: one question to the index for them all."""
    try:
        answers = graph.curated_code(root, [{"at": found.at} for found in asked], start)
    except graph.AnchorError as error:
        unread = Print(NOT_COMPARED, why=str(error))
        return [(found, unread, unread) for found in asked]
    # No index: one answer, "not compared", for both.
    before = [answer.get("then") or answer for answer in answers]
    then = prints.read(root, zip(asked, before, strict=True), old)
    now = prints.read(root, zip(asked, answers, strict=True))
    return [(found, then[found.at], now[found.at]) for found in asked]


# --------------------------------------------------------------------------- database files


def _word(name: str) -> re.Pattern[str]:
    bare = name.replace("[", "").replace("]", "").rpartition(".")[2].strip()
    return re.compile(rf"(?<![\w$#@]){re.escape(bare)}(?![\w$#@])", re.I)


def _mentioned(sql: Mapping[str, tuple[str, str | None]], name: str) -> bool:
    """Does a changed SQL file name this object, then or now?"""
    word = _word(name)
    return any(word.search(text or "") for both in sql.values() for text in both)


def _new_sql(old: Old, sql: Mapping[str, tuple[str, str | None]]) -> dict[str, str]:
    """The SQL files this change adds; a removed file under a new name is not one."""
    gone = {curated.squeeze(then) for path, (then, now) in sql.items() if now is None}
    return {
        path: now for path, (_, now) in sql.items()
        if now is not None and old[path] is None and curated.squeeze(now) not in gone
    }  # fmt: skip


# --------------------------------------------------------------------------- the lines


def _written_then(old: Old) -> dict[str, dict[str, dict[str, str]] | None]:
    """Per changed file of the wiki, the fingerprints its lines carried: id, then ``at``."""
    out: dict[str, dict[str, dict[str, str]] | None] = {}
    for path, data in old.items():
        if path.startswith(f"{curated.LINES_DIR}/"):
            rows: dict[str, dict[str, str]] = {}
            for part in (data or b"").removeprefix(b"\xef\xbb\xbf").split(b"\n"):
                try:
                    row = json.loads(part)
                    rows[row["id"]] = {c["at"]: str(c.get("sha") or "") for c in row["code"]}
                except (ValueError, LookupError, TypeError, AttributeError, RecursionError):
                    continue  # a line nobody could read then carries no fingerprint
            out[path] = rows
    return out


def _rows(
    lines: Sequence[Line], got: _Touched, before: Mapping[str, dict[str, dict[str, str]] | None]
) -> list[str]:
    rows = []
    for line in lines[:SHOWN]:
        why = [
            got.why[found.at] + _mark(line, found, sha, got, before)
            for found, sha in line.anchors if found.at in got.why
        ]  # fmt: skip
        place = f"{line.domain} / {line.topic}"
        rows.append(plain(f"- {line.id} · {line.kind} · {place} · {'; '.join(why)}"))
        said = line.text("decision" if line.kind == DECISION else "today")
        rows.append(plain(f"{'Decided' if line.kind == DECISION else 'Today'}: {cut(said)}"))
    more = [plain(line.id) for line in lines[SHOWN:]]
    return [*rows, *([f"And {len(more)} more: {', '.join(more)}"] if more else [])]


def _mark(
    line: Line, found: Anchor, sha: str, got: _Touched,
    before: Mapping[str, dict[str, dict[str, str]] | None],
) -> str:  # fmt: skip
    """Was the line renewed for the code as it is now, or out of date before the change?"""
    then, now = got.then[found.at], got.now[found.at]
    if then.sha != now.sha and curated.compared(now, sha) == UNCHANGED:
        return " (renewed since)"
    held = before.get(line.path)
    carried = sha if held is None else held.get(line.id, {}).get(found.at, "")
    old = bool(carried) and curated.compared(then, carried) not in (UNCHANGED, NOT_COMPARED)
    return " (out of date before)" if old else ""


def _head(shown: int, hidden: int, start: str, left: bool) -> str:
    since = f"(since {start[:8]})"
    back = f", {hidden} not shown (hidden)" if hidden else ""
    if shown or hidden:
        verb = "line stands" if shown == 1 else "lines stand"
        return f"{shown} curated {verb} on code this change touched {since}{back}."
    if left:
        return f"No curated line to read again among those that could be compared {since}."
    return f"No curated line stands on code this change touched {since}."


def _n(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"
