"""``code-atlas-wiki records``: write ``records/tickets.jsonl`` for 407's ``records`` block (471).

One line per kept ticket of tier A, B or C, built from the ticket and its anchor line; tier D
writes none. Every line is checked against the Record table of ``docs/wiki-standard/schemas.md``
before the file is replaced, and anchors out of step with the tickets are refused.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from typing import Any

from wiki_kit.anchor import AnchorError, read_anchors, read_tickets
from wiki_kit.config import WikiConfig
from wiki_kit.shards import ShardError, write_shard
from wiki_kit.ticket import SCHEMA_VERSION, shown_id

__all__ = ["FIELDS", "TIERS", "RecordsError", "build", "record_problems", "records"]

FIELDS = frozenset({"schema_version", "id", "title", "url", "targets", "tier", "state"})
TIERS = ("A", "B", "C")
# The anchor lists a record's targets are read from, in the order the Record table gives them.
TARGET_LISTS = ("symbols", "files", "tables", "named")
RECORDS_FILE = ("records", "tickets.jsonl")


class RecordsError(ValueError):
    """The tickets or anchors cannot be read, disagree, or a record breaks its schema."""


def record_problems(row: Mapping[str, Any]) -> list[str]:
    """Every way ``row`` breaks the Record table of ``docs/wiki-standard/schemas.md``."""
    out = [f"unknown field {key}" for key in sorted(set(row) - FIELDS)]
    out += [f"missing {key}" for key in sorted(FIELDS - set(row))]
    if "schema_version" in row and (
        row["schema_version"] != SCHEMA_VERSION or isinstance(row["schema_version"], bool)
    ):
        out.append("schema_version: invalid value")
    for key in ("id", "url", "state"):
        if key in row and not (isinstance(row[key], str) and row[key]):
            out.append(f"{key}: must be a non-empty string")
    if "title" in row and not isinstance(row["title"], str):
        out.append("title: must be a string")
    if "tier" in row and row["tier"] not in TIERS:
        out.append("tier: invalid value")
    targets = row.get("targets")
    if "targets" in row:
        if not isinstance(targets, list) or not all(isinstance(t, str) and t for t in targets):
            out.append("targets: must be a list of non-empty strings")
        elif len(set(targets)) != len(targets):
            out.append("targets: holds a duplicate")
    return out


def build(ticket: Mapping[str, Any], line: Mapping[str, Any]) -> dict[str, Any] | None:
    """The record for one ticket and its anchor line; None for tier D."""
    if line["tier"] not in TIERS:
        return None
    targets = [t for key in TARGET_LISTS for t in line[key]]
    return {
        "schema_version": SCHEMA_VERSION,
        "id": ticket["id"],
        "title": ticket["id"] if "named" in ticket else ticket["title"],
        "url": ticket["url"],
        "targets": list(dict.fromkeys(targets)),
        "tier": line["tier"],
        "state": ticket["state"],
    }


def records(config: WikiConfig, keys: frozenset[str]) -> dict[str, int]:
    """Replace ``records/tickets.jsonl`` from the kept tickets and anchors; count per tier."""
    root = config.root
    try:
        tickets = read_tickets(config, keys)
        lines = {line["id"]: line for line in read_anchors(config, keys)}
    except AnchorError as error:
        raise RecordsError(str(error)) from error
    ids = {t["id"] for t in tickets}
    if ids != set(lines):
        raise RecordsError(
            f"{len(ids - set(lines))} ticket(s) without an anchor line and "
            f"{len(set(lines) - ids)} anchor line(s) without a ticket: run `code-atlas-wiki anchor`"
        )
    rows = [row for t in tickets if (row := build(t, lines[t["id"]])) is not None]
    problems = [f"record {shown_id(r)}: {bad}" for r in rows for bad in record_problems(r)]
    if problems:
        raise RecordsError("; ".join(problems[:20]))
    try:
        write_shard(root, root / config.knowledge_dir / RECORDS_FILE[0] / RECORDS_FILE[1], rows)
    except (ShardError, OSError) as error:
        raise RecordsError(f"records cannot be written: {error}") from error
    counts = Counter(dict.fromkeys(TIERS, 0))
    counts.update(row["tier"] for row in rows)
    return dict(counts)
