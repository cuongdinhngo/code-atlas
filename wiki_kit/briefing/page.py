"""The page: what is on record for a ticket's title, and where to look next. No model (R4.1).

``compose`` makes the lines, each with what kind it is; ``fit`` shortens them to the page's size.
It is a starting point for the search. The code decides.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from typing import Any

from code_atlas import gitutil
from code_atlas.containment import UnsafeRead, read_text
from wiki_kit import graph
from wiki_kit.briefing import code_words
from wiki_kit.briefing.index import Index, Row
from wiki_kit.briefing.repo import GIT_TIMEOUT_S, HEAD, BriefingError, answered, blobs, files_at
from wiki_kit.briefing.settings import Settings
from wiki_kit.briefing.words import cut, fuse

# How many files and SQL objects a word is weighed against; only the order of the words matters.
_FILES, _OBJECTS = 9000, 1500
# The first files of each search stay, however low the other search ranks them: history, then Grep.
_SURE_PAST, _SURE_NOW = 1, 2
_LONGEST = "9"  # sorts after every date
_CAMEL_OR_SNAKE = re.compile(r"\w+_\w+|[A-Z]\w+[a-z][A-Z]\w+")
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9]+")
_WHOLE_NAME = re.compile(r"\w+")
_BULLET = re.compile(r"^(?:[->*\s]|\d+\.\s)+")
_COMMIT_PREFIX = re.compile(r"^(\[CRITICAL\] )?\w+(\([^)]*\))?!?: ")
_NO_RULE = "No rule or past break was found for these files; that is not proof that there is none. "
_LEAD = "Starting points from earlier tickets, not the answer. The code decides."
_NOTHING = "Nothing is on record for this. That proves nothing: read the code."
_NOT_COVERED = "Not covered: customer data and other systems."
_METHODS = ("Method", "Function")
_TABLES = ("Table", "View")
_TITLE_NAME = re.compile(r"\w+(?:\.\w+)*")
_MANY_WRITERS = 20


@dataclass(frozen=True)
class Line:
    """One line of the page. ``kind`` says what may happen to it when the page is too long."""

    kind: str
    text: str
    tag: str = ""
    source: str = ""
    ticket: str = ""  # the past ticket this line describes

    def __str__(self) -> str:
        if self.kind == "head":
            return f"\n{self.text}"
        if self.source:
            return f"- {self.tag}{self.text} [{self.source}]"
        return self.text


@dataclass(frozen=True)
class Ask:
    """What the person gave: a title, and any file, ``file::method`` or table they know of."""

    title: str  # may be empty when there are targets
    targets: tuple[str, ...] = ()
    region: str = ""
    refuses: bool = False
    commit: str = ""  # the page as it was at this commit
    skip: tuple[str, ...] = ()
    hidden: frozenset[str] = frozenset()  # never named, whatever the code or a file name says


@dataclass
class Page:
    lines: list[Line]
    files: list[str]
    sql: list[str]
    symbols: list[str]
    tables: list[str]
    tickets: list[str]

    def as_dict(self) -> dict[str, list[str]]:
        names = ("files", "sql", "symbols", "tables", "tickets")
        return {name: getattr(self, name) for name in names}


@dataclass
class _Given:
    files: list[str] = field(default_factory=list)
    methods: set[tuple[str, str]] = field(default_factory=set)
    tables: dict[str, None] = field(default_factory=dict)  # as given, in that order
    objects: dict[str, None] = field(default_factory=dict)
    unknown: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _File:
    path: str
    tickets: list[str]
    grep: bool


@dataclass(frozen=True)
class _Object:
    name: str
    path: str
    ticket: str
    grep: bool


def compose(
    settings: Settings,
    index: Index,
    ask: Ask,
    held: dict[str, list[str]] | None = None,
) -> Page:
    """The page's lines before ``fit``. ``held`` is ``code_words.find`` when already known."""
    return _Composer(settings, index, ask, held).page()


