"""``search_symbol`` — ranked FTS + name hits (§12), one subject or a sweep of them (101)."""

from __future__ import annotations

import functools
from collections.abc import Callable, Iterator, Mapping
from typing import Literal, NamedTuple

from code_atlas import contract, routes
from code_atlas.config import Config, clamp_limit, clamp_subjects
from code_atlas.contract import CONFIDENCE_TIERS
from code_atlas.overlay import HEURISTIC, Overlay, active_overlay, index_overlay
from code_atlas.ref_check import require_caller_root
from code_atlas.store import GraphStore, Row, is_direct_match, is_exact_or_prefix_match
from code_atlas.symbol_role import apply_test_role, stored_test_source
from code_atlas.tools.coverage import (
    attach_coverage_gap,
    attach_coverage_note,
    attach_unindexed_same_basename,
    coverage_gap,
    covered_languages,
    held_suffixes,
)
from code_atlas.tools.freshness import FreshnessGuard, nameable_subject_path
from code_atlas.tools.nav_result import (
    REASON_INDEX_BEHIND,
    REASON_KIND_EXCLUDED,
    REASON_NO_MATCHES,
    REASON_NOT_INDEXED,
    REASON_OK,
    REASON_PATH_EXCLUDED,
    REASON_SEPARATOR_NORMALISED,
    REASON_SUBJECT_FILE_CHECKED,
    REASON_SUBSTRING_MATCH,
    REASON_TOKEN_CANDIDATES,
    RETRY_AS_FIELD,
    RETRY_AS_QUERY,
    TRY_INSTEAD_FILE_OUTLINE,
    TRY_INSTEAD_HINT_DID_YOU_MEAN,
    TRY_INSTEAD_HINT_MEMBER_SEPARATOR,
    TRY_INSTEAD_HINT_NARROW_BY_FILTER,
    TRY_INSTEAD_HINT_NARROW_BY_QNAME,
    TRY_INSTEAD_HINT_SINGLE_SUBJECT_REPAIR,
    TRY_INSTEAD_HINT_TOKEN_CANDIDATES,
    TRY_INSTEAD_HINT_TOKEN_CANDIDATES_NONE,
    TRY_INSTEAD_SEARCH_SYMBOL,
    NavReason,
    answered_about_ref_for,
    attach_coverage_edge_route,
    attach_limit_capped,
    attach_rules_stale,
    attach_subjects_capped,
    attach_try_instead,
    batch_not_indexed,
    batch_result,
    is_stub,
    is_under_path_prefix,
    list_result,
    require_path_prefix,
    subject_answer,
)
from code_atlas.tools.symbol_pointers import (
    ALIASES_FIELD,
    AMBIGUITY_FIELD,
    aliases,
    declared_precedence,
    one_definition_first,
)

_RESOLVED = CONFIDENCE_TIERS[0]
# The kinds DDL changes (321, a view 402): only their hits pay the ALTERS read.
_ALTERED_KINDS: tuple[str, ...] = (contract.TABLE_KIND, "Function", contract.VIEW_KIND)
_ALTERED_BY_CAP = 32

NAME = "search_symbol"
DRIFTED_FILES_UNREAD_FIELD = "drifted_files_unread"

DetailLevel = Literal["minimal", "standard"]


class _Hits(NamedTuple):
    """One subject's own findings — every field varies per subject, none is the batch's."""

    results: list[dict[str, object]]
    truncated: bool
    reason: NavReason
    total_count: int
    other_indexed_files_drifted: int = 0
    candidates: tuple[dict[str, object], ...] = ()
    search_order: str | None = None
    kind_excluded: tuple[str, ...] = ()
    path_excluded: tuple[str, ...] = ()
    did_you_mean: tuple[dict[str, object], ...] = ()
    drifted_files_unread: int = 0
    # Set when the index checkout's working tree decided this answer (501).
    drift: Overlay | None = None


def _require_kind(kind: contract.NodeKind | None) -> contract.NodeKind | None:
    """Reject unknown ``kind`` spellings before any SQL (R5.3); ``None`` means no filter."""
    if kind is not None and kind not in contract.NODE_KINDS:
        raise ValueError(f"unknown kind {kind!r}: one of {', '.join(contract.NODE_KINDS)}")
    return kind


def _require_subjects(query: str | None, queries: list[str] | None) -> list[str]:
    """Exactly one of the two spellings, and a sweep must name a subject (R5.3).

    Preferring one silently would hide a caller bug behind a plausible answer, which is the
    failure mode this tool exists to remove.
    """
    if queries is not None:
        if query is not None:
            raise ValueError("pass query or queries, never both")
        if not queries:
            raise ValueError("queries must name at least one subject")
        return list(queries)
    if query is None:
        raise ValueError("pass query (one subject) or queries (a sweep)")
    return [query]


