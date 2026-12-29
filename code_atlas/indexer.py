"""``full_build`` and ``incremental_update`` — one repo into one index (§8.1 / §8.3).

Parsing fans out across N adapter processes; **writing does not**. The caller's thread owns the
store and performs every mutation, which the database driver itself enforces — a connection may only
be used from the thread that made it — so R4.3's single writer is a runtime property, not a habit.

Nothing here knows what a language is. The suffixes to collect, and the value stored in
``files.language``, both come from the adapters' own handshakes (R1.1); this module only ever sees
an opaque configuration key.

A silent adapter is bounded by :class:`_Watchdog`, which kills the child once a blocking call
overruns ``adapter_timeout``. The parked read then returns nothing and the driver raises, so a hang
becomes the failure the driver already models rather than a wedged build (§4.1).
"""

import hashlib
import json
import os
import queue
import threading
import time
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from pathlib import Path, PurePosixPath

from code_atlas import contract, embedded, gitutil
from code_atlas.adapter import (
    AdapterContractError,
    AdapterError,
    ParseResult,
    SubprocessAdapter,
    extension_index,
)
from code_atlas.adapter_skew import clear_refusals, record_refusal
from code_atlas.config import Config, ConfigError
from code_atlas.containment import open_inside, resolves_inside
from code_atlas.enrichment import (
    INDIRECTION_FILE,
    KEYS_UNREAD_KEY,
    RULES_DIGEST_KEY,
    RulesPayload,
    apply_indirection_rules,
    count_unresolved_keyed_calls,
    count_unresolved_keyed_sites,
    load_indirection_rules,
    publish_definition_order,
    publish_definitions,
    publish_records,
    publish_routes,
    rules_digest,
)
from code_atlas.ignore import BUILTIN_PATTERNS, IgnoreMatcher, compile_pattern, load_ignore
from code_atlas.limits import DEFAULT_MAX_FILE_BYTES
from code_atlas.resolver import (
    delta_scope,
    file_surface,
    methods_in_files,
    name_match_moves,
    resolve_edges,
    routine_casefold_languages,
    target_surface,
)
from code_atlas.store import (
    BUILD_COMPLETE,
    BUILD_COMPLETE_KEY,
    BUILD_INCOMPLETE,
    BUILT_AT_KEY,
    CAPABILITIES_BY_LANGUAGE_KEY,
    COLLECTION_CENSUS_KEY,
    CONFIG_IDENTITY_KEY,
    CONTRACT_VERSION_KEY,
    COVERED_LANGUAGES_KEY,
    COVERED_SUFFIXES_KEY,
    EDGE_HEALTH_BY_LANGUAGE_KEY,
    EMITTED_KINDS_BY_LANGUAGE_KEY,
    EXEC_UNRESOLVED_KEY,
    IGNORE_SOURCES_KEY,
    INDEXED_SUFFIXES_KEY,
    LAST_COMMIT_KEY,
    LAST_REF_KEY,
    SKIPPED_SUFFIX_COUNTS_KEY,
    SYMBOL_SHAPES_BY_LANGUAGE_KEY,
    UNMODELLED_RESOLUTION_BY_LANGUAGE_KEY,
    UNTRACKED_INDEXABLE_KEY,
    WRITE_ERRORS,
    GraphStore,
)
from code_atlas.symbol_role import apply_test_role

# How often the watchdog looks for an overrun call: small beside any sane timeout, cheap to poll.
WATCHDOG_INTERVAL = 0.25

# Named phases for optional ``phase_times`` on ``incremental_update`` (task 052 profiler).
INCREMENTAL_PHASES = (
    "announce",
    "tree_walk",
    "reconcile",
    "hashing",
    "parse",
    "meta",
    "enrichment",
    "resolve",
)

# A full build's last phase: copying the finished shadow over the live index (356).
PUBLISH_PHASE = "publish"
BUILD_PHASES = (*INCREMENTAL_PHASES, PUBLISH_PHASE)

# A running build's only outward signal (task 177). ``phase`` comes from BUILD_PHASES above,
# never a second list (R6.7); ``done``/``total`` are file counts and are 0/0 outside the parse.
ProgressSink = Callable[[str, int, int], None]


class _TooLarge(Exception):
    """A delta whose parse set is past the measured crossover: cheaper as a full build (212).

    It carries the three numbers the report needs, so the ``scope`` key is written by the handler
    that actually takes the route. Writing the key at the decision and raising afterwards let the
    two diverge: a lost ``raise`` would report a full build that never ran — 202's lesson inverted,
    and the ticket-blind challenger's mutation proved a test suite can miss it.
    """

    def __init__(self, to_parse: int, changed: int, crossover: int) -> None:
        self.to_parse = to_parse
        self.changed = changed
        self.crossover = crossover
        super().__init__(f"{to_parse} files to parse, past the {crossover} crossover")


class _ScopeChanged(Exception):
    """The announced suffix set differs from the one the index was built with (task 172).

    Raised inside the incremental body so the existing ``finally`` blocks still stop every adapter,
    and caught one frame out. A file that entered scope because an *adapter* was added is neither a
    git change nor a dependent, so it is never a candidate — the build would report a clean no-op.
    """

    def __init__(self, added: tuple[str, ...], removed: tuple[str, ...]) -> None:
        self.added = added
        self.removed = removed
        super().__init__(f"added={added} removed={removed}")


class _Progress:
    """Report phase and file counts to the sink, or do nothing at all when there is none.

    ``None`` is the default everywhere, so a build with no reader runs the same code path it ran
    before this existed (061) — no formatting, no clock read, no branch inside the parse loop
    beyond one ``is None``.
    """

    __slots__ = ("_sink", "_phase", "_done", "_total")

    def __init__(self, sink: ProgressSink | None) -> None:
        self._sink = sink
        self._phase = ""
        self._done = 0
        self._total = 0

    def phase(self, name: str, *, total: int = 0) -> None:
        if self._sink is None:
            return
        self._phase, self._done, self._total = name, 0, total
        self._sink(name, 0, total)

    def tick(self) -> None:
        if self._sink is None:
            return
        self._done += 1
        self._sink(self._phase, self._done, self._total)


_READ_CHUNK = 1 << 20

# Directory names skipped under a stub walk — same built-in dirs as ignore (§11), minus nothing
# at the walk root (os.walk starts *inside* the stub root).
_STUB_SKIP_DIRS = frozenset(
    pattern.strip("/") for pattern in BUILTIN_PATTERNS if pattern.endswith("/")
)

# File-level builtins still apply under stub walks (vendor/ dirs are skipped above; Blade templates
# must not be routed even inside CA_STUB_ROOTS — task 041).
_STUB_FILE_IGNORE = IgnoreMatcher(
    tuple(
        rule
        for pattern in BUILTIN_PATTERNS
        if not pattern.endswith("/")
        if (rule := compile_pattern(pattern)) is not None
    )
)

_Outcome = tuple[str, str, ParseResult]


@dataclass(frozen=True, slots=True)
class BuildReport:
    """What one build did. Counts only — the rows themselves live in the store.

    Every field is **what this run wrote**, not what the graph holds: ``nodes``/``edges`` include
    the rows enrichment and the resolver insert after the parse tally, so a full build agrees with
    ``store.counts()`` while an incremental run still reports its own delta (task 051).
    ``fingerprint_skipped`` counts files whose bytes changed but whose whitespace-normalised
    fingerprint did not — skipped without a parse (213), never confused with ``parsed``.
    """

    files: int
    parsed: int
    failed: int
    removed: int
    nodes: int
    edges: int
    stubs: int = 0
    fingerprint_skipped: int = 0
    # keyed_calls rules whose every emitted edge stayed unlinked after resolve (task 222).
    rules_unresolved: int = 0
    # keyed_calls call sites whose string key linked under no rule (task 352).
    rule_keys_unresolved: int = 0
    # Declared route rows whose target names no indexed symbol or file (task 385).
    routes_unresolved: int = 0
    # Routine calls (EXEC) left unlinked, index-wide, when a language's routines fold (448).
    exec_unresolved: int = 0
    # An incremental re-applied the rules because their digest moved since the last build (396).
    rules_reapplied: bool = False
    # Per keyed_calls rule: sites with a string literal at the key, yet no key read (398).
    keys_unread: tuple[dict[str, object], ...] = ()


