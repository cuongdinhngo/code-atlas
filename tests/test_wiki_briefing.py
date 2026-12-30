"""The briefing's index and page (529), over a made-up library shop.

The code graph is answered by a stand-in here; the build's own test asks the real one.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from tests.wiki_briefing_repo import (
    BRIEFING,
    CARD,
    CONFIG,
    DESK,
    FILES,
    OVERDUE,
    change,
    configured,
    data,
    library,
    opened,
    row,
    run_git,
    save,
    write_data,
)
from wiki_kit import graph
from wiki_kit.briefing import code_words
from wiki_kit.briefing import index as index_file
from wiki_kit.briefing.index import CHANGES, REQUESTS, ROWS, SQL
from wiki_kit.briefing.page import Ask, Page, _Composer, compose, fit, fitted
from wiki_kit.briefing.repo import BriefingError, blobs, files_at
from wiki_kit.briefing.settings import Settings, settings
from wiki_kit.briefing.words import Words, cut, fuse
from wiki_kit.config import ConfigError, load_config

TITLE = "Renewal of a reserved book is refused"
KNOWN = {
    "renewLoan": (DESK, "Method", r"\Loans\LoanDesk::renewLoan"),
    "closeDesk": (DESK, "Method", r"\Loans\LoanDesk::closeDesk"),
    "printCard": (CARD, "Method", r"\Members\MemberCard::printCard"),
}


def table(name: str, writers: int = 1) -> dict[str, Any]:
    return {"qname": name, "kind": "Table", "writer_count": writers}


USES: dict[str, dict[str, Any]] = {"dbo.loan": table("dbo.Loan")}


@pytest.fixture(autouse=True)
def asked(monkeypatch: pytest.MonkeyPatch) -> list[Sequence[graph.Request]]:
    """The batches sent to the graph, each answered from ``KNOWN``."""
    batches: list[Sequence[graph.Request]] = []

    def answer(root: Path, requests: Sequence[graph.Request]) -> list[dict[str, Any]]:
        batches.append(requests)
        out = []
        for _, args in requests:
            found = KNOWN.get(args["query"])
            rows = [dict(zip(("file", "kind", "qname"), found, strict=True))] if found else []
            out.append({"results": rows, "reason": "ok" if rows else "no_matches"})
        return out

    monkeypatch.setattr(graph, "ask", answer)
    monkeypatch.setattr(graph, "linked_files", lambda root, paths: {})
    none = {"qname": None, "kind": None}
    monkeypatch.setattr(
        graph, "table_uses", lambda root, names: {n: USES.get(n.lower(), none) for n in names}
    )
    return batches


def _page(made: Settings, ask: Ask | str) -> Page:
    index = opened(made)
    try:
        return compose(made, index, Ask(ask) if isinstance(ask, str) else ask)
    finally:
        index.close()


def _text(page: Page) -> str:
    return "\n".join(map(str, page.lines))


# ---- the page


def test_a_title_finds_its_tickets_files_methods_tables_and_sql(tmp_path: Path) -> None:
    page = _page(library(tmp_path), TITLE)
    assert set(page.tickets[:2]) == {"FIELD-11", "FIELD-12"}
    assert page.files[0] == DESK
    assert page.symbols[0] == r"\Loans\LoanDesk::renewLoan"
    assert page.tables == ["dbo.Loan"]
    assert page.sql == ["dbo.OverdueLoans"]
    text = _text(page)
    assert "MEANT TO BE SO, NOT A BUG: FIELD-12" in text
    assert f"- dbo.OverdueLoans: {OVERDUE} (FIELD-12)" in text
    assert "- Tests: tests/LoanDeskTest.php" in text
    assert "Broken before: LoanDesk.php by PR #11, repaired in PR #12" in text


def test_a_method_that_is_gone_is_left_out_and_the_next_batch_is_asked(
    tmp_path: Path, asked: list[Sequence[graph.Request]]
) -> None:
    given = data()
    gone = [[DESK, f"gone{n}"] for n in range(9)]
    given[CHANGES][0]["methods"] = gone
    given[CHANGES][0]["title"] = TITLE
    given[CHANGES][1]["title"] = "desk"
    page = _page(library(tmp_path, given, limits={"methods": 1}), TITLE)
    assert page.symbols == [r"\Loans\LoanDesk::renewLoan"]
    assert len(asked) == 3, "four names a batch: gone, gone, then the one that exists"


def test_a_line_says_who_confirmed_it_only_when_that_is_on_record(tmp_path: Path) -> None:
    text = _text(_page(library(tmp_path, data()), TITLE))
    told = [line for line in text.split("\n") if "confirmed by: " in line]
    fact, others = told[0], told[1:]
    assert "no second renewal" in fact and "confirmed by: the client" in fact
    assert others and all("confirmed by: not known" in line for line in others), others


def test_nothing_on_record_is_said_and_is_no_proof(tmp_path: Path) -> None:
    text = _text(_page(library(tmp_path), "Zeppelin mooring mast"))
    assert "- Nothing." in text
    assert "- No file on record or by Grep." in text
    assert "5. NOT FOUND: Zeppelin, mooring, mast. No rule or past break was found" in text
    assert "not proof" in text


def test_a_named_method_brings_what_is_on_record_for_its_file(tmp_path: Path) -> None:
    """Its changes, its own comments, and the tests and records that name it."""
    given = data()
    given[ROWS].append(
        given[ROWS][0] | {"text": "count the loans a member has", "ticket": "FIELD-13",
                          "keys": ["FIELD-13"]}
    )  # fmt: skip
    page = _page(library(tmp_path, given), Ask("Desk", targets=("LoanDesk::closeDesk",)))
    assert page.files[0] == DESK
    assert page.symbols[0] == r"\Loans\LoanDesk::closeDesk"
    text = _text(page)
    assert "changed the same file LoanDesk.php: " in text
    assert all(key in text for key in ("FIELD-11", "FIELD-12", "FIELD-13")), (
        "FIELD-13: a test's name"
    )


def _same_code(root: Path) -> Settings:
    """Ten more tickets on the loan desk: one old one on its method, nine on the file only."""
    given = data()
    old = change("m", "FIELD-30", [DESK], methods=[[DESK, "closeDesk"]], at="2026-01-02T08:00:00Z")
    given[CHANGES].append(old)
    given[ROWS].append(row("change", "close the desk at noon", "FIELD-30", date="2026-01-02"))
    for n in range(40, 49):
        at = f"2026-05-{n - 30}T08:00:00Z"
        given[CHANGES].append(change(f"f{n}", f"FIELD-{n}", [DESK], at=at))
        given[ROWS].append(row("change", f"desk lamp number {n} " + "bright " * 40, f"FIELD-{n}"))
    return library(root, given)


def _tickets(page: Page) -> list[str]:
    return [line.ticket for line in page.lines if line.ticket]


def test_a_named_method_needs_no_title_and_puts_its_own_tickets_first(tmp_path: Path) -> None:
    page = _page(_same_code(tmp_path), Ask("", targets=(f"{DESK}::closeDesk",)))
    assert _tickets(page)[:3] == ["FIELD-30", "FIELD-48", "FIELD-47"], "then the file, newest first"
    text = _text(page)
    assert "- changed the same method closeDesk: FIELD-30 close the desk at noon" in text
    assert "- changed the same file LoanDesk.php: FIELD-48 desk lamp" in text
    assert "5. NOT FOUND: no title was given." in text


def test_a_ticket_on_the_same_method_outlives_every_weaker_line(tmp_path: Path) -> None:
    page = _page(_same_code(tmp_path), Ask(TITLE, targets=(f"{DESK}::closeDesk",)))
    lines = fitted(page, 1000)
    assert [line.ticket for line in lines if line.ticket] == ["FIELD-30"]
    assert not {"also", "tests", "break"} & {line.kind for line in lines}


def test_a_change_with_nothing_told_is_still_named_and_kept_apart(tmp_path: Path) -> None:
    """Two commits with no ticket and no request are each named, on one line for both (538)."""
    given = data()
    for name in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        same = change(name, "FIELD-99", [CARD], methods=[[CARD, "printCard"]])
        given[CHANGES].append(same | {"keys": [], "request": 0})
    page = _page(library(tmp_path, given), Ask("", targets=(f"{CARD}::printCard",)))
    text = _text(page)
    line = next(line for line in page.lines if "no description on record" in line.text)
    assert "commit aaaaaaaaaa, commit bbbbbbbbbb (changed the same method printCard)" in line.text
    assert text.count("no description on record") == 1 and "PR #0" not in text
    assert line.kind == "also", "a full page loses it before any ticket that says something"
    assert _tickets(page) == ["FIELD-20"], "a line without a description tells of no ticket"


def test_a_title_shows_only_tickets_that_changed_a_file_below(tmp_path: Path) -> None:
    """FIELD-50 shares every word and no file; FIELD-11 says which file it changed."""
    given = data()
    given[CHANGES].append(change("w", "FIELD-50", ["app/Loans/Gone.md"], title=TITLE))
    given[ROWS].append(row("change", f"{TITLE} at the harbour", "FIELD-50"))
    page = _page(library(tmp_path, given), TITLE)
    assert "FIELD-50" not in _tickets(page)
    assert "- changed LoanDesk.php: FIELD-11 " in _text(page)


def test_the_best_files_of_each_search_stay(tmp_path: Path) -> None:
    """Six files rank fairly in both searches; the best of each ranks nowhere in the other."""
    given = data()
    both = {f"app/Both{n}.php": "<?php // renewal reserved\n" for n in range(6)}
    grep = {"app/Renewal/Reserved.php": "<?php // renewal reserved book refused\n"}
    for n, path in enumerate(both):
        given[CHANGES].append(change(f"b{n}", f"FIELD-6{n}", [path], title="renewal reserved"))
    given[CHANGES].append(change("p", "FIELD-70", ["app/Quiet.php"], title=TITLE))
    save(tmp_path, {**both, **grep, "app/Quiet.php": "<?php\n"}, "more")
    page = _page(library(tmp_path, given), TITLE)
    assert {"app/Quiet.php", "app/Renewal/Reserved.php"} <= set(page.files)
    assert len(page.files) == 6


def test_a_file_linked_to_a_named_one_is_shown_beside_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Of two files that a search knows and the page has no room for, the linked one is shown."""
    given = data()
    for name in ("Fee", "Shelf"):
        given[CHANGES].append(
            change(name, f"FIELD-7{len(name)}", [f"app/{name}.php"], title="reserved")
        )
    linked = {DESK: ["app/Fee.php", "app/Never.php"]}
    monkeypatch.setattr(graph, "linked_files", lambda root, paths: linked)
    save(tmp_path, {"app/Fee.php": "<?php\n", "app/Shelf.php": "<?php\n"}, "more")
    made = library(tmp_path, given, limits={"common_table_share": 1, "files": 1})
    page = _page(made, Ask("", targets=(DESK,)))
    assert "linked to" not in _text(page), "without a title no search ran"
    page = _page(made, TITLE)
    assert page.files == [DESK, "app/Fee.php"]
    assert "- app/Fee.php (linked to LoanDesk.php in the code)" in _text(page)
    assert "app/Fee.php" not in "\n".join(map(str, fitted(page, 500))), "a guess is cut early"
    none = replace(made, limits=replace(made.limits, files_beside=0))
    assert _page(none, TITLE).files == [DESK]