def create(config: Config) -> Callable[..., dict[str, object]]:
    """Bind the tool to one repo's configuration."""

    def search_symbol(
        query: str | None = None,
        kind: contract.NodeKind | None = None,
        namespace: str | None = None,
        path_prefix: str | None = None,
        exclude_tests: bool = False,
        limit: int | None = None,
        detail_level: DetailLevel = "standard",
        offset: int = 0,
        queries: list[str] | None = None,
        caller_root: str | None = None,
    ) -> dict[str, object]:
        """Find a symbol from part of its name or text — ranked, with where each one lives.

        Then read_symbol for the body. Pass ``query``, or ``queries`` for a sweep (not both; each
        subject has its own ``reason``; extras beyond ``max_subjects`` are in ``subjects_dropped``).
        Narrow with ``kind``, ``path_prefix``, ``exclude_tests``; page with ``limit``/``offset``.
        ``substring_match`` is near-misses, not a hit; ``index_behind`` is not proof of absence; a
        miss may carry ``did_you_mean``. Never refuses on staleness: ``source_stale: true`` marks a
        hit from a changed file.
        """
        subjects = _require_subjects(query, queries)
        batched = queries is not None
        kind = _require_kind(kind)
        path_prefix = require_path_prefix(path_prefix)
        named_root = require_caller_root(config, caller_root)
        if offset < 0:
            raise ValueError(f"offset must be >= 0, got {offset}")
        cap, limit_clamped = clamp_limit(limit, config.page_limit)
        if cap < 1:
            raise ValueError(f"limit must be >= 1, got {cap}")
        db_path = str(config.db_path)
        index_root = config.index_root
        if not config.db_path.is_file():
            # No index is a fact about the server, not about any one subject (101).
            if batched:
                return batch_not_indexed(index_root, answered_about_ref=None)
            return list_result(
                [],
                detail_level=detail_level,
                db_path=db_path,
                index_root=index_root,
                truncated=False,
                reason=REASON_NOT_INDEXED,
                total_count=0,
                indexed=False,
                answered_about_ref=None,
            )
        kept, dropped = clamp_subjects(subjects, config.max_subjects)
        covered: str | None = None
        indexed: frozenset[str] | None = None
        with GraphStore(config.db_path) as store:
            covered = covered_languages(store)
            indexed = held_suffixes(store)
            stamped = store.stamped_unmodelled_resolution_by_language()
            about_ref = answered_about_ref_for(store)
            # One guard for the call: scaling the repair budget with the subject count is the
            # unbounded fan-out the batch bound exists to prevent (101).
            overlay = active_overlay(config, store, named_root)
            guard = FreshnessGuard(config, store, trust_built=overlay is not None)
            mirrors = _mirror_context(store)
            table = routes.load(store.get_meta(routes.ROUTES_META_KEY))

            def run_one(subject: str, *, start: int = offset, drift_read: bool = False) -> _Hits:
                return _search_one(
                    store,
                    guard,
                    subject,
                    kind=kind,
                    namespace=namespace,
                    path_prefix=path_prefix,
                    exclude_tests=exclude_tests,
                    cap=cap,
                    offset=start,
                    detail_level=detail_level,
                    mirrors=mirrors,
                    drift_read=drift_read,
                )

            found = [run_one(subject) for subject in kept]
            if overlay is not None:
                found = [
                    _overlay_hits(
                        hits,
                        overlay,
                        subject,
                        kind=kind,
                        namespace=namespace,
                        path_prefix=path_prefix,
                        exclude_tests=exclude_tests,
                        cap=cap,
                        detail_level=detail_level,
                    )
                    for subject, hits in zip(kept, found, strict=True)
                ]
            else:
                # A later page of drift rows asks what the first page asked: was it behind (501)?
                firsts = [
                    run_one(subject, start=0) if offset and hits.total_count == 0 else hits
                    for subject, hits in zip(kept, found, strict=True)
                ]
                # One read of the index checkout's drift serves every subject of the call (501).
                drift = (
                    index_overlay(config, store, named_root, path_prefix)
                    if any(_empty_behind(first) for first in firsts)
                    else None
                )
                if drift is not None:
                    found = [
                        _drift_hits(
                            first,
                            drift,
                            subject,
                            kind=kind,
                            namespace=namespace,
                            path_prefix=path_prefix,
                            exclude_tests=exclude_tests,
                            cap=cap,
                            offset=offset,
                            detail_level=detail_level,
                            search_again=functools.partial(run_one, subject, drift_read=True),
                        )
                        if _empty_behind(first)
                        else hits
                        for subject, hits, first in zip(kept, found, firsts, strict=True)
                    ]
        if not batched:
            routed = routes.containing(table or [], str(kept[0]), limit=cap)
            single = attach_coverage_note(
                _single_payload(
                    found[0],
                    detail_level=detail_level,
                    db_path=db_path,
                    index_root=index_root,
                    cap=cap,
                    limit_clamped=limit_clamped,
                    answered_about_ref=about_ref,
                ),
                config,
                covered,
                detail_level=detail_level,
            )
            attach_coverage_edge_route(
                single,
                stamped,
                has_coverage_gap=bool(coverage_gap(config)),
                detail_level=detail_level,
            )
            if routed:
                # Declared routes whose key holds the query: beside the symbols, not in them (385).
                single["routes"] = [route.as_row() for route in routed]
                attach_rules_stale(single, config, relabel=False)
            if overlay is not None:
                overlay.label(single)
            _attach_drift(single, found[0])
            return attach_unindexed_same_basename(
                single,
                root=config.root,
                indexed_suffixes=indexed,
                results=found[0].results,
                subjects=kept,
                detail_level=detail_level,
            )
        answers = [
            _attach_drift(_batch_answer(subject, hits), hits)
            for subject, hits in zip(kept, found, strict=True)
        ]
        gap = bool(coverage_gap(config))
        for answer in answers:
            attach_coverage_edge_route(
                answer,
                stamped,
                has_coverage_gap=gap,
                detail_level=detail_level,
            )
        payload = batch_result(
            answers, index_root=index_root, answered_about_ref=about_ref
        )
        attach_limit_capped(payload, cap=cap, clamped=limit_clamped)
        attach_subjects_capped(payload, cap=config.max_subjects, dropped=dropped)
        _attach_mixed_repair_budget(payload, answers)
        if overlay is not None:
            overlay.label(payload)
        # A swept miss is the same 8-A shape as a single one: name the coverage gap once on the
        # envelope (call-level, never per subject — 061) when any subject came back a genuine zero,
        # a token-candidate miss (253), or a substring near-miss — the sweep path is the one 160's
        # AC1e showed gets missed (167).
        if any(
            (not a["results"] and a["reason"] in (REASON_NO_MATCHES, REASON_TOKEN_CANDIDATES))
            or a["reason"] == REASON_SUBSTRING_MATCH
            for a in answers
        ):
            attach_coverage_gap(payload, config, covered, detail_level=detail_level)
        # 299: same-stem unindexed twins on the envelope when any subject carried hits (061).
        hit_rows: list[dict[str, object]] = []
        for answer in answers:
            rows = answer["results"]
            if isinstance(rows, list):
                hit_rows.extend(row for row in rows if isinstance(row, dict))
        return attach_unindexed_same_basename(
            payload,
            root=config.root,
            indexed_suffixes=indexed,
            results=hit_rows,
            subjects=kept,
            detail_level=detail_level,
        )

    return search_symbol


