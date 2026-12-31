"""``code-atlas-wiki rules-changed``: the curated lines whose code a change touched (543).

Every name here is synthetic (R2.4).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from code_atlas import setup_hooks
from code_atlas.config import load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from tests.curated_repo import coded, commit, curated, fact, git, write_lines
from tests.php_adapter_cli import CLI as PHP
from tests.php_adapter_cli import needs_php
from tests.sql_adapter_cli import CLI as SQL
from tests.sql_adapter_cli import needs_node
from tests.ts_adapter_cli import CLI as SCRIPT
from tests.ts_adapter_cli import needs_node as needs_ts
from tests.wiki_trackers import github_config, hide
from wiki_kit import cli, rules_changed

pytestmark = [needs_php, needs_node, needs_ts]

REFUND = "src/Refund.php"
LIMIT = f"{REFUND}::Refund::limit"
TOTALS = "sql:dbo.Totals"
ANCHORS = {
    "orders.limit": LIMIT,
    "orders.other": f"{REFUND}::Refund::other",
    "orders.file": REFUND,
    "orders.text": f"{REFUND}#CARD_ID",
    "orders.totals": TOTALS,
    "orders.script": "src/cart.js::total",
}
NOTHING = "No curated line stands on code this change touched"
Capture = pytest.CaptureFixture[str]


def _env() -> dict[str, str]:
    clis = {"PHP": PHP, "SQL": SQL, "TYPESCRIPT": SCRIPT}
    return {f"CA_{name}_CMD": " ".join([*a.entry_argv, "--server"]) for name, a in clis.items()}


@pytest.fixture(scope="module")
def master(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Indexed, every line stamped and committed on ``main``, then a branch with no change."""
    root = coded(tmp_path_factory.mktemp("changed") / "repo")
    (root / "wiki/domains/orders/decisions.jsonl").unlink()
    write_lines(root, "orders/facts", *(fact(i, code=[{"at": a}]) for i, a in ANCHORS.items()))
    with pytest.MonkeyPatch.context() as patch:
        for name, value in _env().items():
            patch.setenv(name, value)
        config = load_config(root)
        with GraphStore(config.db_path) as store:
            full_build(config, store)
        assert cli.main(["--repo", str(root), "rules-check", f"--stamp={','.join(ANCHORS)}"]) == 0
    commit(root)
    git(root, "checkout", "-qb", "work")
    return root


