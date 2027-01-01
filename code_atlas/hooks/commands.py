"""The commits and pull requests a shell line is about to make, read without running it (550).

Only what is certain is told: a folder that depends on a variable, a line that does not parse or a
form this does not know gives nothing, and the command goes on.
"""

from __future__ import annotations

import os
import re
import shlex
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace

_HEREDOC_TEXT = re.compile(
    r"\"\$\(\s*cat\s+<<-?[ \t]*(['\"]?)(\w+)\1[ \t]*\r?\n(.*?)\r?\n?[ \t]*\2[ \t]*\r?\n?\s*\)\"",
    re.S,
)
_HEREDOC = re.compile(
    r"((?<!<)<<(?!<)-?[ \t]*(?:'([^'\n]+)'|\"([^\"\n]+)\"|\\?([^\s;&|()<>'\"\\]+)))([^\n]*)\n"
    r".*?^[ \t]*(?:\2|\3|\4)[ \t]*\r?$",
    re.S | re.M,
)
_HERE_STRING = re.compile(r"@(['\"])[ \t]*\r?\n(.*?)\r?\n\1@", re.S)
# `2>&1` joins two streams; any other redirect keeps its sign, and the word after it is a file.
_REDIRECT = re.compile(r"(?<![^\s)])[0-9*]*>{1,2}(&[0-9-])?")
_HELD = re.compile("\x00([0-9]+)\x00")
_SIGNS = ";&|()<>\n"
_ASSIGNED = re.compile(r"([A-Za-z_]\w*)=")
_EXPANDS = re.compile(r"\$[A-Za-z_{(]|^\s*`.*`\s*$", re.S)
_UNCLEAR = re.compile(r"[$`~%\x00\x01\x02]")
_LITERAL = {"$": "\x01", "`": "\x02"}  # inside single quotes, where no shell fills them in
_DRIVE = re.compile(r"/([A-Za-z])(?=/|$)")
_BEFORE = frozenset({"command", "time", "sudo", "env", "if", "then", "do", "else", "!", "exec"})
_GOES_TO = frozenset({"cd", "pushd", "chdir", "sl", "set-location", "push-location"})
_GOES_BACK = frozenset({"popd", "pop-location"})
_ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
_GIT_VALUES = ("-c", "--namespace", "--exec-path", "--super-prefix", "--config-env")
_GIT_ELSEWHERE = ("--git-dir", "--work-tree", "--bare")
# Options of `git commit` whose value is the next word, short ones also at the end of a cluster.
_COMMIT_VALUES = ("--message", "--file", "--author", "--date", "--template", "--fixup", "--squash",
                  "--cleanup", "--trailer", "--pathspec-from-file")  # fmt: skip
_NEW_BRANCH = {
    "switch": ("-c", "-C", "-qc", "--create", "--force-create", "--orphan"),
    "checkout": ("-b", "-B", "-qb", "--orphan"),
}
_TAKES_MESSAGE = ("--reuse-message", "--reedit-message")
_TRACKS = re.compile(r"--track(=|$)|-[a-z]*t")
_MAKES_NONE = ("--dry-run", "--help", "--short", "--porcelain", "--long")


@dataclass(frozen=True)
class Added:
    """What a ``git add`` in the same line names. ``whole``: the checkout; else only ``paths``."""

    where: str
    paths: tuple[str, ...] = ()
    whole: bool = False
    tracked: bool = False


@dataclass(frozen=True)
class Commit:
    """A ``git commit`` in ``where``: the staged files and ``added``, or ``only`` the latter.

    ``branch`` is the one that the same line changes to before it; empty: it changes none.
    """

    where: str
    added: tuple[Added, ...] = ()
    only: bool = False
    branch: str = ""


@dataclass(frozen=True)
class Switched:
    """A change of branch in ``where``; None: to one that cannot be told."""

    where: str
    branch: str | None


@dataclass(frozen=True)
class PullRequest:
    """A ``gh pr create`` run in ``where`` with a body that can be read: a text or a file.

    ``repo`` is the one it names, as ``OWNER/NAME`` or an address; empty: that of the checkout.
    """

    where: str
    body: str = ""
    body_file: str = ""
    branch: str = ""
    repo: str = ""


