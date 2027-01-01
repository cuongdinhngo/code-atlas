"""Which checkout a path is in, read from git's own files: no process is started (549).

A hook asks this on every edit, where a git command costs more than all the rest.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

_MAX = 4096  # a pointer file holds one short line
_HEADS = "ref: refs/heads/"


@dataclass(frozen=True)
class Checkout:
    """``branch`` is empty when HEAD is detached; ``main`` is the checkout a linked one is of."""

    top: Path
    git_dir: Path
    main: Path
    branch: str


def checkout(start: Path) -> Checkout | None:
    """The checkout that holds ``start``, or None outside git or when its files cannot be read."""
    try:
        here = start.resolve()
        top = next((path for path in (here, *here.parents) if (path / ".git").exists()), None)
        if top is None:
            return None
        git_dir = _git_dir(top)
        common = git_dir
        if (git_dir / "commondir").is_file():
            common = (git_dir / _line(git_dir / "commondir")).resolve()
        head = _line(git_dir / "HEAD")
    except (OSError, ValueError):
        return None
    # A linked worktree of a bare repo has no main checkout: it keeps its own record.
    main = common.parent if common != git_dir and common.name == ".git" else top
    branch = head.removeprefix(_HEADS) if head.startswith(_HEADS) else ""
    return Checkout(top, git_dir, main, "" if branch == ".invalid" else branch)


def _git_dir(top: Path) -> Path:
    marker = top / ".git"
    if marker.is_dir():
        return marker
    said = _line(marker)
    if not said.startswith("gitdir:"):
        raise ValueError("not a git pointer file")
    return (top / said.removeprefix("gitdir:").strip()).resolve()


def _line(path: Path) -> str:
    with path.open("rb") as held:
        return held.read(_MAX).decode("utf-8", errors="surrogateescape").partition("\n")[0].strip()