def test_an_sql_object_needs_the_title_or_a_file_to_point_to_it(tmp_path: Path) -> None:
    given = data()
    lone = "db/procs/ReservedRenewal.sql"
    given[SQL]["objects"]["reservedrenewal"] = ["ReservedRenewal", lone]
    text = "CREATE PROCEDURE dbo.ReservedRenewal AS SELECT 'renewal of a reserved book refused'\n"
    save(tmp_path, {lone: text}, "sql")
    made = library(tmp_path, given)
    assert _page(made, TITLE).sql == ["dbo.OverdueLoans"], "FIELD-12 changed it with the desk"
    named = _page(made, "ReservedRenewal refuses a book")
    assert named.sql[0] == "dbo.ReservedRenewal"
    save(tmp_path, {DESK: FILES[DESK] + "// EXEC dbo.ReservedRenewal\n"}, "call it")
    assert "dbo.ReservedRenewal" in _page(made, TITLE).sql, "the file names it"


def test_every_sql_object_the_title_names_is_shown_in_its_order(tmp_path: Path) -> None:
    """The limit is for suggestions: three named views and a limit of one (538)."""
    given = data()
    names = ("ShelfView", "LoanView", "CardView")
    files = {f"db/procs/{name}.sql": f"CREATE VIEW dbo.{name} AS SELECT 1\n" for name in names}
    for path, name in zip(files, names, strict=True):
        given[SQL]["objects"][name.lower()] = [name, path]
    save(tmp_path, files, "views")
    made = library(tmp_path, given, limits={"common_table_share": 1, "sql_objects": 1})
    named = [f"dbo.{name}" for name in names]
    page = _page(made, f"{TITLE} in {' and '.join(names)}")
    assert page.sql == [*named, "dbo.OverdueLoans"]
    assert _page(made, TITLE).sql == ["dbo.OverdueLoans"]