class _Composer:
    def __init__(
        self,
        settings: Settings,
        index: Index,
        ask: Ask,
        held: dict[str, list[str]] | None,
    ) -> None:
        self.s, self.d, self.ask = settings, index, ask
        self.literal = settings.words.literal(ask.title)
        self.given = self._targets()
        self.related, self.words, self.hits = self._related()
        index.ask(self.words)
        self.held = held or code_words.find(
            settings.root, settings.data, settings.searched_dirs, self.literal, ask.commit
        )
        room = settings.limits.files - min(len(self.given.files), 3)
        self.order: list[str] = []
        self.found = self._where(room)
        self.beside: list[tuple[str, str]] = []
        self.lines: list[Line] = []

    # ---- what was asked

    def _targets(self) -> _Given:
        out = _Given()
        known = list(dict.fromkeys(path for c in self.d.changes for path in c["files"]))
        tops = {path.split("/", 1)[0] for path in known}
        tables = {table.lower() for c in self.d.changes for table in c["tables"]}
        by_path = {path.lower(): name for name, (_, path) in self.d.objects.items()}
        lead = f"{self.s.sql.schema.lower()}." if self.s.sql.schema else ""
        for target in self.ask.targets:
            name = target.replace("\\", "/")
            bare = name.lower().removeprefix(lead)
            if bare in self.d.objects or name.lower() in by_path:
                out.objects.setdefault(bare if bare in self.d.objects else by_path[name.lower()])
                continue
            if lead and name.lower().startswith(lead):
                out.tables.setdefault(name[len(name) - len(bare) :])
                continue
            path, _, method = name.partition("::")
            if "/" in path:
                parts = path.split("/")
                start = next((n for n, part in enumerate(parts) if part in tops), 0)
                files = ["/".join(parts[start:])]
            else:
                ends = {path.lower()} | {path.lower() + e for e in self.s.class_file_endings}
                files = [f for f in known if f.rsplit("/", 1)[-1].lower() in ends][:3]
            if not files and bare in tables:
                out.tables.setdefault(name)
            elif not files:
                out.unknown.append(target)
            out.files += [file for file in files if file not in out.files]
            out.methods |= {(file, method) for file in files if method}
        return out

    # ---- the rankings

    def _related(self) -> tuple[list[tuple[str, list[tuple[float, set[str], Row]]]], Any, Any]:
        """Each ticket or document with its best rows, best first."""
        docs, tickets, hits, words = self.d.rank(self.ask.title, self.ask.skip, self.ask.region)
        best: dict[str, list[tuple[float, set[str], int]]] = defaultdict(list)
        for found in hits.values():
            for score, held, (key, number) in found:
                best[key].append((score, held, number))
        first = self.d.rows(best[doc][0][2] for doc in docs)
        owner = {doc: (first[best[doc][0][2]]["keys"] or [doc])[0] for doc in docs}
        order = [owner.get(key, key) for key in fuse(docs, tickets)]
        order = list(dict.fromkeys(order))[:12]
        documents: dict[str, list[str]] = defaultdict(list)
        for doc, key in owner.items():
            if key != doc:
                documents[key].append(doc)
        rows = self.d.rows(
            n for key in order for part in (key, *documents[key]) for _, _, n in best[part]
        )
        related = []
        for key in order:
            scored = [
                (score * self._worth(rows[n]), held, rows[n])
                for part in (key, *documents[key])
                for score, held, n in best[part]
            ]
            related.append((key, sorted(scored, key=lambda one: -one[0])))
        return related, words, hits

    def _worth(self, row: Row) -> float:
        """Which row of a ticket is shown: a fact, then a summary, then a title."""
        if row["src"] in ("fact", "request", "change"):
            return {"fact": 1.4, "request": 1.2, "change": 0.7}[row["src"]]
        if self.s.patterns.answer_headings.search(row["head"]):
            return 1.1
        return 0.6 if self.s.patterns.test_headings.search(row["head"]) else 0.9

    def _suggestable(self, path: str) -> bool:
        return not self.s.patterns.never_suggest.search(path)

    def _history(self) -> list[str]:
        """The files whose tickets say the most of the question, best first."""
        paths = self.d.meta("file")[0]
        scored = ((-score, paths[unit]) for score, _, unit in self.d.bm25("file", self.words))
        return [path for _, path in sorted(scored)[:100]]

    def _where(self, room: int) -> list[_File]:
        """Files to open first: each file's history and today's code, fused by place."""
        past, now = self._history(), grepped(self.s, self.held, self.literal)
        in_past, in_now = set(past[:30]), set(now[:30])
        past = [path for path in past if path not in self.given.files]
        now = [path for path in now if path not in self.given.files]
        order = self.order = fuse(past, now)
        sure = list(dict.fromkeys((*past[:_SURE_PAST], *now[:_SURE_NOW], *order)))[:room]
        out: list[_File] = []
        for path in (path for path in order if path in sure):
            tickets = [_ticket(c) for c in self._saying(path)][:2] if path in in_past else []
            out.append(_File(path, tickets, path in in_now))
        return out

    def _saying(self, path: str) -> list[dict[str, Any]]:
        """The changes of a file that say a word of the question, most words first, then oldest."""
        said = self.d.said
        changes = [c for c in self.d.changes if path in c["files"] and said.get(c["id"])]
        return sorted(changes, key=lambda c: (-len(said[c["id"]]), c["at"]))

    def _beside(self) -> list[tuple[str, str]]:
        """``(file, the named one it is linked to)``: one link away, the best found first."""
        named = [*self.given.files, *(found.path for found in self.found)]
        most = self.s.limits.files_beside
        if not most or set(self.order) <= set(named):
            return []
        try:
            linked = graph.linked_files(self.s.root, named)
        except graph.AnchorError as error:
            raise BriefingError(str(error)) from error
        by = {there: path for path in reversed(named) for there in linked.get(path, ())}
        return [(path, by[path]) for path in self.order if path in by and path not in named][:most]

    def _objects(self) -> list[_Object]:
        """SQL objects: every named one, then past changes and today's text, fused by place."""
        objects, need = self.d.objects, min(2, len(self.words))
        named_by = {path: name for name, (_, path) in objects.items()}
        redefined: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for change in self.d.changes:
            for name in self.d.redefined.get(change["id"], ()):
                redefined[name].append(change)
        units = self.d.meta("sql")[0]
        scored = [(-s, units[u], held) for s, held, u in self.d.bm25("sql", self.words)]
        past = [name for _, name, held in sorted(scored, key=lambda x: x[:2]) if len(held) >= need]
        weight: dict[str, float] = defaultdict(float)
        for word in self.literal:
            names = [named_by[path] for path in self.held[word] if path in named_by]
            for name in names:
                weight[name] += math.log(1 + _OBJECTS / (1 + len(names))) * (1 + (word in name))
        now = sorted(weight, key=lambda name: (-weight[name], name))
        title = (word.lower() for word in _CAMEL_OR_SNAKE.findall(self.ask.title))
        in_title = [name for name in title if name in objects]
        out: list[_Object] = []
        asked = dict.fromkeys((*self.given.objects, *in_title))
        near = self._pointed_at(redefined)
        guessed = [n for n in fuse(past[:30], now[:100]) if n in near and n not in asked]
        for name in (*asked, *guessed[: self.s.limits.sql_objects]):
            changes = redefined[name] if name in past[:30] else []
            said = [(len(self.d.said.get(c["id"], ())), c["at"], n) for n, c in enumerate(changes)]
            ticket = (
                _ticket(changes[max(said, key=lambda x: (x[0], x[1], -x[2]))[2]]) if said else ""
            )
            shown, path = objects[name]
            out.append(_Object(shown, path, ticket, name in now[:30]))
        return out

    def _pointed_at(self, redefined: dict[str, list[dict[str, Any]]]) -> set[str]:
        """SQL objects that the page's files name, or that changed together with one of them."""
        own = {path for _, path in self.d.objects.values()}
        files = [*self.given.files, *(found.path for found in self.found)]
        files = [path for path in files if path not in own]
        near = set(files)
        limit = self.s.limits.files_per_change
        out = {
            name
            for name, changes in redefined.items()
            if any(near & set(c["files"]) and len(c["files"]) <= limit for c in changes)
        }
        there = files_at(self.s.root, files, self.ask.commit or HEAD) if files else {}
        for content in blobs(self.s.root, sorted(set(there.values()))).values():
            text = content.decode("utf-8", "replace").lower()
            out |= self.d.objects.keys() & set(_WHOLE_NAME.findall(text))
        return out

    # ---- names from the graph

    def _names(self, files: Sequence[str]) -> list[str]:
        """Methods of the matching past changes, as code-atlas names them now."""
        methods, most = self._method_candidates(files), self.s.limits.methods
        symbols: dict[str, None] = {}
        # One process answers a whole batch, and starting it is the slow part: ask for spare ones.
        for at in range(0, len(methods), 4 * most):
            part = methods[at : at + 4 * most]
            requests: list[graph.Request] = [
                ("search_symbol", {"query": name, "path_prefix": path, "detail_level": "minimal"})
                for path, name in part
            ]
            try:
                answers = graph.ask(self.s.root, requests)
            except graph.AnchorError as error:
                raise BriefingError(str(error)) from error
            for (path, name), answer in zip(part, answers, strict=True):
                for node in answer.get("results", ()):
                    own = re.split(r"\W", node["qname"])[-1]
                    if (node["file"], own) == (path, name) and node["kind"] in _METHODS:
                        symbols.setdefault(node["qname"])
                        break
            if len(symbols) >= most:
                break
        return list(symbols)[:most]

    def _tables(self, past: Sequence[str]) -> list[dict[str, Any]]:
        """Tables and views as the graph knows them: those given, those the title names, those a
        given SQL object writes, then reads, and past changes' for the room that is left."""
        qname = self.s.sql.qname
        given = [*map(qname, self.given.tables)]
        given += [qname(self.d.objects[name][0]) for name in self.given.objects]
        words = _TITLE_NAME.findall(re.sub(r"[\[\]]", "", self.ask.title))
        shaped = {
            word: word if "." in word else qname(word)
            for word in words
            if "." in word or _CAMEL_OR_SNAKE.fullmatch(word)
        }
        uses = self._uses([*given, *shaped.values(), *past])
        used = [uses[name] for name in given]
        parts = [use.get(part, ()) for part in ("writes", "reads") for use in used]
        reached = [table for part in parts for table in part]
        # Most plain words that spell a table mean the thing itself: the object must use it too.
        plain = {table.lower().rpartition(".")[2]: table for table in reversed(reached)}
        titled = [shaped.get(word) or plain.get(word.lower(), "") for word in words]
        uses |= self._uses([table for table in reached if table not in uses])

        def tables(names: Iterable[str]) -> dict[str, dict[str, Any]]:
            found = (uses[name] for name in names if name)
            return {node["qname"]: node for node in found if node["kind"] in _TABLES}

        named = tables([*given, *titled])
        return [*(named | tables([*reached, *past])).values()][: max(3, len(named))]

    def _uses(self, names: Sequence[str]) -> dict[str, dict[str, Any]]:
        try:
            return graph.table_uses(self.s.root, list(dict.fromkeys(names)))
        except graph.AnchorError as error:
            raise BriefingError(str(error)) from error

    def _method_candidates(self, files: Sequence[str]) -> list[tuple[str, str]]:
        """``(file, method)`` of the matching past changes, the most shared first."""
        said, total = self.d.said, len(self.d.said)
        keys = {key for key, _ in self.related}

        def rare(words: Iterable[str]) -> float:
            return sum(
                math.log(1 + total / (1 + len(self.d.post("said", w)))) for w in sorted(words)
            )

        score: dict[tuple[str, str], float] = defaultdict(float)
        shared: Counter[tuple[str, str]] = Counter()
        for change in self.d.changes:
            if change["id"] not in said:
                continue
            value = rare(said[change["id"]]) / (1 + len(change["methods"])) ** 0.5
            for method in dict.fromkeys(change["methods"]):
                if method[0] in files and method[1] not in self.s.plain_methods:
                    own = value + rare(self.words & self.s.words.of(method[1]))
                    score[method] = max(score[method], own)
                    shared[method] += bool(keys & set(change["keys"]))

        def place(method: tuple[str, str]) -> tuple[float, tuple[str, str]]:
            often = 1 + max(shared[method] - 1, 0)
            return -score[method] * often * (1 - 0.08 * files.index(method[0])), method

        return [*sorted(self.given.methods), *sorted(score, key=place)]

    def _table_candidates(self, files: Sequence[str]) -> list[str]:
        """Tables those changes touched, a rare one first; one that very many touch is left out."""
        limits = self.s.limits
        changes = [c for c in self.d.changes if len(c["files"]) <= limits.files_per_change]
        often = Counter(table for c in changes for table in set(c["tables"]))
        keys, near = {key for key, _ in self.related[:4]}, set(files)
        score: dict[str, float] = defaultdict(float)
        for change in changes:
            value = 2 * bool(set(change["keys"]) & keys) + len(near & set(change["files"]))
            if not value:
                continue
            for table in sorted(set(change["tables"])):
                named = len(self.s.words.of(table.replace("_", " ")) & self.words)
                part = value / (1 + len(change["tables"])) ** 0.5
                score[table] += part * (1 + 2 * named) * math.log(len(changes) / often[table])
        most = limits.common_table_share * len(changes)
        return [
            table for table in sorted(score, key=lambda t: -score[t])[:20] if often[table] <= most
        ]

    # ---- the page

    def page(self) -> Page:
        self._head("1. KNOWN BEFORE (all customers or one: not known unless the line says so)")
        nothing = not (self._on_this_code() if self.ask.targets else self._known())
        self.lines.insert(0, Line("lead", f"{_NOTHING if nothing else _LEAD} {_NOT_COVERED}"))
        near = [*self.given.files, *(found.path for found in self.found[:3])]
        self._head("2. RULES TO KEEP, PAST BREAKS")
        ruled = self._rules(near) + self._breaks(near)
        if not ruled:
            self._say(
                "none",
                "- None on record for the files below. That is not proof that there are none.",
            )
        self._head("3. WHERE TO LOOK NEXT (file: earlier ticket on it, or Grep on the words)")
        files = [*self.given.files, *(found.path for found in self.found)]
        past = [*map(self.s.sql.qname, self._table_candidates(files))]
        with ThreadPoolExecutor(2) as other:  # three graph processes, side by side
            beside, used = other.submit(self._beside), other.submit(self._tables, past)
            objects, symbols = self._objects(), self._names(files)
            self.beside, tables = beside.result(), used.result()
        self._look(objects, symbols, tables)
        self._question()
        self._not_found(nothing, bool(ruled))
        page = Page(
            self.lines,
            [*self.given.files, *(f.path for f in self.found), *(path for path, _ in self.beside)],
            [self.s.sql.qname(found.name) for found in objects],
            symbols,
            [str(table["qname"]) for table in tables],
            [key for key, _ in self.related[:4]],
        )
        return _without(page, self.ask.hidden, self.s.project) if self.ask.hidden else page

    def _say(self, kind: str, text: str) -> None:
        self.lines.append(Line(kind, text))

    def _head(self, text: str) -> None:
        self._say("head", text)

    def _known(self) -> list[Row]:
        """Section 1; the rows it shows."""
        done: list[Row] = []
        for key, meant in self._by_design():
            self._record(key, meant, 260, "MEANT TO BE SO, NOT A BUG: ")
            done.append(meant)
        for key, best in self.related:
            shared = self._shared_file(key)
            row = next((row for _, held, row in best if self._tells(held, row)), None)
            if not shared or row is None or any(_near(row, shown) for shown in done):
                continue
            done.append(row)
            self._record(key, row, 210, f"changed {shared}: ")
            if len(done) >= 4:
                break
        if not done:
            self._say("none", "- Nothing.")
        return done

    def _shared_file(self, key: str) -> str:
        """The first file below that the ticket changed; a ticket of none shares only words."""
        mine = {
            path
            for change in self.d.changes
            if key in (change["keys"] or [_ticket(change)])
            and len(change["files"]) <= self.s.limits.files_per_change
            for path in change["files"]
        }
        shared = [found.path for found in self.found if found.path in mine]
        hidden = _spelled(self.ask.hidden, self.s.project) if self.ask.hidden else None
        if not shared:
            return ""
        name = shared[0].rsplit("/", 1)[-1]
        return "the same code" if hidden and hidden.search(name) else name

    def _by_design(self) -> list[tuple[str, Row]]:
        """The best fact that says the reported behaviour is meant to be so."""
        shown = {key for key, _ in self.related}
        rows = self.d.rows(
            n for found in self.hits.values() for _, _, (k, n) in found if k in shown
        )
        need = max(2, 0.34 * len(self.words))
        for found in self.hits.values():
            for _, held, (key, number) in sorted(found, key=lambda one: -one[0]):
                if key in shown and rows[number].get("by_design") and len(held) >= need:
                    return [(key, rows[number])]
        return []

    def _tells(self, held: set[str], row: Row) -> bool:
        """The row holds enough of the question's rare words, and is a sentence, not a guess."""
        rare = {
            word: math.log(1 + self.d.row_count / (1 + self.d.spread(word)))
            for word in sorted(self.words)
        }
        if len(held) < min(2, len(self.words)):
            return False
        if sum(rare.get(word, 0) for word in sorted(held)) < 0.35 * sum(rare.values()):
            return False
        fact = self.s.patterns.fact_row.match(row["text"])
        guess = fact and self.s.patterns.guess.fullmatch(fact["basis"])
        return " | " not in self._text(row) and not guess

    def _text(self, row: Row) -> str:
        text = row.get("show", row["text"])
        fact = self.s.patterns.fact_row.match(text)
        return _BULLET.sub("", fact["fact"] if fact else text)

    def _record(self, key: str, row: Row, size: int, tag: str = "", kind: str = "known") -> None:
        is_doc = "/" in key
        text = cut(self._text(row), size)
        source = row["doc"] if row["doc"] and row["doc"] != key else key if is_doc else "the ticket"
        self.lines.append(
            Line(
                kind,
                text if is_doc else f"{key} {text}",
                tag,
                f"{self._trust(key, row)}; {source}",
                key,
            )
        )

    def _trust(self, key: str, row: Row) -> str:
        """Who confirmed it, when, where; and the last other ticket that changed its methods."""
        said = {label: says for label, says, _ in self.s.confirmed_by}
        who = said.get(row.get("proof", ""), "not known")
        small = [c for c in self.d.changes if len(c["files"]) <= self.s.limits.files_per_change]
        mine = [c for c in small if key in (c["keys"] or [_ticket(c)])]
        methods = {method for c in mine for method in c["methods"]}
        at = max((c["at"] for c in mine), default=_LONGEST)
        later = max(
            (
                c
                for c in small
                if c["at"] > at and key not in c["keys"] and methods & set(c["methods"])
            ),
            key=lambda c: c["at"],
            default=None,
        )
        region = "region not known" if row["region"] == "not stated" else row["region"]
        changed = f"; same code changed later by {_ticket(later)}" if later else ""
        return f"{row['date'] or 'date not known'}, {region}, confirmed by: {who}{changed}"

    def _on_this_code(self) -> bool:
        """Section 1 of a page with targets: the tickets that changed that code, and why each."""
        found = self._changed_the_same()
        rows: dict[str, list[Row]] = defaultdict(list)
        for row in self.d.rows_of(found):
            if " | " not in self._text(row):
                for key in {row["ticket"], *row["keys"]} & found.keys():
                    rows[key].append(row)
        told = list(found)[: self.s.limits.same_code]
        untold: dict[str, list[str]] = defaultdict(list)
        for key in told:
            if not rows[key]:
                untold[found[key]].append(key)
                continue
            best = max(rows[key], key=lambda row: (bool(row.get("by_design")), *self._value(row)))
            meant = "MEANT TO BE SO, NOT A BUG, " if best.get("by_design") else ""
            self._record(key, best, 210, f"{meant}{found[key]}: ", "same")
        if untold:
            each = (f"{', '.join(keys)} ({what})" for what, keys in untold.items())
            self._say("also", f"- With no description on record: {'; '.join(each)}")
        links: Counter[str] = Counter()
        for path in self.given.files[:3]:
            links.update(self._links(path))
        rest = [key for key in dict.fromkeys((*found, *links)) if key not in told]
        rest = [key for key in rest if key not in self.ask.skip]
        if rest:
            more = f" and {len(rest) - 8} more" if len(rest) > 8 else ""
            self._say(
                "also",
                "- Also on this code, by its fixes, comments, tests or "
                f"{self._records()}: {', '.join(rest[:8])}{more}",
            )
        for name in self.given.unknown:
            self._say("note", f"- {name}: no such file, method, table or SQL object on record.")
        if not told and not rest:
            self._say("none", "- No earlier ticket changed this code.")
        return bool(told or rest)

    def _value(self, row: Row) -> tuple[float, str]:
        return self._worth(row) * (1 + len(self.words & (row["T"] | row["H"]))), row["date"]

    def _changed_the_same(self) -> dict[str, str]:
        """``{ticket: what it changed}``: the same method, SQL object or table, then the same file.

        The newest comes first; the title's words decide only between two of one day.
        """
        given = self.given
        methods = {(file, name.lower()) for file, name in given.methods}
        tables = {name.lower() for name in given.tables}
        hidden = _spelled(self.ask.hidden, self.s.project) if self.ask.hidden else None
        best: dict[str, tuple[bool, str, int, str]] = {}
        for change in self.d.changes:
            names = [n for f, n in change["methods"] if (f, n.lower()) in methods]
            objects = sorted(given.objects.keys() & set(self.d.redefined.get(change["id"], ())))
            touched = sorted(tables & {table.lower() for table in change["tables"]})
            files = [file for file in given.files if file in change["files"]]
            if names:
                what, name = "changed the same method", names[0]
            elif objects:
                what, name = "changed the same SQL object", self.d.objects[objects[0]][0]
            elif touched:
                what, name = "used the same table", touched[0]
            elif files:
                what, name = "changed the same file", files[0].rsplit("/", 1)[-1]
            else:
                continue
            why = what if hidden and hidden.search(name) else f"{what} {name}"
            strong = bool(names or objects or touched)
            words = len(self.d.said.get(change["id"], ()))
            for key in change["keys"] or [_ticket(change)]:
                if key not in self.ask.skip:
                    best[key] = max(
                        best.get(key, (False, "", 0, "")), (strong, change["at"][:10], words, why)
                    )
        ordered = sorted(best, key=lambda key: best[key][:3], reverse=True)
        return {key: best[key][3] for key in ordered}

    def _records(self) -> str:
        return " or ".join(self.s.record_dirs) or "records"

    def _links(self, path: str) -> Counter[str]:
        """Tickets of one file: its changes, its own comments, the tests and records naming it."""
        commit = self.ask.commit or HEAD
        out = Counter(key for c in self.d.changes if path in c["files"] for key in c["keys"])
        for content in blobs(
            self.s.root, [*files_at(self.s.root, [path], commit).values()]
        ).values():
            out.update(sorted(set(self._keys(content.decode("utf-8", "replace")))))
        dirs = [*self.s.record_dirs, *self.s.test_dirs]
        if dirs:
            name = path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
            listed = answered(
                gitutil.files_naming(
                    self.s.root, name, revision=commit, timeout=GIT_TIMEOUT_S, dirs=dirs
                ),
                f"search {', '.join(dirs)}",
            )
            loose = re.compile(rf"{re.escape(self.s.project)}[-_]?(\d+)", re.I)
            numbers = dict.fromkeys(n for line in listed for n in loose.findall(line))
            out.update(f"{self.s.project}-{number}" for number in numbers)  # one sign per ticket
        return out

    def _keys(self, text: str) -> list[str]:
        found = self.s.ticket_key.finditer(text)
        return [match[1] if match.re.groups else match[0] for match in found]

    # ---- section 2

    def _rules(self, near: Sequence[str]) -> int:
        """The repo's own rules on this code; none for a page of the past."""
        if self.ask.commit or not near or not self.s.rules_file:
            return 0
        whole = {path for path in near if path not in {file for file, _ in self.given.methods}}
        hits = [rule for rule in _read_rules(self.s) if self._rule_applies(rule, whole)]
        for rule in hits[:2]:
            self._say("rule", f"- {cut(rule['id'] + ': ' + rule['title'], 190)}")
        if hits and self.s.rules_command:
            which = "this rule" if len(hits) == 1 else f"all {len(hits)} rules"
            command = self.s.rules_command.replace("{files}", " ".join(near))
            self._say("rule", f"- Both sides of {which}: {command}")
        return len(hits)

    def _rule_applies(self, rule: dict[str, Any], whole: Collection[str]) -> bool:
        tables = {self.s.sql.qname(table).lower() for table in self.given.tables}
        files = {_bare(path) for path in whole}
        methods = {(_bare(path), method.lower()) for path, method in self.given.methods}
        for target in rule["targets"]:
            name = target.lower()
            if name in tables:
                return True
            owner, _, method = name.strip("\\").replace("\\", "/").partition("::")
            if _bare(owner) in files or (_bare(owner), method) in methods:
                return True
        return False

    def _breaks(self, near: Sequence[str]) -> int:
        """Changes that repaired what an earlier change broke in these files."""
        found = []
        for change in self.d.changes:
            request = self.d.requests.get(change["request"])
            path = next((path for path in near if path in change["files"]), None)
            small = len(change["files"]) <= self.s.limits.files_per_change
            if request and request["broke"] and path and small:
                shared = len(self.words & self.s.words.of(request["title"]))
                found.append((shared, path in self.given.files, change["at"], path, request))
        shown = 0
        for shared, was_given, _, path, request in sorted(
            found, key=lambda one: one[:3], reverse=True
        )[:2]:
            if shared or was_given:
                broke = ", ".join(f"PR #{number}" for number in request["broke"][:2])
                title = cut(_COMMIT_PREFIX.sub("", request["title"]), 120)
                self._say(
                    "break",
                    f"- Broken before: {path.rsplit('/', 1)[-1]} by {broke}, "
                    f"repaired in PR #{request['number']}: {title}",
                )
                shown += 1
        return shown

    # ---- sections 3 to 5

    def _look(
        self, objects: list[_Object], symbols: list[str], tables: list[dict[str, Any]]
    ) -> None:
        for found in self.found:
            by = [*found.tickets[:1], *(["Grep"] if found.grep or not found.tickets else [])]
            self._say("file", f"- {found.path} ({', '.join(by)})")
        for path, by_file in self.beside:
            name = by_file.rsplit("/", 1)[-1]
            self._say("beside", f"- {path} (linked to {name} in the code)")
        if not self.found and not self.given.files:
            self._say(
                "file", "- No file on record or by Grep. Start from the screen named in the ticket."
            )
        if objects:
            self._say(
                "sql",
                "SQL (a later migration may hold the newer text; "
                f"Grep the name in {self.s.sql.search_dir}/):",
            )
            for one in objects:
                by = [
                    *([one.ticket] if one.ticket else []),
                    *(["Grep"] if one.grep or not one.ticket else []),
                ]
                self._say("sql", f"- {self.s.sql.qname(one.name)}: {one.path} ({', '.join(by)})")
        if symbols:
            self._say(
                "advice",
                "Names from past fixes, the most shared first. Pick the one you will change:",
            )
            for name in symbols:
                self._say("symbol", f"- {name}")
            routes = (
                f"; Grep each action it finds in {self.s.routes_dir}/" if self.s.routes_dir else ""
            )
            self._say(
                "advice",
                "Then run: read_symbol(qname); find_callers(qname, depth=6, exclude_tests=true, "
                f'detail_level="minimal"), all pages{routes}',
            )
        if tables:
            self._say(
                "advice",
                f"Tables: {', '.join(table['qname'] for table in tables)}. "
                'find_references(qname, kinds=["WRITES","DELETES"]), then ["READS"], '
                f"then Grep the name in {', '.join(f'{folder}/' for folder in self.s.code_dirs)}",
            )
            for table in tables:
                if table["writer_count"] > _MANY_WRITERS:
                    self._say(
                        "advice",
                        f"{table['writer_count']} objects write {table['qname']}. Each one once, "
                        f"with its newest file: code-atlas query --table-uses={table['qname']}",
                    )
        if symbols or tables:
            self._say(
                "advice", "For every caller, reader and writer found: what changes for this one?"
            )
        tests = self._tests()
        if tests:
            self._say("tests", f"- Tests: {', '.join(tests[:2])}")

    def _tests(self) -> list[str]:
        """Tests that changed with a file and carry its name, newest change first."""
        newest = sorted(self.d.changes, key=lambda change: change["at"], reverse=True)
        out = []
        for found in self.found[:3]:
            name = found.path.rsplit("/", 1)[-1].split(".")[0].lower()
            for change in newest:
                if found.path in change["files"] and change["id"] in self.d.said:
                    out += [test for test in change["tests"] if name in test.lower()]
        return list(dict.fromkeys(out))

    def _question(self) -> None:
        """The repo's own question for a change that can refuse someone."""
        title = self.ask.title
        if not self.s.question or not (self.ask.refuses or self.s.patterns.refuses.search(title)):
            return
        rule = cut(title, 110) if self.ask.refuses and title else "<the rule you plan>."
        rule = re.sub(r"^\s*(new rule:\s*)?refuse when\s*", "", rule).strip()
        files = self.given.files[:1] or [found.path for found in self.found[:1]] or ["<file>"]
        self._head("4. WHO COULD LOSE ACCESS")
        text = self.s.question.replace("{rule}", rule if rule[-1] in ".…" else f"{rule}.")
        self._say("question", text.replace("{files}", " ".join(files)))

    def _not_found(self, nothing: bool, ruled: bool) -> None:
        words = self.s.words
        spaces = ("docs", "tickets")
        missing = [
            name
            for name in dict.fromkeys(_NAME.findall(self.ask.title))
            if (parts := words.of(name))
            and not any(self.d.post(space, part) for part in parts for space in spaces)
        ]
        if not self.ask.title:
            text = "no title was given. "
        elif missing:
            text = f"{', '.join(missing)}. "
        elif nothing:
            text = "nothing on these keywords. "
        else:
            text = "every keyword is on record somewhere. "
        rule = "" if ruled else _NO_RULE
        self._head(f"5. NOT FOUND: {text}{rule}Stop asking here; go to the code.")