def full_build(
    config: Config,
    store: GraphStore,
    *,
    progress: ProgressSink | None = None,
    allow_coverage_loss: bool = False,
    head: gitutil.GitHead | None = None,
) -> BuildReport:
    """Index every collectable file under ``config.root`` into ``store`` (§8.1 steps 1-5).

    Adapters emit bare edges; ``resolve_edges`` links them after every node exists. Every collected
    path leaves a ``files`` row, parsed or not. When ``stub_roots`` is set, dependency trees are
    walked outside the normal ignore matcher and parsed declarations-only (task 039).

    A file-backed ``store`` is rebuilt in a shadow and published only once the new graph is
    stamped complete, so readers keep the last good index for the whole build and a killed or
    failed build leaves it untouched (356). A ``:memory:`` store or a shadow is filled in place.

    ``head`` is the HEAD read before the tree; ``None`` reads it here, still before (360).
    """
    if head is None:
        head = gitutil.head_commit_and_ref(config.root)
    # Before ANY write, and here rather than in the caller: `full_build` is reached from five
    # places, two of them escalations inside `incremental_update` — one of which fires precisely
    # BECAUSE the adapter set narrowed (203, R1.8).
    if not allow_coverage_loss:
        lost = coverage_loss(store, config.adapter_cmds)
        if lost:
            raise CoverageLossError(lost)
    # Validate rules before any parse so a bad file fails loud without a half-built index (R5.3).
    rules = load_indirection_rules(config)
    _require_configured_adapters(config)
    if store.in_memory or store.is_shadow:
        return _fill(config, store, rules, progress=progress, head=head)
    shadow = type(store).open_shadow(store.db_path)
    try:
        report = _fill(config, shadow, rules, progress=progress, head=head)
        # The shadow starts empty, so what vanished is measured against the live index.
        removed = len(set(store.file_paths()) - set(shadow.file_paths()))
        if progress is not None:
            progress(PUBLISH_PHASE, 0, 0)
        shadow.publish()
    except BaseException:
        shadow.discard()
        raise
    store.reload_mirror_search_stamp()
    return replace(report, removed=removed)


def _fill(
    config: Config,
    store: GraphStore,
    rules: RulesPayload | None,
    *,
    progress: ProgressSink | None,
    head: gitutil.GitHead,
) -> BuildReport:
    """Write a whole graph into ``store`` in place: the body of :func:`full_build`."""
    report = _Progress(progress)
    store.set_meta(BUILD_COMPLETE_KEY, BUILD_INCOMPLETE)
    # A full build rewrites every row, so bulk-clear first (after the incomplete stamp, so a kill is
    # still honest) rather than pay the redundant per-file delete on a populated index (task 219).
    store.truncate_graph()
    watchdog = _Watchdog(config.adapter_timeout)
    watchdog.start()
    try:
        report.phase("announce")
        announced = _announce(config, watchdog)
        try:
            capabilities_by_language = _announced_capabilities(announced)
            shapes_by_language = _announced_symbol_shapes(announced)
            owners = _owners(announced)
            report.phase("tree_walk")
            paths, census, untracked, ignore_sources, skipped_suffixes = _collect_with_census(
                config.root, tuple(owners), config.max_file_bytes
            )
            stubs = (
                collect_stubs(config.root, config.stub_roots, tuple(owners), config.max_file_bytes)
                if config.stub_roots
                else ()
            )
            _reject_stub_source_overlap(paths, stubs)
            kept = tuple(sorted(dict.fromkeys([*paths, *stubs])))
            report.phase("reconcile")
            removed = _reconcile(store, kept)
            report.phase("parse", total=len(kept))
            counts = _parse_all(
                config, store, watchdog, announced, owners, kept, progress=report
            )
        finally:
            for adapter in announced.values():
                adapter.stop()
    finally:
        watchdog.stop()

    # 247: ALTER-file PK/nullability/identity sparse Columns fold onto the typed CREATE row.
    store.fold_column_extras()

    # No FTS rebuild here: §10's triggers keep `nodes_fts` current through every replace, so a
    # rebuild per build would cost a full re-index and change nothing (deviation D1).
    # The late writers link every bare edge, so the graph is not finished until they return.
    # Stamping before them advertised completion for the whole link phase (task 178).
    _count_late_writes(
        counts,
        config,
        store,
        rules,
        progress=report,
        casefold_languages=routine_casefold_languages(capabilities_by_language),
    )
    report.phase("meta")
    _record_meta(
        config,
        store,
        tuple(owners),
        census,
        untracked,
        ignore_sources,
        skipped_suffixes,
        capabilities_by_language=capabilities_by_language,
        shapes_by_language=shapes_by_language,
        head=head,
    )
    return BuildReport(
        files=len(kept),
        stubs=len(stubs),
        removed=removed,
        rules_unresolved=counts.pop("rules_unresolved", 0),
        rule_keys_unresolved=counts.pop("rule_keys_unresolved", 0),
        routes_unresolved=counts.pop("routes_unresolved", 0),
        exec_unresolved=counts.pop("exec_unresolved", 0),
        rules_reapplied=False,
        keys_unread=keys_unread(store),
        **counts,
    )


# The answer a caller gets when the stored vocabulary era lags: one name for the cause and one
# for the route, read by both the build tool and `get_index_status` (201).
CONTRACT_REBUILD_REQUIRED = "contract_rebuild_required"
FULL_REBUILD_ROUTE = "code-atlas-build --full"
IN_BAND_FULL_REBUILD = "allow_full_rebuild=true"
# Explicit full over MCP on an existing index — refuse rather than outlive the client (291).
FULL_REBUILD_USE_SHELL = "full_rebuild_use_shell"
FULL_REBUILD_USE_SHELL_HINT = (
    "a full rebuild over MCP can outlive the client; the server keeps going after a timeout. "
    "Use `code-atlas-build --full`, watch with `code-atlas-build --status`, and check "
    "`last_commit` on get_index_status when it finishes"
)


COVERAGE_LOSS = "coverage_loss"
# No route. No registered tool can configure an adapter, and naming one that cannot answer the
# question is worse than naming none (R5.4c) — so this carries a hint and no route (203).
COVERAGE_LOSS_HINT = (
    "configure the missing adapter first: set `adapter_cmd.<language>` in "
    "your user code-atlas/config.toml, or export CA_<LANGUAGE>_CMD"
)
COVERAGE_LOSS_IN_BAND = "allow_coverage_loss=true"


class CoverageLossError(Exception):
    """A build would discard a language the index covers. Carries the languages (203)."""

    def __init__(self, lost: tuple[str, ...]) -> None:
        self.lost = lost
        super().__init__("would discard covered language(s): " + ", ".join(lost))


def coverage_loss(store: GraphStore, configured: Iterable[str]) -> tuple[str, ...]:
    """Languages the index COVERS that this run has no adapter command for (203).

    Covered-vs-**configured**, never covered-vs-started: an adapter that is configured and then
    fails to boot already refuses as ``no_usable_adapter``, which is a different fault.
    """
    raw = store.get_meta(COVERED_LANGUAGES_KEY) or ""
    # Both sides folded: config keys are lowercased at load, but `covered` comes from the
    # adapter's announced `name`, which — unlike `extensions` — the contract never lowercases.
    covered = {part.strip().lower() for part in raw.split(",") if part.strip()}
    return tuple(sorted(covered - {name.lower() for name in configured}))


DELTA_TOO_LARGE = "delta_too_large"
# The fourth escalation, and the first that is not a correctness argument (212). The three above
# say a delta would be WRONG; this one says it would be SLOWER than the full build it replaces.
DELTA_TOO_LARGE_ROUTE = "code-atlas-build --full"


INCOMPLETE_INDEX = "incomplete_index"
# A build that was killed mid-write leaves a graph nothing can repair incrementally: HEAD has
# not moved, so the next diff is empty and the delete batches it already committed stay gone.
INCOMPLETE_INDEX_ROUTE = "code-atlas-build --full"


def build_incomplete(store: GraphStore) -> bool:
    """True when the last build started writing and never stamped its completion (202).

    The expression `get_index_status` already used for ``index_complete``, extracted so the
    staleness vocabulary and the write path read one derivation (R1.8/R6.7). An **absent** key
    is an index written before the key existed — unknowable, so it is not a claim either way.
    """
    stamped = store.get_meta(BUILD_COMPLETE_KEY)
    return stamped is not None and stamped != BUILD_COMPLETE


