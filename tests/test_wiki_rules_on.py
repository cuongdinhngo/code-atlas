"""Curated lines shown by the code they stand on (542): ``rules --on``, ``before-change``,
``brief --on``, and beside the ticket records in the read tools. Every name is synthetic (R2.4).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from code_atlas import curated_code, curated_lines
from code_atlas.config import Config, load_config
from code_atlas.curated import UNCHANGED, anchor
from code_atlas.indexer import full_build
from code_atlas.ref_check import CALLER_ROOTS
from code_atlas.store import GraphStore
from code_atlas.tools import find_references, impact, read_symbol
from code_atlas.tools.nav_result import REASON_REF_MISMATCH
from code_atlas.tools.schema_guard import guard
from tests.curated_repo import DOMAINS, coded, commit, decision, fact, git, write_lines
from tests.php_adapter_cli import CLI as PHP
from tests.php_adapter_cli import needs_php
from tests.sql_adapter_cli import CLI as SQL
from tests.sql_adapter_cli import needs_node
from tests.ts_adapter_cli import CLI as TYPESCRIPT
from tests.wiki_trackers import github_config, hide
from wiki_kit import cli, graph, prints

pytestmark = [needs_php, needs_node]

REFUND = "src/Refund.php"
METHOD = f"{REFUND}::Refund::limit"
Capture = pytest.CaptureFixture[str]


def _at(id: str, *ats: str, **more: Any) -> dict[str, Any]:
    return fact(id, code=[{"at": at} for at in ats], **more)


def _plant(root: Path) -> Path:
    coded(root)
    write_lines(
        root, "orders/facts",
        _at("orders.1", METHOD),
        _at("orders.2", REFUND, topic="whole file"),
        _at("orders.3", "sql:dbo.Totals", topic="totals"),
        _at("orders.4", "docs/refunds.md", topic="paper", tables=["dbo.Refund"]),
        _at("orders.5", f"{REFUND}::limit", topic="every limit"),
    )  # fmt: skip
    write_lines(root, "orders/decisions", decision(code=[{"at": METHOD}]))
    commit(root)
    return root


@pytest.fixture(scope="module")
def master(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The repo with its index, built once; there is no ``wiki.config.json``."""
    root = tmp_path_factory.mktemp("on") / "repo"
    root.mkdir()
    _plant(root)
    config = _config(root)
    with GraphStore(config.db_path) as store:
        full_build(config, store)
    return root


def _env() -> dict[str, str]:
    clis = {"PHP": PHP, "SQL": SQL}
    return {f"CA_{name}_CMD": " ".join([*a.entry_argv, "--server"]) for name, a in clis.items()}


def _config(root: Path) -> Config:
    return load_config(root, _env())