def _mirror_context(store: GraphStore) -> tuple[Mapping[str, object] | None, frozenset[str]]:
    """The mirror stamp and the indexed path set, read once per call — not once per subject.

    Without pairs no hit can carry a counterpart, so the path scan is never paid (277/282).
    """
    from code_atlas.mirror_search import load_mirror_search_stamp

    stamp = load_mirror_search_stamp(store)
    if not stamp or not stamp.get("pairs"):
        return None, frozenset()
    return stamp, frozenset(store.file_paths())


def _search_one(
    store: GraphStore,
    guard: FreshnessGuard,
    query: str,
    *,
    kind: contract.NodeKind | None,
    namespace: str | None,
    path_prefix: str | None,
    exclude_tests: bool = False,
    cap: int,
    offset: int,
    detail_level: DetailLevel,
    mirrors: tuple[Mapping[str, object] | None, frozenset[str]] = (None, frozenset()),
    drift_read: bool = False,
) -> _Hits:
    """One subject's search, verdict included — the same path a single call has always taken."""
    rows = store.search_nodes(
        query,
        kind=kind,
        namespace=namespace,
        path_prefix=path_prefix,
        exclude_test_sources=exclude_tests,
        limit=cap + 1,
        offset=offset,
    )
    hit_paths = [str(row["file_path"]) for row in rows[:cap]]
    status = guard.ensure_paths(hit_paths)
    # Zero hits: miss-repair a named subject or the sole dirty file (073/246).
    # First page only: an empty page past the end is not an empty answer (057).
    # Read the residue only where it was computed: one guard serves every subject of a sweep
    # (101), so carrying it across subjects would put one subject's drift on another's answer.
    residue = 0
    # A drift read already read the dirty files: the miss goes down the ordinary ladder (501).
    if not rows and offset == 0 and status == "ok" and not drift_read:
        status = guard.ensure_miss(nameable_subject_path(store, query))
        residue = guard.other_indexed_files_drifted
    # Re-query only when a repair may have changed FTS/rows.
    if status == "repaired" or (status == "stale" and guard.used > 0):
        rows = store.search_nodes(
            query,
            kind=kind,
            namespace=namespace,
            path_prefix=path_prefix,
            exclude_test_sources=exclude_tests,
            limit=cap + 1,
            offset=offset,
        )
    truncated = len(rows) > cap
    # A cut or later page may hide a newer redefinition: it names no latest (403 review).
    whole = not truncated and offset == 0
    page, held = _one_definition_first(
        rows[:cap], every_version=whole, precedence=declared_precedence(store)
    )
    results = _suppress_redundant_file_hits(
        [_hit(row, store=store, detail_level=detail_level) for row in page]
    )
    for hit in results:
        if hit["qname"] in held:  # per row: a page can hold several names (394 review)
            hit[AMBIGUITY_FIELD] = held[str(hit["qname"])]
    if status == "stale":
        _mark_source_stale(results, guard)
    if truncated or offset > 0:
        total_count = store.count_search_nodes(
            query,
            kind=kind,
            namespace=namespace,
            path_prefix=path_prefix,
            exclude_test_sources=exclude_tests,
        )
        truncated = offset + len(results) < total_count
    else:
        total_count = len(results)
    if status == "stale" and total_count == 0:
        # A name search never refuses (388): nothing vouched for this miss; the residue says why.
        reason: NavReason = REASON_INDEX_BEHIND
    elif total_count == 0:
        # Page emptiness ≠ answer emptiness once offset can walk past the end (057).
        reason = (
            REASON_SUBJECT_FILE_CHECKED if residue > 0 else REASON_NO_MATCHES
        )
    elif offset == 0 and not any(_direct(query, row) for row in rows[:cap]):
        # First page holds only substring/trigram near-misses — not a confident hit (167).
        reason = REASON_SUBSTRING_MATCH
    elif offset == 0 and any(_exact_or_prefix(query, row) for row in rows[:cap]):
        reason = REASON_OK
    elif (
        offset == 0
        and contract.MEMBER_SEPARATOR not in query
        and contract.member_separator_variant(query) is not None
    ):
        # Direct only via Class.method → Class::method (293); keep 249's near-miss vocabulary.
        reason = REASON_SEPARATOR_NORMALISED
    else:
        reason = REASON_OK
    # Empty no_matches only: retry with last sep spelled as MEMBER_SEPARATOR (249).
    if reason == REASON_NO_MATCHES and offset == 0:
        alt = contract.member_separator_variant(query)
        if alt is not None:
            alt_rows = store.search_nodes(
                alt,
                kind=kind,
                namespace=namespace,
                path_prefix=path_prefix,
                exclude_test_sources=exclude_tests,
                limit=cap + 1,
                offset=0,
            )
            if alt_rows:
                # The retry answers from the same graph, so it owes the same freshness verdict as
                # the direct spelling — a misspelled separator must not out-answer a correct one.
                alt_status = guard.ensure_paths([str(row["file_path"]) for row in alt_rows[:cap]])
                if alt_status == "repaired":
                    alt_rows = store.search_nodes(
                        alt,
                        kind=kind,
                        namespace=namespace,
                        path_prefix=path_prefix,
                        exclude_test_sources=exclude_tests,
                        limit=cap + 1,
                        offset=0,
                    )
                if alt_rows:
                    truncated = len(alt_rows) > cap
                    results = _suppress_redundant_file_hits(
                        [
                            _hit(row, store=store, detail_level=detail_level)
                            for row in alt_rows[:cap]
                        ]
                    )
                    if alt_status == "stale":
                        _mark_source_stale(results, guard)
                    if truncated:
                        total_count = store.count_search_nodes(
                            alt,
                            kind=kind,
                            namespace=namespace,
                            path_prefix=path_prefix,
                            exclude_test_sources=exclude_tests,
                        )
                        truncated = len(results) < total_count
                    else:
                        total_count = len(results)
                    return _Hits(
                        results, truncated, REASON_SEPARATOR_NORMALISED, total_count, residue
                    )
    # Zero-overlap miss: kind filter first (275), then path filter (315), then tokens (253).
    if reason == REASON_NO_MATCHES and offset == 0:
        if kind is not None:
            excluded = _kind_excluded_hits(
                store,
                query,
                kind=kind,
                namespace=namespace,
                path_prefix=path_prefix,
                cap=cap,
            )
            if excluded:
                return _Hits(
                    [], False, REASON_KIND_EXCLUDED, 0, residue,
                    kind_excluded=tuple(excluded),
                )
        if path_prefix is not None:
            excluded_paths = _path_excluded_hits(
                store,
                query,
                kind=kind,
                namespace=namespace,
                path_prefix=path_prefix,
                cap=cap,
            )
            if excluded_paths:
                return _Hits(
                    [],
                    False,
                    REASON_PATH_EXCLUDED,
                    0,
                    residue,
                    path_excluded=tuple(excluded_paths),
                )
        tokens = contract.name_tokens(query)
        if tokens:
            candidates = _token_candidates(
                store, tokens, kind=kind, namespace=namespace, path_prefix=path_prefix
            )
            return _Hits(
                [],
                False,
                REASON_TOKEN_CANDIDATES,
                0,
                residue,
                tuple(candidates),
                did_you_mean=_did_you_mean(
                    store,
                    query,
                    kind=kind,
                    namespace=namespace,
                    path_prefix=path_prefix,
                ),
            )
    from code_atlas.mirror_search import attach_mirror_search_fields

    stamp, indexed = mirrors
    order = attach_mirror_search_fields(results, stamp, indexed, store=store)
    return _Hits(results, truncated, reason, total_count, residue, (), order)