def contract_rebuild_required(store: GraphStore) -> bool:
    """True when the stored vocabulary era lags this build's — an incremental would mix them.

    One definition site for the decision ``incremental_update`` makes (R1.8): the build tool and
    ``get_index_status`` read it to answer *before* a rebuild starts, never a second comparison.
    """
    stored = store.get_meta(CONTRACT_VERSION_KEY)
    return stored is not None and stored != str(contract.CONTRACT_VERSION)


def incremental_update(
    config: Config,
    store: GraphStore,
    changed: Sequence[str],
    *,
    phase_times: dict[str, float] | None = None,
    progress: ProgressSink | None = None,
    scope: dict[str, object] | None = None,
    allow_coverage_loss: bool = False,
    head: gitutil.GitHead | None = None,
) -> BuildReport:
    """Re-index ``changed ∪ dependents`` and re-link into affected qnames (§8.3).

    Every write lands in one transaction, so a reader sees the previous graph until the build
    commits, and a build that dies leaves it untouched (400) — see :func:`_incremental_update`.
    """
    with store.batched():
        return _incremental_update(
            config,
            store,
            changed,
            phase_times=phase_times,
            progress=progress,
            scope=scope,
            allow_coverage_loss=allow_coverage_loss,
            head=head,
        )


def _incremental_update(
    config: Config,
    store: GraphStore,
    changed: Sequence[str],
    *,
    phase_times: dict[str, float] | None = None,
    progress: ProgressSink | None = None,
    scope: dict[str, object] | None = None,
    allow_coverage_loss: bool = False,
    head: gitutil.GitHead | None = None,
) -> BuildReport:
    """The body of :func:`incremental_update`, which holds the batch it opens.

    ``changed`` is the git path set (commit range ∪ dirty tree); the caller falls back to
    :func:`full_build` when git cannot name one. Deletes and rename sources drop out of ``collect``
    and are reconciled away after their qnames are folded into ``affected``.

    When ``phase_times`` is set (profiler only — task 052), records per-phase wall seconds in place.
    When ``scope`` is set and the announced suffix set has moved, the escalation to a full build is
    recorded in place, so the report can name why it was not a no-op (task 172).

    ``head`` must be read before ``changed`` was diffed; ``None`` reads it here (360).
    """
    if head is None:
        head = gitutil.head_commit_and_ref(config.root)
    # Two independent reasons an incremental cannot extend this graph. Both are recorded when both
    # hold — disjoint keys, so neither has to win a precedence argument the caller cannot see.
    incomplete, era_moved = build_incomplete(store), contract_rebuild_required(store)
    if incomplete and scope is not None:
        # A graph left mid-write is not one an incremental can extend (202): HEAD has not moved,
        # so the next diff is empty over whatever the killed build had already deleted.
        scope[INCOMPLETE_INDEX] = {
            "escalated_to": "full",
            "route": INCOMPLETE_INDEX_ROUTE,
        }
    if era_moved and scope is not None:
        # Vocabulary changed — incremental would mix eras; force a full rebuild (task 030 AC1).
        scope["contract_change"] = {
            "stored": store.get_meta(CONTRACT_VERSION_KEY),
            "current": str(contract.CONTRACT_VERSION),
            "escalated_to": "full",
        }
    if incomplete or era_moved:
        return full_build(
            config, store, progress=progress, allow_coverage_loss=allow_coverage_loss, head=head
        )

    rules = load_indirection_rules(config)
    _require_configured_adapters(config)
    # Snapshot before the parse: a delta-scoped resolve is only equivalent to a full one while
    # the alias map is fixed, and the parse is what can change it (task 096).
    aliases_before = store.alias_targets()
    # The same rule for path edges: their lookup surface is the File set (496).
    files_before = file_surface(store)
    report = _Progress(progress)
    watchdog = _Watchdog(config.adapter_timeout)
    watchdog.start()
    fingerprint_skipped = 0
    freed_names: set[str] = set()
    try:
        mark = time.monotonic()
        report.phase("announce")
        announced = _announce(config, watchdog)
        _phase_add(phase_times, "announce", mark)
        try:
            capabilities_by_language = _announced_capabilities(announced)
            shapes_by_language = _announced_symbol_shapes(announced)
            owners = _owners(announced)
            _require_unchanged_scope(store, owners)
            mark = time.monotonic()
            report.phase("tree_walk")
            paths, census, untracked, ignore_sources, skipped_suffixes = _collect_with_census(
                config.root, tuple(owners), config.max_file_bytes
            )
            stubs = (
                collect_stubs(config.root, config.stub_roots, tuple(owners), config.max_file_bytes)
                if config.stub_roots
                else ()
            )
            _reject_stub_source_overlap(paths, stubs)
            _phase_add(phase_times, "tree_walk", mark)
            stub_set = set(stubs)
            wanted = set(paths)
            kept = tuple(sorted(wanted | stub_set))
            changed_set = set(changed)

            mark = time.monotonic()
            report.phase("reconcile")
            indexed = set(store.file_paths())
            prior = sorted(changed_set & indexed)
            affected = set(store.qnames_in_files(prior))
            # File nodes use the path as qname; include deleted/renamed-away paths so inbound edges
            # re-link (git diff names only the rename destination).
            affected.update(changed_set)
            gone = sorted(indexed - set(kept))
            affected.update(store.qnames_in_files(gone))
            affected.update(gone)
            # A key folded in from another file leaves no edge to follow, only the provenance the
            # fold wrote — re-parse those files or the delta drops the key for good (247).
            folded_sources = store.file_paths_contributing_column_extras(sorted(affected))
            dependents = set(folded_sources) & wanted
            # Edges into a file whose surface holds after its parse link as before, so only a
            # path that left, or a surface that moved, re-parses who targets it (498).
            moved = set(store.qnames_in_files(gone)) | set(gone) | (changed_set - wanted)
            surface_before = target_surface(store, prior)
            labels = (_names(announced), _span_owners(announced, owners))
            _phase_add(phase_times, "reconcile", mark)

            mark = time.monotonic()
            report.phase("hashing")
            candidates = sorted((changed_set | dependents) & wanted)
            # Dependents are unchanged by construction, so hash-skip must not apply to them —
            # replace_file_rows restores adapter tiers and duplicate keys that unlink cannot.
            to_parse: list[str] = []
            for path in candidates:
                if path in dependents:
                    to_parse.append(path)
                    continue
                if file_is_current(store, config.root, path):
                    continue
                if _fingerprint_skip(store, config.root, path):
                    fingerprint_skipped += 1
                    continue
                to_parse.append(path)
            # Stub roots bypass git collect; hash-gate them like normal files (R4.2).
            for path in sorted(stub_set):
                if path in indexed and file_is_current(store, config.root, path):
                    continue
                if path in indexed and _fingerprint_skip(store, config.root, path):
                    fingerprint_skipped += 1
                    continue
                if path not in to_parse:
                    to_parse.append(path)
            to_parse = list(dict.fromkeys(to_parse))
            _phase_add(phase_times, "hashing", mark)
            # 212: the first escalation that is about cost rather than correctness, and it is
            # decided HERE because `to_parse` — not the git diff — is the work the delta would do.
            # Off unless the operator sets a crossover: measuring this repo found none below its own
            # size (the delta's slope collapses once resolve saturates), and R2.3 forbids importing
            # another project's constant. `<= 0` is the disabled sentinel, so the comparison can
            # never fire on a repo that never measured its own crossover.
            crossover = config.full_build_crossover
            if crossover > 0:
                # Counted before the first write, so it can only bound the most the delta re-parses.
                most = set(to_parse) | (set(store.file_paths_targeting(sorted(affected))) & wanted)
                if len(most) >= crossover:
                    raise _TooLarge(len(most), len(changed_set), crossover)
            # The first write, below every escalation: a delta that escalates reaches the shadowed
            # full build with the live index untouched (356); readers keep it until commit (400).
            store.begin_batch()
            store.set_meta(BUILD_COMPLETE_KEY, BUILD_INCOMPLETE)
            mark = time.monotonic()
            touched = {*to_parse, *gone}
            methods_before = methods_in_files(store, sorted(touched))
            removed = _reconcile(store, kept)
            _phase_add(phase_times, "reconcile", mark)

            mark = time.monotonic()
            report.phase("parse", total=len(to_parse))
            counts = (
                _parse_all(config, store, watchdog, announced, owners, to_parse, progress=report)
                if to_parse
                else {"parsed": 0, "failed": 0, "nodes": 0, "edges": 0}
            )
            surface_after = target_surface(store, prior)
            for path, rows in surface_before.items():
                if surface_after.get(path) != rows:
                    moved.update(str(row[3]) for row in rows if row[0] == "node")
            # A method that joined or left a name decides calls no changed file holds (521).
            no_longer_alone, freed_names = name_match_moves(store, touched, methods_before)
            moved |= no_longer_alone
            followers = sorted(
                (set(store.file_paths_targeting(sorted(moved))) & wanted) - set(to_parse)
            )
            if followers:
                report.phase("parse", total=len(followers))
                more = _parse_all(
                    config, store, watchdog, announced, owners, followers, report, again=labels
                )
                counts = {key: counts[key] + more[key] for key in counts}
                to_parse.extend(followers)
            _phase_add(phase_times, "parse", mark)
        finally:
            for adapter in announced.values():
                adapter.stop()
    except _TooLarge as heavy:
        # Same answer as the three correctness routes, for the opposite reason: this delta is not
        # wrong, it is slower. The key is written HERE, by the handler that takes the route, so the
        # report cannot name a full build that did not run.
        if scope is not None:
            scope[DELTA_TOO_LARGE] = {
                "to_parse": heavy.to_parse,
                "changed": heavy.changed,
                "crossover": heavy.crossover,
                "escalated_to": "full",
                "route": DELTA_TOO_LARGE_ROUTE,
            }
        return full_build(
            config, store, progress=progress, allow_coverage_loss=allow_coverage_loss, head=head
        )
    except _ScopeChanged as moved:
        # The same class of change as a `contract_version` bump above, and the same answer: a
        # suffix that entered scope is invisible to a delta the git diff never names (task 172).
        if scope is not None:
            scope["scope_change"] = {
                "added": list(moved.added),
                "removed": list(moved.removed),
                "escalated_to": "full",
            }
        return full_build(
            config, store, progress=progress, allow_coverage_loss=allow_coverage_loss, head=head
        )
    finally:
        watchdog.stop()

    # A true no-op (nothing parsed, nothing reconciled) leaves the graph unchanged, so the late
    # writers would only re-derive rows already present — full-graph work that was the ~56 s floor
    # and the 6,071-edge no-op number (task 080). Skip them; ``wrote.*`` then means the delta.
    # A moved rules digest is not a no-op: the rule rows are re-derived with no parse (396).
    reapply = (store.get_meta(RULES_DIGEST_KEY) or "") != rules_digest(rules)
    ran = bool(to_parse or removed)
    if ran:
        # Scope the fold to what this delta touched — before and after the parse, since a
        # newly added ALTER file's qnames were in neither the old graph nor `affected`.
        store.fold_column_extras(sorted(affected | set(store.qnames_in_files(to_parse))))
    if ran or reapply:
        _count_late_writes(
            counts,
            config,
            store,
            rules,
            phase_times=phase_times,
            parsed=tuple(to_parse),
            aliases_before=aliases_before,
            files_before=files_before,
            freed_names=freed_names,
            progress=report,
            casefold_languages=routine_casefold_languages(capabilities_by_language),
        )
    else:
        # Record the skipped phases as ~0 so the profile shows the cut, not a missing phase (052).
        skipped = time.monotonic()
        _phase_add(phase_times, "enrichment", skipped)
        _phase_add(phase_times, "resolve", skipped)
    # After the link phase, never before it — see full_build (task 178).
    mark = time.monotonic()
    report.phase("meta")
    _record_meta(
        config,
        store,
        tuple(owners),
        census,
        untracked,
        ignore_sources,
        skipped_suffixes,
        capabilities_by_language=capabilities_by_language,
        shapes_by_language=shapes_by_language,
        head=head,
    )
    _phase_add(phase_times, "meta", mark)
    return BuildReport(
        files=len(to_parse),
        stubs=len(stub_set & set(to_parse)),
        removed=removed,
        fingerprint_skipped=fingerprint_skipped,
        rules_unresolved=counts.pop("rules_unresolved", 0),
        rule_keys_unresolved=counts.pop("rule_keys_unresolved", 0),
        routes_unresolved=counts.pop("routes_unresolved", 0),
        exec_unresolved=counts.pop("exec_unresolved", 0),
        rules_reapplied=reapply,
        keys_unread=keys_unread(store) if ran or reapply else (),
        **counts,
    )


