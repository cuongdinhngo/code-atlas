"""``code-atlas-wiki rules``: read a curated wiki (540).

It needs no ``wiki.config.json``, tracker or index, writes nothing, and always exits 0: a person
who asks gets an answer or one sentence. Decisions come first, what the code does stands apart
from what was asked for, and what did not fit is named.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from code_atlas import curated
from code_atlas.curated import DECISION, FILE, MEMBER, OBJECT, TEXT, Line, Wiki
from wiki_kit import exclusion, prints
from wiki_kit.config import CONFIG_NAME, ConfigError, load_config
from wiki_kit.exclusion import ExclusionError
from wiki_kit.lint import key_scan

LIMIT = 12_000
LEAST = 1_000
NOTHING = "nothing written down"
READ_IN_CODE = "read in code"
# The names of what was left out, and of related topics, may take this share of an answer each.
_SHARE = 6


def answer(root: Path, place: Sequence[str], words: Sequence[str], limit: int = LIMIT) -> str:
    """What ``rules`` prints for a domain, a topic, words, or none of them."""
    try:
        wiki, hidden = opened(root)
    except curated.NoWiki as none:
        return str(none)
    wanted = [word for text in words for word in text.casefold().split()]
    domain, topic = place[0] if place else "", " ".join(place[1:])
    if not place and not wanted:
        return _table(wiki, "domain", _domains(wiki, hidden), len(hidden), limit)

    def asked(lines: Sequence[Line]) -> list[Line]:
        return [
            line for line in lines
            if (not domain or _same(line.domain, domain))
            and (not topic or _same(line.topic, topic))
            and _holds(line, wanted)
        ]  # fmt: skip

    held, back = asked(wiki.lines), len(asked(hidden))
    if not topic and not wanted:
        return _table(wiki, "topic", _topics(held), back, limit)
    return page(root, wiki, held, back, limit)


def opened(root: Path) -> tuple[Wiki, tuple[Line, ...]]:
    """The curated wiki, and apart from it the lines that name a hidden ticket: only counted."""
    wiki = curated.load(root)
    if not (root / CONFIG_NAME).is_file():
        return wiki, ()
    try:
        scan = key_scan(exclusion.load(load_config(root)))
    except (ConfigError, ExclusionError):
        print(
            "code-atlas-wiki rules: the hidden-keys file cannot be read, so no line is held back",
            file=sys.stderr,
        )
        return wiki, ()
    hidden = tuple(line for line in wiki.lines if scan and _names_one(line, scan))
    lines = tuple(line for line in wiki.lines if line not in hidden)
    return Wiki(wiki.spec, lines, wiki.broken), hidden


def _names_one(line: Line, scan: re.Pattern[str]) -> bool:
    # The values as well: an escape such as `\\u0053` in the raw line could spell the key.
    return any(scan.search(text) for text in (line.raw, *curated.values(line.row)))


def _same(one: str, other: str) -> bool:
    return " ".join(one.casefold().split()) == " ".join(other.casefold().split())


def _holds(line: Line, words: Sequence[str]) -> bool:
    text = "\n".join(curated.values(line.row)).casefold()
    return all(word in text for word in words)


# --------------------------------------------------------------------------- domains and topics


def _domains(wiki: Wiki, hidden: Sequence[Line]) -> list[tuple[str, str]]:
    rows = []
    for key, spec in wiki.domains.items():
        name, covers = str(spec.get("name") or key), spec.get("covers")
        about = f"{key}: {name}" + (f" ({covers})" if covers else "")
        back = sum(line.domain == key for line in hidden)
        found = _count([line for line in wiki.lines if line.domain == key], back)
        rows.append((key, f"{plain(about)}\n  {found}"))
    return rows


def _topics(lines: Sequence[Line]) -> list[tuple[str, str]]:
    topics: dict[str, list[Line]] = {}
    for line in lines:
        topics.setdefault(line.topic, []).append(line)
    return [
        (topic, f"{plain(topic)}: {_count(held)}")
        for topic, held in sorted(topics.items(), key=lambda item: item[0].casefold())
    ]


def _count(lines: Sequence[Line], hidden: int = 0) -> str:
    back = f"{_n(hidden, 'line')} hidden" if hidden else ""
    if not lines:
        return back or NOTHING
    decisions = sum(line.kind == DECISION for line in lines)
    asked = sum(line.asks for line in lines)
    said = f"{_n(len(lines), 'line')}, {_n(decisions, 'decision')}, {asked} with a requirement"
    return said + (f"; {back}" if back else "")


def _n(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def _table(
    wiki: Wiki, noun: str, rows: Sequence[tuple[str, str]], hidden: int, limit: int
) -> str:
    def text(shown: set[int]) -> str:
        left = [plain(name) for n, (name, _) in enumerate(rows) if n not in shown]
        back = f" {_n(hidden, 'line')} hidden." if hidden else ""
        parts = [_head(wiki, noun, len(shown), len(left), bool(hidden)) + back]
        parts += [row for n, (_, row) in enumerate(rows) if n in shown]
        return "\n".join([*parts, *_left_out(left, limit)])

    return _most(len(rows), text, limit)


# --------------------------------------------------------------------------- lines


def page(
    root: Path, wiki: Wiki, lines: Sequence[Line], hidden: int, limit: int,
    notes: Mapping[int, str] | None = None,
) -> str:  # fmt: skip
    """These lines, decisions first, as many as ``limit`` holds, and the topics of the rest."""
    notes = notes or {}
    order = sorted(lines, key=lambda line: line.kind != DECISION)
    now = prints.of(root, [found for line in order for found, _ in line.anchors]).at
    blocks = [_block(line, now, notes.get(id(line), "")) for line in order]
    related = _see_also(wiki, order)
    places = [_where(line) for line in order]

    def text(shown: set[int]) -> str:
        counts: dict[str, int] = {}
        for n, place in enumerate(places):
            if n not in shown:
                counts[place] = counts.get(place, 0) + 1
        left_out = len(order) - len(shown) + hidden
        reason = f" ({hidden} hidden)" if hidden else ""
        parts = [_head(wiki, "line", len(shown), left_out, bool(hidden), reason)]
        parts += [f"\n{block}" for n, block in enumerate(blocks) if n in shown]
        left = _left_out([f"{where} ({n})" for where, n in counts.items()], limit)
        also = [f"\nSee also: {_names(related, limit)}"] if related else []
        return "\n".join([*parts, *left, *also])

    return _most(len(order), text, limit)


def _most(count: int, text: Callable[[set[int]], str], limit: int) -> str:
    """``text`` with as many of ``count`` parts as fit; one too big hides no other."""
    whole = text(set(range(count)))
    if len(whole) <= limit:
        return whole
    shown: set[int] = set()
    best = text(shown)
    for n in range(count):
        tried = text(shown | {n})
        if len(tried) <= limit:
            shown.add(n)
            best = tried
    return best


def _head(
    wiki: Wiki, noun: str, shown: int, left: int, hidden: bool = False, reason: str = ""
) -> str:
    """The counts. A hidden line is written down, so the answer never says nothing is."""
    head = f"{_n(shown, noun)} shown, {left} not shown{reason}"
    head += "." if shown or left or hidden else f": {NOTHING}."
    broken = len(wiki.broken)
    return head + (f" {_n(broken, 'broken line')} skipped." if broken else "")


def _left_out(names: Sequence[str], limit: int) -> list[str]:
    return [f"\nNot shown, over the size limit: {_names(names, limit)}"] if names else []


def _names(names: Sequence[str], limit: int) -> str:
    """As many names as their share holds, then how many more there are."""
    room, kept = limit // _SHARE, []
    for name in names:
        room -= len(name) + 2
        if room < 0:
            break
        kept.append(name)
    more = len(names) - len(kept)
    return "; ".join([*kept, *([f"and {more} more"] if more else [])])


def _where(line: Line) -> str:
    return plain(f"{line.domain} / {line.topic}")


def _block(line: Line, now: Mapping[str, curated.Print], note: str) -> str:
    region = ", ".join(line.texts("region"))
    head = [line.id, line.kind, _where(line), *([region] if region else [])]
    out = [" · ".join(head), *([note] if note else [])]
    if line.kind == DECISION:
        out.append(f"Decision: {line.text('decision')}")
        out.append(_who("Confirmed by", line.text("confirmed_by"), "; ".join(line.texts("source"))
                        , line.text("quote")))  # fmt: skip
        out.append(_said("The source differs", line.text("quote_differs")))
        out.append(_said("Replaces", line.text("replaces")))
        out.append(_said("Replaced by", line.text("replaced_by")))
    else:
        how = ", ".join(filter(None, (line.text("today_source"), line.text("today_trust"))))
        out.append(f"Today: {line.text('today')}" + (f" ({how})" if how else ""))
        out.append(f"Asked: {line.text('client_requires') or NOTHING}")
        if line.asks:
            out.append(_who("Asked by", line.text("client_by"), line.text("client_source"),
                            line.text("client_quote")))  # fmt: skip
            out.append(_said("The source differs", line.text("client_quote_differs")))
    out.append(_said("Missing", line.text("missing")))
    code, marks = _code(line, now)
    out.append(_said("Code", "; ".join(code)))
    out.append(_said("Tables", ", ".join(line.texts("tables"))))
    out.append(_said("Tickets", ", ".join(line.texts("tickets"))))
    out += [f"Mark: {mark}" for mark in [*marks, *_marks(line)]]
    return "\n".join(plain(part) for part in out if part)


def _said(label: str, text: str) -> str:
    return f"{label}: {text}" if text else ""


def _who(label: str, who: str, source: str, quote: str) -> str:
    named = ", ".join(filter(None, (who, source))) or "not said"
    return f"{label}: {named}" + (f': "{quote}"' if quote else "")


def _code(line: Line, now: Mapping[str, curated.Print]) -> tuple[list[str], list[str]]:
    """The anchors, and a mark for each whose code changed or is gone."""
    shown, marks = [], []
    for found, written in line.anchors:
        state = curated.compared(now[found.at], written)
        shown.append(found.at + (" (not compared)" if state == curated.NOT_COMPARED else ""))
        if state == curated.CHANGED:
            marks.append(f"the code changed since this line was checked: {found.at}")
        elif state == curated.GONE:
            marks.append(f"the code is gone: {found.at}")
        elif state == curated.NOT_FOUND:
            marks.append(f"the code was not found, check the name: {found.at}")
    return shown, marks


def _marks(line: Line) -> list[str]:
    marks = []
    trust, customers = line.text("today_trust"), line.text("customers")
    if not line.anchors:
        marks.append("no code named, so a change is not noticed")
    if line.kind != DECISION and trust != READ_IN_CODE:
        marks.append(f"today is not read in code: {trust or 'how it was learned is not said'}")
    if customers and customers.casefold() != "all":
        marks.append(f"only for: {customers}")
    if line.text("recheck"):
        marks.append(f"check again: {line.text('recheck')}")
    return marks


def _see_also(wiki: Wiki, lines: Sequence[Line]) -> list[str]:
    """Other topics with a line on the same table, file or object, or whose id a line names."""
    if not lines:
        return []
    here = {(line.domain, line.topic) for line in lines}
    others = [line for line in wiki.lines if (line.domain, line.topic) not in here]
    files, names = set(), set()
    for line in lines:
        files |= {found.path for found, _ in line.anchors if found.kind in (FILE, MEMBER, TEXT)}
        names |= {name.casefold() for name in _names_of(line)}
    text = "\n".join("\n".join(curated.values(line.row)) for line in lines)
    named = _ids_in(text, {line.id for line in others})
    found_topics = {
        _where(line)
        for line in others
        if line.id in named
        or any(found.path in files for found, _ in line.anchors if found.path)
        or any(curated.same_name(one, other) for one in _names_of(line) for other in names)
    }
    return sorted(found_topics, key=str.casefold)


def _names_of(line: Line) -> list[str]:
    objects = [found.name for found, _ in line.anchors if found.kind == OBJECT]
    return [*line.texts("tables"), *objects]


def _ids_in(text: str, ids: Iterable[str]) -> set[str]:
    """The ids ``text`` names whole: ``x.1`` is not in ``x.1.a``, and the longest one counts."""
    listed = sorted(ids, key=len, reverse=True)
    if not listed:
        return set()
    any_id = "|".join(map(re.escape, listed))
    return set(re.findall(rf"(?<![\w.-])(?:{any_id})(?![\w-]|\.\w)", text))


def plain(text: Any) -> str:
    """One printable line: a control or direction character in a wiki text becomes a space."""
    return " ".join("".join(c if c.isprintable() else " " for c in str(text)).split())
