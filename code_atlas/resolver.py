"""Generic cross-file edge linking — FQN / name / path → node, no language branches (§8.2)."""

from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib import PurePosixPath
from typing import NamedTuple

from code_atlas import contract
from code_atlas.store import ROW_LANGUAGE, DeltaScope, GraphStore, NamedMember

# RESOLVED is strongest; DYNAMIC is weakest — never promote a weaker incoming claim (R5.2).
_TIER_STRENGTH = {tier: index for index, tier in enumerate(contract.CONFIDENCE_TIERS)}

# How many unresolved edges to pull into Python at once (M4 — avoid loading the whole table).
_RESOLVE_BATCH = 1000

# Path-shaped kinds must not also be FQN-resolved (would double-link the same edge id).
assert not (set(contract.PATH_EDGE_KINDS) & contract.FQN_EDGE_KINDS)
# The only kinds a resolve links; any other unresolved row is never read (496).
_LINKED_KINDS: tuple[str, ...] = tuple(
    sorted({*contract.PATH_EDGE_KINDS, *contract.FQN_EDGE_KINDS})
)
# What a path-shaped edge resolves to.
_FILE_KIND = "File"


_BARE_NAME_KIND = "Method"
# Bare CALLS → unique same-language Function (214). Not the Method HEURISTIC fallback.
_UNIQUE_FUNCTION_KIND = "Function"
# WRITES CI targets (215). One name each — never a multi-kind vocab literal (R3.2).
_TABLE_KIND = "Table"
# Kinds whose exact-FQN miss retries T-SQL's case-insensitive, default-schema rule (215/321/517).
# The resolver's own set, not a contract subset: 022 AC3 keeps tier-2 words out of those (197-C3).
_SCHEMA_OBJECT_KINDS: tuple[str, ...] = (
    contract.WRITES,
    contract.DELETES,
    contract.ALTERS,
)
_COLUMN_KIND = "Column"
# A view is a schema object (402): a case- or schema-mismatched ALTER VIEW links as a table's.
_VIEW_KIND = contract.VIEW_KIND

# ``\A::m()::b()::c`` is m's type, then b on that, then c on that — the separator between steps.
_CHAIN_STEP = contract.TYPE_OF_SUFFIX + contract.MEMBER_SEPARATOR
# How many member types one receiver may be walked through. Real chains are a handful long; the
# bound is what stops a pathological or cyclic one from costing a round per element.
_MAX_CHAIN_STEPS = 8
# Same-basename files one path tail is checked against; past it the tail is left unlinked (353).
_MAX_SUFFIX_CANDIDATES = 256
# How wide a subtype fan-out may go before the answer stops being worth the rows it costs.
_MAX_SUBTYPES = 64


def _alias_preimages(keys: set[str], aliases: Mapping[str, str]) -> set[str]:
    """Every ``target_raw`` whose alias-followed lookup key is in ``keys`` (096).

    ``_lookup_raw`` rewrites a raw through the alias map — whole name and container alike — so a
    scope compared against raw text alone would skip an edge naming the alias of a delta's class.
    """
    if not aliases:
        return set()
    inverse: dict[str, set[str]] = {}
    for alias, real in aliases.items():
        inverse.setdefault(real, set()).add(alias)

    def sources(real: str) -> set[str]:
        """Walk the alias map backwards; the ``found`` guard makes a cycle terminate."""
        found: set[str] = set()
        pending = [real]
        while pending:
            for alias in inverse.get(pending.pop(), ()):
                if alias not in found:
                    found.add(alias)
                    pending.append(alias)
        return found

    extra: set[str] = set()
    for key in keys:
        extra.update(sources(key))
        container, member = contract.split_qname(key)
        if container is not None:
            extra.update(contract.join_qname(alias, member) for alias in sources(container))
    return extra


def file_surface(store: GraphStore) -> frozenset[str]:
    """Every ``File`` qname: the whole lookup surface of a path-shaped edge (496)."""
    return store.node_qnames_of_kind(_FILE_KIND)


def target_surface(
    store: GraphStore, paths: Sequence[str]
) -> dict[str, tuple[tuple[object, ...], ...]]:
    """What this resolver reads of each file when linking another file's edge (498).

    Its nodes and the hierarchy and alias rows; a ``body_hash`` moves on every body edit and is
    never read here, so an edit that leaves the rest equal links every other file's edges as before.
    """
    return store.resolution_surface(
        paths,
        edge_kinds=(*contract.INHERIT_KINDS, contract.ALIASES),
        ignore_extra=(contract.BODY_HASH,),
    )


def delta_scope(
    store: GraphStore,
    files: Sequence[str],
    *,
    aliases: Mapping[str, str] | None = None,
    files_fixed: bool = False,
    freed_raws: Collection[str] = (),
) -> DeltaScope:
    """The keys a delta could newly satisfy: qnames it declares, plus bare method names (096).

    An FQN edge resolves by ``target_raw``; the unmatched-CALLS second pass resolves by bare
    name. Those two are the whole lookup surface, so they are the whole key set — widened by the
    aliases of each key, because ``_lookup_raw`` reaches a key through the alias map too.

    ``files_fixed`` says the ``file_surface`` is the one the last resolve saw. A path edge outside
    the delta's files can then resolve no differently, so the path kinds are scoped too (496).

    ``freed_raws`` are the raws whose name one node now holds alone (:func:`name_match_moves`).
    """
    keys = set(store.qnames_in_files(files))
    keys.update(store.node_names_in_files(files, kind=_BARE_NAME_KIND))
    keys.update(freed_raws)
    keys.update(_alias_preimages(keys, store.alias_targets() if aliases is None else aliases))
    # A tail links by how many files end with it, so a file the delta removed can free one (504).
    keys.update(store.waiting_tail_raws(sorted(contract.FQN_EDGE_KINDS)))
    return DeltaScope(
        files=tuple(files),
        keys=tuple(sorted(keys)),
        scoped_kinds=tuple(
            sorted({*contract.FQN_EDGE_KINDS, *(contract.PATH_EDGE_KINDS if files_fixed else ())})
        ),
    )


