"""``read_symbol`` — source of one qname + contiguous doc comments above it (§12)."""

from __future__ import annotations

import functools
import json
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Literal, NamedTuple

from code_atlas import contract, curated_beside, records
from code_atlas.build_info import maybe_server_provenance
from code_atlas.config import Config, ConfigError, clamp_limit
from code_atlas.containment import resolves_inside
from code_atlas.indexer import parse_file
from code_atlas.limits import checked_pattern
from code_atlas.onboarding.class_diagram import parse_json_field
from code_atlas.overlay import active_overlay
from code_atlas.ref_check import require_caller_root
from code_atlas.source_slice import (
    BODY_LINE_THRESHOLD,
    clamp_line_range,
    declaration_line_count,
    declaration_slice,
)
from code_atlas.store import GraphStore, stored
from code_atlas.tools.freshness import (
    FreshnessGuard,
    attach_other_indexed_files_drifted,
    finalize_subject_checked_miss,
    miss_subject_path,
)
from code_atlas.tools.nav_result import (
    AMBIGUOUS_DEFINITIONS,
    CAVEAT_MIRROR_TWIN,
    REASON_INDEX_STALE,
    REASON_NAME_NOT_QUALIFIED,
    REASON_NO_SUCH_SYMBOL,
    REASON_OK,
    REASON_PATH_EXCLUDED,
    REASON_PATH_OUTSIDE_ROOT,
    REASON_SEPARATOR_NORMALISED,
    REASON_SUBJECT_AMBIGUOUS,
    TRY_INSTEAD_FILE_OUTLINE,
    TRY_INSTEAD_HINT_MEMBER_SEPARATOR,
    TRY_INSTEAD_HINT_PATH_PREFIX,
    TRY_INSTEAD_READ_SYMBOL,
    answered_about_ref_for,
    attach_ambiguous_definitions,
    attach_answered_about_ref,
    attach_authoritative_caveats,
    attach_limit_capped,
    attach_name_not_qualified,
    attach_next_tools,
    attach_result_kinds,
    attach_rules_stale,
    attach_try_instead,
    classify_missing_subject,
    definition_sites,
    is_stub,
    is_under_path_prefix,
    require_path_prefix,
    require_records_filter,
    shape_exact_miss,
)
from code_atlas.tools.search_symbol import _column_reference_targets
from code_atlas.tools.symbol_pointers import (
    ALIASES_FIELD,
    AMBIGUITY_FIELD,
    DEFINITION_PRECEDENCE,
    DEFINITION_STATE_FIELD,
    aliases,
    declared_precedence,
    definition_states,
    implemented_by,
    one_definition_first,
)

# Built from the one threshold site (288 / R6.7) — never a second numeric literal.


def _body_elided_hint(decl_start: int, decl_end: int, *, max_lines: int | None) -> str:
    # Name the cap that fired: the caller's max_lines, else the default threshold (337).
    cap = BODY_LINE_THRESHOLD if max_lines is None else f"max_lines={max_lines}"
    return (
        f"body elided above {cap} lines "
        f"(declaration {decl_start}–{decl_end}); pass full_body=true for the whole "
        "declaration, or line_start/line_end for a range within the symbol"
    )


# 449: a `pattern` answers its matching lines with this much context, merged; past the cap it cuts.
PATTERN_CONTEXT_DEFAULT = 2
PATTERN_CONTEXT_MAX = 10
PATTERN_MATCH_CAP = 50
# How many direct supertypes one class's constructor walk reads (450) — real code has a handful.
_ANCESTRY_FANOUT = 64

# One page of CONTAINS edges for a Table — not the answer page; paging is separate (248).
_CONTAINS_WALK = 10_000

NAME = "read_symbol"

DetailLevel = Literal["minimal", "standard"]


class _BodyOpts(NamedTuple):
    """Caller body policy for 288 — defaults keep below-threshold payloads byte-identical (061)."""

    full_body: bool = False
    max_lines: int | None = None
    range_start: int | None = None
    range_end: int | None = None
    pattern: re.Pattern[str] | None = None
    context: int = PATTERN_CONTEXT_DEFAULT