def test_words_only_break_a_tie_of_one_day(tmp_path: Path) -> None:
    given = data()
    for name, key, title in (("d1", "FIELD-31", "lamp"), ("d2", "FIELD-32", "renewal of a book")):
        same = change(name, key, [CARD], methods=[[CARD, "printCard"]], title=title)
        given[CHANGES].append(same)
        given[ROWS].append(row("change", title, key))
    made = library(tmp_path, given)
    on = (f"{CARD}::printCard",)
    assert _tickets(_page(made, Ask(TITLE, targets=on)))[0] == "FIELD-32"
    given[CHANGES][-2]["at"] = "2026-03-02T00:00:00Z"
    write_data(made.data, given)
    assert _tickets(_page(made, Ask(TITLE, targets=on)))[0] == "FIELD-31", "the newer one"


def test_a_table_or_an_sql_object_is_enough(tmp_path: Path) -> None:
    made = library(tmp_path)
    for target in ("dbo.OverdueLoans", "overdueloans", OVERDUE):
        text = _text(_page(made, Ask("", targets=(target,))))
        assert "NOT A BUG, changed the same SQL object OverdueLoans: FIELD-12" in text
    for target in ("dbo.Loan", "loan"):
        text = _text(_page(made, Ask("", targets=(target,))))
        assert "used the same table loan: FIELD-11" in text


