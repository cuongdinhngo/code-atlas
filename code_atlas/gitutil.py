"""Read-only git helpers for the build (§8.1 / §8.3).

Every helper returns ``None`` rather than raising when git cannot answer — a directory that is not a
repo, or a repo with no commit yet, is a normal state the build degrades through (the walk fallback,
an absent ``last_commit``), not a configuration error.

Every git process code-atlas starts is spawned by ``_run_bytes``, hardened against the repo's own
configuration, and a revision read from data must be a full object id before it reaches git (419).
"""

import functools
import os
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

# Metadata ops (rev-parse/ls-files/diff --name-only) are sub-second even on huge repos; 30s covers a
# cold FS. The tree-kill + bounded drain below is the real backstop, so the ceiling stays tight.
GIT_TIMEOUT = 30.0

# (commit, ref) from one HEAD read; either is None when git cannot name it (077).
GitHead = tuple[str | None, str | None]

# Headless native Windows wedges git three ways; each guard below is a no-op off Windows (task 271).
# stdin=DEVNULL stops the inherited-console-handle block; CREATE_NO_WINDOW stops a new console;
# tree-kill on timeout frees the capture pipe a grandchild still holds while the reader blocks.
_CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

# The indexed repo is untrusted (SECURITY.md): none of its config may run a program for us (419).
HARDENED_CONFIG = (
    "core.fsmonitor=false",
    "core.hooksPath=/dev/null",
    "core.sshCommand=",
    "diff.external=",
)
# Git for Windows sets it in the system file, which is left out here: 3 times slower (550).
_WINDOWS_CACHE = ("core.fscache=true",)
HARDENED_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}
# A full SHA-1 or SHA-256 object id; ``HEAD`` is the one symbolic revision code-atlas writes itself.
_OBJECT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_HEAD = "HEAD"
CONVERTING = ("filter", "ident", "working-tree-encoding")
_MAIN_BRANCHES = ("origin/HEAD", "origin/main", "origin/master", "main", "master")
# ``--end-of-options`` arrived in git 2.24; an older git fails every revision call, loudly.
END_OF_OPTIONS_SINCE = (2, 24)


def is_object_id(value: object) -> bool:
    """A full SHA-1 or SHA-256 object id — the only revision read from the index git is given."""
    return isinstance(value, str) and _OBJECT_ID.fullmatch(value) is not None


def ls_files(root: Path) -> tuple[str, ...] | None:
    """Every tracked path, repo-relative and POSIX-separated, or None outside a git repo.

    ``-z`` bypasses git's own quoting of unusual names, so a path holding a space or a non-ASCII
    byte arrives verbatim instead of wrapped in escaped quotes.
    """
    found = _run(root, "ls-files", "-z")
    if found is None:
        return None
    return tuple(sorted(path for path in found.split("\0") if path))


def tracked(root: Path, paths: tuple[str, ...]) -> tuple[str, ...] | None:
    """Which tracked paths lie at or under ``paths`` (repo-relative, read literally), or None."""
    pathspecs = tuple(f":(literal){path}" for path in paths)
    found = _run(root, "ls-files", "-z", "--", *pathspecs)
    if found is None:
        return None
    return tuple(sorted(path for path in found.split("\0") if path))


def ignored(root: Path, paths: tuple[str, ...]) -> tuple[str, ...] | None:
    """Which untracked ``paths`` (repo-relative, read literally) git's standard sources ignore."""
    pathspecs = tuple(f":(literal){path}" for path in paths)
    found = _run(root, "ls-files", "-o", "-i", "-z", "--exclude-standard", "--", *pathspecs)
    if found is None:
        return None
    return tuple(sorted(path for path in found.split("\0") if path))


def ignored_name(root: Path, path: str) -> bool | None:
    """Whether git would ignore ``path``, which need not exist yet; None when git cannot say."""
    found = _run(root, "check-ignore", "--no-index", "--", path, empty_exit=1)
    return None if found is None else bool(found)


def commit_time(root: Path, revision: str) -> str | None:
    """The commit time of ``revision`` (a full object id) in ISO 8601, or None."""
    found = _run(root, "log", "-1", "--format=%cI", revision=revision)
    return found.strip() or None if found else None


