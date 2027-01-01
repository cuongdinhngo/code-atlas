"""The names curated lines cite, looked for in the changed lines of a branch (553).

A change can make a line wrong without touching its code: a file that overrides the method a line
stands on, a query that reads its table. So ``rules-changed`` also looks for the names.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from code_atlas import curated
from code_atlas.curated import MEMBER, OBJECT, TEXT, Line
from wiki_kit import prints
from wiki_kit.rules import plain

LISTED = 20
PAIRS = 10_000  # more removed files times new ones are not compared with each other
INTRO = (
    "The change names what the following lines cite, and is not known to change their own code. "
    "Read whether they still hold: an override or a new query elsewhere can make them wrong."
)
_IDENTIFIER = re.compile(r"\$?[^\W\d]\w*\Z")
_TWO_WORDS = re.compile(r"[a-z][A-Z]|[A-Z]{2}[a-z]|[^\W_]_+[^\W_]|\d")
_NOT_TEXT = "\0"


@dataclass(frozen=True)
class Name:
    """One cited name as it is printed; ``schema`` is set for a database object only."""

    text: str
    bare: str
    schema: str | None = None

    @property
    def usable(self) -> bool:
        """One word alone, as ``save`` or ``limit``, is found everywhere by chance; a table of one
        word counts where its schema stands before it."""
        return bool(_TWO_WORDS.search(self.bare.strip("_$")) or self.schema)

    @property
    def pattern(self) -> re.Pattern[str]:
        if self.schema is None:
            lead = r"\$?" if self.text.startswith("$") else ""
            return re.compile(rf"(?<![\w$]){lead}{re.escape(self.bare)}(?![\w$])")
        before = ""
        if not _TWO_WORDS.search(self.bare) and self.schema:
            before = rf"[\[\"`]?{re.escape(self.schema)}[\]\"`]?\s*\.\s*[\[\"`]?"
        return re.compile(rf"(?<![\w$#@]){before}{re.escape(self.bare)}(?![\w$#@])", re.I)


@dataclass(frozen=True)
class Looked:
    """What was searched: the files with each name the change has, and the files it adds."""

    files: int = 0
    new: tuple[str, ...] = ()
    found: Mapping[Name, tuple[str, ...]] = field(default_factory=dict)

    def why(self, line: Line) -> str:
        """Which names of ``line`` the change has, and where; empty when none."""
        usable = {n.text: n for n in cited(line) if n.usable and n in self.found}
        held = list(usable.values())
        said = [f"{name.text} in {_listed(self.found[name], 1)}" for name in held[:3]]
        more = [f"{len(held) - 3} more names"] if len(held) > 3 else []
        return f"the change names it: {', '.join([*said, *more])}" if held else ""


def cited(line: Line) -> list[Name]:
    """The methods, fields, tables and database objects ``line`` names, each once. A text anchor
    counts when it is one identifier; a file has no name to look for."""
    names = [_object(table) for table in line.texts("tables")]
    for found, _ in line.anchors:
        if found.kind == OBJECT:
            names.append(_object(found.name))
        elif found.kind == MEMBER or (found.kind == TEXT and _IDENTIFIER.match(found.name)):
            last = re.split(r"::|\.", found.name)[-1]
            names.append(Name(last, last.removeprefix("$")))
    return [name for name in dict.fromkeys(names) if name.bare]


def _object(written: str) -> Name:
    text = written.replace("[", "").replace("]", "").strip()
    schema, _, bare = text.rpartition(".")
    return Name(text, bare.strip(), schema.rpartition(".")[2].strip())


def look(
    root: Path, old: Mapping[str, bytes | None], lines: Iterable[Line],
    counts: Callable[[str], bool],
) -> Looked:  # fmt: skip
    """Search the changed lines of every file that ``counts`` for the names ``lines`` cite."""
    changed, new = _changed_lines(root, old)
    texts = {path: text for path, text in changed.items() if counts(path)}
    whole = "\n".join(texts.values())
    folded = whole.casefold()
    found: dict[Name, tuple[str, ...]] = {}
    for name in dict.fromkeys(name for line in lines for name in cited(line)):
        there = name.bare in whole if name.schema is None else name.bare.casefold() in folded
        files = tuple(p for p, t in texts.items() if name.pattern.search(t)) if there else ()
        if files:
            found[name] = files
    return Looked(len(texts), new, found)


def _changed_lines(
    root: Path, old: Mapping[str, bytes | None]
) -> tuple[dict[str, str], tuple[str, ...]]:
    """Per file its lines that are only in the old or only in the new text, white space aside, and
    the files that are new. A renamed file is compared with the one it was."""
    then = {path: None if data is None else curated.decoded(data) for path, data in old.items()}
    now = {path: prints.file_text(root, path) for path in old}
    gone = [p for p in old if then[p] is not None and not os.path.lexists(root / p)]
    came = [p for p in old if then[p] is None and now[p] is not None]
    was = _renamed({p: then[p] or "" for p in gone}, {p: now[p] or "" for p in came})
    texts = {}
    for path in old:
        before = then[was.get(path, path)]
        unread = now[path] is None and path not in gone  # refused or too large, not deleted
        if unread or path in was.values() or _NOT_TEXT in (before or "") + (now[path] or ""):
            continue
        held, left = _lines(before), _lines(now[path])
        rows = [*(held - left), *(left - held)]
        if rows:
            texts[path] = "\n".join(rows)
    wiki = f"{curated.DOMAINS_FILE.partition('/')[0]}/"
    return texts, tuple(p for p in came if p not in was and not p.startswith(wiki))


def _renamed(gone: Mapping[str, str], came: Mapping[str, str]) -> dict[str, str]:
    """Each new path whose file was another one: the same text, or nearly; half of the lines are
    enough under the same file name. Anything less is a new file, as it can be an override."""
    free: dict[str, list[str]] = {}
    for path, text in gone.items():
        free.setdefault(curated.squeeze(text), []).append(path)
    was = {}
    for path, text in came.items():
        if same := free.get(curated.squeeze(text)):
            was[path] = next((p for p in same if _base(p) == _base(path)), same[0])
            same.remove(was[path])
    rest = {p: _lines(gone[p]) for same in free.values() for p in same}
    left = {p: _lines(text) for p, text in came.items() if p not in was}
    if len(rest) * len(left) > PAIRS:
        return was
    for path, held in left.items():
        for other in sorted(rest, key=lambda p: (held & rest[p]).total(), reverse=True):
            most = max(held.total(), rest[other].total())
            need = 0.5 if _base(other) == _base(path) else 0.9
            if most and (held & rest[other]).total() >= need * most:
                was[path] = other
                del rest[other]
                break
    return was


def _base(path: str) -> str:
    return path.rpartition("/")[2]


def _lines(text: str | None) -> Counter[str]:
    return Counter(filter(None, (" ".join(row.split()) for row in (text or "").splitlines())))


# --------------------------------------------------------------------------- what was searched


def searched(looked: Looked, lines: Sequence[Line], full: bool) -> list[str]:
    """The new files, and what was looked for. ``lines`` are those that may be shown."""
    names = {name.text: False for line in lines for name in cited(line)}
    found = dict.fromkeys(names, False)
    for name in (name for line in lines for name in cited(line)):
        names[name.text] |= name.usable
        found[name.text] |= name in looked.found
    used = sorted((n for n, usable in names.items() if usable), key=lambda n: (n.casefold(), n))
    left = sorted((n for n, usable in names.items() if not usable), key=lambda n: (n.casefold(), n))
    most = len(names) if full else LISTED
    out = [f"New files: {_listed(looked.new, LISTED)}"] if looked.new else []
    if looked.files or full:
        has = [name for name in used if found[name]]
        said = (
            f"Looked for {_n(len(used), 'name')} that lines cite in the changed lines of "
            f"{_n(looked.files, 'file')}; found: {_listed(has, most) if has else 'none'}."
        )
        if here := [name for name in left if found[name]]:
            said += f" Too everyday to use, though the change has them: {_listed(here, most)}."
        out.append(said)
    if full:
        out.append(f"Names looked for: {', '.join(used) or 'none'}")
        out.append(f"Names left out as everyday ones: {', '.join(left) or 'none'}")
    return [plain(row) for row in out]


def _n(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def _listed(held: Sequence[str], most: int) -> str:
    more = f" (+{len(held) - most})" if len(held) > most else ""
    return f"{', '.join(held[:most])}{more}"
