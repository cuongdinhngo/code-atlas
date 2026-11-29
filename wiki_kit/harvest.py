"""``code-atlas-wiki harvest``: read every ticket from the tracker into ``tickets/`` shards (468).

Each run is the whole truth: every ticket is checked against the schema before anything is
written, each month's shard is rewritten whole, and a shard no ticket falls in is removed.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from typing import Any

from wiki_kit import github
from wiki_kit.config import WikiConfig
from wiki_kit.shards import SUFFIX, month_of, write_shard
from wiki_kit.ticket import HarvestError, ticket_problems

Fetcher = Callable[[WikiConfig], list[dict[str, Any]]]

# One read-only adapter per `tracker.kind`; jira arrives with 469.
FETCHERS: dict[str, Fetcher] = {"github": github.fetch_tickets}
PENDING: dict[str, int] = {"jira": 469}
_MONTH_SHARD = re.compile(r"^[0-9]{4}-[0-9]{2}$")


def harvest(config: WikiConfig, fetch: Fetcher) -> dict[str, int]:
    """Write ``fetch(config)``'s tickets to their monthly shards; return tickets per month."""
    tickets = fetch(config)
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
    found = sorted(directory.glob(f"*{SUFFIX}")) if directory.is_dir() else []
    stale = [path for path in found if _MONTH_SHARD.match(path.stem)]
    for month, rows in sorted(months.items()):
        write_shard(config.root, directory / f"{month}{SUFFIX}", rows)
    for path in stale:
        if path.stem not in months:
            write_shard(config.root, path, [])
    return {month: len(rows) for month, rows in sorted(months.items())}
