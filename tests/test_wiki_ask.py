"""``code-atlas-wiki ask``: the command, its record and the switch (549). All names are made up."""

from __future__ import annotations

import contextlib
import json
import os
import sqlite3
import subprocess
import sys
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from code_atlas import asks, curated, gitfiles, setup_hooks
from code_atlas.config import load_config
from code_atlas.curated_beside import beside
from tests.curated_repo import DOMAINS, coded, commit, decision, fact, git, write_lines
from tests.wiki_trackers import github_config, hide
from wiki_kit import cli, prints, rules_on
from wiki_kit.ask import USAGE, WRONG_CALL

REFUND = "src/Refund.php"
LIMIT = f"{REFUND}::limit"
BEFORE = f"raise the number in {LIMIT}"
Capture = pytest.CaptureFixture[str]


@pytest.fixture(autouse=True)
def session(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CA_SESSION", raising=False)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "one")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """The curated repo in git on ``main``, without an index."""
    (tmp_path / "repo").mkdir()
    root = coded(tmp_path / "repo")
    write_lines(
        root, "orders/facts",
        fact("orders.1", code=[{"at": LIMIT}]),
        fact("orders.4", topic="paper", code=[{"at": "docs/refunds.md"}], tables=["dbo.Refund"]),
    )  # fmt: skip
    write_lines(root, "orders/decisions", decision(code=[{"at": LIMIT}]))
    commit(root)
    return root


def run(capsys: Capture, root: Path, *argv: str) -> tuple[int, str, str]:
    capsys.readouterr()
    code = cli.main(["ask", *argv, "--repo", str(root)])
    said = capsys.readouterr()
    return code, said.out, said.err


def asked(capsys: Capture, root: Path, *targets: str, before: str = BEFORE) -> str:
    code, out, err = run(capsys, root, *targets, "--question", "2", "--before", before)
    assert (code, err) == (0, "")
    return out


def rows(capsys: Capture, root: Path) -> list[dict[str, Any]]:
    code, out, _ = run(capsys, root, "--export")
    assert code == 0
    return [json.loads(line) for line in out.splitlines()]


def many(root: Path, count: int) -> None:
    write_lines(
        root, "orders/facts",
        *(fact(f"orders.{n}", topic=f"topic {n}", code=[{"at": LIMIT}]) for n in range(1, count)),
    )  # fmt: skip


def settle(root: Path, **ask: Any) -> None:
    (root / "wiki/domains.json").write_text(json.dumps(DOMAINS | {"ask": ask}), encoding="utf-8")


# --------------------------------------------------------------------------- a complete call


@pytest.mark.parametrize(
    "argv",
    [
        [],
        [LIMIT],
        [LIMIT, "--question", "2"],
        [LIMIT, "--question", "6", "--before", BEFORE],
        [LIMIT, "--question", "two", "--before", BEFORE],
        [LIMIT, "--question", "2", "--before", "I would just raise the limit"],
        [LIMIT, "--question", "2", "--before", f"edit {REFUND}"],
        [LIMIT, "--question", "2", "--before", f"{REFUND}::nowhere"],
        [LIMIT, "--question", "2", "--before", f"{REFUND}:9999"],
        [LIMIT, "--question", "2", "--before", f"edit {REFUND}::return"],
        [LIMIT, "--question", "2", "--before", f"edit {REFUND}::Nobody::limit"],
        [LIMIT, "--question", "2", "--before", "edit src/cart.js::old"],
        [LIMIT, "--question", "2", "--before", "I would change the refund logic"],
        ["refund", "--question", "0"],
        ["NewThing.unheard", "--question", "0"],
        ["voucher", "--question", "0"],
        ["../outside.php", "--question", "0"],
        ["src", "--question", "0"],
        [LIMIT, "--question", "0", "--wrong"],
        ["a/b.php", *[f"a/{n}.php" for n in range(50)], "--question", "0"],
    ],
)
def test_an_incomplete_call_shows_the_usage_and_nothing_else(
    repo: Path, capsys: Capture, argv: list[str]
) -> None:
    try:
        code, out, err = run(capsys, repo, *argv)
    except SystemExit as stopped:
        said = capsys.readouterr()
        code, out, err = int(str(stopped.code)), said.out, said.err
    assert (code, out, err) == (WRONG_CALL, "", USAGE)
    assert not asks.record_path(repo).exists()


@pytest.mark.parametrize(
    "before",
    [
        BEFORE,
        f"look at {REFUND}:3, then decide",
        f"look at `{REFUND}:3-5`",
        "add a column to dbo.Refund",
        "change the view dbo.Totals",
        "change [dbo].[NoSchema].",
        "change sql:dbo.Totals",
        "the Refund table",
        f"change ./{LIMIT}",
        f"change ./{REFUND}:3",
        f"change {REFUND}::Voucher::limit",
        "change src/cart.js::Cart.total",
        "change src/cart.js::size",
    ],
)
def test_before_names_a_place_that_exists(repo: Path, capsys: Capture, before: str) -> None:
    asked(capsys, repo, LIMIT, before=before)
    assert rows(capsys, repo)[0]["before"] == before


@pytest.mark.parametrize(
    ("target", "kind", "new"),
    [
        (REFUND, "file", False),
        (LIMIT, "method", False),
        (f"{REFUND}::later", "method", True),
        ("src/new/Later.php", "file", True),
        ("src/new/Later.php::run", "method", True),
        ("dbo.Refund", "table or object", False),
        ("sql:dbo.Totals", "table or object", False),
        ("NewThing.php", "file", True),
        ("NewThing.php::run", "method", True),
        ("sql:dbo.NewOne", "table or object", None),
        (f"{REFUND}::Refund", "method", False),
        (f"{REFUND}::CARD_ID", "method", False),
        (f"{REFUND}::return", "method", None),
    ],
)
def test_a_target_is_a_place_in_the_code_or_a_new_one(
    repo: Path, capsys: Capture, target: str, kind: str, new: bool | None
) -> None:
    out = asked(capsys, repo, target)
    assert rows(capsys, repo)[0]["targets"] == [{"text": target, "kind": kind, "new": new}]
    assert ("Not in the code yet" in out) is bool(new)
    assert ("Not found, and not certain to be new" in out) is (new is None)


@pytest.mark.parametrize(
    ("start", "target", "text"),
    [
        ("", "./Dockerfile", "Dockerfile"),
        ("", "./First.ts", "First.ts"),
        ("", f"./{REFUND}", REFUND),
        ("", REFUND.replace("/", "\\"), REFUND),
        ("src", "./Dockerfile", "src/Dockerfile"),
        ("src", "NewThing.php", "src/NewThing.php"),
        ("src", "NewThing.php::run", "src/NewThing.php::run"),
        ("src", "new/Later.php", "src/new/Later.php"),
        ("src", "src/new/Later.php", "src/new/Later.php"),
        ("src", "README.md", "src/README.md"),
        ("src", "docs/refunds.md", "docs/refunds.md"),
        ("src", "dbo.Refund", "dbo.Refund"),
    ],
)
def test_a_place_is_recorded_in_one_spelling_from_any_folder(
    repo: Path, capsys: Capture, start: str, target: str, text: str
) -> None:
    (repo / "README.md").write_text("# Shop\n", encoding="utf-8")
    (repo / "src/README.md").write_text("# Code\n\n\nHere.\n", encoding="utf-8")
    assert run(capsys, repo / start, target, "--question", "0")[0] == 0
    assert [one["text"] for one in rows(capsys, repo)[0]["targets"]] == [text]


def test_a_line_is_looked_for_in_the_file_of_the_current_folder(
    repo: Path, capsys: Capture
) -> None:
    (repo / "README.md").write_text("# Shop\n", encoding="utf-8")
    (repo / "src/README.md").write_text("# Code\n\n\nHere.\n", encoding="utf-8")
    asked(capsys, repo / "src", "Refund.php::limit", before="see README.md:4")


def test_an_object_is_new_only_when_the_index_says_so(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch
) -> None:
    real, gone = prints.of, curated.Print(curated.NOT_FOUND)

    def indexed(root: Path, anchors: Any, tables: Any = (), **how: Any) -> prints.Prints:
        now = real(root, anchors, tables, **how)
        return prints.Prints(
            now.at | {a.at: gone for a in anchors if a.kind == curated.OBJECT},
            dict.fromkeys(tables, False),
        )

    monkeypatch.setattr(prints, "of", indexed)
    assert "Not in the code yet: sql:dbo.NewOne" in asked(capsys, repo, "sql:dbo.NewOne")


def test_a_place_given_twice_is_recorded_once(repo: Path, capsys: Capture) -> None:
    assert run(capsys, repo, REFUND, f"./{REFUND}", "--question", "0")[0] == 0
    assert len(rows(capsys, repo)[0]["targets"]) == 1


@pytest.mark.parametrize(
    ("start", "target", "before"),
    [
        ("", f"{REFUND}:3", BEFORE),
        ("", f"{LIMIT}()", BEFORE),
        ("", f"docs/../{REFUND}", BEFORE),
        ("src", "../src/Refund.php", "raise Refund.php::limit"),
        ("src", "./Refund.php", "see Refund.php:3"),
        ("src", "Refund.php::limit", "see ../src/Refund.php:3"),
    ],
)
def test_a_place_is_found_however_it_is_written(
    repo: Path, capsys: Capture, start: str, target: str, before: str
) -> None:
    assert "orders.1" in asked(capsys, repo / start, target, before=before)
    text = rows(capsys, repo)[0]["targets"][0]["text"]
    assert text.partition("::")[0] == REFUND


def test_a_target_may_follow_an_option(repo: Path, capsys: Capture) -> None:
    assert run(capsys, repo, LIMIT, "--question", "0", "src/cart.js")[0] == 0
    assert len(rows(capsys, repo)[0]["targets"]) == 2


def test_a_name_only_a_hidden_line_holds_is_a_plain_word(repo: Path, capsys: Capture) -> None:
    line = fact("orders.9", code=[{"at": LIMIT}], tables=["ZebraVault"], tickets=["FIELD-77"])
    write_lines(repo, "orders/facts", line)
    assert run(capsys, repo, "ZebraVault", "--question", "0")[0] == 0
    github_config(repo)
    hide(repo, "FIELD-77")
    assert run(capsys, repo, "ZebraVault", "--question", "0") == (WRONG_CALL, "", USAGE)


def test_question_0_needs_no_before(repo: Path, capsys: Capture) -> None:
    code, _, _ = run(capsys, repo, LIMIT, "--question", "0")
    row = rows(capsys, repo)[0]
    assert (code, row["question"], row["before"], row["before_at"]) == (0, 0, None, None)


def test_a_repo_without_a_curated_wiki_gets_one_sentence_and_no_record(
    repo: Path, capsys: Capture
) -> None:
    (repo / "wiki/domains.json").unlink()
    out = asked(capsys, repo, LIMIT)
    assert out == f"No curated wiki here: {repo.resolve().as_posix()} has no wiki/domains.json.\n"
    assert not (repo / ".code-atlas").exists()


# --------------------------------------------------------------------------- the answer


def test_decisions_come_first_and_each_line_says_if_its_code_changed(
    repo: Path, capsys: Capture
) -> None:
    out = asked(capsys, repo, LIMIT, "dbo.Refund")
    places = [out.index(f"\n{id} · ") for id in ("orders.D1", "orders.1", "orders.4")]
    assert places == sorted(places)
    assert out.count("Code since checked: ") == 3
    assert "3 lines found." in out


def test_ten_lines_are_whole_and_the_rest_are_ids(repo: Path, capsys: Capture) -> None:
    many(repo, 12)
    out = asked(capsys, repo, LIMIT)
    row = rows(capsys, repo)[0]
    assert "12 lines found: 10 in full, 2 id only." in out
    assert (len(row["shown"]), list(row["id_only"].values())) == (10, [None, None])
    assert row["shown"][0] == "orders.D1"


def test_no_line_found_is_recorded_too(repo: Path, capsys: Capture) -> None:
    out = asked(capsys, repo, "src/cart.js")
    row = rows(capsys, repo)[0]
    assert out.startswith("No line found.")
    assert (row["shown"], row["id_only"]) == ([], {})


def test_a_look_up_that_fails_is_recorded_and_stops_nothing(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: object) -> None:
        raise RuntimeError("text of a hidden line")

    monkeypatch.setattr("wiki_kit.rules_on.find", fail)
    out = asked(capsys, repo, LIMIT)
    assert "could not be asked: RuntimeError" in out
    assert "hidden" not in out
    row = rows(capsys, repo)[0]
    assert (row["error"], len(row["wiki"])) == ("RuntimeError", 12)
    assert "changed_files" in row


def test_a_record_that_cannot_be_written_still_shows_the_lines(
    repo: Path, capsys: Capture
) -> None:
    asks.record_path(repo).parent.mkdir()
    asks.record_path(repo).write_bytes(b"not a database, and long enough to be read as one" * 30)
    out = asked(capsys, repo, LIMIT)
    assert "orders.1" in out
    assert "This ask was not recorded: " in out
    assert run(capsys, repo, "--export")[0] == 15


@pytest.mark.parametrize("lock", ["IMMEDIATE", "EXCLUSIVE"])
def test_a_locked_record_holds_an_ask_up_for_two_seconds_at_most(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch, lock: str
) -> None:
    """The waits it allows are added up, not measured: the same on every machine (556)."""
    asked(capsys, repo, LIMIT)
    waits: list[float] = []
    connect = sqlite3.connect

    def noted(*args: Any, **kwargs: Any) -> sqlite3.Connection:
        waits.append(kwargs["timeout"])
        return connect(*args, **kwargs | {"timeout": 0.01})

    with contextlib.closing(connect(asks.record_path(repo), isolation_level=None)) as other:
        other.execute(f"BEGIN {lock}")
        monkeypatch.setattr(sqlite3, "connect", noted)
        out = asked(capsys, repo, LIMIT)
        monkeypatch.undo()
    assert "orders.1" in out
    assert out.rstrip().endswith("This ask was not recorded: database is locked")
    spent = waits if lock == "EXCLUSIVE" else waits[1:]  # only a write waits for the first lock
    assert len(waits) == (1 if lock == "EXCLUSIVE" else 2)
    assert 1 <= sum(spent) <= 2
    assert len(rows(capsys, repo)) == 1


def test_an_ask_that_could_not_read_the_record_writes_none(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A lock gone before the write: the row would call lines new that were shown before."""
    asked(capsys, repo, LIMIT)

    def locked(*_: object, **__: object) -> None:
        raise OSError("database is locked")

    monkeypatch.setattr(asks, "entries", locked)
    out = asked(capsys, repo, LIMIT)
    monkeypatch.undo()
    assert "orders.1" in out
    assert out.rstrip().endswith("This ask was not recorded: database is locked")
    assert len(rows(capsys, repo)) == 1


def test_a_row_nested_too_deep_is_passed_over(repo: Path, capsys: Capture) -> None:
    asked(capsys, repo, LIMIT)
    with contextlib.closing(sqlite3.connect(asks.record_path(repo))) as record, record:
        record.execute("UPDATE asks SET body = ?", ("[" * 200_000,))
    out = asked(capsys, repo, LIMIT)
    assert "orders.1" in out
    assert "Recorded as " in out


# --------------------------------------------------------------------------- the record


def test_an_entry_says_what_was_asked_and_when(repo: Path, capsys: Capture) -> None:
    settle(repo, ticket="FIELD-#", folders={"src/": ""})
    git(repo, "checkout", "-qb", "fix/field-12-limit")
    out = asked(capsys, repo, LIMIT)
    row = rows(capsys, repo)[0]
    assert row["id"] in out
    assert (row["branch"], row["ticket"]) == ("fix/field-12-limit", "field-12")
    assert row["before_at"] == row["at"]
    assert (row["question"], row["lines_switch"]) == (2, "beside")
    assert row["session"] == row["sessions"][0]
    assert "one" not in row["sessions"]
    assert len(row["wiki"]) == 12


def test_a_second_ask_leaves_the_first_and_keeps_when_a_line_was_first_shown(
    repo: Path, capsys: Capture
) -> None:
    git(repo, "checkout", "-qb", "fix/one")
    asked(capsys, repo, LIMIT)
    first = rows(capsys, repo)
    asked(capsys, repo, LIMIT, "dbo.Refund")
    both = rows(capsys, repo)
    assert both[:1] == first
    assert both[1]["first_shown"]["orders.1"] == first[0]["at"]
    assert both[1]["first_shown"]["orders.4"] == both[1]["at"]


def test_changed_files_are_listed_committed_or_not(repo: Path, capsys: Capture) -> None:
    settle(repo, folders={"src/": ""})
    commit(repo)
    git(repo, "checkout", "-qb", "fix/one")
    (repo / REFUND).write_text("<?php\nfunction limit() { return 6; }\n", encoding="utf-8")
    commit(repo)
    (repo / "src/new.php").write_text("<?php\n", encoding="utf-8")
    (repo / "docs/new.md").write_text("x\n", encoding="utf-8")
    asked(capsys, repo, LIMIT)
    assert rows(capsys, repo)[0]["changed_files"] == [REFUND, "src/new.php"]


def test_an_id_shown_later_in_full_is_noted(repo: Path, capsys: Capture) -> None:
    many(repo, 12)
    asked(capsys, repo, LIMIT)
    late = list(rows(capsys, repo)[0]["id_only"])
    cli.main(["--repo", str(repo), "rules", "--on", LIMIT, "--limit", "100000"])
    after = rows(capsys, repo)
    assert len(after) == 1
    assert all(after[0]["id_only"][id] for id in late)


def test_an_id_another_session_reads_on_main_is_not_credited(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch
) -> None:
    many(repo, 12)
    asked(capsys, repo, LIMIT)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "someone-else")
    asked(capsys, repo, LIMIT)
    cli.main(["--repo", str(repo), "rules", "--on", LIMIT, "--limit", "100000"])
    first, second = rows(capsys, repo)
    assert not any(first["id_only"].values())
    assert all(second["id_only"].values())