class NameHolders(NamedTuple):
    """The nodes of some files that a bare name can link to (521/522)."""

    methods: set[NamedMember]
    objects: set[NamedMember]


def name_holders(store: GraphStore, files: Sequence[str]) -> NameHolders:
    """The methods, tables and views of ``files`` — taken before a delta parses them (521)."""
    return NameHolders(
        store.members_in_files(files, kind=_BARE_NAME_KIND),
        store.members_in_files(files, kind=_TABLE_KIND)
        | store.members_in_files(files, kind=_VIEW_KIND),
    )


def name_match_moves(
    store: GraphStore, files: Collection[str], before: NameHolders
) -> tuple[set[str], set[str]]:
    """What a delta did to name matches: ``(qnames no longer alone, raws it may now link)`` (521).

    A name links only while one node holds it, so a rival in ``files`` changes edges in files the
    delta never parsed. ``before`` is :func:`name_holders` of the same files, pre-parse.
    """
    now = name_holders(store, sorted(files))
    lost, freed = _method_moves(store, files, before.methods, now.methods)
    lost_objects, freed_objects = _object_moves(store, files, before.objects, now.objects)
    return lost | lost_objects, freed | freed_objects


def _object_moves(
    store: GraphStore, files: Collection[str], before: set[NamedMember], now: set[NamedMember]
) -> tuple[set[str], set[str]]:
    """:func:`name_match_moves` for tables and views, whose names fold and hold columns (522)."""
    if not before and not now:
        return set(), set()
    names = {member.name.casefold() for member in before | now}
    after = {
        member
        for kind in (_TABLE_KIND, _VIEW_KIND)
        for member in store.members_of_kind(kind)
        if member.name.casefold() in names
    }
    holders: dict[str, set[str]] = {}
    held: dict[str, set[str]] = {}
    for member in {m for m in after if m.file_path not in files} | before:
        held.setdefault(member.name.casefold(), set()).add(member.qname)
    for member in after:
        holders.setdefault(member.name.casefold(), set()).add(member.qname)
    lost: set[str] = set()
    for name, qnames in held.items():
        if len(qnames) == 1 and holders.get(name) != qnames:
            lost |= qnames
    if lost:
        homes = sorted({member.file_path for member in after if member.qname in lost})
        inside = tuple(qname + contract.MEMBER_SEPARATOR for qname in lost)
        lost.update(q for q in store.qnames_in_files(homes) if q.startswith(inside))
    # A column added to a table nobody rivals frees its bare readers too, so no compare here.
    alone = {name for name, qnames in holders.items() if len(qnames) == 1}
    return lost, set(store.waiting_object_raws(alone, (*_SCHEMA_OBJECT_KINDS, contract.READS)))


def _method_moves(
    store: GraphStore, files: Collection[str], before: set[NamedMember], now: set[NamedMember]
) -> tuple[set[str], set[str]]:
    """What a delta did to method names, which are exact and kept apart by language (521)."""
    names = {member.name for member in before ^ now}
    if not names:
        return set(), set()
    after = store.members_named(sorted(names), kind=_BARE_NAME_KIND)
    held_before = _holders({m for m in after if m.file_path not in files} | before, names)
    held_after = _holders(after, names)
    lost: set[str] = set()
    freed: set[str] = set()
    for key in held_before.keys() | held_after.keys():
        was, now_held = held_before.get(key, set()), held_after.get(key, set())
        if was == now_held:
            continue
        if len(was) == 1:
            lost |= was
        if len(now_held) == 1:
            freed.add(key[0])
    return lost, freed | set(store.waiting_chain_raws(freed))


def _holders(
    members: Collection[NamedMember], names: Collection[str]
) -> dict[tuple[str, str | None, bool], set[str]]:
    """The qnames behind each ``(name, language, seen from a test)``: a test sees both roles."""
    held: dict[tuple[str, str | None, bool], set[str]] = {}
    for member in members:
        if member.name not in names:
            continue
        held.setdefault((member.name, member.language, True), set()).add(member.qname)
        if not member.is_test:
            held.setdefault((member.name, member.language, False), set()).add(member.qname)
    return held


