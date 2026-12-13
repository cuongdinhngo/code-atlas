#!/usr/bin/env python3
"""Print 483's metric table from the anchors' collected counts, split by server build (489, 483 M0).

The input is the collectors' JSON, kept outside the repo (R2.4). It holds counts and shapes only:

    {"schema": "impact-scorecard/1", "collector_version": str,
     "window": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"},
     "anchors": [{"label": str,
       "answers":  [{"tool": str, "server_build": str|null,
                     "outcome": "answered|stale|limit|error|empty"}],
       "refusals": [{"server_build": str|null, "next": "code-atlas|shell|other"}],
       "prs":      [{"server_build": str|null, "themes": ["A".."F"]}]}]}

Any other key is refused. Each ``server_build`` gets its own table (``unknown`` for null, last),
one column per anchor and no pooled column; a cell under 30 reads "trend only". No date inside a
record is read: before and after are split by build, never by date (483 Measurement rule 3).

    python scripts/impact_scorecard.py <collected.json>

Exit 0 printed · 2 the input is unreadable or not this schema.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

SCHEMA = "impact-scorecard/1"
UNKNOWN = "unknown"
TREND_ONLY_BELOW = 30
OUTCOMES = frozenset({"answered", "stale", "limit", "error", "empty"})
NEXT_ACTIONS = frozenset({"code-atlas", "shell", "other"})
THEMES = ("A", "B", "C", "D", "E", "F")
NOT_COLLECTED = "not from the collectors"

_TOP_KEYS = frozenset({"schema", "collector_version", "window", "anchors"})
_ANCHOR_KEYS = frozenset({"label", "answers", "refusals", "prs"})
_RECORD_KEYS = {
    "answers": frozenset({"tool", "server_build", "outcome"}),
    "refusals": frozenset({"server_build", "next"}),
    "prs": frozenset({"server_build", "themes"}),
}
_TOOL = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_BUILD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}$")
_LABEL_MAX = 64


class ScorecardInputError(ValueError):
    """The input is not the counts-only schema this script reads."""


def _keys(node: object, expected: frozenset[str], where: str) -> dict[str, Any]:
    if not isinstance(node, dict):
        raise ScorecardInputError(f"{where}: expected an object")
    if set(node) != expected:
        extra, missing = sorted(set(node) - expected), sorted(expected - set(node))
        raise ScorecardInputError(f"{where}: unexpected keys {extra}, missing keys {missing}")
    return node


def _build(value: object, where: str) -> str:
    if value is None:
        return UNKNOWN
    if not isinstance(value, str) or not _BUILD.match(value) or value == UNKNOWN:
        raise ScorecardInputError(f"{where}.server_build: not a build id")
    return value


def _record(kind: str, raw: object, where: str) -> dict[str, Any]:
    record = _keys(raw, _RECORD_KEYS[kind], where)
    checked: dict[str, Any] = {"build": _build(record["server_build"], where)}
    if kind == "answers":
        if not isinstance(record["tool"], str) or not _TOOL.match(record["tool"]):
            raise ScorecardInputError(f"{where}.tool: not a tool name")
        if record["outcome"] not in OUTCOMES:
            raise ScorecardInputError(f"{where}.outcome: one of {sorted(OUTCOMES)}")
        checked["outcome"] = record["outcome"]
    elif kind == "refusals":
        if record["next"] not in NEXT_ACTIONS:
            raise ScorecardInputError(f"{where}.next: one of {sorted(NEXT_ACTIONS)}")
        checked["next"] = record["next"]
    else:
        themes = record["themes"]
        if not isinstance(themes, list) or len(set(map(str, themes))) != len(themes):
            raise ScorecardInputError(f"{where}.themes: a list of distinct themes")
        if not set(themes) <= set(THEMES):
            raise ScorecardInputError(f"{where}.themes: each one of {list(THEMES)}")
        checked["themes"] = frozenset(themes)
    return checked


def load(path: Path) -> dict[str, Any]:
    """The whole input, validated before anything prints (R5.11)."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ScorecardInputError(f"{path}: unreadable ({type(exc).__name__})") from None
    top = _keys(raw, _TOP_KEYS, "input")
    if top["schema"] != SCHEMA:
        raise ScorecardInputError(f"input.schema: expected {SCHEMA!r}")
    if not isinstance(top["collector_version"], str) or not top["collector_version"].strip():
        raise ScorecardInputError("input.collector_version: a non-empty string")
    window = _keys(top["window"], frozenset({"start", "end"}), "input.window")
    try:
        start, end = date.fromisoformat(window["start"]), date.fromisoformat(window["end"])
    except (TypeError, ValueError):
        raise ScorecardInputError("input.window: start and end are YYYY-MM-DD dates") from None
    if end < start:
        raise ScorecardInputError("input.window: end is before start")
    anchors = top["anchors"]
    if not isinstance(anchors, list) or not anchors:
        raise ScorecardInputError("input.anchors: a non-empty list")
    checked = []
    for i, raw_anchor in enumerate(anchors):
        where = f"input.anchors[{i}]"
        anchor = _keys(raw_anchor, _ANCHOR_KEYS, where)
        label = anchor["label"]
        if not isinstance(label, str) or not label.strip() or len(label) > _LABEL_MAX:
            raise ScorecardInputError(f"{where}.label: a short anonymous label")
        if not label.isprintable():
            raise ScorecardInputError(f"{where}.label: printable characters only")
        entry: dict[str, Any] = {"label": label}
        for kind in _RECORD_KEYS:
            records = anchor[kind]
            if not isinstance(records, list):
                raise ScorecardInputError(f"{where}.{kind}: a list")
            entry[kind] = [_record(kind, r, f"{where}.{kind}[{j}]") for j, r in enumerate(records)]
        checked.append(entry)
    labels = [a["label"] for a in checked]
    if len(set(labels)) != len(labels):
        raise ScorecardInputError("input.anchors: labels must be distinct")
    return {
        "collector_version": top["collector_version"],
        "window": (start.isoformat(), end.isoformat()),
        "anchors": checked,
    }