def ls_untracked(root: Path) -> tuple[str, ...] | None:
    """Untracked paths git does not ignore, repo-relative and POSIX-separated, or None.

    ``--exclude-standard`` drops gitignored names; ``-z`` matches ``ls_files``. Sorted here
    so the untracked census is a property of this core (R4.2), not of git's listing order.
    """
    found = _run(root, "ls-files", "-o", "-z", "--exclude-standard")
    if found is None:
        return None
    return tuple(sorted(path for path in found.split("\0") if path))


def head_commit(root: Path) -> str | None:
    """The commit the working tree is at, or None when there is no repo or no commit yet."""
    commit, _ = head_commit_and_ref(root)
    return commit


def head_ref(root: Path) -> str | None:
    """Branch/ref name at HEAD, ``HEAD`` when detached, or None when git cannot answer (077)."""
    _, ref = head_commit_and_ref(root)
    return ref


def head_commit_and_ref(root: Path) -> GitHead:
    """SHA and abbrev-ref from one ``rev-parse`` — one HEAD read, no mid-call drift (077).

    Detached checkouts report the literal ``HEAD`` as the ref (a value, not an omission — 061).
    """
    found = _run(root, "rev-parse", "HEAD", "--abbrev-ref", "HEAD")
    if found is None:
        return None, None
    lines = [line.strip() for line in found.splitlines() if line.strip()]
    if not lines:
        return None, None
    commit = lines[0] or None
    ref = lines[1] if len(lines) > 1 else None
    return commit, ref or None


def changed_paths(root: Path, since: str, *, renames: bool = True) -> tuple[str, ...] | None:
    """Paths that differ from ``since`` on disk, or None when git cannot answer (§8.3).

    One ``git diff <since>`` — ``since`` against the working tree, staged and unstaged — so an
    uncommitted edit is visible to ``full=false`` the same way a full build would see it, and HEAD
    is never read: a commit landing mid-build cannot slip between two reads (360). Renames
    contribute the new path; the old path drops out of ``collect`` and must be folded into
    affected qnames by the indexer before reconcile. ``renames=False`` lists both ends (389).
    """
    flags = () if renames else ("--no-renames",)
    found = _run(root, "diff", "--name-only", "-z", *flags, revision=since)
    if found is None:
        return None
    return tuple(sorted({path for path in found.split("\0") if path}))


def changed_since_branch(root: Path, branch: str, timeout: float) -> tuple[str, ...] | None:
    """Tracked paths changed since ``HEAD`` left the local ``branch``, both ends of a rename; None
    when git cannot answer. One call, since a hook waits for it (550)."""
    found = _run(
        root, "diff", "--name-only", "-z", "--no-renames", "--merge-base", "--end-of-options",
        f"refs/heads/{branch}", "--", timeout=timeout, extra_config=_WINDOWS_CACHE,
    )  # fmt: skip
    return None if found is None else tuple(path for path in found.split("\0") if path)


def dirty_paths(root: Path) -> tuple[str, ...] | None:
    """Tracked paths that differ from HEAD (staged or not), or None when git cannot answer.

    Untracked paths (including ``.code-atlas/graph.db``) never appear: ``collect`` only indexes
    tracked files in a git repo, so they cannot stale the index. The caller decides which of
    these paths the *index* covers — a dirty README is not a stale graph (047).
    """
    found = _run(root, "diff", "--name-only", "-z", revision=_HEAD)
    if found is None:
        return None
    return tuple(sorted(path for path in found.split("\0") if path))


def staged_paths(root: Path, *, timeout: float = GIT_TIMEOUT) -> tuple[str, ...] | None:
    """What the next commit changes, both ends of a rename; None when git cannot answer (550)."""
    found = _run(root, "diff", "--cached", "--name-only", "--no-renames", "-z", timeout=timeout)
    return None if found is None else tuple(path for path in found.split("\0") if path)


def status_paths(
    root: Path, *, untracked: bool, timeout: float = GIT_TIMEOUT
) -> tuple[tuple[str, str], ...] | None:
    """Every changed path with git's two letters for it, from one call that takes no lock (550)."""
    which = "--untracked-files=all" if untracked else "--untracked-files=no"
    found = _run(
        root, "status", "--porcelain", "-z", "--no-renames", which,
        timeout=timeout, extra_config=_WINDOWS_CACHE,
    )  # fmt: skip
    if found is None:
        return None
    return tuple((line[:2], line[3:]) for line in found.split("\0") if line)