def resolve_edges(
    store: GraphStore,
    *,
    max_candidates: int,
    file_path: str | None = None,
    delta: DeltaScope | None = None,
    on_batch: Callable[[], None] | None = None,
    casefold_languages: Collection[str] | None = None,
) -> int:
    """Link bare edges after every node exists; ``max_candidates`` caps multi-match HEURISTIC.

    When ``file_path`` is set, only unresolved edges from that file are considered (read-through
    reparse). Full builds omit it so the whole unresolved set is linked.

    ``delta`` narrows the FQN-resolved kinds to the edges an incremental could have changed the
    answer for (096). It is equivalent to a full pass only while the alias map is unchanged —
    the caller owns that check, because only it can snapshot the map before the parse.

    ``on_batch`` fires once per streamed batch after it is applied (290). Coarse throttle is the
    batch itself (``_RESOLVE_BATCH``); the sink does not time-throttle when ``total`` is unset.

    ``casefold_languages`` are the languages whose adapters announce
    ``case_insensitive_routines`` (448); ``None`` reads them from the last build's stamp.

    Returns the number of **sibling rows inserted**. They are rows this run wrote, and the build
    report has to count them or it reports a graph smaller than the one it just made (task 051).
    """
    inserted = 0
    # Alias FQN → real FQN from ALIASES edges (source → target_raw); remaps CALLS/NEW (task 030).
    # Built once: every ALIASES row is in the store before resolve runs (full parse first).
    alias_map = store.alias_targets()
    # Same reason as the alias map: every hierarchy edge is in the store before resolve runs.
    parent_map = store.hierarchy_parents()
    # The call site's language, for the bare-name fallback below (204). Same one-map-per-run shape.
    file_languages = store.file_languages()
    folding = tuple(
        sorted(
            routine_casefold_languages(store.stamped_capabilities_by_language())
            if casefold_languages is None
            else casefold_languages
        )
    )
    for batch in store.iter_unresolved_edges(
        batch_size=_RESOLVE_BATCH,
        skip_dynamic=True,
        file_path=file_path,
        delta=delta,
        kinds=_LINKED_KINDS,
    ):
        links: list[tuple[int, str, str]] = []
        siblings: list[dict[str, object]] = []
        paths: list[dict[str, object]] = []
        symbols: list[dict[str, object]] = []
        for edge in batch:
            kind = str(edge["kind"])
            if kind in contract.PATH_EDGE_KINDS:
                paths.append(edge)
            elif kind in contract.FQN_EDGE_KINDS:
                symbols.append(edge)

        path_keys = [_path_key(edge) for edge in paths]
        file_hits = store.nodes_by_qualified_names(
            path_keys, kind="File", limit=2
        )
        tails: list[dict[str, object]] = []
        for edge, path in zip(paths, path_keys, strict=True):
            hits = file_hits.get(path, [])
            if len(hits) != 1:
                if edge["confidence_tier"] == "HEURISTIC":
                    tails.append(edge)
                continue
            tier = _weaker_tier(str(edge["confidence_tier"]), "RESOLVED")
            links.append((int(str(edge["id"])), str(hits[0]["qualified_name"]), tier))
        _link_by_path_suffix(store, tails, links)

        lookup_raws = [
            _lookup_raw(str(edge["target_raw"]), edge["kind"], alias_map)
            for edge in symbols
        ]
        qname_hits = store.nodes_by_qualified_names(lookup_raws, limit=max_candidates)
        by_name: list[tuple[dict[str, object], str]] = []
        slash_tails: list[dict[str, object]] = []
        bare_calls: list[tuple[dict[str, object], str, str]] = []
        inherited: list[tuple[dict[str, object], str, str]] = []
        deferred: list[tuple[dict[str, object], str, str]] = []
        writes_misses: list[dict[str, object]] = []
        for edge, lookup in zip(symbols, lookup_raws, strict=True):
            incoming = str(edge["confidence_tier"])
            hits = qname_hits.get(lookup, [])
            if hits:
                # The lookup key IS the qname, so a hit means the name resolved; N hits only means
                # N files declare it, which an edge storing a qname cannot record anyway (046).
                _queue_candidates(
                    edge, hits, _weaker_tier(incoming, "RESOLVED"), links, siblings
                )
                continue
            if lookup.startswith("/") and incoming == "HEURISTIC":
                slash_tails.append(edge)  # an adapter that knew the tail and not the root
                continue
            if edge["kind"] in _SCHEMA_OBJECT_KINDS or edge["kind"] == contract.READS:
                # Case / schema mismatch: exact FQN missed; unique CI link is T-SQL's rule (215).
                writes_misses.append(edge)
                continue
            if edge["kind"] != "CALLS":
                continue
            container, member = contract.split_qname(lookup)
            if container is None:
                # Bare: unique Function first (214); HEURISTIC Method is the leftover.
                bare_calls.append((edge, member, incoming))
                continue
            if (source := contract.split_type_of(container)) is not None:
                # The receiver is whatever ``source`` was declared to return, which lives in
                # another file — the one thing a single file cannot know (R3.3 / 137).
                deferred.append((edge, source, member))
            else:
                # A class does not have to declare what it inherits: the call names the class it
                # was made on, and an ancestor or trait declares the method (137).
                inherited.append((edge, container, member))

        _link_by_fqn_tail(store, slash_tails, links)
        unlinked = _resolve_inherited(
            store, inherited, parent_map, max_candidates, links, siblings
        )
        unlinked.extend(
            _resolve_deferred(store, deferred, parent_map, max_candidates, links, siblings)
        )
        by_name.extend(
            _resolve_subtypes(store, unlinked, parent_map, max_candidates, links, siblings)
        )
        for edge, name, incoming in _link_routines_casefold(
            store,
            _link_by_unique_function(store, bare_calls, file_languages, links, siblings),
            folding,
            file_languages,
            links,
            siblings,
        ):
            if incoming == "HEURISTIC":
                by_name.append((edge, name))

        _link_by_bare_name(store, by_name, file_languages, max_candidates, links, siblings)
        _link_writes_casefold(store, writes_misses, links, siblings)

        # One txn: kill between link and sibling insert must not leave under-linked parents.
        store.apply_resolution(links, siblings)
        inserted += len(siblings)
        if on_batch is not None:
            on_batch()
    return inserted