def _overlay_hits(
    hits: _Hits,
    overlay: Overlay,
    query: str,
    *,
    kind: contract.NodeKind | None,
    namespace: str | None,
    path_prefix: str | None,
    exclude_tests: bool = False,
    cap: int,
    offset: int = 0,
    detail_level: DetailLevel,
) -> _Hits:
    """Swap the built rows of every file the worktree changed for that file's worktree symbols.

    Direct matches lead, the 180 band, and ``total_count`` moves by what this page swapped (389).
    """
    kept: list[dict[str, object]] = []
    for row in hits.results:
        rel = str(row.get("file") or "")
        if not overlay.changes(rel):
            kept.append(row)
        elif overlay.unread(rel):
            # The worktree's copy would not parse: keep the built row, flagged, never an absence.
            kept.append({**row, "source_stale": True})
    swapped = len(hits.results) - len(kept)
    needle = query.lower()
    added: list[tuple[bool, dict[str, object]]] = []
    for rel in overlay.differing:
        if path_prefix is not None and not is_under_path_prefix(rel, path_prefix):
            continue
        for node in overlay.nodes(rel):
            apply_test_role([node])
            if exclude_tests and node.get("is_test"):
                continue
            qname, name = str(node.get("qualified_name")), str(node.get("name"))
            if kind is not None and node.get("kind") != kind:
                continue
            if namespace is not None and not qname.lower().startswith(namespace.lower()):
                continue
            direct = is_direct_match(query, name, qname)
            if direct or needle in qname.lower():
                added.append((not direct, _hit(node, detail_level=detail_level)))
    if not added and not swapped and kept == hits.results:
        return hits
    added.sort(key=lambda pair: pair[0])  # stable: direct matches first, file order within
    results = ([hit for _, hit in added] + kept)[offset : offset + cap]
    total = max(hits.total_count - swapped + len(added), len(results))
    reason = hits.reason
    behind = (REASON_NO_MATCHES, REASON_TOKEN_CANDIDATES, REASON_INDEX_BEHIND)
    if (added or kept) and reason in behind:
        reason = REASON_OK
        if hits.reason == REASON_INDEX_BEHIND and not kept and all(n for n, _ in added):
            reason = REASON_SUBSTRING_MATCH  # only near-misses: not a confident hit (167)
    return hits._replace(
        results=results, total_count=total, truncated=total > offset + len(results), reason=reason
    )


