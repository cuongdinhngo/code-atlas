"""``code-atlas-wiki anchor``: tie each ticket to commits, files, symbols and tables; tier it (470).

Every field comes from git or the graph, never from a model: commits from the history behind the
graph's revision, files and symbols from the outline of what those commits changed (a symbol only
while a line of it is still blamed to a linked commit), names from the ticket text. The tier is
the first rule of ``docs/wiki-standard/tiers.md`` that holds. Any failure raises ``AnchorError``
before a shard is touched; a rerun on unchanged input writes the same bytes (R4.2).
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping
from fractions import Fraction
from pathlib import Path
from typing import Any, NamedTuple

from code_atlas import gitutil
from wiki_kit import graph
from wiki_kit.config import WikiConfig, schema
from wiki_kit.exclusion import hidden
from wiki_kit.graph import AnchorError
from wiki_kit.shards import SUFFIX, ShardError, month_of, read_shard, replace_months
from wiki_kit.ticket import SCHEMA_VERSION, shown_id, ticket_problems

__all__ = [
    "FIELDS",
    "TIERS",
    "AnchorError",
    "anchor",
    "anchor_problems",
    "names_in",
    "read_anchors",
    "read_tickets",
    "require_index",
]

LIST_FIELDS = ("commits", "prs", "files", "symbols", "tables", "named", "unresolved")
FIELDS = frozenset({"schema_version", "id", "tier", "revision", *LIST_FIELDS})
TIERS: tuple[str, ...] = tuple(schema()["$defs"]["tier"]["enum"])
# A search for a token that matches this many pages is too common to name one thing.
MAX_SEARCH_PAGES = 10
# The link a code-only harvest leaves on a pull request for each kept ticket its text named (513).
MENTIONS = "mentions"
_SEPARATORS = ("\\", "::", ".", "/")
_MONTH_FILE = re.compile(r"^[0-9]{4}-[0-9]{2}$")


class Symbol(NamedTuple):
    qname: str
    kind: str
    start: int
    end: int


# --------------------------------------------------------------------------- the row's shape


def anchor_problems(row: Mapping[str, Any]) -> list[str]:
    """Every way ``row`` breaks the Anchor table of ``docs/wiki-standard/schemas.md``."""
    out = [f"unknown field {key}" for key in sorted(set(row) - FIELDS)]
    out += [f"missing {key}" for key in sorted(FIELDS - set(row))]
    checks: dict[str, Callable[[Any], bool]] = {
        "schema_version": lambda v: v == SCHEMA_VERSION and not isinstance(v, bool),
        "id": lambda v: isinstance(v, str) and v != "",
        "tier": lambda v: v in TIERS,
        "revision": gitutil.is_object_id,
    }
    for key, ok in checks.items():
        if key in row and not ok(row[key]):
            out.append(f"{key}: invalid value")
    for key in LIST_FIELDS:
        value = row.get(key)
        if key not in row:
            continue
        if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
            out.append(f"{key}: must be a list of non-empty strings")
        elif value != sorted(set(value)):
            out.append(f"{key}: not sorted, or holds a duplicate")
        elif key == "commits" and not all(gitutil.is_object_id(v) for v in value):
            out.append("commits: every entry is a full commit id")
    return out


# --------------------------------------------------------------------------- reading the inputs


def _month_shards(config: WikiConfig, kind: str) -> list[Path]:
    directory = config.root / config.knowledge_dir / kind
    return sorted(p for p in directory.glob(f"*{SUFFIX}") if _MONTH_FILE.match(p.stem))


def anchor_shards(config: WikiConfig) -> list[Path]:
    """The month shards this module writes, for a harvest to cut to its scope (512)."""
    return _month_shards(config, "anchors")


def _read_months(config: WikiConfig, kind: str, keys: frozenset[str]) -> list[dict[str, Any]]:
    """Every row of the ``kind`` month shards, a hidden ticket's dropped as it is read (471)."""
    shards = _month_shards(config, kind)
    rows: list[dict[str, Any]] = []
    try:
        for path in shards:
            rows += read_shard(config.root, path)
    except (ShardError, OSError, ValueError) as error:
        raise AnchorError(f"a shard under {kind}/ cannot be read: {error}") from error
    return [row for row in rows if not hidden(row, keys)]