def _link_by_path_suffix(
    store: GraphStore,
    tails: Sequence[dict[str, object]],
    links: list[tuple[int, str, str]],
) -> None:
    """Link a HEURISTIC path edge to the one indexed file its ``/…`` tail ends (353).

    The adapter knows the tail and not the root it hangs from (a constant, a variable). Zero or
    two-or-more files ending with it leave the edge unlinked — never a pick (R5.6).
    """
    unique = _unique_tail_files(store, {str(edge["target_raw"]) for edge in tails})
    for edge in tails:
        found = unique.get(str(edge["target_raw"]))
        if found is not None:
            links.append((int(str(edge["id"])), found, "HEURISTIC"))


def _unique_tail_files(store: GraphStore, raws: Collection[str]) -> dict[str, str]:
    """Each ``/…`` tail mapped to the one indexed file it ends; zero or many are left out."""
    suffixes = {raw for raw in raws if raw.startswith("/") and len(raw) > 1}
    if not suffixes:
        return {}
    # A File node is named by its basename, so one indexed lookup finds every candidate.
    basenames = sorted({PurePosixPath(raw).name for raw in suffixes})
    files = store.nodes_by_names(basenames, kind="File", limit=_MAX_SUFFIX_CANDIDATES)
    unique: dict[str, str] = {}
    for raw in sorted(suffixes):
        candidates = files.get(PurePosixPath(raw).name, [])
        if len(candidates) >= _MAX_SUFFIX_CANDIDATES:
            continue  # the lookup was cut short, so a single match could hide a twin
        found = {
            str(node["qualified_name"])
            for node in candidates
            if f"/{node['qualified_name']}".endswith(raw)
        }
        if len(found) == 1:
            unique[raw] = found.pop()
    return unique


def _link_by_fqn_tail(
    store: GraphStore,
    tails: Sequence[dict[str, object]],
    links: list[tuple[int, str, str]],
) -> None:
    """Link a HEURISTIC FQN edge named ``/<tail>[::member]`` to the one file the tail ends.

    A ``::member`` links only to a member that file declares; zero or two files leave the edge
    unlinked, never a pick (R5.6). A link already made survives a twin added later, as
    353's does, until a full build.
    """
    split = {
        str(edge["target_raw"]): str(edge["target_raw"]).partition(contract.MEMBER_SEPARATOR)
        for edge in tails
    }
    unique = _unique_tail_files(store, {head for head, _, _ in split.values()})
    wanted = {
        f"{unique[head]}{sep}{member}" for head, sep, member in split.values() if head in unique
    }
    declared = store.nodes_by_qualified_names(sorted(wanted), limit=1) if wanted else {}
    for edge in tails:
        head, sep, member = split[str(edge["target_raw"])]
        if head not in unique:
            continue
        target = f"{unique[head]}{sep}{member}"
        if not sep or declared.get(target):
            links.append((int(str(edge["id"])), target, "HEURISTIC"))


def _link_writes_casefold(
    store: GraphStore,
    writes_misses: Sequence[dict[str, object]],
    links: list[tuple[int, str, str]],
    siblings: list[dict[str, object]],
) -> None:
    """Link a write whose exact FQN missed via a unique case-insensitive match (215/321/517).

    Unique means one qname, however many files declare it (334). Zero or two-or-more qnames
    leave the edge unlinked — ambiguity must not pick a twin.
    A table read naming a schema or a database means that one: only its case may differ (522).
    Uses Table/Column/View kinds only (contract vocabulary); never a language branch (R1.1).
    """
    if not writes_misses:
        return
    raws = [str(edge["target_raw"]) for edge in writes_misses]
    # Pass 1: unique casefold of the whole target_raw (schema.table or schema.table::col).
    ci_hits = store.nodes_by_qualified_names_casefold(raws, limit=2, distinct_qnames=True)
    remaining: list[dict[str, object]] = []
    for edge, raw in zip(writes_misses, raws, strict=True):
        hits = ci_hits.get(raw, [])
        if len(hits) == 1 and str(hits[0]["kind"]) in (_TABLE_KIND, _COLUMN_KIND, _VIEW_KIND):
            tier = _weaker_tier(str(edge["confidence_tier"]), "RESOLVED")
            _queue_candidates(edge, hits, tier, links, siblings)
            continue
        if edge["kind"] == contract.READS and "." in raw and contract.split_qname(raw)[0] is None:
            continue
        remaining.append(edge)
    if not remaining:
        return
    # Pass 2: unqualified / schema-mismatched table (::column) → unique Table by bare name.
    containers: list[str] = []
    members: list[str | None] = []
    for edge in remaining:
        container, member = contract.split_qname(str(edge["target_raw"]))
        if container is None:
            containers.append(member)
            members.append(None)
        else:
            bare = container.rsplit(".", 1)[-1]
            containers.append(bare)
            members.append(member)
    table_hits = store.nodes_by_names_casefold(
        containers, kind=_TABLE_KIND, limit=2, distinct_qnames=True
    )
    # A view has no columns, so only a whole-object target can name one.
    whole = [bare for bare, col in zip(containers, members, strict=True) if col is None]
    view_hits = (
        store.nodes_by_names_casefold(whole, kind=_VIEW_KIND, limit=2, distinct_qnames=True)
        if whole
        else {}
    )
    column_lookups: list[str] = []
    column_owners: list[tuple[dict[str, object], str]] = []
    for edge, bare, col in zip(remaining, containers, members, strict=True):
        tables = table_hits.get(bare, []) + (view_hits.get(bare, []) if col is None else [])
        if len(_distinct_qnames(tables)) != 1:
            continue
        table_qname = str(tables[0]["qualified_name"])
        if col is None:
            tier = _weaker_tier(str(edge["confidence_tier"]), "RESOLVED")
            _queue_candidates(edge, tables, tier, links, siblings)
            continue
        column_lookups.append(contract.join_qname(table_qname, col))
        column_owners.append((edge, table_qname))
    if not column_lookups:
        return
    # Prefer exact declared column qname under the unique table; fall back to CI on that join.
    exact = store.nodes_by_qualified_names(column_lookups, kind=_COLUMN_KIND, limit=2)
    need_ci = [
        qname for qname in column_lookups if len(_distinct_qnames(exact.get(qname, []))) != 1
    ]
    ci_cols = (
        store.nodes_by_qualified_names_casefold(
            need_ci, kind=_COLUMN_KIND, limit=2, distinct_qnames=True
        )
        if need_ci
        else {}
    )
    for (edge, _), qname in zip(column_owners, column_lookups, strict=True):
        hits = exact.get(qname, [])
        if len(_distinct_qnames(hits)) != 1:
            hits = ci_cols.get(qname, [])
        if len(_distinct_qnames(hits)) != 1:
            continue
        tier = _weaker_tier(str(edge["confidence_tier"]), "RESOLVED")
        _queue_candidates(edge, hits, tier, links, siblings)


