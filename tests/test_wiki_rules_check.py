"""``code-atlas-wiki rules-check``: check a curated wiki, renew a line by id (541).

Every name here is synthetic (R2.4).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import pytest

from code_atlas import curated_code, gitutil
from code_atlas.config import load_config
from code_atlas.curated import GONE, NOT_COMPARED, UNCHANGED, anchor, sha_of
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from tests.curated_repo import DOMAINS, coded, commit, curated, decision, fact, git, write_lines
from tests.php_adapter_cli import CLI as PHP
from tests.php_adapter_cli import needs_php
from tests.sql_adapter_cli import CLI as SQL
from tests.sql_adapter_cli import needs_node
from tests.ts_adapter_cli import CLI as SCRIPT
from tests.ts_adapter_cli import needs_node as needs_ts
from tests.wiki_trackers import github_config, hide
from wiki_kit import cli, graph, prints, written

pytestmark = [needs_php, needs_node, needs_ts]

REFUND = "src/Refund.php"
FACTS = "wiki/domains/orders/facts.jsonl"
UNKNOWN = {
    "client_requires": "unknown, ask product", "client_by": "", "client_source": "",
    "client_quote": "",
}  # fmt: skip
Capture = pytest.CaptureFixture[str]


def check(capsys: Capture, root: Path, *words: str) -> tuple[int, str]:
    capsys.readouterr()
    code = cli.main(["--repo", str(root), "rules-check", *words])
    return code, capsys.readouterr().out


def on(*ats: str, id: str = "orders.12.a", sha: str | None = None) -> dict[str, Any]:
    """A fact that stands on these anchors."""
    return fact(id, code=[{"at": at} | ({} if sha is None else {"sha": sha}) for at in ats])


def row_of(root: Path, number: int = 0) -> dict[str, Any]:
    text = (root / FACTS).read_text(encoding="utf-8").splitlines()[number]
    return dict(json.loads(text))


def edit(root: Path, name: str, old: str, new: str) -> None:
    path = root / name
    text = path.read_bytes().decode()
    assert old in text
    path.write_bytes(text.replace(old, new).encode())


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """No git, no index: a curated wiki, and the one file it stands on."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "refunds.md").write_text("# Refunds\n", encoding="utf-8")
    return curated(tmp_path)


# --------------------------------------------------------------------------- errors of the format


def test_a_sound_wiki_has_no_finding_and_exits_0(repo: Path, capsys: Capture) -> None:
    code, out = check(capsys, repo)
    assert code == cli.OK
    assert out.splitlines()[0] == "2 lines checked: 0 errors, 0 warnings."


@pytest.mark.parametrize(
    ("row", "said"),
    [
        ("{", "it does not parse"),
        ("[]", "it is not a JSON object"),
        (fact(today=""), "today is missing or empty"),
        (fact(topic=" "), "topic is missing or empty"),
        (fact(region=[]), "region is missing or empty"),
        (fact(today_source=""), "today_source is missing or empty"),
        (fact(client_requires=""), "client_requires is missing or empty"),
        (fact(client_by=""), "a requirement without client_by"),
        (fact(client_source=""), "a requirement without client_source"),
        (fact(client_quote=""), "a requirement without client_quote"),
        (fact(**UNKNOWN | {"client_by": "product"}), "an unknown requirement names a client_by"),
        (fact(**UNKNOWN | {"client_source": "FIELD-1 description"}),
         "an unknown requirement names a client_source"),
        (fact(region=["EU", "MARS"]), "unknown region: MARS"),
        (fact(client_by="tester"), "client_by is not an allowed role: tester"),
        (fact(client_source="a talk"), "client_source does not match source_pattern: a talk"),
        (fact(client_source="docs/gone.md, page 2"),
         "client_source names a document that is not in the repo: docs/gone.md"),
        (fact(client_source="FIELD-1 description, docs/gone.md"),
         "client_source names a document that is not in the repo: docs/gone.md"),
        (fact(code=[]), 'no anchor, although today_trust is "read in code"'),
        (fact(code=[{"at": "src/Gone.php"}]), "the file does not exist: src/Gone.php"),
        (fact(code=[{"at": "src"}]), "the file does not exist: src"),
        (fact(code=[{"at": "src/Gone.php::limit"}]),
         "the file does not exist: src/Gone.php::limit"),
        (fact(code=[{"at": f"{REFUND}#NO_SUCH"}]),
         f"no line holds the text: {REFUND}#NO_SUCH"),
        (fact(code=[{"at": "../out.php"}]), "the path is not inside the repo: ../out.php"),
        (fact(code=[{"at": "customers/a.php"}]),
         "the path is under forbidden_paths: customers/a.php"),
        (fact(replaces="orders.D9"), "replaces names no line: orders.D9"),
        (fact(replaced_by="orders.D1"),
         "replaced_by names orders.D1, whose replaces does not name this line"),
    ],
)  # fmt: skip
def test_each_error_of_a_fact_gives_a_non_zero_exit(
    repo: Path, capsys: Capture, row: Any, said: str
) -> None:
    write_lines(repo, "orders/facts", row)
    code, out = check(capsys, repo)
    assert code == cli.CHECK_FAILED
    held = [line for line in out.splitlines() if line.startswith("error: ")]
    assert len(held) == 1 and said in held[0] and held[0].startswith(f"error: {FACTS}:1")


