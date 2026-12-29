"""The end points a symbol is used from: the walk up the callers, reduced to where it ends (528).

What counts as an end point is the repository's own naming, so ``end_points`` holds the patterns.
Code outside any function is one without a pattern: nothing calls it, a page or a script runs it.
"""

from __future__ import annotations

from collections.abc import Sequence
from fnmatch import fnmatchcase
from typing import NamedTuple

from code_atlas.contract import (
    CALLABLE_KINDS,
    CALLER_KINDS,
    CONFIDENCE_TIERS,
    FILE_KIND,
    READS,
    SPANNING_KINDS,
    WRITES,
    split_qname,
)
from code_atlas.store import GraphStore, Row
from code_atlas.tools import through_parent

# Code outside any function has one of these as its source; its file is what runs.
_FILE_LEVEL = (FILE_KIND, *SPANNING_KINDS)
FILE_END_POINT = "file"
# A table's or a column's users count too, so the walk also starts from one.
_KINDS = (*CALLER_KINDS, READS, WRITES)
_RESOLVED = CONFIDENCE_TIERS[0]
# Symbols one walk opens, and call sites read per symbol; past either, the answer is a floor.
_WALK_CAP = 5000
_SITE_CAP = 1000


class Walk(NamedTuple):
    end_points: list[dict[str, object]]
    stopped_at: list[dict[str, object]]
    without_caller: list[dict[str, object]]
    cut: bool


class _Step(NamedTuple):
    """One caller found, and the symbol it was found from."""

    name: str
    target: str
    edge: Row
    parent: str | None
    kind: str


def label(patterns: Sequence[tuple[str, str]], name: str) -> str | None:
    """The first configured kind of end point whose pattern matches the whole name."""
    return next((kind for kind, pattern in patterns if fnmatchcase(name, pattern)), None)


def walk(store: GraphStore, subject: str, patterns: Sequence[tuple[str, str]]) -> Walk:
    """Follow every sure link up from ``subject``; test code is left out.

    Breadth first, so each path is a shortest one. An unsure link is reported and not followed.
    """
    came: dict[str, _Step] = {}
    depths = {subject: 0}
    unsure: dict[str, _Step] = {}
    ends: list[dict[str, object]] = []
    alone: list[dict[str, object]] = []
    level = [subject]
    cut = False
    while level:
        following: list[str] = []
        for target in level:
            steps, more = _callers(store, target)
            cut = cut or more
            if not steps and target != subject and label(patterns, target) is None:
                alone.append(_row(target, came, depths))
            for step in steps:
                if step.name in depths:
                    continue
                if _tier(step.edge) != _RESOLVED:
                    unsure.setdefault(step.name, step)
                    continue
                if len(depths) > _WALK_CAP:
                    cut = True
                    break
                depths[step.name] = depths[target] + 1
                came[step.name] = step
                found = _end_point(patterns, step)
                if found is not None:
                    ends.append({**_row(step.name, came, depths), "end_point": found})
                if step.kind not in _FILE_LEVEL:
                    following.append(step.name)
        level = following
    stopped = []
    for name, step in unsure.items():
        if name in depths:
            continue
        row = _row(name, {**came, name: step}, {name: depths[step.target] + 1})
        row["confidence_tier"] = _tier(step.edge)
        found = _end_point(patterns, step)
        stopped.append(row if found is None else {**row, "end_point": found})
    for rows in (ends, stopped, alone):
        rows.sort(key=_order)
    return Walk(ends, stopped, alone, cut)


def _order(row: dict[str, object]) -> tuple[int, str]:
    depth = row["depth"]
    return (depth if isinstance(depth, int) else 0, str(row["qname"]))


def _tier(edge: Row) -> str:
    return str(edge.get("confidence_tier") or _RESOLVED)


def _end_point(patterns: Sequence[tuple[str, str]], step: _Step) -> str | None:
    named = label(patterns, step.name)
    return FILE_END_POINT if named is None and step.kind in _FILE_LEVEL else named


def _callers(store: GraphStore, target: str) -> tuple[list[_Step], bool]:
    """Who uses ``target``, one step per caller at its surest link; or who holds a closure."""
    direct = store.edges_by_target(
        target, kinds=_KINDS, limit=_SITE_CAP + 1, exclude_test_sources=True
    )
    above = through_parent.sites(store, target)
    found: list[tuple[Row, str | None]] = [(edge, None) for edge in direct[:_SITE_CAP]]
    found += [(edge, s.parent) for s in above.found if not s.is_test for edge in s.edges]
    nodes = store.nodes_by_qualified_names(
        [str(edge["source_qname"]) for edge, _ in found], limit=1
    )
    steps: dict[str, _Step] = {}
    for edge, parent in found:
        source = str(edge["source_qname"])
        kind = str(nodes[source][0]["kind"]) if nodes.get(source) else ""
        name = str(edge["file_path"]) if kind in _FILE_LEVEL else source
        held = steps.get(name)
        if held is None or (_tier(held.edge) != _RESOLVED and _tier(edge) == _RESOLVED):
            steps[name] = _Step(name, target, edge, parent, kind)
    if not steps:
        steps = _holder(store, target)
    return list(steps.values()), above.cut or len(direct) > _SITE_CAP


def _holder(store: GraphStore, target: str) -> dict[str, _Step]:
    """The function a closure is written in: it is what hands the closure out."""
    container, _member = split_qname(target)
    if container is None:
        return {}
    nodes = store.nodes_by_qualified_names([container, target], limit=1)
    if not nodes.get(target) or not nodes.get(container):
        return {}
    inner, outer = nodes[target][0], nodes[container][0]
    if outer["kind"] not in CALLABLE_KINDS or outer["is_test"]:
        return {}
    edge: Row = {**inner, "line": inner["line_start"]}
    return {container: _Step(container, target, edge, None, str(outer["kind"]))}


def _row(name: str, came: dict[str, _Step], depths: dict[str, int]) -> dict[str, object]:
    """``name`` with the line it calls from and its path down to the subject."""
    step = came[name]
    path, parents = [name], []
    at: _Step | None = step
    while at is not None:
        path.append(at.target)
        if at.parent is not None:
            parents.append(at.parent)
        at = came.get(at.target)
    row: dict[str, object] = {
        "qname": name,
        "file": step.edge["file_path"],
        "line": step.edge["line"],
        "depth": depths[name],
        "path": path,
    }
    if parents:
        row[through_parent.THROUGH_PARENT] = parents
    return row
