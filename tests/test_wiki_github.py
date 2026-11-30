"""The GitHub tracker adapter (468): synthetic raw pages map to the ticket schema, every call is a
paginated GET, and the adapter holds no write verb. No test reaches the network: pages come from
``tests/fixtures/wiki/`` through an injected runner or a faked ``gh`` on PATH (R2.4, D7).
"""

from __future__ import annotations

import ast
import json
import os
import stat
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest

from tests.wiki_trackers import GITHUB_PAGES, endpoint_of, github_config, hide, recorded_gh
from wiki_kit import cli, github, harvest
from wiki_kit.shards import read_shard
from wiki_kit.ticket import HarvestError

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "wiki_kit"
REF = "0123456789abcdef0123456789abcdef01234567"


def _tickets(tmp_path: Path, **tracker: Any) -> dict[str, dict[str, Any]]:
    config = github_config(tmp_path, **tracker)
    return {t["id"]: t for t in github.fetch_tickets(config, recorded_gh())}


# --------------------------------------------------------------------------- AC1: the mapping


def test_an_issue_maps_to_a_ticket(tmp_path: Path) -> None:
    assert _tickets(tmp_path)["9"] == {
        "schema_version": 1,
        "id": "9",
        "source": "github",
        "url": "https://github.com/example-org/example-repo/issues/9",
        "type": "issue",
        "title": "Refund recorded too early",
        "body": "A refund before confirmation left the ledger short.\r\nSteps:\r\n1. refund\r\n"
        "2. confirm",
        "state": "closed",
        "created": "2026-02-27T23:59:59Z",
        "updated": "2026-03-03T11:00:01Z",
        "labels": ["bug", "ledger"],
        "comments": [
            {
                "created": "2026-02-28T09:00:00Z",
                "body": "Confirmed: the ledger is short by the refund.",
            },
            {"created": "2026-03-01T10:00:00Z", "body": "Seen again on the nightly run."},
        ],
        "changelog": [
            {"at": "2026-02-28T00:00:00Z", "field": "labels", "from": "", "to": "bug"},
            {
                "at": "2026-02-28T01:00:00Z",
                "field": "title",
                "from": "Refund early",
                "to": "Refund recorded too early",
            },
            {"at": "2026-03-03T11:00:01Z", "field": "state", "from": "open", "to": "closed"},
        ],
        "links": [{"rel": "commit", "target": REF}],
    }


def test_a_merged_pull_request_maps_to_a_ticket(tmp_path: Path) -> None:
    ticket = _tickets(tmp_path)["10"]
    assert ticket["type"] == "pull_request"
    assert ticket["state"] == "merged"
    assert ticket["url"] == "https://github.com/example-org/example-repo/pull/10"
    assert ticket["body"] == ""  # a null body is empty text
    assert ticket["comments"] == []
    assert ticket["links"] == [{"rel": "commit", "target": "a" * 40}]
    assert [(c["field"], c["from"], c["to"]) for c in ticket["changelog"]] == [
        ("labels", "", "ledger"),
        ("labels", "draft", ""),
        ("state", "open", "closed"),
        ("state", "open", "merged"),
    ]


def test_every_page_is_read_and_events_name_no_person(tmp_path: Path) -> None:
    tickets = _tickets(tmp_path)
    assert sorted(tickets, key=int) == ["3", "9", "10", "12"]  # issues span two pages
    assert tickets["12"]["changelog"] == [
        {"at": "2026-03-15T09:00:00Z", "field": "milestone", "from": "", "to": "Q2"}
    ]
    fields = {c["field"] for t in tickets.values() for c in t["changelog"]}
    assert fields == {"labels", "title", "state", "milestone"}  # `assigned` names a person


