"""The curated lines on the code a person is about to change (542).

``rules --on`` prints them whole; ``before-change`` and ``brief --on`` print how many there are,
their ids, what became of their code (546) and the first ones. A file or a named object needs no
index. Any other symbol name asks the index where it is. No ``wiki.config.json`` is needed.
"""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from code_atlas import asks, curated
from code_atlas.curated import DECISION, FILE, MEMBER, OBJECT, TEXT, Line, Wiki
from code_atlas.curated_lines import FIRST, IDS, MORE, Site, around, by_state, cut, standing, states
from wiki_kit import graph, prints, rules
from wiki_kit.graph import AnchorError
from wiki_kit.rules import plain

NOT_HELD = "the index does not have this name"
_SAID = {
    curated.CHANGED: "Code changed",
    curated.GONE: "Code gone",
    curated.NOT_FOUND: "Code not found",
    curated.NOT_COMPARED: "Not compared",
}
ONLY_TABLE = "Only names the table; it is not anchored to this code."


@dataclass
class Found:
    wiki: Wiki
    lines: list[Line]
    naming: list[Line]
    near: list[Line]
    hidden: int
    unknown: list[tuple[str, str]] = field(default_factory=list)


def answer(root: Path, targets: Sequence[str], limit: int = rules.LIMIT) -> str:
    """What ``rules --on`` prints: anchored lines first, then those that only name the table."""
    try:
        got = find(root, targets)
    except curated.NoWiki as none:
        return str(none)
    notes = {id(line): ONLY_TABLE for line in got.naming}
    out = [rules.page(root, got.wiki, [*got.lines, *got.naming], got.hidden, limit, notes)]
    if got.near:
        said = f"{_ids([line.id for line in got.near])}.{_stated(got.near, _now(root, got.near))}"
        out.append(f"\nOn the whole file, or a text in it: {said}")
    if got.unknown and not got.lines and not got.naming:
        out += [f"\n{plain(target)}: {why}" for target, why in got.unknown]
    return "\n".join(out)


def short(root: Path, targets: Sequence[str]) -> str:
    """The same in a few lines, or nothing at all when no line stands on ``targets``."""
    if asks.only_ask(root):  # this machine shows the lines only through `ask` (549)
        return ""
    try:
        got = find(root, targets)
    except (curated.NoWiki, OSError):
        return ""
    lines = [*got.lines, *got.naming]
    if not lines and not got.hidden:
        return ""
    head = f"Rules people wrote down on this code: {len(lines)}"
    head += f", {got.hidden} not shown (hidden)" if got.hidden else ""
    head += f". {_ids([line.id for line in lines])}." if lines else "."
    now = _now(root, lines)
    head += _stated(lines, now)
    table_only = {id(line) for line in got.naming}
    out = [head, *(_brief(line, id(line) in table_only, now) for line in lines[:FIRST])]
    return "\n".join([*out, *([f"In full: `{MORE}`"] if lines else [])])


def _now(root: Path, lines: Sequence[Line]) -> dict[str, curated.Print]:
    return prints.of(root, [found for line in lines for found, _ in line.anchors]).at


def _stated(lines: Sequence[Line], now: Mapping[str, curated.Print]) -> str:
    return "".join(f" {_SAID[state]}: {_ids(ids)}." for state, ids in by_state(lines, now).items())


def _ids(ids: Sequence[str]) -> str:
    more = len(ids) - IDS
    names = ", ".join(map(plain, ids[:IDS]))
    return names + (f" and {more} more" if more > 0 else "")


def _brief(line: Line, table_only: bool, now: Mapping[str, curated.Print]) -> str:
    if line.kind == DECISION:
        said = f"decided: {cut(line.text('decision'))}"
    else:
        said = f"today: {cut(line.text('today'))}"
        said += f" Asked: {cut(line.text('client_requires')) or rules.NOTHING}"
    customers = line.text("customers")
    marks = [
        *(["only names the table"] if table_only else []),
        *line.texts("region"),
        *([f"only for: {cut(customers)}"] if customers and customers.casefold() != "all" else []),
    ]
    code, changed = rules.code_of(line, now)
    state = [f"Mark: {mark}" for mark in changed]
    if curated.NOT_COMPARED in states(line, now):
        state.append(f"Code: {'; '.join(code)}")
    head = f"- {line.id}{f' ({'; '.join(marks)})' if marks else ''} {said}"
    return "\n".join([plain(head), *(plain(part) for part in state)])


def find(root: Path, targets: Sequence[str]) -> Found:
    wiki, hidden = rules.opened(root)
    sites, unknown = _sites(root, targets, (*wiki.lines, *hidden))
    lines, naming = standing(wiki.lines, sites)
    taken = {id(line) for line in (*lines, *naming)}
    near = [line for line in around(wiki.lines, sites) if id(line) not in taken]
    back = sum(map(len, standing(hidden, sites)))
    return Found(wiki, lines, naming, near, back, unknown)


def _sites(
    root: Path, targets: Sequence[str], lines: Sequence[Line]
) -> tuple[list[Site], list[tuple[str, str]]]:
    """The code each target names, and why the index could not say for one."""
    anchored = {found.path for line in lines for found, _ in line.anchors if found.path}
    sites: list[Site] = []
    symbols: list[str] = []
    for target in dict.fromkeys(targets):
        found = curated.anchor(inside(root, target))
        if found.kind == OBJECT:
            sites.append(Site(name=found.name, language=found.at.partition(":")[0]))
        elif found.path in anchored or os.path.isfile(root / found.path):
            sites.append(Site(found.path, found.name if found.kind == MEMBER else ""))
        elif found.kind in (FILE, MEMBER, TEXT):
            symbols.append(target)
    unknown = []
    for name, answered in zip(symbols, _asked(root, symbols), strict=True):
        held = answered.get("sites")
        here = [Site(**site) for site in held] if isinstance(held, list) else []
        sites += here
        # A bare name can be a table as well as a class; a longer one is what the index says.
        if "::" not in name and not (here and "." in name):
            sites.append(Site(name=name))
        if not here:
            unknown.append((name, str(answered.get("why") or NOT_HELD)))
    return sites, unknown


def _asked(root: Path, names: Sequence[str]) -> list[dict[str, object]]:
    try:
        return graph.curated_code(root, [{"qname": name} for name in names])
    except AnchorError as error:
        return [{"sites": None, "why": str(error)} for _ in names]


def inside(root: Path, target: str) -> str:
    """A full path into the checkout, as the repo's own path."""
    path = target.replace("\\", "/")
    lead = f"{root.as_posix()}/"
    same = os.path.normcase(path[: len(lead)]) == os.path.normcase(lead)
    return path[len(lead) :] if same else target