def publish_exec_unresolved(store: GraphStore, languages: tuple[str, ...]) -> int:
    """Count the routine calls still unlinked index-wide and stamp it for status (448).

    No language folds → the key is dropped, so an index with no such adapter reads unchanged.
    """
    if not languages:
        store.delete_meta(EXEC_UNRESOLVED_KEY)
        return 0
    count = store.count_unlinked_routine_calls(languages)
    store.set_meta(EXEC_UNRESOLVED_KEY, str(count))
    return count


def keys_unread(store: GraphStore) -> tuple[dict[str, object], ...]:
    """The last enrichment's per-rule ``keys_unread`` census, as stored in meta (398)."""
    raw = store.get_meta(KEYS_UNREAD_KEY)
    rows = json.loads(raw) if raw else []
    return tuple(row for row in rows if isinstance(row, dict))


def _require_unchanged_scope(store: GraphStore, owners: Mapping[str, str]) -> None:
    """Raise when the announced suffix set differs from the one the index was built with (172)."""
    stored = store.get_meta(INDEXED_SUFFIXES_KEY)
    if stored is None:
        return
    was = {suffix for suffix in stored.split(",") if suffix}
    now = {suffix.lower() for suffix in owners}
    if was != now:
        raise _ScopeChanged(tuple(sorted(now - was)), tuple(sorted(was - now)))


def _phase_add(times: dict[str, float] | None, phase: str, started: float) -> None:
    """Accumulate one phase's wall seconds when the profiler dict is present (052)."""
    if times is None:
        return
    times[phase] = times.get(phase, 0.0) + (time.monotonic() - started)


def _count_late_writes(
    counts: dict[str, int],
    config: Config,
    store: GraphStore,
    rules: RulesPayload | None,
    *,
    phase_times: dict[str, float] | None = None,
    parsed: tuple[str, ...] | None = None,
    aliases_before: dict[str, str] | None = None,
    files_before: frozenset[str] | None = None,
    freed_names: Collection[str] = (),
    progress: "_Progress | None" = None,
    casefold_languages: tuple[str, ...] = (),
) -> None:
    """Run the two writers that come after the parse tally, and fold what they wrote into it (051).

    Enrichment inserts its synthetic rows and the resolver inserts a sibling per extra candidate.
    A report built from the parse tally alone describes a smaller graph than the build just made.

    ``parsed`` scopes the resolve to that delta (096); it falls back to a full pass when the
    alias map moved, because ``_lookup_raw`` is only key-pure while that map is fixed.
    """
    mark = time.monotonic()
    if progress is not None:
        progress.phase("enrichment")
    enriched = apply_indirection_rules(config, store, payload=rules)
    _phase_add(phase_times, "enrichment", mark)
    mark = time.monotonic()
    if progress is not None:
        # total=0: honest — batch count is unknown up front; done advances per batch (290).
        progress.phase("resolve")
    delta = None
    aliases_now = store.alias_targets()
    if parsed is not None and aliases_now == aliases_before:
        # Enrichment rewrites its rows *after* the parse under a synthetic path no delta lists,
        # so the bookmark is always in scope or its fresh edges would never resolve.
        delta = delta_scope(
            store,
            (*parsed, INDIRECTION_FILE),
            aliases=aliases_now,
            files_fixed=file_surface(store) == files_before,
            freed_names=freed_names,
        )
    siblings = resolve_edges(
        store,
        max_candidates=config.max_candidates,
        delta=delta,
        on_batch=progress.tick if progress is not None else None,
        casefold_languages=casefold_languages,
    )
    _phase_add(phase_times, "resolve", mark)
    counts["nodes"] += enriched.nodes
    counts["edges"] += enriched.edges + siblings
    counts["rules_unresolved"] = count_unresolved_keyed_calls(
        store, enriched.keyed_call_groups
    )
    counts["rule_keys_unresolved"] = count_unresolved_keyed_sites(
        store, enriched.keyed_call_sites
    )
    counts["routes_unresolved"] = publish_routes(store, rules)
    counts["exec_unresolved"] = publish_exec_unresolved(store, casefold_languages)
    publish_records(store, rules)
    publish_definitions(store, rules)
    store.set_meta(RULES_DIGEST_KEY, rules_digest(rules))
    if enriched.keys_unread:
        store.set_meta(KEYS_UNREAD_KEY, json.dumps(list(enriched.keys_unread), sort_keys=True))
    else:
        store.delete_meta(KEYS_UNREAD_KEY)