def read_tickets(config: WikiConfig, keys: frozenset[str]) -> list[dict[str, Any]]:
    """The kept tickets under ``tickets/``, each checked against the Ticket schema."""
    directory = config.root / config.knowledge_dir / "tickets"
    tickets = _read_months(config, "tickets", keys)
    if not tickets:
        raise AnchorError(f"no tickets under {directory}: run `code-atlas-wiki harvest` first")
    problems = [f"ticket {shown_id(t)}: {bad}" for t in tickets for bad in ticket_problems(t)]
    twice = sorted(i for i, n in Counter(t["id"] for t in tickets).items() if n > 1)
    if twice:
        problems.append(f"duplicate ticket id(s): {twice}")
    if config.code_only and not all("named" in t for t in tickets):
        problems.append("a ticket was stored with its text: run `code-atlas-wiki harvest` first")
    if problems:
        raise AnchorError("; ".join(problems[:20]))
    return tickets


def read_anchors(config: WikiConfig, keys: frozenset[str]) -> list[dict[str, Any]]:
    """The kept anchor lines under ``anchors/``, each checked against the Anchor table."""
    rows = _read_months(config, "anchors", keys)
    problems = [f"anchor {shown_id(r)}: {bad}" for r in rows for bad in anchor_problems(r)]
    twice = sorted(i for i, n in Counter(r["id"] for r in rows).items() if n > 1)
    if twice:
        problems.append(f"duplicate anchor id(s): {twice}")
    if problems:
        raise AnchorError("; ".join(problems[:20]))
    return rows


def _revision(status: Mapping[str, Any]) -> tuple[str, int]:
    """The commit the graph was built at, and its page size; refused unless the graph is current."""
    if status.get("indexed") is not True:
        raise AnchorError("no index: build one with code-atlas-build")
    if status.get("staleness") != "current":
        raise AnchorError(f"the index is {status.get('staleness')!r}, not current: rebuild it")
    revision = status.get("last_commit")
    limit = status.get("page_limit")
    size = limit.get("value") if isinstance(limit, dict) else None
    if not gitutil.is_object_id(revision) or not isinstance(size, int) or size < 1:
        raise AnchorError("the index status names no revision or page size")
    return str(revision), size


# --------------------------------------------------------------------------- linking (H2)


def _keys(pattern: re.Pattern[str], text: str) -> set[str]:
    """Ticket keys ``pattern`` finds in ``text``: group 1 when it holds, else the whole match."""
    found = set()
    for match in pattern.finditer(text):
        key = (match.group(1) if pattern.groups else None) or match.group(0)
        if key:
            found.add(key)
    return found