def create(config: Config) -> Callable[..., dict[str, object]]:
    """Bind the tool to one repo's configuration."""
    empty_fn = _empty
    result_fn = _result

    def read_symbol(
        qname: str,
        detail_level: DetailLevel = "standard",
        limit: int | None = None,
        offset: int = 0,
        stored_fields: bool = False,
        full_body: bool = False,
        max_lines: int | None = None,
        line_start: int | None = None,
        line_end: int | None = None,
        path_prefix: str | None = None,
        caller_root: str | None = None,
        records_filter: dict[str, object] | None = None,
        pattern: str | None = None,
        pattern_regex: bool = False,
        context: int | None = None,
    ) -> dict[str, object]:
        """Read one symbol's source and doc comment without opening the file.

        Bodies over 600 lines elide to the signature (``body_elided``): pass ``full_body=true``,
        ``line_start``/``line_end``, or ``pattern`` (case-insensitive; ``pattern_regex=true``) for
        numbered ``pattern_hunks`` with ``context`` lines, ``pattern_matches`` counting all, 50
        shown. ``standard`` adds ``params``/``supertypes``; ``*_not_captured_by_adapter`` means
        unknown. ``subject_ambiguous`` returns no body (``path_prefix`` narrows); read an
        ``ambiguity`` list before trusting the body. ``stale``: file drifted.
        """
        if offset < 0:
            raise ValueError(f"offset must be >= 0, got {offset}")
        if max_lines is not None and max_lines < 1:
            raise ValueError(f"max_lines must be >= 1, got {max_lines}")
        if (line_start is None) ^ (line_end is None):
            raise ValueError("line_start and line_end must be passed together")
        if line_start is not None and line_start < 1:
            raise ValueError(f"line_start must be >= 1, got {line_start}")
        require_records_filter(config, records_filter)
        if line_end is not None and line_end < 1:
            raise ValueError(f"line_end must be >= 1, got {line_end}")
        path_prefix = require_path_prefix(path_prefix)
        named_root = require_caller_root(config, caller_root)
        body_opts = _BodyOpts(
            full_body=full_body,
            max_lines=max_lines,
            range_start=line_start,
            range_end=line_end,
            pattern=_require_pattern(pattern, regex=pattern_regex, context=context),
            context=PATTERN_CONTEXT_DEFAULT if context is None else context,
        )
        if body_opts.pattern is not None and (full_body or max_lines is not None):
            raise ValueError("pattern searches the whole declaration: drop full_body / max_lines")
        if not config.db_path.is_file():
            return empty_fn(
                qname,
                detail_level=detail_level,
                db_path=str(config.db_path),
                index_root=config.index_root,
            )
        # +1 so CA_MAX_RESULTS=1 cannot hide a second definition (078).
        fetch_limit = config.page_limit + 1
        with GraphStore(config.db_path) as store:

            about_ref = answered_about_ref_for(store)

            def stamped_result(*a, **k):
                k.setdefault("answered_about_ref", about_ref)
                return result_fn(*a, **k)

            def _stamp(payload: dict[str, object]) -> dict[str, object]:
                from code_atlas.tools.nav_result import attach_answered_about_ref

                return attach_answered_about_ref(payload, about_ref)

            rows = list(store.nodes_by_qualified_name(qname, limit=fetch_limit))
            overlay = active_overlay(config, store, named_root)
            built_file = str(rows[0]["file_path"]) if len(rows) == 1 else None
            if overlay is not None and (not rows or overlay.changes(built_file or "")):
                # The worktree changed or added the subject's file: read the worktree's own parse.
                worktree_node = overlay.find(qname, first=built_file)
                if worktree_node is not None:
                    rel = str(worktree_node["file_path"])
                    start = _int(worktree_node["line_start"])
                    payload = _found_body_payload(
                        qname,
                        overlay.root / rel,
                        rel,
                        start,
                        _int(worktree_node["line_end"] or start),
                        root=overlay.root,
                        detail_level=detail_level,
                        db_path=str(config.db_path),
                        index_root=config.index_root,
                        reason=REASON_OK,
                        stub=is_stub(worktree_node.get("extra")),
                        body_opts=body_opts,
                    )
                    if detail_level == "standard":
                        _attach_params(payload, store, dict(worktree_node), rel)
                    _attach_records(
                        payload, store, qname, config, records_filter,
                        nodes=[worktree_node], caller_root=named_root,
                    )
                    overlay.label(payload)
                    return attach_next_tools(payload, str(worktree_node["kind"]))
                if built_file is not None:
                    # Built, but the worktree no longer declares it — unless a file went unread.
                    unread = overlay.truncated or overlay.parsed(built_file) is None
                    missed = stamped_result(
                        qname,
                        "",
                        detail_level=detail_level,
                        db_path=str(config.db_path),
                        index_root=config.index_root,
                        found=False,
                        stale=unread,
                        reason=REASON_INDEX_STALE if unread else REASON_NO_SUCH_SYMBOL,
                    )
                    if unread:
                        _attach_curated(missed, store, config, rows, named_root)
                    return overlay.label(missed)
            # Under an overlay the built rows stand: the index checkout's drift is not the caller's.
            guard = FreshnessGuard(config, store, trust_built=overlay is not None)
            if not rows:
                status = guard.ensure_miss(miss_subject_path(store, qname, limit=config.page_limit))
                if status == "stale":
                    return attach_try_instead(
                        stamped_result(
                            qname,
                            "",
                            detail_level=detail_level,
                            db_path=str(config.db_path),
                            index_root=config.index_root,
                            found=False,
                            stale=True,
                            reason=REASON_INDEX_STALE,
                        ),
                        TRY_INSTEAD_FILE_OUTLINE,
                    )
                if status == "repaired":
                    rows = list(store.nodes_by_qualified_name(qname, limit=fetch_limit))
                if not rows:
                    normalised = _separator_normalised_hit(
                        store,
                        config,
                        qname,
                        detail_level=detail_level,
                        fetch_limit=fetch_limit,
                        guard=guard,
                        stored_fields=stored_fields,
                        body_opts=body_opts,
                    )
                    if normalised is not None:
                        return _stamp(normalised)
                    qname, rows, miss = _resolve_miss(
                        store, config, qname, detail_level=detail_level, fetch_limit=fetch_limit
                    )
                    if miss is not None:
                        return finalize_subject_checked_miss(_stamp(miss), guard)
            # Refuse before freshness — the list needs no file bytes (078 review).
            # path_prefix filters definition rows before the multiplicity test (327).
            complete = len(rows) < fetch_limit  # a cut fetch may hide a second production row
            unfiltered = len(rows)
            rows, prefix_miss = _apply_path_prefix(
                rows, path_prefix, qname=qname, detail_level=detail_level, config=config
            )
            if prefix_miss is not None:
                return _stamp(prefix_miss)
            rows, ambiguity = one_definition_first(
                rows, complete=complete, precedence=declared_precedence(store)
            )
            if len(rows) > 1 and ambiguity is None:
                refused = _refuse_ambiguous(qname, rows, detail_level=detail_level, config=config)
                return _stamp(
                    _attach_records(
                        refused, store, qname, config, records_filter,
                        nodes=rows, caller_root=named_root,
                    )
                )
            node = rows[0]
            rel = str(node["file_path"])
            if not resolves_inside(config.root, config.root / rel):
                # 375: refuse before the repair, which would re-parse and store the outside file.
                return _stamp(_outside_root_refusal(qname, rel, node, config, detail_level))
            status = guard.ensure(rel)
            parsed = None
            if status == "stale" and guard.build_held:
                # 365: a writer holds the index, so read the file through its adapter instead.
                parsed = _parsed_node(config, rel, str(node["qualified_name"]))
            if parsed is not None:
                node = parsed
            elif status == "stale":
                stale = stamped_result(
                    qname,
                    "",
                    detail_level=detail_level,
                    db_path=str(config.db_path),
                    index_root=config.index_root,
                    found=True,
                    stale=True,
                    reason=REASON_INDEX_STALE,
                    file=rel,
                )
                _attach_stored_fields(stale, store, node, stored_fields=stored_fields)
                _attach_curated(stale, store, config, [node], named_root)
                return stale
            if status == "repaired":
                rows = list(store.nodes_by_qualified_name(qname, limit=fetch_limit))
                if not rows:
                    normalised = _separator_normalised_hit(
                        store,
                        config,
                        qname,
                        detail_level=detail_level,
                        fetch_limit=fetch_limit,
                        guard=guard,
                        stored_fields=stored_fields,
                        body_opts=body_opts,
                    )
                    if normalised is not None:
                        return _stamp(normalised)
                    qname, rows, miss = _resolve_miss(
                        store, config, qname, detail_level=detail_level, fetch_limit=fetch_limit
                    )
                    if miss is not None:
                        return _stamp(miss)
                complete = len(rows) < fetch_limit
                unfiltered = len(rows)
                rows, prefix_miss = _apply_path_prefix(
                    rows, path_prefix, qname=qname,
                    detail_level=detail_level, config=config,
                )
                if prefix_miss is not None:
                    return _stamp(prefix_miss)
                rows, ambiguity = one_definition_first(
                    rows, complete=complete, precedence=declared_precedence(store)
                )
                if len(rows) > 1 and ambiguity is None:
                    refused = _refuse_ambiguous(
                        qname, rows, detail_level=detail_level, config=config
                    )
                    return _stamp(
                        _attach_records(
                            refused, store, qname, config, records_filter,
                            nodes=rows, caller_root=named_root,
                        )
                    )
                node = rows[0]
                rel = str(node["file_path"])
            if overlay is not None and overlay.changes(rel):
                # A path_prefix-chosen row in a file the worktree changed: its span, not ours.
                worktree_row = overlay.find(str(node["qualified_name"]), first=rel)
                if worktree_row is None:
                    return overlay.label(
                        stamped_result(
                            qname,
                            "",
                            detail_level=detail_level,
                            db_path=str(config.db_path),
                            index_root=config.index_root,
                            found=False,
                            stale=True,
                            reason=REASON_INDEX_STALE,
                            file=rel,
                        )
                    )
                node = worktree_row
            # An unchanged file's bytes are the built commit's in the worktree too: read them there.
            body_root = config.root if overlay is None else overlay.root
            path = body_root / rel
            start_raw = node["line_start"]
            if not isinstance(start_raw, int):
                raise TypeError(f"line_start must be int, got {type(start_raw).__name__}")
            start = start_raw
            end_raw = node["line_end"]
            end = end_raw if isinstance(end_raw, int) else start
            payload = _stamp(
                _found_body_payload(
                    qname,
                    path,
                    rel,
                    start,
                    end,
                    root=body_root,
                    detail_level=detail_level,
                    db_path=str(config.db_path),
                    index_root=config.index_root,
                    reason=REASON_OK,
                    stub=is_stub(node.get("extra")),
                    body_opts=body_opts,
                )
            )
            if payload.get("reason") == REASON_PATH_OUTSIDE_ROOT:
                return payload
            if detail_level == "standard":
                _attach_params(payload, store, node, rel)
                _attach_columns(payload, store, node, config=config, limit=limit, offset=offset)
                _attach_supertypes(payload, store, node, rel)
            _attach_stored_fields(payload, store, node, stored_fields=stored_fields)
            if parsed is not None:
                # The body is the working tree's, not the built ref's: claim no ref for it.
                payload["parsed_unstored"] = True
                attach_answered_about_ref(payload, None)
            _attach_mirror_twin(
                payload,
                store,
                rel,
                kind=str(node["kind"]),
                name=str(node["name"]),
            )
            attach_other_indexed_files_drifted(payload, guard)
            _attach_records(
                payload, store, str(node["qualified_name"]), config, records_filter,
                nodes=[node], caller_root=named_root,
            )
            _attach_pointers(
                payload, store, node, rows if ambiguity else (), ambiguity,
                every_definition=len(rows) == unfiltered,
            )
            if overlay is not None:
                overlay.label(payload)
            return attach_next_tools(payload, str(node["kind"]))

    @functools.wraps(read_symbol)
    def read_symbol_inheriting(qname: str, *args: Any, **kwargs: Any) -> dict[str, object]:
        payload = read_symbol(qname, *args, **kwargs)
        if payload.get("reason") != REASON_NO_SUCH_SYMBOL or not config.db_path.is_file():
            return payload
        with GraphStore(config.db_path) as store:
            ancestor, constructor, unresolved = inherited_constructor(store, qname)
        if constructor is not None:
            # A class with no constructor runs its nearest ancestor's (450): read that one.
            inherited = read_symbol(constructor, *args, **kwargs)
            inherited["inherited_from"] = ancestor
            inherited["asked"] = qname
            return inherited
        if unresolved:
            payload["ancestry_unresolved"] = unresolved  # an ancestor never indexed: not an absence
        return payload

    return read_symbol_inheriting