def grepped(
    settings: Settings, held: dict[str, list[str]], words: Sequence[str], most: int = 100
) -> list[str]:
    """The files that hold the most of the words, a rare word and one in the path counting more."""
    score: dict[str, float] = defaultdict(float)
    for word in words:
        files = [f for f in held[word] if not settings.patterns.never_suggest.search(f)]
        for path in files:
            score[path] += math.log(1 + _FILES / (1 + len(files))) * (1 + (word in path.lower()))
    return sorted(score, key=lambda path: (-score[path], path))[:most]


def _spelled(hidden: Iterable[str], project: str) -> re.Pattern[str]:
    """Finds a hidden key, however a file name spells it."""
    spelled = []
    for key in sorted(hidden):
        lead, dash, number = key.rpartition("-")
        name = re.escape(lead if dash else project)
        spelled.append(rf"{name}[-_ ]?{number}" if dash else rf"#{re.escape(key)}")
    return re.compile(rf"(?<![^\W_])(?:{'|'.join(spelled)})(?!\d)", re.I)


def _without(page: Page, hidden: Iterable[str], project: str) -> Page:
    """The page less every line and name that holds a hidden key."""
    seen = _spelled(hidden, project)
    lists = {
        name: [one for one in kept if not seen.search(one)] for name, kept in page.as_dict().items()
    }
    return Page([line for line in page.lines if not seen.search(str(line))], **lists)