def _link_by_unique_function(
    store: GraphStore,
    bare_calls: Sequence[tuple[dict[str, object], str, str]],
    file_languages: Mapping[str, str],
    links: list[tuple[int, str, str]],
    siblings: list[dict[str, object]],
) -> list[tuple[dict[str, object], str, str]]:
    """Link a bare CALLS to the sole same-language Function qname of that name (214/334).

    Zero or two-or-more qnames leave the edge unlinked — ambiguity must not pick a twin.
    Returns every edge this pass did not claim, for the HEURISTIC Method fallback.
    """
    # HEURISTIC bare calls belong to the Method fallback (054/204); only a claimed (non-guess)
    # bare target may bind to a unique Function (schema-unqualified EXEC — 214). An
    # all-HEURISTIC batch must cost no store query — the budget is O(1) per batch (027).
    grouped: dict[str | None, list[str]] = {}
    for edge, name, incoming in bare_calls:
        if incoming != "HEURISTIC":
            grouped.setdefault(_site_language(edge, file_languages), []).append(name)
    if not grouped:
        return list(bare_calls)
    hits_by_language = {
        language: store.nodes_by_names(
            names, kind=_UNIQUE_FUNCTION_KIND, limit=2, language=language, distinct_qnames=True
        )
        for language, names in grouped.items()
    }
    leftovers: list[tuple[dict[str, object], str, str]] = []
    for edge, name, incoming in bare_calls:
        language = _site_language(edge, file_languages)
        candidates = hits_by_language.get(language, {}).get(name, [])
        if incoming != "HEURISTIC" and len(candidates) == 1:
            _queue_candidates(
                edge, candidates, _weaker_tier(incoming, "RESOLVED"), links, siblings
            )
        else:
            leftovers.append((edge, name, incoming))
    return leftovers


def routine_casefold_languages(
    capabilities: Mapping[str, Mapping[str, bool]] | None,
) -> tuple[str, ...]:
    """The languages whose adapter announced ``case_insensitive_routines`` (448), sorted."""
    return tuple(
        sorted(
            language
            for language, flags in (capabilities or {}).items()
            if flags.get(contract.CASE_INSENSITIVE_ROUTINES)
        )
    )


def _link_routines_casefold(
    store: GraphStore,
    calls: Sequence[tuple[dict[str, object], str, str]],
    languages: Sequence[str],
    file_languages: Mapping[str, str],
    links: list[tuple[int, str, str]],
    siblings: list[dict[str, object]],
) -> list[tuple[dict[str, object], str, str]]:
    """A routine call that missed exactly links by casefold to ONE routine of a language whose
    names fold (448) — ``exec insert_order`` reaches ``dbo.Insert_Order``, at the incoming tier.

    A bare name folds only from a site of such a language, against its own routines; a qualified
    ``schema.name`` — a host string's EXEC too — folds against those languages' routines alone, so
    another language's same-named function is never a candidate (386). Two or more stay unlinked.
    """
    if not languages:
        return list(calls)
    bare: dict[str, list[str]] = {}
    qualified: list[str] = []
    for edge, name, incoming in calls:
        if _qualified(name):
            qualified.append(name)
        elif incoming != "HEURISTIC":
            site = _site_language(edge, file_languages)
            if site is not None and site in languages:
                bare.setdefault(site, []).append(name)
    if not bare and not qualified:
        return list(calls)
    by_name = {
        site: store.nodes_by_names_casefold(
            names, kind=_UNIQUE_FUNCTION_KIND, limit=2, distinct_qnames=True, language=site
        )
        for site, names in bare.items()
    }
    by_qname: dict[str, list[dict[str, object]]] = {}
    for language in languages if qualified else ():
        hits = store.nodes_by_qualified_names_casefold(
            qualified, kind=_UNIQUE_FUNCTION_KIND, limit=2, distinct_qnames=True, language=language
        )
        for qname, rows in hits.items():
            by_qname.setdefault(qname, []).extend(rows)
    leftovers: list[tuple[dict[str, object], str, str]] = []
    for edge, name, incoming in calls:
        if _qualified(name):
            candidates = by_qname.get(name, [])
        elif incoming != "HEURISTIC":
            site = _site_language(edge, file_languages)
            candidates = by_name.get(site, {}).get(name, []) if site else []
        else:
            candidates = []
        if candidates and len(_distinct_qnames(candidates)) == 1:
            _queue_candidates(edge, candidates, _weaker_tier(incoming, "RESOLVED"), links, siblings)
        else:
            leftovers.append((edge, name, incoming))
    return leftovers


