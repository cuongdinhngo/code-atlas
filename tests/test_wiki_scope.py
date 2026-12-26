"""A harvest of named epics and tickets (512), instead of the whole project.

Proving path is integration: the real CLI and the real Jira adapter over a synthetic Jira that
answers the JQL it is sent (`tests/wiki_scope_jira.py`). No tracker is reached (R2.4).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.test_wiki_report import _anchor, _commit
from tests.wiki_scope_jira import FakeJira, issue
from tests.wiki_trackers import github_config, hide, jira_config, jira_tickets
from wiki_kit import cli, harvest, jira
from wiki_kit.config import CONFIG_NAME, ConfigError, load_config
from wiki_kit.shards import read_shard, write_shard
from wiki_kit.ticket import HarvestError

MARCH = Path("wiki") / "tickets" / "2026-03.jsonl"
STATE = Path("wiki") / "harvest.json"
GONE = f"EXAMPLE-{91}"


def _world() -> FakeJira:
    """Epic 1 with children 2, 3 and 3's sub-task 4; epic 5 with child 6; 7 and 8 stand alone."""
    return FakeJira(
        issue("EXAMPLE-1", level=1),
        issue("EXAMPLE-2", "EXAMPLE-1"),
        issue("EXAMPLE-3", "EXAMPLE-1", day="2026-01-05"),
        issue("EXAMPLE-4", "EXAMPLE-3", level=-1),
        issue("EXAMPLE-5", level=1),
        issue("EXAMPLE-6", "EXAMPLE-5"),
        issue("EXAMPLE-7", issuelinks=[{"outwardIssue": {"key": "EXAMPLE-8"}}]),
        issue("EXAMPLE-8"),
    )


def _config(root: Path, scope: Any, **tracker: Any) -> Any:
    config = jira_config(root, **tracker)
    if scope is None:
        return config
    raw = json.loads((root / CONFIG_NAME).read_text(encoding="utf-8"))
    raw["schema_version"] = 2
    raw["tracker"]["scope"] = scope
    (root / CONFIG_NAME).write_text(json.dumps(raw), encoding="utf-8")
    return load_config(root)


def _ids(root: Path, scope: Any, world: FakeJira, **tracker: Any) -> list[int]:
    rows = jira.fetch_tickets(_config(root, scope, **tracker), world)
    return sorted(int(row["id"].split("-")[1]) for row in rows)


# --------------------------------------------------------------------------- what is read


@pytest.mark.parametrize(
    ("scope", "want"),
    [
        ({"epics": ["EXAMPLE-1"]}, [1, 2, 3, 4]),
        ({"tickets": ["EXAMPLE-7"]}, [7]),  # 8 is linked, and is not read
        ({"epics": ["EXAMPLE-1"], "tickets": ["EXAMPLE-2", "EXAMPLE-7"]}, [1, 2, 3, 4, 7]),
        ({"epics": ["EXAMPLE-1", "EXAMPLE-5"]}, [1, 2, 3, 4, 5, 6]),
        ({"tickets": ["EXAMPLE-3"]}, [3]),  # a named ticket brings no sub-task
        ({"tickets": ["EXAMPLE-1"]}, [1]),  # an epic named as a ticket is one ticket
    ],
)
def test_a_scope_reads_its_union_and_nothing_else(
    tmp_path: Path, scope: dict[str, list[str]], want: list[int]
) -> None:
    world = _world()
    assert _ids(tmp_path, scope, world) == want
    assert all('project = "EXAMPLE" AND ' in q or "project != " in q for q in world.asked)


def test_the_jql_of_a_scope(tmp_path: Path) -> None:
    world = _world()
    _ids(tmp_path, {"epics": ["EXAMPLE-1"], "tickets": ["EXAMPLE-7"]}, world, since="2026-02-01")
    assert world.asked == [
        'project = "EXAMPLE" AND key = "EXAMPLE-1"',
        'project = "EXAMPLE" AND key = "EXAMPLE-7"',
        'project = "EXAMPLE" AND parent in ("EXAMPLE-1")',
        'project = "EXAMPLE" AND parent in ("EXAMPLE-1", "EXAMPLE-2", "EXAMPLE-3") '
        'AND created >= "2026-02-01" ORDER BY created ASC, key ASC',
        'project != "EXAMPLE" AND parent in ("EXAMPLE-1")',
    ]