def _ticket(change: dict[str, Any]) -> str:
    if change["keys"]:
        return str(change["keys"][0])
    return f"PR #{change['request']}" if change["request"] else f"commit {change['id'][:10]}"


def _near(one: Row, other: Row) -> bool:
    """The two rows say almost the same words."""
    return len(one["T"] & other["T"]) > 0.8 * min(len(one["T"]), len(other["T"]))


def _bare(path: str) -> str:
    """A path or a class name as rules compare them: lower case, no file ending."""
    folder, slash, name = path.lower().rpartition("/")
    return f"{folder}{slash}{name.rsplit('.', 1)[0]}"


def _read_rules(settings: Settings) -> list[dict[str, Any]]:
    try:
        text = read_text(settings.root, settings.root / settings.rules_file)
        rules = [json.loads(line) for line in text.split("\n") if line.strip()]
    except (UnsafeRead, OSError, ValueError) as error:
        raise BriefingError(f"{settings.rules_file} cannot be read: {error}") from error
    if not rules or not all({"id", "title", "targets"} <= rule.keys() for rule in rules):
        raise BriefingError(f"{settings.rules_file}: each line needs id, title and targets")
    return rules


def fit(page: Page, most: int) -> str:
    """The page as text, at most ``most`` characters."""
    return "\n".join(map(str, fitted(page, most)))