def parse_file(config: Config, path: str) -> tuple[str, ParseResult] | None:
    """Parse one relative path with its owning adapter and store nothing (365).

    Returns ``(language, result)``, or ``None`` when no adapter owns the suffix or the adapter
    cannot be announced. The read half of :func:`reparse_file`; ``read_symbol`` uses it alone
    while a writer holds the index.
    """
    return parse_files(config, [path])[path]


def parse_files(
    config: Config, paths: Sequence[str]
) -> dict[str, tuple[str, ParseResult] | None]:
    """:func:`parse_file` for many paths under one announce: adapters start once, not per file.

    Every path maps to its result, or ``None`` when no adapter owns it or none could be announced.
    """
    found: dict[str, tuple[str, ParseResult] | None] = dict.fromkeys(paths)
    if not paths:
        return found
    watchdog = _Watchdog(config.adapter_timeout)
    watchdog.start()
    try:
        try:
            announced = _announce(config, watchdog)
        except AdapterError:
            return found
        try:
            owners = _owners(announced)
            guests = _Guests(
                config, watchdog, _span_owners(announced, owners), _names(announced), announced
            )
            for path in paths:
                key = owners.get(_suffix(path))
                if key is not None and not _refused(config, path):
                    found[path] = _parse_one(config, watchdog, announced[key], path, guests)
        finally:
            for adapter in announced.values():
                adapter.stop()
    finally:
        watchdog.stop()
    return found


def _parse_one(
    config: Config,
    watchdog: "_Watchdog",
    adapter: SubprocessAdapter,
    path: str,
    guests: "_Guests",
) -> tuple[str, ParseResult]:
    stub = is_stub_path(path, config.stub_roots)
    try:
        with watchdog.guard(adapter):
            result = adapter.parse(path, declarations_only=stub, source_roots=config.source_roots)
    except AdapterError as error:
        result = ParseResult(path=path, ok=False, error=str(error))
    result = embedded.merge(result, guests.reader(path))
    if stub and result.ok:
        result = as_stub_result(result)
    return adapter.name, result


def reparse_file(config: Config, store: GraphStore, path: str) -> bool:
    """Parse one relative path into ``store`` and re-link (read-through freshness, task 035).

    Returns ``False`` when no adapter owns the suffix, announce/parse/write fails, or the DB is
    locked — callers treat that as ``index_stale`` instead of crashing the read tool.
    Uses the same ``_write`` path as a full/incremental build so rows stay deterministic (R4).
    Soft-fails on any exception so a broken adapter never escapes a read tool (PR #41).
    """
    if _refused(config, path):  # before any adapter sees it: the path may now lead out (375, 430)
        return False
    try:
        parsed = parse_file(config, path)
    except (OSError, TimeoutError):
        return False
    if parsed is None:
        return False
    language, result = parsed
    tally = {"parsed": 0, "failed": 0, "nodes": 0, "edges": 0}
    try:
        digest = _digest(config.root / path, config.root)
        fingerprint = _whitespace_fingerprint(config.root / path, config.root)
        _write(
            store,
            path,
            digest,
            language,
            result,
            tally,
            fingerprint=fingerprint,
        )
        resolve_edges(store, max_candidates=config.max_candidates, file_path=path)
    except Exception:
        return False
    return True


def _refused(config: Config, path: str) -> bool:
    """Whether ``path`` must not reach an adapter now: it leads out of the repo or is oversize.

    The read-through and overlay paths re-parse a file the build already vetted, so the
    vetting is repeated at the moment of the parse. A file that cannot be stat'ed is refused.
    """
    full = config.root / path
    if not resolves_inside(config.root, full):
        return True
    try:
        return full.stat().st_size > config.max_file_bytes
    except OSError:  # a file that cannot be stat'ed is not one to hand an adapter (430)
        return True


def file_is_current(store: GraphStore, root: Path, path: str) -> bool:
    """True when the indexed hash equals the file's current bytes — skip a no-op reparse (§8.3)."""
    digest = _digest(root / path, root)
    return bool(digest) and store.file_hash(path) == digest


def _fingerprint_skip(store: GraphStore, root: Path, path: str) -> bool:
    """True when bytes changed but the whitespace-normalised fingerprint did not (213).

    On a hit, refreshes the stored byte hash so the next run is a byte-hash hit. A fingerprint
    that cannot be computed (empty digest) never skips — fail loud into parse (R5.3).
    """
    fingerprint = _whitespace_fingerprint(root / path, root)
    if not fingerprint:
        return False
    stored = store.file_fingerprint(path)
    if stored is None or stored != fingerprint:
        return False
    digest = _digest(root / path, root)
    if not digest:
        return False
    store.touch_file_bytes(path, digest, fingerprint)
    return True


def _whitespace_fingerprint(path: Path, root: Path | None = None) -> str:
    """SHA-256 of the file with line endings normalised and trailing whitespace stripped (213).

    Every newline and all leading whitespace survive, so two files sharing a fingerprint share
    every line number the graph stores — collapsing them would let a reformat skip the parse and
    strand ``line_start`` / ``line_end`` / ``edges.line`` at their pre-reformat values (R4.2).
    Language-agnostic: operates on bytes, never syntax (R1.1). Empty string when unreadable so
    the caller fails loud into parse (R5.3). Does not catch comment or string-literal edits.
    ``root`` bounds the read to the repo (430); without it the file's own directory does.
    """
    try:
        with open_inside(path.parent if root is None else root, path) as handle:
            raw = handle.read()
    except OSError:
        return ""
    normalised = b"\n".join(line.rstrip() for line in raw.splitlines())
    return hashlib.sha256(normalised).hexdigest()


@dataclass(frozen=True)
class CollectionCensus:
    """The collect walk's own tally so an outsider can reconcile ``files`` (task 082).

    A partition of the walked set: ``collected - skipped_suffix - skipped_ignore - skipped_escape
    - skipped_oversize == kept`` by construction. On a git repo ``collected == len(git ls-files)``.
    ``skipped_untracked`` sits beside that partition (task 092) — never in ``collected``.
    """

    collected: int
    skipped_suffix: int
    skipped_ignore: int
    kept: int
    skipped_untracked: int = 0
    # A tracked path whose symlinks resolve outside the repo — never read (342). In the partition.
    skipped_escape: int = 0
    # Above ``max_file_bytes``: never sent to an adapter, never truncated (430). In the partition.
    skipped_oversize: int = 0


def collect(
    root: Path, suffixes: Sequence[str], max_file_bytes: int = DEFAULT_MAX_FILE_BYTES
) -> tuple[str, ...]:
    """The paths to index: tracked files of a claimed suffix, minus the ignore rules (§8.1, §11).

    Sorted here rather than trusted from git, so the order is a property of this core and not of
    whichever git version the host ships (R4.2).
    """
    return _collect_with_census(root, suffixes, max_file_bytes)[0]


def _collect_with_census(
    root: Path, suffixes: Sequence[str], max_file_bytes: int = DEFAULT_MAX_FILE_BYTES
) -> tuple[tuple[str, ...], CollectionCensus, tuple[str, ...], dict[str, int], dict[str, int]]:
    """``collect`` plus the by-cause census, from the SAME single walk (task 082, R4).

    Partitions the walked set into suffix-skipped / ignore-skipped / kept in one pass, so the
    reconciliation arithmetic closes by construction and no second traversal invents a rival count.
    Untracked indexable paths are a second **git spawn**, not a second filesystem walk (task 092).
    Ignore-skip attribution is a per-path source tag from the matcher already used (task 095).
    The by-suffix breakdown of ``skipped_suffix`` is counted in the same loop (task 174) — the whole
    tally, capped only where it is published, so the reader can say what the total is made of.
    """
    matcher = load_ignore(root)
    wanted = {suffix.lower() for suffix in suffixes}
    tracked = gitutil.ls_files(root)
    found = _walk(root, matcher, wanted) if tracked is None else tracked
    kept: list[str] = []
    skipped_suffix = skipped_ignore = skipped_escape = skipped_oversize = 0
    ignore_sources: Counter[str] = Counter()
    skipped_suffixes: Counter[str] = Counter()
    inside = _containment(root)
    for path in found:
        if (suffix := _suffix(path)) not in wanted:
            skipped_suffix += 1
            # A suffix-less file is its own bucket rather than an empty key nothing can read.
            skipped_suffixes[suffix or "(none)"] += 1
        elif (source := matcher.ignore_source(path)) is not None:
            skipped_ignore += 1
            ignore_sources[source] += 1
        elif not inside(path):
            skipped_escape += 1
        elif _oversize(root / path, max_file_bytes):
            skipped_oversize += 1
        else:
            kept.append(path)
    untracked = _indexable_untracked(root, wanted, matcher) if tracked is not None else ()
    census = CollectionCensus(
        len(found),
        skipped_suffix,
        skipped_ignore,
        len(kept),
        len(untracked),
        skipped_escape,
        skipped_oversize,
    )
    return (
        tuple(sorted(kept)),
        census,
        untracked,
        dict(ignore_sources),
        dict(skipped_suffixes),
    )