def test_no_scope_sends_the_query_it_always_sent(tmp_path: Path) -> None:
    world = _world()
    assert _ids(tmp_path, None, world) == [1, 2, 3, 4, 5, 6, 7, 8]
    assert world.asked == ['project = "EXAMPLE" ORDER BY created ASC, key ASC']


def test_a_link_out_of_scope_keeps_only_its_key(tmp_path: Path) -> None:
    rows = jira.fetch_tickets(_config(tmp_path, {"tickets": ["EXAMPLE-7"]}), _world())
    assert rows[0]["links"] == [{"rel": "ticket", "target": "EXAMPLE-8"}]


def test_children_past_one_page_and_one_batch_are_all_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(jira, "PARENTS_PER_QUERY", 3)
    children = [issue(f"EXAMPLE-{n}", "EXAMPLE-1") for n in range(10, 17)]
    subs = [issue(f"EXAMPLE-{n + 10}", f"EXAMPLE-{n}", level=-1) for n in range(10, 17)]
    world = FakeJira(issue("EXAMPLE-1", level=1), *children, *subs)
    assert _ids(tmp_path, {"epics": ["EXAMPLE-1"]}, world) == [1, *range(10, 17), *range(20, 27)]
    assert sum("ORDER BY" in q for q in world.asked) == 3  # 8 parents, 3 to a query


def test_since_applies_on_top_and_a_named_ticket_it_drops_is_said(tmp_path: Path) -> None:
    config = _config(
        tmp_path, {"epics": ["EXAMPLE-1"], "tickets": ["EXAMPLE-3"]}, since="2026-02-01"
    )
    got = jira.fetch_tickets(config, _world())
    # 3 is older than `since`; its newer sub-task 4 is kept all the same.
    assert [t["id"] for t in got] == ["EXAMPLE-1", "EXAMPLE-2", "EXAMPLE-4"]
    assert got.notes == ("named in scope but created before since, not kept: EXAMPLE-3",)


def test_children_in_another_project_are_counted_not_read(tmp_path: Path) -> None:
    world = _world()
    world.issues["OTHER-1"] = issue("OTHER-1", "EXAMPLE-1")
    got = jira.fetch_tickets(_config(tmp_path, {"epics": ["EXAMPLE-1"]}), world)
    assert len(got) == 4
    assert got.notes == ("1 child ticket(s) in another project were not read",)


# --------------------------------------------------------------------------- refusals


def test_every_missing_key_is_named(tmp_path: Path) -> None:
    config = _config(tmp_path, {"epics": ["EXAMPLE-9"], "tickets": ["EXAMPLE-7", GONE]})
    with pytest.raises(HarvestError, match=f"not readable.*EXAMPLE-9, {GONE}") as raised:
        jira.fetch_tickets(config, _world())
    assert "EXAMPLE-7" not in str(raised.value)


def test_a_moved_ticket_answers_under_another_key_and_is_missing(tmp_path: Path) -> None:
    moved = json.dumps({"issues": [issue("EXAMPLE-8")], "isLast": True})
    config = _config(tmp_path, {"tickets": ["EXAMPLE-7"]})
    with pytest.raises(HarvestError, match="moved.*EXAMPLE-7"):
        jira.fetch_tickets(config, lambda url: moved)


def test_a_status_that_is_not_about_the_key_is_not_read_as_missing(tmp_path: Path) -> None:
    def refuse(url: str) -> str:
        raise jira.JiraStatus(401)

    with pytest.raises(HarvestError, match="^Jira answered HTTP 401$"):
        jira.fetch_tickets(_config(tmp_path, {"tickets": ["EXAMPLE-7"]}), refuse)


def test_an_epic_that_is_a_story_is_refused(tmp_path: Path) -> None:
    with pytest.raises(HarvestError, match="not an epic: EXAMPLE-7"):
        jira.fetch_tickets(_config(tmp_path, {"epics": ["EXAMPLE-7"]}), _world())
    world = FakeJira(issue("EXAMPLE-1", level=None))  # a reply without the level is trusted
    assert _ids(tmp_path, {"epics": ["EXAMPLE-1"]}, world) == [1]