def unlike_head(root: Path, converting: Sequence[str] = CONVERTING) -> frozenset[str] | None:
    """Tracked paths, relative to ``root``, whose text may not be the one HEAD holds: they differ,
    git was told not to look, or git converts them with one of ``converting``. None when git cannot
    answer (547)."""
    changed = _run(root, "diff", "--name-only", "--relative", "-z", revision=_HEAD)
    tagged = _run(root, "ls-files", "-v", "-z")
    if changed is None or tagged is None:
        return None
    lines = [line for line in tagged.split("\0") if line]
    given = "".join(f"{line[2:]}\0" for line in lines).encode("utf-8", "surrogateescape")
    said = _run_bytes(root, "check-attr", "-z", "--stdin", *converting, given=given)
    if said is None:
        return None
    # Each answer is three fields: the path, the attribute, its value.
    fields = said.decode("utf-8", "surrogateescape").split("\0")
    rows = zip(fields[::3], fields[2::3], strict=False)
    converted = {path for path, value in rows if value not in ("unspecified", "unset")}
    unseen = {line[2:] for line in lines if line[0] != "H"}  # skip-worktree, assume-unchanged
    return frozenset(filter(None, changed.split("\0"))) | unseen | converted


def working_tree_dirty(root: Path) -> bool | None:
    """True when any tracked file differs from HEAD; None when git cannot answer."""
    found = dirty_paths(root)
    return None if found is None else bool(found)


def is_inside_work_tree(root: Path) -> bool | None:
    """True inside a git work tree, False when git says no, None when git cannot answer."""
    found = _run(root, "rev-parse", "--is-inside-work-tree")
    if found is None:
        return None
    text = found.strip()
    if text == "true":
        return True
    if text == "false":
        return False
    return None


def checkout_identity(root: Path) -> tuple[Path, Path] | None:
    """``(top level, shared git dir)`` of the checkout holding ``root``, or None outside a repo.

    Two linked worktrees of one repository share the git dir and differ in top level (366).
    """
    found = _run(root, "rev-parse", "--show-toplevel", "--git-common-dir")
    if found is None:
        return None
    lines = [line.strip() for line in found.splitlines() if line.strip()]
    if len(lines) != 2:
        return None
    # A relative common dir is relative to the directory git ran in, not to the top level.
    return Path(lines[0]).resolve(), (root / lines[1]).resolve()


def linked_checkouts(root: Path) -> int:
    """How many checkouts of ``root``'s repository exist, itself included; 0 when git cannot say.

    A bare entry holds no files and a prunable one is gone, so neither counts (500).
    """
    found = _run(root, "worktree", "list", "--porcelain")
    if found is None:
        return 0
    entries = [entry.splitlines() for entry in found.strip().split("\n\n") if entry.strip()]
    return sum(
        not any(line == "bare" or line.split(" ", 1)[0] == "prunable" for line in entry)
        for entry in entries
    )


def hooks_dir(root: Path) -> tuple[Path, str] | None:
    """Where git runs this checkout's hooks, and which config said so (453), or None outside a repo.

    Every call here pins ``core.hooksPath=/dev/null``; ``--local``/``--global`` read past that pin.
    """
    identity = checkout_identity(root)
    if identity is None:
        return None
    top, common = identity
    for scope in ("--local", "--global"):
        found = _run(root, "config", scope, "--get", "core.hooksPath")
        if found and found.strip():
            return (top / Path(found.strip()).expanduser()).resolve(), scope.lstrip("-")
    return common / "hooks", "default"


def config_value(root: Path, key: str) -> str | None:
    """One config value as git resolves it for ``root``, or None when unset or git cannot answer.

    The system file stays readable: it is the host's, and Git for Windows sets ``core.autocrlf``
    there. Reading a value runs nothing, so only this call skips ``GIT_CONFIG_NOSYSTEM``.
    """
    found = _run(root, "config", "--get", key, system_config=True)
    return None if found is None else found.strip()


