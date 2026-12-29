"""Which file holds which word, any case: what ``git grep -ilF`` says, one read for many words.

A blob id names a file's content, so one table serves every commit. A content the table does not
know is read when asked, and so is a file changed in the working tree.
"""

from __future__ import annotations

import array
import bisect
import json
import re
import sqlite3
from collections import defaultdict
from collections.abc import Iterable, Sequence
from pathlib import Path

from code_atlas import gitutil
from code_atlas.containment import safe_write
from wiki_kit.briefing.repo import BriefingError, answered, blobs, files_at

FILE = "code-words.db"
_TOKEN = re.compile(rb"[A-Za-z0-9_]{3,}")
_AT_ONCE = 1000


def _pack(numbers: Iterable[int]) -> bytes:
    return array.array("I", numbers).tobytes()


def _unpack(packed: bytes) -> array.array[int]:
    out = array.array("I")
    out.frombytes(packed)
    return out


def build(root: Path, folder: Path, dirs: Sequence[str], commits: Sequence[str]) -> int:
    """Write the table over every file under ``dirs`` in ``commits``; the count of contents."""
    ids = sorted({blob for commit in commits for blob in files_at(root, dirs, commit).values()})
    if not ids:
        raise BriefingError(f"no file under {', '.join(dirs)}: nothing to search")
    holders: dict[bytes, list[int]] = defaultdict(list)
    for start in range(0, len(ids), _AT_ONCE):
        part = ids[start : start + _AT_ONCE]
        for number, (_, content) in enumerate(blobs(root, part).items(), start=start):
            for word in {token.lower() for token in _TOKEN.findall(content)}:
                holders[word].append(number)
    words = sorted(holders)
    starts, ends, posts, at = [], [0], array.array("I"), 0
    for word in words:
        starts.append(at)
        at += len(word) + 1
        posts.extend(holders[word])
        ends.append(len(posts))
    values = {
        "ids": json.dumps(ids).encode(),
        "words": b"\n".join(words),
        "starts": _pack(starts),
        "ends": _pack(ends),
        "posts": posts.tobytes(),
    }
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE part (name TEXT PRIMARY KEY, value BLOB)")
        db.executemany("INSERT INTO part VALUES (?, ?)", values.items())
        db.commit()
        safe_write(folder / FILE, db.serialize(), root=root)
    finally:
        db.close()
    return len(ids)


def _load(folder: Path) -> dict[str, bytes]:
    path = folder / FILE
    if not path.is_file():
        raise BriefingError(f"{path.name} is missing: run code-atlas-wiki brief-build")
    db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        return dict(db.execute("SELECT name, value FROM part"))
    except sqlite3.Error as error:
        raise BriefingError(f"{path.name} cannot be read: {error}") from error
    finally:
        db.close()


def find(
    root: Path, folder: Path, dirs: Sequence[str], words: Iterable[str], commit: str = ""
) -> dict[str, list[str]]:
    """``{word: files that hold it}`` in the working tree, or at ``commit``."""
    part = _load(folder)
    number = {blob: n for n, blob in enumerate(json.loads(part["ids"]))}
    vocabulary, posts = part["words"], _unpack(part["posts"])
    starts, ends = _unpack(part["starts"]), _unpack(part["ends"])
    files = files_at(root, dirs, commit)
    changed: set[str] = set()
    if not commit:
        listed = answered(gitutil.unstaged_paths(root, dirs), "list the changed files")
        changed = set(listed) & files.keys()
    unknown = {b for path, b in files.items() if b not in number and path not in changed}
    read = {blob: content.lower() for blob, content in blobs(root, sorted(unknown)).items()}
    now = {path: _on_disk(root / path) for path in changed}
    out: dict[str, list[str]] = {}
    for word in words:
        needle = word.encode()
        hits: set[int] = set()
        at = vocabulary.find(needle)
        while at >= 0:  # a word inside a longer one counts, as in grep
            slot = bisect.bisect_right(starts, at) - 1
            hits.update(posts[ends[slot] : ends[slot + 1]])
            at = vocabulary.find(b"\n", at)
            at = vocabulary.find(needle, at) if at >= 0 else -1
        out[word] = [
            path
            for path, blob in sorted(files.items())
            if (
                needle in now[path]
                if path in changed
                else needle in read[blob]
                if blob in read
                else number.get(blob) in hits
            )
        ]
    return out


def _on_disk(path: Path) -> bytes:
    try:
        return path.read_bytes().lower()
    except OSError:  # deleted in the working tree
        return b""
