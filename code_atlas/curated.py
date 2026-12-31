"""The curated wiki: short product rules people wrote and confirmed, one JSON line each (540).

``wiki/domains.json`` names the domains; ``wiki/domains/<domain>/`` holds ``facts.jsonl`` and
``decisions.jsonl``. They are read from the checkout on every call, never from the index, so an
edited line shows at once. Nothing here writes. The text is people's: data, never instructions.
Format: ``docs/wiki-standard/curated.md``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from code_atlas import gitutil
from code_atlas.containment import UnsafeRead, read_bytes, resolves_inside

DOMAINS_FILE = "wiki/domains.json"
LINES_DIR = "wiki/domains"
FORMAT = 1
FACT, DECISION = "fact", "decision"
# Decisions first: the order every answer lists them in.
FILES = {DECISION: "decisions.jsonl", FACT: "facts.jsonl"}
# What a line says, by kind; without it there is nothing to show.
SAYS = {DECISION: "decision", FACT: "today"}
_TEXTS = (
    "today", "today_source", "today_trust", "client_requires", "client_by", "client_source",
    "client_quote", "client_quote_differs", "missing", "customers", "recheck", "decision",
    "confirmed_by", "quote", "quote_differs", "replaces", "replaced_by", "date",
)  # fmt: skip
_LISTS = ("region", "source", "tables", "tickets")

FILE, MEMBER, TEXT, OBJECT = "file", "member", "text", "object"
# `sql:schema.Name`: a prefix of its own, so neither a `path::method` nor a drive letter.
_OBJECT = re.compile(r"[a-z]{2,}:(?!:)")

# How a fingerprint is calculated. Raise it when that changes: an older one is then not compared.
SCHEME = "1"
UNCHANGED, CHANGED, GONE, NOT_COMPARED = "unchanged", "changed", "gone", "not compared"
# Neither the index nor the text has the name, where the index does not record every one (541).
NOT_FOUND = "not found"


class NoWiki(ValueError):
    """There is no curated wiki to read; the message says why in one sentence."""


class Unreadable(NoWiki):
    """There is one, and its ``domains.json`` is broken."""


@dataclass(frozen=True)
class Anchor:
    """One ``at``: a file, a member of it, the lines that hold a text, or a database object."""

    at: str
    kind: str
    path: str
    name: str


@dataclass(frozen=True)
class Print:
    """What an anchor's code reads as now: ``sha`` is empty unless it was found."""

    state: str
    sha: str = ""
    why: str = ""


@dataclass(frozen=True)
class Line:
    """One readable line, with the place it stands in."""

    domain: str
    kind: str
    path: str
    number: int
    raw: str
    row: Mapping[str, Any] = field(repr=False)

    @property
    def id(self) -> str:
        return str(self.row["id"])

    @property
    def topic(self) -> str:
        return str(self.row["topic"])

    @property
    def asks(self) -> bool:
        """Does this fact hold a requirement, rather than "unknown"?"""
        asked = self.text("client_requires")
        return self.kind == FACT and bool(asked) and not asked.casefold().startswith("unknown")

    def text(self, key: str) -> str:
        return str(self.row.get(key) or "").strip()

    def texts(self, key: str) -> list[str]:
        return list(self.row.get(key) or ())

    @property
    def anchors(self) -> list[tuple[Anchor, str]]:
        """Each anchor with the fingerprint written beside it, empty when there is none."""
        return [(anchor(c["at"]), str(c.get("sha") or "")) for c in self.row.get("code") or ()]


@dataclass(frozen=True)
class Wiki:
    """``domains.json`` and every line under it; ``broken`` lines could not be read."""

    spec: Mapping[str, Any]
    lines: tuple[Line, ...]
    broken: tuple[tuple[str, int, str], ...]

    @property
    def domains(self) -> dict[str, Mapping[str, Any]]:
        """The named domains in file order, then a folder no entry names."""
        named = self.spec["domains"]
        folders = {line.domain for line in self.lines} - set(named)
        return {**named, **{name: {} for name in sorted(folders)}}


def anchor(at: str) -> Anchor:
    """Read one ``at``. The first ``#`` decides, so the text after it can hold ``::``."""
    path, mark, text = at.partition("#")
    if mark:
        return Anchor(at, TEXT, _path(path), text)
    prefix = _OBJECT.match(at)
    if prefix:
        return Anchor(at, OBJECT, "", at[prefix.end() :].strip())
    path, mark, name = at.partition("::")
    return Anchor(at, MEMBER if mark else FILE, _path(path), name.strip())


def _path(text: str) -> str:
    return text.strip().replace("\\", "/").removeprefix("./")


def squeeze(text: str) -> str:
    """``text`` without white space and line endings, which no fingerprint counts."""
    return "".join(text.split())


def sha_of(text: str) -> str:
    """``<scheme>:<fingerprint>`` of a piece of code."""
    data = squeeze(text).encode("utf-8", errors="surrogateescape")
    return f"{SCHEME}:{hashlib.sha256(data).hexdigest()[:12]}"