def test_since_keeps_tickets_created_on_or_after_it(tmp_path: Path) -> None:
    calls: list[list[str]] = []
    config = github_config(tmp_path, since="2026-01-01")
    tickets = github.fetch_tickets(config, recorded_gh(calls))
    assert sorted(t["id"] for t in tickets) == ["10", "12", "9"]
    issues = next(argv[-1] for argv in calls if endpoint_of(argv) == "issues")
    assert "since=2026-01-01T00%3A00%3A00Z" in issues and "state=all" in issues


def test_comments_off_skips_their_call(tmp_path: Path) -> None:
    calls: list[list[str]] = []
    github.fetch_tickets(github_config(tmp_path, comments=False), recorded_gh(calls))
    assert sorted(endpoint_of(argv) for argv in calls) == ["issues", "issues/events"]


@pytest.mark.parametrize(
    ("label", "reply"),
    [
        ("not JSON", "[{}] garbage"),
        ("not a list", '{"message": "Not Found"}'),
        ("a list of scalars", "[1, 2]"),
        ("a number that is a string", '[{"number": "9"}]'),
        ("a title that is a number", '[{"number": 9, "title": 9}]'),
        ("labels that are not a list", '[{"number": 9, "title": "t", "labels": "bug"}]'),
        ("labels that are strings", '[{"number": 9, "title": "t", "labels": ["bug"]}]'),
    ],
)
def test_a_reply_of_the_wrong_shape_fails_closed(tmp_path: Path, label: str, reply: str) -> None:
    config = github_config(tmp_path)
    with pytest.raises(HarvestError):
        github.fetch_tickets(config, lambda argv: reply)


@pytest.mark.parametrize("project", ["example-org", "a/b/c", "../x", "a/..", "a b/c", "a/b?x=1"])
def test_a_project_that_is_not_owner_name_is_refused(tmp_path: Path, project: str) -> None:
    config = github_config(tmp_path, project=project)
    with pytest.raises(HarvestError, match="owner/name"):
        github.fetch_tickets(config, recorded_gh())


# --------------------------------------------------------------------------- AC2: no write verb


def test_every_call_is_a_paginated_get_of_an_allow_listed_endpoint(tmp_path: Path) -> None:
    calls: list[list[str]] = []
    github.fetch_tickets(github_config(tmp_path, since="2026-01-01"), recorded_gh(calls))
    assert len(calls) == 3
    for argv in calls:
        assert argv[:5] == ["gh", "api", "--method", "GET", "--paginate"]
        assert len(argv) == 6
        github.require_read_only(argv)


WRITES = {
    "a POST": ["gh", "api", "--method", "POST", "--paginate", "repos/a/b/issues?x=1"],
    "a field (turns gh api into a POST)": [
        *github.READ_ONLY,
        "-f",
        "title=x",
        "repos/a/b/issues?x=1",
    ],
    "an input body": [*github.READ_ONLY, "--input", "repos/a/b/issues?x=1"],
    "another gh command": ["gh", "issue", "edit", "1", "--add-label", "x"],
    "an endpoint off the list": [*github.READ_ONLY, "repos/a/b/issues/1/lock?x=1"],
    "a full URL": [*github.READ_ONLY, "https://api.github.com/repos/a/b/issues?x=1"],
    "graphql": [*github.READ_ONLY, "graphql"],
    "no query": [*github.READ_ONLY, "repos/a/b/issues"],
    "a dot-dot segment": [*github.READ_ONLY, "repos/a/../issues?x=1"],
    "a dot segment": [*github.READ_ONLY, "repos/a/./issues?x=1"],
}


@pytest.mark.parametrize("label", sorted(WRITES))
def test_require_read_only_refuses_every_other_argv(label: str) -> None:
    with pytest.raises(HarvestError, match="refused"):
        github.require_read_only(WRITES[label])


WRITE_WORDS = frozenset(
    {"POST", "PUT", "PATCH", "DELETE", "-X", "-f", "-F", "--field", "--raw-field", "--input"}
)


