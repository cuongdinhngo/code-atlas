"""``rules-changed`` by name: a change that names what a line cites, elsewhere (553).

Every name here is synthetic (R2.4).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.curated_repo import DOMAINS, coded, commit, decision, fact, git, write_lines
from tests.wiki_trackers import github_config, hide
from wiki_kit import cli

CODE = "the change names it: "
LINES = {
    "orders.method": "src/Refund.php::Refund::refundLimit",
    "orders.field": "src/Refund.php::Refund::$cardLimit",
    "orders.text": "src/Refund.php#CARD_ID",
    "orders.phrase": "src/Refund.php#CARD_ID = 1",
    "orders.view": "sql:dbo.RefundTotals",
    "orders.plain": "sql:dbo.Totals",
    "orders.save": "src/Refund.php::Refund::save",
    "orders.make": "src/Refund.php::Refund::__construct",
}
Capture = pytest.CaptureFixture[str]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Lines on ``src/Refund.php``, which no test changes, and a branch with no change. Without an
    index, as a name is looked for in the text alone."""
    (tmp_path / "repo").mkdir()
    root = coded(tmp_path / "repo")
    write_lines(root, "orders/facts", *(fact(i, code=[{"at": a}]) for i, a in LINES.items()))
    write_lines(root, "orders/decisions", decision(tables=["dbo.Refund"], code=[]))
    commit(root)
    git(root, "switch", "-qc", "work")
    return root


def put(root: Path, name: str, text: str) -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text, encoding="utf-8")


def said(capsys: Capture, root: Path, *words: str) -> str:
    capsys.readouterr()
    assert cli.main(["--repo", str(root), "rules-changed", *words]) == cli.OK
    return capsys.readouterr().out


def named(out: str) -> dict[str, str]:
    rows = [row[2:].split(" · ") for row in out.splitlines() if row.startswith("- ")]
    return {row[0]: row[-1] for row in rows if row[-1].startswith(CODE)}


@pytest.mark.parametrize("committed", [False, True])
def test_an_override_in_another_file_names_the_line(
    repo: Path, capsys: Capture, committed: bool
) -> None:
    put(repo, "src/Sub.php", "<?php\nclass Sub extends Refund { function refundLimit() {} }\n")
    if committed:
        commit(repo)
    out = said(capsys, repo)
    assert named(out) == {"orders.method": f"{CODE}refundLimit in src/Sub.php"}
    assert "not known to change their own code" in out and "--stamp" not in out
    assert "New files: src/Sub.php\n" in out
    assert "found: refundLimit." in out and "changed lines of 1 file;" in out


@pytest.mark.parametrize(
    ("text", "ids"),
    [
        ("$this->cardLimit = 1;", {"orders.field"}),
        ("private $cardLimit;", {"orders.field"}),
        ("$refundLimit = 1;", set()),
        ("refundLimits(); xrefundLimit(); RefundLimit();", set()),
        ("return CARD_ID;", {"orders.text"}),
        ("$a->save(); $a->limit(); __construct();", set()),
        ("SELECT * FROM [dbo].[refundtotals]", {"orders.view"}),
        ("SELECT * FROM RefundTotalsByYear", set()),
        ("SELECT * FROM dbo.Totals", {"orders.plain"}),
        ("SELECT * FROM [DBO] . [Totals]", {"orders.plain"}),
        ('SELECT * FROM "dbo"."Totals"', {"orders.plain"}),
        ("SELECT Totals FROM sales.Totals", set()),
        ("UPDATE dbo.Refund SET Amount = 1", {"orders.D1"}),
        ("refund = Refund()", set()),
    ],
)
def test_which_words_count(repo: Path, capsys: Capture, text: str, ids: set[str]) -> None:
    put(repo, "src/cart.js", (repo / "src/cart.js").read_text(encoding="utf-8") + text + "\n")
    assert set(named(said(capsys, repo))) == ids


def test_only_the_changed_lines_are_searched(repo: Path, capsys: Capture) -> None:
    put(repo, "src/use.js", "refundLimit();\nother();\n")
    commit(repo)
    git(repo, "branch", "-f", "main")
    put(repo, "src/use.js", "  refundLimit();\nelse();\n")
    assert named(said(capsys, repo)) == {}
    put(repo, "src/use.js", "other();\n")
    assert set(named(said(capsys, repo))) == {"orders.method"}  # a use that is gone counts
    (repo / "src/use.js").unlink()
    assert set(named(said(capsys, repo))) == {"orders.method"}


def test_a_renamed_file_is_no_change_and_not_new(repo: Path, capsys: Capture) -> None:
    put(repo, "src/use.js", "refundLimit();\nother();\n")
    commit(repo)
    git(repo, "branch", "-f", "main")
    git(repo, "mv", "src/use.js", "src/used.js")
    out = said(capsys, repo)
    assert named(out) == {} and "New files" not in out
    (repo / "lib").mkdir()
    git(repo, "mv", "src/used.js", "lib/use.js")
    put(repo, "lib/use.js", "refundLimit();\nother();\ncardLimit;\n")
    assert set(named(said(capsys, repo))) == {"orders.field"}
    put(repo, "lib/use.js", "refundLimit();\nother();\nrefundLimit();\n")
    assert set(named(said(capsys, repo))) == {"orders.method"}  # a second call, not the moved one