def _empty_behind(hits: _Hits) -> bool:
    """A first-page miss the built graph could not vouch for (388)."""
    return hits.reason == REASON_INDEX_BEHIND and hits.total_count == 0


def _drift_hits(
    hits: _Hits,
    drift: Overlay,
    query: str,
    *,
    kind: contract.NodeKind | None,
    namespace: str | None,
    path_prefix: str | None,
    exclude_tests: bool,
    cap: int,
    offset: int,
    detail_level: DetailLevel,
    search_again: Callable[[], _Hits],
) -> _Hits:
    """Answer an empty ``index_behind`` from the index checkout's drifted files, read not stored.

    Rows are the working tree's, HEURISTIC; a miss that read every file is the clean tree's miss;
    a file left unread (cap, adapter failure) keeps ``index_behind`` and says how many (501).
    """
    found = _overlay_hits(
        hits,
        drift,
        query,
        kind=kind,
        namespace=namespace,
        path_prefix=path_prefix,
        exclude_tests=exclude_tests,
        cap=cap,
        offset=offset,
        detail_level=detail_level,
    )
    unread = sum(drift.unread(rel) for rel in drift.differing)
    if found.total_count:
        rows = [{**row, "confidence_tier": HEURISTIC} for row in found.results]
        return found._replace(
            results=rows, other_indexed_files_drifted=0, drifted_files_unread=unread, drift=drift
        )
    if unread:
        return hits._replace(drifted_files_unread=unread)
    again = search_again()
    # Rows from the built graph are not the working tree's: only an empty answer is labelled.
    return again if again.results else again._replace(drift=drift)


def _attach_drift(payload: dict[str, object], hits: _Hits) -> dict[str, object]:
    """Name the files a drift read left unread, and label an answer the working tree decided."""
    if hits.drifted_files_unread > 0:
        payload[DRIFTED_FILES_UNREAD_FIELD] = hits.drifted_files_unread
    if hits.drift is not None:
        hits.drift.label(payload)
    return payload


def _one_definition_first(
    rows: list[Row], *, every_version: bool = True, precedence: tuple[str, ...] = ()
) -> tuple[list[Row], dict[str, str]]:
    """Each qname this page holds twice: the definition that answers leads the rest (394, 403,
    414).

    Returns the reordered page and, per qname the rule held for, why the others do not compete.
    """
    groups: dict[str, list[Row]] = {}
    for row in rows:
        groups.setdefault(str(row["qualified_name"]), []).append(row)
    ordered: dict[str, Iterator[Row]] = {}
    held: dict[str, str] = {}
    for qname, group in groups.items():
        if len(group) > 1:
            first, ambiguity = one_definition_first(
                group, every_version=every_version, precedence=precedence
            )
            if ambiguity is not None:
                ordered[qname] = iter(first)
                held[qname] = ambiguity
    if not ordered:
        return rows, held
    page = [
        next(ordered[str(row["qualified_name"])]) if str(row["qualified_name"]) in ordered else row
        for row in rows
    ]
    return page, held


def _mark_source_stale(results: list[dict[str, object]], guard: FreshnessGuard) -> None:
    """Flag each row whose file drifted past the repair budget — answered, never refused (388)."""
    for row in results:
        if guard.drifted(str(row.get("file") or "")):
            row["source_stale"] = True


