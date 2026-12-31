"""``code-atlas-wiki rules-check``: is each curated line sound, and its code the same (541)?

An error is a line that breaks the format or stands on nothing; a warning asks a person to read a
line again. ``--stamp`` renews the fingerprints of the named lines and changes no other byte.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from code_atlas import curated
from code_atlas.containment import read_bytes, resolves_inside, safe_write
from code_atlas.curated import DECISION, FACT, MEMBER, OBJECT, TEXT, Anchor, Line, Print, Wiki
from wiki_kit import prints
from wiki_kit.rules import READ_IN_CODE, opened, plain

ERROR, WARNING = "error", "warning"
CHANGED = "the code changed since this line was checked"
NOT_FOUND = "not found, check the name"
_MUST = {FACT: ("today_source", "client_requires"), DECISION: ("confirmed_by", "source", "quote")}
_WHO = ("client_by", "client_source", "client_quote")
_URL = re.compile(r"\w+://\S+")
# A document inside a source text: a path with a folder, or a bare file name the text starts with.
_DOCUMENT = re.compile(r"(?:^[\w.-]+|(?<![\w/.-])[\w.-]+(?:/[\w.-]+)+)\.[A-Za-z]\w{0,4}(?![\w/-])")

_LONGEST = 200


@dataclass(frozen=True)
class Done:
    """What the command prints, and whether it exits 0."""

    text: str
    ok: bool


@dataclass(frozen=True)
class Finding:
    """``what`` is the kit's own words; ``detail`` comes from the line and may name a ticket."""

    level: str
    what: str
    detail: str = ""


def check(root: Path) -> Done:
    """Every error and warning of the curated wiki, in file order."""
    try:
        wiki, hidden = opened(root)
    except curated.NoWiki as none:
        return Done(str(none), not isinstance(none, curated.Unreadable))
    lines = sorted((*wiki.lines, *hidden), key=lambda line: (line.path, line.number))
    now = prints.of(
        root,
        [found for line in lines for found, _ in line.anchors],
        [name for line in lines for name in line.texts("tables")],
    )
    spec, spec_wrong = _spec(wiki)
    out: list[tuple[str, int, str, Finding]] = [
        (curated.DOMAINS_FILE, 0, "", Finding(ERROR, wrong)) for wrong in spec_wrong
    ]
    out += [(path, n, "", Finding(ERROR, wrong)) for path, n, wrong in wiki.broken]
    pairs = _Pairs(lines)
    for line in lines:
        said = [*_format(root, line, spec, wiki), *pairs.of(line), *_code(root, line, spec, now)]
        back = line in hidden
        for found in said:
            name = " (hidden)" if back else f" {line.id}"
            out.append((line.path, line.number, name, _bare(found) if back else found))
    return _report(len(lines) + len(wiki.broken), out, _not_compared(root, lines, spec, now))


def _bare(found: Finding) -> Finding:
    return Finding(found.level, found.what)


def _report(
    count: int, out: Sequence[tuple[str, int, str, Finding]], left: Counter[str]
) -> Done:
    errors = sum(found.level == ERROR for *_, found in out)
    counts = f"{_n(errors, 'error')}, {_n(len(out) - errors, 'warning')}"
    rows = [f"{_n(count, 'line')} checked: {counts}."]
    for path, number, name, found in sorted(out, key=lambda row: row[3].level != ERROR):
        place = f"{path}:{number}" if number else path
        rows.append(plain(f"{found.level}: {place}{name}: {found.what}"
                          + (f": {found.detail}" if found.detail else "")))  # fmt: skip
    rows += [plain(f"{_n(n, 'anchor')} not compared: {why}") for why, n in sorted(left.items())]
    return Done("\n".join(rows), not errors)


