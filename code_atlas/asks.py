"""The record of what the curated wiki was asked and what it showed (549), and the switch.

One store for all checkouts of a repo on this machine, beside the main checkout's index. Rows are
only added. It says what was shown, never whether that was used: only people can judge that.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from code_atlas import adoption, gitfiles, gitutil
from code_atlas.containment import read_bytes, require_writable, safe_append, safe_write
from code_atlas.store import ASKS_DB_NAME, AskRecordError, add_ask_row, list_ask_rows

ASK, OPENED = "ask", "opened"
# What the hooks add (550): a stop, a reminder, a change nobody asked about, a check that could not
# be made, an ask of a shared branch that one work took over, a file named as having lines.
STOPPED, REMINDED, NOT_ASKED = "stopped", "reminded", "stopped, not asked"
COULD_NOT, TAKEN, TOLD = "could not ask", "taken", "told"
_CLAIMS = (ASK, OPENED, TAKEN)
SETTINGS_KEY = "ask"
DETACHED = "detached"
SHARED = ("main", "master")
# The switch in setup.json: lines stand beside each answer, or only `ask` shows them.
LINES_KEY = "curated_lines"
GUARD_KEY = "ask_guard"
OFF, NUDGE, REFUSE = GUARD_MODES = ("off", "nudge", "refuse")
BESIDE, ONLY_ASK = "beside", "ask"
_FOLDER = ".code-atlas"
_IGNORE_RECORD = f"/{ASKS_DB_NAME}*\n"
_WAITS_S = (0.02, 0.05, 0.1, 0.2, 0.4)
_HURRY_S = 0.15  # a hook stands before the work: it gives up early and lets the work go on
_MOST_NUMBERS = 2  # more `#` in one pattern could take very long to match
_MOST_PATTERN = 100


@dataclass(frozen=True)
class Entry:
    """One row: an ``ask``, or a later event about the same work."""

    id: str
    kind: str
    at: str
    branch: str
    body: Mapping[str, Any]

    @property
    def sessions(self) -> set[str]:
        held = self.body.get("sessions")
        return {str(one) for one in held} if isinstance(held, list) else set()


@dataclass(frozen=True)
class Settings:
    """The ``ask`` part of ``domains.json``. A value of another shape counts as not set."""

    on: bool = False
    folders: Mapping[str, str] = field(default_factory=dict)
    shared: tuple[str, ...] = SHARED
    ticket: str = ""
    skip: tuple[str, ...] = ()

    def is_shared(self, branch: str) -> bool:
        """A branch several pieces of work go through; a detached HEAD is treated the same."""
        return not branch or any(fnmatchcase(branch, pattern) for pattern in self.shared)

    def skips(self, branch: str) -> bool:
        """A branch on which nobody has to ask."""
        return bool(branch) and any(fnmatchcase(branch, pattern) for pattern in self.skip)

    def holds(self, path: str) -> bool:
        """Is ``path`` application code? Without folders that is all but the wiki itself."""
        if not self.folders:
            return not path.startswith("wiki/")
        return any(path.startswith(folder) for folder in self.folders)


def settings(spec: Mapping[str, Any]) -> Settings:
    """What ``domains.json`` says about asking."""
    held = spec.get(SETTINGS_KEY)
    if not isinstance(held, dict):
        return Settings()
    folders = held.get("folders")
    named = {
        name.replace("\\", "/").removeprefix("./").rstrip("/") + "/": said
        for name, said in (folders.items() if isinstance(folders, dict) else ())
        if name.strip("./\\") and isinstance(said, str)
    }
    ticket = held.get("ticket")
    return Settings(
        on=True,
        folders=named,
        shared=_patterns(held.get("shared_branches"), SHARED),
        ticket=ticket if isinstance(ticket, str) else "",
        skip=_patterns(held.get("skip_branches"), ()),
    )


def _patterns(held: object, default: tuple[str, ...]) -> tuple[str, ...]:
    if not isinstance(held, list) or not all(isinstance(one, str) for one in held):
        return default
    return tuple(held)


def ticket_of(branch: str, pattern: str) -> str:
    """The ticket key in a branch name. ``pattern`` is plain text in which ``#`` is a number."""
    parts = re.split("#+", pattern.strip())
    if not 2 <= len(parts) <= _MOST_NUMBERS + 1 or len(pattern) > _MOST_PATTERN:
        return ""
    text = "[0-9]+".join(map(re.escape, parts))
    found = re.search(rf"(?<![A-Za-z0-9]){text}(?![0-9])", branch, re.I)
    return found.group() if found else ""


def record_path(main: Path) -> Path:
    return main / _FOLDER / ASKS_DB_NAME


