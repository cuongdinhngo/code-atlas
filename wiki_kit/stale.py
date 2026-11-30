"""``code-atlas-wiki stale``: flag stale page sections; write ``capabilities.toml`` (472).

A section cites files (``path:line``), tickets (a link whose text is a key) and, through the
fragments behind those tickets, symbols. Each is judged by 384 against the snapshot taken at the
page's ``revision``: a cited symbol whose body, signature or presence changed flags **strong**; a
cited file with any change, or a cited symbol that moved or cannot be judged, flags **weak**.
Every page is judged before anything is written, so a failure writes nothing (R6.5).
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from code_atlas import gitutil, symbol_changes
from code_atlas.containment import (
    UnsafeRead,
    make_private_dir,
    read_text,
    require_writable,
    safe_write,
)
from wiki_kit import graph
from wiki_kit.anchor import _revision
from wiki_kit.config import WikiConfig
from wiki_kit.exclusion import hidden
from wiki_kit.graph import AnchorError
from wiki_kit.shards import SUFFIX, ShardError, read_shard

__all__ = ["CAPABILITIES", "LEVELS", "STATUSES", "StaleError", "stale"]

CAPABILITIES = "capabilities.toml"
SCHEMA_VERSION = 1
NONE, WEAK, STRONG = "none", "weak", "strong"
LEVELS = (NONE, WEAK, STRONG)
STATUSES = frozenset(
    {
        symbol_changes.UNCHANGED,
        symbol_changes.BODY_CHANGED,
        symbol_changes.SIGNATURE_CHANGED,
        symbol_changes.MOVED,
        symbol_changes.REMOVED,
        symbol_changes.UNKNOWN_AT_BASE,
        symbol_changes.UNKNOWN,
    }
)
_STRONG = frozenset(
    {symbol_changes.BODY_CHANGED, symbol_changes.SIGNATURE_CHANGED, symbol_changes.REMOVED}
)
# A move keeps the body; an unknown is never read as unchanged (R5.6).
_WEAK = frozenset({symbol_changes.MOVED, symbol_changes.UNKNOWN, symbol_changes.UNKNOWN_AT_BASE})

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)")
_FLAG = re.compile(r"^> \*\*Stale \((?:weak|strong)\)\*\* since `")
_LINK = re.compile(r"\[([^\]\n]*)\]\(([^)\n]*)\)")
_CITE = re.compile(r"(?<![\w./-])((?:[\w.-]+/)*[\w-][\w.-]*\.[A-Za-z]\w*):([0-9]+)(?:-[0-9]+)?\b")
_KEY_LINE = re.compile(r"^([A-Za-z_][\w-]*):[ \t]*(.*?)[ \t]*$")
_MONTH_FILE = re.compile(r"^[0-9]{4}-[0-9]{2}$")


class StaleError(RuntimeError):
    """A page, fragment, snapshot or graph answer is not what ``stale`` expects."""


@dataclass
class Section:
    """Lines ``[start, end)`` of a page; ``start`` is the heading, or the front matter's close."""

    start: int
    end: int
    paths: set[str] = field(default_factory=set)
    tickets: set[str] = field(default_factory=set)
    qnames: set[str] = field(default_factory=set)
    level: str = NONE
    named: list[str] = field(default_factory=list)
    hits: set[str] = field(default_factory=set)  # the qnames behind the flag


@dataclass
class Page:
    name: str
    path: Path
    module: str
    revision: str
    lines: list[str]
    sections: list[Section]
    text: str  # as read, flags included


# --------------------------------------------------------------------------- reading a page


def _outside_fences(lines: list[str]) -> list[bool]:
    """Per line, whether it lies outside a fenced block (a fence line itself is inside)."""
    out, marker = [], ""
    for line in lines:
        match = _FENCE.match(line)
        if marker:
            out.append(False)
            if match and match.group(1)[0] == marker[0] and len(match.group(1)) >= len(marker):
                if not line[match.end() :].strip():
                    marker = ""
        elif match:
            out.append(False)
            marker = match.group(1)
        else:
            out.append(True)
    return out


