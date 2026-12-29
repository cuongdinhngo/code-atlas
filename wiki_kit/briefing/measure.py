"""``brief-measure``: does a page made at a commit name what the later fixes really changed? (531)

It counts what a page shows. It cannot say whether a page makes a fix better.
"""

from __future__ import annotations

import hashlib
import json
import statistics
import time
from collections.abc import Iterable
from dataclasses import dataclass, field, replace

from wiki_kit.briefing import build
from wiki_kit.briefing.index import CHANGES, REQUESTS, SQL, Index, read_lines
from wiki_kit.briefing.page import Ask, Line, Page, compose, fitted
from wiki_kit.briefing.repo import BriefingError, files_at
from wiki_kit.briefing.settings import Settings, settings
from wiki_kit.config import WikiConfig

HALVES = ("tuning half", "other half")


@dataclass
class Case:
    """A ticket fixed after the commit, with what its fixes changed that was there before."""

    key: str
    title: str = ""
    files: set[str] = field(default_factory=set)
    methods: set[tuple[str, str]] = field(default_factory=set)
    objects: set[str] = field(default_factory=set)
    earlier: set[str] = field(default_factory=set)  # tickets that changed the same code before


@dataclass(frozen=True)
class Shown:
    """Of ``of`` cases, the ``hit`` ones."""

    hit: int
    of: int

    def __str__(self) -> str:
        return f"{self.hit} of {self.of}"


@dataclass(frozen=True)
class Half:
    name: str
    files: Shown
    objects: Shown
    by_title: Shown
    by_code: Shown


@dataclass(frozen=True)
class Measured:
    halves: tuple[Half, ...]
    no_title: int
    seconds: float


def half_of(key: str) -> str:
    """Which half a ticket is in, for good: tune on the first, report the second."""
    odd = int(hashlib.sha256(f"brief{key}".encode()).hexdigest(), 16) % 2
    return HALVES[0] if odd else HALVES[1]


def cases(now: Settings, past: Settings, commit: str) -> list[Case]:
    known = read_lines(past.data, CHANGES)
    before = {change["id"] for change in known}
    there = files_at(now.root, [*now.code_dirs, *now.sql.dirs], commit)
    redefined = json.loads((now.data / SQL).read_text("utf-8"))["changes"]
    before_sql = json.loads((past.data / SQL).read_text("utf-8"))
    titles: dict[str, str] = {}
    for request in read_lines(now.data, REQUESTS) if now.requests else []:
        for key in request["keys"][:1]:
            titles[key] = titles.get(key) or request["ticket_title"]
    out: dict[str, Case] = {}
    for change in read_lines(now.data, CHANGES):
        if change["id"] in before or not change["keys"]:
            continue
        if not now.patterns.fix.search(change["title"]):
            continue
        key = change["keys"][0]
        case = out.setdefault(key, Case(key, titles.get(key, "")))
        hidden = now.patterns.never_suggest
        case.files |= {f for f in change["files"] if f in there and not hidden.search(f)}
        case.methods |= {(file, name) for file, name in change["methods"] if file in there}
        objects = set(redefined.get(change["id"], ()))
        case.objects |= objects & before_sql["objects"].keys()
    for change in known:
        methods = {(file, name) for file, name in change["methods"]}
        objects = set(before_sql["changes"].get(change["id"], ()))
        for case in out.values():
            if methods & case.methods or objects & case.objects:
                case.earlier |= set(change["keys"]) - {case.key}
    return [case for _, case in sorted(out.items()) if case.files or case.objects]


def _count(found: Iterable[bool]) -> Shown:
    marks = list(found)
    return Shown(sum(marks), len(marks))


def _targets(case: Case, made: Settings, names: dict[str, list[str]]) -> tuple[str, ...]:
    """What the person knows once the cause is found: the methods and the SQL objects."""
    schema = f"{made.sql.schema}." if made.sql.schema else ""
    methods = [f"{file}::{name}" for file, name in sorted(case.methods)]
    return (*methods, *(schema + names[name][0] for name in sorted(case.objects)))


def _described(lines: list[Line], earlier: set[str]) -> bool:
    """Whether a line tells what an earlier ticket was; a bare name in a list does not count."""
    return any(line.ticket in earlier for line in lines)


def measure(config: WikiConfig, commit: str, keys: frozenset[str]) -> Measured:
    """Both builds must be there: today's for what was changed, the commit's for the pages."""
    now = settings(config)
    past = replace(now, data=build.folder_of(now, commit))
    for made in (now, past):
        build.require_current(config, made.data)
    found = cases(now, past, commit)
    told = [case for case in found if case.title]
    if not told:
        raise BriefingError("no fix after that commit has a ticket title in the pull requests")
    index, spent, rows = Index.open(past), [], []
    try:
        names = index.objects

        def page(case: Case, targets: tuple[str, ...]) -> tuple[Page, list[Line]]:
            asked = Ask(case.title, targets, commit=commit, hidden=keys)
            started = time.perf_counter()
            made = compose(past, index, asked)
            spent.append(time.perf_counter() - started)
            return made, fitted(made, past.limits.page_characters)

        for case in told:
            first, text = page(case, ())
            paths = {names[name][1] for name in case.objects}
            shown = {
                names[_bare(name, past)][1] for name in first.sql if _bare(name, past) in names
            }
            named = {path for path in first.files if any(path in str(line) for line in text)}
            again = page(case, _targets(case, past, names))[1] if case.earlier else []
            rows.append(
                (
                    case,
                    bool(named & case.files),
                    bool(shown & paths),
                    bool(case.earlier) and _described(text, case.earlier),
                    bool(case.earlier) and _described(again, case.earlier),
                )
            )
    finally:
        index.close()

    def half(name: str) -> Half:
        mine = [row for row in rows if half_of(row[0].key) == name]

        def of(at: int, has: str) -> Shown:
            return _count(bool(row[at]) for row in mine if getattr(row[0], has))

        return Half(name, of(1, "files"), of(2, "objects"), of(3, "earlier"), of(4, "earlier"))

    return Measured(
        tuple(half(name) for name in HALVES), len(found) - len(told), statistics.median(spent)
    )


def _bare(name: str, made: Settings) -> str:
    schema = f"{made.sql.schema}." if made.sql.schema else ""
    return name.lower().removeprefix(schema.lower())
