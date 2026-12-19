"""Task 490: a wrong but unambiguous parameter name answers; any other unknown name is refused
with the right one named. Decided before the SDK validates the closed schema (428, R5.11).

The stdio test is the field's path: a client process, the server's own process, the call as JSON.
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from fastmcp.exceptions import ToolError

from code_atlas.main import TOOL_NAMES, build_server
from code_atlas.param_alias import ALIASES, remap
from code_atlas.tools.build_or_update_index import NAME as BUILD
from code_atlas.tools.file_outline import NAME as OUTLINE
from code_atlas.tools.impact import NAME as IMPACT
from code_atlas.tools.read_symbol import NAME as READ
from tests.test_mcp_server import (
    REPO,
    STDIO_TIMEOUT,
    call,
    committed_repo,
    fake_env,
    raises_through_the_client,
    served_config,
)

THING = "src/a.aa::Thing"


@pytest.fixture
def built(tmp_path: Path) -> Any:
    committed_repo(tmp_path, "src/a.aa", "src/b.bb")
    server = build_server(served_config(tmp_path))
    call(server, BUILD, {})
    return server


# --- the map, alone -----------------------------------------------------------------------------


@pytest.mark.parametrize(("alias", "canonical"), sorted(ALIASES.items()))
def test_an_alias_is_renamed_and_noted(alias: str, canonical: str) -> None:
    arguments, notes = remap("t", {alias: "x", "limit": 1}, {canonical, "limit"})
    assert arguments == {canonical: "x", "limit": 1}
    assert notes == (f"`{alias}` read as `{canonical}`",)


def test_a_canonical_call_passes_unchanged_with_no_note() -> None:
    assert remap("t", {"qname": "x"}, {"qname"}) == ({"qname": "x"}, ())


@pytest.mark.parametrize("given", [{"qname": "x", "name": "y"}, {"name": "x", "symbol": "y"}])
def test_two_names_for_one_parameter_are_refused_never_merged(given: dict[str, str]) -> None:
    with pytest.raises(ValueError, match=r"both name `qname`; send it once"):
        remap("t", given, {"qname"})


def test_an_alias_whose_target_the_tool_lacks_names_the_closest_parameter() -> None:
    with pytest.raises(ValueError) as refused:
        remap(IMPACT, {"name": "x"}, {"qnames", "paths", "depth"})
    assert str(refused.value) == (
        "impact has no parameter `name`. Did you mean `qnames`? "
        "Its parameters: `depth`, `paths`, `qnames`."
    )


def test_a_name_close_to_nothing_lists_every_parameter() -> None:
    with pytest.raises(ValueError) as refused:
        remap("t", {"zzz": 1}, {"qname", "limit"})
    assert str(refused.value) == "t has no parameter `zzz`. Its parameters: `limit`, `qname`."


def test_an_alias_with_two_targets_names_both() -> None:
    with pytest.raises(ValueError, match=r"Did you mean one of `from_qname`, `to_qname`\?"):
        remap("explain_path", {"symbol": "x"}, {"from_qname", "to_qname", "depth"})


def test_a_near_spelling_is_suggested_and_a_far_one_is_not() -> None:
    with pytest.raises(ValueError, match=r"Did you mean `qname`\?"):
        remap("t", {"qnam": "x"}, {"qname", "depth"})
    with pytest.raises(ValueError) as refused:
        remap("t", {"file": "x"}, {"qname", "depth"})
    assert "Did you mean" not in str(refused.value)


def served_schemas(root: Path) -> dict[str, set[str]]:
    async def schemas() -> dict[str, set[str]]:
        async with Client(build_server(served_config(root))) as client:
            listed = await client.list_tools()
            return {tool.name: set(tool.inputSchema["properties"]) for tool in listed}

    return asyncio.run(schemas())


def listed(keys: set[str]) -> str:
    return ", ".join(f"`{key}`" for key in sorted(keys)) or "none"


def test_every_seeded_alias_over_every_tool_answers_or_names_the_parameters(tmp_path: Path) -> None:
    """The ticket's mechanism replay (W1): each alias, sent to each served tool's real schema."""
    outcomes: dict[str, int] = {"renamed": 0, "hinted": 0, "listed": 0}
    for tool, keys in served_schemas(tmp_path).items():
        for alias in ALIASES:
            try:
                remap(tool, {alias: "x"}, keys)
                outcomes["renamed"] += 1
            except ValueError as refused:
                assert str(refused).endswith(f"Its parameters: {listed(keys)}.")
                outcomes["hinted" if "Did you mean" in str(refused) else "listed"] += 1
    assert outcomes == {"renamed": 18, "hinted": 11, "listed": 49}


def test_no_tool_has_a_real_parameter_an_alias_would_shadow(tmp_path: Path) -> None:
    properties = served_schemas(tmp_path)
    assert sorted(properties) == sorted(TOOL_NAMES)
    assert [name for name, keys in properties.items() if keys & set(ALIASES)] == []
    for canonical in set(ALIASES.values()):
        assert any(canonical in keys for keys in properties.values()), canonical


# --- through a client, in process ---------------------------------------------------------------


@pytest.mark.parametrize("alias", ["name", "symbol"])
def test_an_aliased_read_answers_as_the_canonical_one_does(built: Any, alias: str) -> None:
    canonical = call(built, READ, {"qname": THING})
    aliased = call(built, READ, {alias: THING})

    assert aliased.pop("parameter_note") == f"`{alias}` read as `qname`"
    assert "parameter_note" not in canonical
    assert aliased["qname"] == canonical["qname"] == THING
    assert aliased["source"] == canonical["source"]


def test_file_is_read_as_path(built: Any) -> None:
    aliased = call(built, OUTLINE, {"file": "src/a.aa"})
    assert aliased["parameter_note"] == "`file` read as `path`"
    assert aliased["path"] == "src/a.aa"


def test_a_refusal_reaches_the_client_naming_the_right_parameter(built: Any) -> None:
    both = raises_through_the_client(built, READ, {"qname": THING, "name": THING})
    assert "`qname` and `name` both name `qname`; send it once" in both

    stray = raises_through_the_client(built, READ, {"qnam": THING})
    assert "read_symbol has no parameter `qnam`. Did you mean `qname`?" in stray


def test_an_unknown_name_is_still_refused_before_the_tool_runs(built: Any) -> None:
    with pytest.raises(ToolError, match=r"has no parameter `bogus`"):
        call(built, READ, {"qname": THING, "bogus": 1})


# --- end to end over stdio: the client and the server are separate processes --------------------


def test_a_wrong_name_over_stdio_answers_and_a_doubled_one_is_refused(tmp_path: Path) -> None:
    committed_repo(tmp_path, "src/a.aa", "src/b.bb")

    async def session() -> tuple[Any, str]:
        transport = StdioTransport(
            command=sys.executable,
            args=["-m", "code_atlas.main"],
            cwd=str(tmp_path),
            env={**os.environ, **fake_env(), "PYTHONPATH": str(REPO)},
        )
        async with Client(transport) as client:
            await client.call_tool(BUILD, {})
            answer = (await client.call_tool(READ, {"symbol": THING})).data
            refused = await client.call_tool(
                READ, {"qname": THING, "symbol": THING}, raise_on_error=False
            )
            return answer, refused.content[0].text

    answer, refusal = asyncio.run(asyncio.wait_for(session(), STDIO_TIMEOUT))

    assert answer["qname"] == THING
    assert answer["parameter_note"] == "`symbol` read as `qname`"
    assert refusal == "read_symbol: `qname` and `symbol` both name `qname`; send it once"