@pytest.mark.parametrize(
    ("scope", "expect"),
    [
        ({}, "names no epic and no ticket"),
        ({"epics": []}, "$.tracker.scope.epics: fewer than 1"),
        ({"epics": "EXAMPLE-1"}, "expected array"),
        ({"stories": ["EXAMPLE-1"]}, "unknown key stories"),
        ({"tickets": ["EXAMPLE-1", "EXAMPLE-1"]}, "duplicate"),
        ({"tickets": [7]}, "expected string"),
        ({"tickets": ["OTHER-1"]}, "not a key of tracker.project"),
        ({"tickets": ["EXAMPLE-1\n"]}, "not a key of tracker.project"),
        ({"tickets": ['EXAMPLE-1") OR project = "OTHER']}, "not a key of tracker.project"),
        ({"epics": ["example-1"]}, "not a key of tracker.project"),
        ({"epics": ["EXAMPLE-0"]}, "not a key of tracker.project"),
    ],
)
def test_a_bad_scope_is_a_bad_config(tmp_path: Path, scope: Any, expect: str) -> None:
    with pytest.raises(ConfigError) as raised:
        _config(tmp_path, scope)
    assert any(expect in problem for problem in raised.value.problems), raised.value.problems


def test_a_scope_needs_version_2_and_jira(tmp_path: Path) -> None:
    with pytest.raises(ConfigError) as raised:
        jira_config(tmp_path, scope={"tickets": ["EXAMPLE-1"]})
    assert raised.value.problems == ["$.tracker.scope: needs schema_version 2"]
    with pytest.raises(ConfigError) as raised:
        github_config(tmp_path, scope={"tickets": ["1"]})
    assert any("jira only; the github adapter" in p for p in raised.value.problems)


# --------------------------------------------------------------------------- the commands


def _run(root: Path, *argv: str) -> int:
    return cli.main(["--repo", str(root), *argv])


def _serve(monkeypatch: pytest.MonkeyPatch, world: FakeJira) -> None:
    monkeypatch.setitem(harvest.FETCHERS, "jira", lambda c: jira.fetch_tickets(c, world))


def _seed_anchors(root: Path, revision: str) -> None:
    """One anchor and one record line per harvested ticket, as the two commands leave them."""
    ids = [t["id"] for t in read_shard(root, root / MARCH)]
    write_shard(root, root / "wiki/anchors/2026-03.jsonl", [_anchor(i, "C", revision) for i in ids])
    write_shard(root, root / "wiki/records/tickets.jsonl", [{"id": i} for i in ids])


def test_a_ticket_that_leaves_the_scope_leaves_every_shard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _serve(monkeypatch, _world())
    _config(tmp_path, {"epics": ["EXAMPLE-5"], "tickets": ["EXAMPLE-7"]})
    head = _commit(tmp_path, "2026-01-01")
    assert _run(tmp_path, "harvest") == cli.OK
    assert "scope: epics EXAMPLE-5; tickets EXAMPLE-7" in capsys.readouterr().out
    _seed_anchors(tmp_path, head)
    assert _run(tmp_path, "fit") == cli.OK
    out = capsys.readouterr().out.splitlines()
    assert out[1].startswith("scope: epics EXAMPLE-5; tickets EXAMPLE-7 (") and "tickets: 3" in out

    _config(tmp_path, {"tickets": ["EXAMPLE-7"]})
    for command in ("anchor", "records", "fit", "weekly"):
        assert _run(tmp_path, command) != cli.OK
        assert "run `code-atlas-wiki harvest` first" in capsys.readouterr().err, command
    assert _run(tmp_path, "harvest") == cli.OK
    for name in (MARCH, "wiki/anchors/2026-03.jsonl", "wiki/records/tickets.jsonl"):
        assert [r["id"] for r in read_shard(tmp_path, tmp_path / name)] == ["EXAMPLE-7"], name
    assert _run(tmp_path, "fit") == cli.OK


