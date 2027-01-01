"""``code-atlas-wiki ask``: ask the curated wiki about the code a change is for (549).

The author says first what they would do without the wiki, so what the wiki adds can be seen. Until
that is complete the answer is the usage text and nothing else. What was shown is recorded.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from code_atlas import asks, curated, gitfiles, gitutil
from code_atlas.build_info import package_version
from code_atlas.containment import read_bytes, resolves_inside
from code_atlas.curated import DECISION, MEMBER, OBJECT, Line
from code_atlas.curated_lines import by_state, hidden_scan, names_hidden, states
from wiki_kit import prints, rules, rules_on, written
from wiki_kit.rules import plain

OK = 0
WRONG_CALL = 2
UNREADABLE = 15
IN_FULL = 10
MOST_TARGETS = 50
MOST_TEXT = 4_000
_MOST_WORDS = 100
_MOST_FILES = 500
# For a program that holds the record: the answer matters more (556). For a lock that stops
# reading, SQLite on Windows takes twice the time it is given.
_READ_WAIT_S, _WRITE_WAIT_S = 1.0, 2.0
PRIVATE = (
    "The text of --before is kept on this machine: put no name, password or customer data in it."
)
USAGE = f"""\
usage: code-atlas-wiki ask --question N [--before TEXT] [--not-clean TEXT] [--role NAME]
                           [--repo CHECKOUT] TARGET [TARGET ...]
       code-atlas-wiki ask --export [--repo CHECKOUT]

Ask the curated wiki about the code you are going to change, before you write the change.

  TARGET            what the change is for: a file, path::method, a table or an SQL object
                    (dbo.Name, or sql:dbo.Name for a new one). A file or method that does not
                    exist yet is fine; at the top, write it as ./NAME. At least one is needed; a
                    plain word alone is not enough.
                    At most {MOST_TARGETS}.
  --question N      0 (no real question) to 5; the repository says what the numbers mean
  --before TEXT     for question 1 to 5: what you would do without the wiki. It names at least one
                    place that exists: path::method, path:line, a table or an SQL object
                    (a name without its schema is written in the same case as in the code).
                    At most {MOST_TEXT:,} characters. Nothing private: it is kept on this machine.
  --not-clean TEXT  why this is not a first look, if it is not one
  --role NAME       who asks, if the repository tells people apart
  --repo CHECKOUT   the checkout the question is about (default: the current folder)
  --export          print every recorded ask as one line of JSON