def _n(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


# --------------------------------------------------------------------------- the format


def _spec(wiki: Wiki) -> tuple[dict[str, Any], list[str]]:
    """The rules of ``domains.json`` that can be used, and what is wrong with the others."""
    spec, wrong = dict(wiki.spec), []
    for key in ("regions", "forbidden_paths"):
        if key in spec and not _texts(spec[key]):
            wrong.append(f"{key} is not a list of texts")
            del spec[key]
    roles = spec.get("roles", {})
    if not isinstance(roles, dict) or not all(_texts(names) for names in roles.values()):
        wrong.append("roles is not a list of texts for each of facts and decisions")
        spec["roles"] = {}
    patterns = {"source_pattern": spec.get("source_pattern")}
    patterns |= {f"code_pattern of {k}": v.get("code_pattern") for k, v in wiki.domains.items()}
    for key, pattern in patterns.items():
        if pattern is None:
            continue
        try:
            re.compile(pattern)
        except (re.error, TypeError, RecursionError, OverflowError):
            wrong.append(f"{key} is not a regular expression")
            spec.pop(key, None)
    return spec, wrong


def _texts(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _format(root: Path, line: Line, spec: dict[str, Any], wiki: Wiki) -> Iterable[Finding]:
    if line.domain not in wiki.spec["domains"]:
        yield Finding(ERROR, "unknown domain", line.domain)
    for key in ("region", *_MUST[line.kind]):
        held = line.row.get(key)
        if not (any(item.strip() for item in held) if isinstance(held, list) else held):
            yield Finding(ERROR, f"{key} is missing or empty")
    if not isinstance(line.row.get("code"), list):
        yield Finding(ERROR, "code is missing")
    elif not line.anchors and line.text("today_trust").casefold() == READ_IN_CODE:
        yield Finding(ERROR, f'no anchor, although today_trust is "{READ_IN_CODE}"')
    if "regions" in spec:
        for region in line.texts("region"):
            if region not in spec["regions"]:
                yield Finding(ERROR, "unknown region", region)
    who, sources = "confirmed_by", line.texts("source")
    if line.kind == FACT:
        who, sources = "client_by", [line.text("client_source")]
        yield from _requirement(line)
    allowed = (spec.get("roles") or {}).get("facts" if line.kind == FACT else "decisions")
    if allowed is not None and line.text(who) and line.text(who) not in allowed:
        yield Finding(ERROR, f"{who} is not an allowed role", line.text(who))
    field = "client_source" if line.kind == FACT else "source"
    for source in filter(None, (text.strip() for text in sources)):
        if "source_pattern" in spec and not re.match(spec["source_pattern"], source):
            yield Finding(ERROR, f"{field} does not match source_pattern", source)
        for name in _missing_documents(root, source):
            yield Finding(ERROR, f"{field} names a document that is not in the repo", name)


def _requirement(line: Line) -> Iterable[Finding]:
    if line.asks:
        for key in _WHO:
            if not line.text(key):
                yield Finding(ERROR, f"a requirement without {key}")
    elif line.text("client_requires"):
        for key in ("client_by", "client_source"):
            if line.text(key):
                yield Finding(ERROR, f"an unknown requirement names a {key}")


def _missing_documents(root: Path, source: str) -> Iterable[str]:
    text = _URL.sub(lambda url: " " * len(url[0]), source)
    for found in _DOCUMENT.finditer(text):
        # The folder or file may hold spaces: any word start before the match can begin the path.
        before = text[max(0, found.start() - _LONGEST) : found.start() + 1]
        starts = [found.end() - found.start() + len(before) - 1 - m.start()
                  for m in re.finditer(r"(?<!\S)\S", before)]  # fmt: skip
        tried = {text[found.end() - size : found.end()] for size in [*starts, len(found[0])]}
        if not any(resolves_inside(root, root / t) and os.path.isfile(root / t) for t in tried):
            yield found[0]


class _Pairs:
    """Ids that stand twice, and ``replaces`` / ``replaced_by`` that do not name each other."""

    _OTHER = {"replaces": "replaced_by", "replaced_by": "replaces"}

    def __init__(self, lines: Sequence[Line]) -> None:
        self._first: dict[str, Line] = {}
        for line in lines:
            self._first.setdefault(line.id, line)

    def of(self, line: Line) -> Iterable[Finding]:
        first = self._first[line.id]
        if first is not line:
            yield Finding(ERROR, f"the id also stands at {first.path}:{first.number}")
        for key, back in self._OTHER.items():
            for name in self._named(line, key):
                other = self._first.get(name)
                if other is None:
                    yield Finding(ERROR, f"{key} names no line", name)
                elif line.id not in self._named(other, back):
                    said = f"{name}, whose {back} does not name this line"
                    yield Finding(ERROR, f"{key} names {said}")

    def _named(self, line: Line, key: str) -> list[str]:
        text = line.text(key)
        if not text or text in self._first:
            return [text] if text else []
        return [part.strip() for part in re.split(r"[,;]", text) if part.strip()]


# --------------------------------------------------------------------------- the code


def _code(
    root: Path, line: Line, spec: dict[str, Any], now: prints.Prints
) -> Iterable[Finding]:
    for found, written in line.anchors:
        wrong = _place(root, found, spec)
        if wrong:
            yield Finding(ERROR, wrong, found.at)
            continue
        state = curated.compared(now.at[found.at], written)
        if state == curated.GONE:
            yield Finding(ERROR, _gone(root, found), found.at)
        elif state == curated.NOT_FOUND:
            yield Finding(WARNING, NOT_FOUND, found.at)
        elif state == curated.CHANGED:
            yield Finding(WARNING, CHANGED, found.at)
    for name in line.texts("tables"):
        if now.tables.get(name) is False:
            yield Finding(WARNING, "code-atlas does not know the table", name)


def _place(root: Path, found: Anchor, spec: dict[str, Any]) -> str:
    """Why this anchor may not stand here at all, or nothing."""
    if found.kind == OBJECT:
        return "" if found.name else "the anchor names no object"
    if not found.path:
        return "the anchor names no file"
    if Path(found.path).is_absolute() or not resolves_inside(root, root / found.path):
        return "the path is not inside the repo"
    path = os.path.normpath(found.path).replace("\\", "/").casefold()
    for folder in spec.get("forbidden_paths", ()):
        under = curated.anchor(folder).path.casefold()
        if under and (path.startswith(under) or f"{path}/" == under):
            return "the path is under forbidden_paths"
    return ""


def _gone(root: Path, found: Anchor) -> str:
    if not os.path.isfile(root / found.path):
        return "the file does not exist"
    return {TEXT: "no line holds the text", MEMBER: "the method does not exist"}[found.kind]


def _not_compared(
    root: Path, lines: Sequence[Line], spec: dict[str, Any], now: prints.Prints
) -> Counter[str]:
    left: Counter[str] = Counter()
    for line in lines:
        for found, written in line.anchors:
            held = now.at[found.at]
            left_out = curated.compared(held, written) == curated.NOT_COMPARED
            if left_out and not _place(root, found, spec):
                left[_why(held)] += 1
    return left


def _why(held: Print) -> str:
    if held.state == curated.NOT_COMPARED:
        return held.why or "the file could not be read"
    return f"no fingerprint of scheme {curated.SCHEME}; renew the line with --stamp"


# --------------------------------------------------------------------------- renew by id


def stamp(root: Path, ids: Sequence[str]) -> Done:
    """Renew the fingerprints of these lines, and name each anchor that kept its old one."""
    try:
        wiki, hidden = opened(root)
    except curated.NoWiki as none:
        return Done(str(none), not isinstance(none, curated.Unreadable))
    chosen, out, ok = [], [], True
    for name in ids:
        if any(line.id == name for line in hidden):
            out.append("a named line is hidden and was not renewed")
            continue
        held = [line for line in wiki.lines if line.id == name]
        if len(held) == 1:
            chosen.append(held[0])
        else:
            said = "more than one line has" if held else "no readable line has"
            out.append(f"{said} the id {name}")
    ok = not out
    now = prints.of(root, [found for line in chosen for found, _ in line.anchors]).at
    edits: dict[str, dict[int, tuple[Line, str]]] = {}
    for line in chosen:
        shas: dict[int, str] = {}
        for n, (found, _) in enumerate(line.anchors):
            if now[found.at].state == curated.UNCHANGED:
                shas[n] = now[found.at].sha
            else:
                ok = False
                out.append(f"{line.id} not renewed: {found.at}: {_kept(root, found, now)}")
        edits.setdefault(line.path, {})[line.number] = (line, restamped(line.raw, shas))
        out.append(f"renewed {line.id}: {_n(len(shas), 'fingerprint')}")
    for path, changed in edits.items():
        try:
            _rewrite(root, path, changed)
        except (OSError, ValueError) as error:
            return Done(plain(f"{path} was not written: {error}"), False)
    return Done("\n".join(plain(row) for row in out), ok)


def _kept(root: Path, found: Anchor, now: dict[str, Print]) -> str:
    held = now[found.at]
    if held.state == curated.GONE:
        return _gone(root, found)
    return NOT_FOUND if held.state == curated.NOT_FOUND else _why(held)


def _rewrite(root: Path, path: str, changed: dict[int, tuple[Line, str]]) -> None:
    target = root / path
    parts = read_bytes(root, target).split(b"\n")
    for number, (line, text) in changed.items():
        old = line.raw.encode("utf-8")
        if number > len(parts) or parts[number - 1].removeprefix(b"\xef\xbb\xbf") != old:
            raise ValueError("it changed while it was read; run the command again")
        mark = parts[number - 1][: len(parts[number - 1]) - len(old)]
        parts[number - 1] = mark + text.encode("utf-8")
    mode = target.stat().st_mode
    safe_write(target, b"\n".join(parts), root=root)
    if sys.platform != "win32":
        target.chmod(mode)


_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[{}\[\],:]|[^\s{}\[\],:"]+')


def restamped(raw: str, shas: dict[int, str]) -> str:
    """``raw`` with these fingerprints in the entries of its own ``code`` list, no byte else."""
    edits = [
        (start, end, new)
        for n, (sha, at_end) in enumerate(_entries(raw))
        if n in shas
        for start, end, new in [_edit(raw, sha, at_end, shas[n])]
    ]
    for start, end, new in sorted(edits, reverse=True):
        raw = raw[:start] + new + raw[end:]
    return raw


def _edit(raw: str, sha: tuple[int, int] | None, at_end: int, new: str) -> tuple[int, int, str]:
    if sha is not None:
        return (*sha, f'"{new}"')
    gap = " " if re.search(r'":\s', raw) else ""
    return at_end, at_end, f',{gap}"sha":{gap}"{new}"'


def _entries(raw: str) -> list[tuple[tuple[int, int] | None, int]]:
    """Per entry of the top ``code`` list: where its ``sha`` value stands, and where it ends."""
    found: list[tuple[tuple[int, int] | None, int]] = []
    path: list[str] = []  # the key each open bracket stands under
    key, last, sha, in_value = "", 0, None, False
    for token in _TOKEN.finditer(raw):
        text = token[0]
        inside = len(path) == 3 and path[1] == "code"
        if text in "{[":
            path.append(key if in_value or not path else "")
            key, in_value = "", False
            sha = None if len(path) == 3 else sha
        elif text in "}]":
            if text == "}" and inside:
                found.append((sha, last))
            path.pop()
            in_value = False
        elif text == ":":
            in_value = True
        elif text == ",":
            in_value = False
        elif not in_value and text[0] == '"':
            key = json.loads(text)
        elif in_value and inside and key == "sha":
            sha = token.span()
        last = token.end()
    return found
