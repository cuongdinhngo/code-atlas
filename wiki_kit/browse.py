"""``code-atlas-wiki show``, ``retrieve`` and ``render``: the read side of the wiki (474).

Read ``records/tickets.jsonl``, ``fragments/`` and ``pages/`` and print; write nothing, ask no graph
and no git. Every row is checked and a hidden ticket's dropped as it is read, so a bad row
fails the command before anything prints (R6.5). Matching is exact or at a separator, ordering is
fixed: the same subjects give the same bytes (R4.2). Ticket-written text is escaped (SEC-PI-03).
"""

from __future__ import annotations

import html
import re
import shlex
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import quote

from code_atlas.containment import UnsafeRead, read_text
from wiki_kit import code_only, redact
from wiki_kit.anchor import _SEPARATORS
from wiki_kit.config import WikiConfig
from wiki_kit.exclusion import hidden
from wiki_kit.records import RECORDS_FILE, TIERS, record_problems
from wiki_kit.report import extractable
from wiki_kit.shards import SUFFIX, ShardError, natural_key, read_shard
from wiki_kit.ticket import SCHEMA_VERSION, shown_id

__all__ = [
    "BrowseError",
    "before_command",
    "before_lines",
    "fragment_problems",
    "read_fragments",
    "read_records",
    "render",
    "retrieve",
    "show",
    "stale_line",
]

FRAGMENT_FIELDS = frozenset(
    {"schema_version", "id", "ticket", "fact", "quote", "module", "anchors"}
)
_MONTH_FILE = re.compile(r"^[0-9]{4}-[0-9]{2}$")
_FRAGMENT_ID = re.compile(r"^.+/[0-9]+$")
_ABSENT = object()


class BrowseError(ValueError):
    """A shard, row, page or subject cannot be read or is refused; nothing was printed."""


def fragment_problems(row: Mapping[str, Any]) -> list[str]:
    """Every way ``row`` breaks the Fragment table of ``docs/wiki-standard/schemas.md``."""
    out = [f"unknown field {key}" for key in sorted(set(row) - FRAGMENT_FIELDS)]
    out += [f"missing {key}" for key in sorted(FRAGMENT_FIELDS - set(row))]
    if "schema_version" in row and (
        row["schema_version"] != SCHEMA_VERSION or isinstance(row["schema_version"], bool)
    ):
        out.append("schema_version: invalid value")
    for key in ("id", "ticket", "fact", "quote", "module"):
        if key in row and not (isinstance(row[key], str) and row[key]):
            out.append(f"{key}: must be a non-empty string")
    fid, ticket = row.get("id"), row.get("ticket")
    if isinstance(fid, str) and isinstance(ticket, str) and fid:
        if not (_FRAGMENT_ID.match(fid) and fid.rsplit("/", 1)[0] == ticket):
            out.append("id: must be <ticket>/<n>")
    anchors = row.get("anchors", _ABSENT)
    if anchors is not _ABSENT:
        if not isinstance(anchors, list) or not all(isinstance(a, str) and a for a in anchors):
            out.append("anchors: must be a list of non-empty strings")
        elif len(set(anchors)) != len(anchors):
            out.append("anchors: holds a duplicate")
    return out


def _shard(config: WikiConfig, path: Path) -> list[dict[str, Any]]:
    try:
        return read_shard(config.root, path)
    except (ShardError, OSError, UnsafeRead, ValueError) as error:
        raise BrowseError(f"{path.name} cannot be read: {error}") from error


def _checked(rows: list[dict[str, Any]], label: str, check: Any) -> None:
    problems = [f"{label} {shown_id(r)}: {bad}" for r in rows for bad in check(r)]
    if problems:
        raise BrowseError("; ".join(problems[:20]))
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise BrowseError(
            f"duplicate {label} id(s): {sorted({i for i in ids if ids.count(i) > 1})}"
        )


def read_records(config: WikiConfig, keys: frozenset[str]) -> list[dict[str, Any]]:
    """Kept records: checked, not hidden, at or above ``pages.min_tier``."""
    path = config.root / config.knowledge_dir / RECORDS_FILE[0] / RECORDS_FILE[1]
    rows = [row for row in _shard(config, path) if not hidden(row, keys)]
    _checked(rows, "record", record_problems)
    return [row for row in rows if extractable(row["tier"], config.min_tier)]