"""

FILE, METHOD, TABLE, NEW, WORD = "file", "method", "table or object", "new", "word"
_LINE = re.compile(r"(.+):(\d{1,9})(?:-\d{1,9})?")
_NAME = re.compile(r"[\w$@]+(?:\.[\w$@]+){0,3}")
_THERE = (curated.UNCHANGED, curated.CHANGED)
_EDGES = "\"'`()<>{},;.:!?*"


@dataclass(frozen=True)
class Place:
    """A target as the record keeps it: what it is, and whether it is new (None: cannot tell)."""

    text: str
    kind: str
    new: bool | None = False


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("target", nargs="*")
    parser.add_argument("--question", default="")
    parser.add_argument("--before", default="")
    parser.add_argument("--not-clean", default="")
    parser.add_argument("--role", default="")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--repo", type=Path, default=argparse.SUPPRESS)
    parser.format_help = lambda: USAGE  # type: ignore[method-assign]
    parser.error = lambda message: sys.exit(wrong())  # type: ignore[method-assign, assignment]


def wrong() -> int:
    """Any wrong call reads the same, so it says nothing about the wiki."""
    print(USAGE, end="", file=sys.stderr)
    return WRONG_CALL


def run(start: Path, args: argparse.Namespace) -> int:
    found = gitfiles.checkout(start)
    root = found.top if found else start
    main = found.main if found else start
    if args.export:
        return _export(main, settings_of(root))
    places = _checked(root, start, args)
    if places is None:
        return wrong()
    if not (root / curated.DOMAINS_FILE).is_file():
        print(plain(f"No curated wiki here: {root.as_posix()} has no {curated.DOMAINS_FILE}."))
        return OK
    branch = found.branch if found else ""
    body: dict[str, Any] = {
        "session": next(iter(asks.sessions(os.environ)), None),
        "sessions": asks.sessions(os.environ),
        "checkout": root.as_posix(),
        "role": args.role.strip() or None,
        "targets": [vars(place) for place in places],
        "question": int(args.question),
        "before": args.before.strip() or None,
        "not_clean": args.not_clean.strip() or None,
        "lines_switch": asks.ONLY_ASK if asks.only_ask(root) else asks.BESIDE,
        "version": package_version(),
    }
    held: list[asks.Entry] = []
    unread: OSError | None = None
    try:
        held = asks.entries(main, wait_s=_READ_WAIT_S)
    except OSError as error:
        unread = error
    try:
        said = _answer(root, held, branch, places, body)
    except curated.NoWiki as error:
        body["error"] = said = str(error)
    except Exception as error:  # noqa: BLE001 — a failed look-up never stops the work
        body["error"] = type(error).__name__  # its message may hold text of a hidden line
        said = f"The wiki could not be asked: {body['error']}. Go on without it."
    text = f"{said}\n\n{PRIVATE}"
    entry = asks.new(asks.ASK, branch, body)
    body["before_at"] = entry.at if body["before"] else None
    body["characters"] = len(text)
    try:
        if unread:  # which lines were shown before is not known, so a row would say it wrong
            raise unread
        asks.add(main, entry, wait_s=_WRITE_WAIT_S)
        text += f"\nRecorded as {entry.id}."
    except (OSError, ValueError) as error:
        text += f"\nThis ask was not recorded: {plain(error)}"
    print(text)
    return OK


# --------------------------------------------------------------------------- the input


def _checked(root: Path, start: Path, args: argparse.Namespace) -> list[Place] | None:
    """The targets, or None when the call is not complete."""
    texts = [args.before, args.not_clean, args.role]
    if (
        args.question not in tuple("012345")
        or not 0 < len(args.target) <= MOST_TARGETS
        or any(len(text) > MOST_TEXT for text in (*texts, *args.target))
        or not all(target.strip() and target.isprintable() for target in args.target)
    ):
        return None
    targets = list(dict.fromkeys(_target(root, start, target.strip()) for target in args.target))
    places = {target: _place(root, target) for target in targets}
    asked = args.question != "0"
    named = [] if not asked else _tokens(args.before)
    if asked and not named:
        return None
    placed = not asked or any(_stands(root, start, token) for token in named)
    words = [target for target, place in places.items() if place is None]
    spoken = [] if placed else [t for t in named if _object(t) and len(t) > 2]
    known = _known(root, [t for t in (*words, *spoken) if _object(t)][:_MOST_WORDS])
    left = [target for target in words if target not in known]
    files = _new_here(root, start, left) if left else {}
    out = [
        place or files.get(target) or Place(target, TABLE if target in known else WORD)
        for target, place in places.items()
    ]
    if all(place.kind == WORD for place in out) or not (placed or known & set(spoken)):
        return None
    return out


def _object(text: str) -> bool:
    return bool(_NAME.fullmatch(text.removeprefix("sql:")))


def _split(root: Path, start: Path, text: str) -> tuple[str, int, str]:
    """``path``, the line behind it (0: none) and the member; the path is the repo's own."""
    path, _, member = rules_on.inside(root, text).partition("::")
    at = _LINE.fullmatch(path)
    if at and os.path.isfile(root / (moved := _from_top(root, start, at[1]))):
        return moved, int(at[2]), member
    return _from_top(root, start, path), 0, member