def test_nothing_on_record_is_the_first_line(tmp_path: Path) -> None:
    made = library(tmp_path)
    for ask in (Ask("Zeppelin mooring mast"), Ask("", targets=("app/Loans/Gone.php",))):
        first = str(_page(made, ask).lines[0])
        assert first.startswith("Nothing is on record for this.") and "read the code" in first
        assert "Not covered: customer data and other systems." in first
    text = _text(_page(made, Ask("", targets=("Zeppelin",))))
    assert "- Zeppelin: no such file, method, table or SQL object on record." in text
    first = str(_page(made, TITLE).lines[0])
    assert first.startswith("Starting points") and first.endswith("and other systems.")


def test_a_ticket_with_many_tests_counts_once_for_them(tmp_path: Path) -> None:
    """Three tests of one ticket are one sign, so they never outrank a ticket's own change."""
    made = library(tmp_path)
    more = {f"tests/FIELD13_{name}Test.php": "<?php /* LoanDesk */\n" for name in ("A", "B", "C")}
    save(tmp_path, more, "test: FIELD-13")
    index = opened(made)
    try:
        composer = _Composer(made, index, Ask("Desk"), {})
        assert composer._links(DESK)["FIELD-13"] == 1
    finally:
        index.close()


def test_a_skipped_ticket_leaves_the_known_lines(tmp_path: Path) -> None:
    page = _page(library(tmp_path), Ask(TITLE, skip=("FIELD-12",)))
    assert "FIELD-12" not in page.tickets
    assert "MEANT TO BE SO" not in _text(page)


