"""The word index of the briefing: a page reads only the rows that hold a word of its question.

``Index.open`` builds the file when the data or the word settings changed. Its input is four files
in the briefing's data folder, all written by ``brief-build``; a missing or empty one raises.
"""

from __future__ import annotations

import array
import hashlib
import json
import math
import re
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Sequence
from pathlib import Path
from typing import Any

from code_atlas.containment import safe_write
from wiki_kit.briefing.repo import BriefingError
from wiki_kit.briefing.settings import Settings
from wiki_kit.briefing.words import Words, fuse

ROWS, CHANGES, REQUESTS, SQL = "rows.ndjson", "changes.ndjson", "requests.ndjson", "sql.json"
FORMAT = 1
_K1, _B = 1.2, 0.75
_IN_ONE_QUERY = 900
_FOLDERS = re.compile(r"[/_.\-]")
_ENDING = re.compile(r"\.\w+$")

# (key of the document or ticket, its words, the words of its headings)
Unit = tuple[str, Counter[str], Counter[str]]
# (score, the question's words it holds, (key, row number))
Hit = tuple[float, set[str], tuple[str, int]]


def _read(folder: Path, name: str) -> str:
    try:
        text = (folder / name).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise BriefingError(f"{name} cannot be read: run code-atlas-wiki brief-build") from error
    if not text.strip():
        raise BriefingError(f"{name} is empty: run code-atlas-wiki brief-build")
    return text


def read_lines(folder: Path, name: str) -> list[dict[str, Any]]:
    try:
        return [json.loads(line) for line in _read(folder, name).split("\n") if line.strip()]
    except ValueError as error:
        raise BriefingError(f"{name} is not JSON lines: {error}") from error


def says_nothing(row: dict[str, Any], settings: Settings) -> bool:
    """A row of a check table says that a check ran, not how the product works."""
    if row["src"] != "docs" or " | " not in row["text"]:
        return False
    cells = [re.sub(r"\([^)]*\)", "", cell) for cell in row["text"].split(" | ")]
    known = settings.patterns
    return bool(
        known.empty_rows.search(f"{row['head']}\n{row['text']}")
        or all(known.empty_cell.fullmatch(cell) for cell in cells[1:])
    )


class _Prepared:
    """The data as units of words: what each document, ticket, file and SQL object says."""

    def __init__(self, settings: Settings) -> None:
        folder, words = settings.data, settings.words
        self.words = words
        self.changes = read_lines(folder, CHANGES)
        asked = read_lines(folder, REQUESTS) if settings.requests else []
        self.requests = {row["number"]: row for row in asked}
        self.sql = json.loads(_read(folder, SQL))
        self.rows = [r for r in read_lines(folder, ROWS) if not says_nothing(r, settings)]
        self.rows += [self._request_row(r) for r in self.requests.values() if not r["hidden"]]
        self.docs = [row for row in self.rows if row["src"] == "docs"]
        self.tickets = [row for row in self.rows if row["src"] != "docs"]
        self.held = {id(row): Counter(words.listed(row["text"])) for row in self.rows}
        self._changes_as_words(settings)

    @staticmethod
    def _request_row(request: dict[str, Any]) -> dict[str, Any]:
        said = (request["ticket_title"], request["summary"], request["cause"])
        text = ". ".join(part for part in said if part)
        return {
            "src": "request",
            "doc": f"PR #{request['number']}",
            "ticket": (request["keys"] or [""])[0],
            "keys": request["keys"],
            "date": request["at"][:10],
            "region": request["region"],
            "title": request["title"],
            "head": "",
            "text": text,
            "show": request["summary"] or text,
        }

    def row_units(self, rows: Sequence[dict[str, Any]]) -> list[Unit]:
        listed = self.words.listed
        return [
            (_key(row), self.held[id(row)], Counter(listed(row["head"]) + listed(row["title"])))
            for row in rows
        ]

    def whole_documents(self) -> list[Unit]:
        """Each document as one unit; its title counts once."""
        out: dict[str, Unit] = {}
        for row in self.docs:
            if row["doc"] not in out:
                title = Counter(self.words.listed(row["title"]))
                out[row["doc"]] = (row["doc"], Counter(), title)
            _, text, heads = out[row["doc"]]
            text.update(self.held[id(row)])
            heads.update(self.words.listed(row["head"]))
        return list(out.values())

    def _changes_as_words(self, settings: Settings) -> None:
        """Every file and SQL object as the sum of what the tickets that changed it said."""
        listed = self.words.listed
        files: dict[str, Counter[str]] = defaultdict(Counter)
        self.said: dict[str, Counter[str]] = {}
        for change in self.changes:
            if len(change["files"]) > settings.limits.files_per_change:
                continue
            request = self.requests.get(change["request"], {})
            text = " ".join(
                (change["title"], request.get("ticket_title", ""), request.get("summary", ""))
            )
            said = Counter(listed(settings.ticket_key.sub("", text)))
            self.said[change["id"]] = said
            for path in dict.fromkeys(change["files"]):
                if not settings.patterns.never_suggest.search(path):
                    files[path].update(said)
        self.files: list[Unit] = [
            (
                path,
                said,
                Counter(listed(_ENDING.sub("", path.rsplit("/", 1)[-1])))
                + Counter(listed(_FOLDERS.sub(" ", path))),
            )
            for path, said in files.items()
        ]
        facts: dict[str, Counter[str]] = defaultdict(Counter)
        for row in self.rows:
            if row["src"] == "fact" and row["ticket"]:
                facts[row["ticket"]].update(self.held[id(row)])
        objects: dict[str, Counter[str]] = defaultdict(Counter)
        for change in self.changes:
            for name in self.sql["changes"].get(change["id"], ()):
                objects[name].update(self.said.get(change["id"], {}))
                for ticket in change["keys"]:
                    if ticket in facts:
                        objects[name].update(facts[ticket])
        shown = self.sql["objects"]
        self.objects: list[Unit] = [
            (name, said, Counter(listed(shown[name][0].replace("_", " "))))
            for name, said in objects.items()
        ]


