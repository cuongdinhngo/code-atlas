"""The ``briefing`` section of ``wiki.config.json``, typed: every value that belongs to one repo."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wiki_kit.briefing.repo import BriefingError
from wiki_kit.briefing.words import DEFAULT_COMMON, Words
from wiki_kit.config import WikiConfig, schema

_SECTION = "briefing"


@dataclass(frozen=True)
class Sql:
    """Where the repo keeps its SQL objects: procedures, functions, views and triggers."""

    dirs: tuple[str, ...] = ()
    schema: str = ""
    migrations_dir: str = ""
    search_dir: str = ""

    def qname(self, name: str) -> str:
        return f"{self.schema}.{name}" if self.schema else name


@dataclass(frozen=True)
class Limits:
    page_characters: int
    files: int
    files_beside: int
    methods: int
    sql_objects: int
    same_code: int
    files_per_change: int
    common_table_share: float
    sql_per_change: int


@dataclass(frozen=True)
class Patterns:
    """What the repo's own headings, tables and ticket words look like; an absent one matches
    nothing."""

    never_suggest: re.Pattern[str]
    answer_headings: re.Pattern[str]
    test_headings: re.Pattern[str]
    test_file: re.Pattern[str]
    fix: re.Pattern[str]
    empty_rows: re.Pattern[str]
    empty_cell: re.Pattern[str]
    fact_row: re.Pattern[str]
    guess: re.Pattern[str]
    declares: re.Pattern[str]
    plain_changes: re.Pattern[str]
    by_design: re.Pattern[str]
    undecided: re.Pattern[str]
    leave_out: re.Pattern[str]
    skipped_headings: re.Pattern[str]
    skipped_lines: re.Pattern[str]
    refuses: re.Pattern[str]


@dataclass(frozen=True)
class Settings:
    root: Path
    data: Path
    ticket_key: re.Pattern[str]
    project: str
    code_dirs: tuple[str, ...]
    test_dirs: tuple[str, ...]
    record_dirs: tuple[str, ...]
    since: str
    sql: Sql
    requests: str
    regions: tuple[tuple[str, re.Pattern[str]], ...]
    words: Words
    limits: Limits
    patterns: Patterns
    plain_methods: frozenset[str]
    class_file_endings: tuple[str, ...]
    confirmed_field: str
    confirmed_by: tuple[tuple[str, str, re.Pattern[str]], ...]  # label, words, what shows it
    rules_file: str
    rules_command: str
    question: str
    routes_dir: str

    @property
    def searched_dirs(self) -> tuple[str, ...]:
        return (*self.code_dirs, *self.sql.dirs)


def _whole(pattern: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w)(?:{pattern})(?!\w)", re.I)


def _filled(node: dict[str, Any], given: Any) -> Any:
    """``given`` with every absent key at its schema default, nested sections included."""
    if "properties" not in node:
        return given
    out = dict(given or {})
    for key, child in node["properties"].items():
        if key in out or "properties" in child:
            out[key] = _filled(child, out.get(key))
        elif "default" in child:
            out[key] = child["default"]
    return out


def settings(config: WikiConfig) -> Settings:
    """The typed section, or ``BriefingError`` when the config has none."""
    if config.briefing is None:
        raise BriefingError(f"wiki.config.json has no {_SECTION!r} section")
    raw = _filled(schema()["properties"][_SECTION], config.briefing)
    sql, words = raw["sql"], raw["words"]
    seen = {key: re.compile(text or r"(?!)", re.I) for key, text in raw["patterns"].items()}
    return Settings(
        root=config.root,
        data=config.root / raw["data_dir"],
        ticket_key=re.compile(config.key_pattern),
        project=config.project,
        code_dirs=tuple(raw["code_dirs"]),
        test_dirs=tuple(raw["test_dirs"]),
        record_dirs=tuple(raw["record_dirs"]),
        since=raw["since"],
        sql=Sql(
            tuple(sql["dirs"]),
            sql["schema"],
            sql["migrations_dir"],
            sql["search_dir"] or sql["migrations_dir"] or next(iter(sql["dirs"]), ""),
        ),
        requests=raw["requests"],
        regions=tuple((row["name"], _whole(row["pattern"])) for row in raw["regions"]),
        words=Words(words["common"] or DEFAULT_COMMON, words["wide_stems"]),
        limits=Limits(**raw["limits"]),
        patterns=Patterns(**seen),
        plain_methods=frozenset(raw["plain_methods"]),
        class_file_endings=tuple(raw["class_file_endings"]),
        confirmed_field=raw["confirmed_field"],
        confirmed_by=tuple(
            (row["label"], row["says"], _whole(row.get("pattern") or re.escape(row["label"])))
            for row in raw["confirmed_by"]
        ),
        rules_file=raw["rules"]["file"],
        rules_command=raw["rules"]["command"],
        question=raw["question"],
        routes_dir=raw["routes_dir"],
    )
