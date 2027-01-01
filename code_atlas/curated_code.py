"""Where the code behind a curated line's anchor stands in the checkout now (541).

The index says which files define a database object. The lines come from its rows while the file is
byte for byte the indexed one, else from parsing the file on disk, so an uncommitted edit counts.
An answer is ``found`` with its spans and fingerprint, ``none`` when what could hold it was read
and does not (``undefined`` when a member's file has no text that could define it either), or
``unknown`` with the reason.
"""

from __future__ import annotations

import copy
import json
import os
import re
import stat
import tempfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path

from code_atlas import contract, curated, gitutil
from code_atlas.adapter import ParseResult
from code_atlas.config import Config
from code_atlas.containment import (
    UnsafeRead,
    make_private_dir,
    read_bytes,
    resolves_inside,
    safe_write,
)
from code_atlas.curated_lines import OBJECT_KINDS, TABLE_KINDS, parts_of
from code_atlas.indexer import (
    contract_rebuild_required,
    file_is_current,
    indexable,
    parse_files,
)
from code_atlas.limits import MAX_FILE_BYTES_CEILING
from code_atlas.store import (
    INDEXED_SUFFIXES_KEY,
    LAST_COMMIT_KEY,
    ROW_LANGUAGE,
    GraphStore,
    Row,
)
from code_atlas.tools.symbol_pointers import (
    declared_precedence,
    migration_version,
    precedence_first,
)

FOUND, NONE, UNKNOWN = "found", "none", "unknown"
NO_INDEX = "there is no index; run code-atlas-build"
OLD_INDEX = "the index is from another version; run code-atlas-build --full"
NO_GIT = "git cannot say what changed since the index was built"
NOT_READ = "its file could not be parsed"

_DEFINITIONS = 1000
_FROM_GIT = 256 * 1024 * 1024  # bytes of committed files taken in one search; the rest is opened
# What stands before a name that is used, not defined: `a->b`, `A::b`, `a.b(`.
_USED = r"(?<!->)(?<!::)(?<!\.)(?<![\w$])"

Node = Mapping[str, object]
Answer = dict[str, object]


def places(config: Config, asks: Sequence[Mapping[str, str]], base: str = "") -> list[Answer]:
    """One answer per ``{"at": ANCHOR}``, ``{"table": NAME}`` or ``{"qname": NAME}``, in order.

    With ``base``, a commit, each ``at`` also gets ``then``: the same answer for that commit (543).
    An ``at`` may bring its ``form``: the pattern, in lower case and with NAME for the name, that
    the text of every file defining it holds. It spares a large file outside the index a parse.
    """
    index = curated.index_of(config.root, config.db_path)
    if index is None:
        return [_unknown(ask, NO_INDEX) for ask in asks]
    with GraphStore(index) as store:
        if contract_rebuild_required(store):
            return [_unknown(ask, OLD_INDEX) for ask in asks]
        look = _Look(config, store)
        for ask in asks:
            if "at" in ask:
                key = (ask["at"].partition(":")[0], _bare(curated.anchor(ask["at"]).name))
                look.forms.setdefault(key, set()).add(ask.get("form", ""))
        anchors = [curated.anchor(ask["at"]) for ask in asks if "at" in ask]
        found = look.code(anchors)
        if base:
            with tempfile.TemporaryDirectory(prefix="code-atlas-") as held:
                old = gitutil.texts_at(config.root, base)
                if old is None:
                    raise ValueError("git cannot read the files of the base commit")
                then = look.before(old, Path(held)).code(anchors)
            found = {at: {**answer, "then": then[at]} for at, answer in found.items()}
        known = look.tables([ask["table"] for ask in asks if "table" in ask])
        return [
            {**ask, "sites": look.sites(ask["qname"])} if "qname" in ask
            else {**ask, "known": known[ask["table"]]} if "table" in ask
            else {**ask, **found.get(ask["at"], {"state": UNKNOWN, "why": "it needs no lookup"})}
            for ask in asks
        ]  # fmt: skip


