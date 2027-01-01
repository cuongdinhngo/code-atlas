"""``redaction.mode: code-only`` (513): the wiki keeps where a ticket touches code, not its words.

Proving path is integration: the real CLI over 470's synthetic repo and index, with tickets that
carry a planted name in every text field. Every name is invented (R2.4).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.test_wiki_anchor import PR_URL, World, _ticket, build_repo
from tests.test_wiki_scope import _world as jira_world
from tests.wiki_scope_jira import FakeJira, issue
from tests.wiki_trackers import hide, jira_config
from wiki_kit import cli, github, graph, harvest, jira
from wiki_kit.config import CONFIG_NAME, ConfigError, load_config
from wiki_kit.shards import read_shard, write_shard
from wiki_kit.ticket import HarvestError, ticket_problems

PLANTED = "Zebulon"
WIKI = Path("wiki")


def _texts() -> list[dict[str, Any]]:
    """Tickets whose text names code and, in every field that holds text, a planted person."""
    rows = [
        _ticket("1", f"Orders for {PLANTED}"),
        _ticket("5", f"Slow for {PLANTED}", f"{PLANTED} saw it, maybe zebulon_helper."),
        _ticket("6", "Check", f"Look at `cancel`, {PLANTED}Smith and src/legacy.php"),
        _ticket("8", f"{PLANTED} cannot cancel"),
        _ticket(
            "9", "Fix", f"Fixes #8 for {PLANTED}, not #77", type="pull_request", state="merged",
            url=PR_URL,
        ),
    ]  # fmt: skip
    for row in rows:
        row["labels"] = [PLANTED]
        row["comments"] = [
            {"created": row["created"], "body": f"{PLANTED}: `\\App\\Orders::place` is slow"}
        ]
        row["changelog"] = [
            {"at": row["created"], "field": "title", "from": PLANTED, "to": row["title"]}
        ]
    return rows


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> World:
    return build_repo(tmp_path_factory.mktemp("code-only") / "repo")


@pytest.fixture
def world(built: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    root = tmp_path / "repo"
    subprocess.run(["cp", "-a", str(built.root), str(root)], check=True)
    monkeypatch.setitem(harvest.FETCHERS, "github", lambda config: _texts())
    return built._replace(root=root)


def _mode(root: Path, mode: str | None) -> None:
    raw: dict[str, Any] = {
        "schema_version": 2,
        "tracker": {
            "kind": "github",
            "project": "example-org/example-repo",
            "key_pattern": "#([0-9]+)",
        },
    }
    if mode is not None:
        raw["redaction"] = {"mode": mode}
    (root / CONFIG_NAME).write_text(json.dumps(raw), encoding="utf-8")
    hide(root)


def _run(root: Path, *argv: str) -> int:
    return cli.main(["--repo", str(root), *argv])


def _written(root: Path) -> str:
    return "\n".join(
        p.read_text(encoding="utf-8") for p in sorted((root / WIKI).rglob("*")) if p.is_file()
    )


def _rows(root: Path, kind: str) -> dict[str, dict[str, Any]]:
    return {r["id"]: r for p in (root / WIKI / kind).glob("*.jsonl") for r in read_shard(root, p)}


def _pipeline(root: Path) -> None:
    for command in ("harvest", "anchor", "records", "fit"):
        assert _run(root, command) == cli.OK, command


# --------------------------------------------------------------------------- what is kept


def test_no_word_of_a_ticket_is_written_or_printed(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _mode(world.root, "off")
    _pipeline(world.root)
    assert PLANTED.lower() in _written(world.root).lower(), "the plant reaches disk with mode off"
    capsys.readouterr()
    _mode(world.root, "code-only")
    _pipeline(world.root)
    assert PLANTED.lower() not in _written(world.root).lower()
    printed = capsys.readouterr()
    assert PLANTED.lower() not in (printed.out + printed.err).lower()
    assert "redaction: code-only" in printed.out


def test_a_code_only_ticket_row(world: World) -> None:
    _mode(world.root, "code-only")
    assert _run(world.root, "harvest") == cli.OK
    row = _rows(world.root, "tickets")["6"]
    assert row == {
        "schema_version": 1,
        "id": "6",
        "source": "github",
        "url": "https://example.test/issues/6",
        "type": "issue",
        "state": "open",
        "created": row["created"],
        "updated": row["updated"],
        "title": "",
        "body": "",
        "labels": [],
        "links": [],
        "named": ["\\App\\Orders::cancel", "\\App\\Orders::place", "src/legacy.php"],
    }
    assert ticket_problems(row) == []
    # #77 is no kept ticket, so the pull request does not say it was named.
    links = _rows(world.root, "tickets")["9"]["links"]
    assert links == [{"rel": "mentions", "target": "8"}]


def test_the_anchors_and_tiers_are_the_ones_the_text_gives(world: World) -> None:
    _mode(world.root, "off")
    _pipeline(world.root)
    full = _rows(world.root, "anchors")
    assert any(row["unresolved"] for row in full.values()), "the text names code that is gone"
    assert full["8"]["prs"] == [PR_URL]
    _mode(world.root, "code-only")
    _pipeline(world.root)
    assert _rows(world.root, "anchors") == {i: r | {"unresolved": []} for i, r in full.items()}
    records = _rows(world.root, "records")
    assert records and all(row["title"] == row["id"] for row in records.values())


def test_a_name_that_left_the_code_is_dropped_not_reported(world: World) -> None:
    _mode(world.root, "code-only")
    assert _run(world.root, "harvest") == cli.OK
    shard = next((world.root / WIKI / "tickets").glob("*.jsonl"))
    rows = [r | {"named": ["\\App\\Gone", "src/gone.php"]} for r in read_shard(world.root, shard)]
    write_shard(world.root, shard, rows)
    assert _run(world.root, "anchor") == cli.OK
    assert all(r["named"] == r["unresolved"] == [] for r in _rows(world.root, "anchors").values())


def test_jira_text_is_read_and_no_history_is_kept(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = {"type": "text", "text": f"{PLANTED} says `cancel` fails"}
    caption = [
        {"type": "mention", "attrs": {"text": f"@{PLANTED}"}},
        {"type": "text", "text": f" {PLANTED} drew `place`"},
    ]
    image = {"type": "mediaSingle", "content": [{"type": "caption", "content": caption}]}
    body = {"type": "doc", "content": [{"type": "paragraph", "content": [text]}, image]}
    tracker = FakeJira(issue("EXAMPLE-1", description=body, labels=[PLANTED], summary=PLANTED))
    config = jira_config(world.root)
    raw = json.loads((world.root / CONFIG_NAME).read_text(encoding="utf-8"))
    raw |= {"schema_version": 2, "redaction": {"mode": "code-only"}}
    (world.root / CONFIG_NAME).write_text(json.dumps(raw), encoding="utf-8")
    assert config.harvest_changelog
    monkeypatch.setitem(harvest.FETCHERS, "jira", lambda c: jira.fetch_tickets(c, tracker))
    assert _run(world.root, "harvest") == cli.OK
    row = _rows(world.root, "tickets")["EXAMPLE-1"]
    assert row["named"] == ["\\App\\Orders::cancel", "\\App\\Orders::place"]
    assert "comments" not in row and "changelog" not in row
    assert PLANTED not in _written(world.root)


# --------------------------------------------------------------------------- extraction refused


def test_fit_says_why_it_quotes_nothing(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    _mode(world.root, "code-only")
    _pipeline(world.root)
    out = capsys.readouterr().out
    assert "extraction: refused, redaction.mode is code-only" in out
    assert "quote:" not in out and "tier mix:" in out


def test_lint_and_show_refuse_what_ticket_text_was_used_for(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _mode(world.root, "off")
    _pipeline(world.root)
    fragment = {
        "schema_version": 1, "id": "1/1", "ticket": "1", "fact": f"{PLANTED} ordered.",
        "quote": PLANTED, "module": "src", "anchors": ["src/orders.php"],
    }  # fmt: skip
    write_shard(world.root, world.root / WIKI / "fragments" / "2026-03.jsonl", [fragment])
    page = world.root / WIKI / "pages" / "src.md"
    page.parent.mkdir()
    front = f"---\nmodule: src\nrevision: {world.head}\ntickets: [1]\nkit: 0\n---\n"
    page.write_text(f'{front}"{PLANTED}" [#1](https://example.test/issues/1)\n', encoding="utf-8")
    _mode(world.root, "code-only")
    capsys.readouterr()
    _pipeline(world.root)
    out = capsys.readouterr().out
    assert "note: removed 1 fragment shard(s)" in out
    assert "note: 1 page(s) kept: `code-atlas-wiki lint` names those to delete" in out
    assert "note: earlier commits and an existing code-atlas index may still hold" in out
    assert not list((world.root / WIKI / "fragments").glob("*"))
    assert _run(world.root, "lint") == cli.LINT_FAILED
    assert "wiki/pages/src.md:1 code-only" in capsys.readouterr().out.splitlines()
    assert _run(world.root, "show", "src") == cli.BROWSE_FAILED
    shown = capsys.readouterr()
    assert PLANTED not in shown.out + shown.err and "delete it" in shown.err
    page.write_text(f"{front}Orders live in src/orders.php:2\n", encoding="utf-8")
    assert _run(world.root, "show", "src") == cli.OK, "a page from the code alone is shown"
    write_shard(world.root, world.root / WIKI / "fragments" / "2026-03.jsonl", [fragment])
    assert _run(world.root, "lint") == cli.LINT_FAILED
    assert "wiki/fragments/2026-03.jsonl:1 code-only" in capsys.readouterr().out.splitlines()
    assert _run(world.root, "harvest") == cli.OK
    assert "earlier commits" not in capsys.readouterr().out, "the switch is said once"


# --------------------------------------------------------------------------- old rows, bad input


READERS = [
    ["anchor"], ["records"], ["fit"], ["weekly"], ["stale"], ["lint"], ["show", "src"],
    ["retrieve", "1"], ["render", "1"], ["before-change", "1"], ["check-answer"],
]  # fmt: skip


@pytest.mark.parametrize("argv", READERS, ids=lambda argv: argv[0])
def test_every_reader_waits_for_a_harvest_in_the_new_mode(
    world: World, argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    _mode(world.root, "off")
    assert _run(world.root, "harvest") == cli.OK
    before = _written(world.root)
    _mode(world.root, "code-only")
    capsys.readouterr()
    assert _run(world.root, *argv) not in (cli.OK, cli.BAD_CONFIG)
    assert "run `code-atlas-wiki harvest` first" in capsys.readouterr().err
    assert _written(world.root) == before


def test_the_list_of_readers_is_every_command_but_harvest() -> None:
    """The briefing's own data is refused after a change of the mode (530); the rules read none."""
    briefing = {name for name in cli.BUILT if name.startswith("brief")}
    others = {"harvest", "rules", "rules-check", "rules-changed", "ask", "feedback"}
    assert {argv[0] for argv in READERS} == cli.BUILT - briefing - others