@pytest.fixture
def repo(master: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name, value in _env().items():
        monkeypatch.setenv(name, value)
    return Path(shutil.copytree(master, tmp_path / "repo"))


def changed(capsys: Capture, root: Path, *words: str) -> str:
    """The list; it exits 0 whatever happened."""
    capsys.readouterr()
    assert cli.main(["--repo", str(root), "rules-changed", *words]) == cli.OK
    return capsys.readouterr().out


def named(out: str) -> dict[str, str]:
    """Per named line, why it is named."""
    rows = [row[2:].split(" · ") for row in out.splitlines() if row.startswith("- ")]
    return {row[0]: row[-1] for row in rows}


def edit(root: Path, name: str, old: str, new: str) -> None:
    path = root / name
    text = path.read_bytes().decode()
    assert old in text
    path.write_bytes(text.replace(old, new).encode())


def migration(root: Path, name: str, text: str) -> None:
    (root / "db" / name).write_text(text, encoding="utf-8")


# --------------------------------------------------------------------------- what is named


def test_a_branch_without_a_change_names_nothing(repo: Path, capsys: Capture) -> None:
    out = changed(capsys, repo)
    assert out.startswith(NOTHING) and len(out.splitlines()) == 1


@pytest.mark.parametrize("committed", [False, True])
def test_an_edited_method_names_its_lines_only(
    repo: Path, capsys: Capture, committed: bool
) -> None:
    edit(repo, REFUND, "return 5;", "return 6;")
    if committed:
        commit(repo)
    out = changed(capsys, repo)
    assert named(out) == {
        "orders.limit": f"the code changed: {LIMIT}",
        "orders.file": f"the code changed: {REFUND}",
    }
    assert out.startswith("2 curated lines stand on code this change touched")


def test_white_space_alone_names_nothing(repo: Path, capsys: Capture) -> None:
    edit(repo, REFUND, "\n", "\r\n")
    edit(repo, REFUND, "return 5;", "return  5;")
    assert named(changed(capsys, repo)) == {}


def test_a_line_moved_by_an_edit_above_it_is_not_named(repo: Path, capsys: Capture) -> None:
    edit(repo, REFUND, "<?php\n", "<?php\n// new\n\n")
    assert set(named(changed(capsys, repo))) == {"orders.file"}


def test_a_deleted_method_and_a_renamed_file_are_named(repo: Path, capsys: Capture) -> None:
    edit(repo, REFUND, "public function limit() {\n        return 5;", "public function l() {")
    assert named(changed(capsys, repo))["orders.limit"] == f"the code is gone: {LIMIT}"
    git(repo, "checkout", "-q", "--", ".")
    git(repo, "mv", REFUND, "src/Money.php")
    out = named(changed(capsys, repo))
    assert set(out) == {"orders.limit", "orders.other", "orders.file", "orders.text"}
    assert all(why.startswith("the code is gone: ") for why in out.values())
    commit(repo)
    assert named(changed(capsys, repo)) == out


def test_a_method_in_a_file_the_branch_adds_was_read(repo: Path, capsys: Capture) -> None:
    """Its file was not there when the branch started, which is no failure to read it."""
    at = "src/Fee.php::Fee::rate"
    text = "<?php\nclass Fee {\n    public function rate() { return 2; }\n}\n"
    (repo / "src/Fee.php").write_text(text, encoding="utf-8")
    write_lines(repo, "orders/facts", fact("orders.fee", code=[{"at": at}]))
    out = changed(capsys, repo)
    assert named(out) == {"orders.fee": f"the code changed: {at}"}
    assert "not compared" not in out


def test_a_script_method_found_by_its_written_form(repo: Path, capsys: Capture) -> None:
    edit(repo, "src/cart.js", "rows.length", "rows.size")
    assert set(named(changed(capsys, repo))) == {"orders.script"}
    edit(repo, "src/cart.js", "Cart.total = function (rows)", "Cart.sum = function (rows)")
    assert named(changed(capsys, repo))["orders.script"].startswith("the code is gone")


# --------------------------------------------------------------------------- database objects


def test_a_renamed_migration_is_not_a_new_one(repo: Path, capsys: Capture) -> None:
    git(repo, "mv", "db/V9__totals.sql", "db/V11__totals.sql")
    assert named(changed(capsys, repo)) == {}
    commit(repo)
    assert named(changed(capsys, repo)) == {}


@pytest.mark.parametrize("text", ["EXEC sp_refreshview 'dbo.Totals'\nGO\n", "-- [Totals]\n"])
def test_a_new_migration_that_only_names_the_object_counts(
    repo: Path, capsys: Capture, text: str
) -> None:
    migration(repo, "V10__patch.sql", text)
    why = "a new file names it: db/V10__patch.sql: sql:dbo.Totals"
    assert named(changed(capsys, repo)) == {"orders.totals": why}
    commit(repo)
    assert named(changed(capsys, repo)) == {"orders.totals": why}


def test_a_new_migration_with_a_longer_name_does_not_count(repo: Path, capsys: Capture) -> None:
    migration(repo, "V10__other.sql", "SELECT * FROM dbo.TotalsByYear\nGO\n")
    assert named(changed(capsys, repo)) == {}


def test_a_new_definition_is_a_change(repo: Path, capsys: Capture) -> None:
    migration(repo, "V10__again.sql", "CREATE OR ALTER VIEW dbo.Totals AS\nSELECT 2 AS T\nGO\n")
    assert named(changed(capsys, repo)) == {"orders.totals": f"the code changed: {TOTALS}"}


def test_a_deleted_migration_brings_back_the_earlier_text(repo: Path, capsys: Capture) -> None:
    git(repo, "rm", "-q", "db/V9__totals.sql")
    assert named(changed(capsys, repo)) == {"orders.totals": f"the code changed: {TOTALS}"}


# --------------------------------------------------------------------------- the line itself


def test_a_line_out_of_date_before(repo: Path, capsys: Capture) -> None:
    """Named only when the branch edits its method again, and marked."""
    git(repo, "checkout", "-q", "main")
    edit(repo, REFUND, "return 5;", "return 6;")
    commit(repo)
    git(repo, "checkout", "-qB", "work")
    edit(repo, REFUND, "return 1;", "return 2;")
    out = named(changed(capsys, repo))
    assert set(out) == {"orders.other", "orders.file"}
    assert "out of date before" in out["orders.file"]
    assert "out of date before" not in out["orders.other"]
    edit(repo, REFUND, "return 6;", "return 7;")
    out = named(changed(capsys, repo))
    assert out["orders.limit"] == f"the code changed: {LIMIT} (out of date before)"


def test_a_line_renewed_in_the_branch_says_so(repo: Path, capsys: Capture) -> None:
    edit(repo, REFUND, "return 5;", "return 6;")
    capsys.readouterr()
    assert cli.main(["--repo", str(repo), "rules-check", "--stamp=orders.limit"]) == cli.OK
    out = named(changed(capsys, repo))
    assert out["orders.limit"] == f"the code changed: {LIMIT} (renewed since)"
    edit(repo, REFUND, "return 6;", "return 7;")
    out = named(changed(capsys, repo))
    assert out["orders.limit"] == f"the code changed: {LIMIT}"


def test_a_hidden_line_is_counted_without_its_key(repo: Path, capsys: Capture) -> None:
    github_config(repo)
    hide(repo, "FIELD-12")
    edit(repo, REFUND, "return 5;", "return 6;")
    out = changed(capsys, repo)
    assert named(out) == {} and "FIELD-12" not in out and "orders." not in out
    assert "2 not shown (hidden)" in out and NOTHING not in out


# --------------------------------------------------------------------------- where it starts


def test_the_base_can_be_named_and_a_worktree_answers_for_itself(
    repo: Path, tmp_path: Path, capsys: Capture
) -> None:
    edit(repo, REFUND, "return 5;", "return 6;")
    commit(repo)
    assert named(changed(capsys, repo, "--base", "HEAD")) == {}
    assert named(changed(capsys, repo, "--base=main"))
    tree = tmp_path / "tree"
    git(repo, "worktree", "add", "-q", str(tree), "main")
    assert named(changed(capsys, tree)) == {}
    edit(tree, REFUND, "return 1;", "return 2;")
    assert set(named(changed(capsys, tree))) == {"orders.other", "orders.file"}


def test_an_unknown_base_and_a_folder_without_git_get_a_sentence(
    repo: Path, tmp_path: Path, capsys: Capture
) -> None:
    for base in ("nope", "-x", "HEAD~99"):
        out = changed(capsys, repo, f"--base={base}")
        assert "Nothing was compared" in out and len(out.splitlines()) == 1
    bare = tmp_path / "bare"
    bare.mkdir()
    assert "Nothing was compared" in changed(capsys, curated(bare))


def test_without_an_index_the_method_is_not_compared(repo: Path, capsys: Capture) -> None:
    (repo / ".code-atlas" / "graph.db").unlink()
    edit(repo, REFUND, "return 5;", "return 6;")
    out = changed(capsys, repo)
    assert set(named(out)) == {"orders.file"}
    assert "2 anchors not compared: there is no index; run code-atlas-build" in out
    (repo / REFUND).unlink()
    assert "orders.limit" in named(changed(capsys, repo))


# --------------------------------------------------------------------------- silence and errors


def test_no_wiki_or_an_unknown_format(repo: Path, tmp_path: Path, capsys: Capture) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    curated(tmp_path / "later", **{"format": 99})
    for root in (empty, tmp_path / "later"):
        assert len(changed(capsys, root).splitlines()) == 1
        assert changed(capsys, root, "--quiet") == ""
    assert changed(capsys, repo, "--quiet") == ""
    edit(repo, REFUND, "return 5;", "return 6;")
    assert "orders.limit" in changed(capsys, repo, "--quiet")


@pytest.mark.parametrize("words", [(), ("--quiet",)])
def test_a_failure_inside_the_list_still_exits_0(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch, words: tuple[str, ...]
) -> None:
    def fail(*_: Any, **__: Any) -> None:
        raise RuntimeError("private words")

    monkeypatch.setattr(rules_changed, "changed", fail)
    assert cli.main(["--repo", str(repo), "rules-changed", *words]) == cli.OK
    err = capsys.readouterr().err
    assert "RuntimeError" in err and "private words" not in err


# --------------------------------------------------------------------------- the hook


def _hook(root: Path) -> Path:
    return root / ".git" / "hooks" / "pre-push"


def _states(parts: list[setup_hooks.Part]) -> list[str]:
    return [part.state for part in parts if part.name == setup_hooks.LIST_PART]


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))