def _unknown(ask: Mapping[str, str], why: str) -> Answer:
    if "qname" in ask:
        return {**ask, "sites": None, "why": why}
    return {**ask, "known": None} if "table" in ask else {**ask, "state": UNKNOWN, "why": why}


class _Look:
    """One run's lookups: each file is parsed once, with as few adapters as can read it."""

    def __init__(self, config: Config, store: GraphStore) -> None:
        self.forms: dict[tuple[str, str], set[str]] = {}  # by language and bare name
        self._elsewhere: Mapping[str, bytes | None] = {}
        self._held = config.root
        self._config = config
        self._store = store
        self._languages = store.file_languages()
        stored = store.get_meta(INDEXED_SUFFIXES_KEY) or ""
        self._suffixes = [suffix for suffix in stored.split(",") if suffix]
        self._by_suffix = {Path(p).suffix.lower(): lang for p, lang in self._languages.items()}
        self._failed = set(store.failed_paths(_DEFINITIONS))
        self._forget()

    def _forget(self) -> None:
        self._parsed: dict[str, tuple[str, ParseResult] | None] = {}
        self._rows: dict[str, list[Row] | None] = {}
        self._texts: dict[str, list[str]] = {}
        self._drift: tuple[str, ...] | None = None
        self._entries: Mapping[str, str] | None = None
        self._blobs: dict[str, bytes] = {}
        self._sizes: dict[str, int] = {}
        self._git = True

    def before(self, old: Mapping[str, bytes | None], held: Path) -> _Look:
        """The same lookups with the files of ``old`` as they were, None for one that was not
        there; only those an adapter must read are written, to ``held``."""
        look = copy.copy(self)
        look._elsewhere, look._held = old, held
        look._forget()
        return look

    def code(self, anchors: Sequence[curated.Anchor]) -> dict[str, Answer]:
        return {
            **self.members([a for a in anchors if a.kind == curated.MEMBER]),
            **self.objects([a for a in anchors if a.kind == curated.OBJECT]),
        }

    def members(self, anchors: Sequence[curated.Anchor]) -> dict[str, Answer]:
        owned = indexable({a.path for a in anchors}, self._config.root, self._suffixes)
        out: dict[str, Answer] = {}
        for found in anchors:
            held = self._stored(found.path, found.name, _members)
            if found.path in owned and held:
                out[found.at] = self._answer(found.path, held)
        left = [found for found in anchors if found.at not in out]
        self._parse([found.path for found in left if found.path in owned])
        for found in left:
            if found.path not in owned or not self._exists(found.path):
                out[found.at] = {"state": NONE}
                continue
            result = self._result(found.path)
            if result is None:
                out[found.at] = {"state": UNKNOWN, "why": NOT_READ}
            else:
                out[found.at] = self._answer(found.path, _members(result[1].nodes, found.name))
                if out[found.at]["state"] == NONE and self._undefined(found, result[1].nodes):
                    out[found.at]["undefined"] = True
        return out

    def _undefined(self, found: curated.Anchor, nodes: Sequence[Node]) -> bool:
        """Does the file, outside its types' members of that name, have no place to define it?"""
        word = (parts_of(found.name) or [""])[-1]
        types = {
            str(node["qualified_name"]) for node in nodes
            if node.get("kind") in contract.TYPE_KINDS
        }  # fmt: skip
        owned: list[Node] = []
        loose: list[Node] = []
        for node in _members(nodes, word):
            owner = str(node["qualified_name"]).rpartition(contract.MEMBER_SEPARATOR)[0]
            (owned if owner in types else loose).append(node)
        if loose:  # its owner is not in the index: it may be the one asked for
            return False
        return not may_define(self._without(found.path, owned), word)

    def objects(self, anchors: Sequence[curated.Anchor]) -> dict[str, Answer]:
        out: dict[str, Answer] = {}
        for language in sorted({a.at.partition(":")[0] for a in anchors}):
            asked = [a for a in anchors if a.at.partition(":")[0] == language]
            out |= self._objects(language, asked)
        return out

    def _objects(self, language: str, anchors: Sequence[curated.Anchor]) -> dict[str, Answer]:
        """The latest definition of each: files are parsed from the highest version down."""
        names = sorted({_bare(a.name) for a in anchors})
        rows = self._store.nodes_by_names_casefold(names, limit=_DEFINITIONS, language=language)
        fresh = self._defining(self._mentioning(self._changed(), names, language), language)
        gone = {*self._changed(), *(p for p in self._paths(rows) if not self._exists(p))}
        left: dict[str, list[Row]] = {}
        for found in anchors:
            held = [r for r in rows[_bare(found.name)] if r["file_path"] not in gone]
            left[found.at] = _production([
                row for row in (*held, *fresh)
                if row["kind"] in OBJECT_KINDS
                and curated.same_name(str(row["qualified_name"]), found.name)
            ])  # fmt: skip
        absent = [a for a in anchors if not left[a.at]]
        if absent:
            hidden = self._unindexed(language, [_bare(a.name) for a in absent])
            for found in absent:
                left[found.at] = [
                    row for row in hidden
                    if row["kind"] in OBJECT_KINDS
                    and curated.same_name(str(row["qualified_name"]), found.name)
                ]  # fmt: skip
        return self._latest(anchors, left)

    def _latest(
        self, anchors: Sequence[curated.Anchor], left: dict[str, list[Row]]
    ) -> dict[str, Answer]:
        precedence = declared_precedence(self._store)
        out: dict[str, Answer] = {}
        waiting = list(anchors)
        while waiting:
            tops = {a.at: _top(left[a.at], precedence) for a in waiting}
            self._parse(sorted({
                path for a in waiting for path in tops[a.at]
                if not self._stored(path, a.name, _objects)
            }))  # fmt: skip
            again = []
            for found in waiting:
                paths = tops[found.at]
                answer = self._definition(found.name, paths)
                if answer is None and paths:  # the index named a file that no longer defines it
                    left[found.at] = [r for r in left[found.at] if r["file_path"] not in paths]
                    again.append(found)
                else:
                    out[found.at] = answer or (
                        {"state": NONE} if self._git else {"state": UNKNOWN, "why": NO_GIT}
                    )
            waiting = again
        return out

    def _definition(self, name: str, paths: Sequence[str]) -> Answer | None:
        """The one text the files give ``name``; ``None`` when none of them defines it."""
        held: dict[str, Answer] = {}
        for path in paths:
            nodes: Sequence[Node] | None = self._stored(path, name, _objects)
            if not nodes:
                result = self._result(path)
                if result is None:
                    return {"state": UNKNOWN, "why": f"{path} could not be parsed"}
                nodes = _objects(result[1].nodes, name)
            if nodes:
                answer = self._answer(path, nodes)
                held.setdefault(str(answer["sha"]), answer)
        if len(held) > 1:
            files = ", ".join(sorted(str(answer["file"]) for answer in held.values())[:3])
            return {"state": UNKNOWN, "why": f"several files define it, none the latest: {files}"}
        return next(iter(held.values()), None)

    def _answer(self, path: str, nodes: Sequence[Node]) -> Answer:
        if not nodes:
            return {"state": NONE}
        lines, spans = self._lines_of(path), _lines(nodes)
        sha = curated.sha_of("\n".join("\n".join(lines[a - 1 : b]) for a, b in spans))
        return {"state": FOUND, "file": path, "spans": [list(s) for s in spans], "sha": sha}

    def _lines_of(self, path: str) -> list[str]:
        """The file's lines, read once a run: several anchors stand on one file."""
        if path not in self._texts:
            self._texts[path] = self._read(path).split("\n")
        return self._texts[path]

    def tables(self, names: Sequence[str]) -> dict[str, bool | None]:
        """Does the index, or a file changed since, know each table by definition or by use?"""
        bare = sorted({_bare(name) for name in names})
        rows = self._store.nodes_by_names_casefold(bare, limit=_DEFINITIONS) if bare else {}
        plain = {name: name.replace("[", "").replace("]", "") for name in names}
        used = self._store.unlinked_naming(plain.values(), (contract.READS, contract.WRITES))
        known: dict[str, bool | None] = {
            name: _is_table(rows[_bare(name)], name) or plain[name] in used for name in names
        }
        absent = [name for name in names if not known[name]]
        if absent:
            changed = self._mentioning(self._changed(), [_bare(name) for name in absent])
            fresh = self._defining(changed)
            for name in absent:
                known[name] = _is_table(fresh, name)
        return known

    def sites(self, name: str) -> list[Answer]:
        """The symbols a qualified name means: by its whole name, else by the end of it."""
        rows = self._store.nodes_by_qualified_names([name], limit=_DEFINITIONS).get(name) or []
        wanted = parts_of(name)
        if not rows and len(wanted) > 1:
            named = self._store.nodes_by_names_casefold([wanted[-1]], limit=_DEFINITIONS)
            rows = [
                row for held in named.values() for row in held
                if parts_of(str(row["qualified_name"]))[-len(wanted) :] == wanted
            ]  # fmt: skip
        spoken = self._store.language_of_file
        return [
            {
                "path": str(row["file_path"]),
                "name": "" if row["kind"] == contract.FILE_KIND else str(row["qualified_name"]),
                "kind": str(row["kind"]),
                "language": str(row.get(ROW_LANGUAGE) or spoken(str(row["file_path"])) or ""),
            }
            for row in rows
        ]

    # ------------------------------------------------------------------ files

    def _changed(self) -> tuple[str, ...]:
        """Indexable files that differ from the indexed commit, untracked ones too."""
        if self._drift is None:
            root, commit = self._config.root, self._store.get_meta(LAST_COMMIT_KEY)
            since = gitutil.changed_paths(root, commit) if commit else None
            self._git = since is not None
            paths = {*(since or ()), *(gitutil.ls_untracked(root) or ()), *self._elsewhere}
            self._drift = tuple(sorted(indexable(paths, root, self._suffixes)))
        return self._drift

    def _mentioning(
        self, paths: Iterable[str], names: Iterable[str], language: str = ""
    ) -> list[str]:
        wanted = {name.casefold() for name in names}
        held = [
            path for path in paths
            if wanted and (not language or self._language(path) in (language, None))
            and self._exists(path)
        ]  # fmt: skip
        self._load(held)
        out = []
        for path in held:
            text = self._searched(path).casefold()  # once for all names: they can be hundreds
            if any(name in text for name in wanted):
                out.append(path)
        return out

    def _load(self, paths: Sequence[str]) -> None:
        """Take from git what is committed: to open thousands of new files is slow on Windows."""
        if not paths:
            return
        if self._entries is None:
            root = self._config.root
            entries, dirty = gitutil.entries_at(root, (".",), "HEAD"), gitutil.unlike_head(root)
            edited = {*(dirty or ()), *self._elsewhere}
            known = entries if entries is not None and dirty is not None else {}
            self._entries = {path: blob for path, blob in known.items() if path not in edited}
        ids: dict[str, str] = {}
        room = _FROM_GIT
        for path in paths:
            if path not in self._entries or path in self._blobs:
                continue
            try:
                stated = os.lstat(self._config.root / path)
            except OSError:
                continue
            room -= stated.st_size
            if room < 0:
                break
            if stat.S_ISREG(stated.st_mode):  # git holds a link's target, not a text
                ids[path], self._sizes[path] = self._entries[path], stated.st_size
        texts = gitutil.blob_contents(self._config.root, sorted({*ids.values()})) or {}
        self._blobs |= {path: texts[blob] for path, blob in ids.items() if blob in texts}

    def _searched(self, path: str) -> str:
        """The text to look for a name in: git's when the file has its size, else the file's."""
        blob = self._blobs.get(path)
        # A checkout may write CRLF for LF. Any other size is a file that git converts.
        if blob is None or self._sizes[path] not in (len(blob), len(blob) + blob.count(b"\n")):
            return self._read(path)
        return curated.decoded(blob)

    def _defining(self, paths: Sequence[str], language: str = "") -> list[Row]:
        """The symbols these files define now, in the shape of the store's rows."""
        self._parse(paths)
        rows = []
        for path in paths:
            result = self._result(path)
            for node in result[1].nodes if result else ():
                spoken = node.get(ROW_LANGUAGE) or (result[0] if result else "")
                if language in ("", spoken):
                    extra = json.dumps(node.get("extra") or {})
                    rows.append({**node, "file_path": path, "extra": extra})
        return rows

    def _unindexed(self, language: str, names: Sequence[str]) -> list[Row]:
        """Definitions in files the index left out: ignored, over its size limit, or not parsed."""
        listed = {*(gitutil.ls_files(self._config.root) or ()), *self._elsewhere}
        read = set(self._languages) - self._failed
        out = [
            path for path in sorted(listed)
            if self._language(path) == language and path not in read
        ]  # fmt: skip
        whole = replace(self._config, max_file_bytes=MAX_FILE_BYTES_CEILING)
        mentioned = [
            path for path in self._mentioning(out, names, language)
            if self._may_hold(path, language, names)
        ]  # fmt: skip
        self._parse([path for path in mentioned if self._result(path) is None], whole)
        return self._defining(mentioned, language)

    def _may_hold(self, path: str, language: str, names: Sequence[str]) -> bool:
        """Is the form of one of ``names`` in the text? Without a form, only a parse can tell."""
        forms = {name: self.forms.get((language, name), {""}) for name in names}
        if any("" in some for some in forms.values()):
            return True
        text = self._searched(path).casefold()
        held: dict[str, list[str]] = {}
        for name in names:
            for form in forms[name] if name.casefold() in text else ():
                held.setdefault(form, []).append(re.escape(name.casefold()))
        return any(
            re.search(form.replace("NAME", f"(?:{'|'.join(some)})"), text)
            for form, some in held.items()
        )

    def _paths(self, rows: Mapping[str, Sequence[Row]]) -> set[str]:
        return {str(row["file_path"]) for held in rows.values() for row in held}

    def _exists(self, path: str) -> bool:
        if path in self._elsewhere:
            return self._elsewhere[path] is not None
        return os.path.isfile(self._config.root / path)

    def _root(self, path: str) -> Path:
        return self._held if path in self._elsewhere else self._config.root

    def _read(self, path: str) -> str:
        if path in self._elsewhere:
            return curated.decoded(self._elsewhere[path] or b"")
        try:
            return curated.decoded(read_bytes(self._config.root, self._config.root / path))
        except (UnsafeRead, OSError):
            return ""

    def _language(self, path: str) -> str | None:
        return self._languages.get(path) or self._by_suffix.get(Path(path).suffix.lower())

    # ------------------------------------------------------------------ parsing

    def _stored(
        self, path: str, name: str, pick: Callable[[Iterable[Node], str], list[Node]]
    ) -> list[Node] | None:
        """The index's rows for ``name`` when the file is the indexed one, or ``None`` to parse.

        The index keeps the first of two definitions with one name (R5.1), so a name that may be
        defined again outside the lines it gives needs the parse too.
        """
        if path not in self._rows:
            current = path in self._languages and path not in self._failed
            current = current and path not in self._elsewhere
            current = current and file_is_current(self._store, self._config.root, path)
            rows = self._store.nodes_by_file_all(path) if current else []
            unread = any(contract.EMBEDDED_UNREAD_KEY in str(row["extra"]) for row in rows)
            self._rows[path] = rows if rows and not unread else None
        held = pick(self._rows[path] or (), name)
        if not held:
            return None
        text = self._without(path, held)
        return None if _again(text, (parts_of(name) or [""])[-1].strip("[]")) else held

    def _without(self, path: str, nodes: Iterable[Node]) -> str:
        """The file's text with the lines of ``nodes`` left empty."""
        lines = list(self._lines_of(path))
        for first, last in _lines(nodes):
            lines[first - 1 : last] = [""] * (last - first + 1)
        return "\n".join(lines)

    def _result(self, path: str) -> tuple[str, ParseResult] | None:
        found = self._parsed.get(path)
        return found if found is not None and found[1].ok else None

    def _parse(self, paths: Sequence[str], config: Config | None = None) -> None:
        """Parse what is not parsed yet: the owning adapter alone first, then all of them for a
        file it could not read, or that holds a region of another language."""
        config = config or self._config
        todo = [path for path in dict.fromkeys(paths) if self._result(path) is None]
        for root in dict.fromkeys(map(self._root, todo)):
            held = [path for path in todo if self._root(path) == root]
            for path in held:
                self._write(path)
            self._parse_in(replace(config, root=root), held)

    def _write(self, path: str) -> None:
        """Put an old file where its adapter can read it."""
        data, target = self._elsewhere.get(path), self._held / path
        if data is not None and resolves_inside(self._held, target):
            make_private_dir(target.parent)
            safe_write(target, data, root=self._held)

    def _parse_in(self, config: Config, todo: Sequence[str]) -> None:
        groups: dict[str, list[str]] = {}
        for path in todo:
            groups.setdefault(self._language(path) or "", []).append(path)
        for language, held in groups.items():
            command = config.adapter_cmds.get(language)
            if command is not None:
                alone = replace(config, adapter_cmds={language: command})
                self._parsed |= parse_files(alone, held)
        again = [path for path in todo if self._result(path) is None or self._half_read(path)]
        if again:
            self._parsed |= parse_files(config, again)

    def _half_read(self, path: str) -> bool:
        result = self._result(path)
        return result is not None and any(
            contract.EMBEDDED_UNREAD_KEY in extra
            for node in result[1].nodes
            if node.get("kind") == contract.FILE_KIND
            and isinstance(extra := node.get("extra"), dict)
        )