def inherited_constructor(
    store: GraphStore, qname: str
) -> tuple[str | None, str | None, list[str]]:
    """``(ancestor, its constructor, unresolved)`` for ``Class::member`` when ``Class`` declares no
    constructor and the nearest one it inherits is named ``member`` (450).

    Nearest first, level by level: a class's used traits are its own members, so they win over its
    parents (``USES_TRAIT``); two traits with one, or a supertype the graph never linked at that
    level, is no confident answer — ``unresolved`` names the unlinked ones.
    """
    container, member = contract.split_qname(qname)
    if container is None or store.flagged_members([container], contract.CONSTRUCTOR_FLAG):
        return None, None, []
    if not store.nodes_by_qualified_name(container, limit=1):
        return None, None, []
    seen = {container}
    level = [container]
    while level:
        upper: list[str] = []
        for current in level:
            traits, parents, unresolved = _supertypes(store, current)
            if unresolved:
                return None, None, unresolved
            from_traits = store.flagged_members(traits, contract.CONSTRUCTOR_FLAG)
            if len(from_traits) > 1:
                return None, None, []  # two traits both supply one: a conflict, no single answer
            for owners, found in (
                (traits, from_traits),
                (parents, store.flagged_members(parents, contract.CONSTRUCTOR_FLAG)),
            ):
                for owner in owners:
                    if owner in found:
                        named = contract.split_qname(found[owner])[1]
                        return (owner, found[owner], []) if named == member else (None, None, [])
            upper.extend(parent for parent in parents if parent not in seen)
            seen.update(upper)
        level = upper
    return None, None, []


