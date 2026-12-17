"""Has this symbol changed since revision X — per symbol, not per file (task 384).

A snapshot records, per symbol, its signature (params, modifiers, declared type) and the
``body_hash`` its adapter stamped — tokens only, so a comment or whitespace edit does not move it.
The consumer keeps the snapshot; ``compare`` judges named qnames or paths against the current
index. A symbol the snapshot never held is ``unknown_at_base``, never ``unchanged`` (R5.6).
A ``/2`` snapshot also holds each symbol's RESOLVED callers, so a verdict can name who called a
changed or removed symbol at base (task 492); a ``/1`` base answers ``null`` with a reason.
``outside_diff`` keeps the base callers still in the live index and outside the diff (task 493).
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass

from code_atlas import contract
from code_atlas.store import GraphStore

SNAPSHOT_FORMAT = "code-atlas-symbols/1"
SNAPSHOT_FORMAT_CALLERS = "code-atlas-symbols/2"
SNAPSHOT_FORMATS = frozenset({SNAPSHOT_FORMAT, SNAPSHOT_FORMAT_CALLERS})
CALLER_BATCH = 500
# One page holds every RESOLVED caller of a batch; the store refuses a limit below 1 only.
_CALLER_PAGE = 10**9

UNCHANGED = "unchanged"
BODY_CHANGED = "body_changed"
SIGNATURE_CHANGED = "signature_changed"
MOVED = "moved"
REMOVED = "removed"
UNKNOWN_AT_BASE = "unknown_at_base"
UNKNOWN = "unknown"
CHANGED = frozenset({REMOVED, MOVED, SIGNATURE_CHANGED, BODY_CHANGED})
NOT_SEEN_REASONS = frozenset(
    {"snapshot_has_no_callers", "no_resolved_caller_at_base", "every_caller_gone_or_in_diff"}
)

# A File or Namespace spans unrelated symbols, so it is no symbol's body.
_UNSNAPSHOTTED = frozenset({"File", "Namespace"})
# Twins of one qname, or same-named candidates for a move — more than this is not one symbol.
_LOOKUP_LIMIT = 50


@dataclass(frozen=True)
class Symbol:
    """One symbol as a snapshot records it."""

    qname: str
    file: str
    kind: str
    name: str
    signature: str
    body_hash: str | None


def _json(raw: object) -> object:
    if isinstance(raw, str) and raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
    return raw


def symbol_of(row: Mapping[str, object]) -> Symbol | None:
    """The snapshot form of a node row; ``None`` for a kind that is no symbol's body."""
    kind = str(row["kind"])
    if kind in _UNSNAPSHOTTED:
        return None
    extra = _json(row.get("extra"))
    extra = extra if isinstance(extra, dict) else {}
    signature = {
        "params": _json(row.get("params")),
        "modifiers": _json(row.get("modifiers")),
        "type": extra.get("type"),
    }
    body_hash = extra.get(contract.BODY_HASH)
    return Symbol(
        qname=str(row["qualified_name"]),
        file=str(row["file_path"]),
        kind=kind,
        name=str(row["name"]),
        signature=json.dumps(signature, sort_keys=True, separators=(",", ":")),
        body_hash=body_hash if isinstance(body_hash, str) else None,
    )


def snapshot(
    rows: Iterable[Mapping[str, object]],
    *,
    rev: str | None,
    ref: str | None,
    drifted: Collection[str] = (),
    callers: Mapping[str, Sequence] | None = None,
) -> dict:
    """Every symbol in the index at one revision, in a stable order (R4.2).

    ``drifted`` names files edited since the build: their rows are not ``rev``'s, so a later
    compare answers ``unknown`` for them rather than judge against the wrong base. A ``callers``
    map writes ``/2``, each symbol carrying its sites; without one the output is the ``/1`` export.
    """
    symbols = [asdict(symbol) for symbol in map(symbol_of, rows) if symbol is not None]
    if callers is not None:
        for entry in symbols:
            entry["callers"] = callers.get(entry["qname"], [])
    return {
        "format": SNAPSHOT_FORMAT if callers is None else SNAPSHOT_FORMAT_CALLERS,
        "rev": rev,
        "ref": ref,
        "drifted": sorted(drifted),
        "symbols": symbols,
    }