def _oversize(full: Path, max_file_bytes: int) -> bool:
    """Whether the file is above the cap; an unstat-able file is kept, for the read to count it."""
    try:
        return full.stat().st_size > max_file_bytes
    except OSError:
        return False


def _indexable_untracked(
    root: Path, wanted: set[str], matcher: IgnoreMatcher
) -> tuple[str, ...]:
    """Untracked paths with a claimed suffix that code-atlas does not ignore (task 092)."""
    found = gitutil.ls_untracked(root)
    if found is None:
        return ()
    inside = _containment(root)
    return tuple(
        path
        for path in found
        if _suffix(path) in wanted and not matcher.is_ignored(path) and inside(path)
    )


def indexable(paths: Iterable[str], root: Path, suffixes: Sequence[str]) -> tuple[str, ...]:
    """The subset of ``paths`` this index covers: claimed suffix, not ignored, contained (342).

    The one definition of "indexable", so a caller asking *would this file be in the graph* can
    never drift from what :func:`collect` actually walks (047). Order follows ``paths``.
    """
    matcher = load_ignore(root)
    wanted = {suffix.lower() for suffix in suffixes}
    inside = _containment(root)
    return tuple(
        path
        for path in paths
        if _suffix(path) in wanted and not matcher.is_ignored(path) and inside(path)
    )


