"""The middleware that asks an MCP client for its roots on every tool call (366).

Apart from ``ref_check``, which every query tool imports: only the server needs ``fastmcp`` (545).
"""

from __future__ import annotations

import weakref
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import url2pathname

import anyio
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from mcp.types import ClientCapabilities, RootsCapability

from code_atlas.ref_check import (
    CALLER_ROOTS,
    REF_CHECK_FAILED,
    REF_CHECK_NO_ROOTS,
    REF_CHECK_TIMED_OUT,
    REF_CHECK_UNDECLARED,
)

# A client that never answers roots/list must not hold a tool call hostage; once is enough.
ROOTS_TIMEOUT_S = 2.0


class CallerRoots(Middleware):
    """Expose the client's roots to each tool call.

    A session that timed out or failed is not asked again; one without ``roots`` is never asked.
    """

    def __init__(self) -> None:
        self._silent: weakref.WeakKeyDictionary[Any, str] = weakref.WeakKeyDictionary()

    async def on_call_tool(
        self, context: MiddlewareContext[Any], call_next: CallNext[Any, Any]
    ) -> Any:
        token = CALLER_ROOTS.set(await self._roots(context))
        try:
            return await call_next(context)
        finally:
            CALLER_ROOTS.reset(token)

    async def _roots(self, context: MiddlewareContext[Any]) -> tuple[Path, ...] | str | None:
        ctx = context.fastmcp_context
        if ctx is None:
            return None
        session = ctx.session
        if not session.check_client_capability(ClientCapabilities(roots=RootsCapability())):
            return REF_CHECK_UNDECLARED
        if session in self._silent:
            return self._silent[session]
        listed: list[Any] = []
        with anyio.move_on_after(ROOTS_TIMEOUT_S) as scope:
            try:
                listed = await ctx.list_roots()
            except Exception:  # noqa: BLE001 — e.g. method-not-found despite the declared capability
                self._silent[session] = REF_CHECK_FAILED
                return REF_CHECK_FAILED
        if scope.cancelled_caught:
            self._silent[session] = REF_CHECK_TIMED_OUT
            return REF_CHECK_TIMED_OUT
        paths = (_path(str(root.uri)) for root in listed)
        return tuple(path for path in paths if path is not None) or REF_CHECK_NO_ROOTS


def _path(uri: str) -> Path | None:
    """A ``file:`` URI as a local path — drive letters and UNC hosts included — else None."""
    parsed = urlparse(uri)
    if parsed.scheme != "file" or not parsed.path:
        return None
    local = url2pathname(parsed.path)
    if parsed.netloc and parsed.netloc != "localhost":
        local = f"//{parsed.netloc}{local}"
    return Path(local)