@pytest.mark.parametrize(
    ("changed", "said"),
    [
        ({"confirmed_by": ""}, "confirmed_by is missing or empty"),
        ({"source": []}, "source is missing or empty"),
        ({"quote": ""}, "quote is missing or empty"),
        ({"decision": ""}, "decision is missing or empty"),
        ({"confirmed_by": "nobody"}, "confirmed_by is not an allowed role: nobody"),
        ({"source": ["FIELD-20 comment 501", "a talk"]},
         "source does not match source_pattern: a talk"),
        ({"replaces": "orders.12.a"},
         "replaces names orders.12.a, whose replaced_by does not name this line"),
    ],
)  # fmt: skip
def test_each_error_of_a_decision_gives_a_non_zero_exit(
    repo: Path, capsys: Capture, changed: dict[str, Any], said: str
) -> None:
    write_lines(repo, "orders/decisions", decision(**changed))
    code, out = check(capsys, repo)
    assert code == cli.CHECK_FAILED and said in out and "1 error," in out


def test_a_missing_code_field_is_an_error_and_an_empty_one_is_not(
    repo: Path, capsys: Capture
) -> None:
    without = decision()
    del without["code"]
    write_lines(repo, "orders/decisions", without)
    code, out = check(capsys, repo)
    assert code == cli.CHECK_FAILED and "code is missing" in out
    write_lines(repo, "orders/decisions", decision(code=[]))
    write_lines(repo, "orders/facts", fact(code=[], today_trust="told by a tester"))
    assert check(capsys, repo)[0] == cli.OK


def test_a_double_id_and_an_unknown_domain_are_errors(repo: Path, capsys: Capture) -> None:
    write_lines(repo, "orders/facts", fact(), fact())
    code, out = check(capsys, repo)
    assert code == cli.CHECK_FAILED
    assert f"error: {FACTS}:2 orders.12.a: the id also stands at {FACTS}:1" in out
    write_lines(repo, "orders/facts", fact())
    write_lines(repo, "nowhere/facts", fact("nowhere.1.a"))
    code, out = check(capsys, repo)
    assert code == cli.CHECK_FAILED and "unknown domain: nowhere" in out


def test_lines_that_point_to_each_other_are_sound(repo: Path, capsys: Capture) -> None:
    write_lines(
        repo, "orders/decisions",
        decision(replaced_by="orders.D2"), decision("orders.D2", replaces="orders.D1"),
    )  # fmt: skip
    assert check(capsys, repo)[0] == cli.OK


def test_an_optional_field_of_domains_json_that_is_not_there_leaves_its_check_out(
    repo: Path, capsys: Capture
) -> None:
    bare = {"format": 1, "domains": {"orders": {"name": "Orders"}}, "colour": "red"}
    (repo / "wiki" / "domains.json").write_text(json.dumps(bare), encoding="utf-8")
    write_lines(
        repo, "orders/facts",
        fact(region=["MARS"], client_by="nobody", client_source="a talk", flavour="new"),
    )  # fmt: skip
    assert check(capsys, repo)[0] == cli.OK


@pytest.mark.parametrize(
    "changed",
    [{"source_pattern": "("}, {"regions": "EU"}, {"roles": []}, {"forbidden_paths": [1]},
     {"domains": {"orders": {"code_pattern": "("}}}],
)  # fmt: skip
def test_a_rule_of_domains_json_that_cannot_be_used_is_an_error(
    repo: Path, capsys: Capture, changed: dict[str, Any]
) -> None:
    (repo / "wiki" / "domains.json").write_text(json.dumps(DOMAINS | changed), encoding="utf-8")
    code, out = check(capsys, repo)
    assert code == cli.CHECK_FAILED and "error: wiki/domains.json: " in out


def test_without_a_wiki_one_sentence_and_exit_0_but_a_broken_one_is_an_error(
    tmp_path: Path, capsys: Capture
) -> None:
    for words in ([], ["--stamp=orders.12.a"]):
        code, out = check(capsys, tmp_path, *words)
        assert (code, out.count("\n")) == (cli.OK, 1) and "No curated wiki here" in out
    curated(tmp_path, format=99)
    code, out = check(capsys, tmp_path)
    assert (code, out.count("\n")) == (cli.OK, 1) and "format 99" in out
    (tmp_path / "wiki" / "domains.json").write_text("{", encoding="utf-8")
    assert check(capsys, tmp_path)[0] == cli.CHECK_FAILED