def collect_stubs(
    root: Path,
    stub_roots: Sequence[str],
    suffixes: Sequence[str],
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> tuple[str, ...]:
    """Filesystem walk of configured dependency roots — bypasses ignore/git (task 039).

    ``vendor/`` is a built-in ignore and usually gitignored, so neither ``collect`` nor
    ``git ls-files`` can see it. Stub indexing walks these trees directly. A configured root
    that is missing or not a directory fails loud (R5.3) — a typo must not look like stubs-off.
    A root that resolves outside the repo, a file whose link leads out, and an oversize file are
    skipped (430): a stub root is the repo's own word, so it is held to the repo's bounds.
    """
    wanted = {suffix.lower() for suffix in suffixes}
    found: list[str] = []
    for stub in stub_roots:
        base = root / stub
        if not base.is_dir():
            raise ConfigError(f"stub_roots: {stub!r} is not a directory under {root}")
        if not resolves_inside(root, base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d not in _STUB_SKIP_DIRS)
            for name in filenames:
                full = Path(dirpath) / name
                if full.suffix.lower() not in wanted:
                    continue
                rel = full.relative_to(root).as_posix()
                if _STUB_FILE_IGNORE.is_ignored(rel):
                    continue
                if not resolves_inside(root, full) or _oversize(full, max_file_bytes):
                    continue
                found.append(rel)
    return tuple(sorted(dict.fromkeys(found)))


def is_stub_path(path: str, stub_roots: Sequence[str] | None) -> bool:
    """True when ``path`` sits under a configured stub root."""
    if not stub_roots:
        return False
    return any(path == root or path.startswith(f"{root}/") for root in stub_roots)


def as_stub_result(result: ParseResult) -> ParseResult:
    """Stamp stub marker on nodes; drop CALLS/NEW edges (declarations-only backstop).

    The backstop is only ``CALLER_KINDS`` (CALLS/NEW). Body-level REFERENCES/IMPORTS from an
    adapter that ignores ``declarations_only`` can still land; honouring the flag is the adapter's
    job. Core never invents a language-specific body filter (R1.1).
    """
    if not result.ok:
        return result
    drop = frozenset(contract.CALLER_KINDS)
    nodes = tuple(_stamp_stub_node(dict(node)) for node in result.nodes)
    edges = tuple(
        edge for edge in result.edges if str(edge.get("kind") or "") not in drop
    )
    return ParseResult(
        path=result.path, ok=True, nodes=nodes, edges=edges, error=result.error
    )


def _reject_stub_source_overlap(paths: Sequence[str], stubs: Sequence[str]) -> None:
    """Fail loud when a stub root overlaps git-collected source (R5.3)."""
    clash = sorted(set(paths) & set(stubs))
    if clash:
        preview = ", ".join(clash[:3])
        raise ConfigError(
            f"stub_roots overlap collected source: {preview} "
            f"({len(clash)} files) — a stub root must hold dependencies only"
        )


def _stamp_stub_node(node: dict[str, object]) -> dict[str, object]:
    """Merge the stub flag into ``extra`` JSON without dropping a prior payload."""
    data: dict[str, object] = {}
    raw = node.get("extra")
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                data = parsed
            else:
                data = {"extra_value": parsed}
        except json.JSONDecodeError:
            data = {"raw_extra": raw}
    elif isinstance(raw, dict):
        data = dict(raw)
    data[contract.STUB_FLAG] = True
    node["extra"] = json.dumps(data, separators=(",", ":"), sort_keys=True)
    return node


class _Watchdog:
    """Kills an adapter whose blocking call has overrun, so no read waits forever (§4.1).

    One polling thread for the whole build: a timer per request would cost a thread per file, which
    is the per-request reader thread this design exists to avoid.
    """

    def __init__(self, timeout: float) -> None:
        self._timeout = timeout
        self._watched: dict[object, tuple[float, SubprocessAdapter]] = {}
        self._lock = threading.Lock()
        self._done = threading.Event()
        self._thread = threading.Thread(target=self._poll, name="code-atlas-watchdog", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._done.set()
        self._thread.join(timeout=WATCHDOG_INTERVAL * 4)

    @contextmanager
    def guard(self, adapter: SubprocessAdapter) -> Iterator[None]:
        """Bound one blocking call on ``adapter``; on overrun the child is killed, not signalled."""
        token = object()
        with self._lock:
            self._watched[token] = (time.monotonic() + self._timeout, adapter)
        try:
            yield
        finally:
            with self._lock:
                self._watched.pop(token, None)

    def _poll(self) -> None:
        while not self._done.wait(WATCHDOG_INTERVAL):
            now = time.monotonic()
            # Under the lock, so a deadline is read and acted on atomically. A call that returns in
            # the same instant may still be killed; it costs one restart, never a lost result.
            with self._lock:
                for deadline, adapter in self._watched.values():
                    if deadline <= now:
                        adapter.kill()


def _announce(config: Config, watchdog: _Watchdog) -> dict[str, SubprocessAdapter]:
    """Start one adapter per configured command and read its handshake.

    This is the only way to learn which suffixes exist, so a failure here is a configuration error
    and stays loud (R5.3) — a silent boot included, since no file is yet known to record unparsed.
    """
    started: dict[str, SubprocessAdapter] = {}
    try:
        for key in sorted(config.adapter_cmds):
            adapter = _adapter(config, key)
            with watchdog.guard(adapter):
                adapter.start()
            started[key] = adapter
    except BaseException as error:
        for adapter in started.values():
            adapter.stop()
        if isinstance(error, AdapterContractError):
            record_refusal(config.db_path, error, proven=started)  # named next session (374)
        raise
    clear_refusals(config.db_path)
    return started


def _require_configured_adapters(config: Config) -> None:
    """Empty ``adapter_cmds`` is misconfiguration, not an empty repo (task 064 / R5.3)."""
    if config.adapter_cmds:
        return
    raise AdapterError(
        "no adapters configured — set CA_<LANG>_CMD or [adapter_cmd].<lang> in "
        "code-atlas/config.toml under your user config dir ($XDG_CONFIG_HOME or ~/.config; "
        "%APPDATA% on Windows)"
    )


def _adapter(config: Config, key: str) -> SubprocessAdapter:
    command = config.adapter_cmd(key)
    if command is None:
        raise AdapterError(
            f"adapter {key!r} has no configured command — set CA_{key.upper()}_CMD"
        )
    return SubprocessAdapter(
        key,
        command,
        config.root,
        host_root=config.host_root,
        container_root=config.container_root,
        handshake_timeout=config.adapter_timeout,
    )


def _span_owners(
    announced: Mapping[str, SubprocessAdapter], owners: Mapping[str, str]
) -> dict[str, str]:
    """Suffix -> key for the adapters that read an embedded region (capability ``spans``, 399)."""
    return {
        suffix: key
        for suffix, key in owners.items()
        if announced[key].capabilities.get("spans") is True
    }


def _names(announced: Mapping[str, SubprocessAdapter]) -> dict[str, str]:
    """Key -> the name each adapter announced: the language its rows are stamped with."""
    return {key: adapter.name for key, adapter in announced.items()}


class _Guests:
    """The adapters reading one worker's embedded regions, each started on its first region (399).

    A worker owns its own processes, so no pipe is shared and a repo with no region starts none.
    ``lent`` adapters (one-shot ``parse_files``) are used as they are and never stopped here.
    """

    def __init__(
        self,
        config: Config,
        watchdog: "_Watchdog",
        owners: Mapping[str, str],
        languages: Mapping[str, str],
        lent: Mapping[str, SubprocessAdapter] | None = None,
    ) -> None:
        self._config = config
        self._watchdog = watchdog
        self._owners = owners
        self._languages = languages
        self._lent = dict(lent or {})
        self._own: dict[str, SubprocessAdapter] = {}

    def reader(self, path: str) -> embedded.Reader:
        stub = is_stub_path(path, self._config.stub_roots)

        def read(region: Mapping[str, object]) -> tuple[str, ParseResult] | None:
            key = self._owners.get(str(region.get("suffix")).lower())
            spans = region.get("spans")
            if key is None or not isinstance(spans, list):
                return None
            try:
                adapter = self._adapter(key)
                with self._watchdog.guard(adapter):
                    result = adapter.parse(
                        path,
                        declarations_only=stub,
                        spans=spans,
                        suffix=str(region["suffix"]),
                    )
            except AdapterError:
                self._drop(key)
                return None
            return self._languages[key], result

        return read

    def stop(self) -> None:
        for key in list(self._own):
            self._drop(key)

    def _adapter(self, key: str) -> SubprocessAdapter:
        if key in self._lent:
            return self._lent[key]
        if key not in self._own:
            self._own[key] = _start(self._config, self._watchdog, key)
        return self._own[key]

    def _drop(self, key: str) -> None:
        adapter = self._own.pop(key, None)
        if adapter is not None:
            adapter.stop()


def _owners(announced: Mapping[str, SubprocessAdapter]) -> dict[str, str]:
    """Suffix -> configuration key, built through the driver's own duplicate-claim check."""
    index = extension_index(announced.values())
    key_of = {id(adapter): key for key, adapter in announced.items()}
    return {suffix: key_of[id(adapter)] for suffix, adapter in index.items()}


def _containment(root: Path) -> Callable[[str], bool]:
    """``path -> resolves inside root``: one resolve per directory, one lstat per file (342)."""
    parents: dict[Path, bool] = {}

    def inside(path: str) -> bool:
        full = root / path
        if full.parent not in parents:
            parents[full.parent] = resolves_inside(root, full.parent)
        return parents[full.parent] and (not full.is_symlink() or resolves_inside(root, full))

    return inside


def _walk(root: Path, matcher: IgnoreMatcher, wanted: set[str]) -> list[str]:
    """The fallback when there is no git index: walk the tree, pruning ignored directories."""
    found: list[str] = []
    stack = [root]
    while stack:
        for entry in sorted(stack.pop().iterdir()):
            relative = entry.relative_to(root).as_posix()
            if entry.is_symlink() and entry.is_dir():
                continue  # a loop never ends and a link to / walks the host (342)
            if entry.is_dir():
                if not matcher.is_ignored(relative, is_dir=True):
                    stack.append(entry)
            elif entry.suffix.lower() in wanted:
                found.append(relative)
    return found


def _reconcile(store: GraphStore, paths: Sequence[str]) -> int:
    """Drop every indexed path the collection no longer yields, with its nodes and edges (§8.1).

    No bookmark exemption: since 068 the rules path has no ``files`` row, so it cannot appear here.
    A pre-068 row does, and reconciling it away *is* the purge — enrichment, which runs after,
    re-inserts its edges in the same build.
    """
    gone = sorted(set(store.file_paths()) - set(paths))
    for path in gone:
        store.remove_file(path)
    return len(gone)


def _announced_capabilities(
    announced: Mapping[str, SubprocessAdapter],
) -> dict[str, dict[str, bool]]:
    """Read the handshake flags now (231): an adapter that dies later announces nothing."""
    return {adapter.name: dict(adapter.capabilities) for adapter in announced.values()}


def _announced_symbol_shapes(announced: Mapping[str, SubprocessAdapter]) -> dict[str, object]:
    """Each adapter's suffixes and grep shapes, read at the handshake like the flags (345)."""
    return {
        adapter.name: {"extensions": list(adapter.extensions), "shapes": adapter.symbol_shapes}
        for adapter in announced.values()
    }


def _parse_all(
    config: Config,
    store: GraphStore,
    watchdog: _Watchdog,
    announced: Mapping[str, SubprocessAdapter],
    owners: Mapping[str, str],
    paths: Sequence[str],
    progress: "_Progress | None" = None,
    *,
    again: tuple[Mapping[str, str], Mapping[str, str]] | None = None,
) -> dict[str, int]:
    """Fan each adapter's paths across its own workers, writing every result on this thread.

    ``again`` is a second call's names and span owners, read before the first: a worker stops an
    announced adapter that dies and never hands back a live one, so it is not reused either (498).
    """
    # Read the announced names now: an adapter that dies later can no longer say what it was.
    languages, span_owners = again or (_names(announced), _span_owners(announced, owners))
    tally = {"parsed": 0, "failed": 0, "nodes": 0, "edges": 0}
    pending = set(paths)

    for key in sorted(announced):
        group = [path for path in paths if owners[_suffix(path)] == key]
        if group:
            first = None if again else announced[key]
            _parse_group(
                config,
                store,
                watchdog,
                key,
                languages[key],
                first,
                group,
                tally,
                pending,
                progress,
                span_owners,
                languages,
            )

    for path in sorted(pending):
        # Nothing ever answered for these: every worker retired, or none could be started.
        language = languages[owners[_suffix(path)]]
        store.upsert_file(
            path,
            _digest(config.root / path, config.root),
            language,
            parsed_ok=False,
            fingerprint=_whitespace_fingerprint(config.root / path, config.root) or None,
        )
        tally["failed"] += 1
        if progress is not None:
            progress.tick()
    return tally


def _parse_group(
    config: Config,
    store: GraphStore,
    watchdog: _Watchdog,
    key: str,
    language: str,
    first: SubprocessAdapter | None,
    group: Sequence[str],
    tally: dict[str, int],
    pending: set[str],
    progress: "_Progress | None" = None,
    span_owners: Mapping[str, str] | None = None,
    languages: Mapping[str, str] | None = None,
) -> None:
    """One adapter's whole share, on ``min(workers, len(group))`` processes and one writer."""
    work: queue.Queue[str] = queue.Queue()
    for path in group:
        work.put(path)
    # Bounded, so a slow writer back-pressures the workers instead of buffering the whole graph.
    results: queue.Queue[_Outcome | None] = queue.Queue(maxsize=max(2, config.workers * 2))

    count = max(1, min(config.workers, len(group)))
    workers = [
        threading.Thread(
            target=_work,
            args=(
                config,
                watchdog,
                key,
                work,
                results,
                first if index == 0 else None,
                _Guests(config, watchdog, span_owners or {}, languages or {}),
            ),
            name=f"code-atlas-worker-{key}-{index}",
            daemon=True,
        )
        for index in range(count)
    ]
    for worker in workers:
        worker.start()

    alive = count
    while alive:
        item = results.get()
        if item is None:
            alive -= 1
            continue
        path, digest, result = item
        fingerprint = _whitespace_fingerprint(config.root / path, config.root)
        _write(
            store, path, digest, language, result, tally, fingerprint=fingerprint
        )
        pending.discard(path)
        if progress is not None:
            progress.tick()
    for worker in workers:
        worker.join()


def _work(
    config: Config,
    watchdog: _Watchdog,
    key: str,
    work: queue.Queue[str],
    results: queue.Queue[_Outcome | None],
    started: SubprocessAdapter | None,
    guests: _Guests,
) -> None:
    """One worker: own one adapter, drain the queue, report every outcome, then signal with None.

    A dead or killed adapter is replaced and the worker carries on; one that cannot be started at
    all retires the worker, handing the path back so another worker can still try it.
    """
    adapter = started
    try:
        while True:
            try:
                path = work.get_nowait()
            except queue.Empty:
                return
            if adapter is None:
                try:
                    adapter = _start(config, watchdog, key)
                except AdapterError:
                    work.put(path)
                    return
            try:
                with watchdog.guard(adapter):
                    result = adapter.parse(
                        path,
                        declarations_only=is_stub_path(path, config.stub_roots),
                        source_roots=config.source_roots,
                    )
            except AdapterError as error:
                result = ParseResult(path=path, ok=False, error=str(error))
                adapter.stop()
                adapter = None
            result = embedded.merge(result, guests.reader(path))
            if is_stub_path(path, config.stub_roots) and result.ok:
                result = as_stub_result(result)
            results.put((path, _digest(config.root / path, config.root), result))
    finally:
        try:
            if adapter is not None and adapter is not started:
                adapter.stop()
        finally:
            guests.stop()
        results.put(None)


def _start(config: Config, watchdog: _Watchdog, key: str) -> SubprocessAdapter:
    adapter = _adapter(config, key)
    with watchdog.guard(adapter):
        adapter.start()
    return adapter


def _write(
    store: GraphStore,
    path: str,
    digest: str,
    language: str,
    result: ParseResult,
    tally: dict[str, int],
    *,
    fingerprint: str | None = None,
) -> None:
    """Persist one file's outcome. Edges go in exactly as the adapter emitted them — bare (R3.3)."""
    store.upsert_file(
        path, digest, language, parsed_ok=result.ok, fingerprint=fingerprint or None
    )
    # Nodes are *decided* here, not in the store: an adapter that omits `is_test` gets the path
    # convention filled in before the write, so a tool can read one field either way (262).
    apply_test_role(result.nodes)
    try:
        deduped = store.replace_file_rows(path, result.nodes, result.edges)
    except WRITE_ERRORS:
        # A per-file store error is a bad *file*, not a bad build: soft-fail and continue (R5.1).
        store.upsert_file(
            path, digest, language, parsed_ok=False, fingerprint=fingerprint or None
        )
        tally["failed"] += 1
        return
    if result.ok:
        tally["parsed"] += 1
        tally["nodes"] += len(result.nodes) - deduped
        tally["edges"] += len(result.edges)
    else:
        tally["failed"] += 1


def _record_meta(
    config: Config,
    store: GraphStore,
    suffixes: Sequence[str],
    census: CollectionCensus,
    untracked: tuple[str, ...] = (),
    ignore_sources: Mapping[str, int] | None = None,
    skipped_suffixes: Mapping[str, int] | None = None,
    capabilities_by_language: Mapping[str, Mapping[str, bool]] | None = None,
    shapes_by_language: Mapping[str, object] | None = None,
    *,
    head: gitutil.GitHead,
) -> None:
    """Stamp the build (§8.1 step 4). Clear commit/ref when git cannot name them (077).

    The collection census is stamped so verbose ``get_index_status`` can publish the denominator an
    outsider reconciles ``files`` against, without re-walking the tree (task 082, R4). Untracked
    indexable paths and per-source ignore counts live on sibling keys — ``collection_census()``
    int-casts every value (092 / 095).
    """
    store.set_meta(CONTRACT_VERSION_KEY, str(contract.CONTRACT_VERSION))
    store.set_meta(BUILT_AT_KEY, store.now())
    publish_definition_order(store, config)
    # Both build paths reach here only after the late writes, so this is the graph's completion
    # stamp as well as its revision stamp (task 178).
    store.set_meta(BUILD_COMPLETE_KEY, BUILD_COMPLETE)
    claimed = sorted({s.lower() for s in suffixes})
    store.set_meta(INDEXED_SUFFIXES_KEY, ",".join(claimed))
    # What the graph HOLDS, beside what the build CLAIMED (task 173). Both are stamped here, once
    # per build, so no answer pays a scan of ``files`` to know the index's own coverage gaps.
    store.set_meta(COVERED_SUFFIXES_KEY, ",".join(store.suffixes_with_files(claimed)))
    store.set_meta(COVERED_LANGUAGES_KEY, ",".join(store.indexed_languages()))
    # Which adapter's edges are healthy, stamped here for the same reason (task 183): a
    # whole-graph blend cannot be attributed, and a GROUP BY over edges must not reach an answer.
    # One scan, both facts (183's tier mix + 186's emitted-kind sets) — see edge_language_census.
    languages = store.edge_language_census()
    store.set_meta(EDGE_HEALTH_BY_LANGUAGE_KEY, json.dumps(languages.health, sort_keys=True))
    store.set_meta(EMITTED_KINDS_BY_LANGUAGE_KEY, json.dumps(languages.kinds, sort_keys=True))
    # Unmodelled resolution — clear when empty so rebuild cannot keep a stale refuse (061/279).
    resolution = store.unmodelled_resolution_by_language()
    if resolution:
        store.set_meta(
            UNMODELLED_RESOLUTION_BY_LANGUAGE_KEY,
            json.dumps(resolution, sort_keys=True),
        )
    else:
        store.delete_meta(UNMODELLED_RESOLUTION_BY_LANGUAGE_KEY)
    if capabilities_by_language is not None:
        store.set_meta(
            CAPABILITIES_BY_LANGUAGE_KEY,
            json.dumps(
                {name: dict(caps) for name, caps in sorted(capabilities_by_language.items())},
                sort_keys=True,
            ),
        )
    if shapes_by_language is not None:
        # Read by the grep-time nudge, which must not spawn an adapter per grep (345).
        shapes = json.dumps(shapes_by_language, sort_keys=True)
        store.set_meta(SYMBOL_SHAPES_BY_LANGUAGE_KEY, shapes)
    store.set_meta(COLLECTION_CENSUS_KEY, json.dumps(asdict(census)))
    store.set_meta(UNTRACKED_INDEXABLE_KEY, json.dumps(list(untracked)))
    sources = {key: count for key, count in dict(ignore_sources or {}).items() if count}
    store.set_meta(IGNORE_SOURCES_KEY, json.dumps(dict(sorted(sources.items()))))
    # Which config produced these contents (task 175). The index can now be asked, so a rebuild
    # after a config edit is checkable rather than a matter of remembering.
    store.set_meta(CONFIG_IDENTITY_KEY, config.identity)
    # What `skipped_suffix` is made of — its own key, not inside the int-casting census (R1.7).
    by_suffix = {key: count for key, count in dict(skipped_suffixes or {}).items() if count}
    store.set_meta(SKIPPED_SUFFIX_COUNTS_KEY, json.dumps(dict(sorted(by_suffix.items()))))
    # Mirror pairs for name-search ordering — same 115 computation, once per build (277 / R4.3).
    from code_atlas.mirror_search import MIRROR_SEARCH_KEY, build_mirror_search_stamp

    stamp = build_mirror_search_stamp(store)
    if stamp.get("pairs"):
        store.set_meta(MIRROR_SEARCH_KEY, json.dumps(stamp, sort_keys=True))
    else:
        store.delete_meta(MIRROR_SEARCH_KEY)
    store.reload_mirror_search_stamp()
    # The HEAD read before the tree, never one read now: stamp old, never new (360).
    commit, ref = head
    if commit is not None:
        store.set_meta(LAST_COMMIT_KEY, commit)
    else:
        store.delete_meta(LAST_COMMIT_KEY)
    if ref is not None:
        store.set_meta(LAST_REF_KEY, ref)
    else:
        store.delete_meta(LAST_REF_KEY)


def _suffix(path: str) -> str:
    return PurePosixPath(path).suffix.lower()


def _digest(path: Path, root: Path | None = None) -> str:
    """A content hash of the file's **bytes**, or the empty string when it cannot be read.

    Streamed through :func:`open_inside`, so a file that leads out of ``root`` (the file's own
    directory without one) hashes as unreadable rather than as the outside file (430).
    """
    hasher = hashlib.sha256()
    try:
        with open_inside(path.parent if root is None else root, path) as handle:
            while chunk := handle.read(_READ_CHUNK):
                hasher.update(chunk)
    except OSError:
        return ""
    return hasher.hexdigest()
