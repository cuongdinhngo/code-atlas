"""Before a change nobody asked the curated wiki about: a stop or a reminder, twice at most (550).

Runs before an edit, a commit and a pull request, and once at session start. It acts only in a repo
whose ``wiki/domains.json`` has an ``ask`` part and that has an index folder of this machine. Any
doubt or error lets the work go on: the script always exits 0.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import shutil
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from code_atlas import asks, curated, curated_lines, gitfiles, gitutil
from code_atlas.containment import read_bytes
from code_atlas.hooks import guard, nudge
from code_atlas.hooks.commands import Added, Commit, PullRequest, acts
from code_atlas.index_text import scrubbed

EVENT = "PreToolUse"
PROGRAM = "code-atlas-wiki"
HEADING = "## Wiki feedback & improve"
EDITS = {"Edit": "file_path", "Write": "file_path", "NotebookEdit": "notebook_path"}
SHELLS = ("Bash", "PowerShell")
TURN_S = 4.0  # calls of one turn come together: their stops count as one
MOST_STOPS = 2
NO_RECORD = "there was no record yet"  # a note of the hook: `ask` would have made one
GIT_S = 3.0
_FOLDER = ".code-atlas"
_STATE = ("graph.db", "setup.json", asks.ASKS_DB_NAME)
_UNDER_WAY = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "SQUASH_MSG", "rebase-merge",
              "rebase-apply", "sequencer")  # fmt: skip
_HEADING = re.compile(r"^[ \t]{0,3}#{1,6}[ \t].*wiki feedback", re.I | re.M)
_CHANGE, TEXT = "change", "pull request text"
_UNSAFE = frozenset("`\u2018\u2019\u201a\u201b")  # PowerShell ends a quoted text at any of these
_MOST_NAMED, _MOST_KEPT, _NOTE, _BODY = 3, 20, 200, 1024 * 1024


@dataclass(frozen=True)
class Said:
    """What the host gets: a ``stop``, or a text beside a change that goes on."""

    text: str
    stop: bool = False


@dataclass(frozen=True)
class Work:
    """The checkout a change is in, its settings, this machine's mode and this session."""

    here: gitfiles.Checkout
    settings: asks.Settings
    mode: str
    mine: tuple[str, ...]
    shell: str
    moves: bool = False  # the line itself changes to this branch, so an ask before it is too early

    @property
    def branch(self) -> str:
        return self.here.branch or asks.DETACHED

    def add(self, kind: str, **body: Any) -> None:
        held = {"sessions": list(self.mine), **body}
        asks.add(self.here.main, asks.new(kind, self.here.branch, held), hurry=True)