@pytest.fixture
def repo(master: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name, value in _env().items():
        monkeypatch.setenv(name, value)
    return Path(shutil.copytree(master, tmp_path / "repo"))


def run(capsys: Capture, root: Path, *argv: str) -> tuple[int, str, str]:
    capsys.readouterr()
    code = cli.main(["--repo", str(root), *argv])
    said = capsys.readouterr()
    return code, said.out, said.err


def ids(text: str) -> list[str]:
    """The lines ``rules`` printed whole, in order."""
    return [part.split(" · ")[0] for part in text.split("\n") if part.count(" · ") >= 2]


# --------------------------------------------------------------------------- rules --on


@pytest.mark.parametrize(
    ("target", "held"),
    [
        (METHOD, ["orders.D1", "orders.1", "orders.5"]),
        (f"{REFUND}::Voucher::limit", ["orders.5"]),
        (f"{REFUND}::limit", ["orders.D1", "orders.1", "orders.5"]),
        (f"{REFUND}::Refund", ["orders.D1", "orders.1"]),
        (REFUND, ["orders.D1", "orders.1", "orders.2", "orders.5"]),
        ("sql:dbo.Totals", ["orders.3"]),
        ("sql:totals", ["orders.3"]),
        ("dbo.Totals", ["orders.3"]),
        ("dbo.Refund", ["orders.4"]),
        ("Refund::limit", ["orders.D1", "orders.1", "orders.5"]),
    ],
)
def test_a_target_shows_the_lines_anchored_to_it(
    repo: Path, capsys: Capture, target: str, held: list[str]
) -> None:
    code, out, _ = run(capsys, repo, "rules", "--on", target)
    assert (code, ids(out)) == (cli.OK, held)


def test_a_file_can_be_named_by_its_full_path(repo: Path, capsys: Capture) -> None:
    _, out, _ = run(capsys, repo, "rules", "--on", str(repo.resolve() / REFUND))
    assert "orders.2" in ids(out)


def test_a_line_that_only_names_the_table_comes_last_and_says_so(
    repo: Path, capsys: Capture
) -> None:
    write_lines(
        repo, "stock/decisions",
        decision("stock.D1", topic="named", tables=["Refund"], code=[]),
    )  # fmt: skip
    write_lines(repo, "stock/facts", _at("stock.1", "sql:dbo.Refund", topic="anchored"))
    _, out, _ = run(capsys, repo, "rules", "--on", "dbo.Refund", "--on", "sql:dbo.Refund")
    assert ids(out) == ["stock.1", "stock.D1", "orders.4"]
    first, *others = out.split("\n\n")[0:1] + out.split("stock.D1 · ")[1:]
    assert "Only names the table" not in first
    assert others and "Only names the table" in others[0]


def test_a_method_names_the_lines_on_its_whole_file(repo: Path, capsys: Capture) -> None:
    _, out, _ = run(capsys, repo, "rules", "--on", f"{REFUND}::other")
    assert ids(out) == []
    assert "On the whole file, or a text in it: orders.2" in out


def test_code_without_a_line_says_so_and_exits_0(repo: Path, capsys: Capture) -> None:
    code, out, _ = run(capsys, repo, "rules", "--on", "docs/none.md::x")
    assert (code, out.splitlines()[0]) == (cli.OK, "0 lines shown, 0 not shown: nothing written "
                                           "down.")  # fmt: skip
    assert "the index does not have this name" in out


def test_on_takes_no_domain_or_word(repo: Path) -> None:
    with pytest.raises(SystemExit):
        cli.main(["--repo", str(repo), "rules", "orders", "--on", REFUND])


def test_without_an_index_files_objects_and_tables_still_answer(
    repo: Path, capsys: Capture
) -> None:
    shutil.rmtree(repo / ".code-atlas")
    assert "orders.1" in ids(run(capsys, repo, "rules", "--on", METHOD)[1])
    assert ids(run(capsys, repo, "rules", "--on", "dbo.Totals")[1]) == ["orders.3"]
    assert ids(run(capsys, repo, "rules", "--on", "dbo.Refund")[1]) == ["orders.4"]
    assert "there is no index" in run(capsys, repo, "rules", "--on", "Gone::limit")[1]


@pytest.mark.parametrize("asks", [("rules", "--on", "Gone::limit"), ("rules-changed",)])
def test_without_an_index_no_process_is_started_to_ask_it(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch, asks: tuple[str, ...]
) -> None:
    """548: on a large Windows checkout that start took 12 to 23 s, to say there is no index."""
    shutil.rmtree(repo / ".code-atlas")
    refund = repo / REFUND
    refund.write_text(refund.read_text("utf-8").replace("return", "return 1 +"), encoding="utf-8")
    with monkeypatch.context() as spawned:
        spawned.setattr(graph, "_without_index", lambda root: None)
        want = run(capsys, repo, *asks)
    assert "there is no index; run code-atlas-build" in want[1]

    def start(*_: Any, **__: Any) -> str:
        raise AssertionError("the graph query was started")

    monkeypatch.setattr(graph, "_spawn", start)
    assert run(capsys, repo, *asks) == want


@pytest.mark.parametrize(
    ("name", "value", "said"),
    [("CA_PHP_CMD", 'php "x', "No closing quotation"), ("CA_TOOLS", "nope", "unknown tool")],
)
def test_without_an_index_a_bad_setting_is_named_and_the_list_still_printed(
    repo: Path, capsys: Capture, monkeypatch: pytest.MonkeyPatch, name: str, value: str, said: str
) -> None:
    shutil.rmtree(repo / ".code-atlas")
    (repo / "docs" / "refunds.md").write_text("# Refunds\nNobody can.\n", encoding="utf-8")
    refund = repo / REFUND
    refund.write_text(refund.read_text("utf-8").replace("return", "return 1 +"), encoding="utf-8")
    monkeypatch.setenv(name, value)
    code, out, err = run(capsys, repo, "rules-changed")
    assert (code, err) == (cli.OK, "")
    assert said in out
    assert "the code changed" in out


# --------------------------------------------------------------------------- the two commands


COMMANDS = [("before-change",), ("brief", "--on")]


@pytest.mark.parametrize("command", COMMANDS)
def test_without_a_config_the_curated_lines_stand_alone(
    repo: Path, capsys: Capture, command: tuple[str, ...]
) -> None:
    code, out, err = run(capsys, repo, *command, METHOD)
    assert (code, err) == (cli.OK, "")
    assert out.startswith("Rules people wrote down on this code: 3. orders.D1, orders.1, orders.5.")
    assert "- orders.D1 (EU; US) decided: A refund never goes to a different card." in out
    assert "Asked: A manager can go above the limit." in out
    _, out, _ = run(capsys, repo, *command, "dbo.Refund")
    assert "- orders.4 (only names the table; EU)" in out


@pytest.mark.parametrize("command", COMMANDS)
def test_without_a_line_or_a_wiki_the_command_is_as_before(
    repo: Path, capsys: Capture, command: tuple[str, ...]
) -> None:
    without = run(capsys, repo, *command, f"{REFUND}::other")
    shutil.rmtree(repo / "wiki")
    assert run(capsys, repo, *command, f"{REFUND}::other") == without
    assert run(capsys, repo, *command, METHOD) == without
    assert without[0] == cli.BAD_CONFIG and without[1] == ""


@pytest.mark.parametrize("command", COMMANDS)
def test_an_unknown_format_keeps_the_command_as_it_was(
    repo: Path, capsys: Capture, command: tuple[str, ...]
) -> None:
    (repo / "wiki" / "domains.json").write_text(json.dumps(DOMAINS | {"format": 99}), "utf-8")
    code, out, _ = run(capsys, repo, *command, METHOD)
    assert (code, out) == (cli.BAD_CONFIG, "")


def test_with_a_config_the_harvested_part_follows(repo: Path, capsys: Capture) -> None:
    github_config(repo)
    plain = run(capsys, repo, "before-change", f"{REFUND}::other")
    code, out, err = run(capsys, repo, "before-change", METHOD)
    assert out.startswith("Rules people wrote down on this code: 3.")
    assert (code, err) == (plain[0], plain[2].replace(f"{REFUND}::other", METHOD))
    assert "Rules people wrote down" not in plain[1]


@pytest.mark.parametrize("command", COMMANDS)
def test_a_hidden_line_is_counted_and_not_named(
    repo: Path, capsys: Capture, command: tuple[str, ...]
) -> None:
    write_lines(repo, "orders/facts", _at("orders.1", METHOD, tickets=["FIELD-77"]))
    write_lines(repo, "orders/decisions")
    github_config(repo)
    hide(repo, "FIELD-77")
    _, out, err = run(capsys, repo, *command, METHOD)
    assert out.startswith("Rules people wrote down on this code: 0, 1 not shown (hidden).")
    _, whole, _ = run(capsys, repo, "rules", "--on", METHOD)
    assert whole.splitlines()[0] == "0 lines shown, 1 not shown (1 hidden)."
    assert "nothing written down" not in out + whole
    assert "FIELD-77" not in out + err + whole and "orders.1" not in out + whole


# --------------------------------------------------------------------------- the read tools


def _tool(root: Path, name: str, qname: str, **more: Any) -> dict[str, Any]:
    config = _config(root)
    if name == "impact":
        return impact.create(config)(qnames=[qname], **more)
    tool = {"read_symbol": read_symbol, "find_references": find_references}[name]
    return tool.create(config)(qname, **more)


TOOLS = ["impact", "read_symbol", "find_references"]


def _named(root: Path, name: str, tail: str) -> str:
    with GraphStore(_config(root).db_path) as store:
        rows = store.nodes_by_names_casefold([name], limit=50)
    found = {str(row["qualified_name"]) for held in rows.values() for row in held}
    (qname,) = {one for one in found if one.endswith(tail)}
    return qname


@pytest.mark.parametrize("tool", TOOLS)
def test_a_tool_shows_the_count_the_ids_and_the_first_lines(repo: Path, tool: str) -> None:
    got = _tool(repo, tool, _named(repo, "limit", "Refund::limit"))["curated"]
    assert (got["total"], got["ids"]) == (3, ["orders.D1", "orders.1", "orders.5"])
    assert got["lines"][0]["decision"] == "A refund never goes to a different card."
    assert got["lines"][1]["asked"] == "A manager can go above the limit."
    assert "hidden" not in got

    got = _tool(repo, tool, "dbo.Totals")["curated"]
    assert got["ids"] == ["orders.3"]
    got = _tool(repo, tool, "dbo.Refund")["curated"]
    assert (got["ids"], got["lines"][0]["names_table_only"]) == (["orders.4"], True)


@pytest.mark.parametrize("tool", TOOLS)
def test_a_tool_is_silent_without_a_line_or_a_wiki(repo: Path, tool: str) -> None:
    method, other = (_named(repo, name, f"Refund::{name}") for name in ("limit", "other"))
    assert "curated" not in _tool(repo, tool, other)
    (repo / "wiki" / "domains.json").write_text(json.dumps(DOMAINS | {"format": 99}), "utf-8")
    assert "curated" not in _tool(repo, tool, method)
    (repo / "wiki" / "domains.json").write_text("{", "utf-8")
    assert "curated" not in _tool(repo, tool, method)
    (repo / "wiki" / "domains.json").unlink()
    assert "curated" not in _tool(repo, tool, method)


def test_impact_of_a_file_holds_the_lines_on_its_methods(repo: Path) -> None:
    got = impact.create(_config(repo))(paths=[REFUND])["curated"]
    assert got["ids"] == ["orders.D1", "orders.1", "orders.2", "orders.5"]
    assert (got["total"], len(got["lines"])) == (4, curated_lines.FIRST)


@pytest.mark.parametrize("tool", TOOLS)
def test_a_tool_holds_back_a_line_with_a_hidden_ticket(repo: Path, tool: str) -> None:
    write_lines(repo, "orders/facts", _at("orders.1", METHOD, tickets=["FIELD-77"]))
    github_config(repo)
    hide(repo, "FIELD-77")
    answer = _tool(repo, tool, _named(repo, "limit", "Refund::limit"))
    assert (answer["curated"]["ids"], answer["curated"]["hidden"]) == (["orders.D1"], 1)
    assert "FIELD-77" not in json.dumps(answer)


def test_a_missing_hidden_keys_file_is_said_and_holds_nothing_back(repo: Path) -> None:
    config = github_config(repo)
    (repo / config.exclude_file).unlink()
    got = _tool(repo, "read_symbol", _named(repo, "limit", "Refund::limit"))["curated"]
    assert (got["total"], got["note"]) == (3, curated_lines.UNREAD)


@pytest.mark.parametrize("tool", ["read_symbol", "find_references"])
def test_a_worktree_answers_with_its_own_lines_and_the_main_hidden_keys(
    repo: Path, tmp_path: Path, tool: str
) -> None:
    github_config(repo)
    hide(repo, "FIELD-77")
    git(repo, "add", "wiki.config.json")
    git(repo, "commit", "-qm", "config")
    tree = tmp_path / "tree"
    git(repo, "worktree", "add", "-q", str(tree))
    write_lines(
        tree, "orders/facts",
        _at("tree.1", METHOD), _at("tree.2", METHOD, tickets=["FIELD-77"]),
    )  # fmt: skip
    method = _named(repo, "limit", "Refund::limit")
    got = _tool(repo, tool, method, caller_root=str(tree))["curated"]
    assert (got["ids"], got["hidden"]) == (["orders.D1", "tree.1"], 1)
    assert "tree.1" not in _tool(repo, tool, method)["curated"]["ids"]


@pytest.mark.parametrize("broken", [False, True])
def test_switched_on_the_five_tools_show_nothing_of_the_wiki(
    repo: Path, capsys: Capture, broken: bool
) -> None:
    """549: also where the wiki or its hidden keys cannot be read."""
    method = _named(repo, "limit", "Refund::limit")
    tools = ("read_symbol", "find_references", "impact")
    assert all("curated" in _tool(repo, tool, method) for tool in tools)
    assert "orders.D1" in run(capsys, repo, "before-change", METHOD)[1]
    (repo / ".code-atlas/setup.json").write_text('{"curated_lines": "ask"}', encoding="utf-8")
    if broken:
        (repo / "wiki/domains.json").write_text("{", encoding="utf-8")
    assert not any("curated" in _tool(repo, tool, method) for tool in tools)
    for argv in (["before-change", METHOD], ["brief", "--on", METHOD]):
        code, out, err = run(capsys, repo, *argv)
        assert (code, out) == (cli.BAD_CONFIG, "")
        assert "orders" not in err and "curated" not in err
    _, out, _ = run(capsys, repo, "rules", "--on", METHOD) if not broken else (0, "orders.D1", "")
    assert "orders.D1" in out


def test_by_default_every_answer_is_what_it_was_without_a_choice(
    repo: Path, capsys: Capture
) -> None:
    method = _named(repo, "limit", "Refund::limit")

    def answers() -> list[str]:
        tools = ("read_symbol", "find_references", "impact")
        said = [str(_tool(repo, tool, method)) for tool in tools]
        return [*said, run(capsys, repo, "before-change", METHOD)[1]]

    unset = answers()
    for text in ('{"curated_lines": "beside"}', "{}", "{"):
        (repo / ".code-atlas/setup.json").write_text(text, encoding="utf-8")
        assert answers() == unset


def test_the_kit_starts_without_the_server_library() -> None:
    """Loading it made every kit command about 4 s slower on Windows."""
    code = "import sys, wiki_kit.cli; print('fastmcp' in sys.modules)"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "False"


def test_impact_takes_the_lines_of_the_worktree_a_call_names(repo: Path, tmp_path: Path) -> None:
    """552: an agent's session may stand in the main checkout while its work is in a worktree."""
    method, config = _named(repo, "limit", "Refund::limit"), _config(repo)
    ask = guard(impact.create(config), config, reads_worktree=False)
    there = tmp_path / "there"
    git(repo, "worktree", "add", "-q", "-b", "other", str(there))
    write_lines(there, "orders/facts", _at("orders.77", METHOD))
    write_lines(there, "orders/decisions")
    before = ask(qnames=[method])
    named = ask(qnames=[method], caller_root=str(there))
    assert named["curated"]["ids"] == ["orders.77"]
    assert ask(qnames=[method]) == before and "orders.77" not in json.dumps(before)
    assert named["results"] == before["results"]
    assert "overlay" not in named

    git(there, "commit", "-qam", "other lines")
    named = ask(qnames=[method], caller_root=str(there))
    token = CALLER_ROOTS.set((there,))
    try:
        assert ask(qnames=[method]) == named
    finally:
        CALLER_ROOTS.reset(token)
    assert named["reason"] == REASON_REF_MISMATCH


@pytest.mark.parametrize("given", ["src", "", "{tmp}/gone", "{tmp}/elsewhere"])
def test_impact_refuses_a_root_that_is_no_checkout_of_this_repo(
    repo: Path, tmp_path: Path, given: str
) -> None:
    (tmp_path / "elsewhere").mkdir()
    git(tmp_path / "elsewhere", "init", "-q")
    with pytest.raises(ValueError, match="caller_root"):
        impact.create(_config(repo))(paths=[REFUND], caller_root=given.format(tmp=tmp_path))


# --------------------------------------------------------------------------- the state (546)


STATED = [METHOD, f"{REFUND}::other", REFUND, "sql:dbo.Totals", "sql:dbo.InText"]


@pytest.fixture
def stamped(repo: Path) -> Path:
    """Each line carries the fingerprint of its code; ``orders.6`` has none."""
    now = prints.of(repo, [anchor(at) for at in STATED]).at
    assert {found.state for found in now.values()} == {UNCHANGED}
    write_lines(
        repo, "orders/facts",
        *(
            fact(f"orders.{n}", code=[{"at": at, "sha": now[at].sha}])
            for n, at in enumerate(STATED, start=1)
        ),
        _at("orders.6", METHOD),
    )  # fmt: skip
    write_lines(repo, "orders/decisions")
    commit(repo)
    return repo


def _edit(root: Path, path: str, old: str, new: str) -> None:
    text = (root / path).read_text(encoding="utf-8")
    assert old in text
    (root / path).write_text(text.replace(old, new), encoding="utf-8")


CHANGED_MARK = f"Mark: the code changed since this line was checked: {METHOD}"


@pytest.mark.parametrize("command", COMMANDS)
def test_the_short_lines_show_the_state_that_rules_on_shows(
    stamped: Path, capsys: Capture, command: tuple[str, ...]
) -> None:
    _, before, _ = run(capsys, stamped, *command, METHOD)
    assert before.splitlines()[0].endswith(": 2. orders.1, orders.6. Not compared: orders.6.")
    assert CHANGED_MARK not in before and f"Code: {METHOD} (not compared)" in before
    _edit(stamped, REFUND, "return 5;", "return 6;")
    _, after, _ = run(capsys, stamped, *command, METHOD)
    assert "Code changed: orders.1. Not compared: orders.6." in after.splitlines()[0]
    assert after.count(CHANGED_MARK) == 1
    _, whole, _ = run(capsys, stamped, "rules", "--on", METHOD)
    assert whole.count(CHANGED_MARK) == 1 and f"Code: {METHOD} (not compared)" in whole
    _edit(stamped, REFUND, "function limit()", "function ceiling()")
    _, gone, _ = run(capsys, stamped, *command, METHOD)
    mark = f"Mark: the code is gone: {METHOD}"
    assert "Code gone: orders.1, orders.6." in gone.splitlines()[0] and mark in gone


def test_a_change_on_a_line_past_the_first_ones_is_still_said(
    stamped: Path, capsys: Capture
) -> None:
    now = prints.of(stamped, [anchor(METHOD)]).at[METHOD].sha
    rows = [fact(f"orders.{n}", code=[{"at": METHOD, "sha": now}]) for n in range(1, 5)]
    last = fact("orders.9", code=[{"at": METHOD, "sha": "9:other"}])
    write_lines(stamped, "orders/facts", *rows, last)
    _, out, _ = run(capsys, stamped, "before-change", METHOD)
    assert "Not compared: orders.9." in out.splitlines()[0] and "- orders.9" not in out


@pytest.mark.parametrize("tool", TOOLS)
def test_a_tool_shows_the_state_of_its_lines(stamped: Path, tool: str) -> None:
    method = _named(stamped, "limit", "Refund::limit")
    got = _tool(stamped, tool, method)["curated"]
    assert (got["ids"], got["not_compared"]) == (["orders.1", "orders.6"], ["orders.6"])
    assert "changed" not in got and "changed" not in got["lines"][0]
    assert got["lines"][1]["not_compared"] == [METHOD]
    _edit(stamped, REFUND, "return 5;", "return 6;")
    got = _tool(stamped, tool, method)["curated"]
    assert (got["changed"], got["lines"][0]["changed"]) == (["orders.1"], [METHOD])
    assert got["not_compared"] == ["orders.6"]


@pytest.mark.parametrize("tool", TOOLS)
def test_a_tool_shows_the_state_of_an_object(stamped: Path, tool: str) -> None:
    assert "changed" not in _tool(stamped, tool, "dbo.Totals")["curated"]
    _edit(stamped, "db/V9__totals.sql", "SUM(Amount)", "MAX(Amount)")
    got = _tool(stamped, tool, "dbo.Totals")["curated"]
    assert (got["changed"], got["lines"][0]["changed"]) == (["orders.4"], ["sql:dbo.Totals"])


def test_a_tool_says_that_code_is_gone_and_never_guesses(stamped: Path) -> None:
    ask = impact.create(_config(stamped))
    _edit(stamped, REFUND, "function other()", "// other is held elsewhere\n    function ano()")
    got = ask(paths=[REFUND])["curated"]
    assert (got["changed"], got["not_compared"]) == (["orders.3"], ["orders.2", "orders.6"])
    _edit(stamped, REFUND, "// other is held elsewhere", "")
    got = ask(paths=[REFUND])["curated"]
    assert (got["not_found"], got["not_compared"]) == (["orders.2"], ["orders.6"])
    (stamped / REFUND).unlink()
    gone = ask(paths=[REFUND])["curated"]["gone"]
    assert gone == ["orders.1", "orders.2", "orders.3", "orders.6"]


@pytest.mark.parametrize("new", ["limitAmount", "ceiling"])
def test_a_renamed_method_that_is_still_called_is_not_found(stamped: Path, new: str) -> None:
    ask = impact.create(_config(stamped))
    _edit(stamped, REFUND, "function limit()", f"function {new}()")
    _edit(stamped, REFUND, "function other()", "function m() { $this->limit(); } function other()")
    assert ask(paths=[REFUND])["curated"]["not_compared"] == ["orders.1", "orders.6"]  # a comment
    _edit(stamped, REFUND, "What the limit is.", "What it is.")
    got = ask(paths=[REFUND])["curated"]
    assert (got["not_found"], "not_compared" in got) == (["orders.1", "orders.6"], False)


@pytest.mark.parametrize(
    ("text", "may"),
    [
        ("a.load = function () {}", True), ("a['load'] = b", True), ("load: () => 1", True),
        ("$this->load = 1;", True), ("a.load ??= b", True), ("a.load ||= b", True),
        ("self.load: int = b", True), ("self.load, self.x = a, b", True),
        ("// load is elsewhere", True), ("$this->load();", False),
        ("a.load == b", False), ("A::load()", False), ("reload()", False), ("", False),
    ],
)  # fmt: skip
def test_what_may_define_a_member(text: str, may: bool) -> None:
    assert curated_code.may_define(text, "load") is may


@pytest.mark.parametrize(
    "text",
    [
        "export const Form = { limit() { return 1; } };\n",
        "class A { x() {} } export const Form = { limit() { return 1; } };\n",
        "class A { limit() {} } export const Form = { limit() { return 1; } };\n",
        "class A {\n  make() {\n    return class {\n      limit() {\n        return 1;\n      }\n"
        "    };\n  }\n}\n",
    ],
)
def test_a_method_the_index_holds_without_its_owner_is_not_called_missing(
    stamped: Path, text: str
) -> None:
    path = "src/refund_form.js"
    (stamped / path).write_text(text, "utf-8")
    write_lines(stamped, "orders/facts", _at("orders.1", f"{path}::Form::limit"))
    commit(stamped)
    entry = " ".join([*TYPESCRIPT.entry_argv, "--server"])
    config = load_config(stamped, {**_env(), "CA_TYPESCRIPT_CMD": entry})
    with GraphStore(config.db_path) as store:
        full_build(config, store)
    got = impact.create(config)(paths=[path])["curated"]
    assert (got["not_compared"], "not_found" in got) == (["orders.1"], False)


def test_a_long_line_of_data_is_searched_in_a_bounded_time() -> None:
    begun = time.process_time()
    assert not curated_code.may_define("a.load()," * 12_000, "load")
    assert not curated_code.may_define("a.load," * 16_000, "load")
    assert time.process_time() - begun < 10  # 32 s before the bound


@pytest.mark.parametrize("module", [read_symbol, find_references])
@pytest.mark.parametrize("elsewhere", [False, True])
def test_a_tool_that_cannot_read_the_changed_file_still_shows_its_lines(
    stamped: Path, tmp_path: Path, module: Any, elsewhere: bool
) -> None:
    method, tree = _named(stamped, "limit", "Refund::limit"), stamped
    if elsewhere:
        tree = tmp_path / "tree"
        git(stamped, "worktree", "add", "-q", str(tree), "-b", "side")
    _edit(tree, REFUND, "return 5;", "return 6;")
    ask = module.create(replace(_config(stamped), adapter_cmds={}))
    got = ask(method, caller_root=str(tree))
    assert got["curated"]["not_compared"] == ["orders.1", "orders.6"]
    if not elsewhere:
        assert got["reason"] == "index_stale"


@pytest.mark.parametrize("tool", TOOLS)
def test_a_state_that_cannot_be_read_does_not_cost_the_answer(
    stamped: Path, tool: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: object) -> None:
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "an ignore file in UTF-16")

    method = _named(stamped, "limit", "Refund::limit")
    monkeypatch.setattr(curated_code, "places", broken)
    got = _tool(stamped, tool, method)["curated"]
    assert got["not_compared"] == ["orders.1", "orders.6"]