def word_sites(
    root: Path,
    words: Sequence[str],
    *,
    timeout: float,
    whole_word: bool = True,
    suffixes: Sequence[str] = (),
) -> dict[str, list[tuple[str, int]]] | None:
    """Every whole-word occurrence of each word, tracked or untracked but not ignored:
    ``{word: [(path, line), …]}``, one entry per occurrence (440).

    One time-capped ``git grep -F -w`` fencing each word with ``-e`` (``whole_word=False`` drops
    ``-w``: inside a longer name counts too; ``suffixes`` keeps it to files ending so); None when
    git cannot answer in ``timeout``. A word holding a line break is never searched.
    """
    searchable = [w for w in words if w and "\n" not in w and "\0" not in w]
    if not searchable:
        return {}
    patterns = [part for word in searchable for part in ("-e", word)]
    # The user's color/column config would reshape each record; -i over-reports, never under.
    found = _run(
        root, "grep", "--untracked", "--no-color", "--no-column", "-n", "-o",
        *(["-w"] if whole_word else []), "-F", "-i", "-I", "-z", *patterns, "--",
        *(f"*{suffix}" for suffix in suffixes), timeout=timeout, empty_exit=1,
    )
    if found is None:
        return None
    sites: dict[str, list[tuple[str, int]]] = {word: [] for word in searchable}
    folded: dict[str, list[str]] = {}
    for word in searchable:
        folded.setdefault(word.casefold(), []).append(word)
    for record in found.split("\n"):
        path, _, rest = record.partition("\0")
        line, _, matched = rest.partition("\0")
        if line.isdigit():
            for word in folded.get(matched.casefold(), ()):
                sites[word].append((path, int(line)))
    return sites


@dataclass(frozen=True, slots=True)
class PathHistory:
    """What HEAD's history says about paths that are gone: renames and deletions (438)."""

    renamed: Mapping[str, str]  # old path -> new path, the newest rename of that path
    renamed_at: Mapping[str, tuple[str, str]]  # old path -> (renaming commit, its day)
    deleted: Mapping[str, tuple[str, str]]  # path -> (deleting commit, its day), newest first


def path_history(root: Path, *, timeout: float = GIT_TIMEOUT) -> PathHistory | None:
    """One pass over HEAD's first-parent history, merges diffed against their first parent so a
    file a merge removed is seen, with rename detection (``-M``); None when git cannot answer."""
    found = _run(
        root, "log", "-M", "-m", "--first-parent", "--diff-filter=RD", "--name-status", "-z",
        "--format=@%H %cs", revision=_HEAD, timeout=timeout,
    )
    if found is None:
        return None
    renamed: dict[str, str] = {}
    renamed_at: dict[str, tuple[str, str]] = {}
    deleted: dict[str, tuple[str, str]] = {}
    commit = ("", "")
    tokens = iter(token.strip("\n") for token in found.split("\0"))
    for token in tokens:
        if token.startswith("@"):
            sha, _, day = token[1:].partition(" ")
            commit = (sha, day)
        elif token.startswith("R"):
            old, new = next(tokens, ""), next(tokens, "")
            renamed.setdefault(old, new)
            renamed_at.setdefault(old, commit)
        elif token == "D":
            deleted.setdefault(next(tokens, ""), commit)
    return PathHistory(renamed=renamed, renamed_at=renamed_at, deleted=deleted)


def paths_ever_added(root: Path, *, timeout: float = GIT_TIMEOUT) -> frozenset[str] | None:
    """Every path any branch or tag ever added — the "it existed somewhere" set (438)."""
    found = _run(
        root, "log", "--all", "--no-renames", "--diff-filter=A", "--name-only", "-z", "--format=",
        timeout=timeout,
    )
    if found is None:
        return None
    return frozenset(token.strip("\n") for token in found.split("\0") if token.strip("\n"))


def last_commit_of(
    root: Path, path: str, *, timeout: float = GIT_TIMEOUT
) -> tuple[str, str] | None:
    """The newest commit that touched ``path`` and its day, or None."""
    found = _run(root, "log", "-1", "--format=%H %cs", "--", f":(literal){path}", timeout=timeout)
    sha, _, day = (found or "").strip().partition(" ")
    return (sha, day) if sha else None


