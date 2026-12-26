"""``code-atlas-wiki lint``: check what the kit and the skills wrote; write nothing (473).

Every file under ``paths.knowledge_dir`` is scanned for an excluded key. Every fragment's quote,
anchors and tier, and every page's prose units, quotes, ticket tiers and code blocks, are checked
against the rules marked **lint** in ``docs/wiki-standard/pages.md``. Findings are sorted (R4.2).
"""

from __future__ import annotations

import html
import json
import re
import shlex
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from code_atlas import gitutil, symbol_changes
from code_atlas.containment import UnsafeRead, read_bytes, read_text
from wiki_kit import before, redact
from wiki_kit.anchor import AnchorError, read_anchors, read_tickets
from wiki_kit.browse import before_command, before_lines, fragment_problems, stale_line
from wiki_kit.config import WikiConfig
from wiki_kit.exclusion import hidden
from wiki_kit.records import TARGET_LISTS
from wiki_kit.report import _share, extractable
from wiki_kit.shards import SUFFIX, ShardError, decode
from wiki_kit.stale import (
    _CITE,
    _FENCE,
    _FLAG,
    _HEADING,
    _LINK,
    Page,
    StaleError,
    _front_matter,
    _keys,
    _outside_fences,
    read_page,
)

__all__ = ["LintError", "Result", "lint", "parse_range"]

_MONTH_FILE = re.compile(r"^[0-9]{4}-[0-9]{2}$")
_BULLET = re.compile(r"^\s*(?:[-*+]|[0-9]+[.)])\s+")
_RULE_ROW = re.compile(r"^\s*\|?[\s:|-]*-[\s:|-]*\|?\s*$")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_CODE_SPAN = re.compile(r"`[^`]*`")
_QUOTED = re.compile(r'"([^"]+)"|“([^”]+)”')


class LintError(ValueError):
    """An input lint must read cannot be read, or git cannot answer ``--retest``."""


@dataclass(frozen=True)
class Result:
    findings: list[str]  # ``path:line rule``, sorted
    coverage: str
    lists: str = ""  # the graph-lists line; empty when no checked page holds a list


@dataclass
class _Unit:
    line: int  # 1-based, in the file as stored
    text: str


@dataclass
class _Read:
    """One page as lint sees it: its prose units, code blocks and everything it cites."""

    page: Page
    rel: str
    units: list[_Unit]
    blocks: list[tuple[int, str | None, list[str]]]  # (fence line, caption, content)
    links: set[str]
    paths: set[str]


def parse_range(text: str) -> tuple[str, str]:
    """``A..B`` as two full object ids; anything else is a ``ValueError``."""
    old, sep, new = text.partition("..")
    if not (sep and gitutil.is_object_id(old) and gitutil.is_object_id(new)):
        raise ValueError(f"{text!r} is not A..B with two full commit ids")
    return old, new


# --------------------------------------------------------------------------- excluded keys


def _key_scan(keys: frozenset[str]) -> re.Pattern[str] | None:
    """An excluded key on token boundaries: ``FIELD-1``; ``#1``, ``/issues/1``; fragment ``1/2``."""
    parts = []
    for key in sorted(keys):
        k = re.escape(key)
        if key.isdigit():
            parts.append(rf"(?:#|/issues/|/pull/){k}(?!\w)|(?<![\w#/.-]){k}/[0-9]+(?!\w)")
        else:
            parts.append(rf"(?<![\w-]){k}(?!\w)")
    return re.compile("|".join(parts)) if parts else None


def _scan(config: WikiConfig, keys: frozenset[str], out: set[tuple[str, int, str]]) -> None:
    root = config.root
    wiki = root / config.knowledge_dir
    scan = _key_scan(keys)
    private = [config.exclude_file, *([config.terms_file] if config.terms_file else [])]
    skip = {(root / path).resolve() for path in private}
    for path in sorted(p for p in wiki.rglob("*") if p.is_file()) if wiki.is_dir() else []:
        if path.resolve() in skip:
            continue
        rel = path.relative_to(root).as_posix()
        try:
            text = read_bytes(root, path).decode("utf-8")
        except (UnsafeRead, OSError, UnicodeDecodeError):
            out.add((rel, 1, "unreadable"))
            continue
        for number, line in enumerate(text.split("\n"), start=1):
            if scan is not None and scan.search(line):
                out.add((rel, number, "excluded-key"))
            elif path.suffix == SUFFIX and line and _a_hidden_row(line, keys):
                out.add((rel, number, "excluded-key"))