def _link(
    config: WikiConfig, tickets: list[dict[str, Any]], history: Iterable[gitutil.CommitRecord]
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Per ticket id: its commits and its PR urls."""
    pattern = re.compile(config.key_pattern)
    commits = list(history)
    known = {c.sha for c in commits}
    direct: dict[str, set[str]] = defaultdict(set)
    for commit in commits:
        for key in _keys(pattern, commit.message):
            direct[key].add(commit.sha)
    for ticket in tickets:
        for link in ticket.get("links", []):
            if link["rel"] == "commit" and link["target"] in known:
                direct[ticket["id"]].add(link["target"])
    linked = {t["id"]: set(direct[t["id"]]) for t in tickets}
    prs: dict[str, set[str]] = {t["id"]: set() for t in tickets}
    for pull in tickets:
        if pull["type"] != "pull_request" or pull["state"] != "merged":
            continue
        said = _keys(pattern, f"{pull['title']}\n{pull['body']}")
        said |= {link["target"] for link in pull.get("links", []) if link["rel"] == MENTIONS}
        for key in said & set(linked):
            if key != pull["id"]:
                prs[key].add(pull["url"])
                linked[key] |= direct[pull["id"]]
    return linked, prs


# --------------------------------------------------------------------------- ticket text (H8)

_URL = re.compile(r"https?://\S+")
_TICK = re.compile(r"`([^`\n]{1,200})`")
_PATH = re.compile(r"(?<![\w./\\$-])(?:[\w.-]+/)+[\w.-]*\w\.[A-Za-z]\w*(?![\w/])")
_QUALIFIED = re.compile(r"(?<![\w$])\\?[A-Za-z_]\w*(?:(?:::|\\|->)[A-Za-z_]\w*)+")
_SNAKE = re.compile(r"(?<![\w$])[a-z][a-z0-9]*(?:_[a-z0-9]+)+(?!\w)")
_CAMEL = re.compile(r"(?<![\w$\\:>-])[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)+(?!\w)")
_NAME = re.compile(r"\\?[A-Za-z_]\w*(?:(?:::|\\|->|\.)[A-Za-z_]\w*)*")
PATH, NAME, CAMEL, KEPT = "path", "name", "camel", "kept"
MAX_TOKEN = 200


def _usable_path(token: str) -> bool:
    return len(token) <= MAX_TOKEN and not {"", ".", ".."} & set(token.split("/"))


def tokens(ticket: Mapping[str, Any]) -> dict[str, str]:
    """What in the ticket's text looks like code: ``{token: path | name | camel | kept}``.

    A ``camel`` word is only a prose word until the graph holds it, so it never turns unresolved;
    nor does a ``kept`` one, a name a code-only harvest resolved before it dropped the text (513).
    """
    if "named" in ticket:
        return dict.fromkeys(ticket["named"], KEPT)
    text = "\n".join(
        [ticket["title"], ticket["body"], *(c["body"] for c in ticket.get("comments", []))]
    )
    text = _URL.sub(" ", text)
    found: dict[str, str] = {}
    for span in _TICK.findall(text):
        span = re.sub(r"\(.*\)$", "", span.strip())
        if _PATH.fullmatch(span) and _usable_path(span):
            found[span] = PATH
        elif _NAME.fullmatch(span) and len(span) <= MAX_TOKEN:
            found.setdefault(span, NAME)
    text = text.replace("`", " ")
    for kind, pattern in ((PATH, _PATH), (NAME, _QUALIFIED), (NAME, _SNAKE), (CAMEL, _CAMEL)):
        for match in pattern.finditer(text):
            token = match.group(0)
            if len(token) <= MAX_TOKEN and (kind != PATH or _usable_path(token)):
                found.setdefault(token, kind)
        text = pattern.sub(" ", text)
    return found


# --------------------------------------------------------------------------- the graph


def _rows(answer: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = answer.get("results")
    if (
        "error" in answer
        or not isinstance(rows, list)
        or not all(isinstance(r, dict) for r in rows)
    ):
        raise AnchorError("the graph answered with something unexpected")
    return rows


def _drain(
    root: Path,
    tool: str,
    asked: Mapping[str, dict[str, Any]],
    page: int,
    take: Callable[[str, Mapping[str, Any], list[dict[str, Any]]], bool],
    max_pages: int | None = None,
) -> set[str]:
    """Ask ``tool`` per subject, paging while ``truncated``; the subjects that hit ``max_pages``.

    ``take`` reads one answer and says whether the subject wants its next page.
    """
    offsets = dict.fromkeys(sorted(asked), 0)
    capped: set[str] = set()
    for fetched in range(1, (max_pages or 10**9) + 1):
        subjects = list(offsets)
        answers = graph.ask(
            root,
            [(tool, {**asked[s], "limit": page, "offset": offsets[s]}) for s in subjects],
            private=True,
        )
        more: dict[str, int] = {}
        for subject, answer in zip(subjects, answers, strict=True):
            rows = _rows(answer)
            if take(subject, answer, rows) and answer.get("truncated") is True:
                if not rows:
                    raise AnchorError(f"{tool} paged without progress")
                more[subject] = offsets[subject] + len(rows)
        offsets = more
        if not offsets:
            return capped
        if fetched == max_pages:
            return capped | set(offsets)
    return capped


def _outlines(root: Path, paths: Iterable[str], page: int) -> dict[str, list[Symbol] | None]:
    """Each path's symbols, or None when the graph does not index it."""
    found: dict[str, list[Symbol] | None] = {}

    def take(path: str, answer: Mapping[str, Any], rows: list[dict[str, Any]]) -> bool:
        if answer.get("found") is not True:
            found[path] = None
            return False
        if answer.get("reason") != "ok":
            raise AnchorError(f"file_outline cannot answer for a path: {answer.get('reason')}")
        symbols = found.setdefault(path, [])
        assert symbols is not None
        for row in rows:
            start, end = row.get("line_start"), row.get("line_end")
            if not isinstance(row.get("qname"), str) or not isinstance(row.get("kind"), str):
                raise AnchorError("file_outline row without a qname or kind")
            if not isinstance(start, int) or not isinstance(end if end is not None else 0, int):
                raise AnchorError("file_outline row without lines")
            symbols.append(Symbol(row["qname"], row["kind"], start, start if end is None else end))
        return True

    _drain(root, "file_outline", {p: {"path": p} for p in sorted(set(paths))}, page, take)
    return found


def _matches(token: str, qname: str) -> bool:
    return qname == token or any(qname.endswith(sep + token) for sep in _SEPARATORS)


def _lookups(root: Path, names: Iterable[str], page: int) -> dict[str, tuple[Symbol, ...] | None]:
    """The distinct symbols each token names; None when it matches too many pages to name one."""
    hits: dict[str, dict[str, Symbol]] = {n: {} for n in set(names)}

    def take(token: str, answer: Mapping[str, Any], rows: list[dict[str, Any]]) -> bool:
        for row in rows:
            qname, kind = row.get("qname"), row.get("kind")
            if not isinstance(qname, str) or not isinstance(kind, str):
                raise AnchorError("search_symbol row without a qname or kind")
            if _matches(token, qname):
                hits[token][qname] = Symbol(qname, kind, 0, 0)
        return len(hits[token]) < 2

    capped = _drain(
        root, "search_symbol", {n: {"query": n} for n in sorted(hits)}, page, take, MAX_SEARCH_PAGES
    )
    return {n: None if n in capped else tuple(h[q] for q in sorted(h)) for n, h in hits.items()}


class _Graph(NamedTuple):
    """What the graph said about every path and name asked for."""

    outlines: dict[str, list[Symbol] | None]
    lookups: dict[str, tuple[Symbol, ...] | None]


def _look_up(
    root: Path, texts: Iterable[Mapping[str, str]], changed: Iterable[str], page: int
) -> _Graph:
    asked = {(token, kind) for found in texts for token, kind in found.items()}
    paths = {t for t, kind in asked if kind == PATH or (kind == KEPT and _PATH.fullmatch(t))}
    names = {t for t, kind in asked if kind != PATH}
    return _Graph(_outlines(root, {*changed, *paths}, page), _lookups(root, names, page))


def _names(found: Mapping[str, str], known: _Graph) -> tuple[set[str], set[str], set[str]]:
    """The names in one ticket's text: resolved, resolving to nothing, and the resolved tables."""
    named: set[str] = set()
    unresolved: set[str] = set()
    tables: set[str] = set()
    for token, kind in found.items():
        if known.outlines.get(token) is not None and kind in (PATH, KEPT):
            named.add(token)
            continue
        if kind == PATH:
            unresolved.add(token)
            continue
        hit = known.lookups[token]
        if hit is not None and len(hit) == 1:
            named.add(hit[0].qname)
            if hit[0].kind == "Table":
                tables.add(hit[0].qname)
        elif hit is not None and not hit and kind == NAME:
            unresolved.add(token)
    return named, unresolved, tables


def require_index(config: WikiConfig) -> tuple[str, int]:
    """The commit the index was built at and its page size; refused unless the index is current."""
    return _revision(graph.ask(config.root, [("get_index_status", {})])[0])


def names_in(config: WikiConfig, tickets: Iterable[Mapping[str, Any]]) -> dict[str, set[str]]:
    """Per ticket id, the names in its text that the graph resolves, as the graph spells them."""
    _, page = require_index(config)
    texts = {t["id"]: tokens(t) for t in tickets}
    known = _look_up(config.root, texts.values(), (), page)
    return {key: _names(found, known)[0] for key, found in texts.items()}


# --------------------------------------------------------------------------- the anchor line


def _innermost(symbols: list[Symbol], line: int) -> Symbol | None:
    around = [s for s in symbols if s.kind != "File" and s.start <= line <= s.end]
    return min(around, key=lambda s: (s.end - s.start, s.start, s.qname), default=None)


def _tier(
    commits: bool, share: Fraction, floor: Fraction, code: bool, resolving: bool, named: bool
) -> str:
    """The first rule of tiers.md that holds."""
    if commits and share >= floor and code:
        return "A"
    if commits and resolving:
        return "B"
    return "C" if named else "D"


def anchor(config: WikiConfig, keys: frozenset[str]) -> dict[str, int]:
    """Write ``anchors/`` for every kept ticket under ``tickets/``; return the count per tier.

    A ticket ``keys`` hides is dropped before linking, so its PR links no other ticket either.
    """
    root = config.root
    tickets = read_tickets(config, keys)
    revision, page = require_index(config)
    history = gitutil.commit_log(root, revision)
    if history is None:
        raise AnchorError(f"git cannot read the history behind {revision[:12]}")
    paths_of = {c.sha: c.paths for c in history}
    linked, prs = _link(config, tickets, history)
    texts = {t["id"]: tokens(t) for t in tickets}
    changed = {p for t in tickets for sha in linked[t["id"]] for p in paths_of[sha]}
    known = _look_up(root, texts.values(), changed, page)
    outlines = known.outlines
    indexed = {p for p in changed if outlines[p] is not None}
    blame: dict[str, dict[int, str]] = {}
    for path in sorted(indexed):
        lines = gitutil.blame_commits(root, revision, path)
        if lines is None:
            raise AnchorError(f"git cannot blame {path!r} at {revision[:12]}")
        blame[path] = lines
    present: dict[str, bool] = {}
    floor = Fraction(str(config.a_resolved_share))
    months: dict[str, list[dict[str, Any]]] = defaultdict(list)
    counts = Counter(dict.fromkeys(TIERS, 0))
    for ticket in tickets:
        commits = linked[ticket["id"]]
        touched = {p for sha in commits for p in paths_of[sha]}
        files = sorted(p for p in touched if p in indexed)
        symbols: dict[str, Symbol] = {}
        for path in files:
            outline = outlines[path] or []
            for number, sha in blame[path].items():
                inner = _innermost(outline, number) if sha in commits else None
                if inner is not None:
                    symbols[inner.qname] = inner
        for path in touched - indexed:
            if path not in present:
                present[path] = gitutil.blob_at(root, revision, path) is not None
        gone = [p for p in touched - indexed if not present[p]]
        code = sorted(q for q, s in symbols.items() if s.kind != "Table")
        derived = sorted(q for q, s in symbols.items() if s.kind == "Table")
        named, unresolved, spoken = _names(texts[ticket["id"]], known)
        resolved = len(files) + len(code) + len(derived)
        total = resolved + len(gone)
        tier = _tier(
            bool(commits),
            Fraction(resolved, total) if total else Fraction(0),
            floor,
            bool(code or derived),
            bool(resolved),
            bool(named),
        )
        row = {
            "schema_version": SCHEMA_VERSION,
            "id": ticket["id"],
            "commits": sorted(commits),
            "prs": sorted(prs[ticket["id"]]),
            "files": files,
            "symbols": code,
            "tables": sorted({*derived, *spoken}),
            "named": sorted(named),
            "unresolved": sorted(unresolved),
            "tier": tier,
            "revision": revision,
        }
        if problems := anchor_problems(row):
            raise AnchorError(f"anchor {ticket['id']!r}: {'; '.join(problems)}")
        months[month_of(ticket["created"])].append(row)
        counts[tier] += 1
    replace_months(root, root / config.knowledge_dir / "anchors", months)
    return dict(counts)