def acts(
    line: str, cwd: str, powershell: bool = False, top: Callable[[str], str] = str
) -> list[Commit | PullRequest]:
    """The commits and pull requests of ``line`` whose checkout is certain, in order.

    ``top`` gives the checkout of a folder: a branch changes for all of it.
    """
    held: list[str | None] = []
    try:
        commands = list(_commands(_lifted(line, held, powershell), powershell))
    except ValueError:  # a quote that does not close
        return []
    out: list[Commit | PullRequest] = []
    where: str | None = cwd
    outer: list[str | None] = []
    added: list[Added] = []
    branches: dict[str, str | None] = {}
    for mark, words in commands:
        if "()" in mark or words[:1] == ["function"]:  # a body that runs later, or never
            return out
        for sign in mark:
            if sign == "(":
                outer.append(where)
            elif sign == ")" and outer:
                where = outer.pop()
        words, elsewhere = _bare(words)
        if not words:
            continue
        name = re.split(r"[\\/]", words[0])[-1].lower().removesuffix(".exe")
        if name in _GOES_TO:
            where = _moved(where, words[1:])
        elif name in _GOES_BACK:
            where = None
        elif name == "git" and not elsewhere:
            found = _git(where, words[1:])
            if isinstance(found, Added):
                added.append(found)
            elif isinstance(found, Switched):
                branches[top(found.where)] = found.branch
            elif found is not None and (branch := branches.get(top(found.where), "")) is not None:
                before = () if found.only else tuple(added)
                out.append(Commit(found.where, (*before, *found.added), found.only, branch))
        elif name == "gh" and words[1:3] == ["pr", "create"] and where is not None:
            request = _pull_request(where, words[3:], held, line, powershell)
            branch = branches.get(top(where), "")
            out += [replace(request, branch=branch)] if request and branch is not None else []
    return out


def _lifted(line: str, held: list[str | None], powershell: bool) -> str:
    """``line`` with each text written over several lines taken out; None: a shell fills it in."""

    def lift(text: str, literal: bool) -> str:
        held.append(text if literal or not _EXPANDS.search(text) else None)
        return f"\x00{len(held) - 1}\x00"

    if powershell:
        line = _HERE_STRING.sub(lambda m: lift(m[2], m[1] == "'"), line)
    else:
        line = _HEREDOC_TEXT.sub(lambda m: lift(m[3], bool(m[1])), line)
        line = _HEREDOC.sub(lambda m: m[1] + m[5], line)
    line = _joined_lines(line.replace("\r\n", "\n"), "`" if powershell else "\\")
    return _REDIRECT.sub(lambda m: " " if m[1] else " > ", line)


def _joined_lines(line: str, escape: str) -> str:
    """``line`` without its comments, and with each line that goes on joined to the next."""
    out, quote, n = [], "", 0
    while n < len(line):
        sign = line[n]
        if sign == escape and quote != "'":
            out.append(" " if line[n + 1 : n + 2] == "\n" else line[n : n + 2])
            n += 2
            continue
        if quote:
            quote = "" if sign == quote else quote
        elif sign in "'\"":
            quote = sign
        elif sign == "#" and (not n or line[n - 1] in " \t" + _SIGNS):
            n = len(line) if (end := line.find("\n", n)) < 0 else end
            continue
        out.append(_LITERAL.get(sign, sign) if quote == "'" else sign)
        n += 1
    return "".join(out)


def _commands(line: str, powershell: bool) -> Iterator[tuple[str, list[str]]]:
    """Each simple command as its words, with the signs that stood before it."""
    lexer = shlex.shlex(line, posix=True, punctuation_chars=_SIGNS)
    lexer.whitespace, lexer.commenters, lexer.whitespace_split = " \t\r", "", True
    if powershell:
        lexer.escape = "`"
    mark, skip = "", False
    words: list[str] = []
    for word in lexer:
        if word and set(word) <= set(_SIGNS):
            if set(word) & set("<>"):
                skip = True
                continue
            yield mark, words
            mark, words, skip = word, [], False
        elif skip:
            skip = False
        elif word in ("{", "}"):
            yield mark, words
            mark, words = "", []
        else:
            words.append(word)
    yield mark, words


def _bare(words: list[str]) -> tuple[list[str], bool]:
    """The command without what stands before it, and whether that names another repository."""
    elsewhere = False
    while words:
        assigned = _ASSIGNED.match(words[0])
        if not assigned and words[0].lower() not in _BEFORE:
            break
        elsewhere = elsewhere or bool(assigned and assigned[1] in _ELSEWHERE)
        words = words[1:]
    return words, elsewhere


def _moved(where: str | None, words: Sequence[str]) -> str | None:
    paths = [word for word in words if not word.startswith("-")]
    if len(paths) != 1 or "-" in words:
        return None
    return joined(where, paths[0])


def joined(where: str | None, path: str) -> str | None:
    """``path`` seen from ``where``; None when a shell would have to fill a part of it in."""
    if not path or _UNCLEAR.search(path):
        return None
    if os.name == "nt":  # the Bash tool writes a drive as /c/
        path = _DRIVE.sub(lambda m: f"{m[1]}:/" if m.start() == 0 else m[0], path, count=1)
    if os.path.isabs(path):
        return os.path.normpath(path)
    return None if where is None else os.path.normpath(os.path.join(where, path))


