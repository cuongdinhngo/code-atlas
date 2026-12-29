"""``wiki.config.json``: read, checked against the shipped schema, defaults filled — or refused.

Every problem is collected and raised at once as ``ConfigError``, so one run names every bad key.
Beyond the schema: duplicate JSON keys, a ``key_pattern`` that does not compile, a path that is
absolute or leaves the repo, and a scope no adapter can honour are refused too.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path, PurePosixPath
from typing import Any

from code_atlas.containment import UnsafeRead, read_text
from wiki_kit.schema import check_schema, errors

CONFIG_NAME = "wiki.config.json"
SCHEMA_NAME = "wiki.config.schema.json"
# What ``redact`` finds without a pattern of the repo's own; a repo's pattern takes another name.
BUILT_IN_CATEGORIES = ("credential", "email", "phone", "date-of-birth", "address")


class ConfigError(ValueError):
    """``wiki.config.json`` is missing, unreadable or invalid; ``problems`` lists every reason."""

    def __init__(self, path: Path, problems: list[str]) -> None:
        self.path = path
        self.problems = problems
        super().__init__(f"{path}: " + "; ".join(problems))


@dataclass(frozen=True)
class Scope:
    """The epics and tickets a harvest reads instead of the whole project (512); sorted."""

    epics: tuple[str, ...]
    tickets: tuple[str, ...]

    @property
    def keys(self) -> frozenset[str]:
        return frozenset(self.epics) | frozenset(self.tickets)

    def as_dict(self) -> dict[str, list[str]]:
        both = {"epics": list(self.epics), "tickets": list(self.tickets)}
        return {name: keys for name, keys in both.items() if keys}

    def __str__(self) -> str:
        return "; ".join(f"{name} {', '.join(keys)}" for name, keys in self.as_dict().items())


@dataclass(frozen=True)
class WikiConfig:
    """The checked config, every optional key resolved to its value or its schema ``default``."""

    root: Path
    schema_version: int
    tracker_kind: str
    project: str
    key_pattern: str
    base_url: str | None
    since: str | None
    harvest_comments: bool
    harvest_changelog: bool
    knowledge_dir: str
    exclude_file: str
    a_resolved_share: float
    min_tier: str
    tokens_per_ticket: int
    margin: float
    scope: Scope | None = None
    redaction_mode: str = "off"
    terms_file: str | None = None
    redaction_patterns: tuple[tuple[str, str], ...] = ()  # (name, regex)
    briefing: dict[str, Any] | None = None  # as written; ``briefing/settings.py`` reads it

    @property
    def code_only(self) -> bool:
        """No ticket text is stored; only the names in it that the graph resolves (513)."""
        return self.redaction_mode == "code-only"

    def pattern_rows(self) -> list[dict[str, str]]:
        return [{"name": name, "regex": regex} for name, regex in self.redaction_patterns]

    def as_dict(self) -> dict[str, Any]:
        """The resolved config in the file's own nesting, for ``code-atlas-wiki config``."""
        tracker = {
            "kind": self.tracker_kind,
            "project": self.project,
            "key_pattern": self.key_pattern,
            "base_url": self.base_url,
            "since": self.since,
            "scope": self.scope.as_dict() if self.scope else None,
        }
        rules: dict[str, Any] = {"mode": self.redaction_mode}
        if self.terms_file is not None:
            rules["terms_file"] = self.terms_file
        if self.redaction_patterns:
            rules["patterns"] = self.pattern_rows()
        redaction = {"redaction": rules}
        return {
            **(redaction if self.schema_version > 1 else {}),  # version 1 refuses the key
            **({"briefing": self.briefing} if self.briefing is not None else {}),
            "schema_version": self.schema_version,
            "tracker": {k: v for k, v in tracker.items() if v is not None},
            "harvest": {"comments": self.harvest_comments, "changelog": self.harvest_changelog},
            "paths": {"knowledge_dir": self.knowledge_dir, "exclude_file": self.exclude_file},
            "trust": {"a_resolved_share": self.a_resolved_share},
            "pages": {"min_tier": self.min_tier},
            "budget": {"tokens_per_ticket": self.tokens_per_ticket, "margin": self.margin},
        }