def test_a_region_keeps_its_own_rows_and_the_ones_that_name_none(tmp_path: Path) -> None:
    given = data()
    given[ROWS][2]["region"] = "North"
    made = library(tmp_path, given, regions=[{"name": "North", "pattern": "north"}])
    assert "MEANT TO BE SO" in _text(_page(made, Ask(TITLE, region="North")))
    assert "MEANT TO BE SO" not in _text(_page(made, Ask(TITLE, region="South")))


def test_a_page_of_the_past_reads_the_code_of_that_commit(tmp_path: Path) -> None:
    made = library(tmp_path)
    before = run_git(tmp_path, "rev-parse", "HEAD")
    save(tmp_path, {"app/Loans/Zeppelin.php": "<?php // zeppelin\n"}, "later")
    code_words.build(tmp_path, made.data, made.searched_dirs, ["HEAD", before])
    assert _page(made, Ask("zeppelin")).files == ["app/Loans/Zeppelin.php"]
    assert _page(made, Ask("zeppelin", commit=before)).files == []


def test_the_rules_file_speaks_for_the_files_found(tmp_path: Path) -> None:
    rule = '{"id": "R1", "title": "A desk never renews twice", "targets": ["Loans\\\\LoanDesk"]}\n'
    made = library(tmp_path, rules={"file": "rules.jsonl", "command": "show-rules {files}"})
    (tmp_path / "rules.jsonl").write_text(
        rule.replace("Loans\\\\LoanDesk", "app/Loans/LoanDesk"), encoding="utf-8"
    )
    text = _text(_page(made, TITLE))
    assert "- R1: A desk never renews twice" in text
    assert f"- Both sides of this rule: show-rules {DESK}" in text
    (tmp_path / "rules.jsonl").unlink()
    with pytest.raises(BriefingError, match=r"rules\.jsonl cannot be read"):
        _page(made, TITLE)


def test_a_change_that_can_refuse_someone_gets_the_repos_question(tmp_path: Path) -> None:
    made = library(
        tmp_path, question="Who may not {rule} In: {files}", patterns={"refuses": "refuse"}
    )
    assert f"4. WHO COULD LOSE ACCESS\nWho may not <the rule you plan>. In: {DESK}" in _text(
        _page(made, TITLE)
    )
    assert "WHO COULD LOSE" not in _text(_page(made, "member card"))
    asked = Ask("refuse when the book is reserved", refuses=True)
    assert "Who may not the book is reserved." in _text(_page(made, asked))


def test_the_same_question_gives_the_same_page(tmp_path: Path) -> None:
    made = library(tmp_path)
    assert _text(_page(made, TITLE)) == _text(_page(made, TITLE))


def test_a_long_page_is_cut_to_its_size_and_keeps_where_to_look(tmp_path: Path) -> None:
    given = data()
    for one in given[ROWS]:
        one["text"] = f"{one['text']} {'renewal reserved book desk ' * 20}"
    page = _page(library(tmp_path, given), TITLE)
    full, short = _text(page), fit(page, 1500)
    assert len(full) > 1500
    assert len(short) < len(full)
    assert f"- {DESK}" in short and "3. WHERE TO LOOK NEXT" in short


