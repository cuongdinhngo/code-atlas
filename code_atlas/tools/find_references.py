"""``find_references`` — resolved edges targeting a qname (§12)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from code_atlas import curated_beside, records
from code_atlas.config import Config, clamp_limit
from code_atlas.contract import (
    BARE_SUBJECT_KINDS,
    CALLER_KINDS,
    COLUMN_KIND,
    CONTAINS,
    DELETES,
    EDGE_KINDS,
    READS,
    RULE_FLAG,
    TABLE_KIND,
    TYPE_KINDS,
    UNMODELLED_REFERENCE_KINDS,
    WRITES,
    inbound_kinds_for,
)
from code_atlas.overlay import active_overlay, overlay_inbound
from code_atlas.ref_check import require_caller_root
from code_atlas.store import GraphStore, Row
from code_atlas.symbol_role import aggregate_test_count_source, stored_test_source
from code_atlas.tools import call_site, claim
from code_atlas.tools.coverage import (
    attach_coverage_note,
    coverage_gap,
    covered_languages,
    cross_language_census_has_edges,
    cross_language_relation_unmodelled,
    relation_unmodelled_for_language,
)
from code_atlas.tools.freshness import (
    finalize_subject_checked_miss,
    label_behind,
    read_subject,
)
from code_atlas.tools.nav_result import (
    CAVEAT_ALL_HITS_DYNAMIC,
    CAVEAT_CROSS_LANGUAGE_UNMODELLED,
    CAVEAT_READS_EMITTERS_ONLY,
    CAVEAT_SIBLING_DEFINITIONS,
    CAVEAT_WRITES_EMITTERS_ONLY,
    REASON_INDEX_STALE,
    REASON_NO_MATCHES,
    REASON_NO_SUCH_SYMBOL,
    REASON_RELATION_UNMODELLED_FOR_LANGUAGE,
    REASON_VIA_MEMBERS,
    RESOLVED_FROM,
    RESOLVED_FROM_BARE,
    TRY_INSTEAD_FILE_OUTLINE,
    TRY_INSTEAD_HINT_METHOD_QNAME,
    TRY_INSTEAD_HINT_RELATION_UNMODELLED_FOR_LANGUAGE,
    TRY_INSTEAD_SEARCH_SYMBOL,
    answered_about_ref_for,
    apply_empty_inbound_honesty,
    attach_ambiguous_definitions,
    attach_authoritative_caveats,
    attach_coverage_edge_route,
    attach_cross_language_census,
    attach_limit_capped,
    attach_resolved_qname,
    attach_result_subtrees,
    attach_rules_stale,
    attach_serve_behind_route,
    attach_sibling_definitions,
    attach_try_instead,
    bare_subject,
    classify_missing_subject,
    definition_sites,
    edge_hit,
    empty_nav,
    escalate_zero_production,
    has_rule_hit,
    member_spellings,
    nav_result,
    relation_reason,
    require_path_prefix,
    require_records_filter,
    shape_bare_ambiguous,
    shape_exact_miss,
    sibling_definition_rows,
    unique_repoint,
)
from code_atlas.tools.unread_sql import procedure_gaps, table_gaps

NAME = "find_references"

DetailLevel = Literal["minimal", "standard"]

QUESTION = "references"
# ``authoritative: false`` (every hit DYNAMIC) is the caveat this answer can lose to a bare count.
CLAIM_CARRY = ("authoritative",)
# CONTAINS walk for the class-level caller union (252). Same order of magnitude as Table CONTAINS.
_MEMBER_WALK = 10_000
# Definitions read per rule-row source; a full read could hide a second file, so it places none.
_PLACE_SCAN = 8
_UNION_SUBJECT_KINDS = frozenset({"Class"})
UNLINKED_WRITES_COUNT = "unlinked_writes_count"
UNLINKED_READS_COUNT = "unlinked_reads_count"
# A column's readers the statements could not name: they read its table, no column of it (410).
COLUMN_READS_UNKNOWN = "column_reads_unknown"
COLUMN_READS_UNKNOWN_FILES = "column_reads_unknown_files"
COLUMN_READS_UNKNOWN_FILE_COUNT = "column_reads_unknown_file_count"
# A Column answer without ``kinds`` holds its writers only; this says so and how to ask (520).
READERS_LEFT_OUT = "readers_left_out"
READERS_LEFT_OUT_HINT = 'writers only; pass kinds=["READS"] for the statements reading this column'
# Table → Column CONTAINS walk for the writer-set union (248/278); same ballpark as read_symbol.
_WRITES_CONTAINS_WALK = 10_000


def _writes_answer_is_partial(
    covered: str | None,
    emitted: dict[str, list[str]] | None,
    kind: str = WRITES,
) -> bool:
    """True when a covered language emits no ``kind`` — that half is unmeasured (281 / 390).

    Keys on ``EMITTED_KINDS_BY_LANGUAGE``, never language count: every covered language
    emitting ``WRITES`` means the answer can hold every writer the index models.
    """
    if not covered:
        return False
    langs = [name for name in covered.split(",") if name]
    if not langs:
        return False
    if emitted is None:
        # Unstamped index (pre-186) never measured itself, which is not evidence that every
        # covered language emits WRITES — keep 278's conservative caveat (R5.6).
        return len(langs) >= 2
    emitters = [lang for lang in langs if kind in emitted.get(lang, [])]
    return len(emitters) < len(langs)


def _table_kinds(kinds: list[str] | None) -> tuple[str, ...]:
    """The relations a Table / Column answer lists: its writers unless the caller names others."""
    if kinds is None:
        return (WRITES, DELETES)
    unknown = [kind for kind in kinds if kind not in EDGE_KINDS or kind == CONTAINS]
    if unknown or not kinds:
        raise ValueError(f"kinds must name inbound edge kinds, got {kinds!r}")
    return tuple(dict.fromkeys(kinds))


def _unlinked_counts(
    store: GraphStore, lookup: str, subject_kind: str, kinds: tuple[str, ...]
) -> dict[str, int]:
    """What an asked kind's answer cannot list: unlinked edges still naming the table (215/278/390).

    A Column asked ``READS`` answers with ``_unknown_column_reads`` instead (410).
    """
    table_key = (
        lookup.rsplit("::", 1)[0] if subject_kind == COLUMN_KIND and "::" in lookup else lookup
    )
    counts: dict[str, int] = {}
    if WRITES in kinds:
        counts[UNLINKED_WRITES_COUNT] = store.count_unlinked_relating_to(table_key, kind=WRITES)
    if READS in kinds and subject_kind == TABLE_KIND:
        counts[UNLINKED_READS_COUNT] = store.count_unlinked_relating_to(table_key, kind=READS)
    return counts


def _unknown_column_reads(statements: list[tuple[str, int]], cap: int) -> dict[str, object]:
    """The statements that read the column's table and named no column of it, by file (410/520).

    A ``select *``, or bare names nothing could bind. A statement that named one column and left a
    bare name beside several sources unbound is not counted — a documented limit.
    """
    if not statements:
        return {}
    files: dict[str, list[int]] = {}
    for file, line in statements:
        lines = files.setdefault(file, [])
        if line not in lines:
            lines.append(line)
    listed = [{"file": file, "lines": lines} for file, lines in list(files.items())[:cap]]
    found: dict[str, object] = {
        COLUMN_READS_UNKNOWN: len(statements),
        COLUMN_READS_UNKNOWN_FILES: listed,
    }
    if len(files) > cap:
        found[COLUMN_READS_UNKNOWN_FILE_COUNT] = len(files)
    return found


def _kinds_ignored(kinds: list[str] | None, subject_kind: str | None) -> list[str]:
    """The asked kinds this subject cannot hold: all of them off a Table/Column (390)."""
    if kinds is None or subject_kind is not None:
        return []
    return list(dict.fromkeys(kinds))


def _place_rule_writes(
    store: GraphStore, edges: list[Row], hits: list[dict[str, object]]
) -> None:
    """Give each rule WRITES / DELETES hit the call's ``file`` and ``line`` (517).

    The row keeps the call's line but the bookmark's path, so the file is its source's. A source
    declared in two files, or in none, stays unplaced: the row cannot say which one.
    """
    placed = [
        (hit, edge["line"])
        for edge, hit in zip(edges, hits, strict=True)
        if hit.get(RULE_FLAG) is True and hit["kind"] in (WRITES, DELETES)
    ]
    if not placed:
        return
    sources = sorted({str(hit["qname"]) for hit, _ in placed})
    nodes = store.nodes_by_qualified_names(sources, limit=_PLACE_SCAN)
    for hit, line in placed:
        found = nodes.get(str(hit["qname"]), [])
        files = {str(node["file_path"]) for node in found}
        if len(files) == 1 and len(found) < _PLACE_SCAN:
            hit["file"] = files.pop()
            hit["line"] = line


def _writes_targets(store: GraphStore, lookup: str, subject_kind: str) -> list[str]:
    """Targets whose inbound WRITES form the writer set (278).

    Column: itself. Table: the table plus every Column under CONTAINS — named-column
    WRITES never target the Table qname (SQL adapter), so the union is the wider set.
    """
    if subject_kind != TABLE_KIND:
        return [lookup]
    targets = [lookup]
    seen = {lookup}
    raws: list[str] = []
    for edge in store.edges_by_source(
        lookup, kinds=(CONTAINS,), limit=_WRITES_CONTAINS_WALK
    ):
        raw = str(edge.get("target_raw") or "")
        if raw and raw not in seen:
            seen.add(raw)
            raws.append(raw)
    if not raws:
        return targets
    found = store.nodes_by_qualified_names(raws, kind=COLUMN_KIND, limit=1)
    targets.extend(qname for qname in raws if found.get(qname))
    return targets


def _test_census(store: GraphStore, qname: str) -> tuple[int, int, str | None]:
    """``(production, test, how the test rows were decided)`` over every inbound edge (262).

    One grouped store read, shared by the first fetch and the re-pointed one.
    """
    return _test_census_for(
        store, [qname], kinds=None
    )


def _test_census_for(
    store: GraphStore,
    targets: list[str],
    *,
    kinds: tuple[str, ...] | None,
    by_statement: bool = False,
) -> tuple[int, int, str | None]:
    """Same 262 census over one or more targets (Table∪columns WRITES union — 278).

    ``by_statement`` counts distinct ``(source, file, line)`` for Table subjects (329).
    """
    production = 0
    test = 0
    role_bits: list[tuple[int, str]] = []
    if by_statement:
        rows = store.inbound_write_statement_test_rows(targets, kinds=kinds)
        production = sum(count for is_test, _path, count in rows if not is_test)
        test = sum(count for is_test, _path, count in rows if is_test)
        role_bits.extend((is_test, path) for is_test, path, _count in rows)
    else:
        for target in targets:
            rows = store.inbound_test_rows(target, kinds=kinds)
            production += sum(count for is_test, _path, count in rows if not is_test)
            test += sum(count for is_test, _path, count in rows if is_test)
            role_bits.extend((is_test, path) for is_test, path, _count in rows)
    label = aggregate_test_count_source(
        stored_test_source(is_test, path) for is_test, path in role_bits
    )
    return production, test, label


def _member_caller_union(
    store: GraphStore,
    class_qname: str,
    subject_kind: str,
    *,
    cap: int,
    offset: int,
    path_prefix: str | None = None,
) -> tuple[list[dict[str, object]], int] | None:
    """Page CALLS/NEW that target the class's declared CONTAINS children (252 / 265).

    ``None`` means the union is not available — keep the 065/093 route. An empty
    page with a count is an honest zero (``reason=via_members``), not unmodelled.
    Cost scales with the page: one ``IN`` read, never one walk per member.
    """
    if subject_kind not in _UNION_SUBJECT_KINDS:
        return None
    contains = store.edges_by_source(
        class_qname, kinds=("CONTAINS",), limit=_MEMBER_WALK
    )
    members: list[str] = []
    seen: set[str] = set()
    for edge in contains:
        target = edge.get("target_qname")
        if not target or target in seen:
            continue
        qn = str(target)
        seen.add(qn)
        members.append(qn)
    if not members:
        return None
    total = store.count_edges_by_targets(
        members, kinds=CALLER_KINDS, path_prefix=path_prefix
    )
    inbound = store.edges_by_targets(
        members,
        kinds=CALLER_KINDS,
        limit=cap,
        offset=offset,
        path_prefix=path_prefix,
    )
    hits: list[dict[str, object]] = []
    for edge in inbound:
        hit = edge_hit(edge)
        hit["via_member"] = str(edge.get("target_qname") or "")
        hits.append(hit)
    return hits, total


def create(config: Config) -> Callable[..., dict[str, object]]:
    """Bind the tool to one repo's configuration."""

    def find_references(
        qname: str,
        detail_level: DetailLevel = "standard",
        include_source: bool = False,
        limit: int | None = None,
        offset: int = 0,
        sign: bool = False,
        serve_behind: bool = False,
        exclude_tests: bool = False,
        path_prefix: str | None = None,
        kinds: list[str] | None = None,
        caller_root: str | None = None,
        records_filter: dict[str, object] | None = None,
    ) -> dict[str, object]:
        """Where is this symbol used across the codebase?

        For calls only use find_callers. Narrow with ``path_prefix``, ``exclude_tests``. For a Table
        or Column, ``kinds`` picks ``WRITES``/``DELETES`` or ``READS``; ``unlinked_*_count`` and
        ``unlinked_*_files`` are uses not linked; read ``joined_sql_files`` and
        ``unknown_table_files`` by hand. ``writes_emitters_only``: zero writers is not proof.
        ``authoritative: false``: every hit is a candidate. ``relationship_not_modelled`` (follow
        ``try_instead``), ``via_members`` and ``index_behind`` mean a zero is not proof of absence.
        ``index_stale`` is a refusal: follow ``try_instead_hint`` or pass ``serve_behind=true``.
        """
        call = claim.call_args(find_references, locals())
        named_root = require_caller_root(config, caller_root)
        table_kinds = _table_kinds(kinds)
        if offset < 0:
            raise ValueError(f"offset must be >= 0, got {offset}")
        path_prefix = require_path_prefix(path_prefix)
        cap, limit_clamped = clamp_limit(limit, config.page_limit)
        if cap < 1:
            raise ValueError(f"limit must be >= 1, got {cap}")
        require_records_filter(config, records_filter)
        if not config.db_path.is_file():
            return empty_nav(
                qname,
                detail_level=detail_level,
                db_path=str(config.db_path),
                index_root=config.index_root,
                answered_about_ref=None,
            )
        staleness: dict[str, object] = {}

        def signed(payload: dict[str, object]) -> dict[str, object]:
            """Attach the claim line, or hand the payload back untouched (task 100)."""
            if not sign:
                return payload
            return claim.sign(
                payload,
                tool=NAME,
                question=QUESTION,
                subject_parts=[qname],
                staleness=staleness,
                call=call,
                carry=CLAIM_CARRY,
            )

        covered: str | None = None
        emitted_kinds: dict[str, list[str]] | None = None
        cross_lang_census: dict[str, object] | None = None
        unlinked_edge_kinds: list[str] = []
        subject_file: str | None = None
        production_count = 0
        test_count = 0
        test_role_label: str | None = None
        unlinked_counts: dict[str, int] = {}
        unknown_reads: dict[str, object] = {}
        unread: dict[str, object] = {}
        table_subject_kind: str | None = None
        writes_subject = False
        writes_kinds: tuple[str, ...] | None = None
        writes_targets: list[str] | None = None
        group_table_writes = False
        unlinked_same_name_sites = 0
        about_ref: str | None = None
        with GraphStore(config.db_path) as store:
            covered = covered_languages(store)
            stamped = store.stamped_unmodelled_resolution_by_language()
            emitted_kinds = store.stamped_emitted_kinds_by_language()
            about_ref = answered_about_ref_for(store)
            stored_records = records.load_selected(
                store.get_meta(records.RECORDS_META_KEY),
                store.get_meta(records.RECORDS_ATTRIBUTES_META_KEY),
                records_filter,
            )
            # A caller in another worktree reads that worktree, not this checkout's drift (389).
            overlay = active_overlay(config, store, named_root)
            read = read_subject(
                config, store, qname, serve_behind=serve_behind, trust_built=overlay is not None
            )
            staleness, behind_dirty = read.staleness, read.dirty_paths
            guard, freshness = read.guard, read.freshness
            if read.refuse:
                refused = nav_result(
                    qname,
                    [],
                    detail_level=detail_level,
                    db_path=str(config.db_path),
                    index_root=config.index_root,
                    truncated=False,
                    reason=REASON_INDEX_STALE,
                    total_count=0,
                    answered_about_ref=about_ref,
                )
                held = [qname]
                refused |= curated_beside.beside(
                    config,
                    lambda: curated_beside.sites_of(store, held, config.page_limit),
                    named_root,
                )
                if not read.serve_behind:
                    return signed(attach_serve_behind_route(refused, tool=NAME, call=call))
                return signed(attach_try_instead(refused, TRY_INSTEAD_FILE_OUTLINE))
            subject_unrepaired = read.unrepaired
            asked = qname
            lookup = qname
            production_count, test_count, test_role_label = _test_census(store, lookup)
            total_count = store.count_edges_by_target(
                lookup, exclude_test_sources=exclude_tests, path_prefix=path_prefix)
            # Widen the existing indexed-check fetch to surface every definition site (task 070).
            nodes = store.nodes_by_qualified_name(lookup, limit=config.page_limit)
            indexed = bool(nodes)
            if indexed and str(nodes[0]["kind"]) in (TABLE_KIND, COLUMN_KIND):
                # Mutation set — WRITES + DELETES; Table unions CONTAINS columns (278/328).
                writes_subject = True
                writes_kinds = table_kinds
                subject_kind = str(nodes[0]["kind"])
                writes_targets = _writes_targets(store, lookup, subject_kind)
                group_table_writes = subject_kind == TABLE_KIND
                if group_table_writes:
                    total_count = store.count_write_statements_by_targets(
                        writes_targets,
                        kinds=writes_kinds,
                        exclude_test_sources=exclude_tests,
                        path_prefix=path_prefix,
                    )
                    production_count, test_count, test_role_label = _test_census_for(
                        store, writes_targets, kinds=writes_kinds, by_statement=True
                    )
                else:
                    total_count = store.count_edges_by_targets(
                        writes_targets,
                        kinds=writes_kinds,
                        exclude_test_sources=exclude_tests, path_prefix=path_prefix)
                    production_count, test_count, test_role_label = _test_census_for(
                        store, writes_targets, kinds=writes_kinds
                    )
                table_subject_kind = subject_kind
                unlinked_counts = _unlinked_counts(store, lookup, subject_kind, table_kinds)
            from_bare = False
            if total_count == 0 and not indexed and not read.removed:
                # Under-qualified, untracked, or a genuine absence (075/076/092/122).
                resolution = classify_missing_subject(
                    store, asked, limit=config.page_limit
                )
                repointed = unique_repoint(resolution)
                bare_sites: list[dict[str, object]] = []
                if repointed is None and resolution.status == "ambiguous":
                    repointed, bare_sites = bare_subject(
                        store, asked, kinds=BARE_SUBJECT_KINDS, limit=config.page_limit
                    )
                    from_bare = repointed is not None
                if repointed is None:
                    miss = nav_result(
                        asked,
                        [],
                        detail_level=detail_level,
                        db_path=str(config.db_path),
                        index_root=config.index_root,
                        truncated=False,
                        reason=REASON_NO_SUCH_SYMBOL,
                        total_count=0,
                        answered_about_ref=about_ref,
                    )
                    shaped = shape_exact_miss(miss, resolution)
                    if bare_sites:
                        shape_bare_ambiguous(shaped, bare_sites)
                    finalize_subject_checked_miss(shaped, guard, staleness)
                    attach_coverage_edge_route(
                        shaped,
                        stamped,
                        has_coverage_gap=bool(coverage_gap(config)),
                        detail_level=detail_level,
                    )
                    return signed(
                        attach_coverage_note(
                            shaped, config, covered,
                            detail_level=detail_level,
                        )
                    )
                lookup = repointed
                production_count, test_count, test_role_label = _test_census(store, lookup)
                nodes = store.nodes_by_qualified_name(lookup, limit=config.page_limit)
                indexed = bool(nodes)
                if indexed and str(nodes[0]["kind"]) in (TABLE_KIND, COLUMN_KIND):
                    writes_subject = True
                    writes_kinds = table_kinds
                    subject_kind = str(nodes[0]["kind"])
                    writes_targets = _writes_targets(store, lookup, subject_kind)
                    group_table_writes = subject_kind == TABLE_KIND
                    table_subject_kind = subject_kind
                    unlinked_counts = _unlinked_counts(store, lookup, subject_kind, table_kinds)
                    production_count, test_count, test_role_label = _test_census_for(
                        store,
                        writes_targets,
                        kinds=writes_kinds,
                        by_statement=group_table_writes,
                    )
                if writes_targets is not None:
                    if group_table_writes:
                        total_count = store.count_write_statements_by_targets(
                            writes_targets,
                            kinds=writes_kinds,
                            exclude_test_sources=exclude_tests,
                            path_prefix=path_prefix,
                        )
                    else:
                        total_count = store.count_edges_by_targets(
                            writes_targets,
                            kinds=writes_kinds,
                            exclude_test_sources=exclude_tests, path_prefix=path_prefix)
                else:
                    total_count = store.count_edges_by_target(
                        lookup,
                        kinds=writes_kinds,
                        exclude_test_sources=exclude_tests, path_prefix=path_prefix)
            # A same-named definition under another qname makes this count a partition (168).
            # One bounded query, keyed on the subject's own kind — 054's rule, not a constant.
            sibling_sites: list[dict[str, object]] = []
            # The subject's own file is what "near" is measured against (171).
            subject_file = str(nodes[0]["file_path"]) if nodes else None
            if indexed and subject_file is not None:
                # Language-scope, not hit-count (238). Same predicate as find_callers.
                cross_lang_census = cross_language_relation_unmodelled(
                    store, file_path=subject_file
                )
            if indexed and nodes:
                sibling_sites = definition_sites(
                    sibling_definition_rows(
                        store,
                        bare_name=str(nodes[0]["name"]),
                        kind=str(nodes[0]["kind"]),
                        lookup=lookup,
                        limit=config.page_limit,
                    )
                )
            if writes_targets is not None:
                if group_table_writes:
                    edges = store.write_statements_by_targets(
                        writes_targets,
                        kinds=writes_kinds,
                        limit=cap,
                        offset=offset,
                        exclude_test_sources=exclude_tests,
                        path_prefix=path_prefix,
                    )
                else:
                    edges = store.edges_by_targets(
                        writes_targets,
                        kinds=writes_kinds,
                        limit=cap,
                        offset=offset,
                        exclude_test_sources=exclude_tests, path_prefix=path_prefix)
            else:
                edges = store.edges_by_target(
                    lookup,
                    kinds=writes_kinds,
                    limit=cap,
                    offset=offset,
                    exclude_test_sources=exclude_tests, path_prefix=path_prefix)
            results = []
            for edge in edges:
                hit = edge_hit(edge)
                cols = edge.get("columns") if group_table_writes else None
                if isinstance(cols, list) and cols:
                    hit["columns"] = cols
                results.append(hit)
            _place_rule_writes(store, edges, results)
            if table_subject_kind == COLUMN_KIND and READS in table_kinds:
                unknown_reads = _unknown_column_reads(
                    store.reads_naming_no_column(
                        lookup.rsplit("::", 1)[0],
                        exclude_test_sources=exclude_tests,
                        path_prefix=path_prefix,
                    ),
                    cap,
                )
            if table_subject_kind is not None:
                unread = table_gaps(
                    store,
                    lookup,
                    table_subject_kind,
                    table_kinds,
                    cap=cap,
                    exclude_tests=exclude_tests,
                    path_prefix=path_prefix,
                )
            elif nodes:
                unread = procedure_gaps(
                    store,
                    str(nodes[0]["kind"]),
                    str(nodes[0]["file_path"]),
                    cap=cap,
                    exclude_tests=exclude_tests,
                    path_prefix=path_prefix,
                )
            # Skewed page 1 hides other subtrees — advertise the full spread (task 067).
            subtrees = (
                store.edge_subtrees_by_target(lookup, path_prefix=path_prefix)
                if writes_targets is None and offset + len(results) < total_count
                else {}
            )
            if include_source:
                call_site.annotate(config.root, store, results)
            reason = relation_reason(hit_total=total_count, symbol_indexed=indexed)
            try_instead: str | None = None
            try_instead_hint: str | None = None
            # Empty + unlinked inbound ⇒ not a genuine zero (065/255/264). Arms in order:
            # REFERENCES/IMPORTS with bare name (065); language census (232); then the shared
            # predicate over INBOUND_KINDS_BY_SUBJECT at qname only (255/264). Every upgrade to
            # relationship_not_modelled goes through apply_empty_inbound_honesty.
            if reason == REASON_NO_MATCHES and nodes:
                name = str(nodes[0]["name"])
                subject_kind = str(nodes[0]["kind"])
                reason, unlinked_edge_kinds = apply_empty_inbound_honesty(
                    reason,
                    store,
                    subject_kind=subject_kind,
                    raws=(lookup, name),
                    kinds=UNMODELLED_REFERENCE_KINDS,
                )
                if (
                    reason == REASON_NO_MATCHES
                    and not relation_unmodelled_for_language(
                        store, file_path=str(nodes[0]["file_path"]), kinds=("REFERENCES",)
                    )
                ):
                    reason, unlinked_edge_kinds = apply_empty_inbound_honesty(
                        reason,
                        store,
                        subject_kind=subject_kind,
                        raws=member_spellings(store, lookup),
                    )
                if unlinked_edge_kinds:
                    union = _member_caller_union(
                        store,
                        lookup,
                        subject_kind,
                        cap=cap,
                        offset=offset,
                        path_prefix=path_prefix,
                    )
                    if union is not None:
                        results, total_count = union
                        reason = REASON_VIA_MEMBERS
                        subtrees = {}
                        if include_source:
                            call_site.annotate(config.root, store, results)
                    else:
                        # Type-shaped subjects still route to search_symbol for member qnames
                        # (093). Other kinds get the relation hint, never a self-loop tool name.
                        if subject_kind in TYPE_KINDS:
                            try_instead = TRY_INSTEAD_SEARCH_SYMBOL
                            try_instead_hint = TRY_INSTEAD_HINT_METHOD_QNAME
                        else:
                            try_instead_hint = TRY_INSTEAD_HINT_RELATION_UNMODELLED_FOR_LANGUAGE
                elif relation_unmodelled_for_language(
                    store, file_path=str(nodes[0]["file_path"]), kinds=("REFERENCES",)
                ):
                    # Per-kind (232): IMPORTS in the set must not mask a never-emitted REFERENCES.
                    reason = REASON_RELATION_UNMODELLED_FOR_LANGUAGE
                    try_instead_hint = TRY_INSTEAD_HINT_RELATION_UNMODELLED_FOR_LANGUAGE
            if production_count == 0 and indexed and nodes:
                name = str(nodes[0]["name"])
                subject_kind = str(nodes[0]["kind"])
                unlinked_same_name_sites = store.count_unlinked_by_target_raw(
                    (lookup, name), kinds=inbound_kinds_for(subject_kind)
                )
                reason = escalate_zero_production(
                    reason,
                    production_count=production_count,
                    unlinked_same_name_sites=unlinked_same_name_sites,
                )
                if (
                    reason == REASON_RELATION_UNMODELLED_FOR_LANGUAGE
                    and try_instead_hint is None
                ):
                    try_instead_hint = TRY_INSTEAD_HINT_RELATION_UNMODELLED_FOR_LANGUAGE
            written_down = curated_beside.beside(
                config, lambda: [curated_beside.site_of(store, node) for node in nodes], named_root
            )
        truncated = offset + len(results) < total_count
        result = nav_result(
            qname,
            results,
            detail_level=detail_level,
            db_path=str(config.db_path),
            index_root=config.index_root,
            truncated=truncated,
            reason=reason,
            total_count=total_count,
            answered_about_ref=about_ref,
        )
        if unlinked_edge_kinds:
            # Names the unmeasured relation(s) — not hits (R5.6 / 255 AC1).
            result["unlinked_edge_kinds"] = unlinked_edge_kinds
        for key, count in unlinked_counts.items():
            if count:
                # Bounded incompleteness the graph can name (215/278/390) — a count, not a bool.
                result[key] = count
        result.update(unknown_reads)
        result.update(unread)
        if table_subject_kind == COLUMN_KIND and kinds is None:
            result[READERS_LEFT_OUT] = READERS_LEFT_OUT_HINT
        if production_count or test_count:
            # Nothing inbound: 0 + 0 would only restate `total_count` (061).
            result["production_count"] = production_count
            result["test_count"] = test_count
            if test_role_label is not None:
                result["test_role_source"] = test_role_label
        if unlinked_same_name_sites and test_count:
            result["unlinked_same_name_sites"] = unlinked_same_name_sites

        if freshness == "repaired":
            result["subject_refreshed_only"] = True
        attach_result_subtrees(result, subtrees)
        attach_ambiguous_definitions(result, definition_sites(nodes))
        attach_limit_capped(result, cap=cap, clamped=limit_clamped)
        attach_resolved_qname(result, asked=asked, answered=lookup)
        if from_bare:
            result[RESOLVED_FROM] = RESOLVED_FROM_BARE
        caveats: list[str] = []
        if results and all(hit.get("confidence_tier") == "DYNAMIC" for hit in results):
            caveats.append(CAVEAT_ALL_HITS_DYNAMIC)
        if attach_sibling_definitions(result, sibling_sites, subject_file=subject_file):
            caveats.append(CAVEAT_SIBLING_DEFINITIONS)
        if (
            cross_lang_census is not None
            and total_count > 0
            and cross_language_census_has_edges(cross_lang_census)
        ):
            # 238 hit-path caveat, narrowed by 276: empty census stays on status, not every hit.
            attach_cross_language_census(result, cross_lang_census)
            caveats.append(CAVEAT_CROSS_LANGUAGE_UNMODELLED)
        if writes_subject and WRITES in table_kinds and _writes_answer_is_partial(
            covered, emitted_kinds
        ):
            # Emitters-only half — non-emitting covered languages stay unmeasured (§19 / 281).
            caveats.append(CAVEAT_WRITES_EMITTERS_ONLY)
        if table_subject_kind is not None and READS in table_kinds and _writes_answer_is_partial(
            covered, emitted_kinds, READS
        ):
            caveats.append(CAVEAT_READS_EMITTERS_ONLY)
        attach_authoritative_caveats(result, caveats)
        ignored = _kinds_ignored(kinds, table_subject_kind)
        if ignored:
            result["kinds_ignored"] = ignored  # asked, but this subject cannot hold them (390)
        if overlay is not None:
            labelled = overlay_inbound(
                overlay, result, lookup, None, depth=1, offset=offset
            )
        else:
            labelled = label_behind(
                result,
                subject_path=subject_file,
                revision=staleness or None,
                dirty_paths=behind_dirty,
                subject_unrepaired=subject_unrepaired,
                subject_removed=read.removed,
            )
        labelled = attach_try_instead(labelled, try_instead, try_instead_hint)
        record_rows = records.attached(stored_records or [], [lookup], via=False)
        if record_rows:
            labelled["records"] = record_rows  # declared records on the subject (407)
        labelled.update(written_down)
        if has_rule_hit(results):
            attach_rules_stale(labelled, config)
        elif record_rows:
            attach_rules_stale(labelled, config, relabel=False)  # a side-field: flag only
        attach_coverage_edge_route(
            labelled,
            stamped,
            has_coverage_gap=bool(coverage_gap(config)),
            detail_level=detail_level,
        )
        return signed(
            attach_coverage_note(labelled, config, covered, detail_level=detail_level)
        )

    return find_references