@cache
def schema() -> dict[str, Any]:
    """The shipped schema, checked once to use only what ``wiki_kit.schema`` implements."""
    text = resources.files("wiki_kit").joinpath(SCHEMA_NAME).read_text(encoding="utf-8")
    loaded: dict[str, Any] = json.loads(text)
    check_schema(loaded)
    return loaded


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    seen: dict[str, Any] = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError(f"duplicate key {key!r}")
        seen[key] = value
    return seen


def _resolved(raw: dict[str, Any], section: str, key: str) -> Any:
    """The value given in the file, else the schema's ``default``, else ``None``."""
    node = schema()["properties"][section]["properties"][key]
    return raw.get(section, {}).get(key, node.get("default"))


def _path_problems(raw: dict[str, Any]) -> list[str]:
    out = []
    for section, key in (
        ("paths", "knowledge_dir"),
        ("paths", "exclude_file"),
        ("redaction", "terms_file"),
    ):
        node = raw.get(section)
        value = node.get(key) if isinstance(node, dict) else None
        out += _path_problem(f"$.{section}.{key}", value)
    return out


def _path_problem(at: str, value: Any) -> list[str]:
    if not isinstance(value, str):
        return []  # absent takes a safe default; a wrong type is the schema's to report
    pure = PurePosixPath(value)
    if pure.is_absolute() or "\\" in value or ".." in pure.parts or re.match(r"^\w:", value):
        return [f"{at}: {value!r} must be repo-relative and stay inside the repo"]
    return []


def _briefing_problems(raw: dict[str, Any]) -> list[str]:
    """A path that leaves the repo, and a pattern that does not compile, in ``briefing``."""
    node = raw.get("briefing")
    if not isinstance(node, dict):
        return []
    if raw.get("schema_version") in (1, 2):
        return ["$.briefing: needs schema_version 3"]
    out = []
    for key in ("data_dir", "requests", "routes_dir", "code_dirs", "test_dirs", "record_dirs"):
        value = node.get(key)
        for path in value if isinstance(value, list) else [value]:
            out += _path_problem(f"$.briefing.{key}", path)
    for section, keys in (("sql", ("migrations_dir", "search_dir", "dirs")), ("rules", ("file",))):
        inner = node.get(section)
        for key in keys:
            value = inner.get(key) if isinstance(inner, dict) else None
            for path in value if isinstance(value, list) else [value]:
                out += _path_problem(f"$.briefing.{section}.{key}", path)
    patterns = node.get("patterns")
    named = (
        {f"patterns.{key}": regex for key, regex in patterns.items()}
        if isinstance(patterns, dict)
        else {}
    )
    named["confirmed_field"] = node.get("confirmed_field")
    for key in ("regions", "confirmed_by"):
        rows = node.get(key)
        for index, row in enumerate(rows if isinstance(rows, list) else []):
            if isinstance(row, dict):
                named[f"{key}[{index}]"] = row.get("pattern")
    for key, regex in named.items():
        if not isinstance(regex, str):
            continue
        at = f"$.briefing.{key}"
        try:
            groups = re.compile(regex).groupindex
        except re.error as error:
            out.append(f"{at}: not a regular expression ({error})")
            continue
        if key == "patterns.fact_row" and regex and not {"fact", "basis"} <= groups.keys():
            out.append(f"{at}: needs the groups `fact` and `basis`")
        if key == "patterns.declares" and regex and "name" not in groups:
            out.append(f"{at}: needs the group `name`")
    return out


def _pattern_problems(raw: dict[str, Any]) -> list[str]:
    tracker = raw.get("tracker")
    pattern = tracker.get("key_pattern") if isinstance(tracker, dict) else None
    if not isinstance(pattern, str):
        return []
    try:
        re.compile(pattern)
    except re.error as error:
        return [f"$.tracker.key_pattern: not a regular expression ({error})"]
    return []


def _scope_problems(raw: dict[str, Any]) -> list[str]:
    """A scope that would be ignored, read too much or reach JQL unchecked (512)."""
    tracker = raw.get("tracker")
    scope = tracker.get("scope") if isinstance(tracker, dict) else None
    if not isinstance(tracker, dict) or not isinstance(scope, dict):
        return []  # absent, or a wrong type the schema reports
    at = "$.tracker.scope"
    out = []
    if raw.get("schema_version") == 1:
        out.append(f"{at}: needs schema_version 2")
    if tracker.get("kind") == "github":
        out.append(f"{at}: jira only; the github adapter always reads the whole repo")
        return out
    if not scope:
        out.append(f"{at}: names no epic and no ticket; remove it to read the whole project")
    key = re.compile(rf"{re.escape(str(tracker.get('project')))}-[1-9][0-9]*")
    for name in ("epics", "tickets"):
        listed = scope.get(name)
        for value in listed if isinstance(listed, list) else []:
            if isinstance(value, str) and not key.fullmatch(value):
                out.append(f"{at}.{name}: {value!r} is not a key of tracker.project")
    return out