def test_a_finding_on_a_hidden_line_never_names_the_ticket(repo: Path, capsys: Capture) -> None:
    write_lines(repo, "orders/facts", fact("orders.FIELD-12", client_source="FIELD-12 a talk"))
    github_config(repo)
    hide(repo, "FIELD-12")
    code, out = check(capsys, repo)
    assert code == cli.CHECK_FAILED and "FIELD-12" not in out
    assert f"error: {FACTS}:1 (hidden): client_source does not match source_pattern" in out
    code, out = check(capsys, repo, "--stamp=orders.FIELD-12")
    assert code == cli.CHECK_FAILED and "FIELD-12" not in out


# --------------------------------------------------------------------------- without an index


def test_without_an_index_a_method_or_object_is_not_compared(repo: Path, capsys: Capture) -> None:
    write_lines(repo, "orders/facts", on(f"{REFUND}::gone", "sql:dbo.Totals", sha="1:abc"))
    code, out = check(capsys, repo)
    assert code == cli.OK
    assert "0 errors, 0 warnings" in out
    assert "2 anchors not compared: there is no index; run code-atlas-build" in out
    assert not (repo / ".code-atlas").exists()


@pytest.mark.parametrize(
    "at", ["a\0b", "x" * 40_000, "../out.php", "/etc/hosts", "::m", "#x", "sql:"]
)
def test_an_anchor_that_names_no_place_in_the_repo_is_only_an_error(
    repo: Path, capsys: Capture, at: str
) -> None:
    write_lines(repo, "orders/decisions")
    write_lines(repo, "orders/facts", on(at))
    code, out = check(capsys, repo)
    assert code == cli.CHECK_FAILED and "1 error, 0 warnings." in out
    assert "not compared" not in out


@pytest.mark.parametrize("sha", ["0:3f9a0c1b2d4e", None])
def test_scheme_0_or_no_fingerprint_is_not_compared(
    repo: Path, capsys: Capture, sha: str | None
) -> None:
    write_lines(repo, "orders/facts", on(REFUND, sha=sha))
    code, out = check(capsys, repo)
    assert code == cli.OK and "0 warnings" in out and "not compared: no fingerprint of" in out


# --------------------------------------------------------------------------- with an index


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = coded(tmp_path_factory.mktemp("built") / "repo")
    config = load_config(root, adapters())
    config.db_path.parent.mkdir()
    with GraphStore(config.db_path) as store:
        full_build(config, store)
    return root


def adapters() -> dict[str, str]:
    clis = {"PHP": PHP, "SQL": SQL, "TYPESCRIPT": SCRIPT}
    return {f"CA_{name}_CMD": " ".join([*a.entry_argv, "--server"]) for name, a in clis.items()}