def test_a_file_name_that_is_not_utf8_does_not_lose_the_row(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("code_atlas.gitutil.ls_untracked", lambda _: ("src/caf\udce9.php",))
    asked(capsys, repo, LIMIT)
    assert rows(capsys, repo)[0]["changed_files"] == ["src/caf?.php"]


def test_the_tools_own_files_are_no_application_files(repo: Path, capsys: Capture) -> None:
    (repo / ".gitignore").unlink()
    commit(repo)
    git(repo, "checkout", "-qb", "fix/one")
    _choose(repo, "ask")
    asked(capsys, repo, LIMIT)
    assert rows(capsys, repo)[0]["changed_files"] == []


def test_first_asks_at_the_same_moment_are_all_kept(tmp_path: Path) -> None:
    for n in range(12):
        main = tmp_path / str(n)
        main.mkdir()
        start = threading.Barrier(8)

        def one(main: Path = main, start: threading.Barrier = start) -> None:
            start.wait()
            asks.add(main, asks.new(asks.ASK, "fix/a", {}))

        with ThreadPoolExecutor(8) as pool:
            for done in [pool.submit(one) for _ in range(8)]:
                done.result()
        assert len(asks.entries(main)) == 8


def test_reading_the_wiki_creates_no_record(repo: Path) -> None:
    cli.main(["--repo", str(repo), "rules", "--on", LIMIT])
    assert not (repo / ".code-atlas").exists()


def test_two_processes_write_two_whole_entries(repo: Path, capsys: Capture) -> None:
    code = "import sys; from wiki_kit.cli import main; sys.exit(main(sys.argv[1:]))"
    argv = ["ask", LIMIT, "--question", "2", "--before", BEFORE, "--repo", str(repo)]
    env = os.environ | {"PYTHONPATH": str(Path(__file__).parents[1]), "PYTHONIOENCODING": "utf-8"}
    both = [
        subprocess.Popen([sys.executable, "-c", code, *argv], env=env, stdout=subprocess.PIPE)
        for _ in range(4)
    ]
    for one in both:
        one.communicate()
    assert [one.returncode for one in both] == [0] * 4
    assert [row["before"] for row in rows(capsys, repo)] == [BEFORE] * 4


@pytest.fixture
def linked(repo: Path, tmp_path: Path) -> Iterator[Path]:
    git(repo, "worktree", "add", "-q", "-b", "fix/linked", str(tmp_path / "linked"))
    yield tmp_path / "linked"


def test_a_linked_worktree_writes_to_the_main_checkouts_record(
    repo: Path, linked: Path, capsys: Capture
) -> None:
    asked(capsys, linked, LIMIT)
    row = rows(capsys, repo)[0]
    assert (row["branch"], row["checkout"]) == ("fix/linked", linked.resolve().as_posix())
    assert not (linked / ".code-atlas").exists()


@pytest.mark.parametrize("own", [None, "graph.db*\n.gitignore"])
def test_the_record_ignores_itself(repo: Path, capsys: Capture, own: str | None) -> None:
    (repo / ".gitignore").unlink()
    commit(repo)
    if own:
        (repo / ".code-atlas").mkdir()
        (repo / ".code-atlas/.gitignore").write_text(own, encoding="utf-8")
    asked(capsys, repo, LIMIT)
    said = subprocess.run(
        ["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True, check=True
    )
    assert said.stdout == ""


def test_settings_for_ask_change_nothing_in_rules_check(repo: Path, capsys: Capture) -> None:
    cli.main(["--repo", str(repo), "rules-check"])
    before = capsys.readouterr().out
    settle(repo, folders={"src/": "by table"}, shared_branches=["main"], ticket="AB-#")
    cli.main(["--repo", str(repo), "rules-check"])
    assert capsys.readouterr().out == before


# --------------------------------------------------------------------------- which work


def _entry(branch: str, *sessions: str) -> asks.Entry:
    return asks.Entry(f"{branch}-{sessions}", asks.ASK, "", branch, {"sessions": list(sessions)})


@pytest.mark.parametrize(
    ("held", "branch", "mine", "count"),
    [
        ([_entry("fix/a", "s")], "fix/a", "t", 1),  # a work branch: any session
        ([_entry("fix/a", "s")], "fix/b", "s", 0),
        ([_entry("main", "s")], "fix/a", "s", 1),  # asked on main, then a new branch
        ([_entry("main", "s")], "fix/a", "t", 0),
        ([_entry("main", "s"), _entry("fix/a", "s")], "fix/b", "s", 0),  # the first one took it
        ([_entry("main", "s"), _entry("fix/a", "s")], "fix/a", "t", 2),
        ([_entry("detached", "s")], "", "s", 1),
        ([_entry("detached", "s")], "", "t", 0),
        ([_entry("main", "s", "ca")], "main", "ca", 1),  # either id is enough
    ],
)
def test_an_ask_counts_for_one_piece_of_work(
    held: list[asks.Entry], branch: str, mine: str, count: int
) -> None:
    assert len(list(asks.work(held, branch, [mine], asks.Settings()))) == count


def test_the_hosts_session_and_the_set_one_are_both_kept(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CA_SESSION", "two")
    asked(capsys, repo, LIMIT)
    hosts = asks.sessions({"CLAUDE_CODE_SESSION_ID": "one"})
    row = rows(capsys, repo)[0]
    assert row["sessions"] == [*hosts, *asks.sessions({"CA_SESSION": "two"})]


@pytest.mark.parametrize(
    ("branch", "pattern", "ticket"),
    [
        ("fix/FIELD-12-x", "FIELD-#", "FIELD-12"),
        ("fix/field-12", "FIELD-#", "field-12"),
        ("fix/xFIELD-12", "FIELD-#", ""),
        ("fix/12", "", ""),
        ("fix/a", "(a+)+#", ""),
        ("1-2-3", "#-#-#", ""),
    ],
)
def test_the_ticket_is_read_from_the_branch(branch: str, pattern: str, ticket: str) -> None:
    assert asks.ticket_of(branch, pattern) == ticket


@pytest.mark.parametrize("held", [None, [], "x", {"folders": [1], "shared_branches": "main"}])
def test_a_setting_of_another_shape_counts_as_not_set(held: object) -> None:
    made = asks.settings({"ask": held})
    assert (made.shared, dict(made.folders)) == (asks.SHARED, {})


# --------------------------------------------------------------------------- git's own files


def test_a_checkout_is_read_without_git(repo: Path, linked: Path) -> None:
    main, other = gitfiles.checkout(repo / "src"), gitfiles.checkout(linked / "src")
    assert main and other
    assert (main.top, main.main, main.branch) == (repo.resolve(), repo.resolve(), "main")
    assert (other.top, other.main, other.branch) == (linked.resolve(), repo.resolve(), "fix/linked")
    git(repo, "checkout", "-q", "--detach")
    assert gitfiles.checkout(repo) == gitfiles.Checkout(main.top, main.git_dir, main.main, "")


def test_outside_git_there_is_no_checkout(tmp_path: Path) -> None:
    assert gitfiles.checkout(tmp_path) is None
    (tmp_path / ".git").write_text("nonsense", encoding="utf-8")
    assert gitfiles.checkout(tmp_path) is None


# --------------------------------------------------------------------------- the switch


def _choose(root: Path, said: str | None) -> None:
    setup_hooks.write_record(root, [], declined=False, guard=False, lines=said)


def test_the_switch_hides_the_lines_everywhere_but_in_ask(
    repo: Path, linked: Path, capsys: Capture
) -> None:
    config = load_config(repo, {})
    assert rules_on.short(repo, [LIMIT])
    _choose(repo, "ask")
    for root in (repo, linked):
        assert rules_on.short(root, [LIMIT]) == ""
        assert beside(config, list, root) == {}
    assert "orders.1" in asked(capsys, linked, LIMIT)
    assert rows(capsys, repo)[0]["lines_switch"] == "ask"


def test_setup_keeps_the_switch_until_it_is_told_otherwise(repo: Path) -> None:
    _choose(repo, "ask")
    _choose(repo, None)
    assert asks.only_ask(repo)
    _choose(repo, "beside")
    assert not asks.only_ask(repo)


def test_setup_without_hooks_records_the_switch(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(repo))
    assert setup_hooks.main(["--no-hooks", "--curated-lines", "ask"]) == 0
    assert asks.only_ask(repo)


@pytest.mark.parametrize("text", ["{", "[]", '{"curated_lines": 1}', '{"curated_lines": "x"}'])
def test_an_unclear_switch_shows_the_lines(repo: Path, text: str) -> None:
    (repo / ".code-atlas").mkdir()
    (repo / ".code-atlas/setup.json").write_text(text, encoding="utf-8")
    assert not asks.only_ask(repo)
