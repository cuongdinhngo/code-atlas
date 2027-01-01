"""Task 500 — a miss never reads as an absence when nothing says which checkout asked.

The server is rooted at the main checkout and the agent works in a linked worktree that holds the
name. A client without roots, or one whose roots name the launch directory, cannot say so.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from code_atlas import gitutil, ref_check
from code_atlas.config import load_config
from code_atlas.main import build_server
from code_atlas.ref_check import (
    CALLER_ROOT_ROUTE,
    CALLER_ROOT_ROUTE_FIELD,
    OTHER_CHECKOUTS_FIELD,
    REASON_AT_INDEX_FIELD,
)
from code_atlas.tools.nav_result import (
    REASON_CALLER_CHECKOUT_UNKNOWN,
    REASON_NO_SUCH_SYMBOL,
    REASON_OK,
    REASON_TOKEN_CANDIDATES,
)
from tests.test_per_call_caller_root import FRESH
from tests.test_worktree_overlay import _env, _git, _main_and_worktree, _write, needs_php

ONLY_THERE = "\\App\\Fresh::brandNew"
RUN = "\\App\\Service::run"
# Any, not object: a dict literal of str values is no dict[str, object].
Calls = list[tuple[str, dict[str, Any]]]
ADDED = (OTHER_CHECKOUTS_FIELD, CALLER_ROOT_ROUTE_FIELD)


def _ask(main: Path, roots: list[Path] | None, calls: Calls) -> Any:
    server = build_server(load_config(main, _env()))
    uris = None if roots is None else [path.as_uri() for path in roots]

    async def session() -> list[Any]:
        async with Client(server, roots=uris) as client:
            return [(await client.call_tool(n, a)).structured_content for n, a in calls]

    return asyncio.run(session())


def _with_fresh(tmp_path: Path) -> tuple[Path, Path]:
    main, worktree = _main_and_worktree(tmp_path)
    _write(worktree, "src/Fresh.php", FRESH)
    return main, worktree


@needs_php
def test_a_miss_without_roots_is_no_absence_and_its_route_answers(tmp_path: Path) -> None:
    """AC1 — the reason is not a confident miss, and following the route finds the name."""
    main, worktree = _with_fresh(tmp_path)
    names = ("find_callers", "find_references", "read_symbol")
    answers = _ask(main, None, [(name, {"qname": ONLY_THERE}) for name in names])
    for name, answer in zip(names, answers, strict=True):
        assert answer["reason"] == REASON_CALLER_CHECKOUT_UNKNOWN, name
        assert answer[REASON_AT_INDEX_FIELD] == REASON_NO_SUCH_SYMBOL, name
        assert answer[OTHER_CHECKOUTS_FIELD] == 1, name
        assert answer[CALLER_ROOT_ROUTE_FIELD] == CALLER_ROOT_ROUTE, name
    routed = {"qname": ONLY_THERE, "caller_root": str(worktree)}
    assert _ask(main, None, [("read_symbol", routed)])[0]["overlay"] == "worktree"


@needs_php
@pytest.mark.parametrize("says_roots", [False, True])
def test_a_miss_of_impact_for_a_named_worktree_is_no_absence(
    tmp_path: Path, says_roots: bool
) -> None:
    """552 — ``impact`` takes ``caller_root`` and never reads that worktree's graph."""
    main, _ = _main_and_worktree(tmp_path)
    same = tmp_path / "same"  # at the index's commit, or the answer says ref_mismatch instead
    _git(main, "worktree", "add", "-q", "--detach", str(same))
    _write(same, "src/Fresh.php", FRESH)
    there = {"caller_root": str(same)}
    miss, hit, at_main = _ask(
        main,
        [main] if says_roots else None,
        [
            ("impact", {"qnames": [ONLY_THERE], **there}),
            ("impact", {"qnames": [RUN], **there}),
            ("impact", {"qnames": [ONLY_THERE], "caller_root": str(main)}),
        ],
    )
    assert miss["reason"] == REASON_CALLER_CHECKOUT_UNKNOWN
    assert miss[REASON_AT_INDEX_FIELD] == at_main["reason"] == REASON_NO_SUCH_SYMBOL
    assert miss[CALLER_ROOT_ROUTE_FIELD] == CALLER_ROOT_ROUTE
    assert not set(ADDED) & (set(hit) | set(at_main))