def _supertypes(store: GraphStore, qname: str) -> tuple[list[str], list[str], list[str]]:
    """``(used traits, parents, unlinked)`` for a class, in the store's edge order (450)."""
    traits: list[str] = []
    parents: list[str] = []
    unresolved: list[str] = []
    for edge in store.edges_by_source(
        qname, kinds=contract.BODY_INHERIT_KINDS, limit=_ANCESTRY_FANOUT
    ):
        linked = edge.get("target_qname")
        if not linked:
            unresolved.append(str(edge["target_raw"]))
        elif edge["kind"] == contract.USES_TRAIT:
            traits.append(str(linked))
        else:
            parents.append(str(linked))
    return traits, parents, sorted(set(unresolved))


def _attach_curated(
    payload: dict[str, object],
    store: GraphStore,
    config: Config,
    nodes: Sequence[Mapping[str, object]],
    caller_root: Path | None,
) -> None:
    payload.update(
        curated_beside.beside(
            config, lambda: [curated_beside.site_of(store, node) for node in nodes], caller_root
        )
    )


def _attach_records(
    payload: dict[str, object],
    store: GraphStore,
    qname: str,
    config: Config,
    wanted: dict[str, object] | None,
    *,
    nodes: Sequence[Mapping[str, object]],
    caller_root: Path | None,
) -> dict[str, object]:
    """The declared records on the subject ``wanted`` keeps, labelled stale when their files
    moved (407, 413), and the curated lines on ``nodes`` (542)."""
    _attach_curated(payload, store, config, nodes, caller_root)
    stored_records = records.load_selected(
        store.get_meta(records.RECORDS_META_KEY),
        store.get_meta(records.RECORDS_ATTRIBUTES_META_KEY),
        wanted,
    )
    rows = records.attached(stored_records or [], [qname], via=False)
    if rows:
        payload["records"] = rows
        attach_rules_stale(payload, config, relabel=False)
    return payload


def _attach_pointers(
    payload: dict[str, object],
    store: GraphStore,
    node: Mapping[str, object],
    candidates: Sequence[Mapping[str, object]],
    ambiguity: str | None = None,
    *,
    every_definition: bool = True,
) -> None:
    """Where else this code lives — overrides, aliases, the definitions that did not answer (394,
    403); omitted when empty."""
    payload.update(implemented_by(store, node))
    named = aliases(store, str(node["qualified_name"]))
    if named:
        payload[ALIASES_FIELD] = named
    if candidates and ambiguity:
        payload[AMBIGUITY_FIELD] = ambiguity
        # Labelled, so even one other definition is named: the >1 rule is for an unlabelled list.
        sites = definition_sites([dict(c) for c in candidates[1:]])
        if ambiguity == DEFINITION_PRECEDENCE and every_definition:
            # A path_prefix hid rows: the best one left is not proven live, so no state is named.
            # The declared order names the live one; each other definition says what supersedes it.
            states = definition_states([dict(c) for c in candidates], declared_precedence(store))
            payload[DEFINITION_STATE_FIELD] = states[0]["state"]
            for site, state in zip(sites, states[1:], strict=True):
                site[DEFINITION_STATE_FIELD] = state["state"]
                if "superseded_by" in state:
                    site["superseded_by"] = state["superseded_by"]
        payload[AMBIGUOUS_DEFINITIONS] = sites


def _int(value: object) -> int:
    """A stored or parsed line number, which is always an int by the contract."""
    if not isinstance(value, int):
        raise TypeError(f"line must be int, got {type(value).__name__}")
    return value


def _parsed_node(config: Config, rel: str, qname: str) -> dict[str, object] | None:
    """The one node ``qname`` names in ``rel``'s current bytes, parsed and never stored (365)."""
    try:
        parsed = parse_file(config, rel)
    except (OSError, TimeoutError):
        return None
    if parsed is None or not parsed[1].ok:
        return None
    hits = [n for n in parsed[1].nodes if n.get("qualified_name") == qname]
    if len(hits) != 1:
        return None
    # Shaped as a stored row (JSON text for `extra` and friends), so row readers agree.
    node = {key: stored(value) for key, value in hits[0].items()}
    node.setdefault("file_path", rel)
    return node