# ---- the index


@pytest.mark.parametrize("name", [ROWS, CHANGES, REQUESTS, SQL, code_words.FILE])
@pytest.mark.parametrize("state", ["missing", "empty"])
def test_a_missing_or_empty_input_stops_the_page(tmp_path: Path, name: str, state: str) -> None:
    made = library(tmp_path)
    if state == "missing":
        (made.data / name).unlink()
    else:
        (made.data / name).write_bytes(b"")
    with pytest.raises(BriefingError, match=name.replace(".", r"\.")):
        _page(made, TITLE)


def test_new_data_makes_a_new_index_and_drops_the_old_one(tmp_path: Path) -> None:
    made = library(tmp_path)
    assert "Zeppelin" in _text(_page(made, "Zeppelin")).split("NOT FOUND")[1]
    old = {path.name for path in made.data.glob("index-*.db")}
    given = data()
    given[ROWS].append(given[ROWS][0] | {"text": "moor the zeppelin at the desk"})
    write_data(made.data, given)
    assert "Zeppelin" not in _text(_page(made, "Zeppelin")).split("NOT FOUND")[1]
    now = {path.name for path in made.data.glob("index-*.db")}
    assert len(old) == len(now) == 1 and old != now


def test_a_change_of_very_many_files_says_nothing_about_each(tmp_path: Path) -> None:
    given = data()
    files = [f"app/Bulk/File{n}.php" for n in range(5)]
    given[CHANGES].append(change("c9", "FIELD-30", files, title="zeppelin everywhere"))
    given[ROWS].append(given[ROWS][0] | {"text": "a zeppelin", "ticket": "", "keys": []})
    assert files[0] in _page(library(tmp_path, given), "zeppelin").files
    made = configured(tmp_path, limits={"files_per_change": 4})
    assert _page(made, "zeppelin").files == []


# ---- the words of the code


def test_a_word_is_in_the_files_git_grep_names(tmp_path: Path) -> None:
    made = library(tmp_path)
    words = ["loan", "renewal", "dbo", "nowhere", "function"]
    found = code_words.find(tmp_path, made.data, made.searched_dirs, words)
    for word in words:
        done = subprocess.run(
            ["git", "grep", "-ilF", "-e", word, "--", *made.searched_dirs],
            cwd=tmp_path, capture_output=True, text=True, check=False,
        )  # fmt: skip
        assert found[word] == done.stdout.split(), word


def test_a_file_changed_or_added_since_the_build_is_read(tmp_path: Path) -> None:
    made = library(tmp_path)
    save(tmp_path, {"app/New.php": "<?php // zeppelin\n"}, "added after the build")
    (tmp_path / CARD).write_text("<?php // zeppelin\n", encoding="utf-8")
    (tmp_path / DESK).unlink()
    found = code_words.find(tmp_path, made.data, made.searched_dirs, ["zeppelin", "renewal"])
    assert found == {"zeppelin": [CARD, "app/New.php"], "renewal": []}


def test_no_file_to_search_is_an_error(tmp_path: Path) -> None:
    made = library(tmp_path)
    with pytest.raises(BriefingError, match="no file under nowhere"):
        code_words.build(tmp_path, made.data, ["nowhere"], ["HEAD"])


def test_a_git_failure_is_an_error(tmp_path: Path) -> None:
    made = library(tmp_path)
    with pytest.raises(BriefingError, match="git could not list the files of app, db/procs at"):
        _page(made, Ask(TITLE, commit="0" * 40))
    with pytest.raises(BriefingError, match="at --no-such-flag"):
        files_at(tmp_path, ["app"], "--no-such-flag")
    with pytest.raises(BriefingError, match="git could not read 1 files"):
        blobs(tmp_path, ["0" * 40])