def _qualified(name: str) -> bool:
    """A target spelled with a container (``sales.p``), as against a bare name (``p``)."""
    return any(separator in name for separator in contract.CONTAINER_SEPARATORS)


def _link_by_bare_name(
    store: GraphStore,
    by_name: Sequence[tuple[dict[str, object], str]],
    file_languages: Mapping[str, str],
    max_candidates: int,
    links: list[tuple[int, str, str]],
    siblings: list[dict[str, object]],
) -> None:
    """Last chance: link a `CALLS` whose receiver is unknown to a same-named method (R5.2).

    Candidates are restricted to the CALL SITE's own language. A bare name is never evidence of a
    cross-language call, so there is DELIBERATELY no escape hatch — not even a configured language
    pair: a real FFI edge is a relation with its own evidence, not a widening of this guess (204).
    Production code does not call a test's method, so a double never makes its name ambiguous (521).
    """
    if not by_name:
        return
    tests = store.test_qnames_among([str(edge["source_qname"]) for edge, _ in by_name])
    grouped: dict[tuple[str | None, bool], list[tuple[dict[str, object], str]]] = {}
    for edge, name in by_name:
        # An unattributed call site is not KNOWN to cross a boundary, so it keeps the old,
        # unfiltered set rather than silently losing edges this ticket never measured.
        language = _site_language(edge, file_languages)
        from_test = str(edge["source_qname"]) in tests
        grouped.setdefault((language, from_test), []).append((edge, name))
    for (language, from_test), pairs in grouped.items():
        # Uniqueness from the batched fetch (283) — never one COUNT per edge. Probe at least
        # 2 so max_candidates=1 cannot treat a truncated prefix as a unique hit (258).
        probe_limit = max(max_candidates, 2)
        method_hits = store.nodes_by_names(
            [name for _, name in pairs],
            kind=_BARE_NAME_KIND,
            limit=probe_limit,
            language=language,
            distinct_qnames=True,
            exclude_tests=not from_test,
        )
        for edge, name in pairs:
            methods = method_hits.get(name, [])
            if len(methods) != 1:
                continue
            # Weaker than what the edge claimed, never stronger: the name matched, the
            # receiver did not (R5.2).
            _queue_candidates(edge, methods, "HEURISTIC", links, siblings)


class _Chain:
    """One call whose receiver is a chain of member types the graph has to walk (137)."""

    __slots__ = ("edge", "steps", "method", "receiver", "documented")

    def __init__(self, edge: dict[str, object], reference: str, method: str) -> None:
        head, *rest = reference.split(_CHAIN_STEP)
        self.edge = edge
        self.method = method
        # The head is a whole member qname; every later step is a member ON the previous type.
        self.steps: list[str] = [member_of(head), *rest]
        self.receiver: str | None = container_of(head)
        # A step read off a docblock rather than a declared type: the link is HEURISTIC (393).
        self.documented = False

    @property
    def walking(self) -> bool:
        return self.receiver is not None and bool(self.steps)


def _resolve_deferred(
    store: GraphStore,
    deferred: list[tuple[dict[str, object], str, str]],
    parent_map: Mapping[str, tuple[str, ...]],
    max_candidates: int,
    links: list[tuple[int, str, str]],
    siblings: list[dict[str, object]],
) -> list[tuple[dict[str, object], str, str]]:
    """Link a call whose receiver is the declared type of a member declared in another file.

    ``a()->b()->c()`` is one chain, so this walks it a step at a time — every step of every chain
    in one batched round, never one query per call. Returns what no step could answer; a chain
    that broke has no receiver type left to walk from, so it carries an empty container.
    """
    if not deferred:
        return []
    chains = [_Chain(edge, reference, method) for edge, reference, method in deferred]
    for _ in range(_MAX_CHAIN_STEPS):
        walking = [chain for chain in chains if chain.walking]
        if not walking:
            break
        ancestries = {
            chain.receiver: ancestry(str(chain.receiver), parent_map) for chain in walking
        }
        asked = sorted(
            {
                contract.join_qname(ancestor, chain.steps[0])
                for chain in walking
                for ancestor in ancestries[chain.receiver]
            }
        )
        declared = store.declared_types(asked)
        documented = store.declared_types(
            [qname for qname in asked if qname not in declared], documented=True
        )
        for chain in walking:
            lineage = ancestries[chain.receiver]
            found = declared_class(str(chain.receiver), chain.steps[0], lineage, declared)
            if found is None:
                found = declared_class(str(chain.receiver), chain.steps[0], lineage, documented)
                if found is not None:
                    chain.documented = True
            chain.receiver = found
            if found is not None:
                chain.steps.pop(0)
    # Anything still walking ran past the step bound; treat it as unanswered, never as resolved.
    settled = [chain for chain in chains if chain.receiver is not None and not chain.steps]
    probes = {contract.join_qname(str(chain.receiver), chain.method) for chain in settled}
    # The receiver itself, because a declared type the graph holds no node for was never really
    # resolved — a nullable or union type reads as one name and names nothing (137).
    probes.update(str(chain.receiver) for chain in settled)
    resolved = store.nodes_by_qualified_names(sorted(probes), limit=max_candidates)

    unanswered: list[tuple[dict[str, object], str, str]] = [
        (chain.edge, "", chain.method)
        for chain in chains
        if chain.receiver is None or chain.steps
    ]
    walk: list[tuple[dict[str, object], str, str]] = []
    for chain in settled:
        if not resolved.get(str(chain.receiver)):
            unanswered.append((chain.edge, "", chain.method))
            continue
        if chain.documented:
            # Only a chain that reached a real receiver carries the docblock's tier (393).
            tier = str(chain.edge.get("confidence_tier") or "RESOLVED")
            chain.edge["confidence_tier"] = _weaker_tier(tier, "HEURISTIC")
        hits = resolved.get(contract.join_qname(str(chain.receiver), chain.method), [])
        if hits:
            tier = _weaker_tier(str(chain.edge["confidence_tier"]), "RESOLVED")
            _queue_candidates(chain.edge, hits, tier, links, siblings)
        else:
            # The receiver is known but does not declare the method here — an ancestor may.
            walk.append((chain.edge, str(chain.receiver), chain.method))
    unanswered.extend(
        _resolve_inherited(store, walk, parent_map, max_candidates, links, siblings)
    )
    return unanswered


