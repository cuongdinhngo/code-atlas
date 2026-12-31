"""The wiki kit skeleton (467): the CLI lists its commands, a bad config fails loud, a shard
round-trips byte-identical, and nothing under ``wiki_kit/`` reaches for a model (R4.1).

Every config and record here is synthetic (R2.4, epic 465 D7).
"""

from __future__ import annotations

import ast
import json
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest

from tests.wiki_trackers import hide
from wiki_kit import cli
from wiki_kit.config import CONFIG_NAME, ConfigError, load_config, schema
from wiki_kit.schema import SchemaError, check_schema
from wiki_kit.shards import (
    ShardError,
    decode,
    encode,
    month_of,
    read_shard,
    shard_path,
    write_shard,
)

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "wiki_kit"
STANDARD = REPO / "docs" / "wiki-standard"
EVERY_COMMAND = ["config", *cli.COMMANDS]
# These read what people wrote and need no config (540, 541): tests/test_wiki_rules*.py.
CONFIGURED = [name for name in EVERY_COMMAND if name not in ("rules", "rules-check")]

MINIMAL: dict[str, Any] = {
    "schema_version": 1,
    "tracker": {
        "kind": "github",
        "project": "example-org/example-repo",
        "key_pattern": "#([0-9]+)",
    },
}
FULL: dict[str, Any] = {
    "schema_version": 3,
    "tracker": {
        "kind": "jira",
        "project": "FIELD",
        "base_url": "https://tracker.example.org",
        "key_pattern": "FIELD-[0-9]+",
        "since": "2026-01-01",
        "scope": {"epics": ["FIELD-10"], "tickets": ["FIELD-42", "FIELD-7"]},
    },
    "harvest": {"comments": False, "changelog": False},
    "redaction": {
        "mode": "redact",
        "terms_file": "kb/.terms",
        "patterns": [{"name": "health-number", "regex": "[A-Z]{3}[0-9]{4}"}],
    },
    "paths": {"knowledge_dir": "kb", "exclude_file": "kb/.hidden"},
    "trust": {"a_resolved_share": 0.5},
    "pages": {"min_tier": "B"},
    "budget": {"tokens_per_ticket": 900, "margin": 0.1},
    "briefing": {
        "data_dir": "kb/briefing",
        "code_dirs": ["app"],
        "test_dirs": ["tests"],
        "record_dirs": ["docs/checks"],
        "since": "2026-01-01T00:00:00Z",
        "sql": {
            "dirs": ["db/procs"],
            "schema": "dbo",
            "migrations_dir": "db/migrations",
            "search_dir": "db",
        },
        "requests": "kb/merged.json",
        "regions": [{"name": "North", "pattern": "north"}],
        "words": {"common": ["the"], "wide_stems": False},
        "limits": {
            "page_characters": 4000,
            "files": 4,
            "files_beside": 2,
            "methods": 3,
            "sql_objects": 1,
            "same_code": 3,
            "files_per_change": 9,
            "common_table_share": 0.5,
            "sql_per_change": 3,
        },
        "patterns": {
            "never_suggest": "[.]css$",
            "answer_headings": "cause",
            "test_headings": "test",
            "empty_rows": "ran",
            "empty_cell": "ok",
            "fact_row": "(?P<fact>.*)/(?P<basis>.*)",
            "guess": "guess",
            "refuses": "refuse",
            "declares": "sub (?P<name>.*)",
            "plain_changes": "chore",
            "test_file": "test",
            "fix": "fix",
            "by_design": "meant",
            "undecided": "maybe",
            "leave_out": "secret",
            "skipped_headings": "how",
            "skipped_lines": "date",
        },
        "plain_methods": ["init"],
        "class_file_endings": [".php"],
        "confirmed_field": "confirmed by",
        "confirmed_by": [{"label": "client", "says": "the client", "pattern": "client|payer"}],
        "rules": {"file": "kb/rules.jsonl", "command": "show {files}"},
        "question": "Who loses access?",
        "routes_dir": "app/routes",
    },
}


def _repo(tmp_path: Path, config: object) -> Path:
    text = config if isinstance(config, str) else json.dumps(config)
    (tmp_path / CONFIG_NAME).write_text(text, encoding="utf-8")
    hide(tmp_path)
    return tmp_path