def _a_hidden_row(line: str, keys: frozenset[str]) -> bool:
    try:
        rows = decode(f"{line}\n".encode())
    except (ShardError, ValueError):
        return False  # the row's own reader reports the shape
    return bool(rows) and hidden(rows[0], keys)


# --------------------------------------------------------------------------- fragments


def _ticket_texts(config: WikiConfig, keys: frozenset[str]) -> dict[str, list[str]]:
    """Per kept ticket, the texts a quote may come from: title, body and each comment body."""
    try:
        tickets = read_tickets(config, keys)
    except AnchorError as error:
        raise LintError(str(error)) from error
    out = {}
    for ticket in tickets:
        bodies = [c["body"] for c in ticket.get("comments", ()) if isinstance(c.get("body"), str)]
        out[ticket["id"]] = [ticket["title"], ticket["body"], *bodies]
    return out


def _quoted(text: str, ticket_ids: Iterable[str], texts: Mapping[str, list[str]]) -> bool:
    return any(text in source for key in ticket_ids for source in texts.get(key, ()))


def _fragments(
    config: WikiConfig,
    keys: frozenset[str],
    texts: Mapping[str, list[str]],
    lines: Mapping[str, Mapping[str, Any]],
    out: set[tuple[str, int, str]],
) -> dict[tuple[str, str], set[str]]:
    """Check every kept fragment; ``(ticket, module) -> anchors`` of the well-formed ones."""
    root = config.root
    directory = root / config.knowledge_dir / "fragments"
    shards = sorted(p for p in directory.glob(f"*{SUFFIX}") if _MONTH_FILE.match(p.stem))
    backing: dict[tuple[str, str], set[str]] = {}
    rules = redact.load(config)
    for path in shards:
        rel = path.relative_to(root).as_posix()
        try:
            rows = decode(read_bytes(root, path))
        except (ShardError, UnsafeRead, OSError, ValueError):
            out.add((rel, 1, "unreadable"))
            continue
        for number, row in enumerate(rows, start=1):
            if hidden(row, keys):
                continue  # the key scan names this line
            if config.code_only:
                out.add((rel, number, "code-only"))
                continue
            if fragment_problems(row):
                out.add((rel, number, "fragment"))
                continue
            if rules and rules.sensitive(f"{row['quote']}\n{row['fact']}"):
                out.add((rel, number, "sensitive"))
            ticket, line = row["ticket"], lines.get(row["ticket"])
            cited = set(row.get("anchors", ()))  # a field read; only anchor.py names the directory
            if not _quoted(row["quote"], (ticket,), texts):
                out.add((rel, number, "quote"))
            targets = {t for key in TARGET_LISTS for t in line[key]} if line else set()
            if not cited <= targets:
                out.add((rel, number, "anchor-line"))
            if line is None or line["tier"] == "D":
                out.add((rel, number, "tier"))
            backing.setdefault((ticket, row["module"]), set()).update(cited)
    return backing


# --------------------------------------------------------------------------- reading a page


def _caption(line: str) -> tuple[str, int, int] | None:
    """``path:start-end`` (optionally in backticks) as its parts, or None."""
    text = line.strip().strip("`")
    match = _CITE.fullmatch(text)
    if match is None or "-" not in text.rsplit(":", 1)[1]:
        return None
    start, end = text.rsplit(":", 1)[1].split("-")
    return match.group(1), int(start), int(end)


def _list_subjects(line: str) -> list[str] | None:
    """The subjects of a ``before-change`` caption in ``before_command``'s exact form, or None."""
    text = line.strip().strip("`")
    try:
        parts = shlex.split(text)
    except ValueError:
        return None
    subjects = [html.unescape(p) for p in parts[2:]]
    if parts[:2] != ["code-atlas-wiki", "before-change"] or not subjects:
        return None
    if any(not s.strip() or not s.isprintable() or "`" in s for s in subjects):
        return None
    return subjects if before_command(subjects) == text else None


def _prose(line: str) -> bool:
    text = line.strip()
    return bool(
        text
        and not _HEADING.match(line)
        and not _FLAG.match(line)
        and not (text.startswith("<") and text.endswith(">"))
        and not _RULE_ROW.match(line)
    )