def _resolve_subtypes(
    store: GraphStore,
    unlinked: list[tuple[dict[str, object], str, str]],
    parent_map: Mapping[str, tuple[str, ...]],
    max_candidates: int,
    links: list[tuple[int, str, str]],
    siblings: list[dict[str, object]],
) -> list[tuple[dict[str, object], str]]:
    """A receiver whose own type does not declare the member — a subtype does (137).

    ``f(Shape $s)`` narrowed to a concrete one and then asked for a method only that one declares
    is ordinary code, so walking up cannot be the whole answer. Which subtype runs is a runtime
    question, so this links at HEURISTIC no matter how certain the receiver was: the *receiver*
    was known, the *target* is a guess among the subtypes, and R5.2 grades the target.

    Bounded to types the graph actually holds below the receiver — never a same-named method
    anywhere, which is the name-match path this deliberately narrows.
    """
    # Only a broken chain falls back to the name-match path: it never had a receiver type, so a
    # same-named method is all that is left. A call that names a type the graph simply does not
    # hold stays unlinked, exactly as an unindexed static call always has — guessing there would
    # trade a precise unlinked claim for an imprecise linked one (136's vendor cap).
    def unmatched(entries: list[tuple[dict[str, object], str, str]]) -> list[
        tuple[dict[str, object], str]
    ]:
        return [(edge, member) for edge, container, member in entries if not container]

    candidates = [entry for entry in unlinked if entry[1]]
    if not candidates:
        return unmatched(unlinked)
    children: dict[str, list[str]] = {}
    for child, parents in parent_map.items():
        for parent in parents:
            children.setdefault(parent, []).append(child)
    chains = {
        container: _descendants(container, children) for _, container, _ in candidates
    }
    probes = {
        contract.join_qname(subtype, member)
        for _, container, member in candidates
        for subtype in chains[container]
    }
    hits = store.nodes_by_qualified_names(sorted(probes), limit=max_candidates)

    settled: set[int] = set()
    for edge, container, member in candidates:
        found = [
            node
            for subtype in chains[container]
            for node in hits.get(contract.join_qname(subtype, member), [])
        ]
        # Past the cap no row is evidence: the qualified name stays the one unlinked claim (511).
        if 0 < len({str(node["qualified_name"]) for node in found}) <= _MAX_SUBTYPES:
            _queue_candidates(
                edge, found, _weaker_tier(str(edge["confidence_tier"]), "HEURISTIC"),
                links, siblings,
            )
            settled.add(id(edge))
    return unmatched([entry for entry in unlinked if id(entry[0]) not in settled])


def _descendants(container: str, children: Mapping[str, list[str]]) -> list[str]:
    """Every type below ``container``, breadth-first; ``seen`` makes a cycle terminate."""
    order: list[str] = []
    seen = {container}
    queue = [container]
    while queue and len(order) < _MAX_SUBTYPES:
        for child in children.get(queue.pop(0), ()):
            if child not in seen:
                seen.add(child)
                order.append(child)
                queue.append(child)
    return order


def declared_class(
    receiver: str, member: str, ancestry: Sequence[str], declared: Mapping[str, str]
) -> str | None:
    """The type ``receiver::member`` was declared to hold, relative ones read against their site.

    ``RELATIVE_TYPE_DECLARING`` is the type that declared the member; ``RELATIVE_TYPE_RECEIVER``
    is the one it was called on, which is why a fluent builder follows the caller and not the
    base class. Anything else is used as written — a name that is not a type simply never matches
    a node, so the core needs no reading of type syntax at all.
    """
    for ancestor in ancestry:
        found = declared.get(contract.join_qname(ancestor, member))
        if found is None:
            continue
        if found == contract.RELATIVE_TYPE_DECLARING:
            return ancestor
        if found == contract.RELATIVE_TYPE_RECEIVER:
            return receiver
        return found
    return None


def container_of(qname: str) -> str:
    """The container part of a member qname; a name with no member is its own container."""
    container, member = contract.split_qname(qname)
    return qname if container is None else container


def member_of(qname: str) -> str:
    return contract.split_qname(qname)[1]