def _unvouched(answer: Mapping[str, object]) -> bool:
    """A subject the shared repair budget could not vouch for: a drifted row, or an empty miss."""
    rows = answer.get("results")
    stale_row = isinstance(rows, list) and any(
        isinstance(row, dict) and row.get("source_stale") for row in rows
    )
    return stale_row or answer.get("reason") == REASON_INDEX_BEHIND


def _direct(query: str, row: Mapping[str, object] | Row) -> bool:
    """``store.is_direct_match`` over a row — the predicate the search ordering bands on (R6.7)."""
    return is_direct_match(query, str(row["name"]), str(row["qualified_name"]))


def _exact_or_prefix(query: str, row: Mapping[str, object] | Row) -> bool:
    """167's exact/prefix arm for one row — the predicate itself lives in ``store`` (R6.7)."""
    return is_exact_or_prefix_match(query, str(row["name"]), str(row["qualified_name"]))


def _single_payload(
    hits: _Hits,
    *,
    detail_level: str,
    db_path: str,
    index_root: str,
    cap: int,
    limit_clamped: bool,
    answered_about_ref: str | None = None,
) -> dict[str, object]:
    """The one-subject answer, unchanged by 101 — pinned byte-for-byte by its own test."""
    payload = list_result(
        hits.results,
        detail_level=detail_level,
        db_path=db_path,
        index_root=index_root,
        truncated=hits.truncated,
        reason=hits.reason,
        total_count=hits.total_count,
        answered_about_ref=answered_about_ref,
    )
    # Empty + unverified (multi-dirty miss) — point at path-named tools (073), name the drift.
    if hits.reason == REASON_INDEX_BEHIND and hits.total_count == 0:
        if hits.other_indexed_files_drifted > 0:
            payload["other_indexed_files_drifted"] = hits.other_indexed_files_drifted
        return attach_try_instead(payload, TRY_INSTEAD_FILE_OUTLINE)
    if hits.reason == REASON_KIND_EXCLUDED:
        payload["kind_excluded"] = list(hits.kind_excluded)
        return payload
    if hits.reason == REASON_PATH_EXCLUDED:
        payload["path_excluded"] = list(hits.path_excluded)
        return payload
    # Near-miss (245) vs truncated-but-hit (326) — different findings, different hints.
    # Other truncated reasons keep today's NARROW_BY_QNAME attach (061).
    if _is_near_miss_page(hits):
        hint = (
            TRY_INSTEAD_HINT_MEMBER_SEPARATOR
            if hits.reason == REASON_SEPARATOR_NORMALISED
            else TRY_INSTEAD_HINT_NARROW_BY_QNAME
        )
        attach_try_instead(payload, TRY_INSTEAD_FILE_OUTLINE, hint)
    elif _is_truncated_direct_page(hits):
        attach_try_instead(payload, TRY_INSTEAD_SEARCH_SYMBOL, TRY_INSTEAD_HINT_NARROW_BY_FILTER)
    elif hits.truncated and hits.total_count > len(hits.results):
        attach_try_instead(
            payload, TRY_INSTEAD_FILE_OUTLINE, TRY_INSTEAD_HINT_NARROW_BY_QNAME
        )
    elif hits.reason == REASON_TOKEN_CANDIDATES:
        payload["candidates"] = list(hits.candidates)
        if hits.did_you_mean:
            payload["did_you_mean"] = list(hits.did_you_mean)
        attach_try_instead(payload, TRY_INSTEAD_SEARCH_SYMBOL, _miss_hint(hits))
    attach_limit_capped(payload, cap=cap, clamped=limit_clamped)
    if hits.other_indexed_files_drifted > 0:
        payload["other_indexed_files_drifted"] = hits.other_indexed_files_drifted
    if hits.search_order is not None:
        from code_atlas.mirror_search import SEARCH_ORDER_FIELD

        payload[SEARCH_ORDER_FIELD] = hits.search_order
    return payload


def _batch_answer(query: str, hits: _Hits) -> dict[str, object]:
    """One entry of ``subjects`` — its route stays inside it, never on the envelope (101)."""
    answer = subject_answer(
        query,
        hits.results,
        truncated=hits.truncated,
        reason=hits.reason,
        total_count=hits.total_count,
    )
    if _unvouched(answer):
        # Shared budget ran out: single-subject retry is the progress route (275 / R5.4).
        answer[RETRY_AS_FIELD] = RETRY_AS_QUERY
        attach_try_instead(answer, None, TRY_INSTEAD_HINT_SINGLE_SUBJECT_REPAIR)
    elif hits.reason == REASON_KIND_EXCLUDED:
        answer["kind_excluded"] = list(hits.kind_excluded)
    elif hits.reason == REASON_PATH_EXCLUDED:
        answer["path_excluded"] = list(hits.path_excluded)
    elif _is_near_miss_page(hits):
        hint = (
            TRY_INSTEAD_HINT_MEMBER_SEPARATOR
            if hits.reason == REASON_SEPARATOR_NORMALISED
            else TRY_INSTEAD_HINT_NARROW_BY_QNAME
        )
        attach_try_instead(answer, TRY_INSTEAD_FILE_OUTLINE, hint)
    elif _is_truncated_direct_page(hits):
        attach_try_instead(answer, TRY_INSTEAD_SEARCH_SYMBOL, TRY_INSTEAD_HINT_NARROW_BY_FILTER)
    elif hits.truncated and hits.total_count > len(hits.results):
        attach_try_instead(
            answer, TRY_INSTEAD_FILE_OUTLINE, TRY_INSTEAD_HINT_NARROW_BY_QNAME
        )
    elif hits.reason == REASON_TOKEN_CANDIDATES:
        answer["candidates"] = list(hits.candidates)
        if hits.did_you_mean:
            answer["did_you_mean"] = list(hits.did_you_mean)
        attach_try_instead(answer, TRY_INSTEAD_SEARCH_SYMBOL, _miss_hint(hits))
    if hits.other_indexed_files_drifted > 0:
        answer["other_indexed_files_drifted"] = hits.other_indexed_files_drifted
    if hits.search_order is not None:
        from code_atlas.mirror_search import SEARCH_ORDER_FIELD

        answer[SEARCH_ORDER_FIELD] = hits.search_order
    return answer