def files_naming(
    root: Path, *words: str, revision: str, timeout: float, dirs: Sequence[str] = ()
) -> tuple[str, ...] | None:
    """The files at ``revision`` (under ``dirs``, when given) that hold one of ``words`` as a
    whole word, or None (timeout, no git)."""
    # `git grep` takes no `--end-of-options`: the revision is checked here; `-e` fences a word.
    if revision != _HEAD and not is_object_id(revision):
        return None
    found = _run(
        root, "grep", "-l", "-w", "-F", "-I", "-z",
        *(part for word in words for part in ("-e", word)), revision, "--", *dirs,
        timeout=timeout, empty_exit=1,
    )
    if found is None:
        return None
    prefix = f"{revision}:"
    return tuple(sorted(p.removeprefix(prefix) for p in found.split("\0") if p))


def files_holding(
    root: Path, name: str, revision: str, *, timeout: float
) -> tuple[str, ...] | None:
    """The files at ``revision`` that hold ``name`` whole inside quotes (`"`, `'` or a backtick)
    — a string literal, never a longer string — or None (timeout, no git)."""
    if revision != _HEAD and not is_object_id(revision):
        return None
    patterns = [arg for q in ('"', "'", "`") for arg in ("-e", q + name + q)]
    found = _run(
        root, "grep", "-l", "-F", "-I", "-z", *patterns, revision, "--",
        timeout=timeout, empty_exit=1,
    )
    if found is None:
        return None
    prefix = f"{revision}:"
    return tuple(sorted(p.removeprefix(prefix) for p in found.split("\0") if p))


def blob_at(root: Path, revision: str, path: str) -> str | None:
    """A file's text at ``revision`` (a full object id), or None; ``./p`` is from ``root``."""
    if not is_object_id(revision):
        return None
    return _run(root, "cat-file", "blob", f"{revision}:{path}")


def entries_at(root: Path, dirs: Sequence[str], revision: str = "") -> dict[str, str] | None:
    """``{path: blob id}`` under ``dirs`` at ``revision`` (a full object id or ``HEAD``), or as
    staged when it is empty; None when git cannot answer."""
    if revision and revision != _HEAD and not is_object_id(revision):
        return None
    if revision:
        found = _run(root, "ls-tree", "-r", "-z", "--end-of-options", revision, "--", *dirs)
    else:
        found = _run(root, "ls-files", "-s", "-z", "--", *(f":(literal){path}" for path in dirs))
    if found is None:
        return None
    out: dict[str, str] = {}
    for line in filter(None, found.split("\0")):
        head, _, path = line.partition("\t")
        fields = head.split()
        if fields[0] != "160000":  # a submodule is a commit, not a file of this repo
            out[path] = fields[2 if revision else 1]
    return out


def unstaged_paths(root: Path, dirs: Sequence[str]) -> tuple[str, ...] | None:
    """Tracked paths under ``dirs`` whose file differs from what is staged, or None."""
    pathspecs = tuple(f":(literal){path}" for path in dirs)
    found = _run(root, "diff", "--name-only", "-z", "--no-renames", "--", *pathspecs)
    return None if found is None else tuple(sorted(path for path in found.split("\0") if path))


def blob_contents(
    root: Path, blobs: Sequence[str], *, timeout: float = GIT_TIMEOUT
) -> dict[str, bytes] | None:
    """The exact bytes of each blob id, from one git process; None when one of them is not a full
    object id or not in the repo, or git cannot answer."""
    if not all(is_object_id(blob) for blob in blobs):
        return None
    if not blobs:
        return {}
    given = "".join(f"{blob}\n" for blob in blobs).encode()
    found = _run_bytes(root, "cat-file", "--batch", given=given, timeout=timeout)
    if found is None:
        return None
    out: dict[str, bytes] = {}
    at = 0
    for blob in blobs:  # each answer: "<id> blob <size>\n", the bytes, "\n"
        end = found.find(b"\n", at)
        head = found[at:end].split()
        if end < 0 or len(head) != 3 or head[1] != b"blob":
            return None
        at = end + 1 + int(head[2])
        out[blob] = found[end + 1 : at]
        at += 1
    return out


def texts_at(root: Path, base: str) -> dict[str, bytes | None] | None:
    """What each file that now differs from ``base`` (a full object id) held there, None for one
    it did not have; untracked files too, both ends of a rename. None when git cannot answer."""
    since, new = changed_paths(root, base, renames=False), ls_untracked(root)
    held = entries_at(root, (".",), base)
    if since is None or new is None or held is None:
        return None
    changed = sorted({*since, *new})
    texts = blob_contents(root, [held[path] for path in changed if path in held])
    if texts is None:
        return None
    return {path: texts[held[path]] if path in held else None for path in changed}


