"""``find_callers`` — who CALLS/NEW a qname, with optional depth (§12)."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping
from pathlib import PurePosixPath
from typing import Literal, NamedTuple

from code_atlas.config import Config, clamp_limit
from code_atlas.contract import (
    ARG_SELECTORS,
    BARE_SUBJECT_KINDS,
    BODY_INHERIT_KINDS,
    CALLABLE_KINDS,
    CALLER_KINDS,
    CONFIDENCE_TIERS,
    CONSTRUCTOR_FLAG,
    MEMBER_SEPARATOR,
    USES_TRAIT,
    ConfidenceTier,
    inbound_kinds_for,
    split_qname,
)
from code_atlas.onboarding.class_diagram import parse_json_field
from code_atlas.overlay import active_overlay, overlay_inbound
from code_atlas.ref_check import require_caller_root
from code_atlas.store import GraphStore, Row
from code_atlas.symbol_role import (
    aggregate_test_count_source,
    stored_test_source,
)
from code_atlas.tools import call_site, claim, through_parent
from code_atlas.tools import end_points as end_point_walk
from code_atlas.tools.coverage import (
    attach_coverage_note,
    coverage_gap,
    covered_languages,
    cross_language_census_has_edges,
    cross_language_relation_unmodelled,
)
from code_atlas.tools.freshness import (
    finalize_subject_checked_miss,
    label_behind,
    read_subject,
)
from code_atlas.tools.nav_result import (
    CAVEAT_ARGS_NOT_CAPTURED,
    CAVEAT_CROSS_LANGUAGE_UNMODELLED,
    CAVEAT_SIBLING_DEFINITIONS,
    CAVEAT_TIER_PARTITION,
    CAVEAT_UNLINKED_SAME_NAME_SITES,
    CROSS_LANGUAGE_UNMEASURED,
    REASON_BARE_NAME_TRUNCATED,
    REASON_CAPABILITY_NOT_CONFIGURED,
    REASON_INDEX_STALE,
    REASON_NO_MATCHES,
    REASON_NO_SUCH_SYMBOL,
    REASON_OK,
    REASON_PROXIMITY_CANDIDATES,
    REASON_RELATION_UNMODELLED_FOR_LANGUAGE,
    RESOLVED_FROM,
    RESOLVED_FROM_BARE,
    TRY_INSTEAD_FILE_OUTLINE,
    TRY_INSTEAD_HINT_RELATION_UNMODELLED_FOR_LANGUAGE,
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
    edge_id,
    empty_nav,
    escalate_zero_production,
    has_rule_hit,
    member_spellings,
    nav_result,
    relation_reason,
    shape_bare_ambiguous,
    shape_exact_miss,
    sibling_definition_rows,
    unique_repoint,
)
from code_atlas.tools.through_parent import NO_SITES, THROUGH_PARENT, Site, Sites
from code_atlas.tools.unread_sql import procedure_gaps

NAME = "find_callers"

# The closed set `arg_is` takes; `tests/test_tool_surface.py` pins it to `ARG_SELECTORS` (428).
ArgSelector = Literal["null", "true", "false", "number", "string", "array", "absent", "dynamic"]
# A bare name answers to its one Function (a stored procedure, say) — 392.
BARE_CALLER_KINDS = tuple(kind for kind in BARE_SUBJECT_KINDS if kind in CALLABLE_KINDS)

DetailLevel = Literal["minimal", "standard"]

QUESTION = "callers"
# Caveats that ride the claim line when present — each omitted when the payload has no such key.
CLAIM_CARRY = (
    "frontier_skipped_non_resolved",
    "unresolved_bare_calls",
    "args_unrecorded",
    "tier_filter",
    "authoritative",
)

# The subject shares a trailing method name with definitions under other qnames — callers reached
# by simple name may bind to a sibling, so this answer is a partition, not the whole (task 165).

_RESOLVED = CONFIDENCE_TIERS[0]
# Cap BFS counting so total_count stays honest-as-a-floor without walking the whole graph.
_COUNT_BUDGET_FACTOR = 10
# How many classes inheriting one constructor the answer folds in (450); a cut is a floor.
_HEIR_CAP = 500


class _CallersOutcome(NamedTuple):
    results: list[dict[str, object]]
    truncated: bool
    total_count: int
    frontier_skipped_non_resolved: int


def create(config: Config) -> Callable[..., dict[str, object]]:
    """Bind the tool to one repo's configuration."""

    def find_callers(
        qname: str,
        depth: int = 1,
        detail_level: DetailLevel = "standard",
        include_source: bool = False,
        arg_position: int | None = None,
        arg_is: ArgSelector | None = None,
        confidence_tier: ConfidenceTier | None = None,
        limit: int | None = None,
        offset: int = 0,
        sign: bool = False,
        serve_behind: bool = False,
        exclude_tests: bool = False,
        arg_name: str | None = None,
        caller_root: str | None = None,
        end_points: bool = False,
    ) -> dict[str, object]:
        """Who calls this function or method? Every call site, with confidence and optional depth.

        Non-call uses: find_references; blast radius: impact. ``depth`` defaults to 1; deeper walks
        expand only RESOLVED hits, so ``total_count`` is a floor. Filter with ``confidence_tier``,
        ``exclude_tests``, or ``arg_position`` + ``arg_is`` (depth 1). ``end_points=true`` returns
        only where the walk up ends (action, page, script), each with its ``path``. ``candidate_of``
        rows are candidates, not callers. ``through_parent`` rows call the method this one
        overrides. ``unresolved_*``, ``unlinked_same_name_sites`` and ``unknown_procedure_files``
        are calls not linked; ``authoritative: false`` says some remain. A non-``ok`` ``reason``
        means the index could not look, not that nobody calls it. ``index_stale`` is a refusal:
        follow ``try_instead_hint`` or pass ``serve_behind=true``.
        """
        call = claim.call_args(find_callers, locals())
        named_root = require_caller_root(config, caller_root)
        if depth < 1:
            raise ValueError(f"depth must be >= 1, got {depth}")
        if offset < 0:
            raise ValueError(f"offset must be >= 0, got {offset}")
        cap, limit_clamped = clamp_limit(limit, config.page_limit)
        if cap < 1:
            raise ValueError(f"limit must be >= 1, got {cap}")
        # exclude_tests at any depth: prune test-role sources inside the walk (313 shape; 332).
        args_at = _args_at(arg_position, arg_is, depth=depth, arg_name=arg_name)
        tier = _confidence_tier(confidence_tier, depth=depth)
        if end_points and (depth != 1 or args_at is not None or tier is not None):
            raise ValueError("end_points walks every depth on sure links: drop the other filters")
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
        unlinked_calls = 0
        unlinked_same_name_sites = 0
        unlinked_beside_hits = 0
        unresolved_receivers = 0
        unread: dict[str, object] = {}
        shared_unlinked: list[str] = []
        shared_honesty_reason = REASON_NO_MATCHES
        unlinked_edge_kinds: list[str] = []
        cross_lang_census: dict[str, object] | None = None
        crossing_named = False
        own_language: str | None = None
        args_capture_absent = False
        proximity_used = False
        subject_file: str | None = None
        test_role_label: str | None = None
        production_count = 0
        test_count = 0
        about_ref: str | None = None
        with GraphStore(config.db_path) as store:
            covered = covered_languages(store)
            stamped = store.stamped_unmodelled_resolution_by_language()
            about_ref = answered_about_ref_for(store)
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
                    depth=depth,
                    frontier_skipped_non_resolved=0,
                    answered_about_ref=about_ref,
                )
                # 274/388: name the call that answers; file_outline cannot fix a stale subject.
                if not read.serve_behind:
                    return signed(attach_serve_behind_route(refused, tool=NAME, call=call))
                return signed(attach_try_instead(refused, TRY_INSTEAD_FILE_OUTLINE))
            subject_unrepaired = read.unrepaired
            top = _end_point_subject(store, qname) if end_points else None
            if top is not None:
                held = store.nodes_by_qualified_name(top, limit=1)
                top_file = str(held[0]["file_path"]) if held else None
                shaped = _end_point_answer(
                    config,
                    store,
                    top,
                    limit=cap,
                    offset=offset,
                    detail_level=detail_level,
                    about_ref=about_ref,
                )
                attach_limit_capped(shaped, cap=cap, clamped=limit_clamped)
                attach_resolved_qname(shaped, asked=qname, answered=top)
                if overlay is not None and overlay.differing:
                    shaped["worktree_files_unread"] = len(overlay.differing)
                    return signed(shaped)
                return signed(
                    label_behind(
                        shaped,
                        subject_path=top_file,
                        revision=staleness or None,
                        dirty_paths=behind_dirty,
                        subject_unrepaired=subject_unrepaired,
                        subject_removed=read.removed,
                    )
                )
            asked = qname
            lookup = qname
            also = _constructed_class(store, lookup)
            above = _above(store, lookup, depth=depth, args_at=args_at)
            outcome = _callers(
                store,
                lookup,
                also_targets=also,
                hops=depth,
                limit=cap,
                offset=offset,
                args_at=args_at,
                confidence_tier=tier,
                exclude_test_sources=exclude_tests,
                above=above,
            )
            # Widen the existing indexed-check fetch to surface every definition site (task 070).
            subject_nodes = store.nodes_by_qualified_name(lookup, limit=config.page_limit)
            indexed = bool(subject_nodes)
            production_count, test_count, test_role_label = _test_census(
                store,
                lookup,
                depth=depth,
                args_at=args_at,
                confidence_tier=tier,
                also_targets=also,
                above=above,
            )
            unrecorded = (
                store.count_edges_without_args(
                    lookup,
                    kinds=CALLER_KINDS,
                    also_targets=(*also, *above.parents),
                    keyword=_by_name(args_at),
                )
                if args_at is not None
                else None
            )
            tier_census = _tier_census(
                store,
                lookup,
                args_at=args_at,
                depth=depth,
                tier=tier,
                indexed=indexed,
                hit_total=outcome.total_count,
                also_targets=also,
                above=above,
            )
            from_bare = False
            if outcome.total_count == 0 and not indexed and not read.removed:
                resolution = classify_missing_subject(
                    store, asked, limit=config.page_limit
                )
                repointed = unique_repoint(resolution)
                bare_sites: list[dict[str, object]] = []
                if repointed is None and resolution.status == "ambiguous":
                    repointed, bare_sites = bare_subject(
                        store,
                        asked,
                        kinds=BARE_CALLER_KINDS,
                        limit=config.page_limit,
                        parts_compete=False,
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
                        depth=depth,
                        frontier_skipped_non_resolved=0,
                        answered_about_ref=about_ref,
                    )
                    # A miss still names what the guard repaired (073) and what it could not judge
                    # (049) — the 092 shortcut must not drop signals the fall-through carried.
                    if freshness == "repaired":
                        miss["subject_refreshed_only"] = True
                    if unrecorded is not None:
                        miss["args_unrecorded"] = unrecorded
                    attach_limit_capped(miss, cap=cap, clamped=limit_clamped)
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
                also = _constructed_class(store, lookup)
                above = _above(store, lookup, depth=depth, args_at=args_at)
                outcome = _callers(
                    store,
                    lookup,
                    also_targets=also,
                    hops=depth,
                    limit=cap,
                    offset=offset,
                    args_at=args_at,
                    confidence_tier=tier,
                    exclude_test_sources=exclude_tests,
                    above=above,
                )
                subject_nodes = store.nodes_by_qualified_name(
                    lookup, limit=config.page_limit
                )
                indexed = bool(subject_nodes)
                production_count, test_count, test_role_label = _test_census(
                    store,
                    lookup,
                    depth=depth,
                    args_at=args_at,
                    confidence_tier=tier,
                    also_targets=also,
                    above=above,
                )
                unrecorded = (
                    store.count_edges_without_args(
                        lookup,
                        kinds=CALLER_KINDS,
                        also_targets=(*also, *above.parents),
                        keyword=_by_name(args_at),
                    )
                    if args_at is not None
                    else None
                )
                tier_census = _tier_census(
                    store,
                    lookup,
                    args_at=args_at,
                    depth=depth,
                    tier=tier,
                    indexed=indexed,
                    hit_total=outcome.total_count,
                    also_targets=also,
                    above=above,
                )
            container, bare_name = split_qname(lookup)
            unresolved_bare = 0
            if (
                indexed
                and container is not None
                and (outcome.total_count == 0 or (depth == 1 and production_count == 0))
            ):
                # Method-shaped only — Function ``\App\put`` ≠ bare Method ``put``.
                # Cap uses query-time page_limit (build fan-out may differ — 259).
                if store.count_nodes_by_name(bare_name, kind="Method") > config.page_limit:
                    unresolved_bare = store.count_bare_calls_not_targeting(
                        lookup, bare_name=bare_name
                    )
            sibling_sites: list[dict[str, object]] = []
            # The subject's own file is what "near" is measured against (171).
            subject_file = str(subject_nodes[0]["file_path"]) if subject_nodes else None
            # 258: unresolved same-named CALL sites — query-time proximity, not build fan-out.
            if (
                depth == 1
                and indexed
                and outcome.total_count == 0
                and subject_file is not None
                and args_at is None
                and str(subject_nodes[0]["kind"]) == "Method"
            ):
                prox = _proximity_unresolved_callers(
                    store,
                    bare_name=str(subject_nodes[0]["name"]),
                    language=store.language_of_file(subject_file),
                    subject_file=subject_file,
                    subject_qname=lookup,
                    limit=cap,
                    offset=offset,
                    confidence_tier=tier,
                )
                if prox is not None and prox.total_count > 0:
                    outcome = prox
                    proximity_used = True
                    if tier is None:
                        # Linked census was empty; HEURISTIC sites are the answer.
                        tier_census = {"HEURISTIC": prox.total_count}
            if indexed and str(subject_nodes[0]["kind"]) == "Function":
                # Same bare name, other schema/qname — the AC2 visibility surface for SQL (214).
                # Uses the node's `name` because dotted Function qnames are not `::`-split.
                siblings = sibling_definition_rows(
                    store,
                    bare_name=str(subject_nodes[0]["name"]),
                    kind="Function",
                    lookup=lookup,
                    limit=config.page_limit,
                )
                sibling_sites = definition_sites(siblings)
            elif indexed and container is not None:
                # A same-named Method under a different qname; a simple-name caller may bind
                # there, so this count is a partition (task 165). One bounded query.
                siblings = sibling_definition_rows(
                    store,
                    bare_name=bare_name,
                    kind="Method",
                    lookup=lookup,
                    limit=config.page_limit,
                )
                sibling_sites = definition_sites(siblings)
            overridden = through_parent.parent_spellings(store, lookup) if overlay else ()
            if include_source:
                call_site.annotate(config.root, store, outcome.results)
            # Skewed page 1 hides other subtrees — advertise the full spread (task 067).
            # Depth 1 only: the store spread is exact there; deeper total_count is a floor.
            subtrees: dict[str, int] = (
                store.edge_subtrees_by_target(
                    lookup,
                    kinds=CALLER_KINDS,
                    args_at=args_at,
                    confidence_tier=tier,
                    also_targets=also,
                )
                if depth == 1 and outcome.truncated
                else {}
            )
            for site in above.found if subtrees else ():
                top = str(site.edges[0]["file_path"]).split("/", 1)[0]
                subtrees[top] = subtrees.get(top, 0) + 1
            unlinked_calls = 0
            if (
                outcome.total_count == 0
                and indexed
                and unresolved_bare == 0
                and str(subject_nodes[0]["kind"]) == "Function"
            ):
                # CALLS exist but never linked (bare EXEC vs schema-qualified proc — 214).
                # Function-only: Method subjects keep the bare_name_truncated / no_matches path.
                subject_name = str(subject_nodes[0]["name"])
                unlinked_calls = store.count_unlinked_by_target_raw(
                    (lookup, subject_name), kinds=CALLER_KINDS
                )
            if (
                outcome.total_count > 0
                and indexed
                and str(subject_nodes[0]["kind"]) == "Function"
            ):
                # Hits do not close the list: a same-name call left unlinked may be another
                # caller (334). Function-only — the predicate the empty path above uses (214).
                unlinked_beside_hits = store.count_unlinked_by_target_raw(
                    (lookup, str(subject_nodes[0]["name"])), kinds=CALLER_KINDS
                )
            if indexed:
                unread = procedure_gaps(
                    store,
                    str(subject_nodes[0]["kind"]),
                    str(subject_nodes[0]["file_path"]),
                    cap=cap,
                    exclude_tests=exclude_tests,
                )
            if depth == 1 and indexed and str(subject_nodes[0]["kind"]) == "Method":
                # A call on an untyped receiver names only the member; count the ones left unlinked
                # in the subject's language — "were untyped receivers in play?" (393).
                own = store.language_of_file(str(subject_nodes[0]["file_path"]))
                languages: dict[str, str | None] = {}
                for path in store.unresolved_caller_files(
                    str(subject_nodes[0]["name"]),
                    kinds=CALLER_KINDS,
                    exclude_test_sources=exclude_tests,
                ):
                    if path not in languages:
                        languages[path] = store.language_of_file(path)
                    unresolved_receivers += languages[path] == own
            if depth == 1 and production_count == 0 and indexed and subject_nodes:
                subject_name = str(subject_nodes[0]["name"])
                kinds = inbound_kinds_for(str(subject_nodes[0]["kind"]))
                unlinked_same_name_sites = store.count_unlinked_by_target_raw(
                    (lookup, subject_name), kinds=kinds
                )
            if (
                (outcome.total_count == 0 or (depth == 1 and production_count == 0))
                and indexed
                and unresolved_bare == 0
                and subject_nodes
            ):
                # Shared predicate (264) while the store is open.
                shared_honesty_reason, shared_unlinked = apply_empty_inbound_honesty(
                    REASON_NO_MATCHES,
                    store,
                    subject_kind=str(subject_nodes[0]["kind"]),
                    raws=member_spellings(store, lookup),
                )

            if indexed and subject_file is not None:
                # Language-scope, not hit-count (221/238): an unmeasured crossing is unmeasured
                # whether this answer found in-language hits. Build-time census, never a scan.
                cross_lang_census = cross_language_relation_unmodelled(
                    store, file_path=subject_file
                )
            own_language = store.language_of_file(subject_file) if subject_file else None
            if (
                cross_lang_census is not None
                and outcome.total_count == 0
                and own_language is not None
                and subject_nodes
            ):
                # The census says no crossing into this language is linked; only an edge that
                # names this subject makes the zero unmeasured (409).
                crossing_named = store.named_from_another_language(
                    (lookup, str(subject_nodes[0]["name"])),
                    language=own_language,
                    kinds=CALLER_KINDS,
                )
            # Handshake stamp (231): read before the store closes. Null args is not "no capture".
            if args_at is not None and subject_file is not None:
                caps_stamp = store.stamped_capabilities_by_language()
                lang = store.language_of_file(subject_file)
                if caps_stamp is not None and lang is not None:
                    lang_caps = caps_stamp.get(lang) or {}
                    if not lang_caps.get("args", False):
                        args_capture_absent = True
        reason = relation_reason(hit_total=outcome.total_count, symbol_indexed=indexed)
        if proximity_used:
            # Candidates the resolver declined to link, ranked by proximity — never ok, the
            # 252 rule for a query-time expansion (R5.6 / 258). Each row names `candidate_of`.
            reason = REASON_PROXIMITY_CANDIDATES
        elif outcome.total_count == 0 and indexed and unresolved_bare > 0:
            # Cap dropped this subject from bare-name linking — not "no callers exist".
            reason = REASON_BARE_NAME_TRUNCATED
        elif reason == REASON_NO_MATCHES and unlinked_calls > 0:
            reason = REASON_RELATION_UNMODELLED_FOR_LANGUAGE
        elif reason == REASON_NO_MATCHES and cross_lang_census is not None and crossing_named:
            # Another language names this subject and nothing links it — unmeasured, not empty
            # (221/409). Carries authoritative:false + the census below.
            reason = REASON_RELATION_UNMODELLED_FOR_LANGUAGE
        elif reason == REASON_NO_MATCHES and shared_unlinked:
            reason = shared_honesty_reason
            unlinked_edge_kinds = shared_unlinked
        reason = escalate_zero_production(
            reason,
            production_count=production_count,
            unlinked_same_name_sites=unlinked_same_name_sites,
            unresolved_bare=unresolved_bare,
            shared_honesty_reason=shared_honesty_reason if shared_unlinked else None,
        )
        if args_capture_absent:
            # The filter cannot judge one site in this language, so no count above is an answer
            # about it — this outranks every reason the chain can reach (231).
            reason = REASON_CAPABILITY_NOT_CONFIGURED
        result = nav_result(
            qname,
            outcome.results,
            detail_level=detail_level,
            db_path=str(config.db_path),
            index_root=config.index_root,
            truncated=outcome.truncated,
            reason=reason,
            total_count=outcome.total_count,
            depth=depth,
            frontier_skipped_non_resolved=outcome.frontier_skipped_non_resolved,
            answered_about_ref=about_ref,
        )
        if freshness == "repaired":
            result["subject_refreshed_only"] = True
        if unresolved_bare > 0:
            result["unresolved_bare_calls"] = unresolved_bare
        if unrecorded is not None:
            result["args_unrecorded"] = unrecorded
        if tier is not None:
            result["tier_filter"] = tier
        if tier_census is not None:
            result["tier_census"] = tier_census
            if tier is not None or len(tier_census) > 1:
                # A filter ran, or the hit set spans tiers this page orders — either way the
                # page is a partition of it (251/265), even when it has no rows.
                attach_authoritative_caveats(result, [CAVEAT_TIER_PARTITION])
        if unlinked_edge_kinds:
            # Names the unmeasured relation(s) — not hits (R5.6 / 255 AC1), as find_references does.
            result["unlinked_edge_kinds"] = unlinked_edge_kinds
        if depth == 1 and (production_count or test_count):
            # A depth-1 partition of a multi-hop total would not add up, so it is omitted above 1;
            # 0 + 0 would only restate `total_count`, so it is omitted there too (262/061).
            result["production_count"] = production_count
            result["test_count"] = test_count
            if test_role_label is not None:
                result["test_role_source"] = test_role_label
        if above.found:
            result["through_parent_count"] = len(_kept(above, tier, exclude_tests))
        if unlinked_same_name_sites and test_count:
            result["unlinked_same_name_sites"] = unlinked_same_name_sites
        if unresolved_receivers:
            result["unresolved_receivers"] = unresolved_receivers
        result.update(unread)
        if unlinked_beside_hits:
            result.setdefault("unlinked_same_name_sites", unlinked_beside_hits)
            attach_authoritative_caveats(result, [CAVEAT_UNLINKED_SAME_NAME_SITES])
        if args_capture_absent:
            attach_authoritative_caveats(result, [CAVEAT_ARGS_NOT_CAPTURED])
        attach_result_subtrees(result, subtrees)
        attach_ambiguous_definitions(result, definition_sites(subject_nodes))
        # A partition of the callers, not the whole — mark it non-authoritative (165, R5.5), name
        # the reason (168), and rank the sites nearest-subtree-first (171).
        if attach_sibling_definitions(result, sibling_sites, subject_file=subject_file):
            attach_authoritative_caveats(result, [CAVEAT_SIBLING_DEFINITIONS])
        attach_limit_capped(result, cap=cap, clamped=limit_clamped)
        attach_resolved_qname(result, asked=asked, answered=lookup)
        if from_bare:
            result[RESOLVED_FROM] = RESOLVED_FROM_BARE
        if reason == REASON_RELATION_UNMODELLED_FOR_LANGUAGE:
            attach_try_instead(
                result, None, TRY_INSTEAD_HINT_RELATION_UNMODELLED_FOR_LANGUAGE
            )
            # The cross-language case (221) rides the census + authoritative:false; the 214
            # SQL-side path (unlinked_calls > 0) is left exactly as it was.
            if unlinked_calls == 0 and cross_lang_census is not None and crossing_named:
                attach_cross_language_census(result, cross_lang_census)
                attach_authoritative_caveats(result, [CAVEAT_CROSS_LANGUAGE_UNMODELLED])
        elif (
            cross_lang_census is not None
            and (outcome.total_count > 0 or reason != REASON_NO_MATCHES)
            and cross_language_census_has_edges(cross_lang_census)
        ):
            # Hits whose *->L crossing the index cannot measure (238), and only when the
            # census counted a cross-language edge (276) — an empty census is status, not a
            # per-answer partition.
            attach_cross_language_census(result, cross_lang_census)
            attach_authoritative_caveats(result, [CAVEAT_CROSS_LANGUAGE_UNMODELLED])
        if cross_lang_census is not None and reason == REASON_NO_MATCHES and not crossing_named:
            # A measured zero: nothing elsewhere names the subject. Which languages no linked
            # crossing reaches stays a field, never the reason (409).
            result[CROSS_LANGUAGE_UNMEASURED] = sorted(
                name for name in (covered or "").split(",") if name and name != own_language
            )
        if overlay is not None:
            labelled = overlay_inbound(
                overlay,
                result,
                lookup,
                CALLER_KINDS,
                depth=depth,
                offset=offset,
                parents=overridden,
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
        if has_rule_hit(outcome.results):
            attach_rules_stale(labelled, config)
        attach_coverage_edge_route(
            labelled,
            stamped,
            has_coverage_gap=bool(coverage_gap(config)),
            detail_level=detail_level,
        )
        return signed(attach_coverage_note(labelled, config, covered, detail_level=detail_level))

    return find_callers


def _end_point_subject(store: GraphStore, qname: str) -> str | None:
    """The indexed symbol to walk from; None leaves the miss to the ordinary answer (528)."""
    if store.nodes_by_qualified_name(qname, limit=1):
        return qname
    return unique_repoint(classify_missing_subject(store, qname, limit=2))


def _end_point_answer(
    config: Config,
    store: GraphStore,
    subject: str,
    *,
    limit: int,
    offset: int,
    detail_level: str,
    about_ref: str | None,
) -> dict[str, object]:
    """The end points above ``subject``, then where the walk could not go on (528)."""
    patterns = config.end_points or ()
    found = end_point_walk.walk(store, subject, patterns)
    page = found.end_points[offset : offset + limit]
    payload = nav_result(
        subject,
        page,
        detail_level=detail_level,
        db_path=str(config.db_path),
        index_root=config.index_root,
        truncated=found.cut or offset + len(page) < len(found.end_points),
        answered_about_ref=about_ref,
        reason=REASON_OK if found.end_points else REASON_NO_MATCHES,
        total_count=len(found.end_points),
        stopped_at=found.stopped_at[:limit],
        stopped_at_count=len(found.stopped_at),
        without_caller=found.without_caller[:limit],
        without_caller_count=len(found.without_caller),
    )
    if not patterns:
        payload["end_points_hint"] = "no end_points patterns are set: only files are named"
    return payload


def _by_name(args_at: tuple[int | str, str] | None) -> bool:
    """The filter names a keyword argument, so its blind spot is the unrecorded ``kwargs``."""
    return args_at is not None and isinstance(args_at[0], str)


def _args_at(
    arg_position: int | None, arg_is: str | None, *, depth: int, arg_name: str | None = None
) -> tuple[int | str, str] | None:
    """Validate the argument filter loud and early — a typo must not read as "no matches" (R5.3)."""
    if arg_position is not None and arg_name is not None:
        raise ValueError("arg_position and arg_name name different arguments: pass one")
    where: int | str | None = arg_name if arg_name is not None else arg_position
    if where is None and arg_is is None:
        return None
    if where is None or arg_is is None:
        raise ValueError("arg_position (or arg_name) and arg_is are set together or not at all")
    if isinstance(where, int) and where < 1:
        raise ValueError(f"arg_position is 1-based, got {where}")
    if isinstance(where, str) and not where.isidentifier():
        raise ValueError(f"arg_name is a keyword's name, got {where!r}")
    if arg_is not in ARG_SELECTORS:
        raise ValueError(f"unknown arg_is {arg_is!r}: one of {', '.join(ARG_SELECTORS)}")
    if depth != 1:
        raise ValueError("an argument filter describes a direct call, so it needs depth=1")
    return where, arg_is


def _constructed_class(store: GraphStore, qname: str) -> tuple[str, ...]:
    """``(class, *heirs)`` for a flagged constructor: a ``new`` of its class calls it (362), and so
    does a ``new`` of a class inheriting it that declares no constructor of its own (450)."""
    if MEMBER_SEPARATOR not in qname:
        return ()
    rows = store.nodes_by_qualified_name(qname, limit=1)
    if not rows or str(rows[0]["kind"]) != "Method":
        return ()
    extra = parse_json_field(rows[0].get("extra"), {})
    if not isinstance(extra, dict) or extra.get(CONSTRUCTOR_FLAG) is not True:
        return ()
    owner = qname.rsplit(MEMBER_SEPARATOR, 1)[0]
    return (owner, *_constructor_heirs(store, owner))


def _above(
    store: GraphStore, qname: str, *, depth: int, args_at: tuple[int | str, str] | None
) -> Sites:
    """The depth-1 answer's callers through a parent; a deeper walk asks at each hop (527)."""
    return through_parent.sites(store, qname, args_at=args_at) if depth == 1 else NO_SITES


def _kept(above: Sites, tier: str | None, exclude_tests: bool) -> list[tuple[Site, Row]]:
    """The sites the filters keep, each with the edge that answers for it."""
    kept = []
    for site in above.found:
        edges = [e for e in site.edges if tier is None or _tier(e) == tier]
        if edges and not (exclude_tests and site.is_test):
            kept.append((site, edges[0]))
    return kept


def _tier(edge: Mapping[str, object]) -> str:
    return str(edge.get("confidence_tier") or _RESOLVED)


def _parent_hit(site: Site, edge: Row, *, depth: int) -> dict[str, object]:
    """A caller of the method the subject overrides, marked with that method (527)."""
    hit = edge_hit(edge, depth=depth)
    hit[THROUGH_PARENT] = site.parent
    same_tier = (e["line"] for e in site.edges if _tier(e) == _tier(edge))
    lines = sorted({line for line in same_tier if isinstance(line, int)})
    if len(lines) > 1:
        hit["call_lines"] = lines
    return hit


def _via_subclass(
    hit: dict[str, object], edge: Mapping[str, object], heirs: frozenset[str]
) -> dict[str, object]:
    """Mark a ``new`` of a class that inherits the constructor rather than declaring it (450)."""
    target = edge.get("target_qname")
    if target in heirs:
        hit["via_subclass"] = target
    return hit


def _trait_constructor(store: GraphStore, qname: str, owner: str) -> bool:
    """Whether a trait ``qname`` uses, other than ``owner``, supplies a constructor: a used trait's
    members are the class's own, so that one runs instead (450)."""
    traits = [
        str(edge["target_qname"])
        for edge in store.edges_by_source(qname, kinds=(USES_TRAIT,), limit=_HEIR_CAP)
        if edge.get("target_qname") and edge["target_qname"] != owner
    ]
    return bool(traits) and bool(store.flagged_members(traits, CONSTRUCTOR_FLAG))


def _constructor_heirs(store: GraphStore, owner: str) -> tuple[str, ...]:
    """Every class below ``owner`` that inherits its constructor: the walk stops at a class
    declaring its own, which is that subtree's constructor instead (450)."""
    heirs: list[str] = []
    seen = {owner}
    frontier = [owner]
    while frontier and len(heirs) < _HEIR_CAP:
        children: list[str] = []
        for parent in frontier:
            for edge in store.edges_by_target(
                parent, kinds=BODY_INHERIT_KINDS, limit=_HEIR_CAP
            ):
                child = str(edge["source_qname"])
                if child not in seen:
                    seen.add(child)
                    children.append(child)
        own = store.flagged_members(children, CONSTRUCTOR_FLAG)
        frontier = [
            child
            for child in children
            if child not in own and not _trait_constructor(store, child, owner)
        ]
        heirs.extend(frontier)
    return tuple(sorted(heirs[:_HEIR_CAP]))


def _test_census(
    store: GraphStore,
    qname: str,
    *,
    depth: int,
    args_at: tuple[int | str, str] | None,
    confidence_tier: str | None,
    also_targets: tuple[str, ...] = (),
    above: Sites = NO_SITES,
) -> tuple[int, int, str | None]:
    """``(production, test, how the test rows were decided)`` for the depth-1 inbound set (262).

    One grouped store read for both fetch paths. Above depth 1 the answer is a BFS total this
    partition could not add up to, so nothing is counted and nothing is reported.
    """
    if depth != 1:
        return 0, 0, None
    rows = store.inbound_test_rows(
        qname,
        kinds=CALLER_KINDS,
        args_at=args_at,
        confidence_tier=confidence_tier,
        distinct_sources=True,
        also_targets=also_targets,
    )
    rows += [
        (int(site.is_test), site.source_file, 1)
        for site, _edge in _kept(above, confidence_tier, False)
    ]
    production = sum(count for is_test, _path, count in rows if not is_test)
    test = sum(count for is_test, _path, count in rows if is_test)
    label = aggregate_test_count_source(
        stored_test_source(is_test, path) for is_test, path, _count in rows
    )
    return production, test, label


def _tier_census(
    store: GraphStore,
    qname: str,
    *,
    args_at: tuple[int | str, str] | None,
    depth: int,
    tier: str | None,
    indexed: bool,
    hit_total: int,
    also_targets: tuple[str, ...] = (),
    above: Sites = NO_SITES,
) -> dict[str, int] | None:
    """The full hit set's tier breakdown, or None when it would add nothing (061).

    A tier filter normally suppresses it (251). The exception is a filtered page with no
    rows: there the census is the only thing that says which tiers the filter removed (265).
    """
    if depth != 1 or not indexed:
        return None
    census = store.tier_census_by_target(
        qname, kinds=CALLER_KINDS, args_at=args_at, also_targets=also_targets
    )
    for edge in (edge for site in above.found for edge in site.edges):
        census[_tier(edge)] = census.get(_tier(edge), 0) + 1
    census = dict(sorted(census.items()))
    if not census:
        return None
    if tier is not None:
        return census if hit_total == 0 else None
    if len(census) > 1 or _RESOLVED not in census:
        return census
    return None


def _confidence_tier(
    confidence_tier: ConfidenceTier | None, *, depth: int
) -> ConfidenceTier | None:
    """Validate the tier filter loud and early — a typo must not read as "no matches" (R5.3)."""
    if confidence_tier is None:
        return None
    if confidence_tier not in CONFIDENCE_TIERS:
        raise ValueError(
            f"unknown confidence_tier {confidence_tier!r}: "
            f"one of {', '.join(CONFIDENCE_TIERS)}"
        )
    if depth != 1:
        raise ValueError("a tier filter describes a direct call page, so it needs depth=1")
    return confidence_tier


def _shared_subtree_depth(subject_file: str, site_file: str) -> int:
    """How many leading directory components the two files share (258 proximity)."""
    subject = PurePosixPath(subject_file).parent.parts
    site = PurePosixPath(site_file).parent.parts
    depth = 0
    for left, right in zip(subject, site, strict=False):
        if left != right:
            break
        depth += 1
    return depth


def _proximity_qualifies(subject_file: str, site_file: str) -> bool:
    """Whether an unresolved site may count as a caller of this subject (258 AC3).

    Same file or same parent directory, or a positive shared-subtree depth. A vendored
    Zend path and an application controller share none of these.
    """
    if subject_file == site_file:
        return True
    if PurePosixPath(subject_file).parent == PurePosixPath(site_file).parent:
        return True
    return _shared_subtree_depth(subject_file, site_file) >= 1


def _include_qualified(store: GraphStore, subject_qname: str) -> set[str]:
    """Files one include away from a file whose top level does ``new`` of the subject's class (362).

    A variable typed there is in scope across that include, either way, so a same-named
    unresolved call in such a file is a candidate — the language's include, not a guess by name.
    """
    if MEMBER_SEPARATOR not in subject_qname:
        return set()
    anchors = store.files_constructing_at_top_level(subject_qname.rsplit(MEMBER_SEPARATOR, 1)[0])
    if not anchors:
        return set()
    return set(anchors) | store.include_neighbours(anchors)


def _proximity_unresolved_callers(
    store: GraphStore,
    *,
    bare_name: str,
    language: str | None,
    subject_file: str,
    subject_qname: str,
    limit: int,
    offset: int,
    confidence_tier: str | None,
) -> _CallersOutcome | None:
    """Query-time candidates for unresolved same-named CALL sites (task 258).

    Ranked by shared-subtree depth (desc), then source_qname.
    """
    if confidence_tier is not None and confidence_tier != "HEURISTIC":
        return None
    sites = store.unresolved_caller_sites(
        bare_name, kinds=CALLER_KINDS, language=language
    )
    included = _include_qualified(store, subject_qname) if sites else set()
    ranked: list[tuple[int, str, Row]] = []
    for site in sites:
        site_file = str(site["file_path"])
        if not _proximity_qualifies(subject_file, site_file) and site_file not in included:
            continue
        depth = _shared_subtree_depth(subject_file, site_file)
        ranked.append((depth, str(site["source_qname"]), site))
    ranked.sort(key=lambda row: (-row[0], row[1]))
    total = len(ranked)
    page = ranked[offset : offset + limit]
    hits = [edge_hit(site, depth=1) for _, _, site in page]
    for hit in hits:
        hit["confidence_tier"] = "HEURISTIC"
        hit["candidate_of"] = subject_qname
    return _CallersOutcome(
        results=hits,
        truncated=offset + len(hits) < total,
        total_count=total,
        frontier_skipped_non_resolved=0,
    )


def _attach_call_lines(
    store: GraphStore,
    qname: str,
    hits: list[dict[str, object]],
    *,
    args_at: tuple[int | str, str] | None,
    confidence_tier: str | None,
    exclude_test_sources: bool,
    also_targets: tuple[str, ...] = (),
) -> None:
    """A row whose caller calls ``qname`` from two or more lines names them all (338).

    One read for the page; one line keeps the row byte-identical (061).
    """
    lines = store.call_lines_by_source(
        qname,
        sorted({str(hit["qname"]) for hit in hits if isinstance(hit.get("file"), str)}),
        kinds=CALLER_KINDS,
        args_at=args_at,
        confidence_tier=confidence_tier,
        exclude_test_sources=exclude_test_sources,
        also_targets=also_targets,
    )
    for hit in hits:
        found = lines.get((str(hit["qname"]), str(hit.get("file"))), [])
        if len(found) > 1:
            hit["call_lines"] = found


def _callers(
    store: GraphStore,
    qname: str,
    *,
    hops: int,
    limit: int,
    offset: int = 0,
    args_at: tuple[int | str, str] | None = None,
    confidence_tier: str | None = None,
    exclude_test_sources: bool = False,
    also_targets: tuple[str, ...] = (),
    above: Sites = NO_SITES,
) -> _CallersOutcome:
    """BFS over CALLS/NEW into ``qname``; only RESOLVED edges expand the frontier (A3 / HOW-5).

    ``also_targets`` count as ``qname`` itself: a constructor's class, whose ``new`` sites call it,
    then the classes inheriting it — a hit onto one of those says so in ``via_subclass`` (450).
    A call on the method ``qname`` overrides follows the direct rows, as ``through_parent`` (527).
    """
    heirs = frozenset(also_targets[1:])
    if hops == 1:
        total = store.count_edges_by_target(
            qname,
            also_targets=also_targets,
            kinds=CALLER_KINDS,
            args_at=args_at,
            confidence_tier=confidence_tier,
            exclude_test_sources=exclude_test_sources,
            distinct_sources=True,
        )
        edges = store.edges_by_target(
            qname,
            also_targets=also_targets,
            kinds=CALLER_KINDS,
            limit=limit,
            offset=offset,
            args_at=args_at,
            confidence_tier=confidence_tier,
            exclude_test_sources=exclude_test_sources,
            distinct_sources=True,
        )
        hits = [_via_subclass(edge_hit(edge, depth=1), edge, heirs) for edge in edges]
        _attach_call_lines(
            store,
            qname,
            hits,
            args_at=args_at,
            confidence_tier=confidence_tier,
            exclude_test_sources=exclude_test_sources,
            also_targets=also_targets,
        )
        upper = _kept(above, confidence_tier, exclude_test_sources)
        skip = max(offset - total, 0)
        room = limit - len(hits)
        hits += [_parent_hit(site, edge, depth=1) for site, edge in upper[skip : skip + room]]
        total += len(upper)
        return _CallersOutcome(
            results=hits,
            truncated=above.cut or offset + len(hits) < total,
            total_count=total,
            frontier_skipped_non_resolved=0,
        )

    results: list[dict[str, object]] = []
    seen_edge_ids: set[int] = set()
    visited_targets: set[str] = {qname, *also_targets}
    queue: deque[tuple[str, int]] = deque([(qname, 0), *((t, 0) for t in also_targets)])
    skipped_non_resolved = 0
    total_count = 0
    skipped = 0
    count_budget = max(limit * _COUNT_BUDGET_FACTOR, limit + 1) + offset
    hit_budget = False
    cut = False

    while queue and total_count < count_budget:
        target, hop = queue.popleft()
        if hop >= hops:
            continue
        remaining = count_budget - total_count
        direct = store.edges_by_target(
            target,
            kinds=CALLER_KINDS,
            limit=remaining,
            exclude_test_sources=exclude_test_sources,
        )
        higher = through_parent.sites(store, target)
        cut = cut or higher.cut
        upper = _kept(higher, None, exclude_test_sources)
        for site, edge in [*((None, edge) for edge in direct), *upper]:
            eid = edge_id(edge)
            if eid in seen_edge_ids:
                continue
            seen_edge_ids.add(eid)
            total_count += 1
            if skipped < offset:
                skipped += 1
            elif len(results) < limit:
                results.append(
                    _via_subclass(edge_hit(edge, depth=hop + 1), edge, heirs)
                    if site is None
                    else _parent_hit(site, edge, depth=hop + 1)
                )
            tier = str(edge.get("confidence_tier") or _RESOLVED)
            source = str(edge["source_qname"])
            if hop + 1 >= hops or source in visited_targets:
                if total_count >= count_budget:
                    hit_budget = True
                    break
                continue
            if tier == _RESOLVED:
                visited_targets.add(source)
                queue.append((source, hop + 1))
            else:
                skipped_non_resolved += 1
            if total_count >= count_budget:
                hit_budget = True
                break
    truncated = offset + len(results) < total_count or hit_budget or cut or bool(queue)
    return _CallersOutcome(
        results=results,
        truncated=truncated,
        total_count=total_count,
        frontier_skipped_non_resolved=skipped_non_resolved,
    )
