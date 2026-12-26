"""``code-atlas-wiki harvest``: read every ticket from the tracker into ``tickets/`` shards (468).

Each run is the whole truth: every ticket is checked against the schema before anything is
written, each month's shard is rewritten whole, and a shard no ticket falls in is removed. A scoped
harvest (512) also drops the anchor and record lines of tickets that left the scope; a code-only one
(513) writes no ticket text.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from wiki_kit import code_only, github, jira, state
from wiki_kit.anchor import AnchorError, anchor_shards, require_index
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
from wiki_kit.ticket import HarvestError, shown_id, ticket_problems

Fetcher = Callable[[WikiConfig], list[dict[str, Any]]]

# One read-only adapter per `tracker.kind`.
FETCHERS: dict[str, Fetcher] = {"github": github.fetch_tickets, "jira": jira.fetch_tickets}


@dataclass(frozen=True)
class Harvested:
    """What one harvest kept, per month, and what the person must be told about the rest."""

    months: dict[str, int]
    notes: tuple[str, ...] = ()


def _fragment_shards(config: WikiConfig) -> list[Path]:
    return sorted((config.root / config.knowledge_dir / "fragments").glob(f"*{SUFFIX}"))


def _carry(config: WikiConfig, ids: set[str]) -> tuple[str, ...]:
    """Bring what older runs built in line with this harvest; return what the person must know.

    A ticket not in ``ids`` leaves the anchors and records. Code-only also drops what quotes or
    repeats ticket text: record titles, unresolved names and every fragment.
    """
    hide = config.code_only

    def anchor_line(row: dict[str, Any]) -> dict[str, Any] | None:
        return (row | {"unresolved": []} if hide else row) if row["id"] in ids else None

    def record(row: dict[str, Any]) -> dict[str, Any] | None:
        return (row | {"title": row["id"]} if hide else row) if row["id"] in ids else None

    fragments = _fragment_shards(config) if hide else []
    try:
        rewrite(config.root, anchor_shards(config), anchor_line)
        rewrite(config.root, [config.root.joinpath(config.knowledge_dir, *RECORDS_FILE)], record)
        for path in fragments:
            write_shard(config.root, path, [])
    except (ShardError, OSError, ValueError) as error:
        raise HarvestError(f"older anchors, records or fragments: {error}") from error
    if not fragments:
        return ()
    return (f"removed {len(fragments)} fragment shard(s): each fragment quotes ticket text",)


def _left_behind(config: WikiConfig) -> tuple[str, ...]:
    """What a switch to code-only cannot clean, said once: pages, git history and the index."""
    pages = len(list((config.root / config.knowledge_dir / "pages").glob("*.md")))
    out = ["earlier commits and an existing code-atlas index may still hold ticket text"]
    if pages:
        out.append(f"{pages} page(s) kept: `code-atlas-wiki lint` names those to delete")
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
    fetched = fetch(replace(config, harvest_changelog=False) if config.code_only else config)
    tickets = [row for row in fetched if not hidden(row, keys)]
    problems = [f"ticket {shown_id(row)}: {bad}" for row in tickets for bad in ticket_problems(row)]
    twice = sorted(str(i) for i, n in Counter(row.get("id") for row in tickets).items() if n > 1)
    if twice:
        problems.append(f"duplicate ticket id(s): {twice}")
    if problems:
        raise HarvestError("; ".join(problems[:20]))
    notes: tuple[str, ...] = tuple(getattr(fetched, "notes", ()))
    directory = config.root / config.knowledge_dir / "tickets"
    if config.code_only:
        tickets = _strip(config, tickets)
        if directory.is_dir() and (before or {}).get("redaction") != config.redaction_mode:
            notes += _left_behind(config)
    months: dict[str, list[dict[str, Any]]] = {}
    for row in tickets:
        months.setdefault(month_of(row["created"]), []).append(row)
    replace_months(config.root, directory, months)
    if cut:
        notes += _carry(config, {row["id"] for row in tickets})
        state.write(config)  # last: until it is written, every reader asks for a new harvest
    return Harvested({month: len(rows) for month, rows in sorted(months.items())}, notes)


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