def _from_top(root: Path, start: Path, path: str) -> str:
    """``path`` in the repo's own spelling, also when given from a folder below the top."""
    path, mark, text = path.partition("#")
    path = path.replace("\\", "/")
    here = Path(os.path.normpath(start / path))
    parts = path.split("/")
    if path and here.is_relative_to(root) and (
        ".." in parts or parts[0] == "." or _below(root, start, path)
    ):
        path = here.relative_to(root).as_posix()
    return f"{path}{mark}{text}"


def _below(root: Path, start: Path, path: str) -> bool:
    """Is ``path`` meant from ``start``? There it is a file, or has more of the folders."""
    if start == root or os.path.isfile(start / path):
        return start != root
    folders = path.split("/")[:-1]
    if not folders or os.path.exists(root / path):
        return False
    return _depth(start, folders) >= _depth(root, folders)


def _depth(base: Path, folders: Sequence[str]) -> int:
    """How many of ``folders``, one inside the other, ``base`` has."""
    depth = 0
    while depth < len(folders) and os.path.isdir(base := base / folders[depth]):
        depth += 1
    return depth


def _target(root: Path, start: Path, text: str) -> str:
    """``text`` as the wiki's lines name it: no line number, and no brackets behind a method."""
    path, _, member = _split(root, start, text)
    if text.startswith(("./", ".\\")) and not _slash(path) and not _is_file(root, path):
        path = f"./{path}"  # a new file at the top: only this tells it from a word
    return f"{path}::{member.removesuffix('()')}" if "::" in text else path


def _new_here(root: Path, start: Path, words: Sequence[str]) -> dict[str, Place]:
    """The ``words`` that are a new file in the current folder: the repo has files of that kind."""
    kinds = {os.path.splitext(path)[1] for path in gitutil.ls_files(root) or ()} - {""}
    lead = "" if start == root else f"{start.relative_to(root).as_posix()}/"
    return {
        word: Place(lead + word, METHOD if "::" in word else FILE, new=True)
        for word in words if os.path.splitext(word.partition("::")[0])[1] in kinds
    }  # fmt: skip


def _place(root: Path, target: str) -> Place | None:
    """A file, a method, or an object named as one; None for what has to be looked up."""
    found = curated.anchor(target)
    if found.kind == OBJECT:
        if not found.name:
            return Place(target, WORD)
        return Place(target, TABLE, _new_object(root, target))
    if _NAME.fullmatch(target) and not _is_file(root, found.path):
        return None
    path = root / found.path
    if not found.path or not resolves_inside(root, path) or path.is_dir():
        return Place(target, WORD)
    there = _is_file(root, found.path)
    if not there and path.suffix and not _slash(target) and not target.endswith("::"):
        return None
    if not there and not (_slash(target) and (path.suffix or path.parent.is_dir())):
        return Place(target, WORD)
    target = target.removeprefix("./")
    if found.kind != MEMBER:
        return Place(target, FILE, new=not there)
    if not found.name:
        return Place(target, WORD)
    held = _member(root, found.path, found.name) if there else False
    return Place(target, METHOD, new=None if held is None else not held)


def _slash(target: str) -> bool:
    return "/" in target.partition("::")[0].replace("\\", "/")


def _is_file(root: Path, path: str) -> bool:
    return bool(path) and os.path.isfile(root / path) and resolves_inside(root, root / path)


def _text(root: Path, path: str) -> str:
    try:
        return curated.decoded(read_bytes(root, root / path))
    except (OSError, ValueError):
        return ""


def _member(root: Path, path: str, name: str) -> bool | None:
    """Does ``path`` define ``name``? None: the word is there, and no more than that is certain."""
    *owners, bare = [part.strip() for part in name.split("::")]
    text = _text(root, path)
    if not bare or not all(_spoken(text, part) for part in (*owners, bare)):
        return False
    if written.member_print(text, bare) or _typed(bare).search(text):
        return True
    found = curated.anchor(f"{path}::{name}")
    state = prints.of(root, [found]).at[found.at].state
    return True if state in _THERE else False if state == curated.GONE else None


def _spoken(text: str, word: str) -> bool:
    return bool(re.search(rf"(?<![\w$]){re.escape(word)}(?![\w$])", text))


