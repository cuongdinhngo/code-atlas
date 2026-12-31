"""Task 382 — ``code-atlas query``: the read tools from a shell, payload-equal to the MCP route.

A deterministic consumer (a script anchoring records to code, a CI check) needs answers and no
model. The proof compares parsed JSON from the shell with the MCP client's payload for the same
arguments on the same index — equality, not "similar".
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client

from code_atlas import query
from code_atlas.config import Config, load_config
from code_atlas.index_lock import try_index_write_lock
from code_atlas.main import TOOL_NAMES, build_server
from code_atlas.store import GraphStore
from code_atlas.tools import build_or_update_index, generate_onboarding
from tests.test_claim_signing import CALLER, OWNER, SOURCE, SUBJECT, indexed_repo
from tests.test_nav_tools import edge, node
from tests.timing import timed

REPO = Path(__file__).resolve().parent.parent
READ_TOOLS = tuple(name for name in TOOL_NAMES if name not in query.REFUSED_TOOLS)

# One argument set per read tool, aimed at rows the fixture holds so most answers are non-empty.
ARGS: dict[str, dict[str, object]] = {
    "get_index_status": {},
    "search_symbol": {"query": "save"},
    "file_outline": {"path": SOURCE},
    "read_symbol": {"qname": SUBJECT},
    "find_callers": {"qname": SUBJECT},
    "find_references": {"qname": SUBJECT},
    "find_implementations": {"qname": OWNER},
    "find_view_data": {"qname": CALLER},
    "include_graph": {"path": SOURCE},
    "impact": {"qnames": [SUBJECT]},
    "impact_modules": {"paths": [SOURCE]},
    "subtree_dependencies": {"subtree": "src"},
    "reachable_from": {},
    "find_orphans": {},
    "compute": {"template": "tier_mix"},
    "verify_refs": {},
    "explain_path": {"from_qname": CALLER, "to_qname": SUBJECT},
    "architecture_overview": {},
    "guided_tour": {},
    "check_architecture_rules": {},
    "check_column_defaults": {"table": "users"},
    "diff_architecture": {"before": "HEAD", "after": "HEAD"},
    "class_diagram": {"qname": OWNER},
    "trace_capability": {"qname": CALLER},
}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Config]:
    root = tmp_path / "repo"
    call = edge("CALLS", CALLER, "save", SOURCE, target_qname=SUBJECT)
    db_path = indexed_repo(root, edges=[call])
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    monkeypatch.setenv("CA_DB_PATH", str(db_path))
    # The shell reads os.environ; the MCP side must see the same knobs or the payloads differ.
    return root, load_config(root)


def mcp_payloads(config: Config, requests: list[tuple[str, dict[str, object]]]) -> list[Any]:
    """What an MCP client that declares this checkout as its root receives, call by call."""

    async def once() -> list[Any]:
        server = build_server(config)
        async with Client(server, roots=[config.root.as_uri()]) as client:
            return [
                (await client.call_tool(tool, args)).structured_content for tool, args in requests
            ]

    return asyncio.run(once())


def shell(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, list[Any], str]:
    code = query.main(list(argv))
    out, err = capsys.readouterr()
    return code, [json.loads(line) for line in out.splitlines() if line.strip()], err


def _has_rows(payload: dict[str, Any]) -> bool:
    return payload.get("reason", "ok") == "ok" and bool(
        payload.get("results") or payload.get("symbols") or payload.get("source")
    )


def fit_rows(config: Config) -> list[dict[str, object]]:
    with GraphStore(config.db_path) as store:
        return store.list_fit_counts() + store.list_cost_counts()


def write_batch(path: Path, requests: list[tuple[str, dict[str, object]]]) -> Path:
    lines = (json.dumps({"tool": tool, "args": args}) for tool, args in requests)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_every_read_tool_has_an_argument_set() -> None:
    # A tool added to TOOL_NAMES without a row here would silently drop out of AC1.
    assert set(ARGS) == set(READ_TOOLS)
    assert len(READ_TOOLS) == len(TOOL_NAMES) - 2


def test_shell_payload_equals_the_mcp_payload_for_every_read_tool(
    repo: tuple[Path, Config], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC1: per tool, the parsed shell line equals the MCP client's payload."""
    _, config = repo
    requests = [(tool, ARGS[tool]) for tool in READ_TOOLS]
    code, answers, err = shell(capsys, "--batch", str(write_batch(tmp_path / "b.jsonl", requests)))
    assert code == query.OK, err
    expected = mcp_payloads(config, requests)
    assert len(answers) == len(requests)
    for (tool, _), got, want in zip(requests, answers, expected, strict=True):
        assert got == want, tool
    # Not empty-equals-empty: the nav tools aimed at fixture rows answer ok with rows.
    answered = {tool for (tool, _), got in zip(requests, answers, strict=True) if _has_rows(got)}
    assert {"search_symbol", "file_outline", "read_symbol", "find_callers"} <= answered, answered
    print(f"tools answering ok with rows: {len(answered)}/{len(requests)} {sorted(answered)}")
    # Not vacuous: the fixture's caller edge is in the answer both routes gave.
    callers = answers[READ_TOOLS.index("find_callers")]
    assert [row["qname"] for row in callers["results"]] == [CALLER]


