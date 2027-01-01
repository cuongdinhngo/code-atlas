"""The local adoption meter (487): which tool was called, in which session and phase.

One row per served call, in ``adoption.db`` beside the index, written through the store. A row
holds shapes only — never an argument, an answer or a raw session id — and leaves this machine
never. No payload carries a meter value, so answers are identical with the meter on or off (R4.2).
"""

from __future__ import annotations

import functools
import hashlib
import os
import secrets
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from code_atlas.config import Config
from code_atlas.store import adoption_db_path, list_adoption_rows, record_adoption

MCP = "mcp"
SHELL = "shell"
SESSION_START = "session-start"
# Mango's phases: the one closed set a caller's CA_PHASE is checked against; else `other`.
PHASES = frozenset({"refine", "analysis", "design", "execute", "review", "finalise", "quick"})
OTHER_PHASE = "other"
SESSION_ENV = ("CA_SESSION", "CLAUDE_CODE_SESSION_ID")
PHASE_ENV = "CA_PHASE"
SHARE_TOOLS = frozenset({"impact", "find_callers"})
_ID_CHARS = 16
# A stdio server serves one client session: one id per process when the host passes none.
_PROCESS_SESSION = secrets.token_hex(8)


def _hashed(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:_ID_CHARS]


def session_id(env: Mapping[str, str], channel: str) -> str | None:
    """The hashed session id, or the process's own for MCP; ``None`` for a bare shell call."""
    for name in SESSION_ENV:
        raw = env.get(name, "").strip()
        if raw:
            return _hashed(raw)
    return _hashed(_PROCESS_SESSION) if channel == MCP else None


def session_ids(env: Mapping[str, str]) -> list[str]:
    """Every session id ``env`` holds, hashed, the host's own first (549)."""
    raws = [env.get(name, "").strip() for name in reversed(SESSION_ENV)]
    return list(dict.fromkeys(_hashed(raw) for raw in raws if raw))


def phase(env: Mapping[str, str]) -> str | None:
    """The caller's mango phase when it is one of them, ``other`` when it is not, else ``None``."""
    raw = env.get(PHASE_ENV, "").strip().lower()
    if not raw:
        return None
    return raw if raw in PHASES else OTHER_PHASE


def record(config: Config, channel: str, tool: str) -> None:
    """Add one row; a no-op with the meter off or no index file, and it never raises."""
    try:
        if not config.adoption_meter or not config.db_path.is_file():
            return
        day = datetime.now(UTC).date().isoformat()
        record_adoption(
            adoption_db_path(config.db_path),
            day,
            session_id(os.environ, channel),
            channel,
            phase(os.environ),
            tool,
        )
    except Exception:  # noqa: BLE001 — the meter must never spoil an answer
        return


def start_session(config: Config) -> None:
    """The session-start row (not a call): the share counts a session that asked nothing."""
    record(config, MCP, SESSION_START)


def wrap(
    tool_name: str, config: Config, channel: str, tool: Callable[..., dict[str, object]]
) -> Callable[..., dict[str, object]]:
    """Record one row per served call, a raised call included."""

    @functools.wraps(tool)
    def wrapped(*args: Any, **kwargs: Any) -> dict[str, object]:
        try:
            return tool(*args, **kwargs)
        finally:
            record(config, channel, tool_name)

    return wrapped


def report(path: Path) -> dict[str, object]:
    """Use per tool and session, and the share of sessions that reached impact/find_callers."""
    by_tool: dict[str, dict[str, Any]] = {}
    by_session: dict[str, dict[str, Any]] = {}
    started: set[str] = set()
    reached: set[str] = set()
    records = 0
    unsessioned = 0
    for _day, session, _seq, channel, row_phase, tool in list_adoption_rows(path):
        if tool == SESSION_START:
            if session is not None:
                started.add(session)
            continue
        records += 1
        entry = by_tool.setdefault(tool, {"total": 0, "by_channel": {}, "by_phase": {}})
        entry["total"] += 1
        entry["by_channel"][channel] = entry["by_channel"].get(channel, 0) + 1
        label = row_phase or "none"
        entry["by_phase"][label] = entry["by_phase"].get(label, 0) + 1
        if session is None:
            unsessioned += 1
            continue
        mine = by_session.setdefault(session, {"calls": 0, "tools": {}})
        mine["calls"] += 1
        mine["tools"][tool] = mine["tools"].get(tool, 0) + 1
        if tool in SHARE_TOOLS:
            reached.add(session)
    hit = len(reached & started)
    return {
        "records": records,
        "by_tool": by_tool,
        "by_session": by_session,
        "sessions": {
            "started": len(started),
            "with_impact_or_find_callers": hit,
            "share": round(hit / len(started), 4) if started else None,
        },
        "shell_calls_without_session": unsessioned,
    }