def _front_matter(name: str, lines: list[str]) -> tuple[dict[str, str], int]:
    """The ``key: value`` lines of the front matter, and the index of its closing ``---``."""
    if not lines or lines[0] != "---":
        raise StaleError(f"page {name}: no front matter")
    try:
        close = lines.index("---", 1)
    except ValueError as error:
        raise StaleError(f"page {name}: the front matter is never closed") from error
    keys = {}
    for line in lines[1:close]:
        if match := _KEY_LINE.match(line):
            keys[match.group(1)] = match.group(2)
    return keys, close


def _strip_flags(lines: list[str], outside: list[bool]) -> list[str]:
    """``lines`` without every flag line ``stale`` wrote, nor the blank line before each."""
    out: list[str] = []
    for line, free in zip(lines, outside, strict=True):
        if free and _FLAG.match(line):
            if out and out[-1] == "":
                out.pop()
            continue
        out.append(line)
    return out


def _keys(pattern: re.Pattern[str], text: str) -> set[str]:
    """Ticket keys in ``text``: group 1 when it holds, else the whole match (the ``id`` rule)."""
    found = set()
    for match in pattern.finditer(text):
        key = (match.group(1) if pattern.groups else None) or match.group(0)
        if key:
            found.add(key)
    return found


def read_page(path: Path, root: Path, pattern: re.Pattern[str]) -> Page:
    """One page, its earlier flags removed, cut into sections with their files and tickets."""
    name = path.name
    try:
        text = read_text(root, path)
    except (UnsafeRead, OSError, UnicodeDecodeError) as error:
        raise StaleError(f"page {name} cannot be read: {error}") from error
    lines = text.split("\n")
    keys, _ = _front_matter(name, lines)
    module, revision = keys.get("module", ""), keys.get("revision", "")
    if not module:
        raise StaleError(f"page {name}: the front matter names no module")
    if not gitutil.is_object_id(revision):
        raise StaleError(f"page {name}: revision {revision!r} is not a full commit id")
    lines = _strip_flags(lines, _outside_fences(lines))
    _, close = _front_matter(name, lines)
    outside = _outside_fences(lines)
    starts = [close] + [
        i for i in range(close + 1, len(lines)) if outside[i] and _HEADING.match(lines[i])
    ]
    sections = [Section(s, e) for s, e in zip(starts, [*starts[1:], len(lines)], strict=True)]
    for section in sections:
        for number in range(section.start + 1, section.end):
            if not outside[number]:
                continue
            line = lines[number]
            for link in _LINK.finditer(line):
                section.tickets |= _keys(pattern, link.group(1))
            section.paths |= {m.group(1) for m in _CITE.finditer(_LINK.sub(r"[\1]", line))}
    return Page(name, path, module, revision, lines, sections, text)


# --------------------------------------------------------------------------- fragments, snapshots


def read_fragments(config: WikiConfig, keys: frozenset[str]) -> dict[tuple[str, str], set[str]]:
    """``(ticket, module) -> anchors`` from every kept fragment line."""
    root = config.root
    directory = root / config.knowledge_dir / "fragments"
    shards = sorted(p for p in directory.glob(f"*{SUFFIX}") if _MONTH_FILE.match(p.stem))
    out: dict[tuple[str, str], set[str]] = defaultdict(set)
    for path in shards:
        try:
            rows = read_shard(root, path)
        except (ShardError, OSError, ValueError) as error:
            raise StaleError(f"a fragment shard cannot be read: {error}") from error
        for row in rows:
            if hidden(row, keys):
                continue
            ticket, module, anchors = row.get("ticket"), row.get("module"), row.get("anchors")
            if not (
                isinstance(ticket, str)
                and isinstance(module, str)
                and isinstance(anchors, list)
                and all(isinstance(a, str) and a for a in anchors)
            ):
                raise StaleError(
                    f"fragment {row.get('id')!r} has no ticket, module or anchors list"
                )
            out[(ticket, module)] |= set(anchors)
    return out


