"""The names curated lines cite, looked for in the changed lines of a branch (553).

A change can make a line wrong without touching its code: a file that overrides the method a line
stands on, a query that reads its table. So ``rules-changed`` also looks for the names.
"""

from __future__ import annotations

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
INTRO = (
    "No code of the following lines changed, but the change names what they cite. Read whether "
    "they still hold: an override or a new query elsewhere can make them wrong."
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
            before = rf"\[?{re.escape(self.schema)}\]?\s*\.\s*\[?"
        return re.compile(rf"(?<![\w$#@]){before}{re.escape(self.bare)}(?![\w$#@])", re.I)


@dataclass(frozen=True)
class Looked:
    """What was searched: the files with each name the change has, and the files it adds."""

    files: int = 0
    new: tuple[str, ...] = ()
    found: Mapping[Name, tuple[str, ...]] = field(default_factory=dict)

    def why(self, line: Line) -> str:
        """Which names of ``line`` the change has, and where; empty when none."""
        held = [name for name in cited(line) if name.usable and name in self.found]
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
    texts, new = _changed_lines(root, {path: data for path, data in old.items() if counts(path)})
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
    the files that are new. A file under a new name is neither: what it took along is no change."""
    then = {p: None if d is None else _lines(curated.decoded(d)) for p, d in old.items()}
    read = {path: prints.file_text(root, path) for path in old}
    now = {path: None if text is None else _lines(text) for path, text in read.items()}
    gone = sum((held for p, held in then.items() if held and now[p] is None), Counter[str]())
    came = sum((held for p, held in now.items() if held and then[p] is None), Counter[str]())
    moved = gone & came
    texts, new = {}, []
    for path in old:
        before, after = then[path] or Counter[str](), now[path] or Counter[str]()
        rows = [*(before - after), *(after - before)]
        whole = then[path] is None or now[path] is None
        kept = [row for row in rows if not (whole and row in moved)]
        if kept:
            texts[path] = "\n".join(kept)
        if then[path] is None and now[path] is not None and (kept or not rows):
            new.append(path)
    return texts, tuple(new)


def _lines(text: str) -> Counter[str]:
    if _NOT_TEXT in text:
        return Counter()
    return Counter(filter(None, (" ".join(line.split()) for line in text.splitlines())))


# --------------------------------------------------------------------------- what was searched


def searched(looked: Looked, lines: Sequence[Line], full: bool) -> list[str]:
    """The new files, and what was looked for. ``lines`` are those that may be shown."""
    names = sorted({n for line in lines for n in cited(line)}, key=lambda n: n.text.casefold())
    used = [name for name in names if name.usable]
    out = [f"New files: {_listed(looked.new, LISTED)}"] if looked.new else []
    if not looked.files and not full:
        return [plain(row) for row in out]
    found = [name.text for name in used if name in looked.found]
    here = [name.text for name in names if not name.usable and name in looked.found]
    said = (
        f"Looked for {len(used)} names that lines cite in the changed lines of "
        f"{looked.files} {'file' if looked.files == 1 else 'files'}; "
        f"found: {_listed(found, LISTED) if found else 'none'}."
    )
    if here:
        said += f" Too everyday to use, though the change has them: {_listed(here, LISTED)}."
    out.append(said)
    if full:
        out.append(f"Names looked for: {', '.join(n.text for n in used) or 'none'}")
        left = [name.text for name in names if not name.usable]
        out.append(f"Names left out as everyday ones: {', '.join(left) or 'none'}")
    return [plain(row) for row in out]


def _listed(held: Sequence[str], most: int) -> str:
    more = f" (+{len(held) - most})" if len(held) > most else ""
    return f"{', '.join(held[:most])}{more}"