def _typed(name: str) -> re.Pattern[str]:
    """``name`` declared behind a modifier, a type or a word such as class; never a call."""
    return re.compile(
        rf"^[^\n/#*]*\b(?:class|interface|trait|enum|struct|record|type)[ \t]+{re.escape(name)}\b|"
        rf"^[ \t]*(?!(?:return|throw|new|else|await|yield|echo|case|goto)\b)"
        rf"(?:[\w$<>\[\],.?&*:]+[ \t]+)+[&*]?{re.escape(name)}[ \t]*(?:\([^;]*$|=(?!=))", re.M
    )  # fmt: skip


def _tokens(before: str) -> list[str]:
    first = _EDGES.replace(".", "")  # a path can begin with a dot
    parts = (part.lstrip(first).rstrip(_EDGES) for part in re.split(r"[\s,;()\"'`]+", before))
    return list(dict.fromkeys(part.replace("[", "").replace("]", "") for part in parts if part))


def _stands(root: Path, start: Path, token: str) -> bool:
    """Is this ``path::method`` or ``path:line``, and is it there?"""
    path, line, name = _split(root, start, token)
    if not _is_file(root, path):
        return False
    if name:
        return bool(_member(root, path, name))
    return 1 <= line <= len(_text(root, path).splitlines())


def _known(root: Path, names: Sequence[str]) -> set[str]:
    """Which names are a table or an SQL object: a wiki line, an SQL file or the index says so.

    A name without its schema counts only in the case it has there: "refund" is a plain word.
    """
    bare = {name: name.removeprefix("sql:") for name in names}
    if not bare:
        return set()
    try:
        # Never by a hidden line, and nothing printed: a wrong call's answer would tell of it.
        scan = hidden_scan(root)
        held = tuple(line for line in curated.load(root).lines if not names_hidden(line, scan))
    except Exception:  # noqa: BLE001 — without the wiki the code alone decides
        held = ()
    written_down = {
        one for line in held
        for one in (*line.texts("tables"), *(a.name for a, _ in line.anchors if a.kind == OBJECT))
    }  # fmt: skip
    made, whole = written.search(root, list(bare.values()))
    written_down |= made
    named = {n: [w for w in written_down if curated.same_name(b, w)] for n, b in bare.items()}
    out = {
        n for n, ones in named.items()
        if ones and ("." in bare[n] or any(_bare(one) == bare[n] for one in ones))
    }  # fmt: skip
    left = {name: b for name, b in bare.items() if not named[name]}
    if not left:
        return out
    anchors = {name: curated.anchor(f"sql:{b}") for name, b in left.items()}
    now = prints.of(root, list(anchors.values()), list(left.values()), unwritten=whole)
    return out | {
        n for n, b in left.items() if now.tables.get(b) or now.at[anchors[n].at].state in _THERE
    }


def _new_object(root: Path, target: str) -> bool | None:
    """Is ``target`` in no code? None when that is not certain, as without an index."""
    if _known(root, [target]):
        return False
    found, name = curated.anchor(target), target.removeprefix("sql:")
    now = prints.of(root, [found], [name])
    gone = now.at[found.at].state in (curated.GONE, curated.NOT_FOUND)
    return True if gone and now.tables.get(name) is False else None


def _bare(name: str) -> str:
    return name.replace("[", "").replace("]", "").rpartition(".")[2].strip()


# --------------------------------------------------------------------------- the answer


