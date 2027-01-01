"""``code-atlas-wiki feedback``: the pull request section on what the wiki was asked (551).

It is filled from the record of this work as far as the record goes. What a person wrote into an
ask never appears, and whether a line was used, wrong or known stays for the author to say.
"""

from __future__ import annotations

import os
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from code_atlas import asks, curated, gitfiles
from code_atlas.curated_lines import HiddenKeysUnread, hidden_scan, names_hidden
from code_atlas.hooks.ask import HEADING, NO_RECORD, TEXT
from wiki_kit import ask
from wiki_kit.rules import plain

NAMED = 10
_USED = "_to fill in:_ id → what I did differently → where I checked it · or none"
_NOT_USED = (
    "_to fill in:_ does not fit ? · already known ? · wrong or out of date ? · not read ?"
)
_WRONG = "_to fill in:_ id → what is true, and whether it led to a step · or none"
_MISSING = "_to fill in:_ what I had to find myself, and where · or none"
_NO_LINE = "No curated wiki here"


def section(start: Path) -> str:
    """The section for the work that the checkout at ``start`` is on."""
    found = gitfiles.checkout(start)
    root, main = (found.top, found.main) if found else (start, start)
    if not (root / curated.DOMAINS_FILE).is_file():
        return plain(f"{_NO_LINE}: {root.as_posix()} has no {curated.DOMAINS_FILE}.")
    made, branch = ask.settings_of(root), found.branch if found else ""
    try:
        held = asks.entries(main)
    except OSError:
        return _text("could not tell (the record cannot be read)", "_to fill in_")
    own = list(asks.work(held, branch, asks.sessions(os.environ), made))
    tried = [entry for entry in own if entry.kind == asks.ASK]
    answered = [entry for entry in tried if not entry.body.get("error")]
    if answered:
        said = "; ".join(_asked(entry, own) for entry in answered)
        questions = ", then ".join(_question(entry) for entry in answered)
        return _text(f"yes ({said})", questions, _shown(root, own, answered))
    if not tried:
        if made.skips(branch):
            return _text("no, skipped branch")
        if ask.changed_files(root, made)["changed_files_total"] == 0:
            return _text("no, no application code")
    return _text(_why_not(own), _question(tried[-1]) if tried else "none")


def _text(asked: str, question: str = "", shown: str = "") -> str:
    rows = [("Asked", asked)]
    if question:
        rows.append(("Question before", question))
    if shown:
        rows += [("Shown", shown), ("Used", _USED), ("Not used", _NOT_USED)]
        rows.append(("Wrong or misleading", _WRONG))
    if question:
        rows.append(("Missing", _MISSING))
    return "\n".join([HEADING, "", *(f"- **{name}:** {said}" for name, said in rows)])


def _asked(entry: asks.Entry, own: Sequence[asks.Entry]) -> str:
    """One ask by its id and the wiki version, and whether it was for other files than these."""
    taken = [
        row.body.get("common") for row in own
        if row.kind == asks.TAKEN and entry.id in (row.body.get("asks") or ())
    ]  # fmt: skip
    other = ", no common file with this work" if False in taken and True not in taken else ""
    return f"{_code(entry.id)}, wiki {_code(entry.body.get('wiki'))}{other}"


def _question(entry: asks.Entry) -> str:
    first = "" if not entry.body.get("not_clean") else " (not a first look)"
    return f"{plain(entry.body.get('question'))}{first}"


def _why_not(own: Sequence[asks.Entry]) -> str:
    """Nobody got an answer: what the record says of it. A stop shows that asking was possible,
    and so does a hook that found no record."""
    rows = [
        row for row in own
        if row.body.get("about") != TEXT and row.body.get("why") != NO_RECORD
    ]  # fmt: skip
    kinds = [row.kind for row in rows]
    if asks.NOT_ASKED in kinds:
        after = "stops" if asks.STOPPED in kinds else "reminders"
        return f"stopped, not asked (the work went on after two {after})"
    last = next(
        (row for row in reversed(rows)
         if row.kind in (asks.ASK, asks.COULD_NOT, asks.STOPPED, asks.REMINDED)), None,
    )  # fmt: skip
    if last is None or last.kind in (asks.STOPPED, asks.REMINDED):
        return "no (_to fill in:_ why)"
    # Behind a colon the message of an error may stand, with a path of this machine.
    why = str(last.body.get("error") or last.body.get("why") or "")
    return f"could not ask ({plain(why.partition(':')[0])})"


# --------------------------------------------------------------------------- what was shown


def _shown(root: Path, own: Sequence[asks.Entry], answered: Sequence[asks.Entry]) -> str:
    """The lines all asks of this work showed, each once; empty when there was none."""
    full = [id for entry in answered for id in entry.body.get("shown") or ()]
    full += [id for entry in own for id in ask.opened_in(entry)]
    by_id = [id for entry in answered for id in entry.body.get("id_only") or ()]
    ids = list(dict.fromkeys([*full, *by_id]))
    if not ids:
        return ""
    only = [id for id in ids if id not in full]
    domains = _domains(root, ids)
    if domains is None:
        return f"{len(ids)} lines, not named: it cannot be told which of them are hidden"
    named = [id for id in ids if id in domains]
    back = len(ids) - len(named)
    if len(named) > NAMED:
        count = Counter(domains[id] for id in named)
        said = ", ".join(f"{n} of {_code(d) if d else 'no domain now'}" for d, n in count.items())
        left = sum(id in domains for id in only)
        said = f"{len(named)} lines: {said}" + (f" ({left} by id only)" if left else "")
    else:
        whole = ", ".join(_code(id) for id in named if id not in only)
        rest = ", ".join(_code(id) for id in named if id in only)
        said = " · ".join(filter(None, [whole, f"by id only: {rest}" if rest else ""]))
    return " · ".join(filter(None, [said, f"{back} not named (hidden now)" if back else ""]))


def _domains(root: Path, ids: Sequence[str]) -> dict[str, str] | None:
    """The domain of each id that may be named, empty for a line that is gone; None: not known.
    Where a line cannot be read, one that seems gone may be that one, and hidden."""
    try:
        scan = hidden_scan(root)
        wiki = curated.load(root)
    except (HiddenKeysUnread, curated.NoWiki, OSError):
        return None
    unsure = bool(scan and wiki.broken)
    lines = {line.id: line for line in wiki.lines}
    hidden = {line.id for line in wiki.lines if names_hidden(line, scan)}
    return {
        id: lines[id].domain if id in lines else ""
        for id in ids
        if not (scan and scan.search(id)) and id not in hidden and (id in lines or not unsure)
    }


def _code(text: object) -> str:
    """As code, so that a host makes no link or mention of it."""
    return f"`{plain(text).replace('`', ' ')}`"