def _outside_root_refusal(
    qname: str, rel: str, node: dict[str, object], config: Config, detail_level: str
) -> dict[str, object]:
    """375: the row's file now resolves out of the repo — no text and no graph field leaves."""
    return _result(
        qname,
        "",
        detail_level=detail_level,
        db_path=str(config.db_path),
        index_root=config.index_root,
        found=True,
        stale=False,
        reason=REASON_PATH_OUTSIDE_ROOT,
        file=rel,
        stub=is_stub(node.get("extra")),
    )


def _require_pattern(
    pattern: str | None, *, regex: bool, context: int | None
) -> re.Pattern[str] | None:
    """The compiled, case-insensitive search a ``pattern`` asks for, refused at the entry (R5.11).

    A literal is escaped; a regex passes the rules file's safety check first (430), whose refusal
    names the rule it broke; ``pattern_regex`` or ``context`` alone is refused, never ignored.
    """
    if pattern is None:
        if regex or context is not None:
            raise ValueError("pattern_regex and context need a pattern")
        return None
    if not pattern:
        raise ValueError("pattern must not be empty")
    bad = isinstance(context, bool) or not 0 <= (context or 0) <= PATTERN_CONTEXT_MAX
    if context is not None and bad:
        raise ValueError(f"context must be 0–{PATTERN_CONTEXT_MAX}, got {context}")
    if not regex:
        return re.compile(re.escape(pattern), re.IGNORECASE)
    try:
        checked = checked_pattern(pattern, "read_symbol pattern")
    except (ConfigError, re.error) as refused:
        raise ValueError(str(refused)) from refused
    return re.compile(checked.pattern, re.IGNORECASE)


def _pattern_payload(
    payload: dict[str, object], lines: list[str], first: int, opts: _BodyOpts
) -> dict[str, object]:
    """Each matching line of ``lines`` (``first`` is the first one's number) with its context,
    overlapping windows merged, every line numbered; the first ``PATTERN_MATCH_CAP`` matches."""
    assert opts.pattern is not None
    hits = [index for index, text in enumerate(lines) if opts.pattern.search(text)]
    shown = hits[:PATTERN_MATCH_CAP]
    windows: list[list[int]] = []
    for index in shown:
        lo, hi = max(0, index - opts.context), min(len(lines) - 1, index + opts.context)
        if windows and lo <= windows[-1][1] + 1:
            windows[-1][1] = max(windows[-1][1], hi)
        else:
            windows.append([lo, hi])
    matched = set(hits)  # a match past the cap inside a shown window still reads as one
    payload["pattern_matches"] = len(hits)
    payload["pattern_hunks"] = [
        dict(
            line_start=first + lo,
            line_end=first + hi,
            lines=[
                f"{first + i}{'>' if i in matched else ':'} {lines[i]}" for i in range(lo, hi + 1)
            ],
        )
        for lo, hi in windows
    ]
    if len(hits) > len(shown):
        payload["pattern_truncated"] = True
    return payload


def _effective_body_cap(opts: _BodyOpts) -> int | None:
    """None = unlimited; otherwise the inclusive line ceiling before elision."""
    if opts.full_body:
        return None
    if opts.max_lines is not None:
        return opts.max_lines
    return BODY_LINE_THRESHOLD


def _found_body_payload(
    qname: str,
    path: Path,
    rel: str,
    decl_start: int,
    decl_end: int,
    *,
    root: Path,
    detail_level: str,
    db_path: str,
    index_root: str,
    reason: str,
    stub: bool,
    body_opts: _BodyOpts,
) -> dict[str, object]:
    """Build a found-hit payload, applying range / elision / full-body policy (288)."""
    if not resolves_inside(root, path):
        # 375: indexed as a file, since swapped for a link out of the repo — no text leaves.
        return _result(
            qname,
            "",
            detail_level=detail_level,
            db_path=db_path,
            index_root=index_root,
            found=True,
            stale=False,
            reason=REASON_PATH_OUTSIDE_ROOT,
            file=rel,
            stub=stub,
        )
    span = declaration_line_count(decl_start, decl_end)
    if body_opts.pattern is not None:
        lo, hi = decl_start, decl_end
        if body_opts.range_start is not None and body_opts.range_end is not None:
            lo, hi = clamp_line_range(
                decl_start, decl_end, from_line=body_opts.range_start, to_line=body_opts.range_end
            )
        searched = declaration_slice(path, lo, hi, root=root, include_comments=False)
        # The header is the signature line; the span searched rides beside it (449 scope 3).
        payload = _result(
            qname,
            declaration_slice(path, decl_start, decl_start, root=root, include_comments=False),
            detail_level=detail_level,
            db_path=db_path,
            index_root=index_root,
            found=True,
            stale=False,
            reason=reason,
            file=rel,
            line_start=decl_start,
            line_end=decl_start,
            stub=stub,
        )
        payload["line_count"] = span
        payload["pattern_span"] = dict(line_start=lo, line_end=hi)
        return _pattern_payload(payload, searched.splitlines(), lo, body_opts)
    if body_opts.range_start is not None and body_opts.range_end is not None:
        start, end = clamp_line_range(
            decl_start,
            decl_end,
            from_line=body_opts.range_start,
            to_line=body_opts.range_end,
        )
        source = declaration_slice(path, start, end, root=root, include_comments=False)
        return _result(
            qname,
            source,
            detail_level=detail_level,
            db_path=db_path,
            index_root=index_root,
            found=True,
            stale=False,
            reason=reason,
            file=rel,
            line_start=start,
            line_end=end,
            stub=stub,
        )
    cap = _effective_body_cap(body_opts)
    if cap is not None and span > cap:
        # Signature only — line_start/line_end match source (163); full span is line_count + hint.
        signature = declaration_slice(
            path, decl_start, decl_start, root=root, include_comments=False
        )
        payload = _result(
            qname,
            signature,
            detail_level=detail_level,
            db_path=db_path,
            index_root=index_root,
            found=True,
            stale=False,
            reason=reason,
            file=rel,
            line_start=decl_start,
            line_end=decl_start,
            stub=stub,
        )
        payload["body_elided"] = True
        payload["line_count"] = span
        return attach_try_instead(
            payload,
            TRY_INSTEAD_FILE_OUTLINE,
            _body_elided_hint(decl_start, decl_end, max_lines=body_opts.max_lines),
        )
    source = _slice(path, decl_start, decl_end, detail_level, root=root)
    return _result(
        qname,
        source,
        detail_level=detail_level,
        db_path=db_path,
        index_root=index_root,
        found=True,
        stale=False,
        reason=reason,
        file=rel,
        line_start=decl_start,
        line_end=decl_end,
        stub=stub,
    )