def changed_between(root: Path, old: str, new: str) -> tuple[str, ...] | None:
    """Paths that differ between two commits (full object ids), both ends of a rename; None when
    git cannot answer, never a partial list."""
    if not (is_object_id(old) and is_object_id(new)):
        return None
    found = _run(
        root, "diff", "--name-only", "-z", "--no-renames", "--end-of-options", old, new, "--"
    )
    if found is None:
        return None
    return tuple(sorted({path for path in found.split("\0") if path}))


def branch_start(root: Path, ref: str = "") -> str | None:
    """The commit ``HEAD`` left ``ref`` at, or the main branch when none is named; None when git
    knows no such ref. A remote's main branch goes first: the local one can lag behind (543)."""
    for name in (ref,) if ref else _MAIN_BRANCHES:
        found = _run(root, "rev-parse", "--verify", "--quiet", "--end-of-options",
                     f"{name}^{{commit}}")  # fmt: skip
        tip = (found or "").strip().splitlines()[-1:]
        if tip and is_object_id(tip[0]):
            start = _run(root, "merge-base", _HEAD, tip[0])
            return start.strip().splitlines()[0] if start and start.strip() else None
    return None


def commit_before(root: Path, moment: datetime) -> str | None:
    """The newest first-parent commit of ``HEAD`` dated on or before ``moment`` (UTC); ``""``
    when none is, None when git cannot answer."""
    stamp = moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = _run(
        root, "log", "-1", "--first-parent", f"--before={stamp}", "--format=%H", revision=_HEAD
    )
    if found is None:
        return None
    sha = found.strip()
    return sha if sha == "" or is_object_id(sha) else None


def paths_at(root: Path, revision: str, directory: str) -> tuple[str, ...] | None:
    """Every file under ``directory`` at ``revision`` (a full object id), relative to ``root``;
    ``()`` when the directory is absent there, None when git cannot answer."""
    # `ls-tree` is handed its pathspec after `--`, so the revision is checked and fenced here.
    if not is_object_id(revision):
        return None
    found = _run(
        root, "ls-tree", "-r", "--name-only", "-z", "--end-of-options", revision, "--", directory
    )
    if found is None:
        return None
    return tuple(sorted(path for path in found.split("\0") if path))


def last_change_of(
    root: Path,
    needle: str,
    *,
    every_ref: bool,
    timeout: float,
    path: str | None = None,
    suffixes: Sequence[str] = (),
) -> tuple[str, str] | None | Literal[False]:
    """The newest commit whose diff adds or removes ``needle`` (``git log -S``): its id and day.

    ``False`` when no commit ever did; ``None`` when git could not answer in ``timeout``.
    """
    scope = ("--all",) if every_ref else ("HEAD",)
    if path:
        tail: tuple[str, ...] = ("--", f":(literal){path}")
    else:
        tail = ("--", *(f":(glob)**/*.{suffix}" for suffix in suffixes)) if suffixes else ()
    found = _run(
        root, "log", *scope, "-1", "--format=%H %cs", f"-S{needle}", *tail, timeout=timeout
    )
    if found is None:
        return None
    sha, _, day = found.strip().partition(" ")
    return (sha, day) if sha else False


@dataclass(frozen=True, slots=True)
class CommitRecord:
    """One commit of a history read: its id, full message, and the paths its diff changed."""

    sha: str
    message: str
    paths: tuple[str, ...]


_LOG_HEAD = re.compile(r"\x01([0-9a-f]{40}|[0-9a-f]{64})\x02(.*)\x03", re.DOTALL)