def _redaction_problems(raw: dict[str, Any]) -> list[str]:
    if raw.get("schema_version") == 1 and "redaction" in raw:
        return ["$.redaction: needs schema_version 2"]
    rules = raw.get("redaction")
    if not isinstance(rules, dict):
        return []
    out = []
    if rules.get("mode") != "redact":
        given = [key for key in ("terms_file", "patterns") if key in rules]
        out += [f"$.redaction.{key}: read only with mode redact" for key in given]
    paths = raw.get("paths")
    hidden = paths.get("exclude_file") if isinstance(paths, dict) else None
    if "terms_file" in rules and rules["terms_file"] == (hidden or _default("exclude_file")):
        out.append("$.redaction.terms_file: is paths.exclude_file; the two hold different things")
    patterns = rules.get("patterns")
    names = set(BUILT_IN_CATEGORIES)
    for index, row in enumerate(patterns if isinstance(patterns, list) else []):
        name, regex = (row.get("name"), row.get("regex")) if isinstance(row, dict) else (None, None)
        at = f"$.redaction.patterns[{index}]"
        if not isinstance(name, str) or not isinstance(regex, str):
            continue  # the schema reports the shape
        if name in names:
            out.append(f"{at}.name: {name!r} is taken")
        names.add(name)
        try:
            if re.compile(regex).search(""):
                out.append(f"{at}.regex: matches an empty text")
        except re.error as error:
            out.append(f"{at}.regex: not a regular expression ({error})")
    return out


def _default(path_key: str) -> Any:
    return schema()["properties"]["paths"]["properties"][path_key]["default"]


def _scope(tracker: dict[str, Any]) -> Scope | None:
    raw = tracker.get("scope")
    if raw is None:
        return None
    return Scope(tuple(sorted(raw.get("epics", ()))), tuple(sorted(raw.get("tickets", ()))))


def load_config(root: Path) -> WikiConfig:
    """Read ``<root>/wiki.config.json``; raise ``ConfigError`` naming every problem found."""
    path = root / CONFIG_NAME
    if not path.is_file():
        raise ConfigError(path, ["no config file; /wiki-init writes one"])
    try:
        raw = json.loads(read_text(root, path), object_pairs_hook=_no_duplicates)
    except (UnsafeRead, ValueError) as error:  # JSONDecodeError is a ValueError
        raise ConfigError(path, [f"unreadable: {error}"]) from error
    problems = errors(raw, schema())
    if isinstance(raw, dict):
        problems += _pattern_problems(raw) + _path_problems(raw) + _scope_problems(raw)
        problems += _redaction_problems(raw) + _briefing_problems(raw)
    if problems:
        raise ConfigError(path, problems)
    tracker = raw["tracker"]
    return WikiConfig(
        root=root,
        schema_version=raw["schema_version"],
        tracker_kind=tracker["kind"],
        project=tracker["project"],
        key_pattern=tracker["key_pattern"],
        base_url=tracker.get("base_url"),
        since=tracker.get("since"),
        harvest_comments=_resolved(raw, "harvest", "comments"),
        harvest_changelog=_resolved(raw, "harvest", "changelog"),
        knowledge_dir=_resolved(raw, "paths", "knowledge_dir"),
        exclude_file=_resolved(raw, "paths", "exclude_file"),
        a_resolved_share=_resolved(raw, "trust", "a_resolved_share"),
        min_tier=_resolved(raw, "pages", "min_tier"),
        tokens_per_ticket=_resolved(raw, "budget", "tokens_per_ticket"),
        margin=_resolved(raw, "budget", "margin"),
        scope=_scope(tracker),
        redaction_mode=_resolved(raw, "redaction", "mode"),
        terms_file=_resolved(raw, "redaction", "terms_file"),
        redaction_patterns=tuple(
            (row["name"], row["regex"]) for row in raw.get("redaction", {}).get("patterns", ())
        ),
        briefing=raw.get("briefing"),
    )