def _answer(
    root: Path,
    held: Sequence[asks.Entry],
    branch: str,
    places: Sequence[Place],
    body: dict[str, Any],
) -> str:
    """What the wiki says, with what the record keeps of it put into ``body``."""
    made = settings_of(root)
    body |= {
        "ticket": asks.ticket_of(branch, made.ticket) or None,
        "wiki": _wiki_hash(root),
        **changed_files(root, made),
    }  # first, so that an ask that fails has them too
    got = rules_on.find(root, [place.text for place in places])
    first = [*got.lines, *got.naming]
    table_only = {id(line) for line in got.naming}
    first.sort(key=lambda line: (id(line) in table_only, line.kind != DECISION))
    lines = [*first, *got.near]
    full, rest = lines[:IN_FULL], lines[IN_FULL:]
    now = prints.of(root, [found for line in lines for found, _ in line.anchors]).at
    shown, by_id = [line.id for line in full], [line.id for line in rest]
    body |= {
        "shown": shown,
        "id_only": by_id,
        "first_shown": _first_shown(held, branch, made, [*shown, *by_id]),
        "code": dict(by_state(lines, now)),
        "not_compared": {line.id: why for line in lines if (why := _not_compared(line, now))},
        "hidden": got.hidden,
        "broken_lines": len(got.wiki.broken),
    }
    out = [_head(len(full), len(rest), got)]
    for line in full:
        note = rules_on.ONLY_TABLE if id(line) in table_only else ""
        out.append(f"\n{rules.block(line, now, note)}\n{_state(line, now)}")
    if rest:
        out.append("\nId only; `code-atlas-wiki rules DOMAIN TOPIC` shows one in full:")
        out += [f"- {plain(line.id)} · {rules.where(line)} · {_state(line, now)}" for line in rest]
    new = [place.text for place in places if place.new]
    if new:
        out.append(f"\nNot in the code yet: {plain(', '.join(new))}")
    unsure = [place.text for place in places if place.new is None]
    if unsure:
        out.append(f"\nNot found, and not certain to be new: {plain(', '.join(unsure))}")
    if got.unknown and not lines:
        out += [f"\n{plain(target)}: {why}" for target, why in got.unknown]
    return "\n".join(out)


def _head(full: int, rest: int, got: rules_on.Found) -> str:
    head = f"{full + rest} lines found" if full + rest != 1 else "1 line found"
    head = f"{head}: {full} in full, {rest} id only." if rest else f"{head}."
    if not full:
        head = "No line found."
    head += f" {got.hidden} hidden." if got.hidden else ""
    broken = len(got.wiki.broken)
    return head + (f" {broken} broken line(s) skipped." if broken else "")


def _state(line: Line, now: Mapping[str, curated.Print]) -> str:
    """Whether the code of ``line`` changed since a person checked it."""
    said = [
        f"{state}: {', '.join(ats)}"
        for state, ats in states(line, now).items() if state != curated.NOT_COMPARED
    ]  # fmt: skip
    why = _not_compared(line, now)
    said += [f"not compared: {why}"] if why else []
    return plain(f"Code since checked: {'; '.join(said) or 'unchanged'}")


def _not_compared(line: Line, now: Mapping[str, curated.Print]) -> str:
    """Why ``line`` or a part of it could not be compared; empty when all of it was."""
    if not line.anchors:
        return "the line names no code"
    whys = [
        now[found.at].why or (
            "the line has no fingerprint of this version"
            if now[found.at].state == curated.UNCHANGED else "the code could not be read"
        )
        for found, sha in line.anchors
        if curated.compared(now[found.at], sha) == curated.NOT_COMPARED
    ]  # fmt: skip
    return plain("; ".join(dict.fromkeys(whys)))


def _first_shown(
    held: Sequence[asks.Entry], branch: str, made: asks.Settings, ids: Iterable[str]
) -> dict[str, str | None]:
    """When this work first saw each id; None is now, in this ask."""
    seen: dict[str, str] = {}
    for entry in asks.work(held, branch, asks.sessions(os.environ), made):
        for id in _ids(entry):
            seen.setdefault(id, entry.at)
    return {id: seen.get(id) for id in ids}


def settings_of(root: Path) -> asks.Settings:
    try:
        return asks.settings(curated.load(root).spec)
    except (curated.NoWiki, OSError):
        return asks.Settings()


def _ids(entry: asks.Entry) -> list[str]:
    return [id for key in ("shown", "id_only") for id in entry.body.get(key) or ()]