def test_a_file_is_read_byte_for_byte_and_a_submodule_is_not_a_file(tmp_path: Path) -> None:
    head = save(tmp_path, {"app/a.php": "x\n"}, "one")
    (tmp_path / "app/b.php").write_bytes(b"one\r\ntwo\r\xff\x00")
    run_git(tmp_path, "add", "app/b.php")
    run_git(tmp_path, "update-index", "--add", "--cacheinfo", f"160000,{head},app/linked")
    files = files_at(tmp_path, ["app"])
    assert sorted(files) == ["app/a.php", "app/b.php"]
    assert [*blobs(tmp_path, [*files.values()]).values()] == [b"x\n", b"one\r\ntwo\r\xff\x00"]


# ---- words and settings


def test_one_word_in_its_forms_is_one_word_only_with_wide_stems() -> None:
    forms = "submit submitted submitting submission"
    assert len(Words().of(forms)) == 1
    assert len(Words(wide_stems=False).of(forms)) > 1
    assert Words().listed("theLoanDesk of a member") == ["loan", "desk", "member"]


def test_two_rankings_become_one_by_place() -> None:
    assert fuse(["a", "b", "c"], ["c", "a"]) == ["a", "c", "b"]
    assert cut("one two three", 9) == "one two …"


def test_absent_settings_take_the_schema_default(tmp_path: Path) -> None:
    save(tmp_path, {"a": "b\n"}, "one")
    made = configured(tmp_path, sql={}, limits={})
    assert made.limits.page_characters == 2900 and made.limits.files == 6
    assert made.data == tmp_path / "wiki" / "briefing"
    assert not made.patterns.refuses.search("refuse"), "an absent pattern matches nothing"
    assert made.sql.qname("Loan") == "Loan"


@pytest.mark.parametrize(
    "briefing, version, expect",
    [
        ({"code_dirs": ["../x"]}, 3, "repo-relative"),
        ({"patterns": {"refuses": "(["}}, 3, "not a regular expression"),
        ({"patterns": {"fact_row": "x"}}, 3, "fact"),
        ({"since": "2026-01-01"}, 3, "$.briefing.since"),
        ({}, 2, "schema_version"),
    ],
)
def test_a_bad_section_is_named(
    tmp_path: Path, briefing: dict[str, Any], version: int, expect: str
) -> None:
    save(tmp_path, {"a": "b\n"}, "one")
    with pytest.raises(ConfigError) as raised:
        _with(tmp_path, CONFIG | {"schema_version": version, "briefing": BRIEFING | briefing})
    assert any(expect in problem for problem in raised.value.problems), raised.value.problems


def test_a_config_without_the_section_is_refused_by_the_briefing_only(tmp_path: Path) -> None:
    save(tmp_path, {"a": "b\n"}, "one")
    plain = {key: value for key, value in CONFIG.items() if key != "briefing"}
    with pytest.raises(BriefingError, match="no 'briefing' section"):
        _with(tmp_path, plain)


def _with(root: Path, config: dict[str, Any]) -> Settings:
    (root / "wiki.config.json").write_text(json.dumps(config), encoding="utf-8")
    return settings(load_config(root))


def _refused(path: Path, content: bytes, *, root: Path) -> None:
    raise PermissionError(13, "Access is denied", str(path))