def read_snapshot(data: object) -> tuple[dict[str, object], list[Symbol]]:
    """The snapshot's revision fields and symbols; ``ValueError`` for anything else."""
    named = " or ".join(sorted(SNAPSHOT_FORMATS))
    if not isinstance(data, dict) or data.get("format") not in SNAPSHOT_FORMATS:
        raise ValueError(f"not a {named} snapshot")
    held: dict[str, list[object]] | None = (
        {} if data["format"] == SNAPSHOT_FORMAT_CALLERS else None
    )
    try:
        symbols = []
        for raw in data["symbols"]:
            entry = dict(raw)
            sites = entry.pop("callers", None)
            if held is not None and sites:
                # Twins of one qname carry the same list: one copy of each site, not one per twin.
                bucket = held.setdefault(str(entry["qname"]), [])
                bucket.extend(site for site in sites if site not in bucket)
            symbols.append(Symbol(**entry))
    except (KeyError, TypeError) as error:
        raise ValueError(f"malformed {named} snapshot: {error}") from None
    drifted = data.get("drifted") or []
    callers = None if held is None else {q: sorted(s, key=str) for q, s in sorted(held.items())}
    revision: dict[str, object] = {
        "rev": data.get("rev"),
        "ref": data.get("ref"),
        "drifted": list(drifted),
        "callers": callers,
    }
    return revision, symbols


def resolved_callers(store: GraphStore, qnames: Sequence[str]) -> dict[str, list[list[object]]]:
    """Each symbol's RESOLVED inbound call sites, as ``[source_qname, file, line]``, sorted."""
    callers: dict[str, list[list[object]]] = {}
    for start in range(0, len(qnames), CALLER_BATCH):
        rows = store.edges_by_targets(
            list(qnames[start : start + CALLER_BATCH]),
            kinds=contract.CALLER_KINDS,
            limit=_CALLER_PAGE,
            confidence_tier="RESOLVED",
        )
        for row in rows:
            site = [row["source_qname"], row["file_path"], row["line"]]
            callers.setdefault(str(row["target_qname"]), []).append(site)
    return {qname: sorted(sites, key=str) for qname, sites in sorted(callers.items())}


def attach_callers(
    verdicts: Iterable[Mapping[str, object]], callers: Mapping[str, Sequence] | None
) -> list[dict[str, object]]:
    """Verdicts with the base's callers on every changed or removed symbol.

    A ``/1`` base held none, so ``callers`` is ``None``: the answer is ``null`` with a reason,
    never ``[]`` (R5.6).
    """
    out: list[dict[str, object]] = []
    for verdict in verdicts:
        found = dict(verdict)
        if found["status"] in CHANGED:
            if callers is None:
                found["callers_base"] = None
                found["callers_base_reason"] = "snapshot_has_no_callers"
            else:
                found["callers_base"] = list(callers.get(str(found["qname"]), []))
        out.append(found)
    return out


def _sites(row: Mapping[str, object]) -> list[Sequence[object]]:
    held = row.get("callers_base")
    return list(held) if isinstance(held, list) else []


def outside_diff(
    store: GraphStore, verdicts: Iterable[Mapping[str, object]], diff: Collection[str]
) -> list[dict[str, object]]:
    """Each changed verdict gains ``callers_outside_diff`` or a ``not_seen`` reason, never both.

    A base caller counts when its qname still has a live node and its file is not in ``diff``.
    """
    rows = [dict(verdict) for verdict in verdicts]
    qnames = sorted({
        str(site[0])
        for row in rows
        if row["status"] in CHANGED
        for site in _sites(row)
        if site[1] not in diff
    })
    live = store.nodes_by_qualified_names(qnames, limit=1) if qnames else {}
    for row in rows:
        if row["status"] not in CHANGED:
            continue
        sites = _sites(row) if row.get("callers_base") is not None else None
        if sites is None:
            row["not_seen"] = "snapshot_has_no_callers"
        elif not sites:
            row["not_seen"] = "no_resolved_caller_at_base"
        else:
            kept = [s for s in sites if s[1] not in diff and live.get(str(s[0]))]
            if kept:
                row["callers_outside_diff"] = kept
            else:
                row["not_seen"] = "every_caller_gone_or_in_diff"
    return rows