def test_rows_with_text_under_a_code_only_state_are_refused(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _mode(world.root, "code-only")
    _pipeline(world.root)
    shard = world.root / WIKI / "tickets" / "2026-03.jsonl"
    write_shard(world.root, shard, _texts())
    assert _run(world.root, "anchor") == cli.ANCHOR_FAILED
    err = capsys.readouterr().err
    assert "a ticket was stored with its text" in err and PLANTED not in err


def test_going_back_to_off_leaves_no_state(world: World) -> None:
    _mode(world.root, "code-only")
    _pipeline(world.root)
    assert json.loads((world.root / WIKI / "harvest.json").read_text(encoding="utf-8")) == {
        "schema_version": 1,
        "redaction": "code-only",
    }
    _mode(world.root, "off")
    assert _run(world.root, "fit") == cli.REPORT_FAILED
    _pipeline(world.root)
    assert not (world.root / WIKI / "harvest.json").exists()


def test_without_a_current_index_the_tracker_is_not_asked(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (world.root / ".code-atlas" / "graph.db").unlink()
    monkeypatch.setitem(harvest.FETCHERS, "github", lambda config: pytest.fail("asked"))
    _mode(world.root, "code-only")
    assert _run(world.root, "harvest") == cli.HARVEST_FAILED
    assert "reads the code graph" in capsys.readouterr().err
    assert not (world.root / WIKI / "tickets").exists()


def test_the_mode_needs_a_version_2_config(tmp_path: Path) -> None:
    _mode(tmp_path, "code-only")
    assert load_config(tmp_path).as_dict()["redaction"] == {"mode": "code-only"}
    raw = json.loads((tmp_path / CONFIG_NAME).read_text(encoding="utf-8"))
    (tmp_path / CONFIG_NAME).write_text(json.dumps(raw | {"schema_version": 1}), encoding="utf-8")
    with pytest.raises(ConfigError, match="redaction: needs schema_version 2"):
        load_config(tmp_path)


# --------------------------------------------------------------------------- messages, every mode

BROKEN: list[dict[str, Any]] = [
    {"title": [PLANTED]},
    {"body": {"by": PLANTED}},
    {"created": PLANTED},
    {"updated": f"2026-03-04 {PLANTED}"},
    {"state": [PLANTED]},
    {"id": f"{PLANTED} Smith#"},
    {"labels": [PLANTED, PLANTED]},
    {"labels": PLANTED},
    {"comments": [{"created": PLANTED, "body": PLANTED}]},
    {"comments": [PLANTED]},
    {"changelog": [{"at": PLANTED, "field": "title", "from": PLANTED, "to": ""}]},
    {"links": PLANTED},
    {"named": [PLANTED], "title": PLANTED},
]


@pytest.mark.parametrize("broken", BROKEN, ids=lambda b: "-".join(b))
@pytest.mark.parametrize("mode", ["off", "code-only"])
def test_a_refused_ticket_is_named_by_field_never_by_value(
    world: World,
    broken: dict[str, Any],
    mode: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    row = _ticket("1", "t") | broken
    monkeypatch.setitem(harvest.FETCHERS, "github", lambda config: [row])
    _mode(world.root, mode)
    assert _run(world.root, "harvest") == cli.HARVEST_FAILED
    printed = capsys.readouterr()
    assert PLANTED not in printed.out + printed.err
    assert next(iter(broken)) in printed.err
    assert not (world.root / WIKI / "tickets").exists()


def test_a_jira_reply_is_never_repeated_in_an_error(tmp_path: Path) -> None:
    bad_node = {"type": "doc", "content": [{"type": f"{PLANTED} 1", "content": []}]}
    replies = [
        issue("EXAMPLE-1", created=PLANTED),
        issue("EXAMPLE-1", description=bad_node),
        issue("EXAMPLE-1", issuelinks=[{"outwardIssue": {"key": PLANTED}}]),
        issue("EXAMPLE-1", comment={"comments": [], "total": PLANTED}),
    ]
    config = jira_config(tmp_path)
    for reply in replies:
        with pytest.raises(HarvestError) as raised:
            jira.fetch_tickets(config, FakeJira(reply))
        assert PLANTED not in str(raised.value)
    stray = json.dumps({"issues": [issue(f"{PLANTED}-1")], "isLast": True})
    with pytest.raises(HarvestError) as raised:
        jira.fetch_tickets(config, lambda url: stray)
    assert PLANTED not in str(raised.value)
    assert len(jira.fetch_tickets(config, jira_world())) == 8
    with pytest.raises(HarvestError) as raised:
        github._number({"number": PLANTED})
    assert PLANTED not in str(raised.value)


def test_a_graph_failure_does_not_repeat_the_names_it_was_asked(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    real = subprocess.run

    def failing(argv: list[str], **kwargs: Any) -> Any:
        if argv == graph.BATCH_ARGV and "search_symbol" in kwargs["input"]:
            return subprocess.CompletedProcess(argv, 2, "", f"bad input {PLANTED}")
        return real(argv, **kwargs)

    monkeypatch.setattr(graph.subprocess, "run", failing)
    _mode(world.root, "code-only")
    assert _run(world.root, "harvest") == cli.HARVEST_FAILED
    err = capsys.readouterr().err
    assert "the graph query exited 2" in err and PLANTED not in err
