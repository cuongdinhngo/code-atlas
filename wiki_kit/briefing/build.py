"""``brief-build``: the briefing's data from git, the records, the pull requests and the facts.

A hidden ticket reaches no file, and neither does the text of a ticket about security. A needed
input that is missing or empty stops the build. ``built.json`` is written last: its seal covers the
settings, the hidden keys and the redaction, so a page is refused when one of them changed.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from code_atlas import gitutil
from code_atlas.containment import (
    UnsafeRead,
    make_private_dir,
    read_text,
    require_writable,
    safe_write,
)
from wiki_kit import redact, state
from wiki_kit.anchor import _keys
from wiki_kit.briefing import code_words, records
from wiki_kit.briefing.diffs import Touched, defined, touched, under, unversioned
from wiki_kit.briefing.index import CHANGES, REQUESTS, ROWS, SQL
from wiki_kit.briefing.repo import GIT_TIMEOUT_S, BriefingError, answered, blobs, files_at
from wiki_kit.briefing.settings import Settings, settings
from wiki_kit.browse import BrowseError, read_fragments
from wiki_kit.config import WikiConfig
from wiki_kit.exclusion import private_bytes
from wiki_kit.shards import ShardError, natural_key, read_shard

BUILT = "built.json"
FORMAT = 1
AGAIN = "run code-atlas-wiki brief-build"
_FUNCTIONS = Path(__file__).with_name("functions.gitattributes")
_PREFIX = re.compile(r"^(?:\[[^\]]+\] )?[a-z]+(?:\([^)]*\))?!?:\s*|\s*\(#\d+\)$", re.I)
_REQUEST = re.compile(r"\(#(\d+)\)$")
_HIDDEN_TEXT = re.compile(r"<!--.*?-->", re.S)
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_LONGEST = 900
_MOST_TESTS = 6
_NOT_A_RECORD = ("_template.md", "readme.md")


@dataclass(frozen=True)
class Built:
    """What a build wrote; ``left_out`` counts texts about security, never hidden tickets."""

    revision: str
    rows: int
    changes: int
    requests: int
    objects: int
    left_out: int


@dataclass(frozen=True)
class _Commit:
    patch: gitutil.Patch
    title: str
    keys: list[str]
    request: int
    touched: Touched


def seal(config: WikiConfig) -> str:
    """A hash of all that decides what the data may hold: settings, hidden keys, redaction."""
    parts: list[Any] = [FORMAT, config.briefing, config.key_pattern, config.project]
    parts += [config.redaction_mode, config.pattern_rows()]
    found = hashlib.sha256(json.dumps(parts, sort_keys=True).encode())
    for path in (config.exclude_file, config.terms_file):
        text = private_bytes(config, path, "missing") if path else b""
        found.update(hashlib.sha256(text).digest())
    return found.hexdigest()


def require_current(config: WikiConfig, folder: Path) -> dict[str, Any]:
    """``built.json``, or an error when the data was built under other settings or hidden keys."""
    try:
        built = json.loads(read_text(config.root, folder / BUILT))
    except (UnsafeRead, OSError, ValueError) as error:
        raise BriefingError(f"no finished build here: {AGAIN}") from error
    if not isinstance(built, dict) or built.get("seal") != seal(config):
        raise BriefingError(f"the settings or the hidden keys changed since the build: {AGAIN}")
    return built


def forget_stale(config: WikiConfig) -> None:
    """Delete data built under other hidden keys or settings: no page may read it again."""
    if config.briefing is None:
        return
    data = settings(config).data
    for folder in (data, *sorted(data.glob("at-*"))):
        names = (ROWS, CHANGES, REQUESTS, SQL, code_words.FILE)
        ours = [folder / name for name in names] + sorted(folder.glob("index-*.db"))
        if not any(path.exists() for path in ours):
            continue
        try:
            require_current(config, folder)
        except BriefingError:
            for path in (folder / BUILT, *ours):
                require_writable(config.root, path)
                path.unlink(missing_ok=True)


def folder_of(made: Settings, commit: str = "") -> Path:
    """Where the data lies: a build of the past has its own folder beside today's."""
    return made.data / f"at-{commit[:12]}" if commit else made.data


def _silent(step: str) -> None:
    """A build that nobody watches."""