def _attach_stored_fields(
    payload: dict[str, object],
    store: GraphStore,
    node: Mapping[str, object],
    *,
    stored_fields: bool,
) -> None:
    """List populated NODE_FIELDS + extra keys; Column also lists 239's REFERENCES pair (250)."""
    if not stored_fields:
        return
    node_fields = [
        field
        for field in contract.NODE_FIELDS
        if field != "extra" and _field_is_populated(node, field)
    ]
    extra = parse_json_field(node.get("extra"), {})
    extra_keys = sorted(str(key) for key in extra) if isinstance(extra, dict) else []
    block: dict[str, object] = {"node_fields": node_fields, "extra_keys": extra_keys}
    if str(node["kind"]) == contract.COLUMN_KIND:
        resolved, unresolved = _column_reference_targets(store, str(node["qualified_name"]))
        block["references"] = resolved
        block["references_unresolved"] = unresolved
    payload["stored_fields"] = block


def _field_is_populated(node: Mapping[str, object], field: str) -> bool:
    try:
        value = node[field]
    except (KeyError, IndexError):
        return False
    return value is not None and value != ""


def _attach_columns(
    payload: dict[str, object],
    store: GraphStore,
    node: dict[str, object],
    *,
    config: Config,
    limit: int | None,
    offset: int,
) -> None:
    """Surface a Table's columns via CONTAINS; non-Table stays byte-identical (248 / 061)."""
    if str(node["kind"]) != contract.TABLE_KIND:
        return
    # The CREATE header is a point, not the product — columns are the answer (AC1).
    payload["source"] = ""
    payload.pop("body_elided", None)
    payload.pop("line_count", None)
    payload.pop("try_instead", None)
    payload.pop("try_instead_hint", None)
    edges = store.edges_by_source(
        str(node["qualified_name"]),
        kinds=(contract.CONTAINS,),
        limit=_CONTAINS_WALK,
    )
    if len(edges) >= _CONTAINS_WALK:
        # Past one walk the column list and `total_count` are both short. Say so rather than let a
        # capped scan read as the whole table (R5.6).
        payload["columns_scan_capped_to"] = _CONTAINS_WALK
    # `_EDGE_ORDER` alphabetises target_raw; edge id preserves DDL emission order (scan.js).
    # Filter to Column before paging — Table also CONTAINS ForeignKey (scan.js / 236).
    candidates: list[str] = []
    seen: set[str] = set()
    for edge in sorted(edges, key=lambda row: int(str(row["id"]))):
        qname = str(edge.get("target_qname") or edge["target_raw"])
        if qname in seen:
            continue
        seen.add(qname)
        candidates.append(qname)
    found_all = (
        store.nodes_by_qualified_names(candidates, kind=contract.COLUMN_KIND, limit=1)
        if candidates
        else {}
    )
    ordered = [qname for qname in candidates if found_all.get(qname)]
    if not ordered:
        payload["no_indexed_columns"] = True
        return
    cap, clamped = clamp_limit(limit, config.page_limit)
    page_qnames = ordered[offset : offset + cap]
    columns = [_column_row(found_all[qname][0]) for qname in page_qnames]
    total = len(ordered)
    payload["columns"] = columns
    payload["total_count"] = total
    payload["results_offset"] = offset
    truncated = offset + len(page_qnames) < total
    payload["truncated"] = truncated
    attach_limit_capped(payload, cap=cap, clamped=clamped)
    if truncated:
        attach_result_kinds(payload, {contract.COLUMN_KIND: total})


def _column_row(node: dict[str, object]) -> dict[str, object]:
    """One column: name + declared type + DEFAULT when present. Never invent 247 fields (R5.6)."""
    entry: dict[str, object] = {"name": str(node["name"])}
    extra_raw = node.get("extra")
    extra: dict[str, object] = {}
    if isinstance(extra_raw, str) and extra_raw:
        try:
            parsed = json.loads(extra_raw)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, dict):
            extra = parsed
    elif isinstance(extra_raw, dict):
        extra = extra_raw
    typ = extra.get("type") or extra.get("data_type")
    if isinstance(typ, str) and typ:
        entry["type"] = typ
    default = extra.get("default")
    if isinstance(default, str):
        entry["default"] = default
    return entry


