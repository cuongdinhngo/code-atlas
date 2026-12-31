"""The exclusion gate (471): ``paths.exclude_file`` names the tickets the wiki must never hold.

The file must exist, be untracked and be ignored by git, or no command runs: a missing file is
never read as "nothing hidden", and a committed one would publish the list it protects. It is
407's ``exclude`` format, read by 407's own parser. Rules: ``docs/wiki-standard/exclusion.md``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from code_atlas import gitutil
from code_atlas.containment import UnsafeRead, read_bytes
from code_atlas.curated import LINES_DIR
from code_atlas.records import exclude_ids
from wiki_kit.config import WikiConfig
from wiki_kit.shards import SUFFIX, ShardError, read_shard, write_shard

__all__ = ["ExclusionError", "hidden", "load", "private_bytes", "purge"]

# The fields of a row that name a ticket: a ticket's or anchor's ``id``, a fragment's ``ticket``.
_KEY_FIELDS = ("id", "ticket")


class ExclusionError(ValueError):
    """The hidden-keys file is missing, tracked, not ignored or unreadable, or a purge failed."""


def load(config: WikiConfig) -> frozenset[str]:
    """The hidden keys, read only from a present, untracked and gitignored file."""
    path = config.exclude_file
    missing = "no hidden-keys file. Create it (an empty file hides nothing) and gitignore it"
    keys = exclude_ids(private_bytes(config, path, missing))
    if config.scope is not None and config.scope.keys & keys:
        raise ExclusionError(f"tracker.scope names a ticket that {path} hides: take it out of one")
    return keys


def private_bytes(config: WikiConfig, path: str, missing: str) -> bytes:
    """The bytes of a file that must stay out of git: this gate's, and 514's terms file."""
    root = config.root
    full = root / path
    if not full.is_file():
        raise ExclusionError(f"{path}: {missing}")
    if full.is_symlink():  # git would judge the link, never the file it reads
        raise ExclusionError(f"{path} is a symbolic link: make it a plain, gitignored file")
    tracked = gitutil.tracked(root, (path,))
    ignored = gitutil.ignored(root, (path,)) if tracked == () else ()
    if tracked is None or ignored is None:
        raise ExclusionError(f"{path}: git cannot say whether it is tracked or ignored")
    if tracked:
        raise ExclusionError(f"{path} is tracked by git: `git rm --cached` it and gitignore it")
    if path not in ignored:
        raise ExclusionError(f"{path} is not gitignored: add it to .gitignore")
    try:
        return read_bytes(root, full)
    except (UnsafeRead, OSError) as error:
        raise ExclusionError(f"{path} cannot be read: {error}") from error


def _key(value: Any) -> str | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return value if isinstance(value, str) else None


def hidden(row: Mapping[str, Any], keys: frozenset[str]) -> bool:
    """Whether ``row`` is a hidden ticket's: its ``id`` or ``ticket``, or its part before ``/``."""
    for field in _KEY_FIELDS:
        key = _key(row.get(field))
        if key is not None and (key in keys or key.split("/", 1)[0] in keys):
            return True
    return False


def purge(config: WikiConfig, keys: frozenset[str]) -> None:
    """Rewrite every JSONL file under the knowledge dir that holds a hidden row, without it.

    A file with nothing hidden keeps its bytes. Nothing is printed or counted about what went.
    The curated lines (540) are people's own: ``rules`` holds a hidden one back.
    """
    root = config.root
    directory = root / config.knowledge_dir
    if not keys or not directory.is_dir():
        return
    curated = root / LINES_DIR
    for path in sorted(directory.rglob(f"*{SUFFIX}")):
        if not path.is_file() or path.is_relative_to(curated):
            continue
        try:
            rows = read_shard(root, path)
            kept = [row for row in rows if not hidden(row, keys)]
            if len(kept) != len(rows):
                write_shard(root, path, kept)
        except (ShardError, OSError) as error:
            where = path.relative_to(root).as_posix()
            raise ExclusionError(f"{where} cannot be purged: {error}") from error
