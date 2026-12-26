"""Monthly JSONL shards: ``tickets/``, ``anchors/`` and ``fragments/`` split by created month.

One canonical byte form, so rewriting unchanged content gives the same bytes (R4.2): one JSON
object per line, keys sorted, compact separators, UTF-8 unescaped, ``\\n`` after every line, lines
in natural ``id`` order (``#9`` before ``#10``). An empty shard is no file. Layout: wiki-standard.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from code_atlas.containment import make_private_dir, read_bytes, require_writable, safe_write

SUFFIX = ".jsonl"
_CREATED = re.compile(r"^(\d{4}-\d{2})-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_DIGITS = re.compile(r"(\d+)")
_MONTH_SHARD = re.compile(r"^[0-9]{4}-[0-9]{2}$")


class ShardError(ValueError):
    """A shard, or a record bound for one, breaks the canonical form."""


def month_of(created: str) -> str:
    """``YYYY-MM`` of an ISO 8601 UTC time (``2026-03-04T05:06:07Z``); anything else is refused."""
    match = _CREATED.match(created)
    try:
        datetime.strptime(created, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        match = None
    if match is None:
        raise ShardError("created is not an ISO 8601 UTC time like 2026-03-04T05:06:07Z")
    return match.group(1)


def shard_path(directory: Path, created: str) -> Path:
    """The shard of a ticket created at ``created``; it never moves when the ticket changes."""
    return directory / f"{month_of(created)}{SUFFIX}"


def natural_key(identifier: str) -> tuple[tuple[tuple[int, int | str], ...], str]:
    """The sort key that puts ``#9`` before ``#10``: digit runs compare as numbers."""
    parts = tuple(
        (0, int(part)) if part.isdigit() else (1, part)
        for part in _DIGITS.split(identifier)
        if part
    )
    return parts, identifier


def encode(records: Iterable[Mapping[str, Any]]) -> bytes:
    """The canonical bytes for ``records``; a duplicate or non-string ``id`` is refused."""
    rows = list(records)
    if not all(isinstance(row.get("id"), str) and row["id"] for row in rows):
        raise ShardError("every record needs a non-empty string id")
    ids: list[str] = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ShardError(f"duplicate id(s): {sorted({i for i in ids if ids.count(i) > 1})}")
    rows.sort(key=lambda row: natural_key(row["id"]))
    lines = (
        json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        for row in rows
    )
    return "".join(f"{line}\n" for line in lines).encode("utf-8")


def _refuse_constant(name: str) -> Any:
    raise ShardError(f"{name} is not JSON")


def _finite(text: str) -> float:
    value = float(text)
    if value in (float("inf"), float("-inf")):
        raise ShardError("a number is out of float range")
    return value


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in pairs]
    if len(set(keys)) != len(keys):
        raise ShardError("duplicate key in a line")
    return dict(pairs)


def decode(data: bytes) -> list[dict[str, Any]]:
    """Records from shard bytes; a line that is not one JSON object with a string id is refused."""
    text = data.decode("utf-8")
    if text and not text.endswith("\n"):
        raise ShardError("a shard ends with a newline")
    # Split on \n only: str.splitlines() would also cut at U+2028 inside a string value.
    rows = []
    for number, line in enumerate(text.split("\n")[:-1] if text else [], start=1):
        try:
            row = json.loads(
                line,
                object_pairs_hook=_unique,
                parse_constant=_refuse_constant,
                parse_float=_finite,
            )
        except json.JSONDecodeError as error:
            raise ShardError(f"line {number}: {error}") from error
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ShardError(f"line {number}: not a JSON object with a string id")
        rows.append(row)
    return rows


def read_shard(root: Path, path: Path) -> list[dict[str, Any]]:
    """The records in ``path``, read without following a link out of ``root``; none if absent."""
    if not path.exists():
        return []
    try:
        return decode(read_bytes(root, path))
    except ShardError as error:
        raise ShardError(f"{path}: {error}") from error


def write_shard(root: Path, path: Path, records: Iterable[Mapping[str, Any]]) -> None:
    """Replace ``path`` with ``records`` in canonical form; no records removes the shard."""
    data = encode(records)
    require_writable(root, path)
    if not data:
        path.unlink(missing_ok=True)
        return
    make_private_dir(path.parent)
    safe_write(path, data, root=root)


def rewrite(
    root: Path, paths: Iterable[Path], change: Callable[[dict[str, Any]], dict[str, Any] | None]
) -> None:
    """Replace each row by ``change(row)``, None dropping it; an unchanged shard is not written."""
    for path in sorted(paths):
        rows = read_shard(root, path)
        kept = [new for row in rows if (new := change(row)) is not None]
        if kept != rows:
            write_shard(root, path, kept)


def replace_months(
    root: Path, directory: Path, months: Mapping[str, Iterable[Mapping[str, Any]]]
) -> None:
    """Rewrite each month's shard whole and remove every month shard no record falls in."""
    found = sorted(directory.glob(f"*{SUFFIX}")) if directory.is_dir() else []
    stale = [path for path in found if _MONTH_SHARD.match(path.stem)]
    for month, rows in sorted(months.items()):
        write_shard(root, directory / f"{month}{SUFFIX}", rows)
    for path in stale:
        if path.stem not in months:
            write_shard(root, path, [])