def _units(parts: list[tuple[int, str]], bullet: bool) -> list[_Unit]:
    """One unit for a bullet; one per sentence of a paragraph (ending at ``.!?`` + space)."""
    if bullet:
        return [_Unit(parts[0][0], " ".join(t.strip() for _, t in parts))]
    text, starts = "", []
    for number, line in parts:
        starts.append((len(text), number))
        text += line.strip() + " "
    out, pos = [], 0
    for cut in [*_SENTENCE_END.finditer(text), None]:
        end = cut.start() if cut else len(text)
        if text[pos:end].strip():
            out.append(_Unit(max(n for o, n in starts if o <= pos), text[pos:end].strip()))
        pos = cut.end() if cut else end
    return out


def _read(path: Path, config: WikiConfig, pattern: re.Pattern[str]) -> _Read:
    root = config.root
    page = read_page(path, root, pattern)
    lines = page.text.split("\n")
    _, close = _front_matter(page.name, lines)
    outside = _outside_fences(lines)
    blocks: list[tuple[int, str | None, list[str]]] = []
    captions: set[int] = set()
    number = close + 1
    while number < len(lines):
        if outside[number]:
            number += 1
            continue
        end = number
        while end < len(lines) and not outside[end]:
            end += 1
        content = lines[number + 1 : end]
        mark = _FENCE.match(lines[number])
        last = _FENCE.match(content[-1]) if content else None
        if mark and last and last.group(1)[0] == mark.group(1)[0]:
            content = content[:-1]
        above = lines[number - 1] if number - 1 > close else ""
        named = _caption(above) or _list_subjects(above)
        if named:
            captions.add(number - 1)
        blocks.append((number + 1, above if named else None, content))
        number = end
    units: list[_Unit] = []
    current: list[tuple[int, str]] = []
    bullet = False

    def flush() -> None:
        nonlocal current
        if current:
            units.extend(_units(current, bullet))
        current = []

    for index in range(close + 1, len(lines)):
        line = lines[index]
        if not outside[index] or index in captions or not _prose(line):
            flush()
            continue
        line = re.sub(r"^\s*>\s?", "", line)
        if line.lstrip().startswith("|"):
            flush()
            units.append(_Unit(index + 1, line.strip()))
        elif _BULLET.match(line):
            flush()
            bullet, current = True, [(index + 1, _BULLET.sub("", line, count=1))]
        else:
            bullet = bullet if current else False
            current.append((index + 1, line))
    flush()
    links: set[str] = set()
    paths: set[str] = set()
    for index, line in enumerate(lines):
        if index > close and outside[index]:
            for link in _LINK.finditer(line):
                links |= _keys(pattern, link.group(1))
            paths |= {m.group(1) for m in _CITE.finditer(_LINK.sub(r"[\1]", line))}
    paths |= {c[0] for _, cap, _ in blocks if cap and (c := _caption(cap))}
    return _Read(page, path.relative_to(root).as_posix(), units, blocks, links, paths)


# --------------------------------------------------------------------------- checking a page


def _check_page(
    read: _Read,
    config: WikiConfig,
    keys: frozenset[str],
    pattern: re.Pattern[str],
    context: tuple[Mapping[str, list[str]], Mapping[str, Mapping[str, Any]], Mapping[Any, Any]],
    out: set[tuple[str, int, str]],
    lists: Counter[str],
) -> None:
    texts, lines, backing = context
    module, rel = read.page.module, read.rel
    if config.code_only and read.links:
        out.add((rel, 1, "code-only"))
        return
    for unit in read.units:
        linked = sorted({k for m in _LINK.finditer(unit.text) for k in _keys(pattern, m.group(1))})
        cited = _CITE.search(_LINK.sub(r"[\1]", unit.text)) is not None
        if not cited and not any((key, module) in backing for key in linked):
            out.add((rel, unit.line, "uncited"))
        for key in linked:
            line = lines.get(key)
            if not hidden({"id": key}, keys) and (
                line is None or not extractable(line["tier"], config.min_tier)
            ):
                out.add((rel, unit.line, "tier"))
        for match in _QUOTED.finditer(_CODE_SPAN.sub("", unit.text)):
            if not _quoted(match.group(1) or match.group(2), linked, texts):
                out.add((rel, unit.line, "quote"))
    for line_no, caption, content in read.blocks:
        subjects = _list_subjects(caption) if caption else None
        if subjects is None:
            if not _code_matches(config.root, read.page.revision, caption, content):
                out.add((rel, line_no, "code"))
            continue
        verdict = _list_verdict(config, keys, read.page.revision, subjects, content)
        lists[verdict] += 1
        if verdict == "differs":
            out.add((rel, line_no, "graph-list"))