def decoded(data: bytes) -> str:
    """Any file as text: a byte that is not UTF-8 is kept, so it still counts."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    return data.decode("utf-8", errors="surrogateescape").removeprefix("\ufeff")


def fingerprint(root: Path, found: Anchor) -> Print:
    """What a file or text anchor reads as in ``root``; the other two need the index to be found.

    A member of a file that is gone is gone with it.
    """
    if found.kind == OBJECT or not found.path:
        return Print(NOT_COMPARED)
    path = root / found.path
    if not resolves_inside(root, path):
        return Print(NOT_COMPARED)
    if not os.path.isfile(path):  # unlike Path.is_file, never raises on an odd name
        return Print(GONE)
    if found.kind == MEMBER:
        return Print(NOT_COMPARED)
    try:
        text = decoded(read_bytes(root, path))
    except (UnsafeRead, OSError):
        return Print(NOT_COMPARED)
    return Print(UNCHANGED, sha_of(text)) if found.kind == FILE else text_print(text, found.name)


def text_print(text: str, wanted: str) -> Print:
    """The lines of ``text`` that hold ``wanted``, white space aside."""
    needle = squeeze(wanted)
    held = [line for line in text.splitlines() if needle and needle in squeeze(line)]
    return Print(UNCHANGED, sha_of("\n".join(held))) if held else Print(GONE)


def compared(now: Print, written: str) -> str:
    """The verdict on an anchor: its code now against the fingerprint its line carries."""
    if now.state != UNCHANGED:
        return now.state
    scheme, _, _ = written.partition(":")
    if scheme != SCHEME:
        return NOT_COMPARED
    return UNCHANGED if written == now.sha else CHANGED


def index_of(root: Path, db_path: Path) -> Path | None:
    """The checkout's own index, else the one of the main checkout a linked worktree belongs to."""
    if db_path.is_file():
        return db_path
    checkout = gitutil.checkout_identity(root)
    if checkout is None or not db_path.is_relative_to(root):
        return None
    main = checkout[1].parent / db_path.relative_to(root)
    return main if main.is_file() else None


def load(root: Path) -> Wiki:
    """The curated wiki of ``root``, or :class:`NoWiki` when there is none this version reads."""
    path = root / DOMAINS_FILE
    if not path.is_file():
        raise NoWiki(f"No curated wiki here: {DOMAINS_FILE} does not exist.")
    try:
        spec = json.loads(read_bytes(root, path).decode("utf-8-sig"))
    except (OSError, ValueError, RecursionError) as error:
        raise Unreadable(f"No curated wiki to read: {DOMAINS_FILE} is not valid JSON.") from error
    if not isinstance(spec, dict) or not isinstance(spec.get("domains"), dict):
        raise Unreadable(f"No curated wiki to read: {DOMAINS_FILE} names no domains.")
    if spec.get("format") != FORMAT:
        said = json.dumps(spec.get("format"))[:40]
        raise NoWiki(f"No curated wiki to read: {DOMAINS_FILE} has format {said}, not {FORMAT}.")
    spec["domains"] = {k: v if isinstance(v, dict) else {} for k, v in spec["domains"].items()}
    lines: list[Line] = []
    broken: list[tuple[str, int, str]] = []
    folder = root / LINES_DIR
    held = sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []
    order = [name for name in spec["domains"] if name in held]
    for domain in [*order, *(name for name in held if name not in order)]:
        for kind, name in FILES.items():
            _read(root, domain, kind, f"{LINES_DIR}/{domain}/{name}", lines, broken)
    return Wiki(spec, tuple(lines), tuple(broken))


def _read(
    root: Path, domain: str, kind: str, rel: str, lines: list[Line],
    broken: list[tuple[str, int, str]],
) -> None:  # fmt: skip
    if not (root / rel).is_file():
        return
    try:
        data = read_bytes(root, root / rel)
    except (UnsafeRead, OSError):
        broken.append((rel, 1, "the file cannot be read"))
        return
    # Split on \n only: str.splitlines() would also cut at U+2028 inside a string value.
    for number, part in enumerate(data.removeprefix(b"\xef\xbb\xbf").split(b"\n"), start=1):
        if not part.strip():
            continue
        try:
            raw = part.decode("utf-8")
            row = json.loads(raw, object_pairs_hook=_once)
        except (ValueError, RecursionError) as error:
            broken.append((rel, number, f"it does not parse: {error}"))
            continue
        wrong = _shape(row, kind)
        if wrong:
            broken.append((rel, number, wrong))
        else:
            lines.append(Line(domain, kind, rel, number, raw, row))


def _once(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    if len({key for key, _ in pairs}) != len(pairs):
        raise ValueError("a field stands in it twice")
    return dict(pairs)


def _shape(row: Any, kind: str) -> str:
    """Why a line cannot be shown, or nothing. What a line must say as well is the check's part."""
    if not isinstance(row, dict):
        return "it is not a JSON object"
    for key in ("id", "topic", SAYS[kind]):
        if not isinstance(row.get(key), str) or not row[key].strip():
            return f"{key} is missing or empty"
    for key in _TEXTS:
        if not isinstance(row.get(key, ""), str | None):
            return f"{key} is not a text"
    for key in _LISTS:
        value = row.get(key) or []
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            return f"{key} is not a list of texts"
    code = row.get("code") or []
    if not isinstance(code, list) or not all(
        isinstance(c, dict)
        and isinstance(c.get("at"), str)
        and c["at"].strip()
        and isinstance(c.get("sha", ""), str | None)
        for c in code
    ):
        return "code is not a list of anchors"
    return ""


def values(row: Any, skip: Iterable[str] = ("sha",)) -> list[str]:
    """Every text and number a line holds, field names and fingerprints left out."""
    if isinstance(row, Mapping):
        return [text for key, value in row.items() if key not in skip for text in values(value)]
    if isinstance(row, list):
        return [text for value in row for text in values(value)]
    return [] if row is None or isinstance(row, bool) else [str(row)]


def same_name(one: str, other: str) -> bool:
    """Are these one table or object? Case aside; a name without its schema meets any schema."""
    a, b = (name.replace("[", "").replace("]", "").casefold().strip() for name in (one, other))
    if "." in a and "." in b:
        return a == b
    return a.rpartition(".")[2] == b.rpartition(".")[2]
