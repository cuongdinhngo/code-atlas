"""``code-atlas-wiki feedback``: the pull request section about the wiki (551). Made-up names."""

from __future__ import annotations

import io
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

from code_atlas import asks, gitfiles
from code_atlas.hooks import ask as hook
from tests.curated_repo import DOMAINS, coded, commit, decision, fact, git, write_lines
from tests.wiki_trackers import github_config, hide
from wiki_kit import cli

REFUND = "src/Refund.php"
CART = "src/cart.js"
LIMIT = f"{REFUND}::limit"
BEFORE = f"raise the number in {LIMIT}, as Erika wants"
HEADING = "## Wiki feedback & improve"
ALL = ["Asked", "Question before", "Shown", "Used", "Not used", "Wrong or misleading", "Missing"]
Capture = pytest.CaptureFixture[str]


@pytest.fixture(autouse=True)
def session(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CA_SESSION", raising=False)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "one")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """The curated repo on ``feat/a``, where one application file has changed."""
    (tmp_path / "repo").mkdir()
    root = coded(tmp_path / "repo")
    write_lines(root, "orders/facts", fact("orders.1", code=[{"at": LIMIT}]))
    write_lines(root, "orders/decisions", decision(code=[{"at": LIMIT}]))
    (root / "wiki/domains.json").write_text(
        json.dumps(DOMAINS | {"ask": {"folders": {"src/": ""}, "skip_branches": ["hotfix/*"]}}),
        encoding="utf-8",
    )
    commit(root)
    git(root, "switch", "-qc", "feat/a")
    touch(root)
    return root


def touch(root: Path, name: str = REFUND) -> None:
    path = root / name
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")


def asked(capsys: Capture, root: Path, *argv: str) -> dict[str, Any]:
    assert cli.main(["ask", *argv, "--repo", str(root)]) == 0
    capsys.readouterr()
    found = gitfiles.checkout(root)
    last = asks.entries(found.main if found else root)[-1]
    return {"id": last.id, **last.body}


def said(capsys: Capture, root: Path) -> dict[str, str]:
    """What the section says behind each of its names."""
    capsys.readouterr()
    assert cli.main(["feedback", "--repo", str(root)]) == 0
    out = capsys.readouterr().out
    first, *rest = out.splitlines()
    assert first == HEADING
    rows = [line for line in rest if line]
    assert all(line.startswith("- **") for line in rows)
    return dict(line.removeprefix("- **").split(":** ", 1) for line in rows)


def note(root: Path, kind: str, **body: Any) -> None:
    held = {"sessions": asks.sessions({"CLAUDE_CODE_SESSION_ID": "one"}), **body}
    asks.add(root, asks.new(kind, "feat/a", held))


def test_an_ask_fills_the_first_three_and_leaves_four_to_the_author(
    repo: Path, capsys: Capture
) -> None:
    one = asked(capsys, repo, LIMIT, "--question", "2", "--before", BEFORE)
    got = said(capsys, repo)
    assert list(got) == ALL
    assert got["Asked"] == f"yes (`{one['id']}`, wiki `{one['wiki']}`)"
    assert got["Question before"] == "2"
    assert one["shown"] and all(f"`{id}`" in got["Shown"] for id in one["shown"])
    assert all("to fill in" in got[name] for name in ALL[3:])


def test_the_words_of_the_author_never_show(repo: Path, capsys: Capture) -> None:
    more = ["--not-clean", "Otto told me", "--role", "Chief"]
    asked(capsys, repo, LIMIT, "--question", "2", "--before", BEFORE, *more)
    got = said(capsys, repo)
    text = " ".join(got.values())
    assert not any(word in text for word in ("Erika", "raise", "Otto", "Chief", REFUND))
    assert got["Question before"] == "2 (not a first look)"


def test_nothing_shown_leaves_one_field_to_the_author(repo: Path, capsys: Capture) -> None:
    asked(capsys, repo, CART, "--question", "0")
    got = said(capsys, repo)
    assert list(got) == ["Asked", "Question before", "Missing"]
    assert got["Asked"].startswith("yes (") and got["Question before"] == "0"


def test_two_asks_are_both_named_and_their_lines_counted_once(repo: Path, capsys: Capture) -> None:
    one = asked(capsys, repo, LIMIT, "--question", "2", "--before", BEFORE)
    two = asked(capsys, repo, LIMIT, CART, "--question", "0")
    got = said(capsys, repo)
    assert one["id"] in got["Asked"] and two["id"] in got["Asked"]
    assert got["Question before"] == "2, then 0"
    assert all(got["Shown"].count(f"`{id}`") == 1 for id in one["shown"])


def test_many_lines_are_counted_by_domain(repo: Path, capsys: Capture) -> None:
    write_lines(
        repo, "orders/facts",
        *(fact(f"orders.{n}", topic=f"topic {n}", code=[{"at": LIMIT}]) for n in range(1, 14)),
    )  # fmt: skip
    one = asked(capsys, repo, LIMIT, "--question", "0")
    total = len(one["shown"]) + len(one["id_only"])
    by_id = len(one["id_only"])
    assert said(capsys, repo)["Shown"] == f"{total} lines: {total} of `orders` ({by_id} by id only)"


def test_an_id_only_line_is_marked_until_it_is_opened(repo: Path, capsys: Capture) -> None:
    body = {"question": 1, "wiki": "abc", "shown": ["orders.1"], "id_only": ["orders.d1"]}
    note(repo, asks.ASK, **body)
    assert said(capsys, repo)["Shown"].endswith("by id only: `orders.d1`")
    note(repo, asks.OPENED, opened=["orders.d1"])
    assert "by id only" not in said(capsys, repo)["Shown"]


def test_a_line_hidden_since_is_counted_and_not_named(repo: Path, capsys: Capture) -> None:
    write_lines(repo, "orders/facts", fact("FIELD-9.1", code=[{"at": LIMIT}]))
    asked(capsys, repo, LIMIT, "--question", "0")
    assert "`FIELD-9.1`" in said(capsys, repo)["Shown"]
    github_config(repo)
    hide(repo, "FIELD-9")
    shown = said(capsys, repo)["Shown"]
    assert "FIELD-9" not in shown and "1 not named" in shown


def test_a_hidden_line_that_no_longer_reads_is_not_named(repo: Path, capsys: Capture) -> None:
    lines = write_lines(repo, "orders/facts", fact("orders.77", code=[{"at": LIMIT}]))
    asked(capsys, repo, LIMIT, "--question", "0")
    github_config(repo)
    hide(repo, "FIELD-12")
    lines.write_bytes(lines.read_bytes().replace(b"}\n", b"}x\n"))
    shown = said(capsys, repo)["Shown"]
    assert "orders.77" not in shown and "1 not named" in shown


@pytest.mark.parametrize(
    ("rows", "answer"),
    [
        ([], "no ("),
        ([(asks.REMINDED, {"about": "change"})], "no ("),
        ([(asks.COULD_NOT, {"why": hook.NO_RECORD})], "no ("),
        ([(asks.COULD_NOT, {"why": "git did not answer"})], "could not ask (git did not answer)"),
        (
            [(asks.COULD_NOT, {"why": "the record could not be read: C:/Users/erika/x"})],
            "could not ask (the record could not be read)",
        ),
        (
            [(asks.COULD_NOT, {"why": hook.NO_RECORD}), (asks.STOPPED, {})],
            "no (",
        ),
        (
            [(asks.STOPPED, {"about": "change"}), (asks.NOT_ASKED, {"about": "change"})],
            "stopped, not asked (the work went on after two stops)",
        ),
        (
            [(asks.REMINDED, {"about": "change"}), (asks.NOT_ASKED, {"about": "change"})],
            "stopped, not asked (the work went on after two reminders)",
        ),
        ([(asks.NOT_ASKED, {"about": "pull request text"})], "no ("),
        ([(asks.ASK, {"question": 2, "error": "KeyError"})], "could not ask (KeyError)"),
    ],
)
def test_without_an_answered_ask_it_says_why(
    repo: Path, capsys: Capture, rows: list[tuple[str, dict[str, Any]]], answer: str
) -> None:
    for kind, body in rows:
        note(repo, kind, **body)
    got = said(capsys, repo)
    assert list(got) == ["Asked", "Question before", "Missing"]
    assert got["Asked"].startswith(answer)
    assert "rika" not in got["Asked"]


@pytest.mark.parametrize("held", ["documents", "skipped"])
def test_nobody_has_to_ask_for_documents_or_on_a_skipped_branch(
    repo: Path, capsys: Capture, held: str
) -> None:
    if held == "documents":
        git(repo, "checkout", "-q", "--", ".")
        touch(repo, "docs/refunds.md")
        expected = "no, no application code"
    else:
        git(repo, "switch", "-qc", "hotfix/b")
        expected = "no, skipped branch"
    assert said(capsys, repo) == {"Asked": expected}
    assert not asks.record_path(repo).exists()


def test_committed_application_code_counts(repo: Path, capsys: Capture) -> None:
    commit(repo)
    assert said(capsys, repo)["Asked"].startswith("no (")


def test_an_ask_for_other_work_is_not_called_a_use(repo: Path, capsys: Capture) -> None:
    note(repo, asks.ASK, question=0, wiki="abc", shown=["orders.1"], id_only=[])
    one = asks.entries(repo)[-1]
    note(repo, asks.TAKEN, asks=[one.id], common=False)
    assert "no common file" in said(capsys, repo)["Asked"]
    note(repo, asks.TAKEN, asks=[one.id], common=True)
    assert "no common file" not in said(capsys, repo)["Asked"]


def test_an_unreadable_record_still_gives_the_section(repo: Path, capsys: Capture) -> None:
    asks.record_path(repo).parent.mkdir(exist_ok=True)
    asks.record_path(repo).write_text("no database", encoding="utf-8")
    got = said(capsys, repo)
    assert got["Asked"] == "could not tell (the record cannot be read)"


def test_a_linked_worktree_reads_the_same_record(
    repo: Path, tmp_path: Path, capsys: Capture
) -> None:
    there = tmp_path / "there"
    git(repo, "worktree", "add", "-q", "-b", "feat/b", str(there))
    touch(there)
    one = asked(capsys, there, LIMIT, "--question", "0")
    assert one["id"] in said(capsys, there)["Asked"]
    assert said(capsys, repo)["Asked"].startswith("no (")


def test_without_a_wiki_it_says_so(repo: Path, capsys: Capture) -> None:
    shutil.rmtree(repo / "wiki")
    assert cli.main(["feedback", "--repo", str(repo)]) == 0
    assert capsys.readouterr().out.startswith("No curated wiki here")


def test_the_hook_names_the_command_and_lets_its_section_pass(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Capture
) -> None:
    (tmp_path / "bin").mkdir()
    program = tmp_path / "bin/code-atlas-wiki"
    program.write_text("", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [str(tmp_path / "bin/code-atlas-ask-guard")])
    note(repo, asks.OPENED)

    def request(body: str, before: str = "") -> str:
        given = {"command": f"{before}gh pr create --body-file body.md"}
        (repo / "body.md").write_text(body, encoding="utf-8")
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": given,
                   "session_id": "one", "cwd": str(repo)}  # fmt: skip
        monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(payload)))
        capsys.readouterr()
        assert hook.main([]) == 0
        return capsys.readouterr().out

    told = json.loads(request("Nothing."))["hookSpecificOutput"]["additionalContext"]
    assert f"{program.as_posix()} feedback --repo {repo.as_posix()}" in told.replace("'", "")
    assert "Change the branch" not in told
    moved = request("Nothing.", "git switch main && ")
    assert "Change the branch in a command of its own first" in moved
    cli.main(["feedback", "--repo", str(repo)])
    assert request(capsys.readouterr().out) == ""
