"""``code-atlas-wiki before-change``: what a change to a symbol or file must respect (475).

Every item is a graph row or a record: callers from ``impact``, modules from ``impact_modules``,
tickets from the records ``impact`` attaches (kept only), stale flags from ``capabilities.toml``.
Nothing is written; a subject the graph does not resolve lists nothing. The same subjects give
the same result (R4.2).
"""

from __future__ import annotations

import tomllib
from collections.abc import Mapping, Sequence
from typing import Any

from code_atlas.containment import UnsafeRead, read_text
from wiki_kit import graph
from wiki_kit.anchor import _rows
from wiki_kit.browse import BrowseError, read_records
from wiki_kit.config import WikiConfig
from wiki_kit.graph import AnchorError
from wiki_kit.records import TIERS
from wiki_kit.shards import natural_key
from wiki_kit.stale import CAPABILITIES, LEVELS, NONE

__all__ = ["BeforeChangeError", "before_change", "require_index"]


class BeforeChangeError(ValueError):
    """The graph, the records or ``capabilities.toml`` cannot answer, or a subject is unresolved."""


def require_index(status: Mapping[str, Any]) -> None:
    """Refuse an answer from a repo with no index; a stale one is still read, and says so."""
    if status.get("indexed") is not True:
        raise BeforeChangeError("no index: build one with code-atlas-build")


def _refused(answer: Mapping[str, Any]) -> bool:
    """``impact`` puts ``reason`` on a payload only when it refuses a seed (396-C1)."""
    dropped = answer.get("seeds_dropped", 0)
    return not isinstance(dropped, int) or dropped > 0 or answer.get("reason", "ok") != "ok"


def _stale(config: WikiConfig, names: set[str]) -> dict[str, Any]:
    """The pages ``capabilities.toml`` flags that cite ``names``; ``known`` is False without it."""
    path = config.root / config.knowledge_dir / CAPABILITIES
    if not path.is_file():
        return {"known": False, "pages": []}
    try:
        found: Any = tomllib.loads(read_text(config.root, path)).get("capability", [])
    except (UnsafeRead, OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise BeforeChangeError(f"{CAPABILITIES} cannot be read: {error}") from error
    pages = []
    for cap in found if isinstance(found, list) else []:
        lists: list[Any] = (
            [cap.get(k) for k in ("paths", "strong", "weak")] if isinstance(cap, dict) else []
        )
        if not (
            isinstance(cap, dict)
            and isinstance(cap.get("name"), str)
            and cap.get("stale") in LEVELS
            and all(isinstance(v, list) and all(isinstance(i, str) for i in v) for v in lists)
        ):
            raise BeforeChangeError(f"{CAPABILITIES} holds a capability this kit cannot read")
        if cap["stale"] != NONE and names & {i for v in lists for i in v}:
            pages.append({"page": cap["name"], "level": cap["stale"]})
    return {"known": True, "pages": sorted(pages, key=lambda p: p["page"])}


def before_change(
    config: WikiConfig, keys: frozenset[str], subjects: Sequence[str], strict: bool
) -> dict[str, Any]:
    """The callers, modules, kept tickets and stale pages a change to ``subjects`` reaches.

    A subject is a repo path the graph indexes, else a qualified name. One the graph does not
    resolve fails the call when ``strict`` and is named in ``unresolved`` otherwise.
    """
    root = config.root
    names = list(dict.fromkeys(subjects))
    try:
        found = graph.ask(
            root,
            [("get_index_status", {}), *(("file_outline", {"path": s, "limit": 1}) for s in names)],
        )
        require_index(found[0])
        kind = {
            s: "paths" if a.get("found") is True else "qnames"
            for s, a in zip(names, found[1:], strict=True)
        }
        asked = [
            call
            for s in names
            for call in (
                ("impact", {kind[s]: [s], "records": "radius"}),
                ("impact_modules", {kind[s]: [s]}),
            )
        ]
        answers = graph.ask(root, asked)
        kept = {row["id"]: row for row in read_records(config, keys)}
    except (AnchorError, BrowseError) as error:
        raise BeforeChangeError(str(error)) from error
    unresolved: list[str] = []
    callers: dict[str, dict[str, Any]] = {}
    modules: set[str] = set()
    near: dict[str, int] = {}
    touched: set[str] = set()
    truncated, revision, staleness, depth = False, "", "current", 0
    for subject, impact, rollup in zip(names, answers[0::2], answers[1::2], strict=True):
        if _refused(impact) or _refused(rollup):
            unresolved.append(subject)
            continue
        touched.add(subject)
        try:
            rows, mods = _rows(impact), _rows(rollup)
        except AnchorError as error:
            raise BeforeChangeError(str(error)) from error
        for row in rows:
            qname, hops = str(row["qname"]), row["depth"]
            touched |= {qname, str(row["file"])}
            if hops >= 1 and (qname not in callers or hops < callers[qname]["depth"]):
                callers[qname] = {
                    "qname": qname,
                    "file": row["file"],
                    "line": row["line"],
                    "depth": hops,
                }
        modules |= {str(m["module"]) for m in mods if m.get("assigned") is True}
        for record in impact.get("records", ()):
            if str(record["id"]) in kept:
                near[str(record["id"])] = min(
                    near.get(str(record["id"]), 10**9), record["distance"]
                )
        total, listed = impact.get("records_total", 0), len(impact.get("records", ()))
        truncated |= (
            bool(impact.get("truncated")) or bool(rollup.get("walk_truncated")) or total > listed
        )
        revision = str(impact.get("last_commit", revision))
        staleness = str(impact.get("staleness", staleness))
        depth = max(depth, int(impact.get("depth", 0)))
    if unresolved and strict:
        raise BeforeChangeError(
            "not in the graph, so nothing is listed: " + ", ".join(map(repr, unresolved))
        )
    tickets = [
        {k: kept[i][k] for k in ("id", "title", "url", "tier")} | {"distance": d}
        for i, d in sorted(
            near.items(), key=lambda p: (TIERS.index(kept[p[0]]["tier"]), natural_key(p[0]))
        )
    ]
    return {
        "subjects": names,
        "unresolved": unresolved,
        "revision": revision,
        "staleness": staleness,
        "depth": depth,
        "callers": sorted(callers.values(), key=lambda c: (c["depth"], c["qname"])),
        "modules": sorted(modules),
        "tickets": tickets,
        "stale": _stale(config, touched),
        "truncated": truncated,
    }