def test_single_tool_form_prints_one_payload(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str]
) -> None:
    _, config = repo
    args = {"qname": SUBJECT}
    code, answers, _ = shell(capsys, "find_callers", "--args", json.dumps(args))
    assert code == query.OK
    assert answers == mcp_payloads(config, [("find_callers", args)])


def test_an_empty_answer_exits_zero_with_the_tools_reason(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str]
) -> None:
    """AC3: an honest empty is an answer, with the same reason and try_instead as the tool."""
    _, config = repo
    args = {"qname": "\\App\\Nope::missing"}
    code, answers, _ = shell(capsys, "find_callers", "--args", json.dumps(args))
    assert code == query.OK
    (answer,) = answers
    (want,) = mcp_payloads(config, [("find_callers", args)])
    assert answer["results"] == [] and answer["reason"] != "ok"
    assert answer["reason"] == want["reason"]
    assert answer.get("try_instead") == want.get("try_instead")


def test_a_thousand_line_batch_runs_in_one_process(
    repo: tuple[Path, Config], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC2: one process, one client, one payload per line in order; prints the wall time."""
    cycle = [("search_symbol", {"query": "save"}), ("find_callers", {"qname": SUBJECT})]
    requests = [cycle[i % 2] for i in range(1000)]
    batch = write_batch(tmp_path / "big.jsonl", requests)
    (code, answers, err), elapsed = timed(lambda: shell(capsys, "--batch", str(batch)))
    assert code == query.OK, err
    assert len(answers) == 1000
    assert all("results" in answers[i] for i in range(1000))
    assert answers[0]["results"][0]["qname"] == SUBJECT
    assert [row["qname"] for row in answers[1]["results"]] == [CALLER]
    print(f"1000-line batch: {elapsed:.2f}s")


def test_shell_calls_bump_no_fit_counter(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str]
) -> None:
    """Fit and cost rows count an agent's asks (260, 379); a shell batch is not one."""
    _, config = repo
    shell(capsys, "search_symbol", "--args", '{"query": "save"}')
    assert fit_rows(config) == []
    mcp_payloads(config, [("search_symbol", {"query": "save"})])
    assert fit_rows(config) != []


@pytest.mark.parametrize("tool", sorted(query.REFUSED_TOOLS))
def test_index_writers_are_refused(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str], tool: str
) -> None:
    code, answers, err = shell(capsys, tool)
    assert code == query.USAGE and answers == []
    assert "writes the index" in err


def test_refused_set_names_exactly_the_two_writers() -> None:
    assert query.REFUSED_TOOLS == {build_or_update_index.NAME, generate_onboarding.NAME}


