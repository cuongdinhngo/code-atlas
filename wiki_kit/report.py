"""``code-atlas-wiki fit`` and ``weekly``: quote and report from the shards, writing nothing (476).

Both read ``tickets/`` and ``anchors/`` only, every row checked and a hidden ticket dropped as it is
read; ``weekly`` also reads ``anchors/`` as committed at an earlier commit, through ``gitutil``.
Counts are exact fractions, ids print in natural order: the same inputs give the same bytes (R4.2).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from fractions import Fraction
from typing import Any

from code_atlas import gitutil
from wiki_kit import code_only, redact
from wiki_kit.anchor import TIERS, AnchorError, anchor_problems, read_anchors, read_tickets
from wiki_kit.config import WikiConfig
from wiki_kit.exclusion import hidden
from wiki_kit.shards import SUFFIX, ShardError, decode, natural_key
from wiki_kit.state import STATE_FILE, StateError, parse, scope_text, wanted
from wiki_kit.ticket import shown_id

__all__ = ["Quote", "ReportError", "extractable", "fit", "quote", "weekly"]

_MONTH_FILE = re.compile(r"^[0-9]{4}-[0-9]{2}$")


class ReportError(ValueError):
    """The shards cannot be read, disagree, or git cannot say what was committed before."""


@dataclass(frozen=True)
class Quote:
    """What extracting some tickets costs: how many, before and after the margin."""

    tickets: int
    base: int
    total: int


def extractable(tier: str, min_tier: str) -> bool:
    """Whether a ticket of ``tier`` is extracted: at or above ``pages.min_tier`` (never D)."""
    return TIERS.index(tier) <= TIERS.index(min_tier)


def quote(config: WikiConfig, tiers: Iterable[str]) -> Quote:
    """Tokens to extract ``tiers``: n x ``tokens_per_ticket``, plus the margin, rounded up."""
    n = sum(1 for tier in tiers if extractable(tier, config.min_tier))
    base = n * config.tokens_per_ticket
    return Quote(n, base, math.ceil(base * (1 + Fraction(str(config.margin)))))


def _percent(part: int, whole: int) -> str:
    """``part`` of ``whole`` to one decimal, half up, from exact fractions."""
    tenths = math.floor(Fraction(part * 1000, whole) + Fraction(1, 2)) if whole else 0
    return f"{tenths // 10}.{tenths % 10}"


def _share(part: int, whole: int) -> str:
    return f"{part} of {whole} ({_percent(part, whole)} %)"


def _quote_line(config: WikiConfig, label: str, tiers: Iterable[str]) -> str:
    if config.code_only:
        return code_only.REFUSED
    q = quote(config, tiers)
    margin = f"{float(Fraction(str(config.margin)) * 100):g}"
    return (
        f"{label}: {q.tickets} ticket(s) at tier {config.min_tier} or above x "
        f"{config.tokens_per_ticket} tokens = {q.base}, +{margin} % = {q.total} tokens"
    )


def _current(config: WikiConfig, keys: frozenset[str]) -> dict[str, dict[str, Any]]:
    """The kept anchor line of every kept ticket; tickets and anchors out of step are refused."""
    try:
        ids = {t["id"] for t in read_tickets(config, keys)}
        lines = {line["id"]: line for line in read_anchors(config, keys)}
    except AnchorError as error:
        raise ReportError(str(error)) from error
    if ids != set(lines):
        raise ReportError(
            f"{len(ids - set(lines))} ticket(s) without an anchor line and "
            f"{len(set(lines) - ids)} anchor line(s) without a ticket: run `code-atlas-wiki anchor`"
        )
    return lines


def _mix(tiers: Counter[str], whole: int) -> str:
    return ", ".join(f"{tier} {tiers[tier]} ({_percent(tiers[tier], whole)} %)" for tier in TIERS)


def fit(config: WikiConfig, keys: frozenset[str]) -> list[str]:
    """The lines ``fit`` prints: ticket count, link rate, tier mix, A+B share and the quote."""
    lines = _current(config, keys)
    revisions = sorted({line["revision"] for line in lines.values()})
    if len(revisions) != 1:
        raise ReportError(
            f"anchors/ holds {len(revisions)} revisions: run `code-atlas-wiki anchor` again"
        )
    total = len(lines)
    tiers = Counter(line["tier"] for line in lines.values())
    linked = sum(1 for line in lines.values() if line["commits"])
    out = [
        f"fit at {revisions[0][:12]}",
        f"tickets: {total}",
        f"% linked to a commit: {_share(linked, total)}",
        f"tier mix: {_mix(tiers, total)}",
        f"A+B: {_share(tiers['A'] + tiers['B'], total)}",
        _quote_line(config, "quote", tiers.elements()),
    ]
    if config.scope is not None:
        named = scope_text(wanted(config))
        out.insert(1, f"scope: {named} (every number below is about this scope only)")
    if config.redaction_mode == "redact":
        out.append(f"redaction: {redact.LIMIT}")
    head = gitutil.head_commit(config.root)
    if head != revisions[0]:
        shown = head[:12] if head else "unreadable"
        out.append(f"HEAD is {shown}: rerun anchor for a current mix")
    return out


def _scope_lines(config: WikiConfig, commit: str) -> list[str]:
    """The scope now and, when another one was harvested at ``commit``, a warning that says so."""
    now, before = scope_text(wanted(config)), None
    path = f"{config.knowledge_dir}/{STATE_FILE}"
    try:
        if found := gitutil.paths_at(config.root, commit, path) if commit else ():
            before = parse(gitutil.blob_at(config.root, commit, f"./{path}") or "")
        was = scope_text(before)
    except StateError as error:
        raise ReportError(f"{commit[:12]}: {error}") from error
    if commit and found is None:
        raise ReportError(f"git cannot list {path} at {commit[:12]}")
    out = [f"scope: {now}"] if config.scope is not None else []
    if commit and now != was:
        out.append(f"scope changed since (was {was}): new tickets may be old ones now in scope")
    return out


def _earlier(
    config: WikiConfig, keys: frozenset[str], since: date
) -> tuple[str, dict[str, str], str]:
    """``(how the earlier state was found, {id: tier}, its commit)``; an empty map and commit, with
    a reason, when there is none."""
    root = config.root
    commit = gitutil.commit_before(root, datetime.combine(since, time(), tzinfo=UTC))
    if commit is None:
        raise ReportError("git cannot say which commit came before --since")
    if not commit:
        return f"none (no commit on or before {since.isoformat()})", {}, ""
    directory = f"{config.knowledge_dir}/anchors"
    paths = gitutil.paths_at(root, commit, directory)
    if paths is None:
        raise ReportError(f"git cannot list {directory}/ at {commit[:12]}")
    months = [
        p
        for p in paths
        if p.startswith(f"{directory}/")
        and p.endswith(SUFFIX)
        and _MONTH_FILE.match(p[len(directory) + 1 : -len(SUFFIX)])
    ]
    if not months:
        return f"none (no {directory}/ at {commit[:12]})", {}, ""
    rows: list[dict[str, Any]] = []
    for path in months:
        text = gitutil.blob_at(root, commit, f"./{path}")
        if text is None:
            raise ReportError(f"git cannot read {path} at {commit[:12]}")
        try:
            rows += decode(text.encode("utf-8", "surrogateescape"))
        except (ShardError, ValueError) as error:
            raise ReportError(f"{path} at {commit[:12]}: {error}") from error
    rows = [row for row in rows if not hidden(row, keys)]
    problems = [f"anchor {shown_id(r)}: {bad}" for r in rows for bad in anchor_problems(r)]
    twice = sorted(i for i, n in Counter(r["id"] for r in rows).items() if n > 1)
    if twice:
        problems.append(f"duplicate anchor id(s): {twice}")
    if problems:
        raise ReportError(f"anchors/ at {commit[:12]}: " + "; ".join(problems[:20]))
    return f"anchors/ at {commit[:12]}", {row["id"]: row["tier"] for row in rows}, commit


def _moves(now: Mapping[str, str], before: Mapping[str, str], up: bool) -> str:
    moved = [
        i
        for i in sorted(set(now) & set(before), key=natural_key)
        if (TIERS.index(now[i]) < TIERS.index(before[i])) is up and now[i] != before[i]
    ]
    return ", ".join(f"{i} {before[i]}->{now[i]}" for i in moved) or "none"


def weekly(config: WikiConfig, keys: frozenset[str], since: date) -> list[str]:
    """The lines ``weekly`` prints: what was anchored new and which tiers moved since ``since``."""
    now = {i: line["tier"] for i, line in _current(config, keys).items()}
    found, before, commit = _earlier(config, keys, since)
    new = sorted(set(now) - set(before), key=natural_key)
    tiers = Counter(now[i] for i in new)
    return [
        f"weekly since {since.isoformat()}",
        f"earlier state: {found}",
        *_scope_lines(config, commit),
        f"tickets: {len(now)} now, {len(new)} new",
        "new by tier: " + ", ".join(f"{tier} {tiers[tier]}" for tier in TIERS),
        f"tier raised: {_moves(now, before, up=True)}",
        f"tier lowered: {_moves(now, before, up=False)}",
        _quote_line(config, "quote for new", tiers.elements()),
    ]