def _snapshot_files(name: str, data: object) -> set[str]:
    """The files a 384 snapshot holds symbols in; anything not one is refused."""
    if not isinstance(data, dict) or data.get("format") != symbol_changes.SNAPSHOT_FORMAT:
        raise StaleError(f"{name} is not a {symbol_changes.SNAPSHOT_FORMAT} snapshot")
    symbols = data.get("symbols")
    if not isinstance(symbols, list) or not all(
        isinstance(s, dict) and isinstance(s.get("file"), str) for s in symbols
    ):
        raise StaleError(f"{name} holds no symbols list")
    return {s["file"] for s in symbols}


def _read_snapshot(root: Path, path: Path, page: str) -> set[str]:
    if not path.is_file():
        raise StaleError(f"page {page}: no snapshot {path.name} for its revision")
    try:
        data = json.loads(read_text(root, path))
    except (UnsafeRead, OSError, ValueError) as error:
        raise StaleError(f"snapshot {path.name} cannot be read: {error}") from error
    return _snapshot_files(path.name, data)


# --------------------------------------------------------------------------- judging


def _verdicts(
    root: Path, snapshot: Path, qnames: set[str], paths: set[str]
) -> dict[str, list[tuple[str, str]]]:
    """``subject -> [(qname, status)]`` for one revision's subjects; a foreign shape fails."""
    try:
        lines = graph.changed_since(root, snapshot, sorted(qnames), sorted(paths))
    except AnchorError as error:
        raise StaleError(str(error)) from error
    out: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for line in lines:
        subject, qname, status = line.get("subject"), line.get("qname"), line.get("status")
        if not isinstance(subject, str) or subject not in qnames | paths:
            raise StaleError(f"a verdict answers a subject nobody asked about: {str(line)[:200]}")
        if not isinstance(qname, str) or status not in STATUSES:
            raise StaleError(f"a verdict status stale does not know: {str(line)[:200]}")
        out[subject].append((qname, str(status)))
    return out


def _judge(section: Section, verdicts: Mapping[str, list[tuple[str, str]]]) -> None:
    by_qname = [v for subject in section.qnames for v in verdicts.get(subject, ())]
    by_path = [v for subject in section.paths for v in verdicts.get(subject, ())]
    strong = {v for v in by_qname if v[1] in _STRONG}
    weak = {v for v in by_qname if v[1] in _WEAK}
    weak |= {v for v in by_path if v[1] != symbol_changes.UNCHANGED}
    level, hit = (STRONG, strong) if strong else (WEAK, weak) if weak else (NONE, set())
    section.level = level
    section.named = sorted(f"`{qname}` {status}" for qname, status in hit)
    section.hits = {qname for qname, _ in hit}


def _flagged(page: Page) -> str:
    """The page's text with one flag line per stale section, every other line kept."""
    out: list[str] = []
    for index, section in enumerate(page.sections):
        lines = page.lines[section.start : section.end]
        if index == 0:
            out += page.lines[: section.start]
        if section.level == NONE:
            out += lines
            continue
        flag = f"> **Stale ({section.level})** since `{page.revision[:12]}`: " + ", ".join(
            section.named
        )
        body = lines[1:]
        out += [lines[0], "", flag] + ([] if body[:1] == [""] else [""]) + body
    return "\n".join(out)


# --------------------------------------------------------------------------- capabilities.toml


def _string(value: str) -> str:
    """A TOML basic string: JSON's escapes are TOML's, and DEL is escaped too."""
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007F")


def _array(values: Iterable[str]) -> str:
    return "[" + ", ".join(_string(v) for v in sorted(set(values))) + "]"