def _list_verdict(
    config: WikiConfig, keys: frozenset[str], revision: str, subjects: list[str], content: list[str]
) -> str:
    """``holds`` or ``differs`` from a re-run at the page's revision; else why it was not re-run."""
    try:
        result = before.before_change(config, keys, subjects, strict=True)
    except before.BeforeChangeError:
        return "graph could not answer"
    if result["revision"] != revision:
        return "graph at another revision"
    again = [line for line in before_lines(result) if not stale_line(line)]
    return "holds" if again == [c for c in content if not stale_line(c)] else "differs"


def _code_matches(root: Path, revision: str, caption: str | None, content: list[str]) -> bool:
    found = _caption(caption) if caption else None
    if found is None:
        return False
    path, start, end = found
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or start < 1 or end < start:
        return False
    blob = gitutil.blob_at(root, revision, f"./{pure.as_posix()}")
    if blob is None:
        return False
    lines = blob.split("\n")
    return end <= len(lines) and lines[start - 1 : end] == content


# --------------------------------------------------------------------------- --retest


def _cited_files(
    read: _Read, wiki: Path, root: Path, anchors: Mapping[tuple[str, str], set[str]]
) -> set[str] | None:
    """Files the page cites, its fragments' anchors resolved by its snapshot; None if unknown."""
    names = {a for key in read.links for a in anchors.get((key, read.page.module), ())}
    if not names:
        return set(read.paths) or None  # a page citing nothing cannot be shown unchanged
    try:
        data = json.loads(read_text(root, wiki / "snapshots" / f"{read.page.revision}.json"))
        _, symbols = symbol_changes.read_snapshot(data)
    except (UnsafeRead, OSError, ValueError):
        return None  # no snapshot: an unknown is never read as unchanged (R5.6)
    files = {s.file for s in symbols}
    by_qname = {s.qname: s.file for s in symbols}
    out = set(read.paths)
    for name in names:
        if name in files:
            out.add(name)
        elif name in by_qname:
            out.add(by_qname[name])
        else:
            return None
    return out


# --------------------------------------------------------------------------- the command


def lint(config: WikiConfig, keys: frozenset[str], retest: tuple[str, str] | None = None) -> Result:
    """Every finding over the knowledge dir, and the coverage line; writes nothing."""
    root = config.root
    wiki = root / config.knowledge_dir
    out: set[tuple[str, int, str]] = set()
    _scan(config, keys, out)
    texts = _ticket_texts(config, keys)
    try:
        lines = {line["id"]: line for line in read_anchors(config, keys)}
    except AnchorError as error:
        raise LintError(str(error)) from error
    backing = _fragments(config, keys, texts, lines, out)
    pattern = re.compile(config.key_pattern)
    reads: list[_Read] = []
    for path in sorted((wiki / "pages").glob("*.md")):
        try:
            reads.append(_read(path, config, pattern))
        except StaleError:
            out.add((path.relative_to(root).as_posix(), 1, "page"))
    verdicts: Counter[str] = Counter()
    changed: set[str] | None = None
    if retest is not None:
        found = gitutil.changed_between(root, *retest)
        if found is None:
            raise LintError(f"git cannot list the paths changed in {retest[0]}..{retest[1]}")
        changed = set(found)
    rules = redact.load(config)
    for read in reads:
        if rules:
            lines_found = redact.sensitive_lines(rules, read.page.text)
            out |= {(read.rel, number, "sensitive") for number in lines_found}
        if changed is not None:
            files = _cited_files(read, wiki, root, backing)
            if files is not None and not files & changed:
                continue
        _check_page(read, config, keys, pattern, (texts, lines, backing), out, verdicts)
    linked, min_tier = {key for read in reads for key in read.links}, config.min_tier
    kept = {i for i, line in lines.items() if i in texts and extractable(line["tier"], min_tier)}
    coverage = (
        f"coverage: {_share(len(kept & linked), len(kept))} ticket(s) at tier "
        f"{min_tier} or above cited by a page"
    )
    findings = [f"{p}:{n} {rule}" for p, n, rule in sorted(out)]
    return Result(findings, coverage, _lists_line(verdicts))


def _lists_line(verdicts: Counter[str]) -> str:
    """``graph lists: n re-run | m not re-run (why)``; empty when no list was met (R5.6)."""
    if not verdicts:
        return ""
    skipped = {k: n for k, n in verdicts.items() if k not in ("holds", "differs")}
    why = ", ".join(f"{n} {k}" for k, n in sorted(skipped.items())) or "none"
    return (
        f"graph lists: {verdicts['holds'] + verdicts['differs']} re-run | "
        f"{sum(skipped.values())} not re-run ({why})"
    )
