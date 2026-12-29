"""Callers that reach an overriding method through a parent class, interface or trait (527).

A call names the type it was made on, so a call on the parent links to the parent's method although
the overriding one may run. ``sites`` finds those calls from the graph alone.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

from code_atlas.contract import (
    CALLER_KINDS,
    CONSTRUCTOR_FLAG,
    TYPE_KINDS,
    split_qname,
)
from code_atlas.onboarding.class_diagram import parse_json_field
from code_atlas.store import GraphStore, Row
from code_atlas.tools.nav_result import member_spellings

THROUGH_PARENT = "through_parent"
# Call sites read per parent method; past it the count is a floor.
_SITE_CAP = 1000
# A member no other class can replace: a call on the parent's always runs the parent's.
_FIXED_MODIFIERS = frozenset({"private", "static"})
_EXTENDS = ("EXTENDS",)
# Nodes sharing one qualified name that are read: a method and whatever else spells it.
_SAME_NAME = 3


class Site(NamedTuple):
    """One caller of a parent's method: its edges (strongest tier first) and that method."""

    source: str
    parent: str
    edges: tuple[Row, ...]
    is_test: bool
    source_file: str


class Sites(NamedTuple):
    found: tuple[Site, ...] = ()
    cut: bool = False
    parents: tuple[str, ...] = ()


NO_SITES = Sites()


def parent_members(store: GraphStore, qname: str) -> tuple[str, ...]:
    """The methods ``qname`` overrides or implements, nearest type first."""
    if split_qname(qname)[0] is None or not _replaceable(store, [qname]):
        return ()
    return tuple(_replaceable(store, member_spellings(store, qname)[1:]))


def parent_spellings(store: GraphStore, qname: str) -> tuple[str, ...]:
    """What an unresolved edge may name such a call by: the member on each parent type."""
    return member_spellings(store, qname)[1:] if parent_members(store, qname) else ()


def _replaceable(store: GraphStore, qnames: Sequence[str]) -> list[str]:
    if not qnames:
        return []
    # Asked by name alone: with a kind, SQLite walks every method instead of the name index.
    held = store.nodes_by_qualified_names(qnames, limit=_SAME_NAME)
    kept = []
    for qname in qnames:
        for row in held.get(qname, []):
            if row["kind"] != "Method":
                continue
            modifiers = parse_json_field(row.get("modifiers"), [])
            extra = parse_json_field(row.get("extra"), {})
            fixed = isinstance(modifiers, list) and _FIXED_MODIFIERS & set(map(str, modifiers))
            built = isinstance(extra, dict) and extra.get(CONSTRUCTOR_FLAG) is True
            if not fixed and not built:
                kept.append(qname)
            break
    return kept


def sites(store: GraphStore, qname: str, *, args_at: tuple[int | str, str] | None = None) -> Sites:
    """Every caller of a method ``qname`` overrides whose call may run ``qname``.

    Left out: a call made on another branch of the family, a ``parent::m()`` from an override, and
    a caller that also calls ``qname`` itself — that one is a direct row.
    """
    parents = parent_members(store, qname)
    if not parents:
        return NO_SITES
    lineage = {split_qname(each)[0] for each in member_spellings(store, qname)}
    member = split_qname(qname)[1]
    cut = False
    rows: list[tuple[str, Row]] = []
    for parent in parents:
        edges = store.edges_by_target(
            parent, kinds=CALLER_KINDS, limit=_SITE_CAP + 1, args_at=args_at
        )
        cut = cut or len(edges) > _SITE_CAP
        rows.extend((parent, edge) for edge in edges[:_SITE_CAP])
    named = {str(split_qname(str(edge["target_raw"]))[0]) for _, edge in rows}
    others = store.nodes_by_qualified_names(sorted(named - {str(t) for t in lineage}), limit=1)
    aside = {name for name, held in others.items() if held and held[0]["kind"] in TYPE_KINDS}
    grouped: dict[str, tuple[str, list[Row]]] = {}
    for parent, edge in rows:
        receiver = str(split_qname(str(edge["target_raw"]))[0])
        source = str(edge["source_qname"])
        if receiver in aside or source == qname or _calls_up(store, source, member, receiver):
            continue
        grouped.setdefault(source, (parent, []))[1].append(edge)
    direct = store.call_lines_by_source(qname, sorted(grouped), kinds=CALLER_KINDS, args_at=args_at)
    for source, _file in direct:
        grouped.pop(source, None)
    nodes = store.nodes_by_qualified_names(sorted(grouped), limit=1)
    found = []
    for source, (parent, edges) in sorted(grouped.items()):
        node = next(iter(nodes.get(source, [])), None)
        found.append(
            Site(
                source=source,
                parent=parent,
                edges=tuple(edges),
                is_test=bool(node and node["is_test"]),
                source_file=str(node["file_path"]) if node else "",
            )
        )
    return Sites(tuple(found), cut, parents)


def _calls_up(store: GraphStore, source: str, member: str, receiver: str) -> bool:
    """``parent::m()`` inside an override of ``m``: it runs the parent's body, never a child's."""
    owner, name = split_qname(source)
    if owner is None or name != member:
        return False
    return any(
        receiver in (edge["target_qname"], edge["target_raw"])
        for edge in store.edges_by_source(owner, kinds=_EXTENDS, limit=_SITE_CAP)
    )