def changed_files(root: Path, made: asks.Settings) -> dict[str, Any]:
    """The application files this branch has changed so far, committed or not; None: git cannot
    say where the branch began."""
    begun = gitutil.branch_start(root)
    changed = gitutil.changed_paths(root, begun, renames=False) if begun else None
    new = gitutil.ls_untracked(root)
    if changed is None or new is None:
        return {"changed_files": None, "changed_files_total": None}
    app = {path for path in {*changed, *new} if made.holds(path)}
    files = sorted(path for path in app if not path.startswith(".code-atlas/"))
    return {"changed_files": files[:_MOST_FILES], "changed_files_total": len(files)}


def _wiki_hash(root: Path) -> str:
    """The version of the wiki that answered: every file its lines are read from."""
    made = hashlib.sha256()
    folder = root / curated.LINES_DIR
    paths = [root / curated.DOMAINS_FILE, *sorted(folder.glob("*/*.jsonl"))]
    for path in paths:
        made.update(path.relative_to(root).as_posix().encode() + b"\0")
        try:
            made.update(read_bytes(root, path).replace(b"\r\n", b"\n") + b"\0")
        except (OSError, ValueError):
            continue
    return made.hexdigest()[:12]


# --------------------------------------------------------------------------- read later


def opened(start: Path, said: str) -> None:
    """``rules`` printed ``said``: note each line in it that an ask of this work gave by id only.

    It never fails and never creates a record: a reader of the wiki did nothing wrong.
    """
    try:
        found = gitfiles.checkout(start)
        if found is None or not asks.record_path(found.main).is_file():
            return
        made = settings_of(found.top)
        mine = asks.sessions(os.environ)
        rows = list(asks.work(asks.entries(found.main), found.branch, mine, made))
        waiting = {id for row in rows for id in row.body.get("id_only") or ()}
        seen = {id for row in rows for id in (*(row.body.get("shown") or ()), *opened_in(row))}
        heads = {line.partition(" · ")[0] for line in said.split("\n")}
        now = sorted(id for id in waiting - seen if plain(id) in heads)
        if now:
            body = {"sessions": mine, "opened": now}
            asks.add(found.main, asks.new(asks.OPENED, found.branch, body))
    except Exception:  # noqa: BLE001 — the answer was given; a missing note harms nobody
        return


def opened_in(entry: asks.Entry) -> list[str]:
    return list(entry.body.get("opened") or ()) if entry.kind == asks.OPENED else []


def _export(main: Path, made: asks.Settings) -> int:
    """Each ask as it was written, with when its "id only" lines were opened."""
    try:
        held = asks.entries(main)
    except OSError as error:
        print(f"code-atlas-wiki ask: the record cannot be read: {error}", file=sys.stderr)
        return UNREADABLE
    for n, entry in enumerate(held):
        if entry.kind == asks.OPENED:
            continue
        row: dict[str, Any] = {"id": entry.id, "kind": entry.kind, "at": entry.at}
        row |= {"branch": entry.branch, **entry.body}
        if entry.kind == asks.ASK:
            row["first_shown"] = {
                id: at or entry.at for id, at in (entry.body.get("first_shown") or {}).items()
            }
            row["id_only"] = {id: _when(held[n:], id, made) for id in _by_id(entry)}
        print(json.dumps(row, ensure_ascii=False))
    return OK


def _by_id(entry: asks.Entry) -> list[str]:
    return list(entry.body.get("id_only") or ())


def _when(held: Sequence[asks.Entry], id: str, made: asks.Settings) -> str | None:
    """When ``id`` of the first entry was first shown in full later, in the same piece of work."""
    for entry in held[1:]:
        if id not in (*(entry.body.get("shown") or ()), *opened_in(entry)):
            continue
        branch = "" if entry.branch == asks.DETACHED else entry.branch
        if held[0] in asks.work(held, branch, list(entry.sessions), made):
            return entry.at
    return None