def _key(row: dict[str, Any]) -> str:
    if row["src"] == "docs":
        return str(row["doc"])
    return str(row["ticket"] or row["doc"] or row.get("id", ""))


def _packed(numbers: Iterable[int]) -> bytes:
    return array.array("I", numbers).tobytes()


def _write(root: Path, path: Path, data: _Prepared) -> None:
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(
            "CREATE TABLE post (space TEXT, word TEXT, held BLOB, PRIMARY KEY (space, word))"
            " WITHOUT ROWID;"
            "CREATE TABLE row (number INTEGER PRIMARY KEY, body TEXT);"
            "CREATE TABLE ticket (key TEXT, number INTEGER);"
            "CREATE TABLE meta (name TEXT PRIMARY KEY, body TEXT);"
        )

        def meta(name: str, value: Any) -> None:
            db.execute("INSERT INTO meta VALUES (?, ?)", (name, json.dumps(value)))

        def space(name: str, units: Sequence[Unit]) -> None:
            holders: dict[str, tuple[list[int], list[int]]] = defaultdict(lambda: ([], []))
            for number, (_, text, heads) in enumerate(units):
                for word in text.keys() | heads.keys():
                    holders[word][0].append(number)
                    holders[word][1].append(text[word] + heads[word])
            db.executemany(
                "INSERT INTO post VALUES (?, ?, ?)",
                ((name, word, _packed(at + often)) for word, (at, often) in holders.items()),
            )
            sizes = [sum(text.values()) + 1 for _, text, _ in units]
            meta(name, [[unit[0] for unit in units], sizes])

        space("docs", data.row_units(data.docs))
        space("tickets", data.row_units(data.tickets))
        space("whole", data.whole_documents())
        space("file", data.files)
        space("sql", data.objects)
        space("said", [(name, said, Counter()) for name, said in data.said.items()])
        ordered = [*data.docs, *data.tickets]
        number = {id(row): n for n, row in enumerate(ordered)}
        meta("row keys", [[row["region"], row["keys"]] for row in ordered])
        meta("order", [number[id(row)] for row in data.rows])
        for n, row in enumerate(ordered):
            db.execute("INSERT INTO row VALUES (?, ?)", (n, json.dumps(row)))
            keys = sorted({key for key in (row["ticket"], *row["keys"]) if key})
            db.executemany("INSERT INTO ticket VALUES (?, ?)", ((key, n) for key in keys))
        meta("changes", data.changes)
        meta("requests", list(data.requests.values()))
        meta("sql data", data.sql)
        proof: dict[str, str] = {}
        for row in data.rows:
            if row["src"] == "fact" and row.get("proof") and row["ticket"]:
                proof.setdefault(row["ticket"], row["proof"])
        meta("proof", proof)
        db.execute("CREATE INDEX by_ticket ON ticket (key)")
        db.commit()
        safe_write(path, db.serialize(), root=root)
    finally:
        db.close()


