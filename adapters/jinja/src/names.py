"""Which file a template name means (Jinja loaders, designer docs).

A name is relative to the loader's search path, which the template does not hold. Each
``source_roots`` entry is a declared search path: the first ``<root>/<name>`` that is a file wins
and is repo-relative. Any other name is a ``/<name>`` tail the core links when exactly one indexed
file ends with it.
"""

from __future__ import annotations

import posixpath
from pathlib import Path

HEURISTIC = "HEURISTIC"


def _pieces(name: str) -> list[str] | None:
    """The loader's split of a name (``.`` and empty parts dropped); None when it escapes."""
    parts = [piece for piece in name.replace("\\", "/").split("/") if piece not in ("", ".")]
    return None if ".." in parts else parts


def _escapes(path: str) -> bool:
    return path == ".." or path.startswith("../") or Path(path).is_absolute()


def _is_file(candidate: str) -> bool:
    try:
        return Path(candidate).is_file()
    except OSError:
        return False


def resolve(name: str, roots: tuple[str, ...]) -> tuple[str, str | None]:
    """``(target_raw, confidence_tier)`` for a literal template name."""
    parts = _pieces(name)
    if parts:
        for root in roots:
            base = root.strip().strip("/")
            joined = posixpath.normpath(posixpath.join(base, *parts)) if base else "/".join(parts)
            if not _escapes(joined) and _is_file(joined):
                return joined, None
    tail = "/".join(parts) if parts else name.strip("/")
    return f"/{tail}", HEURISTIC