def _leaves(node: dict[str, Any], prefix: tuple[str, ...] = ()) -> dict[tuple[str, ...], Any]:
    """Every scalar property path the schema declares, with its node."""
    out: dict[tuple[str, ...], Any] = {}
    for key, sub in node.get("properties", {}).items():
        out |= _leaves(sub, (*prefix, key)) if "properties" in sub else {(*prefix, key): sub}
    return out


def _given(node: dict[str, Any], prefix: tuple[str, ...] = ()) -> set[tuple[str, ...]]:
    """Every key path a config sets."""
    out: set[tuple[str, ...]] = set()
    for key, value in node.items():
        out |= _given(value, (*prefix, key)) if isinstance(value, dict) else {(*prefix, key)}
    return out


# --------------------------------------------------------------------------- AC1: --help


def test_help_lists_every_command(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exited:
        cli.main(["--help"])
    assert exited.value.code == 0
    out = capsys.readouterr().out
    listed = re.findall(r"^    ([a-z-]+)\s", out, re.M)
    assert listed == EVERY_COMMAND and len(listed) == 18


def test_the_console_script_is_declared() -> None:
    scripts = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert scripts["scripts"]["code-atlas-wiki"] == "wiki_kit.cli:run"


def test_the_standard_and_the_cli_name_the_same_commands() -> None:
    """Every `code-atlas-wiki X` in the standard is a command, and every command is in its table."""
    text = "".join(p.read_text(encoding="utf-8") for p in sorted(STANDARD.glob("*.md")))
    named = set(re.findall(r"code-atlas-wiki ([a-z][a-z-]*)", text))
    assert named and named <= set(EVERY_COMMAND), sorted(named - set(EVERY_COMMAND))
    table = (STANDARD / "README.md").read_text(encoding="utf-8").split("## Who writes what")[1]
    table = table.split("\n## ")[0]
    for command in EVERY_COMMAND:
        assert f"`{command}`" in table or f"code-atlas-wiki {command}`" in table, command


@pytest.mark.parametrize("command", sorted(set(cli.COMMANDS) - cli.BUILT))
def test_an_unbuilt_command_names_its_ticket(
    command: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.main(["--repo", str(_repo(tmp_path, MINIMAL)), command])
    assert code == cli.NOT_BUILT
    assert f"ticket {cli.COMMANDS[command][1]}" in capsys.readouterr().err


def test_config_prints_the_resolved_config(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--repo", str(_repo(tmp_path, MINIMAL)), "config"]) == cli.OK
    printed = json.loads(capsys.readouterr().out)
    assert printed["paths"] == {"knowledge_dir": "wiki", "exclude_file": "wiki/.hidden-keys"}


# --------------------------------------------------------------------------- AC2: bad config


BAD = [
    pytest.param(None, "no config file", id="missing"),
    pytest.param("{not json", "unreadable", id="malformed"),
    pytest.param('{"schema_version": 1, "schema_version": 1}', "duplicate key", id="dup-key"),
    pytest.param(MINIMAL | {"colour": "red"}, "$: unknown key colour", id="unknown-key"),
    pytest.param(MINIMAL | {"schema_version": 4}, "$.schema_version: 4 not in", id="version"),
    pytest.param({"schema_version": 1}, "$: missing tracker", id="no-tracker"),
    pytest.param(
        MINIMAL | {"tracker": MINIMAL["tracker"] | {"kind": "jira"}}, "missing base_url", id="jira"
    ),
    pytest.param(
        MINIMAL | {"tracker": MINIMAL["tracker"] | {"key_pattern": "(["}},
        "$.tracker.key_pattern: not a regular expression",
        id="regex",
    ),
    pytest.param(MINIMAL | {"pages": {"min_tier": "D"}}, "$.pages.min_tier", id="tier-d"),
    pytest.param(MINIMAL | {"harvest": {"comments": 1}}, "expected boolean", id="type"),
    pytest.param(MINIMAL | {"paths": {"knowledge_dir": "/abs"}}, "repo-relative", id="absolute"),
    pytest.param(MINIMAL | {"paths": {"exclude_file": "../x"}}, "repo-relative", id="escape"),
    pytest.param(MINIMAL | {"paths": {"knowledge_dir": "C:\\w"}}, "repo-relative", id="drive"),
]


@pytest.mark.parametrize("config,expect", BAD)
def test_a_bad_config_fails_loud_naming_the_key(
    config: object, expect: str, tmp_path: Path
) -> None:
    root = tmp_path if config is None else _repo(tmp_path, config)
    with pytest.raises(ConfigError) as raised:
        load_config(root)
    assert any(expect in problem for problem in raised.value.problems), raised.value.problems


@pytest.mark.parametrize("command", CONFIGURED)
def test_every_command_refuses_a_bad_config(
    command: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path, MINIMAL | {"colour": "red", "pages": {"min_tier": "D"}})
    assert cli.main(["--repo", str(root), command]) == cli.BAD_CONFIG
    err = capsys.readouterr().err
    assert "unknown key colour" in err and "$.pages.min_tier" in err, "every problem, at once"


def test_schema_and_semantic_problems_are_reported_together(tmp_path: Path) -> None:
    bad = {"tracker": MINIMAL["tracker"] | {"key_pattern": "("}, "paths": {"exclude_file": "/x"}}
    with pytest.raises(ConfigError) as raised:
        load_config(_repo(tmp_path, MINIMAL | bad | {"colour": "red"}))
    found = " ".join(raised.value.problems)
    assert "unknown key colour" in found and "key_pattern" in found and "exclude_file" in found


def test_a_config_linked_from_outside_the_repo_is_refused(tmp_path: Path) -> None:
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps(MINIMAL), encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / CONFIG_NAME).symlink_to(outside)
    with pytest.raises(ConfigError, match="unreadable"):
        load_config(repo)


def test_absent_keys_take_the_schema_default(tmp_path: Path) -> None:
    resolved = load_config(_repo(tmp_path, MINIMAL | {"schema_version": 2})).as_dict()
    defaults = {
        path: node["default"]
        for path, node in _leaves(schema()).items()
        if "default" in node and path[0] != "briefing"  # test_wiki_briefing.py reads those
    }
    assert len(defaults) == 9, "a default was added or lost; this test reads them from the schema"
    for (section, key), value in defaults.items():
        assert resolved[section][key] == value, (section, key)


def test_a_full_config_survives_unchanged(tmp_path: Path) -> None:
    """Every key the schema declares is carried through: `config` prints the file it read."""
    assert set(_leaves(schema())) == _given(FULL)
    assert load_config(_repo(tmp_path, FULL)).as_dict() == FULL


def test_the_shipped_schema_is_read_from_the_package_and_fully_understood() -> None:
    assert schema() == json.loads((KIT / "wiki.config.schema.json").read_text(encoding="utf-8"))
    check_schema(schema())


@pytest.mark.parametrize(
    "node",
    [
        {"type": "tuple"},
        {"items": {"oneOf": []}},
        {"properties": {"a": {"oneOf": []}}},
        {"additionalProperties": True},
    ],
)
def test_the_validator_refuses_a_schema_it_cannot_read(node: dict[str, Any]) -> None:
    """R6.5: a partial reader fails closed, never reads an unknown keyword as satisfied."""
    with pytest.raises(SchemaError):
        check_schema(node)


# --------------------------------------------------------------------------- AC3: shards


def _ticket(identifier: str, **extra: Any) -> dict[str, Any]:
    return {"schema_version": 1, "id": identifier, "title": f"Synthetic {identifier}"} | extra


def test_a_shard_round_trips_byte_identical(tmp_path: Path) -> None:
    rows = [
        _ticket("10", body="line one\nline two\u2028same field", labels=["b", "a"]),
        _ticket(
            "9", body="café — naïve", comments=[{"body": "ok", "created": "2026-03-04T05:06:07Z"}]
        ),
        _ticket("123", body=""),
    ]
    path = shard_path(tmp_path / "wiki" / "tickets", "2026-03-04T05:06:07Z")
    write_shard(tmp_path, path, rows)
    first = path.read_bytes()
    write_shard(tmp_path, path, read_shard(tmp_path, path))
    assert path.read_bytes() == first
    write_shard(tmp_path, path, list(reversed(read_shard(tmp_path, path))))
    assert path.read_bytes() == first, "input order never reaches the bytes"
    assert read_shard(tmp_path, path) == sorted(rows, key=lambda r: int(r["id"]))


def test_the_canonical_form_is_the_documented_one() -> None:
    data = encode([_ticket("123/10"), _ticket("123/2", body="é")])
    lines = data.decode("utf-8").split("\n")
    assert lines[-1] == "" and data.endswith(b"\n") and b"\r" not in data
    assert lines[0] == '{"body":"é","id":"123/2","schema_version":1,"title":"Synthetic 123/2"}'
    assert json.loads(lines[1])["id"] == "123/10"


def test_a_non_canonical_shard_is_rewritten_canonical() -> None:
    loose = b'{ "title": "t", "id": "2" }\n{"id": "1"}\n'
    assert encode(decode(loose)) == b'{"id":"1"}\n{"id":"2","title":"t"}\n'


@pytest.mark.parametrize(
    "rows,expect",
    [
        ([_ticket("1"), _ticket("1")], "duplicate id"),
        ([{"title": "no id"}], "string id"),
        ([{"id": 7}], "string id"),
        ([_ticket("1", score=float("nan"))], "not JSON compliant"),
    ],
)
def test_encode_refuses_a_bad_record(rows: list[dict[str, Any]], expect: str) -> None:
    with pytest.raises((ShardError, ValueError), match=expect):
        encode(rows)


@pytest.mark.parametrize(
    "data,expect",
    [
        (b'{"id":"1"}', "ends with a newline"),
        (b'{"id":"1"}\n\n', "line 2"),
        (b'{"id":"1","id":"2"}\n', "duplicate key"),
        (b'{"id":"1","x":NaN}\n', "NaN is not JSON"),
        (b'["1"]\n', "not a JSON object"),
        (b'{"id":"1","x":1e400}\n', "out of float range"),
    ],
)
def test_decode_refuses_a_bad_line(data: bytes, expect: str) -> None:
    with pytest.raises(ShardError, match=expect):
        decode(data)


def test_an_empty_shard_is_no_file(tmp_path: Path) -> None:
    path = tmp_path / "tickets" / "2026-03.jsonl"
    write_shard(tmp_path, path, [_ticket("1")])
    write_shard(tmp_path, path, [])
    assert not path.exists() and read_shard(tmp_path, path) == []


def test_a_shard_is_keyed_by_the_created_month_in_utc() -> None:
    assert month_of("2026-12-31T23:59:59Z") == "2026-12"
    for bad in ("2026-13-01T00:00:00Z", "2026-03-04", "2026-03-04T05:06:07+01:00", ""):
        with pytest.raises(ShardError):
            month_of(bad)


def test_a_shard_directory_linked_out_of_the_repo_is_refused(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "wiki").symlink_to(outside)
    with pytest.raises(ValueError, match="refusing to write"):
        write_shard(repo, repo / "wiki" / "2026-03.jsonl", [_ticket("1")])
    assert list(outside.iterdir()) == []


# --------------------------------------------------------------------------- R4.1 over wiki_kit/

LLM_PACKAGES = {"anthropic", "onboarding_llm", "release_check"}
MODEL_TEXT = re.compile(r"claude-[a-z0-9.]|gpt-[0-9]|max_tokens|no preamble", re.I)


def _imported(source: str) -> set[str]:
    tree = ast.parse(source)
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    return {name.split(".")[0] for name in names}


def _kit_modules() -> list[Path]:
    modules = sorted(KIT.rglob("*.py"))
    assert len(modules) >= 5, "the sweep reaches the kit (R6.5)"
    return modules


@pytest.mark.parametrize("module", _kit_modules(), ids=lambda p: p.name)
def test_no_kit_module_imports_an_llm_or_names_a_model(module: Path) -> None:
    source = module.read_text(encoding="utf-8")
    assert not _imported(source) & LLM_PACKAGES
    assert not MODEL_TEXT.search(source)


def test_the_kit_confinement_guard_fires_on_planted_code() -> None:
    assert _imported("import anthropic\nfrom onboarding_llm.prose import x\n") >= LLM_PACKAGES - {
        "release_check"
    }
    assert MODEL_TEXT.search("model = 'claude-" + "sonnet-5'")