def inputs(settings: Settings) -> tuple[str, ...]:
    """The files a page needs; the pull requests only where the config names their export."""
    return (ROWS, CHANGES, *((REQUESTS,) if settings.requests else ()), SQL)


def _name(settings: Settings) -> str:
    """The index file's name: a hash of the data and of every setting that decides a word."""
    words, known = settings.words, settings.patterns
    seal = hashlib.sha256()
    parts = (
        FORMAT,
        sorted(words.common),
        words.wide_stems,
        settings.ticket_key.pattern,
        settings.limits.files_per_change,
        known.never_suggest.pattern,
        known.empty_rows.pattern,
        known.empty_cell.pattern,
    )
    seal.update(repr(parts).encode())
    for name in inputs(settings):
        try:
            seal.update(hashlib.sha256((settings.data / name).read_bytes()).digest())
        except OSError as error:
            raise BriefingError(
                f"{name} cannot be read: run code-atlas-wiki brief-build"
            ) from error
    return f"index-{seal.hexdigest()[:16]}.db"


class Row(dict[str, Any]):
    """A stored row; its words are split only when asked for."""

    words: Words

    def __missing__(self, key: str) -> Any:
        if key == "T":
            value = self.words.of(self["text"])
        elif key == "H":
            value = self.words.of(f"{self['title']} {self['head']}") - self["T"]
        else:
            raise KeyError(key)
        self[key] = value
        return value