@pytest.mark.parametrize(
    "argv",
    [
        ("no_such_tool",),
        ("search_symbol", "--args", "{not json"),
        ("search_symbol", "--args", "[1]"),
        ("search_symbol", "--args", '{"limit": "many"}'),
    ],
)
def test_usage_errors_exit_two(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str], argv: tuple[str, ...]
) -> None:
    code, answers, _ = shell(capsys, *argv)
    assert code == query.USAGE and answers == []


def test_neither_a_tool_nor_a_batch_is_a_usage_error(repo: tuple[Path, Config]) -> None:
    with pytest.raises(SystemExit) as stopped:
        query.main([])
    assert stopped.value.code == query.USAGE


def test_a_bad_batch_line_is_refused_before_any_line_is_asked(
    repo: tuple[Path, Config], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    batch = tmp_path / "bad.jsonl"
    batch.write_text('{"tool": "search_symbol", "args": {}}\n{"tool": "nope"}\n', encoding="utf-8")
    code, answers, err = shell(capsys, "--batch", str(batch))
    assert code == query.USAGE and answers == []
    assert "line 2" in err


def test_a_batch_that_is_not_utf8_is_a_usage_error(
    repo: tuple[Path, Config], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    batch = tmp_path / "latin1.jsonl"
    batch.write_bytes(b'{"tool": "search_symbol", "args": {"query": "caf\xe9"}}\n')
    code, answers, err = shell(capsys, "--batch", str(batch))
    assert code == query.USAGE and answers == []
    assert "--batch" in err


def test_no_index_exits_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.delenv("CA_DB_PATH", raising=False)
    code, answers, err = shell(capsys, "search_symbol")
    assert code == query.FAILED and answers == []
    assert "no index" in err


def test_a_file_that_is_not_a_database_exits_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    db_path = tmp_path / "graph.db"
    db_path.write_text("not sqlite", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.setenv("CA_DB_PATH", str(db_path))
    code, answers, err = shell(capsys, "search_symbol")
    assert code == query.FAILED and answers == []
    assert "unreadable index" in err


def test_a_batch_reads_stdin_with_a_dash(
    repo: tuple[Path, Config], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = '{"tool": "search_symbol", "args": {"query": "save"}}\n\n{"tool": "file_outline", ' \
        f'"args": {{"path": "{SOURCE}"}}}}\n'
    monkeypatch.setattr(sys, "stdin", io.StringIO(lines))
    code, answers, _ = shell(capsys, "--batch", "-")
    assert code == query.OK
    assert len(answers) == 2  # the blank line is skipped, not answered
    assert answers[0]["results"][0]["qname"] == SUBJECT


def test_a_batch_answers_while_a_writer_holds_the_lock(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str]
) -> None:
    """The git-hook refresh's write lock does not block a shell reader; answers name the build."""
    _, config = repo
    with try_index_write_lock(config.db_path) as acquired:
        assert acquired
        code, answers, _ = shell(capsys, "find_callers", "--args", json.dumps({"qname": SUBJECT}))
    assert code == query.OK
    assert [row["qname"] for row in answers[0]["results"]] == [CALLER]
    assert answers[0].get("build_in_progress") is True


def test_the_module_form_routes_query(repo: tuple[Path, Config]) -> None:
    """``python -m code_atlas.main query`` asks from a shell; no subcommand still means serve."""
    root, _ = repo
    done = subprocess.run(
        [sys.executable, "-m", "code_atlas.main", "query", "search_symbol", "--args",
         '{"query": "save"}'],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=120,
        env={**os.environ, "PYTHONPATH": str(REPO)},
    )
    assert done.returncode == query.OK, done.stderr
    assert json.loads(done.stdout)["results"][0]["qname"] == SUBJECT


@pytest.mark.parametrize(
    "argv",
    [["get_index_status", "--args", "{}"], ["--snapshot-symbols", "-"]],
    ids=["a tool answer", "a small snapshot written unflushed"],
)
def test_a_reader_that_closes_the_pipe_is_not_an_unreadable_index(
    repo: tuple[Path, Config], argv: list[str]
) -> None:
    """436: `| head` closes stdout early — no "unreadable index", no shutdown flush error."""
    root, _ = repo
    child = subprocess.Popen(
        [sys.executable, "-m", "code_atlas.main", "query", *argv],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "PYTHONPATH": str(REPO)},
    )
    assert child.stdout is not None
    child.stdout.close()  # closed before the child writes its first byte
    _, err = child.communicate(timeout=120)
    assert child.returncode == query.PIPE_CLOSED, err
    assert b"unreadable index" not in err and b"Exception ignored" not in err, err


def test_linked_files_go_one_step_both_ways(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str]
) -> None:
    """534: what a file calls and what calls it; a name that two files declare ties to neither."""
    _, config = repo
    with GraphStore(config.db_path) as store:
        for path, qname, target in (
            ("src/Desk.php", "Desk::open", SUBJECT),
            ("src/Bell.php", "Bell::ring", "Desk::open"),
            ("src/TwinA.php", "Twin::go", SUBJECT),
            ("src/TwinB.php", "Twin::go", None),
            ("src/Lost.php", "Lost::go", "Twin::go"),
        ):
            store.upsert_file(path, "0" * 64, "php")
            calls = [edge("CALLS", qname, "x", path, target_qname=target)] if target else []
            store.replace_file_rows(path, [node("Method", "x", qname, path)], calls)
    asked = [SOURCE, "src/Desk.php", "src/Lost.php", "src/None.php"]
    assert query.main([f"--linked-files={path}" for path in asked]) == query.OK
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [(row["path"], row["indexed"], row["linked"]) for row in rows] == [
        (SOURCE, True, ["src/Desk.php", "src/TwinA.php"]),
        ("src/Desk.php", True, ["src/Bell.php", SOURCE]),
        ("src/Lost.php", True, []),
        ("src/None.php", False, []),
    ]


def test_table_uses_counts_an_object_once_by_the_definition_that_runs(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str]
) -> None:
    """537: three migrations redefine a trigger; what only an old one wrote is not reported."""
    _, config = repo
    trigger, books, moves = "dbo.trg_Refund", "dbo.Orders", "dbo.usp_Move"
    total = f"{books}::Total"
    rows: list[tuple[str, str, str, str, list[tuple[str, str]]]] = [
        ("m/V1__a.sql", "Function", trigger, "1", [("WRITES", "dbo.Old"), ("WRITES", total)]),
        ("m/V2__b.sql", "Function", trigger, "2", [("WRITES", total)]),
        ("m/V10__c.sql", "Function", trigger, "10", [
            ("READS", "dbo.Rates::Rate"), ("WRITES", total), ("DELETES", "dbo.Queue"),
            ("CALLS", moves), ("READS", "dbo.Queue"),
        ]),
        ("m/V3__d.sql", "Function", moves, "3", [("WRITES", "dbo.Stock"), ("READS", "dbo.Bin")]),
        ("m/V4__e.sql", "File", "m/V4__e.sql", "4", [("WRITES", books)]),
    ]
    with GraphStore(config.db_path) as store:
        for path, kind, qname, version, links in rows:
            extra = json.dumps({"migration_version": version})
            store.upsert_file(path, "0" * 64, "sql")
            edges = [edge(k, qname, "x", path, target_qname=t, line=n)
                     for n, (k, t) in enumerate(links, 1)]
            store.replace_file_rows(path, [node(kind, "x", qname, path) | {"extra": extra}], edges)
        for name in ("Old", "Orders", "Stock"):
            path = f"t/{name}.sql"
            store.upsert_file(path, "0" * 64, "sql")
            store.replace_file_rows(path, [node("Table", name, f"dbo.{name}", path)], [])
    asked = ["DBO.TRG_REFUND", books, "dbo.Old", "dbo.Stock", "dbo.None"]
    assert query.main([f"--table-uses={name}" for name in asked]) == query.OK
    used, orders, old, stock, none = (
        json.loads(line) for line in capsys.readouterr().out.splitlines()
    )
    assert used["qname"] == trigger and used["writes"] == [books, "dbo.Queue", "dbo.Stock"]
    assert used["reads"] == ["dbo.Rates"], "a table it writes is not listed twice"
    assert (orders["kind"], orders["writer_count"], orders["script_file_count"]) == ("Table", 1, 1)
    writer = orders["writers"][0]
    assert (writer["qname"], writer["file"], writer["definitions"]) == (trigger, "m/V10__c.sql", 3)
    assert writer["decided_by"] == "migration_redefinitions"
    assert old["writer_count"] == 0, "the trigger that runs no longer writes it"
    assert [one["qname"] for one in stock["writers"]] == [moves]
    assert none == {"name": "dbo.None", "qname": None, "kind": None}