def _attach_mixed_repair_budget(
    payload: dict[str, object], answers: list[dict[str, object]]
) -> None:
    """Flag a sweep that mixed vouched answers with unvouched ones under one budget (275 / 388)."""
    stale = [str(a["query"]) for a in answers if _unvouched(a)]
    if not stale:
        return
    if not any(a.get("reason") == REASON_OK and not _unvouched(a) for a in answers):
        return
    payload["repair_budget_shared"] = True
    payload["index_stale_subjects"] = stale
    # queries order decides who spends the one reparse (stated, not silent).
    payload["repair_budget_order"] = "queries"


def _kind_excluded_hits(
    store: GraphStore,
    query: str,
    *,
    kind: contract.NodeKind,
    namespace: str | None,
    path_prefix: str | None,
    cap: int,
) -> list[str]:
    """Exact-name kinds present without the filter that the kind= filter dropped (275)."""
    rows = store.search_nodes(
        query,
        kind=None,
        namespace=namespace,
        path_prefix=path_prefix,
        limit=cap + 1,
        offset=0,
    )
    found = {
        str(row["kind"])
        for row in rows
        if _direct(query, row) and str(row["kind"]) != kind
    }
    return sorted(found)


def _path_excluded_hits(
    store: GraphStore,
    query: str,
    *,
    kind: contract.NodeKind | None,
    namespace: str | None,
    path_prefix: str,
    cap: int,
) -> list[str]:
    """Exact-name file paths present without path_prefix that the filter dropped (315)."""
    rows = store.search_nodes(
        query, kind=kind, namespace=namespace, path_prefix=None, limit=cap + 1, offset=0
    )
    found = {
        str(row["file_path"])
        for row in rows
        if _direct(query, row) and not is_under_path_prefix(str(row["file_path"]), path_prefix)
    }
    return sorted(found)


def _is_near_miss_page(hits: _Hits) -> bool:
    """True when reason itself is a near-miss (245/249) — not merely truncated."""
    return hits.reason in (REASON_SUBSTRING_MATCH, REASON_SEPARATOR_NORMALISED)


def _is_truncated_direct_page(hits: _Hits) -> bool:
    """True when a direct-hit page still overflows the cap (326) — not a near-miss."""
    return (
        hits.reason == REASON_OK
        and hits.truncated
        and hits.total_count > len(hits.results)
    )


def _token_candidates(
    store: GraphStore,
    tokens: tuple[str, ...],
    *,
    kind: contract.NodeKind | None,
    namespace: str | None,
    path_prefix: str | None,
) -> list[dict[str, object]]:
    """Rank declared symbols by how many query tokens they carry; bound by TOKEN_CANDIDATE_K."""
    # Over-fetch per token so a symbol carrying two tokens can outrank single-token noise.
    per_token = contract.TOKEN_CANDIDATE_K * 2
    scored: dict[str, tuple[int, str, str, str, str, tuple[str, ...]]] = {}
    for token in tokens:
        rows = store.search_nodes(
            token,
            kind=kind,
            namespace=namespace,
            path_prefix=path_prefix,
            limit=per_token,
            offset=0,
        )
        for row in rows:
            if str(row["kind"]) == "File":
                continue
            qname = str(row["qualified_name"])
            name = str(row["name"])
            hay = f"{name} {qname}".casefold()
            matched = tuple(t for t in tokens if t in hay)
            if not matched:
                continue
            score = len(matched)
            prev = scored.get(qname)
            if prev is None or score > prev[0]:
                scored[qname] = (
                    score,
                    name.casefold(),
                    name,
                    qname,
                    str(row["kind"]),
                    matched,
                )
    ordered = sorted(scored.values(), key=lambda row: (-row[0], row[1], row[3]))
    out: list[dict[str, object]] = []
    for _score, _sort, name, qname, kind_s, matched in ordered[: contract.TOKEN_CANDIDATE_K]:
        # Keys assigned via subscript so the dict literal does not re-list NODE_FIELDS (R3.2).
        cand: dict[str, object] = {"qname": qname, "matched_tokens": list(matched)}
        cand["name"] = name
        cand["kind"] = kind_s
        out.append(cand)
    return out