def test_an_override_counts_though_a_removed_file_held_its_line(
    repo: Path, capsys: Capture
) -> None:
    row = "  public function refundLimit() {}\n"
    put(repo, "src/Old.php", f"<?php\nclass Old {{\n{row}}}\n")
    commit(repo)
    git(repo, "branch", "-f", "main")
    (repo / "src/Old.php").unlink()
    put(repo, "src/Sub.php", f"<?php\nclass Sub extends Refund {{\n{row}}}\n")
    out = said(capsys, repo)
    assert "orders.method" in named(out) and "New files: src/Sub.php\n" in out


def test_new_files_are_told_from_renamed_ones_by_their_text(repo: Path, capsys: Capture) -> None:
    put(repo, "src/big.js", "alpha();\nbeta();\n")
    put(repo, "src/empty.js", "")
    (repo / "src/logo.bin").write_bytes(b"\x00\x01")
    commit(repo)
    git(repo, "branch", "-f", "main")
    git(repo, "mv", "src/empty.js", "src/void.js")
    git(repo, "mv", "src/logo.bin", "src/mark.bin")
    (repo / "src/big.js").unlink()
    put(repo, "src/a.js", "alpha();\n")
    put(repo, "src/b.js", "beta();\n")
    assert "New files: src/a.js, src/b.js\n" in said(capsys, repo)


def test_a_file_that_cannot_be_read_as_text_is_no_removed_one(repo: Path, capsys: Capture) -> None:
    put(repo, "src/use.js", "refundLimit();\n")
    commit(repo)
    git(repo, "branch", "-f", "main")
    (repo / "src/use.js").write_bytes(b"refundLimit();\n\x00")
    assert named(said(capsys, repo)) == {}


def test_a_name_two_lines_write_differently_counts_once(repo: Path, capsys: Capture) -> None:
    places = (LINES["orders.method"], "sql:refundLimit")
    rows = [fact(f"orders.{n}", code=[{"at": at}]) for n, at in enumerate(places)]
    write_lines(repo, "orders/facts", *rows)
    write_lines(repo, "orders/decisions")
    put(repo, "src/use.js", "refundLimit();\n")
    assert "Looked for 1 name that" in (out := said(capsys, repo)) and "found: refundLimit." in out


def test_a_line_whose_code_changed_is_named_once(repo: Path, capsys: Capture) -> None:
    path = repo / "src/Refund.php"
    put(repo, "src/Refund.php", path.read_text(encoding="utf-8").replace("CARD_ID = 1", "X = 1"))
    out = said(capsys, repo)
    assert out.count("- orders.text ·") == 1 and "orders.text" not in named(out)


def test_what_was_left_out_is_said(repo: Path, capsys: Capture) -> None:
    put(repo, "src/use.js", "save();\n")
    out = said(capsys, repo)
    assert "found: none. Too everyday to use, though the change has them: save.\n" in out
    assert "Names looked for" not in out
    full = said(capsys, repo, "--names")
    looked = next(row for row in full.splitlines() if row.startswith("Names looked for: "))
    assert "refundLimit" in looked and "dbo.Refund" in looked and "save" not in looked
    assert "everyday ones: __construct, save\n" in full


def test_the_wiki_and_files_outside_the_code_folders_do_not_count(
    repo: Path, capsys: Capture
) -> None:
    put(repo, "wiki/notes.md", "refundLimit\n")
    assert len(said(capsys, repo).splitlines()) == 1
    spec = DOMAINS | {"ask": {"folders": {"src/": ""}}}
    (repo / "wiki/domains.json").write_text(json.dumps(spec), encoding="utf-8")
    put(repo, "docs/limits.md", "refundLimit\n")
    out = said(capsys, repo)
    assert "New files: docs/limits.md" in out and "Looked for" not in out and not named(out)
    put(repo, "src/use.js", "refundLimit();\n")
    assert set(named(said(capsys, repo))) == {"orders.method"}


def test_quiet_speaks_only_when_there_is_a_line(repo: Path, capsys: Capture) -> None:
    put(repo, "src/use.js", "save();\n")
    assert said(capsys, repo, "--quiet") == ""
    put(repo, "src/use.js", "refundLimit();\n")
    assert set(named(said(capsys, repo, "--quiet"))) == {"orders.method"}


def test_the_names_of_a_hidden_line_never_show(repo: Path, capsys: Capture) -> None:
    secret = fact("orders.secret", code=[{"at": "sql:dbo.SecretTotals"}], tickets=["FIELD-9"])
    shown = fact("orders.method", tickets=["FIELD-8"], code=[{"at": LINES["orders.method"]}])
    write_lines(repo, "orders/facts", secret, shown)
    github_config(repo)
    hide(repo, "FIELD-9")
    put(repo, "src/use.js", "secretTotals();\n")
    out = said(capsys, repo, "--names")
    assert "Named by the change: 1 line not shown (hidden)." in out
    assert "No curated line stands on code this change touched" in out
    assert "SecretTotals" not in out and "orders.secret" not in out


def test_a_binary_file_is_listed_and_not_read(repo: Path, capsys: Capture) -> None:
    (repo / "src/logo.bin").write_bytes(b"\x00\x01refundLimit\n")
    out = said(capsys, repo)
    assert named(out) == {} and "New files: src/logo.bin" in out


def test_long_lists_are_cut(repo: Path, capsys: Capture) -> None:
    for number in range(25):
        put(repo, f"src/n{number:02}.js", "refundLimit();\n")
    out = said(capsys, repo)
    assert named(out) == {"orders.method": f"{CODE}refundLimit in src/n00.js (+24)"}
    assert "src/n19.js (+5)\n" in out and "src/n20.js" not in out
