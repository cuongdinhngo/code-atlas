"""Optional framework-indirection enrichment from JSON rules (task 040 / 062).

Rules live **outside** ``adapters/`` (R2.2). The core applies them generically — no
``if framework == …`` (R1.1). Off when ``config.indirection_rules`` is unset.
"""

from __future__ import annotations

import bisect
import fnmatch
import hashlib
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NamedTuple

from code_atlas import contract, records, routes
from code_atlas.config import Config, ConfigError, definition_globs
from code_atlas.containment import read_bytes, read_text, resolves_inside
from code_atlas.limits import checked_pattern
from code_atlas.store import GraphStore

# The digest of the rule files the index was built under; "" when the knob was off (396).
RULES_DIGEST_KEY = "indirection_rules_digest"

# Per keyed_calls rule, the last build's sites whose string key was not read (398).
KEYS_UNREAD_KEY = "keyed_calls_keys_unread"

# Synthetic path holding rule-emitted edges; replaced each build, dropped when rules are off.
# Not a real on-disk file — no files row / File node (068); nav treats edges as rule-derived.
INDIRECTION_FILE = ".code-atlas/indirection-rules"

_HEURISTIC = contract.CONFIDENCE_TIERS[1]

# A quoted string literal, as the line read (an index whose adapter captured no value) finds one.
_STRING_LIT = re.compile(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*\"""")
# What a keyed_calls rule may emit: a call, or a write / row removal of the table it names (364).
_KEYED_KINDS: tuple[str, ...] = ("CALLS", contract.WRITES, contract.DELETES)
# keyed_calls placeholders: `{key}`, or a key_pattern's named groups / an object's fields (361).
_TEMPLATE_PLACEHOLDER = re.compile(r"\{([^{}]+)\}")
# One whole top-level entry `name: 'value'` / `'name' => "value"` of an object/array literal (361).
_LITERAL_FIELD = re.compile(
    r"""\s*(['"]?)([A-Za-z_$][\w$]*)\1\s*(?::|=>)\s*('(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")\s*"""
)
# The callee's own name, the last identifier of its qname: where its argument list starts (352).
_IDENTIFIER = re.compile(r"[A-Za-z_$][\w$]*")
_OPENERS = {"(": ")", "[": "]", "{": "}"}
# The long form of an array literal, `array (…)` with any case and spacing (406).
_ARRAY_CALL = re.compile(r"array\s*\(", re.IGNORECASE)


# One keyed_calls edge as the census sees it: (source, target_raw, line, kind) — 222/352/364.
Stamp = tuple[str, str, int, str]


class KeyedCall(NamedTuple):
    """One ``keyed_calls`` rule: where the key comes from and the template it fills (222/361)."""

    setter: str
    key_arg: int
    key_from: str
    template: str
    # Searched in the string key: its named groups, else group 1 as `{key}`, fill the template.
    pattern: re.Pattern[str] | None = None
    # The edge the rule emits: a call, or a write / row removal onto a `Table` it names (364).
    kind: str = "CALLS"
    # A keyword argument naming the key, read before ``key_arg`` (0 = no positional key) — 398.
    key_kw: str | None = None


class TemplateRef(NamedTuple):
    """One ``template_refs`` rule: a reference read from a file's text, not from a call (406)."""

    files: tuple[str, ...]
    pattern: re.Pattern[str]
    template: str
    # Its named groups, found once per file, fill the template too; two values or none link nothing.
    context: re.Pattern[str] | None = None
    kind: str = "CALLS"


# The declared definition precedence a tool reads when a qname has several definitions (414).
DEFINITION_PRECEDENCE_META_KEY = "definition_precedence"
# The toml's ``definition_order`` (437), read before the rules file's precedence.
DEFINITION_ORDER_META_KEY = "definition_order"

@dataclass(frozen=True, slots=True)
class RulesPayload:
    """Validated aliases/calls/view_data/keyed_calls plus a content digest (load before parse)."""

    aliases: tuple[tuple[str, str], ...]
    calls: tuple[tuple[str, str, int], ...]
    view_data: tuple[tuple[str, int, str], ...]
    keyed_calls: tuple[KeyedCall, ...]
    digest: str
    # Text references the core reads from indexed files (406).
    template_refs: tuple[TemplateRef, ...] = ()
    # Declared route tables (385): a lookup the build resolves into meta, never edges.
    routes: tuple[routes.RouteBlock, ...] = ()
    # Declared record sources (407): read here so their bytes join the digest; resolved into meta.
    records: tuple[records.RecordSet, ...] = ()
    # Path globs, most authoritative first: the definition that answers for a shared qname (414).
    precedence: tuple[str, ...] = ()


def load_indirection_rules(config: Config) -> RulesPayload | None:
    """Validate and parse configured rule files, or ``None`` when the knob is off.

    Call this **before** the expensive parse so a bad rules file fails loud without leaving
    an unresolved half-built index (R5.3).
    """
    paths = config.indirection_rules
    if not paths:
        return None

    aliases: list[tuple[str, str]] = []
    calls: list[tuple[str, str, int]] = []
    view_data: list[tuple[str, int, str]] = []
    keyed_calls: list[KeyedCall] = []
    template_refs: list[TemplateRef] = []
    route_blocks: list[routes.RouteBlock] = []
    record_sets: list[records.RecordSet] = []
    precedence: list[str] = []
    digester = hashlib.sha256()
    for relative in sorted(paths):
        full = config.root / relative
        if not full.is_file():
            raise ConfigError(f"indirection_rules: {relative!r} is not a file under {config.root}")
        if not resolves_inside(config.root, full):
            raise ConfigError(f"indirection_rules: {relative!r} resolves outside {config.root}")
        try:
            raw_bytes = read_bytes(config.root, full)
        except OSError as error:
            raise ConfigError(
                f"indirection_rules: {relative!r} could not be read ({error})"
            ) from error
        digester.update(relative.encode("utf-8"))
        digester.update(b"\0")
        digester.update(raw_bytes)
        digester.update(b"\0")
        parsed = _load_rules(relative, raw_bytes)
        aliases.extend(parsed[0])
        calls.extend(parsed[1])
        view_data.extend(parsed[2])
        keyed_calls.extend(parsed[3])
        route_blocks.extend(routes.read_blocks(parsed[4], relative, config.root, digester.update))
        template_refs.extend(parsed[5])
        record_sets.extend(records.read_blocks(parsed[6], relative, config.root, digester.update))
        precedence.extend(_precedence(parsed[7], relative))

    return RulesPayload(
        aliases=tuple(aliases),
        calls=tuple(calls),
        view_data=tuple(view_data),
        keyed_calls=tuple(keyed_calls),
        digest=digester.hexdigest(),
        routes=tuple(route_blocks),
        template_refs=tuple(template_refs),
        records=tuple(record_sets),
        precedence=tuple(dict.fromkeys(precedence)),
    )


def _precedence(raw: object, label: str) -> list[str]:
    """``{"precedence": [glob, …]}``: which definition answers when a qname has several (414)."""
    if raw is None:
        return []
    globs = raw.get("precedence") if isinstance(raw, dict) else None
    if not isinstance(globs, list) or not all(isinstance(g, str) and g.strip() for g in globs):
        raise ConfigError(
            f"indirection_rules: {label!r} definitions.precedence must be a list of path globs"
        )
    return definition_globs(f"indirection_rules: {label!r} definitions.precedence", globs)


def publish_definitions(store: GraphStore, payload: RulesPayload | None) -> None:
    """Store the declared definition precedence, or drop it when none is declared (414)."""
    if payload is None or not payload.precedence:
        store.delete_meta(DEFINITION_PRECEDENCE_META_KEY)
    else:
        store.set_meta(DEFINITION_PRECEDENCE_META_KEY, json.dumps(list(payload.precedence)))


def publish_definition_order(store: GraphStore, config: Config) -> None:
    """Store the toml's ``definition_order``, or drop it — on every build, since a toml edit moves
    no rules digest and parses no file (437)."""
    if config.definition_order:
        store.set_meta(DEFINITION_ORDER_META_KEY, json.dumps(list(config.definition_order)))
    else:
        store.delete_meta(DEFINITION_ORDER_META_KEY)


def rules_digest(payload: RulesPayload | None) -> str:
    """The digest a build stores for ``payload``: ``""`` when no rules are configured (396)."""
    return "" if payload is None else payload.digest


class RulesDrift(NamedTuple):
    """The build's rules digest against the files on disk; ``current`` is None when unreadable."""

    built: str | None
    current: str | None
    error: str | None = None


def rules_drift(config: Config, store: GraphStore) -> RulesDrift | None:
    """Why rule-fed answers are stale, or ``None`` when the index holds today's rules (396).

    The one predicate the status and every rule-fed tool ask (R1.8). An index with no stored
    digest predates 396, so it is never attested current under configured rules (R5.6).
    """
    built = store.get_meta(RULES_DIGEST_KEY)
    try:
        current = rules_digest(load_indirection_rules(config))
    except ConfigError as error:
        return RulesDrift(built, None, str(error))
    if (built or "") == current:
        return None
    return RulesDrift(built, current)


class Enriched(NamedTuple):
    """Rows this run wrote from the rules, counted where they are built — no re-query (task 051)."""

    nodes: int
    edges: int
    # Per keyed_calls rule: stamps it emitted — post-resolve census (task 222).
    keyed_call_groups: tuple[tuple[Stamp, ...], ...] = ()
    # Per call site and string key: the stamps every keyed_calls rule emitted for it (352).
    keyed_call_sites: tuple[tuple[Stamp, ...], ...] = ()
    # Per keyed_calls rule: sites with a string literal where its key is, yet no key read (398).
    keys_unread: tuple[dict[str, object], ...] = ()


NOTHING = Enriched(nodes=0, edges=0)


def apply_indirection_rules(
    config: Config, store: GraphStore, *, payload: RulesPayload | None = None
) -> Enriched:
    """Replace synthetic ALIASES/CALLS/WRITES/DELETES/PROVIDES_VIEW_DATA rows, or clear when off.

    Edges keep ``file_path=INDIRECTION_FILE``; there is no ``files`` row and no File node
    (task 068 — counters and source-file tools must not treat the bookmark as source).
    """
    # Always purge first so a pre-068 index cannot keep a leftover files/File bookmark.
    store.remove_file(INDIRECTION_FILE)
    if not config.indirection_rules:
        return NOTHING

    loaded = payload if payload is not None else load_indirection_rules(config)
    if loaded is None:
        return NOTHING

    edges: list[dict[str, object]] = []
    for source, target in loaded.aliases:
        edges.append(
            {
                "kind": "ALIASES",
                "source_qname": source,
                "target_raw": target,
                "file_path": INDIRECTION_FILE,
                "line": 1,
                "confidence_tier": _HEURISTIC,
            }
        )
    for source, target, line in loaded.calls:
        edges.append(
            {
                "kind": "CALLS",
                "source_qname": source,
                "target_raw": target,
                "file_path": INDIRECTION_FILE,
                "line": line,
                "confidence_tier": _HEURISTIC,
            }
        )
    edges.extend(_view_data_edges(config, store, loaded.view_data))
    keyed_edges, keyed_groups, keyed_sites, unread = _keyed_calls_edges(
        config, store, loaded.keyed_calls
    )
    edges.extend(keyed_edges)
    text_edges, text_groups, text_sites = _template_ref_edges(config, store, loaded.template_refs)
    edges.extend(text_edges)

    store.replace_file_rows(INDIRECTION_FILE, [], edges)
    return Enriched(
        nodes=0,
        edges=len(edges),
        keyed_call_groups=keyed_groups + text_groups,
        keyed_call_sites=keyed_sites + text_sites,
        keys_unread=unread,
    )


_SHORT_CLASS_SCAN = 1000
# A keyed rule of these kinds names a table (364); of any other, a callee.
_TABLE_RULE_KINDS = (contract.READS, contract.WRITES, contract.DELETES)


def publish_routes(store: GraphStore, payload: RulesPayload | None) -> int:
    """Store the resolved route table in meta (or drop it); return ``routes_unresolved`` (385).

    A target is a stored qname or an indexed file; a row naming neither is counted, not linked.
    Where every declared row went is stored beside the table for ``get_index_status`` (411).
    """
    if payload is None or not payload.routes:
        store.delete_meta(routes.ROUTES_META_KEY)
        store.delete_meta(routes.ROUTES_AMBIGUOUS_META_KEY)
        store.delete_meta(routes.ROUTES_CENSUS_META_KEY)
        return 0
    files = set(store.file_paths())

    def locate(target: str) -> str | None:
        if target in files:
            return target
        rows = store.nodes_by_qualified_name(target, limit=1)
        return str(rows[0]["file_path"]) if rows else None

    def candidates(target: str) -> list[tuple[str, str]]:
        """Members named ``method`` of a class whose last qname component is the short class."""
        parts = routes.short_target(target)
        if parts is None:
            return []
        suffix = f"{parts[0]}{contract.MEMBER_SEPARATOR}{parts[1]}"
        found: dict[str, str] = {}
        rows = store.nodes_by_qname_endswith(parts[1], suffix, limit=_SHORT_CLASS_SCAN)
        if len(rows) == _SHORT_CLASS_SCAN:
            return []  # a cut list could hide a rival; unresolved beats a guess (R5.2)
        for row in rows:
            qname = str(row["qualified_name"])
            before = qname[: -len(suffix)]
            # Whole component, exact case: `LIKE` folds case and `Order` never names `AcmeOrder`.
            if qname.endswith(suffix) and (not before or not re.match(r"[\w$]", before[-1])):
                found.setdefault(qname, str(row["file_path"]))
        return sorted(found.items())

    ambiguous: list[dict[str, object]] = []
    census = routes.Census()
    table, unresolved = routes.resolve(payload.routes, locate, candidates, ambiguous, census)
    store.set_meta(routes.ROUTES_META_KEY, routes.dump(table))
    store.set_meta(
        routes.ROUTES_CENSUS_META_KEY, json.dumps(census.as_status(table), sort_keys=True)
    )
    if ambiguous:
        store.set_meta(routes.ROUTES_AMBIGUOUS_META_KEY, json.dumps(ambiguous, sort_keys=True))
    else:
        store.delete_meta(routes.ROUTES_AMBIGUOUS_META_KEY)
    return unresolved


def publish_records(store: GraphStore, payload: RulesPayload | None) -> None:
    """Store the declared records with the targets the index holds, and their counts (407).

    A target is a stored qname, an indexed file, or — failing both — the one ``Table`` whose
    qname matches it ignoring case (215's writer rule); anything else is a dangling pair.
    """
    if payload is None or not payload.records:
        store.delete_meta(records.RECORDS_META_KEY)
        store.delete_meta(records.RECORDS_STATUS_META_KEY)
        store.delete_meta(records.RECORDS_STOP_AT_META_KEY)
        store.delete_meta(records.RECORDS_ATTRIBUTES_META_KEY)
        return
    files = set(store.file_paths())
    named = sorted({t for block in payload.records for r in block.records for t in r.targets})
    exact = store.nodes_by_qualified_names(named, limit=1)
    misses = [target for target in named if target not in files and not exact.get(target)]
    folded = (
        store.nodes_by_qualified_names_casefold(
            misses, kind=contract.TABLE_KIND, limit=2, distinct_qnames=True
        )
        if misses
        else {}
    )

    def locate(target: str) -> str | None:
        if target in files or exact.get(target):
            return target
        rows = folded.get(target) or []
        return str(rows[0]["qualified_name"]) if len(rows) == 1 else None

    stored, counts = records.resolve(payload.records, locate)
    store.set_meta(records.RECORDS_META_KEY, records.dump(stored))
    store.set_meta(records.RECORDS_STATUS_META_KEY, json.dumps(counts, sort_keys=True))
    stop_at = sorted({glob for block in payload.records for glob in block.stop_at})
    if stop_at:
        store.set_meta(records.RECORDS_STOP_AT_META_KEY, json.dumps(stop_at))
    else:
        store.delete_meta(records.RECORDS_STOP_AT_META_KEY)
    declared = sorted({path for block in payload.records for path in block.attributes})
    if declared:
        store.set_meta(records.RECORDS_ATTRIBUTES_META_KEY, json.dumps(declared))
    else:
        store.delete_meta(records.RECORDS_ATTRIBUTES_META_KEY)


def is_rule_edge_path(path: object) -> bool:
    """True when an edge ``file_path`` is the synthetic indirection bookmark."""
    return path == INDIRECTION_FILE


def is_rule_edge_kind(kind: object) -> bool:
    """True when ``kind`` is only ever emitted by rules (task 062)."""
    return kind == contract.PROVIDES_VIEW_DATA


def view_data_key(target_raw: object) -> str | None:
    """Strip ``viewdata:`` from a PROVIDES_VIEW_DATA ``target_raw``, or ``None`` if malformed."""
    if not isinstance(target_raw, str) or not target_raw.startswith(contract.VIEW_DATA_PREFIX):
        return None
    key = target_raw[len(contract.VIEW_DATA_PREFIX) :]
    return key if key else None


def _view_data_edges(
    config: Config, store: GraphStore, rules: tuple[tuple[str, int, str], ...]
) -> list[dict[str, object]]:
    if not rules:
        return []
    # Indexed per-setter lookups (idx_edges_raw) — O(matching sites), not a capped CALLS prefix.
    out: list[dict[str, object]] = []
    seen: set[tuple[str, str, int]] = set()
    line_cache: dict[tuple[str, int], str | None] = {}
    for setter, key_arg, key_from in rules:
        for edge in _calls_for_setter(store, setter):
            if edge.get("file_path") == INDIRECTION_FILE:
                continue
            args = edge.get("args")
            source = str(edge.get("source_qname") or "")
            line = edge.get("line")
            if not source or type(line) is not int:
                continue
            rel = edge.get("file_path")
            if not isinstance(rel, str) or not rel:
                continue
            keys = _keys_for_rule(
                config, edge, args, key_arg, key_from, rel, line, line_cache
            )
            for key in keys:
                stamp = (source, key, line)
                if stamp in seen:
                    continue
                seen.add(stamp)
                out.append(
                    {
                        "kind": contract.PROVIDES_VIEW_DATA,
                        "source_qname": source,
                        "target_raw": f"{contract.VIEW_DATA_PREFIX}{key}",
                        "file_path": INDIRECTION_FILE,
                        "line": line,
                        "confidence_tier": _HEURISTIC,
                    }
                )
    out.sort(
        key=lambda row: (
            str(row["source_qname"]),
            str(row["target_raw"]),
            int(row["line"]) if type(row["line"]) is int else 0,
        )
    )
    return out


def _keyed_calls_edges(
    config: Config,
    store: GraphStore,
    rules: tuple[KeyedCall, ...],
) -> tuple[
    list[dict[str, object]],
    tuple[tuple[Stamp, ...], ...],
    tuple[tuple[Stamp, ...], ...],
    tuple[dict[str, object], ...],
]:
    """CALLS edges whose target is a call's string key filled into ``target_template`` (222/361).

    Also returns, per (source, line, literal) site, the stamps every rule emitted for it (352): a
    literal two rules read differently is still one site, so it is counted once when neither links.
    Last, per rule, the sites whose key position held a string literal yet named no key (398).
    """
    if not rules:
        return [], (), (), ()
    unread: list[dict[str, object]] = []
    out: list[dict[str, object]] = []
    groups: list[tuple[Stamp, ...]] = []
    sites: dict[tuple[str, int, str], list[Stamp]] = {}
    seen: set[Stamp] = set()
    line_cache: dict[tuple[str, int], str | None] = {}
    for rule in rules:
        group: list[Stamp] = []
        missed = 0
        for edge in _calls_for_setter(store, rule.setter):
            if edge.get("file_path") == INDIRECTION_FILE:
                continue
            source = str(edge.get("source_qname") or "")
            line = edge.get("line")
            rel = edge.get("file_path")
            if not source or type(line) is not int or not isinstance(rel, str) or not rel:
                continue
            found = _keyed_values(config, edge, rule, rel, line, line_cache)
            if not found and _key_unread(config, edge, rule, rel, line, line_cache):
                missed += 1
            unknown = (source, contract.UNKNOWN_NAME, line, rule.kind)
            if not found and unknown not in seen and _table_unknown(edge, rule):
                seen.add(unknown)  # no stamp: it is a gap to name, not a link that failed
                out.append(
                    {
                        "kind": rule.kind,
                        "source_qname": source,
                        "target_raw": contract.UNKNOWN_NAME,
                        "file_path": INDIRECTION_FILE,
                        "line": line,
                        "confidence_tier": "DYNAMIC",
                    }
                )
            for literal, values in found:
                target = _fill(rule.template, values)
                stamp = (source, target, line, rule.kind)
                site = sites.setdefault((source, line, literal), [])
                if stamp not in site:
                    site.append(stamp)
                if stamp in seen:
                    continue
                seen.add(stamp)
                group.append(stamp)
                if rule.kind != "CALLS" and contract.MEMBER_SEPARATOR in target:
                    continue  # names a member: no row is written, so the stamp counts unresolved
                out.append(
                    {
                        "kind": rule.kind,
                        "source_qname": source,
                        "target_raw": target,
                        "file_path": INDIRECTION_FILE,
                        "line": line,
                        "confidence_tier": _HEURISTIC,
                    }
                )
        if group:
            groups.append(tuple(group))
        unread.append(_rule_census(rule, missed))
    out.sort(
        key=lambda row: (
            str(row["source_qname"]),
            str(row["target_raw"]),
            int(row["line"]) if type(row["line"]) is int else 0,
            str(row["kind"]),
        )
    )
    return out, tuple(groups), tuple(tuple(sites[site]) for site in sorted(sites)), tuple(unread)


def _template_ref_edges(
    config: Config, store: GraphStore, rules: tuple[TemplateRef, ...]
) -> tuple[list[dict[str, object]], tuple[tuple[Stamp, ...], ...], tuple[tuple[Stamp, ...], ...]]:
    """Edges from each match of a rule's ``pattern`` in the indexed files its globs name (406).

    The edge is sourced at the File, at the match's line. Every match is a site for the census;
    one whose groups or file context fill no template carries no stamp, so it counts unresolved.
    """
    if not rules:
        return [], (), ()
    paths = sorted(store.file_paths())
    texts: dict[str, tuple[str, list[int]] | None] = {}
    out: list[dict[str, object]] = []
    groups: list[tuple[Stamp, ...]] = []
    sites: dict[tuple[str, int, str], list[Stamp]] = {}
    seen: set[Stamp] = set()
    for rule in rules:
        group: list[Stamp] = []
        for rel in paths:
            if not any(fnmatch.fnmatchcase(rel, glob) for glob in rule.files):
                continue
            if rel not in texts:
                texts[rel] = _file_text(config.root, rel, config.max_file_bytes)
            read = texts[rel]
            if read is None:
                continue
            text, newlines = read
            context = _file_context(rule.context, text)
            for match in rule.pattern.finditer(text):
                line = bisect.bisect_right(newlines, match.start()) + 1
                site = sites.setdefault((rel, line, match.group(0)), [])
                named = match.groupdict()
                if context is None or any(not value for value in named.values()):
                    continue
                target = _fill(rule.template, {**context, **named, "path": rel})
                stamp = (rel, target, line, rule.kind)
                if stamp not in site:
                    site.append(stamp)
                if stamp in seen:
                    continue
                seen.add(stamp)
                group.append(stamp)
                out.append(
                    {
                        "kind": rule.kind,
                        "source_qname": rel,
                        "target_raw": target,
                        "file_path": INDIRECTION_FILE,
                        "line": line,
                        "confidence_tier": _HEURISTIC,
                    }
                )
        if group:
            groups.append(tuple(group))
    out.sort(
        key=lambda row: (
            str(row["source_qname"]),
            str(row["target_raw"]),
            int(str(row["line"])),
            str(row["kind"]),
        )
    )
    return out, tuple(groups), tuple(tuple(sites[site]) for site in sorted(sites))


def _file_context(pattern: re.Pattern[str] | None, text: str) -> dict[str, str] | None:
    """The one value set ``pattern``'s named groups take in ``text``; ``None`` for zero or two."""
    if pattern is None:
        return {}
    found = {
        tuple(sorted((name, str(value)) for name, value in match.groupdict().items()))
        for match in pattern.finditer(text)
        if all(match.groupdict().values())
    }
    return dict(found.pop()) if len(found) == 1 else None


def _file_text(root: Path, rel: str, max_file_bytes: int) -> tuple[str, list[int]] | None:
    """A file's text and its newline offsets, so a match's line is a bisect, not a count."""
    full = root / rel
    try:
        if full.stat().st_size > max_file_bytes:
            return None
        text = read_text(root, full, errors="replace")
    except OSError:
        return None
    return text, [index for index, char in enumerate(text) if char == "\n"]


def _rule_census(rule: KeyedCall, missed: int) -> dict[str, object]:
    """One rule's ``keys_unread`` row, named the way the rule file names it (398)."""
    row: dict[str, object] = {"setter": rule.setter, "kind": rule.kind}
    if rule.key_arg:
        row["key_arg"] = rule.key_arg
    if rule.key_kw is not None:
        row["key_kw"] = rule.key_kw
    row["keys_unread"] = missed
    return row


def _key_unread(
    config: Config,
    edge: dict[str, object],
    rule: KeyedCall,
    rel: str,
    line: int,
    line_cache: dict[tuple[str, int], str | None],
) -> bool:
    """A string literal sat where the rule's key is, yet no key was read from it (398).

    A key read but refused by ``key_pattern`` is no route and is not counted (361). A list
    argument the line read cannot split, or that holds no one-string entry, counts too (406).
    """
    if rule.key_from == "list":
        argument = _array_argument(config, edge, rule.key_arg, rel, line, line_cache)
        typed = _parse_args(edge.get("args")) or []
        is_array = 1 <= rule.key_arg <= len(typed) and typed[rule.key_arg - 1] == "array"
        return is_array and not _list_strings(argument)
    if rule.key_from != "string":
        return False
    passed = _parse_mapping(edge.get(contract.KWARGS_FIELD))
    if rule.key_kw is not None and passed is not None and rule.key_kw in passed:
        literal = passed[rule.key_kw] == "string"
    else:
        literal = bool(rule.key_arg) and _arg_is_string(edge.get("args"), rule.key_arg)
    args = edge.get("args")
    return literal and not _keys_for_rule(
        config, edge, args, rule.key_arg, "string", rel, line, line_cache, key_kw=rule.key_kw
    )


def _table_unknown(edge: dict[str, object], rule: KeyedCall) -> bool:
    """The call reads or writes a table named by a value the adapter could not know (525)."""
    if rule.key_from != "string" or rule.kind not in _TABLE_RULE_KINDS:
        return False
    passed = _parse_mapping(edge.get(contract.KWARGS_FIELD)) or {}
    if rule.key_kw is not None and rule.key_kw in passed:
        held = (_parse_mapping(edge.get(contract.KWARG_STRINGS_FIELD)) or {}).get(rule.key_kw)
        return passed[rule.key_kw] in (None, "string") and not held
    given = _parse_list(edge.get("args")) or []
    if not 1 <= rule.key_arg <= len(given) or given[rule.key_arg - 1] not in (None, "string"):
        return False
    held_by = _parse_list(edge.get(contract.ARG_STRINGS_FIELD)) or []
    return not (rule.key_arg <= len(held_by) and held_by[rule.key_arg - 1])


def _keyed_values(
    config: Config,
    edge: dict[str, object],
    rule: KeyedCall,
    rel: str,
    line: int,
    line_cache: dict[tuple[str, int], str | None],
) -> list[tuple[str, dict[str, str]]]:
    """``(literal, placeholder values)`` this rule reads at one call site — none is invented (361).

    A string key is the whole literal, or what ``key_pattern`` finds in it (named groups, else
    group 1 as ``key``); an ``object`` key is the literal's string fields the template names.
    """
    args = edge.get("args")
    if rule.key_from == "list":
        argument = _array_argument(config, edge, rule.key_arg, rel, line, line_cache)
        return [(key, {"key": key}) for key in _list_strings(argument)]
    if rule.key_from == "object":
        parsed = _parse_args(args)
        if parsed is None or not 1 <= rule.key_arg <= len(parsed):
            return []
        if parsed[rule.key_arg - 1] != "array":
            return []
        text = _line_text(config.root, rel, line, line_cache)
        argument = (
            _call_argument(text, edge.get("target_raw"), rule.key_arg) if text is not None else None
        )
        if argument is None:
            return []
        fields = _literal_fields(argument)
        names = set(_TEMPLATE_PLACEHOLDER.findall(rule.template))
        if not names <= fields.keys():
            return []
        return [(argument, {name: fields[name] for name in names})]
    found = []
    for key in _keys_for_rule(
        config, edge, args, rule.key_arg, rule.key_from, rel, line, line_cache, key_kw=rule.key_kw
    ):
        if rule.pattern is None:
            found.append((key, {"key": key}))
            continue
        match = rule.pattern.search(key)
        if match is None:
            continue
        if rule.pattern.groupindex:
            named = match.groupdict()
            if any(not value for value in named.values()):
                continue
            found.append((key, {name: str(value) for name, value in named.items()}))
        else:
            value = match.group(1) if rule.pattern.groups else match.group(0)
            if value:
                found.append((key, {"key": value}))
    return found


def _array_argument(
    config: Config,
    edge: dict[str, object],
    key_arg: int,
    rel: str,
    line: int,
    line_cache: dict[tuple[str, int], str | None],
) -> str | None:
    """The source text of argument ``key_arg`` when the adapter typed it an array (361/406)."""
    parsed = _parse_args(edge.get("args"))
    if parsed is None or not 1 <= key_arg <= len(parsed) or parsed[key_arg - 1] != "array":
        return None
    text = _line_text(config.root, rel, line, line_cache)
    return _call_argument(text, edge.get("target_raw"), key_arg) if text is not None else None


def _list_strings(argument: str | None) -> list[str]:
    """Each top-level entry of a ``[…]`` / ``array(…)`` literal that is exactly one string (406).

    A variable, a concatenation, a keyed entry or a double-quoted ``$`` names nothing.
    """
    text = (argument or "").strip()
    opener = _ARRAY_CALL.match(text)
    if opener is not None and text.endswith(")"):
        body = text[opener.end() : -1]
    elif len(text) >= 2 and text[0] == "[" and text[-1] == "]":
        body = text[1:-1]
    else:
        return []
    keys: list[str] = []
    for entry in _top_level_entries(body):
        literal = entry.strip()
        if _STRING_LIT.fullmatch(literal) is None or (literal[0] == '"' and "$" in literal):
            continue
        value = _nth_string_literal(literal, 1)
        if value and value not in keys:
            keys.append(value)
    return keys


def _fill(template: str, values: dict[str, str]) -> str:
    """``template`` with each ``{name}`` replaced; the loader made every placeholder fillable."""
    return _TEMPLATE_PLACEHOLDER.sub(lambda match: values[match.group(1)], template)


def _literal_fields(argument: str) -> dict[str, str]:
    """The top-level ``name: 'value'`` string fields of one object/array literal argument.

    An entry is read only when it is exactly a name and one string literal, so a nested object,
    a concatenation, a ternary or a ``"…$x…"`` value names nothing — never a guess (R5.2). A
    name given twice names nothing, and a spread (``...x``) may override any field, so it voids all.
    """
    text = argument.strip()
    if len(text) < 2 or (text[0], text[-1]) not in (("{", "}"), ("[", "]")):
        return {}
    fields: dict[str, str] = {}
    seen: set[str] = set()
    for entry in _top_level_entries(text[1:-1]):
        if entry.strip().startswith("..."):
            return {}
        match = _LITERAL_FIELD.fullmatch(entry)
        if match is None:
            continue
        name, literal = match.group(2), match.group(3)
        if name in seen:
            fields.pop(name, None)
            continue
        seen.add(name)
        # A double-quoted `$` may interpolate, so the literal is not its value.
        value = _nth_string_literal(literal, 1)
        if value is not None and not (literal.startswith('"') and "$" in literal):
            fields[name] = value
    return fields


def _top_level_entries(body: str) -> list[str]:
    """``body`` split at commas outside brackets and strings; ``[]`` when a string never closes."""
    entries: list[str] = []
    closers: list[str] = []
    start = index = 0
    while index < len(body):
        char = body[index]
        if char in "'\"":
            quoted = _STRING_LIT.match(body, index)
            if quoted is None:
                return []
            index = quoted.end()
            continue
        if char in _OPENERS:
            closers.append(_OPENERS[char])
        elif closers and char == closers[-1]:
            closers.pop()
        elif not closers and char == ",":
            entries.append(body[start:index])
            start = index + 1
        index += 1
    entries.append(body[start:])
    return entries


def count_unresolved_keyed_calls(store: GraphStore, groups: tuple[tuple[Stamp, ...], ...]) -> int:
    """Rules whose every emitted keyed_calls edge stayed unlinked after resolve (task 222 AC4)."""
    linked = _linked_stamps(store, {stamp for stamps in groups for stamp in stamps})
    return sum(1 for stamps in groups if stamps and not any(s in linked for s in stamps))


def count_unresolved_keyed_sites(store: GraphStore, sites: tuple[tuple[Stamp, ...], ...]) -> int:
    """Call sites whose string key linked under no keyed_calls rule (352).

    A literal naming nothing is counted once, however many rules tried it; one target query each.
    """
    linked = _linked_stamps(store, {stamp for stamps in sites for stamp in stamps})
    return sum(1 for stamps in sites if not any(stamp in linked for stamp in stamps))


def _linked_stamps(store: GraphStore, stamps: set[Stamp]) -> set[Stamp]:
    """The stamps whose own rule row — same source, target, line and kind — the resolver linked."""
    linked: set[Stamp] = set()
    for target_raw, kind in sorted({(stamp[1], stamp[3]) for stamp in stamps}):
        for row in store.edges_by_target_raw(target_raw, kinds=(kind,)):
            if row.get("file_path") == INDIRECTION_FILE and row.get("target_qname"):
                line = int(str(row.get("line")))
                linked.add((str(row.get("source_qname")), target_raw, line, kind))
    return linked & stamps


def _calls_for_setter(store: GraphStore, setter: str) -> list[dict[str, object]]:
    """CALLS matching ``setter`` via exact ``target_raw``, plus ``::setter`` when bare."""
    rows = list(store.calls_by_target_raw(setter))
    if "::" in setter:
        return rows
    seen_ids = {row.get("id") for row in rows if row.get("id") is not None}
    for row in store.calls_ending_with_target_raw(f"::{setter}"):
        edge_id = row.get("id")
        if edge_id is not None and edge_id in seen_ids:
            continue
        if edge_id is not None:
            seen_ids.add(edge_id)
        rows.append(row)
    return rows


def _keys_for_rule(
    config: Config,
    edge: dict[str, object],
    args: object,
    key_arg: int,
    key_from: str,
    rel: str,
    line: int,
    line_cache: dict[tuple[str, int], str | None],
    *,
    key_kw: str | None = None,
) -> list[str]:
    if key_from == "array_keys":
        return _keys_from_arg_keys(edge.get("arg_keys"), args, key_arg)
    if key_from != "string":
        return []
    if key_kw is not None:
        passed = _parse_mapping(edge.get(contract.KWARGS_FIELD))
        if passed is not None and key_kw in passed:
            # Passed by keyword, so the positional slot is another argument (398).
            value = (_parse_mapping(edge.get(contract.KWARG_STRINGS_FIELD)) or {}).get(key_kw)
            return [value] if isinstance(value, str) and value else []
    captured = _parse_list(edge.get(contract.ARG_STRINGS_FIELD))
    if not key_arg or (captured is None and not _arg_is_string(args, key_arg)):
        return []
    if captured is not None:
        # The adapter read the literal, wrapped or not, one call of many on its line; a null is
        # one it could not value (interpolated, too long), never re-read from the line (398).
        held = captured[key_arg - 1] if key_arg <= len(captured) else None
        return [held] if isinstance(held, str) and held else []
    text = _line_text(config.root, rel, line, line_cache)
    argument = _call_argument(text, edge.get("target_raw"), key_arg) if text is not None else None
    if argument is None or _STRING_LIT.fullmatch(argument) is None:
        # Only an argument that is one whole literal names a key; `'a' . $b` names none.
        return []
    key = _nth_string_literal(argument, 1)
    return [key] if key is not None else []


def _call_argument(line: str, target_raw: object, position: int) -> str | None:
    """The source text of argument ``position`` of the one ``<callee>(`` call on ``line``.

    Split at top-level commas, so a literal before the call (a receiver's ``get('db')``) or inside
    an earlier argument is never read as the key. Two calls of one name on a line: ``None`` (352).
    """
    names = _IDENTIFIER.findall(str(target_raw or ""))
    if not names:
        return None
    opens = list(re.finditer(rf"(?<![\w$]){re.escape(names[-1])}\s*\(", line))
    if len(opens) != 1:
        return None
    arguments: list[str] = []
    closers: list[str] = []
    start = index = opens[0].end()
    while index < len(line):
        char = line[index]
        if char in "'\"":
            quoted = _STRING_LIT.match(line, index)
            if quoted is None:
                return None
            index = quoted.end()
            continue
        if char in _OPENERS:
            closers.append(_OPENERS[char])
        elif closers and char == closers[-1]:
            closers.pop()
        elif not closers and char in ",)":
            arguments.append(line[start:index].strip())
            if char == ")":
                return arguments[position - 1] if position <= len(arguments) else None
            start = index + 1
        index += 1
    return None


def _keys_from_arg_keys(arg_keys: object, args: object, key_arg: int) -> list[str]:
    """Keys from ``arg_keys[key_arg-1]`` when that arg is an array (task 063).

    Absent field, null slot, and ``[]`` all yield no keys here — edge emission cannot
    distinguish them. AC4's "not captured" vs "none found" is enforced by schema refusal
    of pre-v5 indexes; adapters advertise capture via the ``args`` R1.6 capability (231).
    """
    parsed_args = _parse_args(args)
    if parsed_args is None or key_arg < 1 or key_arg > len(parsed_args):
        return []
    if parsed_args[key_arg - 1] != "array":
        return []
    slots = _parse_arg_keys(arg_keys)
    if slots is None or key_arg > len(slots):
        return []
    entry = slots[key_arg - 1]
    if not isinstance(entry, list):
        return []
    return [key for key in entry if isinstance(key, str) and key]


def _parse_arg_keys(raw: object) -> list[object] | None:
    if raw is None:
        return None
    if isinstance(raw, list):
        return raw
    if isinstance(raw, str):
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError:
            return None
        return loaded if isinstance(loaded, list) else None
    return None


def _arg_is_string(args: object, key_arg: int) -> bool:
    parsed = _parse_args(args)
    if parsed is None or key_arg < 1 or key_arg > len(parsed):
        return False
    return parsed[key_arg - 1] == "string"


def _parse_mapping(raw: object) -> dict[str, object] | None:
    """A JSON-object edge column (``kwargs``, ``kwarg_strings``), as stored or as emitted."""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return None
    return raw if isinstance(raw, dict) else None


def _parse_list(raw: object) -> list[object] | None:
    """A JSON-list edge column (``arg_strings``), as stored or as emitted."""
    return _parse_args(raw)


def _parse_args(args: object) -> list[object] | None:
    """Store rows keep ``args`` as a JSON text column; adapter dicts use a list."""
    if args is None:
        return None
    if isinstance(args, list):
        return args
    if isinstance(args, str):
        try:
            loaded = json.loads(args)
        except json.JSONDecodeError:
            return None
        return loaded if isinstance(loaded, list) else None
    return None


def _line_text(
    root: Path, rel: str, line: int, cache: dict[tuple[str, int], str | None]
) -> str | None:
    key = (rel, line)
    if key in cache:
        return cache[key]
    path = root / rel
    text: str | None = None
    if path.is_file():
        try:
            with io.StringIO(read_text(root, path, errors="replace")) as handle:
                for number, raw in enumerate(handle, start=1):
                    if number == line:
                        text = raw
                        break
                    if number > line:
                        break
        except OSError:
            text = None
    cache[key] = text
    return text


def _nth_string_literal(line: str, n: int) -> str | None:
    """1-based Nth quoted string on ``line`` (single/double quotes; simple escapes)."""
    if n < 1:
        return None
    found = _STRING_LIT.findall(line)
    if n > len(found):
        return None
    raw = found[n - 1]
    inner = raw[1:-1]
    if raw[0] == "'":
        return inner.replace("\\\\", "\\").replace("\\'", "'")
    return (
        inner.replace("\\\\", "\\")
        .replace('\\"', '"')
        .replace("\\n", "\n")
        .replace("\\t", "\t")
    )


def _load_rules(
    label: str, raw_bytes: bytes
) -> tuple[
    list[tuple[str, str]],
    list[tuple[str, str, int]],
    list[tuple[str, int, str]],
    list[KeyedCall],
    object,
    list[TemplateRef],
    object,
    object,
]:
    try:
        raw = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ConfigError(f"indirection_rules: {label!r} is not valid JSON ({error})") from error
    if not isinstance(raw, dict):
        raise ConfigError(f"indirection_rules: {label!r} root must be a JSON object")

    aliases: list[tuple[str, str]] = []
    for item in _as_list(raw.get("aliases"), label, "aliases"):
        if not isinstance(item, dict):
            raise ConfigError(f"indirection_rules: {label!r} aliases entries must be objects")
        source = _as_qname(item.get("from"), label, "aliases.from")
        target = _as_qname(item.get("to"), label, "aliases.to")
        aliases.append((source, target))

    calls: list[tuple[str, str, int]] = []
    for item in _as_list(raw.get("calls"), label, "calls"):
        if not isinstance(item, dict):
            raise ConfigError(f"indirection_rules: {label!r} calls entries must be objects")
        source = _as_qname(item.get("source"), label, "calls.source")
        target = _as_qname(item.get("target"), label, "calls.target")
        line = item.get("line", 1)
        if type(line) is not int or line < 1:
            raise ConfigError(f"indirection_rules: {label!r} calls.line must be an int >= 1")
        calls.append((source, target, line))

    view_data: list[tuple[str, int, str]] = []
    for item in _as_list(raw.get("view_data"), label, "view_data"):
        if not isinstance(item, dict):
            raise ConfigError(f"indirection_rules: {label!r} view_data entries must be objects")
        setter = _as_qname(item.get("setter"), label, "view_data.setter")
        key_arg = item.get("key_arg")
        if type(key_arg) is not int or key_arg < 1:
            raise ConfigError(f"indirection_rules: {label!r} view_data.key_arg must be an int >= 1")
        key_from = item.get("key_from", "string")
        if key_from not in ("string", "array_keys"):
            raise ConfigError(
                f"indirection_rules: {label!r} view_data.key_from must be "
                f"'string' or 'array_keys'"
            )
        view_data.append((setter, key_arg, key_from))

    keyed_calls: list[KeyedCall] = []
    for item in _as_list(raw.get("keyed_calls"), label, "keyed_calls"):
        if not isinstance(item, dict):
            raise ConfigError(f"indirection_rules: {label!r} keyed_calls entries must be objects")
        keyed_calls.append(_keyed_call(item, label))

    template_refs: list[TemplateRef] = []
    for item in _as_list(raw.get("template_refs"), label, "template_refs"):
        if not isinstance(item, dict):
            raise ConfigError(f"indirection_rules: {label!r} template_refs entries must be objects")
        template_refs.append(_template_ref(item, label))

    return (
        aliases,
        calls,
        view_data,
        keyed_calls,
        raw.get("routes"),
        template_refs,
        raw.get("records"),
        raw.get("definitions"),
    )


def _keyed_call(item: dict[str, Any], label: str) -> KeyedCall:
    """Validate one ``keyed_calls`` entry: every template placeholder must be fillable (R5.3)."""
    where = f"indirection_rules: {label!r} keyed_calls"
    setter = _as_qname(item.get("setter"), label, "keyed_calls.setter")
    key_kw = item.get("key_kw")
    if key_kw is not None and (not isinstance(key_kw, str) or not key_kw.isidentifier()):
        raise ConfigError(f"{where}.key_kw must be an argument name")
    key_arg = item.get("key_arg", 0 if key_kw is not None else None)
    if type(key_arg) is not int or key_arg < (0 if key_kw is not None else 1):
        raise ConfigError(f"{where}.key_arg must be an int >= 1")
    key_from = item.get("key_from", "string")
    if key_from not in ("string", "array_keys", "object", "list"):
        raise ConfigError(f"{where}.key_from must be 'string', 'array_keys', 'object' or 'list'")
    if key_kw is not None and key_from != "string":
        raise ConfigError(f"{where}.key_kw names a string key, so key_from must be 'string'")
    template = item.get("target_template")
    if not isinstance(template, str) or not template.strip():
        raise ConfigError(f"{where}.target_template must be a non-empty string")
    template = template.strip()
    names = _TEMPLATE_PLACEHOLDER.findall(template)
    raw_pattern = item.get("key_pattern")
    pattern = None
    if raw_pattern is not None:
        if key_from != "string" or not isinstance(raw_pattern, str) or not raw_pattern:
            raise ConfigError(f"{where}.key_pattern must be a non-empty regex on a string key")
        try:
            pattern = checked_pattern(raw_pattern, f"{where}.key_pattern")
        except re.error as error:
            raise ConfigError(f"{where}.key_pattern does not compile ({error})") from error
    if key_from == "object":
        wanted = sorted(set(names))
        if not names:
            raise ConfigError(f"{where}.target_template needs placeholder(s) naming object fields")
    elif pattern is not None and pattern.groupindex:
        wanted = sorted(pattern.groupindex)
        if sorted(set(names)) != wanted:
            raise ConfigError(
                f"{where}.target_template placeholders {names!r} must be the key_pattern's "
                f"named groups {wanted!r}"
            )
    elif names != ["key"]:
        raise ConfigError(
            f"{where}.target_template must contain exactly the placeholder '{{key}}' "
            f"(found {names!r})"
        )
    kind = item.get("kind", "CALLS")
    if kind not in _KEYED_KINDS:
        raise ConfigError(f"{where}.kind must be one of {list(_KEYED_KINDS)}")
    if kind != "CALLS" and contract.MEMBER_SEPARATOR in template:
        # A rule names the table, never its columns: the write stays unmeasured (CONVENTION §3).
        raise ConfigError(f"{where}.target_template of a {kind} rule must name a Table, no member")
    return KeyedCall(setter, key_arg, key_from, template, pattern, kind, key_kw)


def _template_ref(item: dict[str, Any], label: str) -> TemplateRef:
    """Validate one ``template_refs`` entry: globs, regexes, a fillable template (406, R5.3)."""
    where = f"indirection_rules: {label!r} template_refs"
    files = item.get("files")
    if not isinstance(files, list) or not files or not all(
        isinstance(glob, str) and glob.strip() for glob in files
    ):
        raise ConfigError(f"{where}.files must be a non-empty list of globs")
    pattern = _rule_regex(item.get("pattern"), f"{where}.pattern")
    if pattern is None:
        raise ConfigError(f"{where}.pattern must be a non-empty regex")
    context = _rule_regex(item.get("context_pattern"), f"{where}.context_pattern")
    groups = set(pattern.groupindex)
    context_groups = set(context.groupindex) if context is not None else set()
    if groups & context_groups or "path" in groups | context_groups:
        raise ConfigError(
            f"{where}: a group name may come from pattern or context_pattern, not both"
        )
    template = item.get("target_template")
    if not isinstance(template, str) or not template.strip():
        raise ConfigError(f"{where}.target_template must be a non-empty string")
    template = template.strip()
    names = set(_TEMPLATE_PLACEHOLDER.findall(template))
    if not names <= groups | context_groups | {"path"}:
        raise ConfigError(
            f"{where}.target_template placeholder(s) {sorted(names)!r} must be named groups "
            "or 'path'"
        )
    kind = item.get("kind", "CALLS")
    if kind not in ("CALLS", "REFERENCES"):
        raise ConfigError(f"{where}.kind must be 'CALLS' or 'REFERENCES'")
    return TemplateRef(tuple(glob.strip() for glob in files), pattern, template, context, kind)


def _rule_regex(raw: object, where: str) -> re.Pattern[str] | None:
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw:
        raise ConfigError(f"{where} must be a non-empty regex")
    try:
        return checked_pattern(raw, where)
    except re.error as error:
        raise ConfigError(f"{where} does not compile ({error})") from error


def _as_list(raw: object, label: str, field: str) -> list[Any]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ConfigError(f"indirection_rules: {label!r} {field} must be a list")
    return raw


def _as_qname(raw: object, label: str, field: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ConfigError(f"indirection_rules: {label!r} {field} must be a non-empty string")
    return raw.strip()
