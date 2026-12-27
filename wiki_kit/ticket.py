"""The ticket record every tracker adapter writes (``docs/wiki-standard/schemas.md``, Ticket).

``ticket_problems`` is the one check of that shape: harvest refuses to write a ticket that fails
it, and the shared schema test runs every adapter's output through it (468, 469).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from wiki_kit.shards import ShardError, month_of, natural_key

SCHEMA_VERSION = 1
SOURCES = ("github", "jira")
# Each list of objects names its keys; the order is the one a reader sorts by.
OBJECT_LISTS: dict[str, tuple[str, ...]] = {
    "comments": ("created", "body"),
    "changelog": ("at", "field", "from", "to"),
    "links": ("rel", "target"),
}
TIME_KEYS = frozenset({"created", "updated", "at"})
_NAMED = 20  # ticket ids an error lists per node type
_SHOWN_ID = re.compile(r"[A-Za-z0-9_-]{1,64}(/[0-9]{1,9})?")


def _is_str(value: object) -> bool:
    return isinstance(value, str)


def _is_text(value: object) -> bool:
    return isinstance(value, str) and value != ""


def _is_time(value: object) -> bool:
    try:
        month_of(value)  # type: ignore[arg-type]
    except (ShardError, TypeError):
        return False
    return True


# Every field of the Ticket table, required or not, with the check its value must pass.
REQUIRED: dict[str, Callable[[object], bool]] = {
    "schema_version": lambda v: v == SCHEMA_VERSION and not isinstance(v, bool),
    "id": lambda v: _is_text(v) and "#" not in v,  # type: ignore[operator]
    "source": lambda v: v in SOURCES,
    "url": _is_text,
    "type": _is_text,
    "title": _is_str,
    "body": _is_str,
    "state": _is_text,
    "created": _is_time,
    "updated": _is_time,
    "labels": lambda v: isinstance(v, list),
}
OPTIONAL = frozenset(OBJECT_LISTS) | {"named"}
FIELDS = frozenset(REQUIRED) | OPTIONAL


def _sorted_unique(items: list[Any], key: Callable[[Any], Any]) -> bool:
    keys = [key(item) for item in items]
    return all(a < b for a, b in zip(keys, keys[1:], strict=False))


def _list_problems(name: str, items: list[Any]) -> list[str]:
    if name == "labels":
        if not all(_is_text(item) for item in items):
            return ["labels: every label is a non-empty string"]
        return [] if _sorted_unique(items, str) else ["labels: not sorted, or holds a duplicate"]
    keys = OBJECT_LISTS[name]
    out = []
    for index, item in enumerate(items):
        if not isinstance(item, dict) or set(item) != set(keys):
            out.append(f"{name}[{index}]: must hold exactly {list(keys)}")
        elif not all(_is_str(item[k]) for k in keys):
            out.append(f"{name}[{index}]: every value is a string")
        elif bad := [k for k in keys if k in TIME_KEYS and not _is_time(item[k])]:
            out.append(f"{name}[{index}].{bad[0]}: not an ISO 8601 UTC time")
    if not out and not _sorted_unique(items, lambda item: tuple(item[k] for k in keys)):
        out.append(f"{name}: not sorted by {list(keys)}, or holds a duplicate")
    return out


def _named_problems(row: Mapping[str, Any]) -> list[str]:
    """A row with ``named`` is a code-only one (513): it holds no text next to it."""
    names = row["named"]
    if not isinstance(names, list) or not all(_is_text(name) for name in names):
        return ["named: must be a list of non-empty strings"]
    out = [] if _sorted_unique(names, str) else ["named: not sorted, or holds a duplicate"]
    held = [k for k in ("title", "body", "labels", "comments", "changelog") if row.get(k)]
    return out + [f"{key}: must be empty beside named" for key in held]


def shown_id(row: Mapping[str, Any]) -> str:
    """``row``'s id for a message, or ``?``: a broken row may hold anything there."""
    key = row.get("id")
    return key if isinstance(key, str) and _SHOWN_ID.fullmatch(key) else "?"


def ticket_problems(row: Mapping[str, Any]) -> list[str]:
    """Every way ``row`` breaks the Ticket schema, by field and reason, never by value (513)."""
    out = [f"unknown field {key}" for key in sorted(set(row) - FIELDS)]
    out += [f"missing {key}" for key in REQUIRED if key not in row]
    for key, ok in REQUIRED.items():
        if key in row and not ok(row[key]):
            out.append(f"{key}: invalid value")
    if "named" in row:
        out += _named_problems(row)
    for key in ("labels", *OBJECT_LISTS):
        value = row.get(key)
        if key in OPTIONAL and key in row and not isinstance(value, list):
            out.append(f"{key}: must be a list")
        elif isinstance(value, list):
            out += _list_problems(key, value)
    return out


class Fetched(list[dict[str, Any]]):
    """An adapter's tickets, with what the person must be told about what was not kept (512)."""

    def __init__(
        self,
        tickets: Iterable[dict[str, Any]] = (),
        notes: Iterable[str] = (),
        people: Mapping[str, Iterable[str]] | None = None,
    ) -> None:
        super().__init__(tickets)
        self.notes = tuple(notes)
        # Ticket id -> names in its mentions and comment authors: for ``redact``, never written.
        self.people = {key: frozenset(names) for key, names in (people or {}).items()}


class HarvestError(RuntimeError):
    """The tracker could not be read, or what it returned is not what the adapter expects."""


class UnreadNodes(HarvestError):
    """Tickets whose rich text holds node types the adapter does not read (519).

    ``nodes`` is ticket id -> node type -> count; ``readable`` holds the other tickets, for a
    harvest whose unread tickets are all hidden.
    """

    def __init__(
        self, nodes: Mapping[str, Mapping[str, int]], readable: Fetched | None = None
    ) -> None:
        self.nodes = nodes
        self.readable = Fetched() if readable is None else readable
        said = []
        for kind in sorted({kind for counts in nodes.values() for kind in counts}):
            ids = sorted((i for i in nodes if kind in nodes[i]), key=natural_key)
            named = ", ".join(ids[:_NAMED]) + (
                f" and {len(ids) - _NAMED} more" if len(ids) > _NAMED else ""
            )
            total = sum(nodes[i][kind] for i in ids)
            said.append(f"{kind} {total} in {len(ids)} ticket(s) ({named})")
        super().__init__("ADF: unknown node type(s), nothing was written: " + "; ".join(said))