@pytest.mark.usefixtures("home")
def test_the_hook_is_off_until_it_is_asked_for(repo: Path) -> None:
    assert _states(setup_hooks.run(repo, os.environ)) == []
    assert not _hook(repo).exists()
    assert _states(setup_hooks.run(repo, os.environ, curated_list=True)) == ["wrote"]
    held = _hook(repo).read_bytes()
    assert _states(setup_hooks.run(repo, os.environ)) == ["ok"]  # a plain run keeps it
    assert _hook(repo).read_bytes() == held
    assert _states(setup_hooks.run(repo, os.environ, curated_list=False)) == ["wrote"]
    assert setup_hooks.BEGIN not in _hook(repo).read_text(encoding="utf-8")
    setup_hooks.run(repo, os.environ, curated_list=True)
    setup_hooks.run(repo, os.environ, remove=True)
    assert setup_hooks.BEGIN not in _hook(repo).read_text(encoding="utf-8")


@pytest.mark.usefixtures("home")
def test_a_push_prints_the_list_and_is_never_stopped(repo: Path, tmp_path: Path) -> None:
    _hook(repo).parent.mkdir(exist_ok=True)
    _hook(repo).write_text('#!/bin/sh\nset -e\ncat > "$0.seen"\n', encoding="utf-8")
    setup_hooks.run(repo, os.environ, curated_list=True)
    git(tmp_path, "init", "-q", "--bare", "far.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "far.git"))
    edit(repo, REFUND, "return 5;", "return 6;")

    def push(branch: str) -> str:
        done = subprocess.run(
            ["git", "push", "origin", f"HEAD:refs/heads/{branch}"],
            cwd=repo, capture_output=True, text=True, encoding="utf-8", check=False,
        )  # fmt: skip
        assert done.returncode == 0, done.stderr
        return done.stderr

    assert "orders.limit" in push("one")
    seen = _hook(repo).with_name("pre-push.seen").read_text(encoding="utf-8")
    assert "refs/heads/one" in seen  # the hook's own lines still get what git gives them
    (repo / "wiki" / "domains.json").write_text("{", encoding="utf-8")
    assert "orders." not in push("two")
    block = _hook(repo).read_text(encoding="utf-8")
    command = setup_hooks.script_path("code-atlas-wiki")
    assert command and command in block
    _hook(repo).write_text(block.replace(command, "/no/such/command"), encoding="utf-8")
    push("three")


def test_the_module_answers_from_a_shell(repo: Path) -> None:
    edit(repo, REFUND, "return 5;", "return 6;")
    code = "import sys; from wiki_kit import cli; sys.argv = ['x', 'rules-changed']; cli.run()"
    done = subprocess.run(
        [sys.executable, "-c", code], cwd=repo, capture_output=True, encoding="utf-8", check=False
    )
    assert done.returncode == 0 and "orders.limit" in done.stdout