def read_fragments(config: WikiConfig, keys: frozenset[str]) -> list[dict[str, Any]]:
    """Every checked fragment of a ticket that is not hidden; the caller keeps the recorded ones."""
    directory = config.root / config.knowledge_dir / "fragments"
    shards = sorted(p for p in directory.glob(f"*{SUFFIX}") if _MONTH_FILE.match(p.stem))
    rows = [row for path in shards for row in _shard(config, path) if not hidden(row, keys)]
    _checked(rows, "fragment", fragment_problems)
    return rows


def _extends(value: str, subject: str) -> bool:
    """``value`` is ``subject``, or continues it at a separator: ``a.b`` extends ``a``."""
    return value == subject or any(value.startswith(subject + sep) for sep in _SEPARATORS)


def retrieve(config: WikiConfig, keys: frozenset[str], subjects: Sequence[str]) -> dict[str, Any]:
    """The records and fragments ``subjects`` touch, in a fixed order, as one JSON-ready dict."""
    kept = {row["id"]: row for row in read_records(config, keys)}
    fragments = [f for f in read_fragments(config, keys) if f["ticket"] in kept]
    found = {
        row["id"]
        for row in kept.values()
        for s in subjects
        if row["id"] == s or any(_extends(t, s) for t in row["targets"])
    }
    hits = [
        f
        for f in fragments
        if any(
            f["ticket"] == s
            or f["module"] == s
            or any(_extends(a, s) for a in f.get("anchors", ()))
            for s in subjects
        )
    ]
    found |= {f["ticket"] for f in hits}
    chosen = sorted(
        (kept[i] for i in found), key=lambda r: (TIERS.index(r["tier"]), natural_key(r["id"]))
    )
    return {
        "subjects": list(subjects),
        "records": chosen,
        "fragments": sorted(hits, key=lambda f: natural_key(f["id"])),
    }


# --------------------------------------------------------------------------- render


def _text(value: str) -> str:
    """One line with ``& < >`` and Markdown's link and code marks escaped, so it opens nothing."""
    one = html.escape(" ".join(value.split()), quote=False)
    return one.replace("[", "&#91;").replace("]", "&#93;").replace("`", "&#96;")


def _cite(record: Mapping[str, Any]) -> str:
    """A ticket citation with its tier letter; tier C is named, not linked."""
    name, tier = _text(record["id"]), record["tier"]
    url = record["url"]
    if tier == "C" or not url.startswith(("https://", "http://")):
        return f"{name}, tier {tier}, named, not linked" if tier == "C" else f"{name}, tier {tier}"
    return f"[{name}]({quote(url, safe=':/?#@!$&*+,;=%~-._')}), tier {tier}"


def _command(subjects: Sequence[str], verb: str = "retrieve") -> str:
    return _text(f"code-atlas-wiki {verb} " + " ".join(shlex.quote(s) for s in subjects))


def before_command(subjects: Sequence[str]) -> str:
    """The command that produced section 2's graph lines, as render prints it."""
    return _command(subjects, "before-change")


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" + ("" if count == 1 else "s")


def _unlisted(result: Mapping[str, Any]) -> list[str]:
    names = ", ".join(f"`{_text(s)}`" for s in result["unresolved"])
    return [f"- not in the graph, so nothing is listed for it: {names}"] if names else []


_NO_STALE_CHECK = "- no stale check yet: run `code-atlas-wiki stale`."
_STALE_PAGE = "- stale ("
_NO_STALE_PAGE = "- no stale page on this code."


def stale_line(line: str) -> bool:
    """Whether ``line`` is one of the stale-flag lines ``_graph_lines`` prints (lint skips them)."""
    return line in (_NO_STALE_CHECK, _NO_STALE_PAGE) or line.startswith(_STALE_PAGE)


def _graph_lines(result: Mapping[str, Any]) -> list[str]:
    callers, modules, depth = result["callers"], result["modules"], result["depth"]
    out = []
    if len(result["unresolved"]) < len(result["subjects"]):
        if callers:
            where = (
                f" in {_plural(len(modules), 'module')}: "
                + ", ".join(f"`{_text(m)}`" for m in modules)
                if modules
                else ""
            )
            out.append(f"- {_plural(len(callers), 'caller')}{where} (`impact`, depth {depth}).")
            for c in callers:
                site = _text(f"{c['file']}:{c['line']}")
                out.append(f"  - `{_text(c['qname'])}` — `{site}`, depth {c['depth']}")
        else:
            out.append(f"- no caller in the graph (`impact`, depth {depth}).")
    stale = result["stale"]
    if not stale["known"]:
        out.append(_NO_STALE_CHECK)
    for page in stale["pages"]:
        out.append(f"{_STALE_PAGE}{_text(page['level'])}): page `{_text(page['page'])}`.")
    if stale["known"] and not stale["pages"]:
        out.append(_NO_STALE_PAGE)
    if result["staleness"] != "current":
        out.append(
            f"- the index is {_text(str(result['staleness']))} at revision "
            f"`{_text(str(result['revision'])[:12])}`: the graph lines may be out of date."
        )
    if result["truncated"]:
        out.append("- the radius was truncated: the callers listed are not all of them.")
    return out