class Index:
    """One opened index. Nothing here decides what is shown; ``page`` does."""

    def __init__(self, path: Path, settings: Settings) -> None:
        self.words = settings.words
        self.db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        self._memo: dict[Any, Any] = {}
        self._rows: dict[int, Row] = {}
        self.changes: list[dict[str, Any]] = self.meta("changes")
        self.requests = {row["number"]: row for row in self.meta("requests")}
        self.proof: dict[str, str] = self.meta("proof")
        self.objects: dict[str, list[str]] = self.meta("sql data")["objects"]
        self.redefined: dict[str, list[str]] = self.meta("sql data")["changes"]
        self.by_key: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for change in self.changes:
            change["methods"] = [tuple(method) for method in change["methods"]]
            for key in change["keys"] or [f"PR #{change['request']}"]:
                self.by_key[key].append(change)
        self.row_count = len(self.meta("row keys"))
        self.said: dict[str, set[str]] = {}

    @classmethod
    def open(cls, settings: Settings) -> Index:
        """The index of the data as it is now, built first when there is none."""
        path = settings.data / _name(settings)
        if not path.is_file():
            _write(settings.root, path, _Prepared(settings))
            for old in settings.data.glob("index-*.db"):
                if old != path:
                    try:
                        old.unlink()
                    except OSError:
                        continue  # still open in another process on Windows
        try:
            return cls(path, settings)
        except (sqlite3.Error, TypeError) as error:
            raise BriefingError(f"{path.name} cannot be read: {error}") from error

    def close(self) -> None:
        self.db.close()

    def meta(self, name: str) -> Any:
        if name not in self._memo:
            found = self.db.execute("SELECT body FROM meta WHERE name = ?", (name,)).fetchone()
            self._memo[name] = json.loads(found[0])
        return self._memo[name]

    def post(self, space: str, word: str) -> dict[int, int]:
        """``{unit: how often it holds the word}``."""
        key = (space, word)
        if key not in self._memo:
            found = self.db.execute(
                "SELECT held FROM post WHERE space = ? AND word = ?", key
            ).fetchone()
            numbers = array.array("I")
            numbers.frombytes(found[0] if found else b"")
            half = len(numbers) // 2
            self._memo[key] = dict(zip(numbers[:half], numbers[half:], strict=True))
        held: dict[int, int] = self._memo[key]
        return held

    def spread(self, word: str) -> int:
        """How many rows hold the word."""
        return len(self.post("docs", word)) + len(self.post("tickets", word))

    def bm25(
        self, space: str, question: Iterable[str], counted: Collection[int] | None = None
    ) -> list[tuple[float, set[str], int]]:
        """BM25 over the units that hold a word, in unit order; ``counted`` limits the units."""
        sizes: list[int] = self.meta(space)[1]
        total = (len(sizes) if counted is None else len(counted)) or 1
        long = sum(sizes) if counted is None else sum(sizes[unit] for unit in counted)
        average = long / total
        often: dict[int, dict[str, int]] = defaultdict(dict)
        for word in sorted(question):
            for unit, count in self.post(space, word).items():
                if counted is None or unit in counted:
                    often[unit][word] = count
        holders = Counter(word for held in often.values() for word in held)
        rare = {w: math.log(1 + (total - n + 0.5) / (n + 0.5)) for w, n in holders.items()}
        out = []
        for unit in sorted(often):
            held = often[unit]
            base = _K1 * (1 - _B + _B * sizes[unit] / average)
            score = sum(rare[w] * f * (_K1 + 1) / (f + base) for w, f in held.items())
            out.append((score, set(held), unit))
        return out

    def rows(self, numbers: Iterable[int]) -> dict[int, Row]:
        asked = list(numbers)
        need = [n for n in dict.fromkeys(asked) if n not in self._rows]
        for start in range(0, len(need), _IN_ONE_QUERY):
            part = need[start : start + _IN_ONE_QUERY]
            marks = ",".join("?" * len(part))
            for number, body in self.db.execute(
                f"SELECT number, body FROM row WHERE number IN ({marks})", part
            ):
                row = self._rows[number] = Row(json.loads(body))
                row.words = self.words
        return {n: self._rows[n] for n in asked}

    def rows_of(self, keys: Iterable[str]) -> list[Row]:
        """The rows of these tickets, in the order of the data."""
        numbers = {
            number
            for key in keys
            for (number,) in self.db.execute("SELECT number FROM ticket WHERE key = ?", (key,))
        }
        place = {number: at for at, number in enumerate(self.meta("order"))}
        rows = self.rows(numbers)
        return [rows[number] for number in sorted(numbers, key=place.__getitem__)]

    def rank(
        self, question: str, skip: Collection[str] = (), region: str = ""
    ) -> tuple[list[str], list[str], dict[str, list[Hit]], set[str]]:
        """Documents and tickets, best first; every scored row; the question's known words."""
        words = self.words.of(question)
        split = len(self.meta("docs")[0])
        counted: dict[str, set[int] | None] = {"docs": None, "tickets": None, "whole": None}
        if skip or region:
            kept = [
                number
                for number, (where, keys) in enumerate(self.meta("row keys"))
                if not set(keys) & set(skip) and _same_region(where, region)
            ]
            documents = {n for n in kept if n < split}
            counted["docs"] = documents
            counted["tickets"] = {n - split for n in kept if n >= split}
            names = {self.meta("docs")[0][n] for n in documents}
            counted["whole"] = {n for n, key in enumerate(self.meta("whole")[0]) if key in names}
        hits: dict[str, list[Hit]] = {}
        for space, first in (("docs", 0), ("tickets", split)):
            keys = self.meta(space)[0]
            hits[space] = [
                (score, held, (keys[unit], first + unit))
                for score, held, unit in self.bm25(space, words, counted[space])
            ]
        known = {word for found in hits.values() for _, held, _ in found for word in held}
        need = min(2, len(known))
        keys = self.meta("whole")[0]
        whole = [
            (score, held, (keys[unit], unit))
            for score, held, unit in self.bm25("whole", known, counted["whole"])
        ]
        return (
            fuse(_best(hits["docs"], need), _best(whole, need)),
            _best(hits["tickets"], need),
            hits,
            known,
        )

    def ask(self, question: Collection[str]) -> None:
        """Set ``said``: for each change, which words of the question it says."""
        names = self.meta("said")[0]
        self.said = {name: set() for name in names}
        for word in sorted(question):
            for unit in self.post("said", word):
                self.said[names[unit]].add(word)


def _same_region(row_region: str, asked: str) -> bool:
    """A row for every region, or of none on record, counts for the region asked."""
    return not asked or row_region in ("both", "not stated") or asked in row_region.split(", ")


def _best(hits: Iterable[Hit], need: int) -> list[str]:
    """Each key once, by its best unit that holds ``need`` words of the question."""
    top: dict[str, float] = {}
    for score, held, (key, _) in hits:
        if len(held) >= need and score > top.get(key, 0):
            top[key] = score
    return sorted(top, key=lambda key: (-top[key], key))