def _attach_params(
    payload: dict[str, object],
    store: GraphStore,
    node: dict[str, object],
    file_path: str,
) -> None:
    """Surface ``params`` when the stamp says the adapter captures them; else disclose (242).

    Callable kinds only: a Class has no parameter list, so both the field and its disclosure
    would be a claim about a question the subject never asks (061 omit-when-empty, R5.6).
    """
    if str(node["kind"]) not in contract.CALLABLE_KINDS:
        return
    caps = store.stamped_capabilities_by_language()
    language = store.language_of_file(file_path)
    if caps is None or language is None or not (caps.get(language) or {}).get("params", False):
        payload["params_not_captured_by_adapter"] = True
        return
    params_raw = parse_json_field(node.get("params"), [])
    params: list[dict[str, object]] = []
    if isinstance(params_raw, list):
        for item in params_raw:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                continue
            entry: dict[str, object] = {"name": item["name"]}
            typ = item.get("type")
            if isinstance(typ, str):
                entry["type"] = typ
            params.append(entry)
    payload["params"] = params


def _attach_supertypes(
    payload: dict[str, object],
    store: GraphStore,
    node: dict[str, object],
    file_path: str,
) -> None:
    """Surface EXTENDS/IMPLEMENTS for Class/Interface; disclose when adapter omits them (285)."""
    if str(node["kind"]) not in contract.SUPERTYPE_SUBJECT_KINDS:
        return
    caps = store.stamped_capabilities_by_language()
    language = store.language_of_file(file_path)
    if (
        caps is None
        or language is None
        or not (caps.get(language) or {}).get("inheritance", False)
    ):
        payload["supertypes_not_captured_by_adapter"] = True
        return
    edges = store.edges_by_source(
        str(node["qualified_name"]),
        kinds=contract.IMPL_KINDS,
        limit=_CONTAINS_WALK,
    )
    if not edges:
        return  # Declares none — omit, never an empty list (061 / R5.6).
    # Edge id preserves declaration order (same rule as Table columns / 248).
    ordered = sorted(edges, key=lambda row: int(str(row["id"])))
    rows: list[dict[str, object]] = []
    for edge in ordered:
        kind = str(edge["kind"])
        linked = edge.get("target_qname")
        entry: dict[str, object] = {"kind": kind}
        if isinstance(linked, str) and linked:
            entry["qname"] = linked
        else:
            entry["name"] = str(edge["target_raw"])
            entry["unresolved"] = True
        rows.append(entry)
    payload["supertypes"] = rows


def _attach_mirror_twin(
    payload: dict[str, object],
    store: GraphStore,
    file_path: str,
    *,
    kind: str,
    name: str,
) -> None:
    """Name an indexed mirror twin on a found hit, or the honest negative (286/331).

    Every kind on a stamped pair — the belief "this is the code that runs" forms on Class
    and Method alike (ticket Scope). No stamp ⇒ no cost (061).
    """
    from code_atlas.mirror_search import attach_mirror_read_fields, load_mirror_search_stamp

    stamp = load_mirror_search_stamp(store)
    if not stamp or not stamp.get("pairs"):
        return
    indexed = frozenset(store.file_paths())
    if attach_mirror_read_fields(
        payload,
        file_path,
        stamp,
        indexed,
        kind=kind,
        name=name,
        store=store,
    ):
        attach_authoritative_caveats(payload, [CAVEAT_MIRROR_TWIN])


def _apply_path_prefix(
    rows: list[dict[str, object]],
    path_prefix: str | None,
    *,
    qname: str,
    detail_level: str,
    config: Config,
) -> tuple[list[dict[str, object]], dict[str, object] | None]:
    """Filter definition rows by path_prefix; empty ⇒ path_excluded naming where it is (327/339)."""
    if path_prefix is None:
        return rows, None
    kept = [row for row in rows if is_under_path_prefix(str(row["file_path"]), path_prefix)]
    if kept:
        return kept, None
    # The symbol is indexed, only outside the filter — search_symbol's shape for that miss (315).
    miss = _miss_result(
        qname, detail_level=detail_level, config=config, reason=REASON_PATH_EXCLUDED
    )
    miss["path_excluded"] = sorted({str(row["file_path"]) for row in rows})
    miss["path_prefix"] = path_prefix
    return [], miss


def _refuse_ambiguous(
    qname: str,
    rows: list[dict[str, object]],
    *,
    detail_level: str,
    config: Config,
) -> dict[str, object]:
    """No body when N>1 — list the sites; never reason=ok with empty source (075/078)."""
    sites = definition_sites(rows)
    stub = any(is_stub(row.get("extra")) for row in rows)
    return attach_try_instead(
        attach_ambiguous_definitions(
            _result(
                qname,
                "",
                detail_level=detail_level,
                db_path=str(config.db_path),
                index_root=config.index_root,
                found=False,
                stale=False,
                reason=REASON_SUBJECT_AMBIGUOUS,
                stub=stub,
            ),
            sites,
        ),
        TRY_INSTEAD_READ_SYMBOL,
        TRY_INSTEAD_HINT_PATH_PREFIX,
    )