def ancestry(container: str, parents: Mapping[str, tuple[str, ...]]) -> list[str]:
    """``container`` then its ancestors, breadth-first in ``hierarchy_parents`` order.

    Breadth-first so the nearest declaration wins, and ``seen`` makes a cycle — which a broken
    or partially-indexed tree can hold — terminate instead of hanging the build.
    """
    order = [container]
    seen = {container}
    index = 0
    while index < len(order):
        for parent in parents.get(order[index], ()):
            if parent not in seen:
                seen.add(parent)
                order.append(parent)
        index += 1
    return order


def _resolve_inherited(
    store: GraphStore,
    inherited: list[tuple[dict[str, object], str, str]],
    parent_map: Mapping[str, tuple[str, ...]],
    max_candidates: int,
    links: list[tuple[int, str, str]],
    siblings: list[dict[str, object]],
) -> list[tuple[dict[str, object], str, str]]:
    r"""Link ``\C::m`` to the ancestor that actually declares ``m`` — one batched lookup (137).

    Nothing here reads a language: the walk is over ``INHERIT_KINDS``, which every adapter emits
    (R1.1). Returns the entries no ancestor declared, so a caller can decide what an unanswered
    receiver costs; for a call the adapter qualified itself, that is nothing — the claim stays
    the qualified name the receiver earned, which is what names what to stub (136).
    """
    if not inherited:
        return []
    chains = {container: ancestry(container, parent_map) for _, container, _ in inherited}
    probes = {
        contract.join_qname(ancestor, member)
        for _, container, member in inherited
        for ancestor in chains[container]
    }
    hits = store.nodes_by_qualified_names(sorted(probes), limit=max_candidates)
    unlinked: list[tuple[dict[str, object], str, str]] = []
    for entry in inherited:
        edge, container, member = entry
        for ancestor in chains[container]:
            found = hits.get(contract.join_qname(ancestor, member))
            if found:
                tier = _weaker_tier(str(edge["confidence_tier"]), "RESOLVED")
                _queue_candidates(edge, found, tier, links, siblings)
                break
        else:
            unlinked.append(entry)
    return unlinked


def _follow_aliases(raw: str, alias_map: dict[str, str]) -> str:
    """Follow ALIASES transitively; cycle-safe (Aka2→Aka→Real)."""
    seen = {raw}
    target = raw
    while target in alias_map and alias_map[target] not in seen:
        target = alias_map[target]
        seen.add(target)
    return target


def _lookup_raw(raw: str, kind: object, alias_map: dict[str, str]) -> str:
    """ALIASES targets the real class; other FQN kinds may name an alias (task 030)."""
    if str(kind) == "ALIASES":
        return raw
    followed = _follow_aliases(raw, alias_map)
    if followed != raw:
        return followed
    container, member = contract.split_qname(raw)
    if container is not None:
        mapped = _follow_aliases(container, alias_map)
        if mapped != container:
            return contract.join_qname(mapped, member)
    return raw


def _weaker_tier(left: str, right: str) -> str:
    """Return the less-certain of two tiers so a guess is never promoted to RESOLVED (R5.2)."""
    return left if _TIER_STRENGTH[left] >= _TIER_STRENGTH[right] else right


def _distinct_qnames(candidates: list[dict[str, object]]) -> list[str]:
    """The candidates' qualified names, deduped in source order (``dict.fromkeys``, so R4 holds).

    An FQN lookup is keyed by qname, so its candidates differ only by file — and an edge cannot
    record a file. A sibling per node would be an exact duplicate row (046).
    """
    return list(dict.fromkeys(str(candidate["qualified_name"]) for candidate in candidates))


def _queue_candidates(
    edge: dict[str, object],
    candidates: list[dict[str, object]],
    tier: str,
    links: list[tuple[int, str, str]],
    siblings: list[dict[str, object]],
) -> None:
    """Update the original edge to the first candidate; queue siblings for the rest (top-N)."""
    qnames = _distinct_qnames(candidates)
    links.append((int(str(edge["id"])), qnames[0], tier))
    for qname in qnames[1:]:
        sibling = {field: edge[field] for field in contract.EDGE_FIELDS if field in edge}
        if edge.get(ROW_LANGUAGE):
            sibling[ROW_LANGUAGE] = edge[ROW_LANGUAGE]
        sibling["target_qname"] = qname
        sibling["confidence_tier"] = tier
        siblings.append(sibling)


def _site_language(edge: Mapping[str, object], file_languages: Mapping[str, str]) -> str | None:
    """The call site's language: the row's own (an embedded region's, 399), else its file's."""
    own = edge.get(ROW_LANGUAGE)
    return str(own) if own else file_languages.get(str(edge["file_path"]))


def _path_key(edge: Mapping[str, object]) -> str:
    """The ``File`` qname a path-shaped edge names, per the contract's declared basis (188).

    ``repo-relative`` is the path the adapter resolved; ``includer-relative`` is joined onto the
    emitting file's directory. Either way the discriminator is the graph — a raw naming no indexed
    file does not link — so a symbol-shaped ``IMPORTS`` stays bare with no language branch.
    """
    raw = str(edge["target_raw"])
    if contract.PATH_TARGET_BASIS[str(edge["kind"])] == "repo-relative":
        return raw
    return _relative_to(str(edge["file_path"]), raw)


def _relative_to(includer: str, raw: str) -> str:
    """Join ``raw`` onto the includer's directory; collapse ``.`` / ``..`` (POSIX)."""
    parts: list[str] = []
    for part in (PurePosixPath(includer).parent / raw).parts:
        if part == "..":
            if parts:
                parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    return str(PurePosixPath(*parts)) if parts else "."