# Every mode that asks no MCP tool: its arguments, and what it reads from stdin (545).
NO_TOOL_MODES: dict[str, tuple[tuple[str, ...], str]] = {
    "adoption": (("--adoption",), ""),
    "changed-since": (("--changed-since", "snapshot.json"), ""),
    "curated-code": (("--curated-code",), json.dumps({"qname": SUBJECT}) + "\n"),
    "linked-files": (("--linked-files", SOURCE), ""),
    "refs-diff": (("--refs-diff", os.devnull, os.devnull), ""),
    "snapshot-symbols": (("--snapshot-symbols", "-"), ""),
    "table-uses": (("--table-uses", "users"), ""),
    "undocumented": (("--undocumented", "src/*"), ""),
    "verify-refs": (("--verify-refs",), ""),
}
# Runs what pyproject.toml names for the ``code-atlas`` command, so its own imports count too.
PROBE = """
import importlib, json, sys
module, _, name = sys.argv.pop(1).partition(":")
try:
    getattr(importlib.import_module(module), name)()
except SystemExit as done:
    code = done.code
print(json.dumps([code, "fastmcp" in sys.modules]), file=sys.stderr)
"""


def _probe(root: Path, argv: tuple[str, ...], stdin: str = "") -> tuple[int, bool]:
    project = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    done = subprocess.run(
        [sys.executable, "-c", PROBE, project["scripts"]["code-atlas"], "query", *argv],
        cwd=root, input=stdin, capture_output=True, encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(REPO)},
    )
    assert done.returncode == 0, done.stderr
    code, loaded = json.loads(done.stderr.splitlines()[-1])
    return code, loaded


