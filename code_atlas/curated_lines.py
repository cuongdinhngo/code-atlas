"""The curated lines that stand on a piece of code: by file, method, database object or table (542).

They are matched by name against the lines as they are in the checkout, so no build is needed.
The wiki kit loads this on every command: nothing here may import the server.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from code_atlas import contract, curated, gitutil
from code_atlas.containment import read_bytes
from code_atlas.curated import DECISION, FILE, MEMBER, OBJECT, TEXT, Anchor, Line
from code_atlas.records import exclude_ids

# The wiki kit's config: here only for the file that names the hidden tickets.
CONFIG_FILE = "wiki.config.json"
HIDDEN_KEYS = "wiki/.hidden-keys"
UNREAD = "the hidden-keys file cannot be read, so no line is held back"
MORE = "code-atlas-wiki rules --on TARGET"
FIRST, IDS, _SAID = 3, 50, 240
STATES = (curated.CHANGED, curated.GONE, curated.NOT_FOUND, curated.NOT_COMPARED)
OBJECT_KINDS = (*contract.CALLABLE_KINDS, contract.VIEW_KIND)
TABLE_KINDS = ("Table", contract.VIEW_KIND)
_PARTS = re.compile(r"::|[.\\/]")


class HiddenKeysUnread(ValueError):
    """The config names a hidden-keys file that cannot be read."""


@dataclass(frozen=True)
class Site:
    """The code asked about. No ``name``: a whole file. No ``path``: an object or table by name.

    ``kind`` and ``language`` are the index's, empty when it was not asked.
    """

    path: str = ""
    name: str = ""
    kind: str = ""
    language: str = ""


def standing(lines: Iterable[Line], sites: Sequence[Site]) -> tuple[list[Line], list[Line]]:
    """The lines anchored to one of ``sites``, then those that only name its table."""
    on, naming = [], []
    for line in sorted(lines, key=lambda line: line.kind != DECISION):
        if any(_stands(found, site) for found, _ in line.anchors for site in sites):
            on.append(line)
        elif any(_names_table(line, site) for site in sites):
            naming.append(line)
    return on, naming


def around(lines: Iterable[Line], sites: Sequence[Site]) -> list[Line]:
    """The lines on the whole file, or on a text in it, that holds a member asked about."""
    files = {site.path for site in sites if site.path and site.name}
    return [
        line for line in lines
        if any(found.kind in (FILE, TEXT) and found.path in files for found, _ in line.anchors)
    ]  # fmt: skip


def _stands(found: Anchor, site: Site) -> bool:
    if found.kind == OBJECT:
        spoken = found.at.partition(":")[0]
        known = not site.path or site.kind in OBJECT_KINDS
        known = known and site.language in ("", spoken) and bool(found.name and site.name)
        return known and curated.same_name(found.name, site.name)
    if not site.path or found.path != site.path:
        return False
    if not site.name:
        return True
    if found.kind != MEMBER:
        return False
    mine, asked = parts_of(found.name), parts_of(site.name)
    if _ends_alike(mine, asked):
        return True
    # The methods of a class that was asked about.
    return site.kind not in contract.CALLABLE_KINDS and _ends_alike(mine[:-1], asked)


def parts_of(name: str) -> list[str]:
    """``Refund::limit`` as its parts, the last one the member."""
    return [part for part in _PARTS.split(name) if part]


def _ends_alike(one: list[str], other: list[str]) -> bool:
    size = min(len(one), len(other))
    return size > 0 and one[-size:] == other[-size:]


def _names_table(line: Line, site: Site) -> bool:
    if not site.name or (site.path and site.kind not in TABLE_KINDS):
        return False
    return any(curated.same_name(table, site.name) for table in line.texts("tables"))


# --------------------------------------------------------------------------- hidden tickets


def key_scan(keys: frozenset[str]) -> re.Pattern[str] | None:
    """An excluded key on token boundaries: ``FIELD-1``; ``#1``, ``/issues/1``; fragment ``1/2``."""
    parts = []
    for key in sorted(keys):
        k = re.escape(key)
        if key.isdigit():
            parts.append(rf"(?:#|/issues/|/pull/){k}(?!\w)|(?<![\w#/.-]){k}/[0-9]+(?!\w)")
        else:
            parts.append(rf"(?<![\w-]){k}(?!\w)")
    return re.compile("|".join(parts)) if parts else None


def hidden_scan(root: Path) -> re.Pattern[str] | None:
    """What finds a hidden ticket's key; ``None`` when nothing is hidden.

    The file is outside git, so a linked worktree reads the main checkout's.
    """
    if not (root / CONFIG_FILE).is_file():
        return None
    try:
        spec = json.loads(read_bytes(root, root / CONFIG_FILE).decode("utf-8-sig"))
        paths = spec.get("paths") if isinstance(spec, dict) else None
        name = paths.get("exclude_file", HIDDEN_KEYS) if isinstance(paths, dict) else HIDDEN_KEYS
        if (root / name).is_file():
            return key_scan(exclude_ids(read_bytes(root, root / name)))
        checkout = gitutil.checkout_identity(root)
        if checkout is None:
            raise HiddenKeysUnread(UNREAD)
        main = checkout[1].parent
        return key_scan(exclude_ids(read_bytes(main, main / name)))
    except (OSError, ValueError, TypeError, RecursionError) as error:
        raise HiddenKeysUnread(UNREAD) from error


def names_hidden(line: Line, scan: re.Pattern[str] | None) -> bool:
    # The values as well: an escape such as `\\u0053` in the raw line could spell the key.
    return scan is not None and any(
        scan.search(text) for text in (line.raw, *curated.values(line.row))
    )


def cut(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= _SAID else text[: _SAID - 1].rstrip() + "…"


def states(line: Line, now: Mapping[str, curated.Print]) -> dict[str, list[str]]:
    """The anchors of ``line`` by what became of their code; those that are unchanged stay out."""
    out: dict[str, list[str]] = {}
    for found, written in line.anchors:
        state = curated.compared(now[found.at], written)
        if state != curated.UNCHANGED:
            out.setdefault(state, []).append(found.at)
    return out


def by_state(lines: Sequence[Line], now: Mapping[str, curated.Print]) -> dict[str, list[str]]:
    """The ids of ``lines`` under each state one of their anchors is in, worst state first."""
    held = [(line.id, states(line, now)) for line in lines]
    named = {state: [id for id, found in held if state in found] for state in STATES}
    return {state: ids for state, ids in named.items() if ids}