def commit_log(
    root: Path, revision: str, *, timeout: float = GIT_TIMEOUT
) -> tuple[CommitRecord, ...] | None:
    """Every commit reachable from ``revision`` (a full object id), newest first, with the paths
    each changed; a merge is diffed against its first parent. None when git cannot answer or the
    output is not the shape asked for — a partial history is never returned."""
    found = _run(
        root, "log", "--diff-merges=first-parent", "--no-renames", "--name-only", "-z",
        "--format=%x01%H%x02%B%x03", revision=revision, timeout=timeout,
    )
    if found is None:
        return None
    tokens = found.split("\0")
    if tokens and tokens[-1] in ("", "\n"):
        tokens.pop()
    commits: list[tuple[str, str, list[str]]] = []
    for token in tokens:
        head = _LOG_HEAD.fullmatch(token)
        if head is not None:
            commits.append((head.group(1), head.group(2), []))
        elif not commits or not token:
            return None
        else:
            paths = commits[-1][2]
            paths.append(token.removeprefix("\n") if not paths else token)
    return tuple(CommitRecord(sha, message, tuple(paths)) for sha, message, paths in commits)


@dataclass(frozen=True, slots=True)
class Patch:
    """One commit of a history read with its diff: id, commit time, author, subject, diff text."""

    sha: str
    at: str
    author: str
    subject: str
    diff: str


_PATCH_HEAD = re.compile(
    r"^\x01([0-9a-f]{40}|[0-9a-f]{64})\x02([^\x02\n]*)\x02([^\x02\n]*)\x02([^\n]*)\x03$", re.M
)


def patches(
    root: Path,
    revision: str,
    dirs: Sequence[str],
    *,
    since: str = "",
    attributes: Path | None = None,
    names_only: bool = False,
    timeout: float = GIT_TIMEOUT,
) -> tuple[Patch, ...] | None:
    """Every commit but merges behind ``revision`` that changed ``dirs``, newest first, with its
    diff (no context, no rename pairing), or the changed paths alone, one a line.

    ``attributes`` is a git attributes file that says which language's functions a hunk names.
    """
    shown = ("--name-only",) if names_only else ("-p", "-U0")
    start = (f"--since={since}",) if since else ()
    extra = [f"core.attributesFile={attributes.as_posix()}"] if attributes else []
    if revision != _HEAD and not is_object_id(revision):
        return None
    found = _run(
        root, "log", "--no-merges", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color",
        "--no-show-signature", "--src-prefix=a/", "--dst-prefix=b/", *shown, *start,
        "--format=%x01%H%x02%cI%x02%an%x02%s%x03", "--end-of-options", revision, "--",
        *(f":(literal){path}" for path in dirs), timeout=timeout,
        extra_config=("core.quotePath=false", *extra),
    )  # fmt: skip
    if found is None:
        return None
    parts = _PATCH_HEAD.split(found)
    return tuple(Patch(*parts[at : at + 5]) for at in range(1, len(parts), 5))


_BLAME_LINE = re.compile(r"([0-9a-f]{40}|[0-9a-f]{64}) \d+ (\d+)(?: \d+)?")


def blame_commits(
    root: Path, revision: str, path: str, *, timeout: float = GIT_TIMEOUT
) -> dict[int, str] | None:
    """``{line: commit}`` for every line of ``path`` at ``revision`` (a full object id), or None.

    `git blame` takes no ``--end-of-options``, so the revision is checked here and the path sits
    after ``--``. It honours textconv drivers from the repo's config, so each is overridden (419).
    """
    if not is_object_id(revision):
        return None
    drivers = _run(root, "config", "--name-only", "--get-regexp", r"^diff\..*\.textconv$",
                   empty_exit=1)
    if drivers is None:
        return None
    neutral = tuple(
        f"{key}=cat" for key in drivers.splitlines() if key and "=" not in key
    )
    found = _run(
        root, "blame", "--porcelain", revision, "--", path, timeout=timeout, extra_config=neutral
    )
    if found is None:
        return None
    lines: dict[int, str] = {}
    if not found:
        return lines  # an empty file has no line to blame
    for row in found.split("\n"):
        if row.startswith("\t") or not (head := _BLAME_LINE.fullmatch(row)):
            continue
        lines[int(head.group(2))] = head.group(1)
    if sorted(lines) != list(range(1, len(lines) + 1)):
        return None
    return lines


@functools.cache
def git_version() -> tuple[int, int] | None:
    """``(major, minor)`` of the git on PATH, or None when it cannot be read. Asked once."""
    found = _run(Path.cwd(), "--version")
    match = re.search(r"(\d+)\.(\d+)", found or "")
    return None if match is None else (int(match.group(1)), int(match.group(2)))


