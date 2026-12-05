"""464 — say which tools a `CA_TOOLS` allow-list hides, so an upgrade's new tools are not lost.

The anchor's `CA_TOOLS` still listed 0.10's 24 tools, so `compute` and `verify_refs` were never
served and nothing said so. Status names the cut (an agent reads it), the session-start line says
it (a person reads it), and an unset `CA_TOOLS` changes neither byte.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from code_atlas.config import load_config
from code_atlas.hooks import state
from code_atlas.indexer import full_build
from code_atlas.main import FIELD18_TOOLS, TOOL_NAMES, build_server
from code_atlas.store import GraphStore
from code_atlas.tools import get_index_status
from code_atlas.tools.compute import NAME as COMPUTE
from code_atlas.tools.verify_refs import NAME as VERIFY_REFS
from tests.test_incremental import committed, fake_env
from tests.test_mcp_server import call
from tests.test_session_state_hook import project  # noqa: F401 — the indexed, current fixture

# The surface 0.10 served: every tool but the two 0.11 added (440, 439).
TOOLS_0_10 = tuple(name for name in TOOL_NAMES if name not in (COMPUTE, VERIFY_REFS))
HIDDEN = " — hidden by CA_TOOLS: compute, verify_refs"
LEVELS = ("minimal", "standard", "verbose")


def _config(root: Path, tools: tuple[str, ...] | None) -> object:
    env = {**fake_env(), "CA_DB_PATH": str(root / ".code-atlas" / "graph.db")}
    if tools is not None:
        env["CA_TOOLS"] = ",".join(tools)
    return load_config(root, env)


@pytest.fixture
def built(tmp_path: Path) -> Path:
    committed(tmp_path, {"src/a.aa": "# symbol: alpha\n"})
    config = _config(tmp_path, None)
    with GraphStore(config.db_path) as store:  # type: ignore[attr-defined]
        full_build(config, store)  # type: ignore[arg-type]
    return tmp_path


def _status(root: Path, tools: tuple[str, ...] | None, level: str) -> dict[str, object]:
    return get_index_status.create(_config(root, tools), ())(detail_level=level)  # type: ignore[arg-type]


@pytest.mark.parametrize("level", LEVELS)
def test_the_0_10_list_names_the_two_tools_it_hides(built: Path, level: str) -> None:
    """AC1: the cut, its hint and the summary clause, on every level — minimal included."""
    status = _status(built, TOOLS_0_10, level)
    assert status[get_index_status.TOOLS_NOT_SERVED] == ["compute", "verify_refs"]
    assert status[get_index_status.TOOLS_NOT_SERVED_HINT_FIELD] == (
        "unset CA_TOOLS to serve every tool, or add these names to it"
    )
    assert str(status["summary"]).endswith(HIDDEN)


@pytest.mark.parametrize("level", LEVELS)
def test_unset_or_a_full_list_adds_nothing(built: Path, level: str) -> None:
    """AC1 golden arm: nothing cut, nothing said — unset and the full list answer byte for byte."""
    unset = _status(built, None, level)
    assert get_index_status.TOOLS_NOT_SERVED not in unset
    assert get_index_status.TOOLS_NOT_SERVED_HINT_FIELD not in unset
    assert "CA_TOOLS" not in str(unset["summary"])
    full = _status(built, TOOL_NAMES, level)
    # Process and config fingerprints differ by design: setting CA_TOOLS changes the config hash.
    for payload in (unset, full):
        for live in ("server_build", "config_build", "index_config_build"):
            payload.pop(live, None)
    assert json.dumps(full, sort_keys=True) == json.dumps(unset, sort_keys=True)


def test_an_unbuilt_index_names_the_cut_too(tmp_path: Path) -> None:
    """It explains every later miss, so it does not wait for a build."""
    committed(tmp_path, {"src/a.aa": "# symbol: alpha\n"})
    status = _status(tmp_path, TOOLS_0_10, "minimal")
    assert status["indexed"] is False
    assert status[get_index_status.TOOLS_NOT_SERVED] == ["compute", "verify_refs"]
    assert str(status["summary"]).endswith(HIDDEN)


def test_past_three_names_the_line_counts(built: Path) -> None:
    """Scope 2: the six-tool preset hides twenty — counted, not listed."""
    status = _status(built, FIELD18_TOOLS, "minimal")
    hidden = status[get_index_status.TOOLS_NOT_SERVED]
    assert isinstance(hidden, list) and len(hidden) == len(TOOL_NAMES) - len(FIELD18_TOOLS)
    assert str(status["summary"]).endswith(f" — hidden by CA_TOOLS: {len(hidden)} tools")


def test_the_served_status_tool_carries_the_field(built: Path) -> None:
    """Through the MCP server, as a session receives it."""
    server = build_server(_config(built, TOOLS_0_10))  # type: ignore[arg-type]
    answer = call(server, get_index_status.NAME, {"detail_level": "minimal"})
    assert answer[get_index_status.TOOLS_NOT_SERVED] == ["compute", "verify_refs"]


def _session_start(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> str:
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"hook_event_name": "SessionStart"})))
    assert state.main([]) == 0
    return capsys.readouterr().out


def test_the_state_hook_shows_the_cut_on_screen(
    project: Path,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC2: a settled index keeps the reminder and adds the cut; the person sees it too."""
    unset = _session_start(monkeypatch, capsys)
    assert unset == state.REMINDER + "\n"  # unset: the line is unchanged byte for byte
    monkeypatch.setenv("CA_TOOLS", ",".join(TOOLS_0_10))
    sent = json.loads(_session_start(monkeypatch, capsys))
    assert sent["systemMessage"] == state.REMINDER + HIDDEN
    assert sent["hookSpecificOutput"]["additionalContext"] == state.REMINDER + HIDDEN


def test_a_behind_index_carries_the_cut_on_its_summary_line(
    project: Path,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC2: off the settled path the line is the summary, which already ends with the cut."""
    committed(project, {"src/b.aa": "# symbol: beta\n"}, message="moves HEAD past the index")
    monkeypatch.setenv("CA_TOOLS", ",".join(FIELD18_TOOLS))
    line = state.state_line(project)
    hidden = len(TOOL_NAMES) - len(FIELD18_TOOLS)
    assert line is not None and line.startswith(state.PREFIX + "behind")
    assert line.endswith(f" — hidden by CA_TOOLS: {hidden} tools")
