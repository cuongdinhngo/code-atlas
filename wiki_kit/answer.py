"""``code-atlas-wiki check-answer``: refuse an answer that cites what the wiki cannot back (475).

The answer comes in as text and nothing is written. Outside fenced blocks every ``path:line``,
qualified name, ticket and fragment id must resolve (graph for code, kept records for tickets), a
quoted span must be in a ticket its line cites, and an excluded key is refused wherever it
appears, without being named. Every pattern is one negated class or an anchored token, so none
backtracks on hostile text (SEC-PI-03).
"""

from __future__ import annotations

import html
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from code_atlas.containment import UnsafeRead, read_text
from code_atlas.curated_lines import key_scan
from wiki_kit import graph
from wiki_kit.anchor import _NAME, _PATH, _TICK, _lookups, _outlines, _usable_path
from wiki_kit.before import BeforeChangeError, require_index
from wiki_kit.browse import BrowseError, read_fragments, read_records
from wiki_kit.config import WikiConfig
from wiki_kit.exclusion import hidden
from wiki_kit.graph import AnchorError
from wiki_kit.lint import LintError, _quoted, _ticket_texts
from wiki_kit.stale import _CITE, _keys, _outside_fences

__all__ = ["MAX_BYTES", "AnswerError", "Checked", "check_answer", "check_bytes"]

MAX_BYTES = 1 << 20
_QUOTE = re.compile(r'"([^"\n]{1,2000})"')
_LINKED = re.compile(r"\[([^\]\[\n]{1,200})\]\([^)\n]{0,2000}\), tier [A-D]\b")
_BARE = re.compile(r"(?<![^\s(])([^\s,()\[\]]{1,200}), tier [A-D]\b")
_FRAGMENT = re.compile(r"\bfragment ([^\s,()\[\]/]{1,200}/[0-9]+)\b")
_CODE = re.compile(r"`[^`\n]*`")
_SEPARATORS = ("::", "\\", "->", ".")


class AnswerError(ValueError):
    """The graph, the records or the tickets cannot be read, so the answer cannot be judged."""


@dataclass(frozen=True)
class Checked:
    problems: list[str]  # ``line N: ...``, in line order
    counts: dict[str, int] = field(default_factory=dict)


def _fold(text: str) -> str:
    return " ".join(html.unescape(text).split())


def _names(raw: str) -> list[str]:
    """Backticked spans that are qualified names: a separator, and not a path."""
    out = []
    for span in _TICK.findall(raw):
        span = re.sub(r"\(.*\)$", "", span.strip())
        if (
            _NAME.fullmatch(span)
            and any(s in span for s in _SEPARATORS)
            and not _PATH.fullmatch(span)
        ):
            out.append(span)
    return out


def _cites(raw: str) -> list[tuple[str, int, int]]:
    out = []
    for match in _CITE.finditer(raw):
        start, _, end = match.group(0).rsplit(":", 1)[1].partition("-")
        out.append((match.group(1), int(start), int(end or start)))
    return out


def _lines_of(config: WikiConfig, path: str) -> int | None:
    """The file's line count read through containment; None when it cannot be read."""
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts:
        return None
    try:
        text = read_text(config.root, config.root / path)
    except (UnsafeRead, OSError, UnicodeDecodeError):
        return None
    return len(text.split("\n")) - (1 if text.endswith("\n") or not text else 0)


def check_bytes(config: WikiConfig, keys: frozenset[str], data: bytes) -> Checked:
    """``check_answer`` over stdin's bytes: more than 1 MiB or not UTF-8 is refused."""
    if len(data) > MAX_BYTES:
        return Checked([f"line 1: the answer is larger than {MAX_BYTES} bytes"])
    try:
        return check_answer(config, keys, data.decode("utf-8"))
    except UnicodeDecodeError:
        return Checked(["line 1: the answer is not UTF-8"])