def test_no_scope_leaves_no_state_file_and_dropping_a_scope_removes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _serve(monkeypatch, _world())
    _config(tmp_path, None, since="2026-01-01")
    assert _run(tmp_path, "harvest") == cli.OK
    assert "scope" not in capsys.readouterr().out and not (tmp_path / STATE).exists()
    _config(tmp_path, {"tickets": ["EXAMPLE-7"]}, since="2026-01-01")
    assert _run(tmp_path, "harvest") == cli.OK
    assert json.loads((tmp_path / STATE).read_text(encoding="utf-8")) == {
        "schema_version": 1,
        "scope": {"tickets": ["EXAMPLE-7"]},
        "since": "2026-01-01",
    }
    _config(tmp_path, None)
    assert _run(tmp_path, "fit") == cli.REPORT_FAILED
    assert _run(tmp_path, "harvest") == cli.OK
    assert not (tmp_path / STATE).exists()


def test_a_failed_harvest_keeps_the_old_shards_and_the_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _serve(monkeypatch, _world())
    _config(tmp_path, {"tickets": ["EXAMPLE-7"]})
    assert _run(tmp_path, "harvest") == cli.OK
    before = (tmp_path / MARCH).read_bytes()
    _config(tmp_path, {"tickets": ["EXAMPLE-9"]})
    assert _run(tmp_path, "harvest") == cli.HARVEST_FAILED
    assert "EXAMPLE-9" in capsys.readouterr().err
    assert (tmp_path / MARCH).read_bytes() == before
    assert _run(tmp_path, "anchor") == cli.ANCHOR_FAILED


def test_a_key_in_scope_and_in_the_hidden_file_stops_every_command_unnamed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world()
    _serve(monkeypatch, world)
    _config(tmp_path, {"tickets": ["EXAMPLE-7"]})
    hide(tmp_path, "EXAMPLE-7")
    for command in ("config", "harvest", "fit"):
        assert _run(tmp_path, command) == cli.EXCLUSION_FAILED
        said = "".join(capsys.readouterr())
        assert "tracker.scope names a ticket" in said and "EXAMPLE-7" not in said
    assert world.urls == []


def test_weekly_says_when_the_scope_changed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _serve(monkeypatch, _world())
    _config(tmp_path, {"tickets": ["EXAMPLE-7"]})
    head = _commit(tmp_path, "2026-01-01")
    assert _run(tmp_path, "harvest") == cli.OK
    _seed_anchors(tmp_path, head)
    _commit(tmp_path, "2026-03-01")
    capsys.readouterr()
    assert _run(tmp_path, "weekly", "--since", "2026-03-05") == cli.OK
    out = capsys.readouterr().out
    assert "scope: tickets EXAMPLE-7\n" in out and "scope changed" not in out
    _config(tmp_path, {"tickets": ["EXAMPLE-7", "EXAMPLE-8"]})
    assert _run(tmp_path, "harvest") == cli.OK
    _seed_anchors(tmp_path, head)
    capsys.readouterr()
    assert _run(tmp_path, "weekly", "--since", "2026-03-05") == cli.OK
    out = capsys.readouterr().out
    assert "scope changed since (was tickets EXAMPLE-7)" in out and "1 new" in out


def test_a_broken_state_file_is_refused_and_a_harvest_replaces_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _serve(monkeypatch, _world())
    _config(tmp_path, {"tickets": ["EXAMPLE-7"]})
    assert _run(tmp_path, "harvest") == cli.OK
    good = (tmp_path / STATE).read_bytes()
    (tmp_path / STATE).write_text("[]", encoding="utf-8")
    assert _run(tmp_path, "fit") == cli.REPORT_FAILED
    assert "not a harvest state" in capsys.readouterr().err
    assert _run(tmp_path, "harvest") == cli.OK
    assert (tmp_path / STATE).read_bytes() == good


def test_the_recorded_pages_still_read_the_same_without_a_scope(tmp_path: Path) -> None:
    assert [t["id"] for t in jira_tickets(tmp_path, True, True)] == [
        "EXAMPLE-1",
        "EXAMPLE-2",
        "EXAMPLE-3",
    ]