def cell(k: int, n: int) -> str:
    """``k/n (p%)``; a denominator under 30 is labelled noise-prone (483 rule 2, 442)."""
    if n == 0:
        return "0/0"
    text = f"{k}/{n} ({round(100 * k / n)}%)"
    return f"{text} trend only" if n < TREND_ONLY_BELOW else text


Ratio = Callable[[dict[str, list[dict[str, Any]]]], tuple[int, int]]


def _share(kind: str, hit: Callable[[dict[str, Any]], bool]) -> Ratio:
    def ratio(records: dict[str, list[dict[str, Any]]]) -> tuple[int, int]:
        rows = records[kind]
        return sum(1 for r in rows if hit(r)), len(rows)

    return ratio


def _theme(theme: str) -> Ratio:
    return _share("prs", lambda pr: theme in pr["themes"])


_NORTH_STAR = _share("prs", lambda pr: bool(pr["themes"]))
_TO_CODE_ATLAS = _share("refusals", lambda r: r["next"] == "code-atlas")

# 483's table, in its order: a row with no ratio is printed, marked as not collected (W2a).
ROWS: tuple[tuple[str, Ratio | None], ...] = (
    ("North star: could not answer (PR names a theme A-F)", _NORTH_STAR),
    ("North star: false-empty rate", None),
    ("A1: schema errors / calls", _share("answers", lambda a: a["outcome"] == "error")),
    ("A2: stale answers / calls", _share("answers", lambda a: a["outcome"] == "stale")),
    ("A2: theme A share", _theme("A")),
    ("A3: theme B share", _theme("B")),
    ("A4: next action after a refusal is code-atlas", _TO_CODE_ATLAS),
    ("B: detection lag; labelled share", None),
    ("C: false-empty rate per language and tool", None),
    ("D: days from sighting to a proposed row", None),
    ("Coverage: theme C share", _theme("C")),
    ("Coverage: theme D share", _theme("D")),
    ("Coverage: theme E share", _theme("E")),
    ("E: weak asserts; unpromoted classes; linted rules", None),
    ("F: incremental 3-file time; anchor build median", None),
)  # fmt: skip


def _buckets(anchors: list[dict[str, Any]]) -> list[str]:
    seen = {r["build"] for a in anchors for kind in _RECORD_KEYS for r in a[kind]}
    return sorted(seen - {UNKNOWN}) + ([UNKNOWN] if UNKNOWN in seen else [])


def render(data: dict[str, Any]) -> str:
    """The markdown report: a header, then one table per server build."""
    anchors = data["anchors"]
    start, end = data["window"]
    out = [
        "# Impact scorecard",
        "",
        f"- window: {start} .. {end}",
        f"- collector version: {data['collector_version']}",
    ]
    for anchor in anchors:
        counts = ", ".join(f"{len(anchor[kind])} {kind}" for kind in _RECORD_KEYS)
        out.append(f"- {anchor['label']}: {counts}")
    buckets = _buckets(anchors)
    if not buckets:
        out += ["", "No records in the window."]
    for build in buckets:
        out += ["", f"## server build `{build}`", ""]
        out.append("| Metric | " + " | ".join(a["label"] for a in anchors) + " |")
        out.append("|---|" + "---|" * len(anchors))
        mine = [
            {kind: [r for r in a[kind] if r["build"] == build] for kind in _RECORD_KEYS}
            for a in anchors
        ]
        for label, ratio in ROWS:
            cells = [NOT_COLLECTED if ratio is None else cell(*ratio(m)) for m in mine]
            out.append(f"| {label} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("collected", type=Path, help="the collectors' JSON, outside the repo")
    args = parser.parse_args(argv)
    try:
        data = load(args.collected)
    except ScorecardInputError as exc:
        print(f"impact_scorecard: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(render(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
