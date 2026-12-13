"""Task 162 — a build swap is visible on every mechanism answer, not only get_index_status.

125 stamped ``server_version`` / ``server_build`` on ``get_index_status``; 162 carries the same two
fields (one source, ``build_info.server_provenance``) on the default payload of the read / nav /
mechanism tools, drawn from the lru-cached identity so the hot path spawns no git.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from fastmcp import Client

from code_atlas.build_info import server_identity, server_provenance
from code_atlas.config import load_config
from code_atlas.main import TOOL_NAMES, build_server
from code_atlas.tools import find_references, freshness, reach_shared, read_symbol, search_symbol
from code_atlas.tools import nav_result as nr
from tests.test_claim_signing import CALLER, OWNER, SOURCE, SUBJECT, configured, indexed_repo

# 170 added the third: `server_stale_process` is the divergence VERDICT and rides unconditionally,
# so silence can no longer be read as a clean answer. `server_repo_head` stays conditional context.
_KEYS = frozenset({"server_version", "server_build", "server_stale_process"})


def _prov() -> dict[str, object]:
    ident = server_identity()
    return {
        "server_version": ident["version"],
        "server_build": ident["build"],
        "server_stale_process": bool(ident.get("stale_process")),
    }


def test_server_provenance_is_the_get_index_status_spelling() -> None:
    """AC3: one source of truth — the helper spells the two fields get_index_status uses."""
    assert set(server_provenance()) == _KEYS
    assert server_provenance() == _prov()


def test_nav_builders_carry_server_provenance() -> None:
    """AC1: every call-level nav/list/empty/batch payload names the build."""
    built = [
        nr.nav_result("Foo", [], detail_level="standard", index_root="/r", truncated=False),
        nr.empty_nav("Foo", detail_level="standard", index_root="/r"),
        nr.list_result(
            [], detail_level="standard", index_root="/r", truncated=False,
            reason=nr.REASON_NO_MATCHES, total_count=0,
        ),
        nr.batch_result([], index_root="/r"),
        nr.batch_not_indexed("/r"),
    ]
    for payload in built:
        assert _KEYS <= set(payload)
        assert {k: payload[k] for k in _KEYS} == _prov()


def test_read_symbol_builders_carry_server_provenance() -> None:
    """AC1: read_symbol — found and empty shapes both name the build."""
    empty = read_symbol._empty("Foo", detail_level="standard", db_path="", index_root="/r")
    result = read_symbol._result(
        "Foo", "src", detail_level="standard", db_path="", index_root="/r", found=True,
    )
    for payload in (empty, result):
        assert {k: payload[k] for k in _KEYS} == _prov()


def test_subject_answer_does_not_repeat_the_build_per_subject() -> None:
    """AC4 / 061: the build is a call-level fact — it rides the batch envelope, not each subject."""
    answer = nr.subject_answer(
        "Foo", [], truncated=False, reason=nr.REASON_NO_MATCHES, total_count=0,
    )
    assert not (_KEYS & set(answer))


def test_two_builds_are_distinguishable_from_a_nav_payload() -> None:
    """AC1: two builds of the same version differ from any such payload alone."""
    with patch.object(nr, "maybe_server_provenance", return_value={
        "server_version": "0.1.0", "server_build": "aaaaaaa", "server_stale_process": False,
    }):
        first = nr.nav_result("Foo", [], detail_level="standard", index_root="/r", truncated=False)
    with patch.object(nr, "maybe_server_provenance", return_value={
        "server_version": "0.1.0", "server_build": "bbbbbbb", "server_stale_process": False,
    }):
        second = nr.nav_result("Foo", [], detail_level="standard", index_root="/r", truncated=False)
    assert first["server_build"] != second["server_build"]
    assert first["server_version"] == second["server_version"] == "0.1.0"


def test_minimal_nav_omits_server_provenance() -> None:
    """223: minimal nav leaves identity to get_index_status."""
    payload = nr.nav_result("Foo", [], detail_level="minimal", index_root="/r", truncated=False)
    assert not (_KEYS & set(payload))


def test_build_stamp_needs_no_git_on_the_hot_path(tmp_path: Path) -> None:
    """AC1/AC2: the build stamp is drawn from the lru-cached identity, not a git read.

    ``compute_staleness`` is the git HEAD read + dirty scan. find_references reads it on every
    call since 388 (as impact has since 161), so it is stubbed to a canned verdict here: the
    stamp must still be the identity's, never a value that read produced.
    """
    db_path = indexed_repo(tmp_path)
    config = configured(tmp_path, db_path)
    canned = {"last_commit": None, "head_commit": None, "head_ref": None, "staleness": "unknown"}
    with patch.object(freshness, "compute_staleness", return_value=canned) as read:
        payload = find_references.create(config)(SUBJECT, sign=False)
    assert read.called
    ident = server_identity()
    assert payload["server_build"] == ident["build"]
    assert payload["server_version"] == ident["version"]


def test_search_symbol_names_the_build(tmp_path: Path) -> None:
    """AC1: a search answer carries the build (integration — needs the PHP adapter index)."""
    db_path = indexed_repo(tmp_path)
    config = configured(tmp_path, db_path)
    payload = search_symbol.create(config)(query=SUBJECT.split("\\")[-1])
    ident = server_identity()
    assert payload["server_build"] == ident["build"]
    assert payload["server_version"] == ident["version"]


def test_reach_shared_no_roots_answer_names_the_build(tmp_path: Path) -> None:
    """AC1: the reachable_from / find_orphans 'no roots configured' answer is attributable too."""
    config = load_config(tmp_path, {})
    payload = reach_shared.no_roots("standard", config)
    assert {k: payload[k] for k in _KEYS} == _prov()


def test_server_provenance_byte_cost_is_small_and_measured() -> None:
    """AC4 / 061: the stamp adds only the three short fields — measured, and bounded by a test.

    Measured delta on a payload's JSON: **91 bytes** on a clean 7-char build (~98 with ``+dirty``).
    164's two fields were ~53; 170 added the unconditional `server_stale_process` verdict for
    **+38** — the price of telling "checked and matching" apart from "never checked"
    (round 11 §12.c). The stamp never scales with the answer, so it is negligible on any non-empty
    result; the pinned ceiling is what stops it growing again without a decision.
    """
    with_fields = nr.nav_result(
        "Foo", [], detail_level="standard", index_root="/r", truncated=False
    )
    without = {k: v for k, v in with_fields.items() if k not in _KEYS}
    delta = len(json.dumps(with_fields)) - len(json.dumps(without))
    assert 0 < delta <= 100, (
        f"server stamp added {delta} bytes; expected the three short fields only (170)"
    )


# 489: one argument set per served tool that reaches an answer on `indexed_repo`, not a refusal.
# The sweep is parametrized over TOOL_NAMES, so a new tool with no entry here fails loud (R6.7).
ARGUMENTS: dict[str, dict[str, Any]] = {
    "search_symbol": {"query": "save"},
    "file_outline": {"path": SOURCE},
    "read_symbol": {"qname": SUBJECT},
    "find_callers": {"qname": SUBJECT},
    "find_references": {"qname": SUBJECT},
    "find_implementations": {"qname": OWNER},
    "find_view_data": {"qname": SUBJECT},
    "include_graph": {"path": SOURCE},
    "impact": {"qnames": [SUBJECT]},
    "impact_modules": {"qnames": [SUBJECT]},
    "subtree_dependencies": {"subtree": "src"},
    "explain_path": {"from_qname": CALLER, "to_qname": SUBJECT},
    "check_column_defaults": {"table": "dbo.Orders"},
    "diff_architecture": {"before": "before.json", "after": "after.json"},
    "class_diagram": {"qname": OWNER},
    "trace_capability": {"qname": SUBJECT},
}
# Only tools with no required argument may be missing from ARGUMENTS; they are called with none.
NO_ARGUMENTS = frozenset(
    {
        "get_index_status", "build_or_update_index", "reachable_from", "find_orphans", "compute",
        "verify_refs", "architecture_overview", "guided_tour", "generate_onboarding",
        "check_architecture_rules",
    }
)  # fmt: skip


def _served(tmp_path: Path, name: str, level: str) -> dict[str, Any]:
    """One tool's answer exactly as a client receives it, through the registered server."""
    root = tmp_path / "repo"
    config = configured(root, indexed_repo(root))
    arguments = {**ARGUMENTS.get(name, {}), "detail_level": level}

    async def go() -> dict[str, Any]:
        async with Client(build_server(config)) as client:
            result = await client.call_tool(name, arguments, raise_on_error=False)
            assert result.structured_content is not None, (name, result.content)
            return dict(result.structured_content)

    return asyncio.run(go())


def test_every_served_tool_has_an_argument_set() -> None:
    """R6.7: the sweep's table covers TOOL_NAMES exactly — tool 27 cannot slip past it."""
    assert set(ARGUMENTS) | NO_ARGUMENTS == set(TOOL_NAMES)
    assert not set(ARGUMENTS) & NO_ARGUMENTS


@pytest.mark.parametrize("name", TOOL_NAMES)
def test_every_served_tool_names_its_build(tmp_path: Path, name: str) -> None:
    """489: a standard answer of every served tool carries the build that answered it."""
    answer = _served(tmp_path, name, "standard")
    assert {k: answer.get(k) for k in _KEYS} == _prov(), name


@pytest.mark.parametrize("name", [n for n in TOOL_NAMES if n != "get_index_status"])
def test_a_minimal_answer_names_no_build(tmp_path: Path, name: str) -> None:
    """223: minimal stays lean — only get_index_status, the identity's home, names the build."""
    answer = _served(tmp_path, name, "minimal")
    assert not (_KEYS & set(answer)), name