@needs_php
def test_a_name_search_miss_keeps_its_candidates_and_names_the_route(tmp_path: Path) -> None:
    """``token_candidates`` claims no absence, so the reason stays; one subject routes the batch."""
    main, _ = _with_fresh(tmp_path)
    miss, hit, batch = _ask(
        main,
        None,
        [
            ("search_symbol", {"query": "brandNew"}),
            ("search_symbol", {"query": "run"}),
            ("search_symbol", {"queries": ["run", "brandNew"]}),
        ],
    )
    assert miss["reason"] == REASON_TOKEN_CANDIDATES
    assert batch["subjects"][1]["reason"] == REASON_TOKEN_CANDIDATES
    for answer in (miss, batch):
        assert answer[OTHER_CHECKOUTS_FIELD] == 1
        assert answer[CALLER_ROOT_ROUTE_FIELD] == CALLER_ROOT_ROUTE
    assert not set(ADDED) & set(hit)


@needs_php
def test_roots_naming_the_index_checkout_keep_the_reason_and_add_the_route(tmp_path: Path) -> None:
    """A subagent shares its parent's roots (408): the reason holds, the way out is named."""
    main, worktree = _with_fresh(tmp_path)
    miss, hit = _ask(
        main, [main], [("find_callers", {"qname": ONLY_THERE}), ("find_callers", {"qname": RUN})]
    )
    assert miss["reason"] == REASON_NO_SUCH_SYMBOL
    assert miss[CALLER_ROOT_ROUTE_FIELD] == CALLER_ROOT_ROUTE
    assert not set(ADDED) & set(hit)
    named = {"qname": "\\App\\Nowhere::at", "caller_root": str(worktree)}
    assert not set(ADDED) & set(_ask(main, [main], [("find_callers", named)])[0])


@needs_php
def test_a_single_checkout_and_every_hit_answer_as_before(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC2 — no linked worktree: the miss is untouched. A hit never asks git for the list."""
    main, worktree = _with_fresh(tmp_path)
    asked: list[Path] = []
    real = gitutil.linked_checkouts

    def counted(root: Path) -> int:
        asked.append(root)
        return real(root)

    monkeypatch.setattr(ref_check.gitutil, "linked_checkouts", counted)
    assert _ask(main, None, [("find_callers", {"qname": RUN})])[0]["reason"] == REASON_OK
    assert asked == []
    _git(main, "worktree", "remove", "--force", str(worktree))
    miss = _ask(main, None, [("find_callers", {"qname": ONLY_THERE})])[0]
    assert miss["reason"] == REASON_NO_SUCH_SYMBOL
    assert not {*ADDED, REASON_AT_INDEX_FIELD} & set(miss)


@needs_php
def test_over_stdio_a_client_without_roots_gets_the_weaker_reason(tmp_path: Path) -> None:
    """AC3 — the shipped transport, with a client that declares no roots capability."""
    main, _ = _with_fresh(tmp_path)
    env = {**os.environ, **_env(), "PYTHONPATH": str(Path(__file__).parents[1])}
    transport = StdioTransport(sys.executable, ["-m", "code_atlas.main"], env=env, cwd=str(main))

    async def session() -> Any:
        async with Client(transport) as client:
            return (await client.call_tool("find_callers", {"qname": ONLY_THERE})).content[0].text

    assert json.loads(asyncio.run(session()))["reason"] == REASON_CALLER_CHECKOUT_UNKNOWN


def test_a_removed_or_bare_entry_is_no_checkout(tmp_path: Path) -> None:
    """A deleted worktree directory stays listed as prunable until git prunes it."""
    main = tmp_path / "main"
    _write(main, "a.txt", "a")
    assert gitutil.linked_checkouts(main) == 0
    _git(main, "init", "-q")
    _git(main, "add", "-A")
    _git(main, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init")
    assert gitutil.linked_checkouts(main) == 1
    side = tmp_path / "side"
    _git(main, "worktree", "add", "-q", "-b", "side", str(side))
    assert gitutil.linked_checkouts(main) == 2
    side.rename(tmp_path / "gone")
    assert gitutil.linked_checkouts(main) == 1
    bare = tmp_path / "bare.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(main), str(bare)], check=True)
    assert gitutil.linked_checkouts(bare) == 0