def capabilities_toml(revision: str, pages: list[Page]) -> str:
    """One ``[[capability]]`` per page, by page name; every list sorted (R4.2)."""
    out = [f"schema_version = {SCHEMA_VERSION}", f"revision = {_string(revision)}"]
    for page in pages:
        levels = {s.level for s in page.sections}
        level = STRONG if STRONG in levels else WEAK if WEAK in levels else NONE
        hits = {lvl: {q for s in page.sections if s.level == lvl for q in s.hits} for lvl in LEVELS}
        out += [
            "",
            "[[capability]]",
            f"name = {_string(page.module)}",
            f"page = {_string('pages/' + page.name)}",
            f"revision = {_string(page.revision)}",
            f"stale = {_string(level)}",
            f"paths = {_array(p for s in page.sections for p in s.paths)}",
            f"symbols = {_array(q for s in page.sections for q in s.qnames)}",
            f"strong = {_array(hits[STRONG])}",
            f"weak = {_array(hits[WEAK])}",
        ]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- the command


@dataclass(frozen=True)
class Outcome:
    counts: dict[str, int]
    snapshot: str  # written, kept or drifted


def stale(config: WikiConfig, keys: frozenset[str]) -> Outcome:
    """Flag every page's stale sections and write ``capabilities.toml``; count pages per level."""
    root = config.root
    wiki = root / config.knowledge_dir
    try:
        revision, _ = _revision(graph.ask(root, [("get_index_status", {})])[0])
        current_text, current = graph.snapshot_symbols(root)
    except AnchorError as error:
        raise StaleError(str(error)) from error
    current_files = _snapshot_files("--snapshot-symbols", current)
    snapshots = wiki / "snapshots"
    snapshot = snapshots / f"{revision}.json"
    pattern = re.compile(config.key_pattern)
    pages = [read_page(p, root, pattern) for p in sorted((wiki / "pages").glob("*.md"))]
    twice = sorted(m for m, n in Counter(p.module for p in pages).items() if n > 1)
    if twice:
        raise StaleError(f"more than one page for module(s) {twice}: one page per module")
    fragments = read_fragments(config, keys) if pages else {}
    by_revision: dict[str, list[Page]] = defaultdict(list)
    known: dict[tuple[str, str], bool] = {}
    for page in pages:
        by_revision[page.revision].append(page)
    for base, group in sorted(by_revision.items()):
        path = snapshots / f"{base}.json"
        files = current_files if base == revision else _read_snapshot(root, path, group[0].name)
        for page in group:
            for section in page.sections:
                for ticket in section.tickets:
                    for name in fragments.get((ticket, page.module), ()):
                        is_file = name in files or _a_file_at(root, base, name, known)
                        (section.paths if is_file else section.qnames).add(name)
        if base == revision:
            continue  # the page was written at the graph's own revision: nothing changed since
        qnames = {q for page in group for s in page.sections for q in s.qnames}
        paths = {p for page in group for s in page.sections for p in s.paths}
        verdicts = _verdicts(root, path, qnames, paths)
        for page in group:
            for section in page.sections:
                _judge(section, verdicts)
    toml = capabilities_toml(revision, pages)
    flagged = [(page, _flagged(page)) for page in pages]
    state = "drifted" if current.get("drifted") else "kept" if snapshot.is_file() else "written"
    for page, text in flagged:
        if text != page.text:
            _put(root, page.path, text)
    _put(root, wiki / CAPABILITIES, toml)
    if state == "written":
        _put(root, snapshot, current_text)
    counts = Counter(dict.fromkeys(LEVELS, 0))
    for page in pages:
        levels = {s.level for s in page.sections}
        counts[STRONG if STRONG in levels else WEAK if WEAK in levels else NONE] += 1
    return Outcome(dict(counts), state)


def _a_file_at(root: Path, revision: str, name: str, known: dict[tuple[str, str], bool]) -> bool:
    """Whether ``name`` is a file git holds at ``revision``: a file with no symbol is still one."""
    if (revision, name) not in known:
        known[(revision, name)] = gitutil.blob_at(root, revision, name) is not None
    return known[(revision, name)]


def _put(root: Path, path: Path, text: str) -> None:
    try:
        require_writable(root, path)
        make_private_dir(path.parent)
        safe_write(path, text, root=root)
    except (OSError, ValueError) as error:
        raise StaleError(f"{path.name} cannot be written: {error}") from error
