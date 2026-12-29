"""Git as the briefing reads it: through ``gitutil``, and a failure stops the caller."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from code_atlas import gitutil

GIT_TIMEOUT_S = 600.0
HEAD = "HEAD"


class BriefingError(RuntimeError):
    """An input is missing, empty or unreadable, so no page can be trusted."""


def answered[T](found: T | None, what: str) -> T:
    """What git gave, or the error that names what it could not do."""
    if found is None:
        raise BriefingError(f"git could not {what}")
    return found


def files_at(root: Path, dirs: Sequence[str], commit: str = "") -> dict[str, str]:
    """``{path: blob id}`` of a commit, or of the checkout's index."""
    where = f"at {commit}" if commit else "in this checkout"
    return answered(
        gitutil.entries_at(root, dirs, commit), f"list the files of {', '.join(dirs)} {where}"
    )


def blobs(root: Path, ids: Sequence[str]) -> dict[str, bytes]:
    """The content of each blob id."""
    found = gitutil.blob_contents(root, ids, timeout=GIT_TIMEOUT_S)
    return answered(found, f"read {len(ids)} files")