def _separator_normalised_hit(
    store: GraphStore,
    config: Config,
    qname: str,
    *,
    detail_level: str,
    fetch_limit: int,
    guard: FreshnessGuard,
    stored_fields: bool = False,
    body_opts: _BodyOpts | None = None,
) -> dict[str, object] | None:
    """If the last separator spelled as MEMBER_SEPARATOR uniquely hits, return that near-miss (249).

    Keeps the asked ``qname`` and sets ``reason=separator_normalised`` — never ``ok`` (R5.6).
    """
    opts = body_opts if body_opts is not None else _BodyOpts()
    alt = contract.member_separator_variant(qname)
    if alt is None:
        return None
    rows = list(store.nodes_by_qualified_name(alt, limit=fetch_limit))
    if len(rows) != 1:
        return None
    node = rows[0]
    rel = str(node["file_path"])
    if not resolves_inside(config.root, config.root / rel):
        return _outside_root_refusal(qname, rel, node, config, detail_level)
    status = guard.ensure(rel)
    if status == "stale":
        return attach_try_instead(
            _result(
                qname,
                "",
                detail_level=detail_level,
                db_path=str(config.db_path),
                index_root=config.index_root,
                found=False,
                stale=True,
                reason=REASON_INDEX_STALE,
            ),
            TRY_INSTEAD_FILE_OUTLINE,
        )
    if status == "repaired":
        rows = list(store.nodes_by_qualified_name(alt, limit=fetch_limit))
        if len(rows) != 1:
            return None
        node = rows[0]
        rel = str(node["file_path"])
    path = config.root / rel
    start_raw = node["line_start"]
    if not isinstance(start_raw, int):
        raise TypeError(f"line_start must be int, got {type(start_raw).__name__}")
    start = start_raw
    end_raw = node["line_end"]
    end = end_raw if isinstance(end_raw, int) else start
    payload = _found_body_payload(
        qname,
        path,
        rel,
        start,
        end,
        root=config.root,
        detail_level=detail_level,
        db_path=str(config.db_path),
        index_root=config.index_root,
        reason=REASON_SEPARATOR_NORMALISED,
        stub=is_stub(node.get("extra")),
        body_opts=opts,
    )
    if payload.get("reason") == REASON_PATH_OUTSIDE_ROOT:
        return payload
    if detail_level == "standard":
        _attach_params(payload, store, node, rel)
    _attach_stored_fields(payload, store, node, stored_fields=stored_fields)
    attach_other_indexed_files_drifted(payload, guard)
    # Prefer the member-separator hint; keep an elision route if the body was also elided.
    if payload.get("body_elided") is True:
        return payload
    return attach_try_instead(payload, TRY_INSTEAD_FILE_OUTLINE, TRY_INSTEAD_HINT_MEMBER_SEPARATOR)


def _resolve_miss(
    store: GraphStore,
    config: Config,
    qname: str,
    *,
    detail_level: str,
    fetch_limit: int,
) -> tuple[str, list[dict[str, object]], dict[str, object] | None]:
    """Classify an exact miss: re-point a unique candidate (returns its rows), else a truthful miss.

    Returns ``(qname, rows, miss)`` — when ``rows`` is non-empty the caller reads on with the
    (possibly re-pointed) ``qname``; when ``miss`` is set the caller returns it verbatim.
    """
    resolution = classify_missing_subject(store, qname, limit=config.page_limit)
    if resolution.status == "resolved_unique":
        rows = list(store.nodes_by_qualified_name(resolution.qname, limit=fetch_limit))
        if rows:
            return resolution.qname, rows, None
    if resolution.status == "ambiguous":
        return (
            qname,
            [],
            attach_name_not_qualified(
                _miss_result(
                    qname,
                    detail_level=detail_level,
                    config=config,
                    reason=REASON_NAME_NOT_QUALIFIED,
                ),
                resolution.candidate_count,
            ),
        )
    if resolution.status == "untracked":
        return (
            qname,
            [],
            shape_exact_miss(
                _miss_result(
                    qname,
                    detail_level=detail_level,
                    config=config,
                    reason=REASON_NO_SUCH_SYMBOL,
                ),
                resolution,
            ),
        )
    return (
        qname,
        [],
        shape_exact_miss(
            _miss_result(
                qname, detail_level=detail_level, config=config, reason=REASON_NO_SUCH_SYMBOL
            ),
            resolution,
        ),
    )


def _miss_result(
    qname: str, *, detail_level: str, config: Config, reason: str
) -> dict[str, object]:
    """A not-found payload that names which kind of nothing this is — never reason=ok (075)."""
    return _result(
        qname,
        "",
        detail_level=detail_level,
        db_path=str(config.db_path),
        index_root=config.index_root,
        found=False,
        reason=reason,
    )


def _slice(path: Path, line_start: int, line_end: int, detail_level: str, *, root: Path) -> str:
    """``standard`` = declaration + docblock above; ``minimal`` = the declaration range alone (163).

    ``minimal``'s slice matches its own ``line_start``/``line_end``, closing the 8-H mismatch where
    ``source`` silently carried the comment block the range did not name.
    """
    return declaration_slice(
        path, line_start, line_end, root=root, include_comments=detail_level != "minimal"
    )


def _empty(
    qname: str,
    *,
    detail_level: str,
    db_path: str,
    index_root: str,
    answered_about_ref: str | None = None,
) -> dict[str, object]:
    del db_path
    from code_atlas.tools.nav_result import attach_answered_about_ref

    return attach_answered_about_ref(
        {
            "indexed": False,
            "qname": qname,
            "found": False,
            "stale": False,
            "source": "",
            "index_root": index_root,
            **maybe_server_provenance(detail_level),
        },
        answered_about_ref,
    )


def _result(
    qname: str,
    source: str,
    *,
    detail_level: str,
    db_path: str,
    index_root: str,
    found: bool,
    stale: bool = False,
    reason: str | None = None,
    file: str | None = None,
    line_start: int | None = None,
    line_end: int | None = None,
    stub: bool = False,
    answered_about_ref: str | None = None,
) -> dict[str, object]:
    del db_path
    from code_atlas.tools.nav_result import attach_answered_about_ref

    payload: dict[str, object] = {
        "indexed": True,
        "qname": qname,
        "found": found,
        "stale": stale,
        "source": source,
        "index_root": index_root,
    }
    if reason is not None:
        payload["reason"] = reason
    if file is not None:
        payload["file"] = file
    if found and not stale and line_start is not None:
        payload["line_start"] = line_start
        payload["line_end"] = line_end
    if stub:
        payload[contract.STUB_FLAG] = True
    payload.update(maybe_server_provenance(detail_level))
    return attach_answered_about_ref(payload, answered_about_ref)