@pytest.mark.parametrize("tool", TOOLS)
def test_a_cut_list_of_changed_lines_says_how_many(stamped: Path, tool: str) -> None:
    sha = prints.of(stamped, [anchor(METHOD)]).at[METHOD].sha
    rows = [fact(f"orders.{n}", code=[{"at": METHOD, "sha": sha}]) for n in range(1, 53)]
    write_lines(stamped, "orders/facts", *rows)
    _edit(stamped, REFUND, "return 5;", "return 6;")
    got = _tool(stamped, tool, _named(stamped, "limit", "Refund::limit"))["curated"]
    assert (len(got["changed"]), got["changed_total"]) == (50, 52)


def test_the_lines_named_by_id_only_carry_their_state(stamped: Path, capsys: Capture) -> None:
    _, before, _ = run(capsys, stamped, "rules", "--on", METHOD)
    assert "or a text in it: orders.3.\n" in before + "\n"
    _edit(stamped, REFUND, "return 5;", "return 6;")
    _, after, _ = run(capsys, stamped, "rules", "--on", METHOD)
    assert "or a text in it: orders.3. Code changed: orders.3." in after


@pytest.mark.parametrize("tool", TOOLS)
def test_a_tool_compares_with_the_code_of_the_callers_worktree(
    stamped: Path, tmp_path: Path, tool: str
) -> None:
    tree = tmp_path / "tree"
    git(stamped, "worktree", "add", "-q", str(tree), "-b", "side")
    _edit(tree, REFUND, "return 5;", "return 6;")
    _edit(tree, "db/V9__totals.sql", "SUM(Amount)", "MAX(Amount)")
    method = _named(stamped, "limit", "Refund::limit")
    view = _named(stamped, "totals", "Totals")
    token = CALLER_ROOTS.set((tree,))
    try:
        assert _tool(stamped, tool, method)["curated"]["changed"] == ["orders.1"]
        assert _tool(stamped, tool, view)["curated"]["changed"] == ["orders.4"]
    finally:
        CALLER_ROOTS.reset(token)
    assert "changed" not in _tool(stamped, tool, method)["curated"]
    named = _tool(stamped, tool, method, caller_root=str(tree))  # 552: impact takes it too
    assert named["curated"]["changed"] == ["orders.1"]
