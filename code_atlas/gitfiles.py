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


def may_track(git_dir: Path, folder: str) -> bool:
    """Can git's index hold a file under ``folder``? False is certain; True asks for a look by git.

    The index writes paths as they are, but its version 4 and a split index leave parts of them out.
    """
    try:
        held = (git_dir / "index").read_bytes()
        split = any(git_dir.glob("sharedindex.*"))
    except FileNotFoundError:
        return False
    except OSError:
        return True
    plain = held[:4] == b"DIRC" and held[4:8] in (b"\0\0\0\2", b"\0\0\0\3")
    return split or not plain or f"{folder}/".lower().encode() in held.lower()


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