def fitted(page: Page, most: int) -> list[Line]:
    """The lines that fit. Past tickets get shorter first, then lose lines; then tests, breaks."""
    lines = list(page.lines)

    def big() -> bool:
        return len("\n".join(map(str, lines)).replace(_NO_RULE, "")) > most

    def last(kind: str) -> int | None:
        return max((n for n, line in enumerate(lines) if line.kind == kind), default=None)

    def known() -> list[int]:
        return [
            n
            for n, line in enumerate(lines)
            if line.kind in ("known", "also", "none") and n < rules()
        ]

    def rules() -> int:
        return [n for n, line in enumerate(lines) if line.kind == "head"][1]

    def same() -> int:
        return sum(line.kind == "same" for line in lines)

    for size in (170, 130):
        if big():
            lines = [
                _shorter(line, size) if line.kind in ("known", "same") else line for line in lines
            ]
    while big():
        first, test, broken = known(), last("tests"), last("break")
        beside = last("beside")
        symbols = [n for n, line in enumerate(lines) if line.kind == "symbol"]
        if len(first) > (0 if same() else 2):
            lines.pop(first[-1])
        elif test is not None:
            lines.pop(test)
        elif broken is not None:
            lines.pop(broken)
        elif len(first) > (0 if same() else 1):
            lines.pop(first[-1])
        elif beside is not None:
            lines.pop(beside)
        elif len(symbols) > 3:
            lines.pop(symbols[-1])
        elif (weak := last("same")) is not None and same() > 1:
            lines.pop(weak)
        else:
            break
    return lines


def _shorter(line: Line, size: int) -> Line:
    """The line's text cut to ``size`` characters after its first word, the ticket's key."""
    lead, space, rest = line.text.partition(" ")
    return replace(line, text=f"{lead}{space}{cut(rest, size)}") if space else line