def test_two_first_pages_at_once_share_one_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Windows refuses to replace a file another process has open, so that one is used (538)."""

    def other_page_was_first(path: Path, content: bytes, *, root: Path) -> None:
        path.write_bytes(content)
        _refused(path, content, root=root)

    monkeypatch.setattr(index_file, "safe_write", other_page_was_first)
    assert "FIELD-11" in _text(_page(library(tmp_path), TITLE))


def test_an_index_that_cannot_be_written_stops_the_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(index_file, "safe_write", _refused)
    with pytest.raises(BriefingError, match="cannot be written"):
        _page(library(tmp_path), TITLE)


def test_the_page_names_every_code_folder(tmp_path: Path) -> None:
    made = replace(library(tmp_path), code_dirs=("app", "lib"))
    assert "then Grep the name in app/, lib/" in _text(_page(made, TITLE))


# ---- the tables of the page (537)


@pytest.fixture
def shop(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Past changes that point to Shipments and Titles, and a trigger that writes two others."""
    names = ("Orders", "OrderLines", "Shipments", "Titles", "Stock_Moves", "Refunds")
    more = {f"dbo.{name}".lower(): table(f"dbo.{name}") for name in names}
    more["dbo.openorders"] = table("dbo.OpenOrders", 0) | {"kind": "View"}
    more["dbo.trg_refund"] = {
        "qname": "dbo.trg_Refund",
        "kind": "Function",
        "writes": ["dbo.OrderLines", "dbo.Orders"],
        "reads": ["dbo.Refunds"],
    }
    for name, answer in more.items():
        monkeypatch.setitem(USES, name, answer)
    given = data()
    given[CHANGES][0]["tables"] = ["shipments", "titles"]
    given[SQL]["objects"] |= {
        "trg_refund": ["trg_Refund", "db/procs/trg_Refund.sql"],
        "openorders": ["OpenOrders", "db/procs/OpenOrders.sql"],
    }
    return given


def test_the_tables_come_from_what_the_person_named(tmp_path: Path, shop: dict[str, Any]) -> None:
    made = library(tmp_path, shop)
    past = ["dbo.Shipments", "dbo.Titles"]

    def tables(title: str, *on: str) -> list[str]:
        return _page(made, Ask(title, targets=on)).tables

    refund = "Wrong total in Orders after a refund of a reserved book renewal"
    trigger = ["dbo.Orders", "dbo.OrderLines", "dbo.Refunds"]
    assert tables(refund, "dbo.trg_Refund") == trigger, "the title's own first, then the writes"
    assert tables("Wrong total", "trg_Refund") == ["dbo.OrderLines", "dbo.Orders", "dbo.Refunds"]
    assert tables(TITLE) == past, "a title that names no table: as before"
    assert tables(f"{TITLE} in Orders") == past, "a plain word alone may mean the thing itself"
    for named in ("Stock_Moves", "stock_moves", "dbo.Stock_Moves", "[dbo].[Stock_Moves]"):
        assert tables(f"{TITLE} in {named}") == ["dbo.Stock_Moves", *past]
    assert tables(f"{TITLE} in dbo.Orders")[0] == "dbo.Orders", "the schema says it is a table"


def test_every_table_and_view_that_is_given_is_shown_in_its_order(
    tmp_path: Path, shop: dict[str, Any]
) -> None:
    on = ("dbo.Titles", "dbo.OpenOrders", "dbo.Refunds", "dbo.Orders")
    page = _page(library(tmp_path, shop), Ask(TITLE, targets=on))
    assert set(page.tables) == set(on) and page.tables[0] == "dbo.Titles"
    assert page.sql[0] == "dbo.OpenOrders", "a view is an SQL object too"


def test_a_common_table_is_left_out_of_the_suggestions_only(
    tmp_path: Path, shop: dict[str, Any]
) -> None:
    shop[CHANGES][0]["tables"] = ["shipments", "stock_moves"]
    made = library(tmp_path, shop, limits={"common_table_share": 0})
    assert _page(made, TITLE).tables == []
    assert _page(made, f"{TITLE} in Stock_Moves").tables == ["dbo.Stock_Moves"]


def test_a_table_of_very_many_writers_says_how_many(
    tmp_path: Path, shop: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(USES, "dbo.titles", table("dbo.Titles", 161))
    text = _text(_page(library(tmp_path, shop), TITLE))
    assert "161 objects write dbo.Titles." in text and "--table-uses=dbo.Titles" in text
    assert "objects write dbo.Shipments" not in text
