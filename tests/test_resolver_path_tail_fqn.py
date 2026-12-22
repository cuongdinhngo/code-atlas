"""504 — a HEURISTIC ``/<tail>[::member]`` FQN edge links to the one file the tail ends.

Template names are relative to a loader root the adapter may not know, so it emits ``/<name>``;
the resolver finishes the job. Zero or two files leave the edge unlinked (R5.6).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from code_atlas.resolver import delta_scope, resolve_edges
from code_atlas.store import GraphStore
from tests.test_resolver import edge, node, seed_file

CHILD = "pages/home.t"
PARENT = "layouts/base.t"
CAP = 8


@pytest.fixture
def store(tmp_path: Path) -> Iterator[GraphStore]:
    with GraphStore(tmp_path / "graph.db") as opened:
        yield opened


def _child(store: GraphStore, raw: str = "/layouts/base.t", kind: str = "EXTENDS") -> None:
    seed_file(
        store,
        CHILD,
        [node("File", "home.t", CHILD, CHILD)],
        [edge(kind, CHILD, raw, CHILD, tier="HEURISTIC")],
    )


def _parent(store: GraphStore, path: str = PARENT, member: str | None = "content") -> None:
    nodes = [node("File", path.rsplit("/", 1)[-1], path, path)]
    if member:
        nodes.append(node("Method", member, f"{path}::{member}", path))
    seed_file(store, path, nodes, [])


def _targets(store: GraphStore, kind: str) -> list[object]:
    return [row["target_qname"] for row in store.edges_by_source(CHILD, kinds=(kind,), limit=10)]


def test_a_unique_tail_links_the_file(store: GraphStore) -> None:
    _child(store)
    _parent(store)
    resolve_edges(store, max_candidates=CAP)
    assert _targets(store, "EXTENDS") == [PARENT]


def test_a_member_links_only_when_the_file_declares_it(store: GraphStore) -> None:
    _child(store, "/layouts/base.t::content", "CALLS")
    _parent(store)
    resolve_edges(store, max_candidates=CAP)
    assert _targets(store, "CALLS") == [f"{PARENT}::content"]


def test_a_member_the_file_lacks_stays_unlinked(store: GraphStore) -> None:
    _child(store, "/layouts/base.t::missing", "CALLS")
    _parent(store)
    resolve_edges(store, max_candidates=CAP)
    assert _targets(store, "CALLS") == [None]


def test_no_file_leaves_the_edge_unlinked(store: GraphStore) -> None:
    _child(store)
    resolve_edges(store, max_candidates=CAP)
    assert _targets(store, "EXTENDS") == [None]


def test_two_files_ending_in_the_tail_leave_the_edge_unlinked(store: GraphStore) -> None:
    _child(store)
    _parent(store)
    _parent(store, "other/layouts/base.t")
    resolve_edges(store, max_candidates=CAP)
    assert _targets(store, "EXTENDS") == [None]


def test_a_tail_is_matched_on_whole_path_segments(store: GraphStore) -> None:
    _child(store)
    _parent(store, "layouts/subbase.t")
    resolve_edges(store, max_candidates=CAP)
    assert _targets(store, "EXTENDS") == [None]


def test_an_incremental_resolve_after_the_parent_arrives_equals_the_full_one(
    tmp_path: Path,
) -> None:
    with GraphStore(tmp_path / "full.db") as full, GraphStore(tmp_path / "inc.db") as inc:
        _child(inc, "/layouts/base.t::content", "CALLS")
        resolve_edges(inc, max_candidates=CAP)
        assert _targets(inc, "CALLS") == [None]
        _parent(inc)
        resolve_edges(inc, max_candidates=CAP, delta=delta_scope(inc, [PARENT]))

        _child(full, "/layouts/base.t::content", "CALLS")
        _parent(full)
        resolve_edges(full, max_candidates=CAP)

        assert _targets(inc, "CALLS") == _targets(full, "CALLS") == [f"{PARENT}::content"]


@pytest.mark.parametrize("raw", ["/layouts/base.t", "/layouts/base.t::content"])
def test_removing_the_twin_links_the_waiting_edge_incrementally(
    store: GraphStore, raw: str
) -> None:
    twin = "other/layouts/base.t"
    _child(store, raw, "CALLS")
    _parent(store)
    _parent(store, twin, member=None)
    resolve_edges(store, max_candidates=CAP)
    assert _targets(store, "CALLS") == [None]

    store.remove_file(twin)
    # The indexer passes the files it parsed, so a removed file is in no delta.
    resolve_edges(store, max_candidates=CAP, delta=delta_scope(store, [], files_fixed=False))

    assert _targets(store, "CALLS") == [raw.replace("/layouts", "layouts", 1)]