def _bare(name: str) -> str:
    return name.replace("[", "").replace("]", "").strip().rpartition(".")[2]


def _is_table(rows: Iterable[Node], name: str) -> bool:
    return any(
        row["kind"] in TABLE_KINDS and curated.same_name(str(row["qualified_name"]), name)
        for row in rows
    )


def _production(rows: Sequence[Row]) -> list[Row]:
    return [row for row in rows if not row.get("is_test")] or list(rows)


def _top(rows: Sequence[Row], precedence: Sequence[str]) -> list[str]:
    """The files that may hold the running definition: the declared one, the highest migration
    version, or with no version every file."""
    ordered, declared = precedence_first(rows, precedence)
    if declared:
        return [str(ordered[0]["file_path"])]
    versions = {id(row): migration_version(row) for row in rows}
    highest = max((v for v in versions.values() if v is not None), default=None)
    return sorted({str(row["file_path"]) for row in rows if versions[id(row)] == highest})


def _objects(nodes: Iterable[Node], name: str) -> list[Node]:
    return [
        node for node in nodes
        if node.get("kind") in OBJECT_KINDS
        and curated.same_name(str(node["qualified_name"]), name)
    ]  # fmt: skip


def _members(nodes: Iterable[Node], name: str) -> list[Node]:
    """Every member called ``name``; with ``Class::method`` only that class's."""
    wanted = parts_of(name)
    held = [
        node for node in nodes
        if node.get("kind") not in (contract.FILE_KIND, "Namespace")
        and parts_of(str(node["qualified_name"]))[-len(wanted) :] == wanted
    ]  # fmt: skip
    return [node for node in held if node["kind"] in contract.CALLABLE_KINDS] or held


def _again(text: str, word: str) -> bool:
    """May ``word`` be defined in ``text``? Plain text is searched first: the pattern is slow."""
    if text.isascii() and word.isascii() and word.lower() not in text.lower():
        return False
    return re.search(rf"{_USED}{re.escape(word)}(?![\w$])", text, re.I) is not None


def may_define(text: str, word: str) -> bool:
    """As ``_again``, and a member may also be given its code from outside: ``a.word = ...``,
    with a type, as one of several, or only when it has none (``??=``)."""
    more = r"[\"']?\s*(?:[:,][^=\n]{0,200})?(?:\|\||&&|\?\?)?=(?!=)"
    given = rf"(?:->|::|\.){re.escape(word)}{more}"
    return _again(text, word) or re.search(given, text, re.I) is not None


def _lines(nodes: Iterable[Node]) -> list[tuple[int, int]]:
    spans = {(int(str(n["line_start"])), int(str(n["line_end"]))) for n in nodes}
    return sorted(spans)