@pytest.mark.parametrize("mode", NO_TOOL_MODES)
def test_a_mode_that_asks_no_tool_does_not_import_fastmcp(
    repo: tuple[Path, Config], mode: str
) -> None:
    """545: the import is 1.5 of the command's 1.9 s, and the wiki kit starts it often."""
    root, _config = repo
    argv, stdin = NO_TOOL_MODES[mode]
    if mode == "changed-since":
        assert query.main(["--snapshot-symbols", str(root / argv[1])]) == query.OK
    assert _probe(root, argv, stdin) == (query.OK, False)


def test_a_mode_that_asks_a_tool_does_import_fastmcp(repo: tuple[Path, Config]) -> None:
    """Positive control (R6.5): the probe sees the import where the server is really asked."""
    assert _probe(repo[0], ("get_index_status",)) == (query.OK, True)


def test_the_command_hands_every_other_argument_to_the_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from code_atlas import entry
    from code_atlas import main as server

    seen: list[list[str]] = []
    monkeypatch.setattr(server, "main", lambda: seen.append(sys.argv[1:]))
    asked: list[list[str]] = [[], ["--help"], ["--expect-version", "0.0.0"]]
    for argv in asked:
        monkeypatch.setattr(sys, "argv", ["code-atlas", *argv])
        entry.main()
    assert seen == asked