def test_the_adapter_holds_no_write_verb() -> None:
    """No write word in the kit; the gh spawn checks its argv, the graph spawn's argv is fixed."""
    spawns = []
    for path in sorted(KIT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        words = {
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        assert not words & WRITE_WORDS, (path.name, sorted(words & WRITE_WORDS))
        spawns += [
            (path.name, node.func.attr)
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "subprocess"
        ]
    assert spawns == [("github.py", "run"), ("graph.py", "run")]
    run_gh = next(
        node
        for node in ast.walk(ast.parse((KIT / "github.py").read_text(encoding="utf-8")))
        if isinstance(node, ast.FunctionDef) and node.name == "run_gh"
    )
    first = run_gh.body[1]  # body[0] is the docstring
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call)
    assert ast.unparse(first.value.func) == "require_read_only"
    # The sweep sees a planted word (R6.5).
    planted = ast.parse('ARGS = ["gh", "api", "-X", "POST"]')
    found = {n.value for n in ast.walk(planted) if isinstance(n, ast.Constant)}
    assert found & WRITE_WORDS == {"-X", "POST"}


# --------------------------------------------------------------------------- the real spawn

FAKE_GH = """\
import json, os, sys, time
with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(),
                          "prompt": os.environ.get("GH_PROMPT_DISABLED")}) + "\\n")
mode = os.environ.get("FAKE_GH_MODE", "")
if mode == "fail":
    print("HTTP 401: Bad credentials", file=sys.stderr)
    sys.exit(1)
if mode == "hang":
    time.sleep(30)
pages = json.load(open(os.environ["FAKE_GH_PAGES"], encoding="utf-8"))
endpoint = sys.argv[-1].split("?", 1)[0].split("/", 3)[3]
sys.stdout.write("".join(json.dumps(page) for page in pages[endpoint]))
"""


@pytest.fixture
def fake_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A `gh` on PATH that serves the recorded pages and logs each call; returns the log."""
    if sys.platform == "win32":
        pytest.skip("a shebang script stands in for gh; the suite is POSIX (AGENTS.md)")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "gh"
    script.write_text(f"#!{sys.executable}\n{FAKE_GH}", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    log = tmp_path / "gh.log"
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("FAKE_GH_LOG", str(log))
    monkeypatch.setenv("FAKE_GH_PAGES", str(GITHUB_PAGES))
    return log


def test_the_real_spawn_reads_through_a_faked_gh(tmp_path: Path, fake_gh: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    config = github_config(repo)
    assert github.fetch_tickets(config) == github.fetch_tickets(config, recorded_gh())
    calls = [json.loads(line) for line in fake_gh.read_text(encoding="utf-8").splitlines()]
    assert len(calls) == 3  # one per endpoint; the recorded runner logs nothing
    for call in calls:
        assert call["argv"][:4] == ["api", "--method", "GET", "--paginate"]
        assert Path(call["cwd"]).resolve() == Path(tempfile.gettempdir()).resolve()
        assert call["prompt"] == "1"


def test_a_gh_failure_is_a_harvest_error_naming_it(
    tmp_path: Path, fake_gh: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_GH_MODE", "fail")
    with pytest.raises(HarvestError, match="gh exited 1: HTTP 401: Bad credentials"):
        github.run_gh([*github.READ_ONLY, "repos/a/b/issues?per_page=100"])


def test_a_gh_that_hangs_is_stopped_by_the_timeout(
    tmp_path: Path, fake_gh: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_GH_MODE", "hang")
    monkeypatch.setattr(github, "GH_TIMEOUT_S", 0.5)
    with pytest.raises(HarvestError, match="no answer within"):
        github.run_gh([*github.READ_ONLY, "repos/a/b/issues?per_page=100"])


def test_a_missing_gh_says_how_to_install_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(HarvestError, match="gh not found"):
        github.run_gh([*github.READ_ONLY, "repos/a/b/issues?per_page=100"])


def test_the_spawn_refuses_a_write_before_running_anything(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(github.subprocess, "run", lambda *a, **k: pytest.fail("spawned"))
    with pytest.raises(HarvestError, match="refused"):
        github.run_gh(WRITES["a POST"])


# --------------------------------------------------------------------------- harvest


def _harvest_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **tracker: Any) -> Path:
    github_config(tmp_path, **tracker)
    fetch = lambda config: github.fetch_tickets(config, recorded_gh())  # noqa: E731
    monkeypatch.setitem(harvest.FETCHERS, "github", fetch)
    return tmp_path


def _shards(root: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted((root / "wiki" / "tickets").glob("*.jsonl"))}


def test_harvest_writes_one_shard_per_created_month(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _harvest_repo(tmp_path, monkeypatch)
    assert cli.main(["--repo", str(root), "harvest"]) == cli.OK
    assert "harvested 4 ticket(s) into 3 shard(s)" in capsys.readouterr().out
    first = _shards(root)
    assert sorted(first) == ["2025-12.jsonl", "2026-02.jsonl", "2026-03.jsonl"]
    march = read_shard(root, root / "wiki" / "tickets" / "2026-03.jsonl")
    assert [t["id"] for t in march] == ["10", "12"]
    assert cli.main(["--repo", str(root), "harvest"]) == cli.OK
    assert _shards(root) == first  # the same tracker, the same bytes (R4.2)


def test_harvest_removes_a_shard_no_ticket_falls_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _harvest_repo(tmp_path, monkeypatch)
    assert cli.main(["--repo", str(root), "harvest"]) == cli.OK
    kept = root / "wiki" / "tickets" / "notes.jsonl"
    kept.write_text("{}\n", encoding="utf-8")
    github_config(root, since="2026-01-01")
    assert cli.main(["--repo", str(root), "harvest"]) == cli.OK
    assert sorted(_shards(root)) == ["2026-02.jsonl", "2026-03.jsonl", "notes.jsonl"]
    assert kept.read_text(encoding="utf-8") == "{}\n"  # only a month's shard is ever removed


def test_harvest_writes_nothing_when_a_ticket_breaks_the_schema(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    github_config(tmp_path)

    def broken(config: Any) -> list[dict[str, Any]]:
        tickets = github.fetch_tickets(config, recorded_gh())
        tickets[0]["author"] = "someone"
        return tickets

    monkeypatch.setitem(harvest.FETCHERS, "github", broken)
    assert cli.main(["--repo", str(tmp_path), "harvest"]) == cli.HARVEST_FAILED
    assert "unknown field author" in capsys.readouterr().err
    assert not (tmp_path / "wiki" / "tickets").exists()


def test_harvest_refuses_a_duplicate_id(tmp_path: Path) -> None:
    config = github_config(tmp_path)
    twice = lambda c: github.fetch_tickets(c, recorded_gh()) * 2  # noqa: E731
    with pytest.raises(HarvestError, match="duplicate ticket id"):
        harvest.harvest(config, twice, frozenset())


def test_a_tracker_that_cannot_be_read_exits_4(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    github_config(tmp_path)
    monkeypatch.setitem(
        harvest.FETCHERS, "github", lambda c: github.fetch_tickets(c, lambda argv: "oops")
    )
    assert cli.main(["--repo", str(tmp_path), "harvest"]) == cli.HARVEST_FAILED
    assert "not JSON" in capsys.readouterr().err


def test_a_jira_harvest_names_the_ticket_that_builds_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = {
        "schema_version": 1,
        "tracker": {
            "kind": "jira",
            "project": "FIELD",
            "base_url": "https://tracker.example.org",
            "key_pattern": "FIELD-[0-9]+",
        },
    }
    (tmp_path / "wiki.config.json").write_text(json.dumps(config), encoding="utf-8")
    hide(tmp_path)
    assert cli.main(["--repo", str(tmp_path), "harvest"]) == cli.NOT_BUILT
    assert "ticket 469" in capsys.readouterr().err