def before_lines(result: Mapping[str, Any]) -> list[str]:
    """Section 2 of an answer from ``before-change``'s result: tickets, then the graph lines."""
    out = [
        f"- {_cite(t)} — {_text(t['title'])} "
        f"({'on this code' if t['distance'] == 0 else _plural(t['distance'], 'hop') + ' away'})"
        for t in result["tickets"]
    ]
    out += [] if result["tickets"] else ["no ticket recorded"]
    return [*out, *_unlisted(result), *_graph_lines(result)]


def _merged(got: Mapping[str, Any], before: Mapping[str, Any]) -> dict[str, Any]:
    """``before`` with the subject's own records joined to its radius's, nearest then tier first."""
    near = {t["id"]: t for t in before["tickets"]}
    for r in got["records"]:
        near[r["id"]] = {**r, "distance": 0}
    tickets = sorted(near.values(), key=lambda t: (TIERS.index(t["tier"]), natural_key(t["id"])))
    return {**before, "tickets": tickets}


def render(
    config: WikiConfig,
    keys: frozenset[str],
    subjects: Sequence[str],
    before: Mapping[str, Any] | None = None,
) -> str:
    """Markdown for ``subjects`` in D4's order: explanation, before-change, collapsed evidence.

    ``before`` is ``before-change``'s result; without it section 2 holds the records alone.
    """
    if any(not s.isprintable() or "`" in s for s in subjects):
        raise BrowseError("a subject is one printable line with no backtick")
    got = retrieve(config, keys, subjects)
    cites = {r["id"]: _cite(r) for r in got["records"]}
    out = ["**Explanation.**", ""]
    out += [f"- {_text(f['fact'])} ({cites[f['ticket']]})" for f in got["fragments"]]
    out += [] if got["fragments"] else ["no fact extracted"]
    out += ["", "**Before you change it.**", ""]
    if before is None:
        out += [f"- {cites[r['id']]} — {_text(r['title'])}" for r in got["records"]]
        out += [] if got["records"] else ["no ticket recorded"]
        out += ["- callers, modules and stale flags were not listed: no graph answer."]
    else:
        out += before_lines(_merged(got, before))
    out += ["", "<details><summary>Evidence</summary>", ""]
    out += [
        f'- "{_text(f["quote"])}" — {_text(f["ticket"])}, fragment {_text(f["id"])}'
        for f in got["fragments"]
    ]
    out += [] if got["fragments"] else ["no quote recorded"]
    out += ["", f"- `{_command(subjects)}`"]
    out += [] if before is None else [f"- `{before_command(subjects)}`"]
    out += ["", "</details>"]
    return "\n".join(out)


# --------------------------------------------------------------------------- show


def show(config: WikiConfig, keys: frozenset[str], module: str) -> str:
    """The page for ``module`` as stored; refused when it names a hidden ticket."""
    pages = config.root / config.knowledge_dir / "pages"
    found = {p.stem: p for p in sorted(pages.glob("*.md")) if p.is_file()} if pages.is_dir() else {}
    if module not in found:
        raise BrowseError(f"no page for module {module!r} among {len(found)} page(s)")
    try:
        text = read_text(config.root, found[module])
    except (UnsafeRead, OSError, UnicodeDecodeError) as error:
        raise BrowseError(f"the page for module {module!r} cannot be read: {error}") from error
    pattern = re.compile(config.key_pattern)
    if config.code_only and code_only.links_a_ticket(text, pattern):
        raise BrowseError(
            f"redaction.mode is code-only and the page for module {module!r} was written from "
            "ticket text: delete it"
        )
    rules = redact.load(config)
    if rules and redact.sensitive_lines(rules, text):
        raise BrowseError(
            f"the page for module {module!r} holds a sensitive value: `code-atlas-wiki lint` names "
            "the lines"
        )
    for match in pattern.finditer(text):
        key = (match.group(1) if pattern.groups else None) or match.group(0)
        if key and hidden({"id": key}, keys):
            raise BrowseError(f"the page for module {module!r} names a hidden ticket")
    return text
