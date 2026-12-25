"""Task 511: a call whose member too many subtypes declare is one unlinked claim, not a fan-out."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from code_atlas.resolver import _MAX_SUBTYPES, resolve_edges
from code_atlas.store import GraphStore
from code_atlas.tools import find_callers, find_references
from code_atlas.tools.nav_result import REASON_NO_MATCHES, REASON_RELATIONSHIP_NOT_MODELLED
from tests.test_nav_tools import db_config, edge, node, seed_file

OUTSIDE = "\\Vendor\\Base"


@pytest.fixture
def store(tmp_path: Path) -> Iterator[GraphStore]:
    with GraphStore(tmp_path / "graph.db") as opened:
        yield opened


def _plant(store: GraphStore, root: Path, subtypes: int, declaring: int) -> None:
    """``subtypes`` classes extend an unindexed base; the first ``declaring`` declare ``close``."""
    names = [f"\\App\\T{i:03d}" for i in range(subtypes)]
    nodes = [node("Class", name[5:], name, "a.x") for name in names]
    nodes += [node("Method", "close", f"{name}::close", "a.x") for name in names[:declaring]]
    nodes.append(node("Method", "run", "\\App\\T000::run", "a.x"))
    edges = [edge("EXTENDS", name, OUTSIDE, "a.x") for name in names]
    edges.append(edge("CALLS", "\\App\\T000::run", f"{OUTSIDE}::close", "a.x"))
    seed_file(store, "a.x", nodes, edges, root=root)
    resolve_edges(store, max_candidates=1000)


def _calls(store: GraphStore) -> list[object]:
    rows = store.edges_by_source("\\App\\T000::run", kinds=("CALLS",), limit=5000)
    return [row["target_qname"] for row in rows]


def test_past_the_cap_the_call_stays_one_unlinked_row(store: GraphStore, tmp_path: Path) -> None:
    _plant(store, tmp_path, _MAX_SUBTYPES + 1, _MAX_SUBTYPES + 1)
    assert _calls(store) == [None]


def test_at_the_cap_every_declaring_subtype_is_linked(store: GraphStore, tmp_path: Path) -> None:
    _plant(store, tmp_path, _MAX_SUBTYPES, _MAX_SUBTYPES)
    assert len(_calls(store)) == _MAX_SUBTYPES
    assert None not in _calls(store)


def test_the_cap_counts_who_declares_it_not_who_extends(store: GraphStore, tmp_path: Path) -> None:
    _plant(store, tmp_path, _MAX_SUBTYPES * 3, 2)
    assert sorted(map(str, _calls(store))) == ["\\App\\T000::close", "\\App\\T001::close"]


def test_a_subtype_past_the_cap_is_not_told_it_has_no_caller(
    store: GraphStore, tmp_path: Path
) -> None:
    _plant(store, tmp_path, _MAX_SUBTYPES + 1, _MAX_SUBTYPES + 1)
    for tool in (find_callers, find_references):
        answer = tool.create(db_config(tmp_path))("\\App\\T001::close")
        assert answer["reason"] == REASON_RELATIONSHIP_NOT_MODELLED, tool.__name__
        assert answer["unlinked_edge_kinds"] == ["CALLS"], tool.__name__


def test_a_method_no_ancestor_call_names_keeps_its_plain_zero(
    store: GraphStore, tmp_path: Path
) -> None:
    _plant(store, tmp_path, _MAX_SUBTYPES + 1, _MAX_SUBTYPES + 1)
    answer = find_callers.create(db_config(tmp_path))("\\App\\T000::run")
    assert answer["reason"] == REASON_NO_MATCHES
