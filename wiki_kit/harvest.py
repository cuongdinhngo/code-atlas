"""``code-atlas-wiki harvest``: read every ticket from the tracker into ``tickets/`` shards (468).

Each run is the whole truth: every ticket is checked against the schema before anything is
written, each month's shard is rewritten whole, and a shard no ticket falls in is removed. A scoped
harvest (512) also drops the anchor and record lines of tickets that left the scope; a code-only one
(513) writes no ticket text; a redacting one (514) replaces sensitive values before any write.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from wiki_kit import code_only, github, jira, redact, state
from wiki_kit.anchor import AnchorError, anchor_shards, read_tickets, require_index
from wiki_kit.config import WikiConfig
from wiki_kit.exclusion import hidden
from wiki_kit.records import RECORDS_FILE
from wiki_kit.shards import (
    SUFFIX,
    ShardError,
    month_of,
    replace_months,
    rewrite,
    write_shard,
)
from wiki_kit.ticket import HarvestError, UnreadNodes, shown_id, ticket_problems

Fetcher = Callable[[WikiConfig], list[dict[str, Any]]]

# One read-only adapter per `tracker.kind`.
FETCHERS: dict[str, Fetcher] = {"github": github.fetch_tickets, "jira": jira.fetch_tickets}


@dataclass(frozen=True)
class Harvested:
    """What one harvest kept, per month, and what the person must be told about the rest."""

    months: dict[str, int]
    notes: tuple[str, ...] = ()
    redacted: str | None = None  # how many values per category; None unless the mode is redact


def _fragment_shards(config: WikiConfig) -> list[Path]:
    return sorted((config.root / config.knowledge_dir / "fragments").glob(f"*{SUFFIX}"))


def _carry(
    config: WikiConfig, titles: dict[str, str], redactors: dict[str, redact.Redactor] | None
) -> tuple[str, ...]:
    """Bring what older runs built in line with this harvest; return what the person must know.

    A ticket not in ``titles`` leaves the anchors and records. What repeats ticket text follows the
    mode: unresolved names go, record titles are the new ones, and fragments are removed under
    code-only or given the placeholders of their ticket under redact.
    """
    hide = config.redaction_mode != "off"
    dropped = 0

    def anchor_line(row: dict[str, Any]) -> dict[str, Any] | None:
        return (row | {"unresolved": []} if hide else row) if row["id"] in titles else None

    def record(row: dict[str, Any]) -> dict[str, Any] | None:
        if row["id"] not in titles:
            return None
        return row | {"title": titles[row["id"]] or row["id"]} if hide else row

    def fragment(row: dict[str, Any]) -> dict[str, Any] | None:
        nonlocal dropped
        redactor = (redactors or {}).get(str(row.get("ticket")))
        kept = redactor.fragment(row) if redactor else None
        dropped += kept is None
        return kept

    fragments = _fragment_shards(config) if config.code_only else []
    try:
        rewrite(config.root, anchor_shards(config), anchor_line)
        rewrite(config.root, [config.root.joinpath(config.knowledge_dir, *RECORDS_FILE)], record)
        for path in fragments:
            write_shard(config.root, path, [])
        if redactors is not None:
            rewrite(config.root, _fragment_shards(config), fragment)
    except (ShardError, OSError, ValueError) as error:
        raise HarvestError(f"older anchors, records or fragments: {error}") from error
    if dropped:
        return (f"removed {dropped} fragment(s) whose quote is not in the redacted text",)
    if not fragments:
        return ()
    return (f"removed {len(fragments)} fragment shard(s): each fragment quotes ticket text",)


def _left_behind(config: WikiConfig) -> tuple[str, ...]:
    """What new redaction rules cannot clean, said once: pages, git history and the index."""
    pages = len(list((config.root / config.knowledge_dir / "pages").glob("*.md")))
    out = ["earlier commits and an existing code-atlas index may still hold ticket text"]
    if pages:
        what = "those to delete" if config.code_only else "the lines that hold a value"
        out.append(f"{pages} page(s) kept: `code-atlas-wiki lint` names {what}")
    return tuple(out)


def harvest(config: WikiConfig, fetch: Fetcher, keys: frozenset[str]) -> Harvested:
    """Write ``fetch(config)``'s tickets to their monthly shards; return tickets per month.

    A ticket ``keys`` hides is dropped before its schema check, so no message can name it (471).
    """
    try:
        before = state.read(config)
    except state.StateError:
        before = {}  # unreadable: this harvest replaces it
    cut = state.wanted(config) is not None or before is not None
    if config.code_only:
        _index_is_current(config)
    # Code-only keeps no history, so none is asked for.
    try:
        fetched = fetch(replace(config, harvest_changelog=False) if config.code_only else config)
    except UnreadNodes as error:
        nodes = {i: kinds for i, kinds in error.nodes.items() if not hidden({"id": i}, keys)}
        if nodes:
            raise UnreadNodes(nodes) from None
        fetched = error.readable
    tickets = [row for row in fetched if not hidden(row, keys)]
    problems = [f"ticket {shown_id(row)}: {bad}" for row in tickets for bad in ticket_problems(row)]
    twice = sorted(str(i) for i, n in Counter(row.get("id") for row in tickets).items() if n > 1)
    if twice:
        problems.append(f"duplicate ticket id(s): {twice}")
    if problems:
        raise HarvestError("; ".join(problems[:20]))
    notes: tuple[str, ...] = tuple(getattr(fetched, "notes", ()))
    directory = config.root / config.knowledge_dir / "tickets"
    redactors, counts = None, None
    if config.redaction_mode != "off" and directory.is_dir():
        if not state.same_redaction(before, state.wanted(config)) or not _clean(config, keys):
            notes += _left_behind(config)
    if config.code_only:
        tickets = _strip(config, tickets)
    elif rules := redact.load(config):
        counts = Counter[str]()
        people: dict[str, frozenset[str]] = getattr(fetched, "people", {})
        redactors = {r["id"]: rules.ticket(r, people.get(r["id"], ()), counts) for r in tickets}
        tickets = [redactor.row for redactor in redactors.values()]
        notes += (redact.LIMIT,) if rules.has_terms else (redact.NO_TERMS, redact.LIMIT)
    months: dict[str, list[dict[str, Any]]] = {}
    for row in tickets:
        months.setdefault(month_of(row["created"]), []).append(row)
    if config.redaction_mode != "off":
        state.forget(config)
    replace_months(config.root, directory, months)
    if cut:
        notes += _carry(config, {row["id"]: row["title"] for row in tickets}, redactors)
        state.write(config)  # last: until it is written, every reader asks for a new harvest
    by_month = {month: len(rows) for month, rows in sorted(months.items())}
    return Harvested(by_month, notes, None if counts is None else redact.counted(counts))


def _clean(config: WikiConfig, keys: frozenset[str]) -> bool:
    """Whether the stored tickets hold no term listed since they were harvested (514)."""
    rules = redact.load(config)
    if rules is None or not rules.has_terms:
        return True
    try:
        return redact.clean(rules, read_tickets(config, keys))
    except AnchorError:
        return True  # nothing readable is stored; the command that reads it says so


def require_clean(config: WikiConfig, keys: frozenset[str]) -> None:
    """Refuse, for every reader, tickets that hold a term the terms file now lists."""
    if not _clean(config, keys):
        raise state.StateError(state.AGAIN.replace("config", "terms file"))


def _index_is_current(config: WikiConfig) -> None:
    """Refused before the tracker is asked: code-only cannot tell code from prose without it."""
    try:
        require_index(config)
    except AnchorError as error:
        raise HarvestError(f"redaction.mode code-only reads the code graph: {error}") from error


def _strip(config: WikiConfig, tickets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    try:
        return code_only.strip(config, tickets)
    except AnchorError as error:
        raise HarvestError(f"redaction.mode code-only reads the code graph: {error}") from error