def _report(message: str) -> None:
    print(f"code-atlas git: {message}", file=sys.stderr)


def _kill_tree(proc: "subprocess.Popen[Any]") -> None:
    """Kill ``proc``: the whole tree via ``taskkill /T`` on Windows (where a grandchild can hold the
    capture pipe open), just the process elsewhere. Must never itself raise or hang, or a stuck kill
    reintroduces the wedge ``_run`` bounds."""
    if proc.poll() is not None:
        return
    if sys.platform == "win32":
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                creationflags=_CREATE_NO_WINDOW,
                timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            proc.kill()
    else:
        proc.kill()


def git_env(*, system_config: bool = False) -> dict[str, str]:
    """The environment git runs in: every ``GIT_*`` variable dropped, then the hardening set (430).

    A ``GIT_DIR`` or ``GIT_CONFIG_*`` the user's shell carries would redirect reads of the repo
    code-atlas was pointed at; only the variables code-atlas sets itself reach git.
    """
    skipped = ("GIT_CONFIG_NOSYSTEM",) if system_config else ()
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    return {**env, **{k: v for k, v in HARDENED_ENV.items() if k not in skipped}}


def _run(
    root: Path,
    *arguments: str,
    revision: str | None = None,
    system_config: bool = False,
    timeout: float = GIT_TIMEOUT,
    empty_exit: int | None = None,
    extra_config: Sequence[str] = (),
) -> str | None:
    """One read-only, hardened git command, as text. Anything git cannot answer is None, never
    partial.

    ``revision`` goes last, after ``--end-of-options`` and before ``--``, and only as a full
    object id (or ``HEAD``): a value read from the index can never be parsed as an option (419).
    """
    if revision is not None:
        if revision != _HEAD and not is_object_id(revision):
            _report(f"refused revision {revision!r}: not a full object id; git is not asked")
            return None
        arguments = (*arguments, "--end-of-options", revision, "--")
    if arguments[:1] == ("diff",):
        arguments = ("diff", "--no-ext-diff", "--no-textconv", *arguments[1:])
    if arguments[:1] == ("status",):
        arguments = ("--no-optional-locks", *arguments)
    found = _run_bytes(
        root, *arguments, system_config=system_config, timeout=timeout, empty_exit=empty_exit,
        extra_config=extra_config,
    )  # fmt: skip
    if found is None:
        if revision is not None:
            _too_old()
        return None
    text = found.decode("utf-8", "surrogateescape")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _run_bytes(
    root: Path,
    *arguments: str,
    given: bytes | None = None,
    system_config: bool = False,
    timeout: float = GIT_TIMEOUT,
    empty_exit: int | None = None,
    extra_config: Sequence[str] = (),
) -> bytes | None:
    """The one place git starts: hardened, read-only, ``given`` on stdin; None on failure."""
    env = git_env(system_config=system_config)
    hardening = [part for setting in (*HARDENED_CONFIG, *extra_config) for part in ("-c", setting)]
    try:
        proc = subprocess.Popen(
            ["git", *hardening, *arguments],
            cwd=root,
            env=env,
            stdin=subprocess.DEVNULL if given is None else subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=_CREATE_NO_WINDOW,
        )
    except OSError:
        return None
    try:
        stdout, _ = proc.communicate(given, timeout=timeout)
    except subprocess.TimeoutExpired:
        # A wedged git (or a grandchild holding the pipe) never yielded EOF. Kill the tree, then
        # drain briefly so communicate() returns rather than blocking on the now-dead pipe.
        _kill_tree(proc)
        try:
            proc.communicate(timeout=5)
        except (subprocess.SubprocessError, OSError, ValueError):
            pass
        return None
    except (OSError, ValueError):
        _kill_tree(proc)
        return None
    if empty_exit is not None and proc.returncode == empty_exit:
        return b""  # a "found nothing" status (`git grep` exits 1), not a failure
    return stdout if proc.returncode == 0 else None


def _too_old() -> None:
    """A revision call failed: say so when the cause is a git without ``--end-of-options``."""
    version = git_version()
    if version is not None and version < END_OF_OPTIONS_SINCE:
        found = ".".join(map(str, version))
        _report(f"git {found} is older than 2.24 and cannot take --end-of-options; upgrade git")
