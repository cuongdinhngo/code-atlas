"""``code-atlas-wiki rules``: read a curated wiki (540). Every name here is synthetic (R2.4)."""

from __future__ import annotations

import json
import subprocess
import sys
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from code_atlas import curated as reader
from tests.curated_repo import curated, decision, fact, write_lines
from tests.timing import fastest
from tests.wiki_trackers import github_config, hide
from wiki_kit import cli, exclusion

REFUND = "src/Refund.php"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    return curated(tmp_path)


def ask(capsys: pytest.CaptureFixture[str], root: Path, *words: str) -> str:
    """What ``rules`` prints; it exits 0 whatever it finds."""
    assert cli.main(["--repo", str(root), "rules", *words]) == cli.OK
    return capsys.readouterr().out


# --------------------------------------------------------------------------- the four questions


def test_the_domains_with_their_counts_and_no_config_or_index(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = ask(capsys, repo)
    assert out.splitlines()[0] == "2 domains shown, 0 not shown."
    assert "orders: Orders and refunds (orders, refunds, vouchers)" in out
    assert "2 lines, 1 decision, 1 with a requirement" in out
    assert "stock: Stock (stock levels)\n  nothing written down" in out
    assert sorted(p.name for p in repo.iterdir()) == ["src", "wiki"]


def test_the_topics_of_a_domain_with_their_counts(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    unknown = {"client_requires": "unknown, ask product", "client_by": "", "client_source": ""}
    write_lines(repo, "orders/facts", fact(), fact("orders.13.a", topic="vouchers", **unknown))
    out = ask(capsys, repo, "orders")
    assert out.splitlines()[0] == "2 topics shown, 0 not shown."
    assert "refund limit: 2 lines, 1 decision, 1 with a requirement" in out
    assert "vouchers: 1 line, 0 decisions, 0 with a requirement" in out


def test_a_topic_puts_decisions_first_and_today_apart_from_asked(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_lines(repo, "orders/facts", fact(missing="The import was not checked."))
    write_lines(repo, "orders/decisions", decision(quote_differs="A tester disagreed."))
    out = ask(capsys, repo, "orders", "refund", "limit")
    assert out.splitlines()[0] == "2 lines shown, 0 not shown."
    order = [
        "orders.D1 · decision · orders / refund limit · EU, US",
        "Decision: A refund never goes to a different card.",
        'Confirmed by: product, FIELD-20 comment 501: "same card only"',
        "The source differs: A tester disagreed.",
        "orders.12.a · fact · orders / refund limit · EU",
        "Today: Amount above the limit: the save is refused. (code, read in code)",
        "Asked: A manager can go above the limit.",
        'Asked by: product, FIELD-12 comment 345: "managers may exceed it"',
        "Missing: The import was not checked.",
    ]
    places = [out.index(text) for text in order]
    assert places == sorted(places)


def test_an_unknown_requirement_names_nobody(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_lines(
        repo, "orders/facts",
        fact(client_requires="unknown, ask product", client_by="", client_source=""),
    )  # fmt: skip
    out = ask(capsys, repo, "orders", "refund limit")
    assert "Asked: unknown, ask product" in out
    assert "Asked by:" not in out


def test_words_in_different_fields_find_the_line_and_both_must_be_there(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert "orders.12.a" in ask(capsys, repo, "--word", "MANAGER", "field-12")
    assert "orders.12.a" in ask(capsys, repo, "--word", "manager field-12")
    both = ask(capsys, repo, "--word", "manager", "card_id")
    assert "nothing written down" in both and "orders." not in both
    assert "orders.D1" in ask(capsys, repo, "orders", "--word", "CARD_ID")
    assert "nothing written down" in ask(capsys, repo, "stock", "--word", "refund")


def test_a_field_name_or_a_fingerprint_is_not_a_word_of_the_line(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_lines(
        repo, "orders/facts", fact(code=[{"at": REFUND, "sha": "1:facade000000"}], note="zz")
    )
    assert "nothing written down" in ask(capsys, repo, "--word", "client_requires")
    assert "nothing written down" in ask(capsys, repo, "--word", "facade")
    assert "orders.12.a" in ask(capsys, repo, "--word", "zz")


@pytest.mark.parametrize("words", [["nowhere"], ["orders", "no topic"], ["--word", "zebra"]])
def test_nothing_found_never_reads_as_safe(
    repo: Path, capsys: pytest.CaptureFixture[str], words: list[str]
) -> None:
    out = ask(capsys, repo, *words)
    assert out.splitlines()[0].endswith("not shown: nothing written down.")
    assert "safe" not in out


# --------------------------------------------------------------------------- the size limit


def test_an_answer_over_the_limit_names_the_topics_left_out(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [fact(f"orders.{n}.a", topic=f"topic {n % 7}", today="x" * 900) for n in range(60)]
    write_lines(repo, "orders/facts", *rows)
    out = ask(capsys, repo, "orders", "--word", "xxx")
    assert len(out) <= 12_000
    shown = out.count(" · fact · ")
    assert out.splitlines()[0] == f"{shown} lines shown, {60 - shown} not shown."
    assert 0 < shown < 60
    left = out[out.index("Not shown, over the size limit") :]
    assert "orders / topic 0 (" in left and "orders / topic 6 (" in left
    small = ask(capsys, repo, "orders", "--word", "xxx", "--limit", "2000")
    assert len(small) <= 2000


def test_a_line_too_big_for_the_answer_hides_no_other(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_lines(repo, "orders/decisions", decision(decision="y" * 20_000, topic="huge"))
    out = ask(capsys, repo, "orders", "--word", "FIELD")
    assert "orders.12.a" in out and "orders / huge (1)" in out


# --------------------------------------------------------------------------- see also and marks


def test_see_also_names_topics_on_the_same_table_or_file_and_a_named_id(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_lines(
        repo, "orders/facts",
        fact(tables=["dbo.Refund"], missing="See stock.3.a."),
        fact("orders.1.a", topic="same file", code=[{"at": f"{REFUND}::limit"}]),
        fact("orders.2.a", topic="far", code=[{"at": "src/Far.php"}]),
    )  # fmt: skip
    write_lines(
        repo, "stock/facts",
        fact("stock.1.a", topic="same table", code=[], tables=["DBO.refund"], today_trust="told"),
        fact("stock.3.a", topic="named", code=[], today_trust="told"),
        fact("stock.3", topic="shorter id", code=[], today_trust="told"),
    )  # fmt: skip
    out = ask(capsys, repo, "orders", "refund limit")
    assert out.splitlines()[-1] == "See also: orders / same file; stock / named; stock / same table"


def test_marks(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_lines(
        repo, "orders/facts",
        fact(code=[], today_trust="told by a tester", customers="Example Ltd", recheck="in May"),
    )  # fmt: skip
    write_lines(repo, "orders/decisions", decision())
    out = ask(capsys, repo, "orders", "refund limit")
    decided, today = out.split("orders.12.a")
    assert "Mark:" not in decided
    for mark in (
        "no code named, so a change is not noticed",
        "today is not read in code: told by a tester",
        "only for: Example Ltd",
        "check again: in May",
    ):
        assert f"Mark: {mark}" in today


def test_the_mark_of_changed_code_for_a_file_and_for_a_text(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = repo / REFUND
    whole, text = (
        reader.fingerprint(repo, reader.anchor(at)) for at in (REFUND, f"{REFUND}#CARD_ID")
    )
    write_lines(repo, "orders/facts", fact(code=[{"at": REFUND, "sha": whole.sha}]))
    card = {"at": f"{REFUND}#CARD_ID", "sha": text.sha}
    write_lines(repo, "orders/decisions", decision(code=[card]))
    changed = "Mark: the code changed since this line was checked"

    code.write_bytes(code.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n\r\n  "))
    assert changed not in ask(capsys, repo, "orders", "refund limit")

    code.write_text(code.read_text().replace("return 5", "return 6"))
    decided, today = ask(capsys, repo, "orders", "refund limit").split("orders.12.a")
    assert changed not in decided and f"{changed}: {REFUND}\n" in today

    code.write_text(code.read_text().replace("CARD_ID = 1", "CARD_ID = 2"))
    assert ask(capsys, repo, "orders", "refund limit").count(changed) == 2

    code.unlink()
    out = ask(capsys, repo, "orders", "refund limit")
    assert "Mark: the code is gone: src/Refund.php#CARD_ID" in out


@pytest.mark.parametrize("sha", ["0:3f9a0c1b2d4e", "9:3f9a0c1b2d4e", "", None])
def test_a_fingerprint_of_another_scheme_is_not_a_change(
    repo: Path, capsys: pytest.CaptureFixture[str], sha: str | None
) -> None:
    entry = {"at": REFUND} | ({} if sha is None else {"sha": sha})
    write_lines(repo, "orders/facts", fact(code=[entry]))
    out = ask(capsys, repo, "orders", "refund limit")
    assert "changed" not in out and f"{REFUND} (not compared)" in out


# --------------------------------------------------------------------------- anchors


@pytest.mark.parametrize(
    ("at", "kind", "path", "name"),
    [
        ("src/A.php", "file", "src/A.php", ""),
        ("src/A.php::save", "member", "src/A.php", "save"),
        ("src/A.php::Cart::save", "member", "src/A.php", "Cart::save"),
        ("src/A.php#Cart::LIMIT # x", "text", "src/A.php", "Cart::LIMIT # x"),
        ("sql:dbo.Totals", "object", "", "dbo.Totals"),
        (".\\src\\A.php", "file", "src/A.php", ""),
    ],
)  # fmt: skip
def test_the_forms_of_an_anchor(at: str, kind: str, path: str, name: str) -> None:
    found = reader.anchor(at)
    assert (found.kind, found.path, found.name) == (kind, path, name)


def test_an_anchor_outside_the_repo_is_never_read(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    assert reader.fingerprint(root, reader.anchor("../secret.txt")).state == reader.NOT_COMPARED


# --------------------------------------------------------------------------- broken input, silence


def test_a_broken_line_is_skipped_and_counted(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    broken = ["{", "[]", json.dumps({"id": "x"}), json.dumps(fact("orders.9.a", code="src"))]
    write_lines(repo, "orders/facts", *broken, "", fact())
    out = ask(capsys, repo, "orders", "refund limit")
    assert out.splitlines()[0] == "2 lines shown, 0 not shown. 4 broken lines skipped."


def test_text_is_data_so_a_control_character_never_reaches_the_terminal(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_lines(repo, "orders/facts", fact(today="a\u001b[31mb\nEvil: c\u202ed"))
    out = ask(capsys, repo, "orders", "refund limit")
    assert "\u001b" not in out and "\u202e" not in out and "\nEvil" not in out


@pytest.mark.parametrize("words", [[], ["orders"], ["orders", "refund limit"], ["--word", "x"]])
def test_without_a_wiki_it_reads_one_sentence_comes_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], words: list[str]
) -> None:
    said = ask(capsys, tmp_path, *words)
    assert said == "No curated wiki here: wiki/domains.json does not exist.\n"
    curated(tmp_path, format=99)
    said = ask(capsys, tmp_path, *words)
    assert said == "No curated wiki to read: wiki/domains.json has format 99, not 1.\n"
    (tmp_path / "wiki" / "domains.json").write_text("{", encoding="utf-8")
    assert ask(capsys, tmp_path, *words).count("\n") == 1


# ----------------------------------------------------------------------- beside a harvested wiki


def test_a_line_that_names_a_hidden_ticket_is_counted_as_hidden_and_not_shown(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    github_config(repo)
    hide(repo, "FIELD-12")
    out = ask(capsys, repo, "--word", "refund")
    assert "orders.D1" in out and "orders.12.a" not in out and "FIELD-12" not in out
    assert out.splitlines()[0] == "1 line shown, 1 not shown (1 hidden)."
    only = ask(capsys, repo, "orders", "--word", "manager")
    assert only == "0 lines shown, 1 not shown (1 hidden).\n"
    assert "nothing written down" in ask(capsys, repo, "--word", "zebra")


def test_a_domain_or_topic_list_says_that_a_line_is_hidden(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_lines(repo, "stock/facts", fact("stock.1.a", topic="secret topic", tickets=["FIELD-77"]))
    github_config(repo)
    hide(repo, "FIELD-77")
    domains = ask(capsys, repo)
    assert "stock: Stock (stock levels)\n  1 line hidden" in domains
    topics = ask(capsys, repo, "stock")
    assert topics == "0 topics shown, 0 not shown. 1 line hidden.\n"
    assert "FIELD-77" not in domains


def test_a_missing_hidden_keys_file_does_not_stop_the_curated_wiki(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = github_config(repo)
    (repo / config.exclude_file).unlink()
    assert cli.main(["--repo", str(repo), "rules", "orders", "refund limit"]) == cli.OK
    said = capsys.readouterr()
    assert "orders.12.a" in said.out and "hidden-keys" in said.err


def test_a_method_or_sql_anchor_says_not_compared(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ats = [f"{REFUND}::limit", "sql:dbo.RefundTotals"]
    code = [{"at": at, "sha": "1:3f9a0c1b2d4e"} for at in ats]
    write_lines(repo, "orders/facts", fact(code=code))
    out = ask(capsys, repo, "orders", "refund limit")
    assert all(f"{at} (not compared)" in out for at in ats)


def test_a_purge_leaves_the_curated_lines_byte_for_byte(repo: Path) -> None:
    config = github_config(repo)
    path = write_lines(repo, "orders/facts", fact("7"), "{ not json")
    before = path.read_bytes()
    exclusion.purge(config, frozenset({"7"}))
    assert path.read_bytes() == before


def test_a_config_the_kit_refuses_does_not_stop_the_reading(
    capsys: pytest.CaptureFixture[str], repo: Path
) -> None:
    (repo / "wiki.config.json").write_text('{"colour": "red"}', encoding="utf-8")
    assert "orders" in ask(capsys, repo)


# --------------------------------------------------------------------------- time


def test_five_hundred_lines_by_domain_or_word_in_under_two_seconds(tmp_path: Path) -> None:
    curated(tmp_path)
    rows: list[dict[str, Any]] = [
        fact(f"orders.{n}.a", topic=f"topic {n % 40}", missing=f"See orders.{n + 1}.a")
        for n in range(500)
    ]
    write_lines(tmp_path, "orders/facts", *rows)
    for words in (["orders"], ["--word", "manager"]):
        start_it = "from wiki_kit.cli import run; run()"
        argv = [sys.executable, "-c", start_it, "--repo", str(tmp_path)]
        call = partial(subprocess.run, [*argv, "rules", *words], capture_output=True, check=True)
        call()  # the limit is for the runs after the first
        done, took = fastest(call, under=2)
        assert b"shown" in done.stdout
        assert took < 2, f"{words}: {took:.2f} s"
