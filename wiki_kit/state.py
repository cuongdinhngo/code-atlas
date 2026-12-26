"""``harvest.json``: what the last harvest read, so no command reads its shards as more (512).

Written only when the config narrows or redacts a harvest; else no file exists, nothing changes. A
config edited since the harvest is refused until the next one: ``fit`` would otherwise print a
scope its numbers are not about. Rules: ``docs/wiki-standard/schemas.md`` (Harvest state).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from code_atlas.containment import UnsafeRead, make_private_dir, read_text, require_writable
from code_atlas.containment import safe_write as _safe_write
from wiki_kit.config import WikiConfig

STATE_FILE = "harvest.json"
SCHEMA_VERSION = 1
# Raised when the built-in patterns of ``redact`` change, so rows kept under older ones are redone.
RULES = 1
_REDACTION = ("redaction", "rules", "patterns")
AGAIN = "the config changed since the last harvest: run `code-atlas-wiki harvest` first"


class StateError(ValueError):
    """The shards on disk are not what the config now asks for, or the state cannot be read."""


def wanted(config: WikiConfig) -> dict[str, Any] | None:
    """The state a harvest of ``config`` leaves; None when it reads and keeps everything."""
    state: dict[str, Any] = {}
    if config.scope is not None:
        state["scope"] = config.scope.as_dict()
        if config.since:
            state["since"] = config.since
    if config.redaction_mode != "off":
        state["redaction"] = config.redaction_mode
    if config.redaction_mode == "redact":
        state["rules"] = RULES
        state["patterns"] = config.pattern_rows()
    return {"schema_version": SCHEMA_VERSION, **state} if state else None


def parse(text: str) -> dict[str, Any]:
    """The state in ``text``; anything but an object of a known version is refused."""
    try:
        state = json.loads(text)
    except json.JSONDecodeError:
        state = None
    if not isinstance(state, dict) or state.get("schema_version") != SCHEMA_VERSION:
        raise StateError(f"{STATE_FILE} is not a harvest state this kit reads")
    return state


def read(config: WikiConfig) -> dict[str, Any] | None:
    """The state on disk, or None when the last harvest read the whole project."""
    path = config.root / config.knowledge_dir / STATE_FILE
    if not path.exists():
        return None
    try:
        return parse(read_text(config.root, path))
    except (UnsafeRead, OSError, UnicodeDecodeError) as error:
        raise StateError(f"{STATE_FILE} cannot be read") from error


def write(config: WikiConfig) -> None:
    """Record ``config``'s state after its shards are in place; the whole project leaves no file."""
    path = config.root / config.knowledge_dir / STATE_FILE
    state = wanted(config)
    require_writable(config.root, path)
    if state is None:
        path.unlink(missing_ok=True)
        return
    make_private_dir(path.parent)
    text = json.dumps(state, indent=2, sort_keys=True) + "\n"
    _safe_write(path, text.encode("utf-8"), root=config.root)


def forget(config: WikiConfig) -> None:
    """Drop the state while a redacting harvest rewrites files: a cut run leaves none to trust."""
    path = config.root / config.knowledge_dir / STATE_FILE
    require_writable(config.root, path)
    path.unlink(missing_ok=True)


def same_redaction(found: Mapping[str, Any] | None, want: Mapping[str, Any] | None) -> bool:
    return all((found or {}).get(key) == (want or {}).get(key) for key in _REDACTION)


def require_current(config: WikiConfig, scope: bool) -> None:
    """Refuse shards harvested under other ``redaction`` rules, or with ``scope`` another scope.

    Every reader checks the rules: rows of other ones may hold the text this one must not show.
    """
    found, want = read(config) or {}, wanted(config) or {}
    if not same_redaction(found, want) or (scope and found != want):
        raise StateError(AGAIN)


def scope_text(state: Mapping[str, Any] | None) -> str:
    """``epics A, B; tickets C; since D`` for a report line."""
    if state is None or "scope" not in state:
        return "the whole project"
    scope = state["scope"]
    if not isinstance(scope, dict) or not all(isinstance(v, list) for v in scope.values()):
        raise StateError(f"{STATE_FILE} is not a harvest state this kit reads")
    parts = [f"{name} {', '.join(map(str, keys))}" for name, keys in sorted(scope.items())]
    if "since" in state:
        parts.append(f"since {state['since']}")
    return "; ".join(parts)