@pytest.fixture
def indexed(built: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name, value in adapters().items():
        monkeypatch.setenv(name, value)
    return Path(shutil.copytree(built, tmp_path / "repo"))


def stamped(capsys: Capture, root: Path, *ats: str) -> None:
    """One fact on ``ats``, its fingerprints renewed, and nothing to report."""
    write_lines(root, "orders/facts", on(*ats))
    code, out = check(capsys, root, "--stamp=orders.12.a")
    assert code == cli.OK, out
    code, out = check(capsys, root)
    assert code == cli.OK and "0 errors, 0 warnings" in out, out
    assert all(entry["sha"].startswith("1:") for entry in row_of(root)["code"])


LIMIT = f"{REFUND}::Refund::limit"
CORRECT = [
    "src/shop.css", "src/shop.css#.refund", "docs/refunds.md", f"{REFUND}#Refund", LIMIT,
    f"{REFUND}::limit", "src/cart.js::total", "src/cart.js::Cart::total", "src/cart.js::plain",
    "src/cart.js::Row::size", "sql:dbo.OnlyInSchema", "sql:NoSchema", "sql:dbo.NoSchema",
    "sql:dbo.InText", "sql:Totals",
]  # fmt: skip


def test_every_correct_form_of_an_anchor_can_be_stamped_and_checked(
    indexed: Path, capsys: Capture
) -> None:
    stamped(capsys, indexed, *CORRECT)
    edit(indexed, "docs/refunds.md", "above", "over")
    (indexed / "src" / "a.js").write_text("x = Cart::LIMIT;\n", encoding="utf-8")
    write_lines(indexed, "orders/facts", on("src/a.js#Cart::LIMIT"))
    assert check(capsys, indexed)[0] == cli.OK


@pytest.mark.parametrize(
    ("at", "name", "old", "new", "warns"),
    [
        (LIMIT, REFUND, "return 1;", "return 2;", False),
        (LIMIT, REFUND, "return 9;", "return 8;", False),
        (LIMIT, REFUND, "What the limit is.", "The limit.", False),
        (LIMIT, REFUND, "return 5;", "\r\n   return    5;\r\n", False),
        (LIMIT, REFUND, "return 5;", "return 6;", True),
        (LIMIT, REFUND, "// euros", "// dollars", True),
        (f"{REFUND}::limit", REFUND, "return 9;", "return 8;", True),
        (f"{REFUND}#CARD_ID", REFUND, "return 5;", "return 6;", False),
        (f"{REFUND}#CARD_ID", REFUND, "CARD_ID = 1", "CARD_ID = 2", True),
        (REFUND, REFUND, "return 1;", "return 2;", True),
        ("src/cart.js::total", "src/cart.js", "return 1;", "return 3;", False),
        ("src/cart.js::total", "src/cart.js", "rows.length", "rows.size", True),
        ("sql:dbo.Totals", "db/V9__totals.sql", "Note INT", "Note2 INT", False),
        ("sql:dbo.Totals", "db/schema.sql", "SELECT 1 AS Total", "SELECT 2 AS Total", False),
        ("sql:dbo.Totals", "db/V9__totals.sql", "SUM(Amount)", "MAX(Amount)", True),
    ],
)
def test_only_a_change_of_the_anchored_text_warns(
    indexed: Path, capsys: Capture, at: str, name: str, old: str, new: str, warns: bool
) -> None:
    stamped(capsys, indexed, at)
    edit(indexed, name, old, new)
    code, out = check(capsys, indexed)
    said = f"warning: {FACTS}:1 orders.12.a: the code changed since this line was checked: {at}"
    assert code == cli.OK and (said in out) == warns
    assert f"0 errors, {'1 warning' if warns else '0 warnings'}." in out
    marked = cli.main(["--repo", str(indexed), "rules", "orders", "refund limit"])
    assert marked == cli.OK
    assert ("Mark: the code changed" in capsys.readouterr().out) == warns


def test_migrations_renamed_redefined_and_only_naming_the_object(
    indexed: Path, capsys: Capture
) -> None:
    stamped(capsys, indexed, "sql:dbo.Totals")
    clean = "0 errors, 0 warnings."
    git(indexed, "mv", "db/V9__totals.sql", "db/V11__renamed.sql")
    assert clean in check(capsys, indexed)[1]
    later = indexed / "db" / "V12__names.sql"
    later.write_text("UPDATE dbo.Refund SET Note = 1 -- dbo.Totals\n", encoding="utf-8")
    assert clean in check(capsys, indexed)[1]
    commit(indexed)
    assert clean in check(capsys, indexed)[1]
    later.write_text("ALTER VIEW dbo.Totals AS\nSELECT 7 AS Total\n", encoding="utf-8")
    code, out = check(capsys, indexed)
    assert code == cli.OK and "changed since this line was checked: sql:dbo.Totals" in out


def test_version_10_comes_after_9(indexed: Path, capsys: Capture) -> None:
    stamped(capsys, indexed, "sql:dbo.Totals")
    new = indexed / "db" / "V10__totals.sql"
    new.write_text("ALTER VIEW dbo.Totals AS\nSELECT 10 AS Total\n", encoding="utf-8")
    assert "0 errors, 1 warning." in check(capsys, indexed)[1]


def test_a_deleted_php_method_or_a_renamed_file_is_an_error(
    indexed: Path, capsys: Capture
) -> None:
    stamped(capsys, indexed, LIMIT)
    edit(indexed, REFUND, "public function limit() {\n        return 5;", "public function l() {")
    code, out = check(capsys, indexed)
    assert code == cli.CHECK_FAILED and f"the method does not exist: {LIMIT}" in out
    write_lines(indexed, "orders/facts", on(f"{REFUND}::limit"))
    assert check(capsys, indexed)[0] == cli.OK  # the other class still has one
    git(indexed, "mv", REFUND, "src/Money.php")
    code, out = check(capsys, indexed)
    assert code == cli.CHECK_FAILED and f"the file does not exist: {REFUND}::limit" in out


@pytest.mark.parametrize(
    ("at", "old", "new"),
    [
        ("sql:dbo.Totalz", "", ""),
        ("src/cart.js::total", "Cart.total = function (rows)", "Cart.sum = function (rows)"),
        ("src/cart.js::plain", "function plain", "function simple"),
        ("src/cart.js::Row::size", "size()", "count()"),
        ("src/shop.css::refund", "", ""),
    ],
)
def test_a_name_neither_the_index_nor_the_text_has_is_a_warning(
    indexed: Path, capsys: Capture, at: str, old: str, new: str
) -> None:
    write_lines(indexed, "orders/facts", on(at))
    edit(indexed, "src/cart.js", old, new)
    code, out = check(capsys, indexed)
    assert code == cli.OK and f"not found, check the name: {at}" in out


def test_a_table_the_index_does_not_know_is_a_warning(indexed: Path, capsys: Capture) -> None:
    tables = ["dbo.Refund", "[dbo].[refund]", "Refund", "dbo.Rfund"]
    write_lines(indexed, "orders/facts", fact(tables=tables))
    code, out = check(capsys, indexed)
    assert code == cli.OK and "0 errors, 1 warning." in out
    assert "code-atlas does not know the table: dbo.Rfund" in out


def test_an_index_of_another_contract_compares_nothing(indexed: Path, capsys: Capture) -> None:
    write_lines(indexed, "orders/facts", on(f"{REFUND}::gone", "sql:dbo.Nope"))
    db = sqlite3.connect(indexed / ".code-atlas" / "graph.db")
    db.execute("UPDATE meta SET value = '1' WHERE key = 'contract_version'")
    db.commit()
    db.close()
    code, out = check(capsys, indexed)
    assert code == cli.OK and "2 anchors not compared: the index is from another version" in out


def test_a_worktree_is_checked_against_its_own_files(
    indexed: Path, tmp_path: Path, capsys: Capture
) -> None:
    stamped(capsys, indexed, LIMIT, "sql:dbo.Totals")
    commit(indexed)
    tree = tmp_path / "tree"
    git(indexed, "worktree", "add", "-q", str(tree))
    assert "0 errors, 0 warnings." in check(capsys, tree)[1]
    edit(tree, REFUND, "return 5;", "return 6;")
    edit(tree, "db/V9__totals.sql", "SUM", "MAX")
    assert "0 errors, 2 warnings." in check(capsys, tree)[1]
    assert "0 errors, 0 warnings." in check(capsys, indexed)[1]


def test_the_second_run_asks_the_index_nothing(
    indexed: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch
) -> None:
    stamped(capsys, indexed, LIMIT, "sql:dbo.Totals")
    asked: list[Any] = []
    real_ask: Callable[..., Any] = graph.curated_code

    def spy(root: Path, asks: Any) -> Any:
        asked.extend(asks)
        return real_ask(root, asks)

    monkeypatch.setattr(graph, "curated_code", spy)
    assert "0 errors, 0 warnings." in check(capsys, indexed)[1]
    assert asked == []
    edit(indexed, REFUND, "return 1;", "return 2;")
    assert "0 errors, 0 warnings." in check(capsys, indexed)[1]
    assert {"at": LIMIT} in asked


def test_many_objects_ask_git_no_more_often_than_one(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """547: counted, not timed. Each object the index lacks asked git three times of its own."""
    held = "".join(f"CREATE VIEW x.O{n} AS\nSELECT {n} AS N\nGO\n" for n in range(6))
    (indexed / "db" / "note.sql").write_text(held, encoding="utf-8")
    commit(indexed)
    asks = [anchor(f"sql:x.O{n}") for n in range(6)]
    monkeypatch.setattr(graph, "curated_code", lambda root, asked: [{"state": "none"}] * len(asked))
    started: list[str] = []
    real = gitutil._run_bytes

    def spy(root: Path, *words: str, **more: Any) -> bytes | None:
        started.append(words[0])
        return real(root, *words, **more)

    monkeypatch.setattr(gitutil, "_run_bytes", spy)
    one = prints.of(indexed, asks[:1]).at
    alone = len(started)
    started.clear()
    (indexed / ".code-atlas" / prints.CACHE).unlink()
    many = prints.of(indexed, asks).at
    assert len(started) <= alone, started
    assert {p.state for p in many.values()} == {"unchanged"}
    assert len({p.sha for p in many.values()}) == 6 and many[asks[0].at] == one[asks[0].at]


def test_more_names_than_one_command_line_holds_are_all_found(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """547: Windows refuses a command line over 32,767 characters."""
    names = [f"x.{'Long' * 28}{n}" for n in range(410)]
    (indexed / "db" / "note.sql").write_text(
        "".join(f"CREATE VIEW {name} AS\nSELECT 1 AS N\nGO\n" for name in names), encoding="utf-8"
    )
    commit(indexed)
    lengths: list[int] = []
    real = gitutil._run_bytes

    def spy(root: Path, *words: str, **more: Any) -> bytes | None:
        lengths.append(sum(len(word) + 3 for word in words))
        return real(root, *words, **more)

    monkeypatch.setattr(gitutil, "_run_bytes", spy)
    held = written.object_prints(indexed, [*names, "x.Nobody"])
    assert 0 < max(lengths) < 32_000
    assert held.pop("x.Nobody").state == "not found"
    assert len(held) == 410 and {p.state for p in held.values()} == {"unchanged"}


def test_a_changed_file_is_read_as_often_for_many_names_as_for_one(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """547: with an index some commits behind, each changed file was opened once for each name."""
    (indexed / "db" / "note.sql").write_text("SELECT 1 AS N\nGO\n", encoding="utf-8")
    opened: list[str] = []
    real = curated_code.read_bytes

    def spy(root: Path, path: Path, **more: Any) -> bytes:
        opened.append(path.name)
        return real(root, path, **more)

    monkeypatch.setattr(curated_code, "read_bytes", spy)
    config = load_config(indexed)

    def reads(count: int) -> int:
        opened.clear()
        asks = [{"table": f"x.Lost{n}"} for n in range(count)]
        asks += [{"at": f"sql:x.Gone{n}"} for n in range(count)]
        assert len(curated_code.places(config, asks)) == 2 * count
        return opened.count("note.sql")

    assert 0 < reads(1) == reads(9)


def test_a_committed_file_that_names_nothing_asked_is_not_opened(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """547: after a pull each changed file was opened, and Windows is slow to open a new file."""
    for name, text in (("plain", "SELECT 1 AS N\nGO\n"), ("maker", "CREATE VIEW x.Late AS\nGO\n")):
        (indexed / "db" / f"{name}.sql").write_text(text, encoding="utf-8")
    git(indexed, "config", "filter.other.clean", "sed s/Kept/Stored/")
    (indexed / ".gitattributes").write_text("db/kept.sql filter=other\n", encoding="utf-8")
    (indexed / "db" / "kept.sql").write_text("CREATE TABLE x.Kept (N INT)\nGO\n", encoding="utf-8")
    commit(indexed)
    opened: list[str] = []
    real = curated_code.read_bytes

    def spy(root: Path, path: Path, **more: Any) -> bytes:
        opened.append(path.name)
        return real(root, path, **more)

    monkeypatch.setattr(curated_code, "read_bytes", spy)
    config = load_config(indexed)
    asks = [{"at": "sql:x.Late"}, {"table": "x.Kept"}, {"table": "x.Nobody"}]
    late, table, nobody = curated_code.places(config, asks)
    assert (late["state"], late["file"]) == ("found", "db/maker.sql")
    assert (table["known"], nobody["known"]) == (True, False)
    assert "plain.sql" not in opened and "kept.sql" in opened
    (indexed / "db" / "plain.sql").write_text(
        "CREATE TABLE x.Nobody (N INT)\nGO\n", encoding="utf-8"
    )
    assert curated_code.places(config, asks[2:])[0]["known"] is True


@pytest.mark.parametrize("flag", ["", "--skip-worktree", "--assume-unchanged", "filter"])
@pytest.mark.parametrize("below", [False, True])
def test_a_text_of_the_same_size_that_git_does_not_hold_is_read_from_the_file(
    indexed: Path, tmp_path: Path, flag: str, below: bool
) -> None:
    """547: git's text would answer for the edit; ``below``: the root is a folder of the repo."""
    root = indexed
    if below:
        root = tmp_path / "whole" / "part"
        shutil.copytree(indexed, root, ignore=shutil.ignore_patterns(".git"))
        git(root.parent, "init", "-q")
    late = root / "db" / "late.sql"
    (root / ".codeatlasignore").write_text("db/late.sql\n", encoding="utf-8")
    late.write_text("CREATE VIEW x.Nope AS\nSELECT 1 AS N\nGO\n", encoding="utf-8")
    if flag == "filter":
        git(root, "config", "filter.same.clean", "sed s/Late/Nope/")
        (root / ".gitattributes").write_text("*.sql filter=same\n", encoding="utf-8")
    commit(root)
    config = load_config(root)
    with GraphStore(config.db_path) as store:
        full_build(config, store)
    late.write_text("CREATE VIEW x.Late AS\nSELECT 1 AS N\nGO\n", encoding="utf-8")
    if flag.startswith("--"):
        git(root, "update-index", flag, "db/late.sql")
    (row,) = curated_code.places(config, [{"at": "sql:x.Late"}])
    assert (row["state"], row.get("file")) == ("found", "db/late.sql")


def test_an_edit_that_git_does_not_see_is_searched_for_every_object(indexed: Path) -> None:
    kept = indexed / "db" / "kept.sql"
    kept.write_text("CREATE VIEW x.Before AS\nSELECT 1 AS N\nGO\n", encoding="utf-8")
    commit(indexed)
    git(indexed, "update-index", "--skip-worktree", "db/kept.sql")
    kept.write_text("CREATE VIEW x.BEFORE AS\nSELECT 22 AS N\nGO\n", encoding="utf-8")
    sha = sha_of("CREATE VIEW x.BEFORE AS\nSELECT 22 AS N\n")
    for names in (["x.Before"], ["x.Before", "x.Other"]):
        found = written.object_prints(indexed, names)["x.Before"]
        assert (found.state, found.sha) == (UNCHANGED, sha)


def test_an_object_behind_a_filter_is_searched_in_the_file(indexed: Path) -> None:
    git(indexed, "config", "filter.same.clean", "sed s/Late/Nope/")
    (indexed / ".gitattributes").write_text("*.sql filter=same\n", encoding="utf-8")
    late = indexed / "db" / "late.sql"
    late.write_text("CREATE VIEW x.Late AS\nSELECT 1 AS N\nGO\n", encoding="utf-8")
    commit(indexed)
    assert written.object_prints(indexed, ["x.Late"])["x.Late"].state == UNCHANGED


def test_every_file_is_read_when_they_are_more_than_are_held_at_a_time(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(written, "_HELD", 2)
    names = [f"x.Own{n}" for n in range(5)]
    for name in names:
        text = f"CREATE VIEW {name} AS\nSELECT 1 AS N\nGO\n"
        (indexed / "db" / f"{name}.sql").write_text(text, encoding="utf-8")
    found = written.object_prints(indexed, names)
    assert [found[name].state for name in names] == [UNCHANGED] * 5


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="a named pipe is made on POSIX only")
def test_an_anchor_on_a_pipe_is_not_opened(indexed: Path) -> None:
    os.mkfifo(indexed / "src" / "pipe")
    piped = anchor("src/pipe")
    assert prints.of(indexed, [piped, anchor("src/shop.css")]).at[piped.at].state == GONE


def test_an_object_is_not_compared_when_git_cannot_say_what_was_edited(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gitutil, "unlike_head", lambda *_: None)
    assert written.object_prints(indexed, ["x.Nope"])["x.Nope"].state == NOT_COMPARED


@pytest.mark.parametrize("rule", ["filter=same", "ident", "working-tree-encoding=UTF-16LE"])
def test_a_file_that_git_converts_is_unlike_the_one_git_holds(indexed: Path, rule: str) -> None:
    (indexed / "db" / "odd.sql").write_bytes("SELECT 1".encode("utf-16-le"))
    (indexed / ".gitattributes").write_text(f"db/odd.sql {rule}\n", encoding="utf-8")
    commit(indexed)
    assert gitutil.unlike_head(indexed) == {"db/odd.sql"}


def test_the_anchored_files_are_opened_side_by_side(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    together, read = threading.Barrier(2, timeout=20), written.text_of
    met: list[str] = []

    def meet(root: Path, path: str, *old: Any) -> str | None:
        together.wait()  # raises when the files are opened one after the other
        met.append(path)
        return read(root, path, *old)

    monkeypatch.setattr(written, "text_of", meet)
    prints.of(indexed, [anchor("src/shop.css"), anchor("docs/refunds.md")])
    assert sorted(met) == ["docs/refunds.md", "src/shop.css"]


def test_a_file_is_searched_only_for_the_names_it_may_hold(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """547: the slow pattern ran for each name on each file that git named for another one."""
    names = [f"x.Own{n}" for n in range(6)]
    for name in names:
        text = f"CREATE VIEW {name} AS\nSELECT 1 AS N\nGO\n"
        (indexed / "db" / f"{name}.sql").write_text(text, encoding="utf-8")
    commit(indexed)
    asked: list[str] = []
    real = written._word

    def spy(bare: str) -> re.Pattern[str]:
        asked.append(bare)
        return real(bare)

    monkeypatch.setattr(written, "_word", spy)
    assert {found.state for found in written.object_prints(indexed, names).values()} == {UNCHANGED}
    assert sorted(asked) == [name[2:] for name in names]


def test_only_so_much_is_taken_from_git_and_the_rest_is_opened(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    texts = {"one": "CREATE TABLE x.One (N INT)\nGO\n", "two": "CREATE TABLE x.Two (N INT)\nGO\n"}
    for name, text in texts.items():
        (indexed / "db" / f"{name}.sql").write_text(text, encoding="utf-8")
    (indexed / "db" / "linked.sql").symlink_to("two.sql")
    commit(indexed)
    asked: list[int] = []
    real = gitutil.blob_contents

    def spy(root: Path, blobs: Sequence[str], **more: Any) -> dict[str, bytes] | None:
        asked.append(len(blobs))
        return real(root, blobs, **more)

    monkeypatch.setattr(gitutil, "blob_contents", spy)
    config = load_config(indexed)
    asks = [{"table": "x.One"}, {"table": "x.Two"}, {"table": "x.Nobody"}]
    small = len("two.sql") + len(texts["one"])  # the link, then the first file
    for room, most in ((curated_code._FROM_GIT, 2), (small, 1), (0, 0)):
        asked.clear()
        monkeypatch.setattr(curated_code, "_FROM_GIT", room)
        assert [row["known"] for row in curated_code.places(config, asks)] == [True, True, False]
        assert max(asked) == most


def test_a_name_that_was_not_found_is_asked_again_after_a_new_index(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gone = anchor(f"{REFUND}::nobody")
    answers = [{"state": "none"}, {"state": "found", "sha": "1:0123456789ab"}]
    monkeypatch.setattr(graph, "curated_code", lambda root, asks: [answers.pop(0)])
    states = [prints.of(indexed, [gone]).at[gone.at].state for _ in range(2)]
    assert states == ["gone", "gone"] and len(answers) == 1
    os.utime(indexed / ".code-atlas" / "graph.db", (1, 1))
    assert prints.of(indexed, [gone]).at[gone.at].state == "unchanged"


# --------------------------------------------------------------------------- renew by id


def test_a_stamp_changes_one_line_and_only_its_fingerprints(repo: Path, capsys: Capture) -> None:
    old = "1:000000000000"
    shape = (
        '{"id": "orders.N.a",  "topic":"refund limit", "region": ["EU"], '
        '"flavour": "\\u00e9 \u00e9", "today": "The \\"sha\\": \\"x\\" is }", '
        '"today_source": "code", "client_requires": "unknown", '
        '"code": [{"sha": "OLD", "at": "FILE"}, {"at":"FILE#CARD_ID"}], '
        '"more": {"code": [{"sha": "keep"}]}}'
    ).replace("OLD", old).replace("FILE", REFUND)
    rows = [shape.replace("orders.N", f"orders.{n}") for n in (1, 2, 3)]
    path = repo / FACTS
    before = b"\xef\xbb\xbf" + "\r\n".join(rows).encode()
    path.write_bytes(before)
    assert "3 warnings" in check(capsys, repo)[1]
    code, out = check(capsys, repo, "--stamp=orders.2.a")
    assert code == cli.OK and "renewed orders.2.a" in out
    was, now = before.split(b"\n"), path.read_bytes().split(b"\n")
    assert [n for n, (a, b) in enumerate(zip(was, now, strict=True)) if a != b] == [1]
    row = json.loads(now[1])
    whole, text = (entry.pop("sha") for entry in row["code"])
    assert whole.startswith("1:") and text.startswith("1:") and old not in (whole, text)
    assert now[1].replace(f', "sha": "{text}"'.encode(), b"").replace(
        f', "sha":"{text}"'.encode(), b""
    ).replace(whole.encode(), old.encode()) == was[1]
    assert "2 warnings" in check(capsys, repo)[1]


def test_a_stamp_names_what_it_could_not_renew(repo: Path, capsys: Capture) -> None:
    write_lines(repo, "orders/facts", on(REFUND, f"{REFUND}::limit", "src/Gone.php", sha="1:abc"))
    code, out = check(capsys, repo, "--stamp=orders.12.a,orders.99.z")
    assert code == cli.CHECK_FAILED
    assert "no readable line has the id orders.99.z" in out
    assert "not renewed: src/Gone.php: the file does not exist" in out
    assert f"not renewed: {REFUND}::limit: there is no index" in out
    shas = [entry["sha"] for entry in row_of(repo)["code"]]
    assert shas[0] != "1:abc" and shas[1:] == ["1:abc", "1:abc"]


def test_a_stamp_refuses_an_id_that_stands_twice(repo: Path, capsys: Capture) -> None:
    write_lines(repo, "orders/facts", fact(), fact())
    before = (repo / FACTS).read_bytes()
    code, out = check(capsys, repo, "--stamp=orders.12.a")
    assert code == cli.CHECK_FAILED and "more than one line has the id orders.12.a" in out
    assert (repo / FACTS).read_bytes() == before


def test_there_is_no_form_that_renews_all(repo: Path, capsys: Capture) -> None:
    for words in (["--stamp"], ["--stamp="], ["--stamp=,"]):
        with pytest.raises(SystemExit) as stopped:
            cli.main(["--repo", str(repo), "rules-check", *words])
        assert stopped.value.code == 2


def test_an_unchanged_file_is_not_parsed_unless_the_index_dropped_a_repeat(
    indexed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The index keeps the first of two definitions with one name; the anchor stands on both."""
    parsed: list[str] = []
    real = curated_code.parse_files

    def spy(config: Any, paths: Any) -> Any:
        parsed.extend(paths)
        return real(config, paths)

    monkeypatch.setattr(curated_code, "parse_files", spy)
    twice = "src/twice.php"
    body = "<?php\nif (A) {\n    function pay() { return 1; }\n} else {\n"
    (indexed / twice).write_text(body + "    function pay() { return 2; }\n}\n", encoding="utf-8")
    once = "src/once.php"
    (indexed / once).write_text("<?php\nfunction only()\n{\n    return 5;\n}\n", encoding="utf-8")
    git(indexed, "add", "-A")
    config = load_config(indexed, adapters())
    with GraphStore(config.db_path) as store:
        full_build(config, store)
    asks = [{"at": f"{once}::only"}, {"at": "sql:dbo.Totals"}, {"at": f"{twice}::pay"}]
    first, second, both = curated_code.places(config, asks)
    assert first["state"] == second["state"] == "found"
    assert both["spans"] == [[3, 3], [5, 5]]
    assert parsed == [twice]
    edit(indexed, once, "return 5;", "return\n5;")
    after = curated_code.places(config, asks[:1])[0]
    assert after["spans"] != first["spans"] and parsed == [twice, once]


def test_a_text_that_never_closes_is_not_compared() -> None:
    held = written.member_print("A.save = function () {\n  return `x;\n}\n", "save")
    assert held is not None and held.why == written.NO_END
    whole = written.member_print("A.save = function () {\n  return `}`;\n};\n", "save")
    assert whole is not None and whole.state == "unchanged"


@pytest.mark.parametrize(
    ("text", "word", "found"),
    [
        ("CREATE VIEW dbo.Other AS", "vShop", False),
        ("x = function VSHOP(", "vShop", True),
        ("a->vShop(); A::vShop(); b.vShop();", "vShop", False),
        ("vShop2 = 1", "vShop", False),
        ("é function vshop(", "vShop", True),
        ("function CAF\u00c9(", "caf\u00e9", True),
    ],
)
def test_the_plain_search_first_answers_as_the_pattern_does(
    text: str, word: str, found: bool
) -> None:
    assert curated_code._again(text, word) is found
