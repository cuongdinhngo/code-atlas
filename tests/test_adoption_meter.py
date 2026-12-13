"""Task 487 — the local adoption meter: which tool, which session, which phase; never sent anywhere.

One served call adds exactly one row on each channel; turning the meter off moves no answer; a row
holds shapes and counts, never an argument or a raw session id.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client

from code_atlas import adoption, query
from code_atlas.config import Config, load_config
from code_atlas.main import build_server
from code_atlas.store import adoption_db_path, close_fit_connections, list_adoption_rows
from tests.test_claim_signing import CALLER, SUBJECT, indexed_repo
from tests.test_nav_tools import edge

ENV_VARS = ("CA_SESSION", "CLAUDE_CODE_SESSION_ID", "CA_PHASE", "CA_ADOPTION_METER")


@pytest.fixture(autouse=True)
def _drop_handles():
    yield
    close_fit_connections()


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Config]:
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    root = tmp_path / "repo"
    call = edge("CALLS", CALLER, "save", "src/UserRepo.php", target_qname=SUBJECT)
    db_path = indexed_repo(root, edges=[call])
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    monkeypatch.setenv("CA_DB_PATH", str(db_path))
    return root, load_config(root)


def mcp_call(config: Config, tool: str, args: dict[str, object]) -> Any:
    async def once() -> Any:
        async with Client(build_server(config), roots=[config.root.as_uri()]) as client:
            return (await client.call_tool(tool, args, raise_on_error=False)).structured_content

    return asyncio.run(once())


def rows(config: Config) -> list[tuple]:
    return list_adoption_rows(adoption_db_path(config.db_path))


def test_one_mcp_call_adds_exactly_one_row(repo: tuple[Path, Config]) -> None:
    _, config = repo
    before = len(rows(config))
    mcp_call(config, "search_symbol", {"query": "save"})
    after = rows(config)
    assert len(after) == before + 1
    assert [(row[3], row[5]) for row in after] == [("mcp", "search_symbol")]


def test_one_shell_call_adds_exactly_one_row(
    repo: tuple[Path, Config], capsys: pytest.CaptureFixture[str]
) -> None:
    _, config = repo
    before = len(rows(config))
    assert query.main(["search_symbol", "--args", '{"query": "save"}']) == query.OK
    capsys.readouterr()
    after = rows(config)
    assert len(after) == before + 1
    assert [(row[3], row[5]) for row in after] == [("shell", "search_symbol")]


def test_a_batch_of_two_is_two_rows(
    repo: tuple[Path, Config], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _, config = repo
    batch = tmp_path / "batch.jsonl"
    batch.write_text(
        '{"tool": "search_symbol", "args": {"query": "save"}}\n'
        '{"tool": "find_callers", "args": {"qname": "' + SUBJECT.replace("\\", "\\\\") + '"}}\n',
        encoding="utf-8",
    )
    assert query.main(["--batch", str(batch)]) == query.OK
    assert [row[5] for row in rows(config)] == ["search_symbol", "find_callers"]


def test_off_leaves_answers_byte_identical_and_writes_no_row(repo: tuple[Path, Config]) -> None:
    root, _ = repo
    base_env = {"CA_DB_PATH": str(root / ".code-atlas" / "graph.db")}
    off = load_config(root, {**base_env, "CA_ADOPTION_METER": "false"})
    on = load_config(root, base_env)
    assert off.identity == on.identity
    calls = [
        ("search_symbol", {"query": "save"}),
        ("find_callers", {"qname": SUBJECT}),
        ("impact", {"qnames": [SUBJECT]}),
    ]
    answers_off = [json.dumps(mcp_call(off, tool, args), sort_keys=True) for tool, args in calls]
    assert not adoption_db_path(off.db_path).exists()
    answers_on = [json.dumps(mcp_call(on, tool, args), sort_keys=True) for tool, args in calls]
    assert answers_on == answers_off
    assert len(rows(on)) == len(calls)


def test_unknown_phase_lands_as_other_and_a_known_one_is_kept(
    repo: tuple[Path, Config], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, config = repo
    monkeypatch.setenv("CA_PHASE", "not-a-phase")
    adoption.record(config, "shell", "search_symbol")
    monkeypatch.setenv("CA_PHASE", "review")
    adoption.record(config, "shell", "search_symbol")
    monkeypatch.delenv("CA_PHASE")
    adoption.record(config, "shell", "search_symbol")
    assert [row[4] for row in rows(config)] == ["other", "review", None]


def test_report_share_is_over_session_start_rows(
    repo: tuple[Path, Config], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, config = repo
    plan = {
        "a": ["impact"],
        "b": ["find_callers", "search_symbol"],
        "c": ["search_symbol"],
    }
    for session, tools in plan.items():
        monkeypatch.setenv("CA_SESSION", session)
        adoption.start_session(config)
        for tool in tools:
            adoption.record(config, "mcp", tool)
    monkeypatch.delenv("CA_SESSION")
    adoption.record(config, "shell", "search_symbol")
    report = adoption.report(adoption_db_path(config.db_path))
    assert report["sessions"] == {
        "started": 3,
        "with_impact_or_find_callers": 2,
        "share": round(2 / 3, 4),
    }
    assert report["shell_calls_without_session"] == 1
    assert report["records"] == 5
    assert report["by_tool"]["search_symbol"]["total"] == 3
    assert report["by_tool"]["search_symbol"]["by_channel"] == {"mcp": 2, "shell": 1}
    assert "session-start" not in report["by_tool"]
    assert sorted(entry["calls"] for entry in report["by_session"].values()) == [1, 1, 2]


def test_an_empty_meter_reports_a_null_share(repo: tuple[Path, Config]) -> None:
    _, config = repo
    report = adoption.report(adoption_db_path(config.db_path))
    assert report["sessions"] == {"started": 0, "with_impact_or_find_callers": 0, "share": None}
    assert report["records"] == 0


def test_no_argument_and_no_raw_session_id_reach_the_file(
    repo: tuple[Path, Config], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, config = repo
    marker = "zq9-secret-marker-487"
    raw_session = "raw-session-value-487"
    monkeypatch.setenv("CA_SESSION", raw_session)
    mcp_call(config, "search_symbol", {"query": marker})
    close_fit_connections()
    files = sorted(adoption_db_path(config.db_path).parent.glob("adoption.db*"))
    assert files
    blob = b"".join(path.read_bytes() for path in files)
    assert marker.encode() not in blob
    assert raw_session.encode() not in blob
    assert len(rows(config)) == 1


def test_the_meter_file_is_private_and_a_link_is_refused(repo: tuple[Path, Config]) -> None:
    _, config = repo
    path = adoption_db_path(config.db_path)
    mcp_call(config, "search_symbol", {"query": "save"})
    assert path.is_file()
    if path.stat().st_mode & 0o077:
        pytest.skip("this host does not report POSIX modes")
    close_fit_connections()
    path.unlink()
    target = path.parent / "elsewhere.db"
    target.write_bytes(b"")
    try:
        path.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    mcp_call(config, "search_symbol", {"query": "save"})
    assert target.read_bytes() == b""


def test_a_failed_write_never_reaches_the_answer(
    repo: tuple[Path, Config], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, config = repo
    adoption_db_path(config.db_path).mkdir()  # a directory where the file belongs
    answer = mcp_call(config, "search_symbol", {"query": "save"})
    assert answer is not None and "error" not in answer
