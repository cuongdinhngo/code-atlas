"""What the code behind each curated anchor reads as now (541).

A file or a text is read here. A method or a database object is placed by the graph query, else by
its written form (``written.py``). The answers are kept beside the index, keyed by the files they
came from (time and size), so a second run asks the index nothing.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from code_atlas import contract, curated, gitutil
from code_atlas.config import ConfigError, load_config
from code_atlas.containment import read_bytes, safe_write
from code_atlas.curated import GONE, MEMBER, NOT_COMPARED, NOT_FOUND, OBJECT, Anchor, Print
from wiki_kit import graph, written

CACHE = "curated.json"
NO_INDEX = "there is no index; run code-atlas-build"
_KEPT = 20_000
# Files whose every method the index records: only there is a missing one an error.
_COMPLETE = (".php",)


@dataclass(frozen=True)
class Prints:
    """By ``at`` its print, and by table name whether code-atlas knows it (None: cannot say)."""

    at: dict[str, Print]
    tables: dict[str, bool | None] = field(default_factory=dict)


def of(
    root: Path, anchors: Sequence[Anchor], tables: Sequence[str] = (), unwritten: bool = False
) -> Prints:
    """The print of every anchor, with one question to the index for all that need one.

    ``unwritten``: the caller has read the SQL files, and none creates one of the objects.
    """
    index = _index(root)
    cache = _Cache(root, index) if index is not None else None
    now: dict[str, Print] = {}
    keys: dict[str, str] = {}
    fresh: dict[str, Print] = {}
    left: list[Anchor] = []
    kept: dict[Anchor, tuple[str, Print | None]] = {}
    for found in dict.fromkeys(anchors):
        key = cache.key(found) if cache else ""
        held = cache.print(key) or cache.print(cache.miss(key)) if cache else None
        kept[found] = key, held
    unread = {
        found.path for found, (_, held) in kept.items()
        if held is None and found.path and os.path.isfile(root / found.path)
    }  # fmt: skip
    if len(unread) > 1:  # a first open can be slow: what follows opens them one by one
        for _ in written.texts_of(root, sorted(unread)):
            pass
    for found, (key, held) in kept.items():
        if held is None:
            held = curated.fingerprint(root, found)
            placed = found.kind == OBJECT or (found.kind == MEMBER and found.path)
            if held.state == NOT_COMPARED and placed:
                left.append(found)
            keys[found.at], fresh[found.at] = key, held
        now[found.at] = held
    names = list(dict.fromkeys(tables))
    known = {name: cache.known(cache.tree(f"table {name}")) if cache else None for name in names}
    unasked = [name for name in names if known[name] is None]
    if cache is None:
        return Prints(now | {found.at: Print(NOT_COMPARED, why=NO_INDEX) for found in left}, known)
    if left or unasked:
        asks = [*map(_ask, left), *({"table": name} for name in unasked)]
        try:
            answers = graph.curated_code(root, asks)
        except graph.AnchorError as error:
            fresh |= {found.at: Print(NOT_COMPARED, why=str(error)) for found in left}
        else:
            fresh |= read(root, zip(left, answers, strict=False), unwritten=unwritten)
            told = zip(unasked, answers[len(left) :], strict=True)
            known |= {name: answer.get("known") for name, answer in told}
    cache.keep(
        {
            keys[at] if p.state == curated.UNCHANGED else cache.miss(keys[at]): [p.state, p.sha]
            for at, p in fresh.items()
            if p.state != NOT_COMPARED
        }
        | {cache.tree(f"table {n}"): known[n] for n in unasked if known[n] is not None}
    )
    return Prints(now | fresh, known)


def _index(root: Path) -> Path | None:
    try:
        return curated.index_of(root, load_config(root, os.environ).db_path)
    except ConfigError:
        return None


def _ask(found: Anchor) -> dict[str, str]:
    """The question for ``found``; for an SQL object, with the form of what makes it (555)."""
    made = found.kind == OBJECT and found.at.startswith("sql:")
    return {"at": found.at} | ({"form": written.MAKES} if made else {})


def read(
    root: Path,
    answered: Iterable[tuple[Anchor, Mapping[str, Any]]],
    old: written.Old | None = None,
    unwritten: bool = False,
) -> dict[str, Print]:
    """By ``at``, the print the graph query gives; what it does not hold is looked for in the text.

    ``old`` holds the files as they were at an earlier commit, for its answer (543).
    """
    out: dict[str, Print] = {}
    unheld: dict[str, str] = {}
    for found, answer in answered:
        if found.kind == OBJECT and answer.get("state") == "none":
            unheld[found.at] = found.name
        else:
            out[found.at] = _read(root, found, answer, old)
    if unwritten:
        return out | dict.fromkeys(unheld, Print(NOT_FOUND))
    texts = written.object_prints(root, unheld.values(), old)
    return out | {at: texts[name] for at, name in unheld.items()}


def _read(root: Path, found: Anchor, answer: Mapping[str, Any], old: written.Old | None) -> Print:
    if answer.get("state") == "found":
        return Print(curated.UNCHANGED, str(answer["sha"]))
    if answer.get("state") != "none":
        return Print(NOT_COMPARED, why=str(answer.get("why") or "the index gave no answer"))
    complete = found.path.casefold().endswith(_COMPLETE)
    text = written.text_of(root, found.path, old) or ""
    held = written.member_print(text, found.name, assigned_only=complete)
    return held or Print(GONE if complete else NOT_FOUND)


def file_text(root: Path, path: str) -> str | None:
    return written.text_of(root, path)


class _Cache:
    """``curated.json`` beside the index, keyed by file times and sizes: a change asks again."""

    def __init__(self, root: Path, index: Path) -> None:
        self._root = root
        self._path = index.parent / CACHE
        self._version = f"{root} {_installed()} {contract.CONTRACT_VERSION} {curated.SCHEME}"
        self._index = index
        self._state: str | None = None
        self._held = self._load()

    def _load(self) -> dict[str, Any]:
        try:
            held = json.loads(read_bytes(self._path.parent, self._path))
        except (OSError, ValueError, RecursionError):
            return {}
        return held if isinstance(held, dict) else {}

    def _tree_state(self) -> str:
        """HEAD, the index, and each changed file; empty when git cannot say."""
        with ThreadPoolExecutor(3) as pool:
            asked = pool.submit(gitutil.head_commit, self._root)
            edited = pool.submit(gitutil.dirty_paths, self._root)
            new = gitutil.ls_untracked(self._root)
            head, dirty = asked.result(), edited.result()
        if head is None or dirty is None or new is None:
            return ""
        parts = [head, _stamp(self._index)]
        # The lines themselves move no definition: a renewed one must not empty the cache.
        changed = [p for p in (*dirty, *new) if not p.startswith(f"{curated.LINES_DIR}/")]
        parts += [f"{path} {_stamp(self._root / path)}" for path in changed]
        return "\n".join(parts)

    def key(self, found: Anchor) -> str:
        if found.kind == OBJECT:
            return self.tree(found.at)
        return self._digest(found.at, _stamp(self._root / found.path))

    def miss(self, key: str) -> str:
        """Where a name that was not found is kept: a new index may hold it."""
        return self._digest(key, _stamp(self._index)) if key else ""

    def tree(self, name: str) -> str:
        if self._state is None:
            self._state = self._tree_state()
        return self._digest(name, self._state) if self._state else ""

    def _digest(self, *parts: str) -> str:
        return hashlib.sha256("\0".join([self._version, *parts]).encode()).hexdigest()[:24]

    def print(self, key: str) -> Print | None:
        held = self._held.get(key) if key else None
        if isinstance(held, list) and len(held) == 2 and all(isinstance(p, str) for p in held):
            return Print(held[0], held[1])
        return None

    def known(self, key: str) -> bool | None:
        held = self._held.get(key) if key else None
        return held if isinstance(held, bool) else None

    def keep(self, fresh: dict[str, Any]) -> None:
        fresh.pop("", None)
        if not fresh:
            return
        rows = list((self._load() | fresh).items())[-_KEPT:]
        try:
            safe_write(self._path, json.dumps(dict(rows)))
        except OSError:  # a cache only: the next run asks again
            return


def _installed() -> str:
    try:
        return importlib.metadata.version("code-atlas")
    except importlib.metadata.PackageNotFoundError:
        return ""


def _stamp(path: Path) -> str:
    try:
        held = path.stat()
    except (OSError, ValueError):
        return "gone"
    return f"{held.st_mtime_ns} {held.st_size}"