def compare(
    store: GraphStore,
    base: Sequence[Symbol],
    *,
    qnames: Sequence[str] = (),
    paths: Sequence[str] = (),
    drifted: Collection[str] = (),
    base_drifted: Collection[str] = (),
) -> list[dict[str, object]]:
    """One verdict per base symbol a subject names, in subject order.

    ``drifted`` lists files changed since the index was built: a symbol in one is ``unknown``,
    since the index cannot see the edit and would otherwise answer ``unchanged``. Git decides it, so
    outside a git checkout nothing is drifted. ``base_drifted`` is the snapshot's own list.
    """
    by_qname: dict[str, list[Symbol]] = defaultdict(list)
    by_file: dict[str, list[Symbol]] = defaultdict(list)
    for symbol in base:
        by_qname[symbol.qname].append(symbol)
        by_file[symbol.file].append(symbol)
    verdicts: list[dict[str, object]] = []
    for qname in qnames:
        if qname not in by_qname:
            now = _current(store, qname)
            verdicts.append(_verdict(qname, qname, UNKNOWN_AT_BASE, None, now[0] if now else None))
            continue
        verdicts.extend(
            _judge(store, qname, symbol, by_qname, drifted, base_drifted)
            for symbol in by_qname[qname]
        )
    for path in paths:
        held = {symbol.qname for symbol in by_file.get(path, [])}
        verdicts.extend(
            _judge(store, path, symbol, by_qname, drifted, base_drifted)
            for symbol in by_file.get(path, [])
        )
        for row in store.nodes_by_file_all(path):
            fresh = symbol_of(row)
            if fresh is not None and fresh.qname not in held:
                verdicts.append(_verdict(path, fresh.qname, UNKNOWN_AT_BASE, None, fresh))
    return verdicts


def _current(store: GraphStore, qname: str) -> list[Symbol]:
    rows = store.nodes_by_qualified_names([qname], limit=_LOOKUP_LIMIT).get(qname, [])
    return [symbol for symbol in map(symbol_of, rows) if symbol is not None]


def _judge(
    store: GraphStore,
    subject: str,
    base: Symbol,
    held: Collection[str],
    drifted: Collection[str],
    base_drifted: Collection[str],
) -> dict[str, object]:
    if base.file in base_drifted:
        verdict = _verdict(subject, base.qname, UNKNOWN, base, None)
        verdict["reason"] = "snapshot_file_drifted"
        return verdict
    now = _current(store, base.qname)
    here = next((symbol for symbol in now if symbol.file == base.file), None)
    if here is None and base.body_hash is not None:
        # A move keeps the body: the same qname in another file, or the same name and kind.
        moved = [symbol for symbol in now if symbol.body_hash == base.body_hash]
        if not moved:
            rows = store.nodes_by_names([base.name], kind=base.kind, limit=_LOOKUP_LIMIT)
            candidates = (symbol_of(row) for row in rows.get(base.name, []))
            # A qname the snapshot already held was there at base — a twin, not this symbol moved.
            moved = [
                s for s in candidates
                if s is not None and s.qname not in held and s.body_hash == base.body_hash
            ]
        if len(moved) > 1:
            # Two identical bodies elsewhere: which one is this symbol is a guess (R5.2).
            verdict = _verdict(subject, base.qname, UNKNOWN, base, None)
            verdict["reason"] = "ambiguous_move"
            return verdict
        if moved:
            return _checked(subject, base, MOVED, moved[0], drifted)
    if here is None and now:
        here = now[0]
    if here is None:
        return _checked(subject, base, REMOVED, None, drifted)
    if here.signature != base.signature:
        return _checked(subject, base, SIGNATURE_CHANGED, here, drifted)
    if here.body_hash is None or base.body_hash is None:
        verdict = _verdict(subject, base.qname, UNKNOWN, base, here)
        verdict["reason"] = "no_body_hash"
        return verdict
    status = UNCHANGED if here.body_hash == base.body_hash else BODY_CHANGED
    return _checked(subject, base, status, here, drifted)


def _checked(
    subject: str, base: Symbol, status: str, now: Symbol | None, drifted: Collection[str]
) -> dict[str, object]:
    files = {base.file} | ({now.file} if now is not None else set())
    if files & set(drifted):
        verdict = _verdict(subject, base.qname, UNKNOWN, base, now)
        verdict["reason"] = "file_changed_since_index"
        return verdict
    return _verdict(subject, base.qname, status, base, now)


def _verdict(
    subject: str, qname: str, status: str, base: Symbol | None, now: Symbol | None
) -> dict[str, object]:
    verdict: dict[str, object] = {"subject": subject, "qname": qname, "status": status}
    if base is not None:
        verdict["file_base"] = base.file
    if now is not None:
        verdict["file_now"] = now.file
        if now.qname != qname:
            verdict["qname_now"] = now.qname
    return verdict
