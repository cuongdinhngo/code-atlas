"""``code-atlas-wiki harvest``: read every ticket from the tracker into ``tickets/`` shards (468).

Each run is the whole truth: every ticket is checked against the schema before anything is
written, each month's shard is rewritten whole, and a shard no ticket falls in is removed. A scoped
harvest (512) also drops the anchor and record lines of tickets that left the scope.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from wiki_kit import github, jira, state
from wiki_kit.anchor import anchor_shards
from wiki_kit.config import WikiConfig
from wiki_kit.exclusion import hidden
from wiki_kit.records import RECORDS_FILE
from wiki_kit.shards import ShardError, keep_ids, month_of, replace_months
from wiki_kit.ticket import HarvestError, ticket_problems

Fetcher = Callable[[WikiConfig], list[dict[str, Any]]]

# One read-only adapter per `tracker.kind`.
FETCHERS: dict[str, Fetcher] = {"github": github.fetch_tickets, "jira": jira.fetch_tickets}


@dataclass(frozen=True)
class Harvested:
    """What one harvest kept, per month, and what the person must be told about the rest."""

    months: dict[str, int]
    notes: tuple[str, ...] = ()


def _keep_only(config: WikiConfig, ids: set[str]) -> None:
    """Drop every anchor and record line of a ticket not in ``ids``."""
    record_file = config.root.joinpath(config.knowledge_dir, *RECORDS_FILE)
    try:
        keep_ids(config.root, [*anchor_shards(config), record_file], ids)
    except (ShardError, OSError, ValueError) as error:
        raise HarvestError(f"anchors or records cannot be cut to the scope: {error}") from error


def harvest(config: WikiConfig, fetch: Fetcher, keys: frozenset[str]) -> Harvested:
    """Write ``fetch(config)``'s tickets to their monthly shards; return tickets per month.

    A ticket ``keys`` hides is dropped before its schema check, so no message can name it (471).
    """
    try:
        scoped = state.wanted(config) is not None or state.read(config) is not None
    except state.StateError:
        scoped = True  # unreadable: this harvest replaces it
    fetched = fetch(config)
    tickets = [row for row in fetched if not hidden(row, keys)]
    problems = [
        f"ticket {row.get('id')!r}: {bad}" for row in tickets for bad in ticket_problems(row)
    ]
    twice = sorted(str(i) for i, n in Counter(row.get("id") for row in tickets).items() if n > 1)
    if twice:
        problems.append(f"duplicate ticket id(s): {twice}")
    if problems:
        raise HarvestError("; ".join(problems[:20]))
    months: dict[str, list[dict[str, Any]]] = {}
    for row in tickets:
        months.setdefault(month_of(row["created"]), []).append(row)
    directory = config.root / config.knowledge_dir / "tickets"
    replace_months(config.root, directory, months)
    if scoped:
        _keep_only(config, {row["id"] for row in tickets})
        state.write(config)  # last: until it is written, every reader asks for a new harvest
    counts = {month: len(rows) for month, rows in sorted(months.items())}
    return Harvested(counts, getattr(fetched, "notes", ()))