def _git(where: str | None, words: list[str]) -> Added | Commit | Switched | None:
    """The ``add``, ``commit`` or change of branch of a git call; None: another, or unclear."""
    while words and words[0].startswith("-"):
        option, words = words[0], words[1:]
        if option.partition("=")[0] in _GIT_ELSEWHERE:
            return None
        if option == "-C" and words:
            where = joined(where, words[0])
        if option == "-C" or option in _GIT_VALUES:
            words = words[1:]
    if not words or where is None:
        return None
    if words[0] in ("add", "stage"):
        return _added(where, words[1:])
    if words[0] in _NEW_BRANCH:
        return _switched(where, words[0], words[1:])
    return _commit(where, words[1:]) if words[0] == "commit" else None


def _switched(where: str, name: str, words: list[str]) -> Switched | None:
    """``git checkout NAME`` may as well name a file, so there only a new branch counts."""
    made = next((n for n, word in enumerate(words) if word in _NEW_BRANCH[name]), None)
    flags, rest = _split(words)
    if made is not None:
        found = "".join(words[made + 1 : made + 2])
    elif any(_TRACKS.match(flag) for flag in flags):  # named after the remote's: `origin/NAME`
        found = rest[0].partition("/")[2] if len(rest) == 1 else ""
    elif name == "switch":
        found = rest[0] if len(rest) == 1 and not {"-d", "--detach"} & {*flags} else ""
    else:
        return None
    clear = found and not found.startswith("-") and not _UNCLEAR.search(found)
    return Switched(where, found if clear else None)


def _added(where: str, words: list[str]) -> Added:
    flags, paths = _split(words)
    short = "".join(flag[1:] for flag in flags if not flag.startswith("--"))
    tracked = "u" in short or "--update" in flags
    every = tracked or "A" in short or "--all" in flags
    return Added(where, _named(where, paths), every and not paths, tracked)


def _named(where: str, paths: Sequence[str]) -> tuple[str, ...]:
    return tuple(found for path in paths if (found := joined(where, path)))


def _split(words: list[str]) -> tuple[list[str], list[str]]:
    at = words.index("--") if "--" in words else len(words)
    flags = [word for word in words[:at] if word.startswith("-")]
    return flags, [word for word in words[:at] if not word.startswith("-")] + words[at + 1 :]


def _commit(where: str, words: list[str]) -> Commit | None:
    """None when it makes no commit, or takes over the message of another one."""
    every, only, also, n = False, False, False, 0
    paths: list[str] = []
    while n < len(words):
        word = words[n]
        n += 1
        if word == "--":
            paths += words[n:]
            break
        if not word.startswith("-") or word == "-":
            paths.append(word)
        elif word.startswith("--"):
            name, has_value, _ = word.partition("=")
            if name in _TAKES_MESSAGE or name in _MAKES_NONE:
                return None
            every = every or name == "--all"
            only = only or name == "--pathspec-from-file"
            also = also or name == "--include"
            n += name in _COMMIT_VALUES and not has_value
        else:
            for at, letter in enumerate(word[1:], start=2):
                if letter in "cCh":
                    return None
                every = every or letter == "a"
                also = also or letter == "i"
                if letter in "mFt":
                    n += at == len(word)
                    break
                if letter in "Su":  # its value, if any, is the rest of the word
                    break
    whole = (Added(where, whole=True, tracked=True),) if every else ()
    named = (Added(where, _named(where, paths), tracked=True),) if paths else ()
    return Commit(where, (*whole, *named), (only or bool(paths)) and not also)


def _pull_request(
    where: str, words: list[str], held: Sequence[str | None], line: str, powershell: bool
) -> PullRequest | None:
    """None when the body is not in the call, cannot be read, or ``line`` itself writes its file."""
    given, repo = {}, ""
    if "GH_REPO" in line:  # it may name another repository
        return None
    for n, word in enumerate(words):
        name, has_value, value = word.partition("=")
        if word.startswith("--fill"):
            return None
        if name in ("-R", "--repo"):
            repo = value if has_value else next(iter(words[n + 1 : n + 2]), "")
        elif word.startswith("-R"):
            repo = word[2:]
        if name in ("-b", "--body", "-F", "--body-file"):
            given[name] = value if has_value else next(iter(words[n + 1 : n + 2]), "")
    path = given.get("--body-file", given.get("-F"))
    if path is not None:
        name = re.escape(re.split(r"[\\/]", path)[-1])
        again = len(re.findall(rf"(?<![\w.-]){name}(?![\w.-])", line)) > 1
        found = None if path == "-" or again else joined(where, path)
        return PullRequest(where, body_file=found, repo=repo) if found else None
    body = given.get("--body", given.get("-b"))
    if body is None:
        return None
    if powershell:
        body = body.replace("`r", "").replace("`n", "\n")
    parts = [held[int(n)] for n in _HELD.findall(body)]
    if None in parts or body.startswith("$") or _EXPANDS.search(body):
        return None
    for sign, mark in _LITERAL.items():
        body = body.replace(mark, sign)
    text = "\n".join([_HELD.sub("", body), *(p for p in parts if p)])
    return PullRequest(where, body=text, repo=repo)