def build(
    config: WikiConfig,
    keys: frozenset[str],
    commit: str = "",
    say: Callable[[str], None] = _silent,
) -> Built:
    """Write the data as known at ``commit``, or at ``HEAD``; ``say`` hears each step start."""
    if config.redaction_mode == "code-only":
        raise BriefingError("redaction.mode is code-only: a briefing is made of ticket text")
    made = settings(config)
    root, folder = config.root, folder_of(made, commit)
    where = (folder / ROWS).relative_to(root).as_posix()
    if not answered(gitutil.ignored_name(root, where), "say what is ignored"):
        raise BriefingError(f"{made.data.relative_to(root).as_posix()}/ is not gitignored: add it")
    return _Builder(config, made, keys, commit, folder).run(say)


class _Builder:
    def __init__(
        self, config: WikiConfig, made: Settings, keys: frozenset[str], commit: str, folder: Path
    ) -> None:
        self.config, self.s, self.hidden, self.folder = config, made, keys, folder
        self.root, self.at_commit = config.root, commit
        self.revision = commit or answered(gitutil.head_commit(self.root), "name HEAD")
        self.rules = redact.load(config)
        self.people: set[str] = set()
        self.left_out = 0
        self.rows: list[dict[str, Any]] = []

    # ---- what every text goes through

    def _keys(self, text: str) -> list[str]:
        return sorted(_keys(self.s.ticket_key, text), key=natural_key)

    def _shown(self, *texts: str, numbers: Iterable[int] = ()) -> bool:
        """Whether none of ``texts`` names a hidden ticket."""
        if not self.hidden:
            return True
        named = {key.lstrip("#") for text in texts for key in _keys(self.s.ticket_key, text)}
        return not (named | {str(number) for number in numbers}) & self.hidden

    def _clean(self, title: str, *texts: str) -> list[str]:
        """The texts of one ticket or record, redacted together when the config asks for it."""
        given = [unicodedata.normalize("NFC", text) for text in (title, *texts)]
        if self.rules is None:
            return given
        row = {"title": title, "body": "\n".join(texts), "labels": [], "type": "", "state": ""}
        redactor = redact.Redactor(self.rules, row, self.people, Counter())
        return [redactor.text(text) for text in given]

    def _secret(self, *texts: str) -> bool:
        return any(self.s.patterns.leave_out.search(text) for text in texts)

    def _region(self, *texts: str) -> str:
        regions = self.s.regions
        found = [name for name, seen in regions if any(seen.search(text) for text in texts)]
        if len(found) > 1 and len(found) == len(regions):
            return "both"
        return ", ".join(found) or "not stated"

    def _proof(self, told: str) -> str:
        """The label of who confirmed it; the words themselves never reach a row."""
        return next((name for name, _, seen in self.s.confirmed_by if seen.search(told)), "")

    def _row(self, src: str, keys: list[str], text: str, **more: Any) -> None:
        base = {"doc": "", "date": "", "region": "not stated", "title": "", "head": "", "proof": ""}
        ticket = keys[0] if keys else ""
        self.rows.append({"src": src, "ticket": ticket, "keys": keys, "text": text, **base, **more})

    # ---- the build

    def run(self, say: Callable[[str], None]) -> Built:
        say("reading the changes from git")
        commits = self._commits()
        say(f"reading the pull requests of {len(commits)} change(s)")
        requests = self._requests(commits)
        self._change_rows(commits)
        say("reading the records")
        self._record_rows()
        say("reading the wiki's facts")
        self._fact_rows()
        say("reading the SQL objects")
        sql = self._sql(commits)
        if not self.rows:
            raise BriefingError("no change, record or fact with words in it: nothing to show")
        changes = [self._change(commit) for commit in commits]
        say("indexing the words of the code and writing the data")
        self._write(changes, requests, sql)
        return Built(
            self.revision,
            len(self.rows),
            len(changes),
            len(requests),
            len(sql["objects"]),
            self.left_out,
        )

    def _commits(self) -> list[_Commit]:
        """The changes of the code, newest first, a hidden ticket's left out whole."""
        sql = self.s.sql
        code = [*self.s.code_dirs, *sql.dirs, *([sql.migrations_dir] if sql.migrations_dir else [])]
        found = answered(
            gitutil.patches(
                self.root,
                self.revision,
                [*code, *self.s.test_dirs],
                since=self.s.since,
                attributes=_FUNCTIONS,
                timeout=GIT_TIMEOUT_S,
            ),
            "read the history",
        )
        self.people |= {patch.author for patch in found}
        kept = []
        for patch in found:
            number = _REQUEST.search(patch.subject)
            request = int(number[1]) if number else 0
            if not self._shown(patch.subject, numbers=[request]):
                continue
            seen = touched(patch.diff, self.s)
            if any(not under(path, self.s.test_dirs) for path in seen.files):
                title = self._clean(patch.subject)[0]
                kept.append(_Commit(patch, title, self._keys(patch.subject), request, seen))
        if not kept:
            raise BriefingError(
                f"no change under {', '.join(code)} since {self.s.since}: check code_dirs and since"
            )
        titles: dict[str, list[bool]] = defaultdict(list)
        for commit in kept:
            if not self.s.patterns.plain_changes.search(commit.title):
                for key in commit.keys:
                    titles[key].append(self._secret(commit.title))
        self.secret = {key for key, found in titles.items() if all(found)}
        return kept

    def _about_security(self, keys: Collection[str], *texts: str) -> bool:
        hit = self._secret(*texts) or bool(keys) and set(keys) <= self.secret
        self.left_out += hit
        return hit

    def _change(self, commit: _Commit) -> dict[str, Any]:
        seen, tests = commit.touched, self.s.test_dirs
        files = [path for path in seen.files if not under(path, tests)]
        proofs = [path for path in seen.files if under(path, tests)]
        named = self.s.patterns.test_file
        small = len(files) <= self.s.limits.files_per_change
        secret = (
            self._secret(commit.title) or bool(commit.keys) and (set(commit.keys) <= self.secret)
        )
        return {
            "id": commit.patch.sha[:12],
            "at": _utc(commit.patch.at),
            "request": commit.request,
            "title": "" if secret else commit.title,
            "keys": commit.keys,
            "files": files,
            "methods": sorted(m for m in seen.methods if m[0] in files) if small else [],
            "tables": sorted(seen.tables) if small else [],
            "tests": [p for p in proofs if named.search(p.rsplit("/", 1)[-1])][:_MOST_TESTS],
        }

    def _change_rows(self, commits: Sequence[_Commit]) -> None:
        for commit in commits:
            if self.s.patterns.plain_changes.search(commit.title):
                continue
            if self._about_security(commit.keys, commit.title):
                continue
            self._row(
                "change",
                commit.keys,
                _PREFIX.sub("", commit.title),
                doc=commit.patch.sha[:12],
                date=commit.patch.at[:10],
                region=self._region(commit.title),
            )

    # ---- the records

    def _record_rows(self) -> None:
        if not self.s.record_dirs:
            return
        found = files_at(self.root, self.s.record_dirs, self.revision)
        paths = [
            path
            for path in sorted(found)
            if path.lower().endswith(".md") and not path.lower().endswith(_NOT_A_RECORD)
        ]
        if not paths:
            raise BriefingError(f"no Markdown record under {', '.join(self.s.record_dirs)}")
        changed: dict[str, str] = {}
        for patch in answered(
            gitutil.patches(
                self.root,
                self.revision,
                self.s.record_dirs,
                names_only=True,
                timeout=GIT_TIMEOUT_S,
            ),
            "date the records",
        ):
            for path in patch.diff.split("\n"):
                changed.setdefault(path, patch.at[:10])
        contents = blobs(self.root, sorted({found[path] for path in paths}))
        for path in paths:
            text = contents[found[path]].decode("utf-8", "replace").replace("\r\n", "\n")
            self._record(path, text, changed.get(path, ""))

    def _record(self, path: str, text: str, date: str) -> None:
        title = records.title(text)
        name = path.rsplit("/", 1)[-1]
        own = re.split(r"\brelated\b", records.field(text, "ticket"), flags=re.I)[0]
        told = (name, name.upper().replace("_", "-"), title, own)
        keys = list(dict.fromkeys(key for one in told for key in self._keys(one)))
        if not self._shown(path, name.upper().replace("_", "-"), text):
            return
        if self._about_security(keys, title):
            return
        told_region = records.field(text, "region")
        every = len(self.s.regions) > 1 and re.search(r"\bboth\b", told_region, re.I)
        base = "both" if every else self._region(told_region)
        asked = self.s.confirmed_field
        proof = self._proof(records.field(text, asked)) if asked else ""
        kept = [
            (head, piece)
            for head, piece in records.pieces(text, self.s)
            if not self._about_security((), head, piece)
        ]
        shown, *cleaned = self._clean(title, *(part for one in kept for part in one))
        for number, (head, piece) in enumerate(zip(cleaned[::2], cleaned[1::2], strict=True), 1):
            more = {"proof": proof, "doc": path, "date": date, "title": shown, "head": head}
            self._row("docs", keys, piece, **more, region=base)
            fact = self.s.patterns.fact_row.match(piece)
            if not fact or self.s.patterns.guess.fullmatch(fact["basis"]) or not keys:
                continue
            region = self._region(fact["fact"])
            by = (fact.groupdict().get("by") or "").strip()
            more["proof"] = self._proof(by) if by else proof
            self._row(
                "fact",
                keys,
                fact["fact"],
                **more,
                region=base if region == "not stated" else region,
                id=f"{keys[0]}/d{number}",
                by_design=self._by_design(fact["fact"]),
            )

    def _by_design(self, text: str) -> bool:
        known = self.s.patterns
        return bool(known.by_design.search(text)) and not known.undecided.search(text)

    # ---- the kit's own facts

    def _fact_rows(self) -> None:
        """The checked fragments of ``/wiki-extract``, none when it never ran."""
        folder = self.root / self.config.knowledge_dir
        if not any((folder / "fragments").glob("*.jsonl")):
            return
        try:
            state.require_current(self.config, scope=False)
            facts = read_fragments(self.config, self.hidden)
            tickets = {
                row["id"]: row
                for path in sorted((folder / "tickets").glob("*.jsonl"))
                for row in read_shard(self.root, path)
            }
        except (state.StateError, BrowseError, ShardError, UnsafeRead, OSError) as error:
            raise BriefingError(f"the wiki's facts cannot be read: {error}") from error
        cutoff = self._cutoff()
        for fact in facts:
            ticket = tickets.get(fact["ticket"], {})
            made = ticket.get("updated", "")
            if self.at_commit and (not made or _utc(made) > cutoff):
                continue
            key, text = fact["ticket"], fact["fact"]
            if not self._shown(text) or self._about_security([key], text):
                continue
            self._row(
                "fact",
                [key],
                self._clean(text)[0],
                date=ticket.get("created", "")[:10],
                region=self._region(text),
                title=self._clean(ticket.get("title", ""))[0],
                id=fact["id"],
                by_design=self._by_design(text),
            )

    def _cutoff(self) -> str:
        """The commit time of the revision: a build of the past knows nothing later."""
        found = answered(
            gitutil.commit_time(self.root, self.revision), f"date the commit {self.revision[:12]}"
        )
        return _utc(found)

    # ---- the pull requests

    def _requests(self, commits: Sequence[_Commit]) -> list[dict[str, Any]]:
        path = self.s.requests
        if not path:
            return []
        try:
            given = json.loads(read_text(self.root, self.root / path, limit=1 << 30))
        except (UnsafeRead, OSError, ValueError) as error:
            raise BriefingError(f"{path} cannot be read: {error}") from error
        wanted = {"number", "title", "mergedAt", "body"}
        if not isinstance(given, list) or not given:
            raise BriefingError(f"{path} holds no pull request")
        if not all(isinstance(one, dict) and wanted <= one.keys() for one in given):
            raise BriefingError(f"{path}: each pull request needs {', '.join(sorted(wanted))}")
        cutoff = self._cutoff() if self.at_commit else ""
        shown, gone = [], set()
        for one in sorted(given, key=lambda one: int(one["number"])):
            if not one["mergedAt"] or cutoff and _utc(one["mergedAt"]) > cutoff:
                continue
            number, title = int(one["number"]), str(one["title"])
            body = _HIDDEN_TEXT.sub("", str(one["body"] or "").replace("\r", ""))
            if self._shown(title, body, numbers=[number]):
                shown.append(self._request(number, _utc(one["mergedAt"]), title, body))
            else:
                gone.add(number)
        if not shown:
            raise BriefingError(f"{path} holds no pull request merged by then")
        for row in shown:
            row["broke"] = [n for n in row["broke"] if n not in gone]
        return shown

    def _request(self, number: int, at: str, title: str, body: str) -> dict[str, Any]:
        keys = self._keys(title)
        ticket = self._ticket_title(body)
        summary, cause = _section(body, "summary"), _section(body, "(?:root )?cause")
        secret = self._about_security(keys, title, ticket, summary)
        broke = re.search(r"regression (?:from|of)\W*:([^\n]*)", body, re.I)
        region = self._region(title, ticket, summary)
        shown = self._clean(_REQUEST.sub("", title).strip(), ticket, summary, cause)
        title, ticket, summary, cause = shown if not secret else ("", "", "", "")
        return {
            "number": number,
            "at": at,
            "keys": keys,
            "title": title,
            "ticket_title": ticket,
            "summary": summary[:_LONGEST],
            "cause": cause[:_LONGEST],
            "region": region,
            "broke": sorted({int(n) for n in re.findall(r"#(\d+)", broke[1])}) if broke else [],
            "hidden": secret,
        }

    def _ticket_title(self, body: str) -> str:
        """The ticket's own title, where the text quotes it after the ticket's key."""
        for line in body.split("\n"):
            found = self.s.ticket_key.search(line)
            if found and not re.search(r"\w", line[: found.start()].replace("[", "")):
                after = re.match(
                    r"\]?(?:\([^)]*\))?\W{0,3}\s*(?:—|–|-|:)\s*(\[?\w.*)", line[found.end() :]
                )
                if after and not after[1].startswith(("http://", "https://")):
                    return _plain(after[1])
        return ""

    # ---- the SQL objects

    def _sql(self, commits: Sequence[_Commit]) -> dict[str, Any]:
        """Each object with its newest file, and the ones each change redefined."""
        sql, most = self.s.sql, self.s.limits.sql_per_change
        objects: dict[str, list[str]] = {}
        named: dict[str, set[str]] = defaultdict(set)
        if sql.migrations_dir:
            found = files_at(self.root, [sql.migrations_dir], self.revision)
            contents = blobs(self.root, sorted(set(found.values())))
            for path in sorted(found, key=lambda path: natural_key(path.rsplit("/", 1)[-1])):
                for name in defined(contents[found[path]].decode("utf-8", "replace")):
                    objects[name.lower()] = [name, path]
                    named[unversioned(path)].add(name.lower())
        own: dict[str, str] = {}
        if sql.dirs:
            found = files_at(self.root, sql.dirs, self.revision)
            if not found:
                raise BriefingError(f"no file under {', '.join(sql.dirs)}")
            for path in sorted(found):
                if name := self._object(path):
                    objects[name.lower()] = [name, path]
                    own[path] = name.lower()
        changes = {}
        for commit in commits:
            redefined: set[str] = set()
            for path in commit.touched.files:
                if path in own:
                    redefined.add(own[path])
                elif sql.migrations_dir and under(path, [sql.migrations_dir]):
                    made = named.get(unversioned(path), set())
                    redefined |= made if len(made) <= most else set()
            if 0 < len(redefined) <= most:
                changes[commit.patch.sha[:12]] = sorted(redefined)
        return {"objects": objects, "changes": changes}

    def _object(self, path: str) -> str:
        """The object a file of ``sql.dirs`` holds, by its name; its schema is dropped."""
        name, dot, ending = path.rsplit("/", 1)[-1].rpartition(".")
        if not dot or ending.lower() != "sql":
            return ""
        schema = f"{self.s.sql.schema}." if self.s.sql.schema else ""
        return name[len(schema) :] if schema and name.lower().startswith(schema.lower()) else name

    # ---- the files

    def _write(
        self,
        changes: list[dict[str, Any]],
        requests: list[dict[str, Any]],
        sql: dict[str, Any],
    ) -> None:
        folder, root = self.folder, self.root
        make_private_dir(folder)
        (folder / BUILT).unlink(missing_ok=True)
        files: dict[str, str] = {
            ROWS: _lines(self.rows),
            CHANGES: _lines(changes),
            REQUESTS: _lines(requests),
            SQL: json.dumps(sql, sort_keys=True) + "\n",
        }
        for name, text in files.items():
            require_writable(root, folder / name)
            safe_write(folder / name, text, root=root)
        code_words.build(root, folder, self.s.searched_dirs, [self.revision])
        built = {"revision": self.revision, "seal": seal(self.config)}
        safe_write(folder / BUILT, json.dumps(built, sort_keys=True) + "\n", root=root)


def _lines(rows: Iterable[Mapping[str, Any]]) -> str:
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)


def _utc(moment: str) -> str:
    return datetime.fromisoformat(moment).astimezone(UTC).isoformat()


def _plain(text: str) -> str:
    text = re.sub(r"```.*?```|\*\*", "", _LINK.sub(r"\1", text), flags=re.S)
    return re.sub(r"\s+", " ", text).strip()


def _section(body: str, heading: str) -> str:
    """The text under a Markdown heading that starts with ``heading``."""
    found = re.search(rf"^#+ {heading}[^\n]*\n(.*?)(?=^#+ |\Z)", body, re.M | re.S | re.I)
    return _plain(found[1]) if found else ""