def check_answer(config: WikiConfig, keys: frozenset[str], text: str) -> Checked:
    """Every reference in ``text`` that does not resolve, and every excluded key; counts of both."""
    if len(text.encode("utf-8")) > MAX_BYTES:
        return Checked([f"line 1: the answer is larger than {MAX_BYTES} bytes"])
    pattern, scan = re.compile(config.key_pattern), key_scan(keys)
    lines = text.split("\n")
    outside = _outside_fences(lines)
    problems: set[tuple[int, str]] = set()
    cites: dict[tuple[str, int, int], list[int]] = defaultdict(list)
    names: dict[str, list[int]] = defaultdict(list)
    tickets: dict[str, list[int]] = defaultdict(list)
    fragments: dict[str, list[int]] = defaultdict(list)
    quotes: list[tuple[int, str, set[str]]] = []
    for number, raw in enumerate(lines, start=1):
        if scan is not None and scan.search(raw):
            problems.add((number, "names an excluded ticket"))
        if not outside[number - 1]:
            continue
        for cite in _cites(raw):
            cites[cite].append(number)
        for name in _names(raw):
            names[name].append(number)
        found = _keys(pattern, raw)
        found |= {html.unescape(m.group(1)) for m in _LINKED.finditer(raw)}
        found |= {html.unescape(m.group(1)) for m in _BARE.finditer(raw)}
        ids = {html.unescape(m.group(1)) for m in _FRAGMENT.finditer(raw)}
        for fid in ids:
            fragments[fid].append(number)
        cited = found | {fid.rsplit("/", 1)[0] for fid in ids}
        for key in found:
            tickets[key].append(number)
        for match in _QUOTE.finditer(_CODE.sub("", raw)):
            quotes.append((number, _fold(match.group(1)), cited))
    try:
        _resolve(config, keys, cites, names, tickets, fragments, quotes, problems)
    except (AnchorError, BeforeChangeError, BrowseError, LintError) as error:
        raise AnswerError(str(error)) from error
    counts = {
        "paths": len(cites),
        "qnames": len(names),
        "tickets": len(tickets) + len(fragments),
        "quotes": len(quotes),
    }
    return Checked([f"line {n}: {message}" for n, message in sorted(problems)], counts)


def _resolve(
    config: WikiConfig,
    keys: frozenset[str],
    cites: dict[tuple[str, int, int], list[int]],
    names: dict[str, list[int]],
    tickets: dict[str, list[int]],
    fragments: dict[str, list[int]],
    quotes: list[tuple[int, str, set[str]]],
    problems: set[tuple[int, str]],
) -> None:
    root = config.root
    if cites or names:
        status = graph.ask(root, [("get_index_status", {})])[0]
        require_index(status)
        page = status["page_limit"]["value"] if isinstance(status.get("page_limit"), dict) else 50
        wanted = {path for path, _, _ in cites if _usable_path(path)}
        outlines = _outlines(root, wanted, int(page)) if wanted else {}
        lookups = _lookups(root, names, int(page)) if names else {}
        size: dict[str, int | None] = {}
        for (path, start, end), where in cites.items():
            if outlines.get(path) is None:
                bad = f"cites {path!r}, which the graph does not index"
            else:
                size.setdefault(path, _lines_of(config, path))
                last = size[path]
                ok = last is not None and 1 <= start <= end <= last
                bad = "" if ok else f"cites {path}:{start}-{end}, outside the file"
            problems |= {(n, bad) for n in where if bad}
        for name, where in names.items():
            hit = lookups.get(name)
            bad = (
                ""
                if hit is not None and len(hit) == 1
                else f"names {name!r}, which does not name exactly one symbol"
            )
            problems |= {(n, bad) for n in where if bad}
    if not (tickets or fragments or quotes):
        return
    kept = {row["id"] for row in read_records(config, keys)}
    known = {f["id"] for f in read_fragments(config, keys) if f["ticket"] in kept}
    for key, where in tickets.items():
        if hidden({"id": key}, keys):
            problems |= {(n, "names an excluded ticket") for n in where}
        elif key not in kept:
            problems |= {(n, f"names ticket {key!r}, which is not a kept record") for n in where}
    for fid, where in fragments.items():
        if hidden({"id": fid}, keys):
            problems |= {(n, "names an excluded ticket") for n in where}
        elif fid not in known:
            problems |= {
                (n, f"names fragment {fid!r}, which is not a kept fragment") for n in where
            }
    if not quotes:
        return
    texts: dict[str, Any] = {
        k: [_fold(s) for s in v] for k, v in _ticket_texts(config, keys).items()
    }
    for number, quote, cited in quotes:
        if not cited:
            problems.add((number, "quotes words on a line that cites no ticket"))
        elif not _quoted(quote, sorted(cited), texts):
            problems.add((number, "quotes words that are not in the ticket it cites"))