def entries(main: Path, *, hurry: bool = False, wait_s: float | None = None) -> list[Entry]:
    """Every row, oldest first; :class:`AskRecordError` when the record cannot be read.

    ``wait_s``: how long to wait for a program that holds the record; None is the store's own.
    """
    out = []
    wait = _limit(hurry, wait_s)
    for id, kind, at, branch, body in list_ask_rows(record_path(main), **wait):
        try:
            held = json.loads(body)
        except (ValueError, RecursionError):
            continue
        if isinstance(held, dict):
            out.append(Entry(id, kind, at, branch, held))
    return out


def new(kind: str, branch: str, body: Mapping[str, Any]) -> Entry:
    at = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return Entry(secrets.token_hex(4), kind, at, branch or DETACHED, body)


def _limit(hurry: bool, wait_s: float | None) -> dict[str, float]:
    wait_s = _HURRY_S if hurry else wait_s
    return {} if wait_s is None else {"wait_s": wait_s}


def add(main: Path, entry: Entry, *, hurry: bool = False, wait_s: float | None = None) -> None:
    """Write one row; :class:`AskRecordError` or ``ValueError`` when it cannot be written."""
    body = storable(json.dumps(entry.body, ensure_ascii=False))
    row = (entry.id, entry.kind, entry.at, storable(entry.branch), body)
    limit = _limit(hurry, wait_s)
    for wait in (*(_WAITS_S[:2] if hurry else _WAITS_S), None):
        try:
            path = require_writable(main, record_path(main))
            _never_committed(main)
            return add_ask_row(path, row, **limit)
        except (OSError, ValueError) as error:
            # On Windows two first asks refuse each other for a moment while both create files.
            # A database error has had its own wait, and a link stays a link.
            had_its_wait = isinstance(error, AskRecordError) and not isinstance(
                error.__cause__, OSError
            )
            if wait is None or had_its_wait or record_path(main).is_symlink():
                raise
            time.sleep(wait)


def storable(text: str) -> str:
    """A file name that is not UTF-8 would make the whole row unwritable: its odd bytes go."""
    return text.encode("utf-8", "replace").decode("utf-8")


def _never_committed(main: Path) -> None:
    """The record ignores itself, for a repo that does not ignore the folder (549)."""
    path = main / _FOLDER / ".gitignore"
    if path.is_symlink():
        return
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.exists():
        safe_write(path, f"{_IGNORE_RECORD}/.gitignore\n", root=main)
    elif not record_path(main).exists():
        if gitutil.ignored_name(main, f"{_FOLDER}/{ASKS_DB_NAME}") is False:
            safe_append(path, f"\n{_IGNORE_RECORD}", root=main)


def sessions(env: Mapping[str, str]) -> list[str]:
    """Each session id this process knows, hashed, the host's own first: a hook sees only that."""
    return adoption.session_ids(env)


def work(
    held: Sequence[Entry], branch: str, mine: Sequence[str], is_shared: Settings
) -> Iterator[Entry]:
    """The rows of one piece of work, oldest first.

    A work branch is one, in any session. Rows a session wrote on a shared branch belong to the
    first work branch it asks on after them, or that took them over; until then to the session.
    """
    here, asking = branch or DETACHED, set(mine)
    on_shared = is_shared.is_shared(branch)
    for n, entry in enumerate(held):
        shared = is_shared.is_shared("" if entry.branch == DETACHED else entry.branch)
        if entry.branch == here and not on_shared:
            yield entry
        elif shared and (entry.sessions & asking or not on_shared):
            owner = next(
                (
                    later.branch for later in held[n + 1 :]
                    if later.kind in _CLAIMS
                    and later.sessions & entry.sessions and later.branch != DETACHED
                    and not is_shared.is_shared(later.branch)
                ),
                "",
            )  # fmt: skip
            if on_shared and not owner and entry.branch == here:
                yield entry
            elif not on_shared and (owner == here or (not owner and entry.sessions & asking)):
                yield entry


def only_ask(root: Path) -> bool:
    """Is the switch on: do curated lines show only through ``ask``? Anything unclear is no."""
    own = _switch(root)
    if own is not None:
        return own
    found = gitfiles.checkout(root)
    return found is not None and found.main != root and bool(_switch(found.main))


def _switch(root: Path) -> bool | None:
    said = recorded_lines(root)
    return said == ONLY_ASK if said else None


def recorded_lines(root: Path) -> str:
    """Where setup recorded that lines are shown; empty when it recorded nothing."""
    return _recorded(root, LINES_KEY, (BESIDE, ONLY_ASK))


def recorded_guard(root: Path) -> str:
    """The mode of the ask hooks setup recorded in this checkout; empty when it recorded none."""
    return _recorded(root, GUARD_KEY, GUARD_MODES)


def _recorded(root: Path, key: str, known: tuple[str, ...]) -> str:
    path = root / _FOLDER / "setup.json"
    if not os.path.isfile(path):
        return ""
    try:
        record = json.loads(read_bytes(root, path))
    except (OSError, ValueError, RecursionError):
        return ""
    said = record.get(key) if isinstance(record, dict) else None
    return said if said in known else ""