def answer(payload: Mapping[str, Any]) -> Said | None:
    """What to say before this call; None lets it pass in silence."""
    tool, given = payload.get("tool_name"), payload.get("tool_input")
    if not isinstance(tool, str) or not isinstance(given, dict):
        return None
    cwd = str(payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    session = str(payload.get("session_id") or "")
    if tool in EDITS:
        path = given.get(EDITS[tool])
        return _edit(Path(cwd, path), session) if isinstance(path, str) and path else None
    line = given.get("command")
    if tool not in SHELLS or not isinstance(line, str):
        return None
    told: list[str] = []
    for act in acts(line, cwd, tool == "PowerShell", _top):
        here = gitfiles.checkout(Path(act.where))
        moves = bool(here and act.branch and act.branch != here.branch)
        if here and act.branch:
            here = replace(here, branch=act.branch)
        work = _work(here, session, tool) if here else None
        if work is None:
            continue
        work = replace(work, moves=moves)
        said = _commit(work, act) if isinstance(act, Commit) else _request(work, act)
        if said and said.stop:
            return said
        told += [said.text] if said else []
    return Said(" ".join(told)) if told else None


def _top(folder: str) -> str:
    here = gitfiles.checkout(Path(folder))
    return str(here.top) if here else folder


def _edit(path: Path, session: str) -> Said | None:
    path = path.parent.resolve() / path.name
    here = gitfiles.checkout(path.parent)
    if here is None:
        _without_git(path, session)
        return None
    work = _work(here, session)
    name = path.relative_to(here.top).as_posix()
    if work is None or not work.settings.holds(name):
        return None
    return _checked(work, [name], edit=True)


def _commit(work: Work, act: Commit) -> Said | None:
    found = _files(work.here.top, act)
    if found is None:
        _could_not(work, "git did not answer")
        return None
    files = [name for name in found if work.settings.holds(name)]
    return _checked(work, files) if files else None


def _files(top: Path, act: Commit) -> list[str] | None:
    """The files the commit takes, from one git call; None when git does not answer."""
    if not act.added:
        staged = None if act.only else gitutil.staged_paths(top, timeout=GIT_S)
        return [] if act.only else None if staged is None else list(staged)
    new = any(not one.tracked for one in act.added)
    changed = gitutil.status_paths(top, untracked=new, timeout=GIT_S)
    if changed is None:
        return None
    named = [(one, _inside(top, one)) for one in act.added]
    return [
        path for state, path in changed
        if (not act.only and state[0] not in " ?!")
        or any(
            (state != "??" or not one.tracked)
            and any(part in ("", path) or path.startswith(f"{part}/") for part in parts)
            for one, parts in named
        )
    ]  # fmt: skip


def _inside(top: Path, one: Added) -> list[str]:
    """What is added, seen from ``top``; an empty name is all of it."""
    if one.whole:
        found = gitfiles.checkout(Path(one.where))
        return [""] if found and found.top == top else []
    out = []
    for path in map(Path, one.paths):
        path = path.parent.resolve() / path.name
        if path.is_relative_to(top):
            name = path.relative_to(top).as_posix()
            out.append("" if name == "." else name)
        elif top.is_relative_to(path):
            out.append("")
    return out


# ------------------------------------------------------------------ is this repo one that asks?


def _work(here: gitfiles.Checkout, session: str, shell: str = "") -> Work | None:
    """None when nothing has to be asked here, whatever the files are."""
    here = replace(here, branch=asks.storable(here.branch))  # as the record holds it
    settings = _settings(here.top)
    if (settings is not None and not settings.on) or not _trusted(here):
        return None
    mode = mode_of(here.top, here.main)
    if mode == asks.OFF or any((here.git_dir / name).exists() for name in _UNDER_WAY):
        return None
    # The host's id first, then what `ask` sees: both hold the hash of one id (549).
    mine = [*asks.sessions({"CLAUDE_CODE_SESSION_ID": session}), *asks.sessions(os.environ)]
    work = Work(here, settings or asks.Settings(), mode, tuple(dict.fromkeys(mine)), shell)
    if settings is None:
        _could_not(work, f"{curated.DOMAINS_FILE} is not valid JSON")
        return None
    return None if settings.skips(here.branch) else work


def _settings(top: Path) -> asks.Settings | None:
    """None for a broken file that does speak of asking."""
    path = top / curated.DOMAINS_FILE
    if not path.is_file():
        return asks.Settings()
    data = read_bytes(top, path)
    try:
        spec = json.loads(data.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        return None if f'"{asks.SETTINGS_KEY}"'.encode() in data else asks.Settings()
    return asks.settings(spec) if isinstance(spec, dict) else asks.Settings()


def _trusted(here: gitfiles.Checkout) -> bool:
    """Is there a state folder of this machine? One that git tracks came with the repo."""
    ours = False
    for root in dict.fromkeys((here.top, here.main)):
        folder = root / _FOLDER
        if folder.is_symlink() or not any((folder / name).is_file() for name in _STATE):
            continue
        git_dir = here.git_dir if root == here.top else root / ".git"
        if gitfiles.may_track(git_dir, _FOLDER):
            listed = gitutil.ls_files(root)
            if listed is None or any(name.lower().startswith(f"{_FOLDER}/") for name in listed):
                print(f"code-atlas ask guard skipped: {_FOLDER} is tracked by git", file=sys.stderr)
                return False
        ours = True
    return ours


def mode_of(top: Path, main: Path) -> str:
    """The mode recorded for this checkout, else for the main one, else a reminder."""
    return asks.recorded_guard(top) or asks.recorded_guard(main) or asks.NUDGE


def _without_git(path: Path, session: str) -> None:
    top = next((one for one in path.parents if (one / curated.DOMAINS_FILE).is_file()), None)
    if top is None:
        return
    work = _work(gitfiles.Checkout(top, top / ".git", top, ""), session)
    if work and work.settings.holds(path.relative_to(top).as_posix()):
        _could_not(work, "git's files cannot be read here")


# ------------------------------------------------------------------ did somebody ask?


def _checked(work: Work, files: Sequence[str], edit: bool = False) -> Said | None:
    held = _held(work)
    if held is None:
        return None
    own = list(asks.work(held, work.here.branch, work.mine, work.settings))
    found = [entry for entry in own if entry.kind == asks.ASK]
    if not found:
        return _stop(work, held, files, _CHANGE)
    told = [_taken(work, own, found, files)]
    if edit and files[0] not in _targets(found):
        told.append(_has_lines(work, own, files[0]))
    text = " ".join(filter(None, told))
    return Said(f"code-atlas: {text}") if text else None


def _held(work: Work) -> list[asks.Entry] | None:
    """The record; None when there is none yet or it cannot be read, which is noted there."""
    why = NO_RECORD
    if asks.record_path(work.here.main).is_file():
        try:
            return asks.entries(work.here.main, hurry=True)
        except OSError as error:
            if "locked" in str(error):  # nor written: a second wait would take over a second
                return None
            why = f"the record could not be read: {error}"
    _could_not(work, why, [])
    return None


def _could_not(work: Work, why: str, held: Sequence[asks.Entry] | None = None) -> None:
    """Note once for this work that a check could not be made; the change goes on."""
    path = asks.record_path(work.here.main)
    if held is None and path.is_file():
        held = asks.entries(work.here.main, hurry=True)
    said = any(
        entry.kind == asks.COULD_NOT and entry.branch == work.branch
        and entry.body.get("why") == why
        and (not work.mine or entry.sessions & set(work.mine))
        for entry in held or ()
    )  # fmt: skip
    if not said:
        work.add(asks.COULD_NOT, why=why)


def _targets(found: Iterable[asks.Entry]) -> list[str]:
    """The files these asks named, each method by its file."""
    return [
        str(place.get("text", "")).partition("::")[0].removeprefix("./")
        for entry in found
        for place in entry.body.get("targets") or ()
        if isinstance(place, dict) and place.get("kind") in ("file", "method")
    ]


def _taken(
    work: Work, own: Sequence[asks.Entry], found: Sequence[asks.Entry], files: Sequence[str]
) -> str:
    """The first change after an ask on a shared branch takes it over, and says which one it was."""
    if work.settings.is_shared(work.here.branch) or any(e.branch == work.branch for e in found):
        return ""
    earlier = [entry for entry in own if entry.kind == asks.TAKEN]
    targets = _targets(found)
    common = any(name in targets for name in files) if targets else None
    if earlier and (not common or any(entry.body.get("common") for entry in earlier)):
        return ""
    if common is False and not earlier:  # once for this work: what else did the branch change?
        changed = gitutil.changed_since_branch(work.here.top, found[-1].branch, timeout=GIT_S)
        common = bool(changed and {*changed} & {*targets})
    said = {"said": "taken, no common file"} if common is False else {}
    work.add(asks.TAKEN, asks=[entry.id for entry in found], common=common, **said)
    if earlier:
        return ""
    last = found[-1]
    about = [
        scrubbed(place.get("text", ""), _NOTE)
        for place in last.body.get("targets") or () if isinstance(place, dict)
    ]  # fmt: skip
    return (
        f"ask {last.id} of {last.at}, made on {scrubbed(last.branch, _NOTE)} about "
        f"{', '.join(about[:_MOST_NAMED])}, counts for this branch now. "
        "If this is other work, ask the curated wiki again for it."
    )


def _has_lines(work: Work, own: Sequence[asks.Entry], name: str) -> str:
    if any(entry.kind == asks.TOLD and entry.body.get("files") == [name] for entry in own):
        return ""
    try:
        wiki = curated.load(work.here.top)
    except curated.NoWiki:
        return ""
    if not curated_lines.standing(wiki.lines, [curated_lines.Site(path=name)])[0]:
        return ""
    work.add(asks.TOLD, files=[name])
    return (
        f"the curated wiki has lines on {scrubbed(name, _NOTE)}, "
        "which no ask of this work named; ask about it if the change depends on it."
    )


# ------------------------------------------------------------------ the stop, and the way out


def _stop(
    work: Work, held: Sequence[asks.Entry], files: Sequence[str], about: str
) -> Said | None:
    """A stop or a reminder, written before it is said: unwritten, the way out could not open."""
    if not work.mine:  # the stops of no session cannot be counted, so the way out never opens
        _could_not(work, "the host named no session")
        return None
    text = _message(work, files) if about == _CHANGE else _about_the_text(work)
    if text is None:
        return None
    kind = asks.STOPPED if work.mode == asks.REFUSE else asks.REMINDED
    rows = [
        entry for entry in held
        if entry.branch == work.branch and entry.body.get("about") == about
        and entry.sessions & set(work.mine)
    ]  # fmt: skip
    turns, running = _turns(entry.at for entry in rows if entry.kind == kind)
    if not running and turns >= MOST_STOPS:
        if not any(entry.kind == asks.NOT_ASKED for entry in rows):
            work.add(asks.NOT_ASKED, about=about, files=list(files[:_MOST_KEPT]))
        return None
    if not running:
        work.add(kind, about=about, files=list(files[:_MOST_KEPT]))
    return Said(f"code-atlas: {text}", stop=kind == asks.STOPPED)


def _turns(times: Iterable[str]) -> tuple[int, bool]:
    """How many turns these moments lie in, and whether the last one is still running."""
    turns, start = 0, None
    for at in map(datetime.fromisoformat, times):
        if start is None or (at - start).total_seconds() >= TURN_S:
            turns, start = turns + 1, at
    return turns, start is not None and (datetime.now(UTC) - start).total_seconds() < TURN_S


def own_program() -> str | None:
    """The ``code-atlas-wiki`` installed with this script: PATH may hold an older one first."""
    if importlib.util.find_spec("wiki_kit.ask") is None:
        return None
    for started in (sys.argv[0], sys.executable):
        if os.path.isabs(started):
            for name in (PROGRAM, f"{PROGRAM}.exe"):
                path = Path(os.path.abspath(started)).parent / name
                if path.is_file():
                    return path.as_posix()
    return None


def _message(work: Work, files: Sequence[str]) -> str | None:
    program = own_program()
    named = [name for name in files if name.isprintable() and not _UNSAFE & {*name}][:_MOST_NAMED]
    if program is None or not named:
        why = "no file name that can be shown" if program else f"{PROGRAM} is not installed"
        _could_not(work, why)
        return None
    targets = [f"./{n}" if "/" not in n or n.startswith("-") else n for n in named]
    command = _command(work, program, "ask", "--question", "0", *targets)
    if command is None:
        _could_not(work, "the path of this checkout or program cannot be quoted safely")
        return None
    more = f" and {len(files) - len(named)} more" if len(files) > len(named) else ""
    notes = {
        folder: note for folder, note in work.settings.folders.items()
        if note and any(name.startswith(folder) for name in named)
    }  # fmt: skip
    first = "Change the branch in a command of its own first. " if work.moves else ""
    told = "".join(
        f' The repository says of {scrubbed(folder, _NOTE)}: "{_noted(note)}".'
        for folder, note in list(notes.items())[:_MOST_NAMED]
    )
    return (
        f"nobody asked the curated wiki about {', '.join(map(_as_name, named))}{more} on "
        f"{_where(work)}. {first}Run `{command}`, read what it says, then repeat the change."
        f"{_first_sign(work, program)} With a question of your own, use `--question` 1 to 5 and "
        '`--before "what you would do without the wiki, and where"`.'
        f"{told} {_way_out()}"
    )


def _command(work: Work, program: str, name: str, *words: str) -> str | None:
    """``program`` as the shell of this call runs it, on the checkout the change is in; None when
    a path in it cannot be quoted for every shell."""
    top = work.here.top.as_posix()
    if _UNSAFE & {*program, *top}:
        return None
    powershell = work.shell == "PowerShell"
    quoted = _quoted_powershell if powershell else shlex.quote
    given = [name, "--repo", quoted(top)]
    given += [w if w in ("--question", "0") else quoted(w) for w in words]
    return " ".join(["&"] * powershell + [quoted(program), *given])


def _as_name(path: str) -> str:
    """In quotes: a file name is the repository's text and may read like a sentence."""
    return f'"{_noted(path)}"'


def _noted(text: str) -> str:
    return scrubbed(text, _NOTE).replace('"', "'")


def _first_sign(work: Work, program: str) -> str:
    """An edit does not say which shell will run the command."""
    if os.name != "nt" or work.shell or shlex.quote(program) == program:
        return ""
    return " In PowerShell, write `& ` before it."


def _quoted_powershell(word: str) -> str:
    return "'" + word.replace("'", "''") + "'"


def _where(work: Work) -> str:
    branch = work.here.branch
    return f"branch {scrubbed(branch, _NOTE)}" if branch else "this detached HEAD"


def _way_out() -> str:
    return (
        f"This is said {MOST_STOPS} times at most, then the work goes on without it. "
        "A person can switch it off: `code-atlas-setup --ask-guard off` at the top of the checkout."
    )


# ------------------------------------------------------------------ a pull request


def _request(work: Work, act: PullRequest) -> Said | None:
    if act.repo and not _is_remote(work.here.main, act.repo):
        return None
    body = act.body
    if act.body_file:
        if not os.path.isfile(act.body_file):  # a pipe, such as /dev/stdin, is not ours to read
            return None
        try:
            with open(act.body_file, "rb") as held:
                body = held.read(_BODY).decode("utf-8", "replace")
        except OSError:
            return None
    if _HEADING.search(body):
        return None
    rows = _held(work)
    return None if rows is None else _stop(work, rows, (), TEXT)


def _is_remote(main: Path, repo: str) -> bool:
    """Is ``repo`` a remote of this checkout? Else its pull request is about other code."""
    try:
        held = (main / ".git/config").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    name = "/".join(repo.removesuffix(".git").split("/")[-2:])
    return bool(re.search(rf"[/:]{re.escape(name)}(\.git)?/?\s*$", held, re.I | re.M))


def _about_the_text(work: Work) -> str:
    program = own_program()
    command = _command(work, program, "feedback") if program else None
    first = " Change the branch in a command of its own first." if work.moves else ""
    draft = (
        f"{first} `{command}` prints it, with what only you know left to fill in."
        if command else ""
    )  # fmt: skip
    return (
        f"the text of this pull request has no section `{HEADING}`. Add it, then repeat the "
        "command: was the curated wiki asked, which of its lines were used, wrong or already "
        f"known, and what was missing.{draft} {_way_out()}"
    )


# ------------------------------------------------------------------ session start


def session_start(root: Path) -> str | None:
    """One sentence when another ``code-atlas-wiki`` than this install's stands first on PATH."""
    here = gitfiles.checkout(root)
    settings = _settings(here.top) if here else None
    if here is None or settings is None or not settings.on or not _trusted(here):
        return None
    own, first = own_program(), shutil.which(PROGRAM)
    if mode_of(here.top, here.main) == asks.OFF or own is None or first is None:
        return None
    if _same(own, first):
        return None
    return (
        f"code-atlas: another {PROGRAM} stands first on PATH ({Path(first).as_posix()}) than the "
        f"one these hooks belong to. To ask the curated wiki, run {own}"
    )


def _same(one: str, other: str) -> bool:
    return os.path.normcase(os.path.realpath(one)) == os.path.normcase(os.path.realpath(other))


def main(argv: list[str] | None = None) -> int:
    """CLI entry: ``code-atlas-ask-guard``. Reads the hook payload on stdin; always exits 0."""
    try:
        payload = json.loads(getattr(sys.stdin, "buffer", sys.stdin).read())
        out = None
        if isinstance(payload, dict) and payload.get("hook_event_name") == "SessionStart":
            out = session_start(Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()))
        elif isinstance(payload, dict):
            said = answer(payload)
            if said:
                shape = guard.deny if said.stop else _beside
                out = shape(said.text)
        if out:
            if hasattr(sys.stdout, "reconfigure"):  # a path may hold what this console cannot
                sys.stdout.reconfigure(encoding="utf-8")
            print(out)
    except Exception as error:
        # Broken or unsure, the work goes on.
        said_why = scrubbed(f"{type(error).__name__}: {error}", 300)
        print(f"code-atlas ask guard skipped: {ascii(said_why)[1:-1]}", file=sys.stderr)
    return 0


def _beside(text: str) -> str:
    return nudge.additional_context(EVENT, text)


if __name__ == "__main__":
    raise SystemExit(main())