def _miss_hint(hits: _Hits) -> str:
    """The zero-overlap miss's hint names only a list the answer actually carries (378)."""
    if hits.candidates:
        return TRY_INSTEAD_HINT_TOKEN_CANDIDATES
    if hits.did_you_mean:
        return TRY_INSTEAD_HINT_DID_YOU_MEAN
    return TRY_INSTEAD_HINT_TOKEN_CANDIDATES_NONE


def _did_you_mean(
    store: GraphStore,
    query: str,
    *,
    kind: contract.NodeKind | None,
    namespace: str | None,
    path_prefix: str | None,
) -> tuple[dict[str, object], ...]:
    """Names a typo away from the query (378) — beside ``results``, never in them (R5.6).

    Independent of ``candidates``: a name may sit in both, since a shared word and a near
    spelling are different evidence.
    """
    rows = store.edit_distance_names(
        query,
        kind=kind,
        namespace=namespace,
        path_prefix=path_prefix,
        limit=contract.TOKEN_CANDIDATE_K,
    )
    out: list[dict[str, object]] = []
    for row in rows:
        # Keys assigned via subscript so the dict literal does not re-list NODE_FIELDS (R3.2).
        suggestion: dict[str, object] = {"qname": row["qualified_name"]}
        suggestion["name"] = row["name"]
        suggestion["kind"] = row["kind"]
        suggestion["edit_distance"] = row["edit_distance"]
        out.append(suggestion)
    return tuple(out)


def _suppress_redundant_file_hits(
    results: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Drop File rows that only restate a Class's declaring file in this page (061)."""
    class_files = {r["file"] for r in results if r.get("kind") == "Class"}
    if not class_files:
        return results
    return [
        row
        for row in results
        if not (row.get("kind") == "File" and row.get("file") in class_files)
    ]


def _hit(
    row: Mapping[str, object] | Row,
    *,
    store: GraphStore | None = None,
    detail_level: DetailLevel = "standard",
) -> dict[str, object]:
    hit: dict[str, object] = {}
    hit["qname"] = row["qualified_name"]
    hit["kind"] = row["kind"]
    hit["file"] = row["file_path"]
    hit["line"] = row["line_start"]
    if is_stub(row.get("extra")):
        hit[contract.STUB_FLAG] = True
    if detail_level != "minimal":
        # The role `impact` rows carry, from the same stored field (313); absent = production.
        source = stored_test_source(1 if row.get("is_test") else 0, str(row["file_path"]))
        if source is not None:
            hit["test_role_source"] = source
    # Kind-scoped (061): only Column at standard; read existing REFERENCES edges (239).
    if (
        store is not None
        and detail_level != "minimal"
        and row["kind"] == "Column"
    ):
        resolved, unresolved = _column_reference_targets(store, str(row["qualified_name"]))
        if resolved:
            hit["references"] = resolved
        if unresolved:
            hit["references_unresolved"] = unresolved
    if store is not None and detail_level != "minimal" and row["kind"] in _ALTERED_KINDS:
        hit.update(_altered_by(store, str(row["qualified_name"])))
    if store is not None and detail_level != "minimal" and row["kind"] in contract.TYPE_KINDS:
        named = aliases(store, str(row["qualified_name"]))
        if named:
            hit[ALIASES_FIELD] = named  # either name names the other (394)
    return hit


def _altered_by(store: GraphStore, qname: str) -> dict[str, object]:
    """Files whose DDL changes ``qname``, one field per tier — ``altered_by`` is RESOLVED (321).

    A name read out of an executed string is ``altered_by_dynamic``: never signed like a literal
    ``ALTER`` (R5.6). Omitted when empty (061); a capped walk says so rather than stopping short.
    """
    rows = store.edges_by_target(qname, kinds=(contract.ALTERS,), limit=_ALTERED_BY_CAP + 1)
    by_tier: dict[str, set[tuple[str, int]]] = {}
    for edge in rows[:_ALTERED_BY_CAP]:
        site = (str(edge["file_path"]), int(str(edge["line"])))
        by_tier.setdefault(str(edge["confidence_tier"]), set()).add(site)
    fields: dict[str, object] = {}
    for tier in contract.CONFIDENCE_TIERS:
        if tier in by_tier:
            key = "altered_by" if tier == _RESOLVED else f"altered_by_{tier.lower()}"
            fields[key] = [{"file": f, "line": n} for f, n in sorted(by_tier[tier])]
    if len(rows) > _ALTERED_BY_CAP:
        fields["altered_by_truncated"] = True
    return fields


def _column_reference_targets(store: GraphStore, qname: str) -> tuple[list[str], list[str]]:
    """Stable, deduped ``REFERENCES`` targets split by tier — resolved columns, then table-only.

    A column-list-omitted FK can only name the table, so signing it as a resolved target would
    attest past what the payload can tell apart (R5.6).
    """
    resolved: set[str] = set()
    unresolved: set[str] = set()
    for edge in store.edges_by_source(qname, kinds=("REFERENCES",), limit=32):
        target = edge["target_qname"] or edge["target_raw"]
        if not target:
            continue
        bucket = resolved if edge["confidence_tier"] == _RESOLVED else unresolved
        bucket.add(str(target))
    return sorted(resolved), sorted(unresolved)
