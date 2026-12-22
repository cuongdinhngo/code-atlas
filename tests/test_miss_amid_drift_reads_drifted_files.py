"""Task 501: a name miss amid several dirty files reads those files, never stores them.

The index checkout's drifted set (git diff since the built commit, plus untracked) is read
through the adapters on demand, the way a worktree's is (389), when the miss would end
``index_behind``. The fake adapter's ``# symbol: Name`` marker declares a symbol.
"""

from __future__ import annotations

import subprocess
from dataclasses import replace
from pathlib import Path

from code_atlas.config import Config
from code_atlas.indexer import full_build
from code_atlas.overlay import OVERLAY_PARSE_CAP
from code_atlas.store import GraphStore
from code_atlas.tools import search_symbol
from code_atlas.tools.nav_result import (
    REASON_INDEX_BEHIND,
    REASON_KIND_EXCLUDED,
    REASON_NO_MATCHES,
    REASON_OK,
    REASON_SEPARATOR_NORMALISED,
    REASON_SUBSTRING_MATCH,
    REASON_TOKEN_CANDIDATES,
)
from tests.test_read_through_freshness import config_for, write

NEW = "atlasProbeZq7"


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.email=t@t", "-c", "user.name=t", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )


def _built(tmp_path: Path, names: list[str], prefix: str = "src") -> Config:
    """Index and commit ``names`` as ``<prefix>/<name>.aa``; the tree is clean afterwards."""
    for name in names:
        write(tmp_path, f"{prefix}/{name}.aa", f"class {name} {{}}\n")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "init")
    config = config_for(tmp_path)
    with GraphStore(config.db_path) as store:
        full_build(config, store)
    return config


def _drift(root: Path, rel: str, symbol: str | None = None) -> None:
    body = f"class {Path(rel).stem} {{}}\n# drift\n"
    write(root, rel, body + (f"# symbol: {symbol}\n" if symbol else ""))


def _two_drifted(tmp_path: Path, symbol: str | None = NEW) -> Config:
    config = _built(tmp_path, ["a", "b"])
    _drift(tmp_path, "src/a.aa", symbol)
    _drift(tmp_path, "src/b.aa")
    return config


def _dump(config: Config) -> dict[str, list[tuple[object, ...]]]:
    with GraphStore(config.db_path) as store:
        conn = store._conn
        return {
            table: [tuple(r) for r in conn.execute(f"SELECT * FROM {table} ORDER BY 1, 2")]
            for table in ("files", "nodes", "edges", "meta")
        }


def test_a_miss_amid_drift_finds_a_new_name_in_a_drifted_file(tmp_path: Path) -> None:
    config = _two_drifted(tmp_path)
    result = search_symbol.create(config)(NEW, detail_level="minimal")
    assert result["reason"] == REASON_OK, result
    assert [r["qname"] for r in result["results"]] == [f"src/a.aa::{NEW}"]
    assert result["results"][0]["confidence_tier"] == "HEURISTIC"
    assert result["overlay"] == "worktree"
    assert result["overlay_root"] == str(config.root)
    assert result["answered_about_ref"] is None
    assert "drifted_files_unread" not in result


def test_an_untracked_new_file_is_found(tmp_path: Path) -> None:
    config = _built(tmp_path, ["a", "b"])
    _drift(tmp_path, "src/a.aa")
    _drift(tmp_path, "src/b.aa")
    write(tmp_path, "src/fresh.aa", f"class Fresh {{}}\n# symbol: {NEW}\n")
    result = search_symbol.create(config)(NEW, detail_level="minimal")
    assert result["reason"] == REASON_OK, result
    assert [r["qname"] for r in result["results"]] == [f"src/fresh.aa::{NEW}"]
    assert result["overlay"] == "worktree"


def test_a_miss_that_read_every_drifted_file_says_no_matches(tmp_path: Path) -> None:
    config = _two_drifted(tmp_path)
    result = search_symbol.create(config)("Zq9", detail_level="minimal")
    assert result["reason"] == REASON_NO_MATCHES, result
    assert result["total_count"] == 0
    assert result["overlay"] == "worktree"
    assert "other_indexed_files_drifted" not in result
    assert "drifted_files_unread" not in result


def test_a_fully_read_miss_with_tokens_answers_the_token_ladder(tmp_path: Path) -> None:
    config = _two_drifted(tmp_path)
    result = search_symbol.create(config)("missingThingName", detail_level="minimal")
    assert result["reason"] == REASON_TOKEN_CANDIDATES, result
    assert result["overlay"] == "worktree"
    assert "other_indexed_files_drifted" not in result


# Today's index_behind key set for this miss, as a literal (501).
INDEX_BEHIND_KEYS = {
    "indexed",
    "results",
    "truncated",
    "reason",
    "total_count",
    "index_root",
    "answered_about_ref",
    "other_indexed_files_drifted",
    "try_instead",
}


def _over_the_cap(tmp_path: Path, extra: int = 3) -> Config:
    names = [f"d{i:02d}" for i in range(OVERLAY_PARSE_CAP + extra)]
    config = _built(tmp_path, names)
    for name in names:
        _drift(tmp_path, f"src/{name}.aa")
    return config


def test_over_the_cap_the_miss_stays_index_behind_and_counts_the_unread(
    tmp_path: Path,
) -> None:
    config = _over_the_cap(tmp_path)
    result = search_symbol.create(config)("Zq9", detail_level="minimal")
    assert result["reason"] == REASON_INDEX_BEHIND, result
    assert result["drifted_files_unread"] == 3
    assert "overlay" not in result
    assert set(result) == INDEX_BEHIND_KEYS | {"drifted_files_unread"}, sorted(result)


def test_rows_found_while_some_files_stay_unread_carry_the_count(tmp_path: Path) -> None:
    names = [f"d{i:02d}" for i in range(OVERLAY_PARSE_CAP + 3)]
    config = _built(tmp_path, names)
    for name in names:
        _drift(tmp_path, f"src/{name}.aa", NEW if name == "d00" else None)
    result = search_symbol.create(config)(NEW, detail_level="minimal")
    assert result["reason"] == REASON_OK, result
    assert [r["qname"] for r in result["results"]] == [f"src/d00.aa::{NEW}"]
    assert result["drifted_files_unread"] == 3
    assert result["overlay"] == "worktree"


def test_an_adapter_failure_keeps_index_behind_with_the_count(tmp_path: Path) -> None:
    config = _built(tmp_path, ["a", "b"])
    _drift(tmp_path, "src/a.aa")
    _drift(tmp_path, "src/b.aa")
    write(tmp_path, "soft-error/bad.aa", "class Bad {}\n")
    result = search_symbol.create(config)("Zq9", detail_level="minimal")
    assert result["reason"] == REASON_INDEX_BEHIND, result
    assert result["drifted_files_unread"] == 1
    assert "overlay" not in result


def test_the_drift_read_is_repeatable_and_writes_nothing(tmp_path: Path) -> None:
    config = _two_drifted(tmp_path)
    before = _dump(config)
    tool = search_symbol.create(config)
    first = tool(NEW, detail_level="minimal")
    second = tool(NEW, detail_level="minimal")
    assert first == second
    assert first["reason"] == REASON_OK
    assert _dump(config) == before
    assert before["files"] and before["nodes"]


def test_a_sweep_labels_only_the_subject_the_drift_answered(tmp_path: Path) -> None:
    config = _two_drifted(tmp_path)
    sweep = search_symbol.create(config)(queries=[NEW, "Thing"], detail_level="minimal")
    by_query = {s["query"]: s for s in sweep["subjects"]}
    assert by_query[NEW]["reason"] == REASON_OK
    assert by_query[NEW]["overlay"] == "worktree"
    assert by_query[NEW]["results"][0]["confidence_tier"] == "HEURISTIC"
    assert "overlay" not in by_query["Thing"]
    assert "overlay" not in sweep
    assert "overlay_root" not in sweep


def test_path_prefix_narrows_what_is_read(tmp_path: Path) -> None:
    names = [f"d{i:02d}" for i in range(OVERLAY_PARSE_CAP + 3)]
    config = _built(tmp_path, names, prefix="far")
    for name in names:
        _drift(tmp_path, f"far/{name}.aa")
    write(tmp_path, "near/x.aa", "class X {}\n")
    write(tmp_path, "near/y.aa", "class Y {}\n")
    unnarrowed = search_symbol.create(config)("Zq9", detail_level="minimal")
    assert unnarrowed["reason"] == REASON_INDEX_BEHIND
    result = search_symbol.create(config)("Zq9", path_prefix="near/", detail_level="minimal")
    assert result["reason"] == REASON_NO_MATCHES, result
    assert "drifted_files_unread" not in result


def test_a_kind_filtered_name_in_the_built_graph_still_says_kind_excluded(
    tmp_path: Path,
) -> None:
    config = _two_drifted(tmp_path, symbol=None)
    result = search_symbol.create(config)("Thing", kind="Method", detail_level="minimal")
    assert result["reason"] == REASON_KIND_EXCLUDED, result
    assert result["kind_excluded"]


def test_a_dot_spelled_name_in_the_built_graph_still_says_separator_normalised(
    tmp_path: Path,
) -> None:
    write(tmp_path, "src/a.aa", "class a {}\n# symbol: run_it\n")
    config = _built(tmp_path, ["b", "c"])
    _drift(tmp_path, "src/b.aa")
    _drift(tmp_path, "src/c.aa")
    result = search_symbol.create(config)("src/a.aa.run_it", detail_level="minimal")
    assert result["reason"] == REASON_SEPARATOR_NORMALISED, result
    assert result["results"]


def test_exclude_tests_drops_a_new_test_symbol(tmp_path: Path) -> None:
    config = _built(tmp_path, ["a", "b"])
    _drift(tmp_path, "src/a.aa")
    _drift(tmp_path, "src/b.aa")
    write(tmp_path, "tests/t.aa", f"class T {{}}\n# symbol: {NEW}\n")
    tool = search_symbol.create(config)
    assert tool(NEW, detail_level="minimal")["reason"] == REASON_OK
    result = tool(NEW, exclude_tests=True, detail_level="minimal")
    assert result["reason"] == REASON_TOKEN_CANDIDATES, result
    assert result["results"] == []


def test_a_near_miss_only_drift_result_says_substring_match(tmp_path: Path) -> None:
    config = _two_drifted(tmp_path, symbol="xxAtlasProbeZq7yy")
    result = search_symbol.create(config)("atlasprobezq7", detail_level="minimal")
    assert result["reason"] == REASON_SUBSTRING_MATCH, result
    assert result["results"]
    assert result["overlay"] == "worktree"


def test_a_caller_in_another_checkout_never_triggers_the_index_checkout_read(
    tmp_path: Path,
) -> None:
    main = tmp_path / "main"
    main.mkdir()
    config = _built(main, ["a", "b"])
    _drift(main, "src/a.aa", NEW)
    _drift(main, "src/b.aa")
    other = tmp_path / "wt"
    _git(main, "worktree", "add", "-q", "-b", "feature", str(other))
    # Imported here so the base fails each test on its answer, not the module on its import.
    from code_atlas.overlay import index_overlay

    with GraphStore(config.db_path) as store:
        assert index_overlay(config, store, other) is None
        assert index_overlay(config, store, None) is not None


def test_drift_rows_page_past_the_limit_without_a_false_absence(tmp_path: Path) -> None:
    config = _built(tmp_path, ["a", "b"])
    _drift(tmp_path, "src/a.aa", NEW)
    _drift(tmp_path, "src/b.aa", NEW)
    tool = search_symbol.create(config)
    pages = [tool(NEW, limit=1, offset=n, detail_level="minimal") for n in (0, 1, 2)]
    assert [[r["qname"] for r in p["results"]] for p in pages] == [
        [f"src/a.aa::{NEW}"],
        [f"src/b.aa::{NEW}"],
        [],
    ]
    assert [p["truncated"] for p in pages] == [True, False, False]
    assert [p["total_count"] for p in pages] == [2, 2, 2]
    assert [p["reason"] for p in pages] == [REASON_OK] * 3
    absent = tool("Zq9", limit=1, offset=1, detail_level="minimal")
    assert absent["reason"] == REASON_NO_MATCHES
    assert absent["total_count"] == 0


def test_exclude_tests_drops_another_checkouts_new_test_symbol(tmp_path: Path) -> None:
    main = tmp_path / "main"
    main.mkdir()
    config = _built(main, ["a", "b"])
    other = tmp_path / "wt"
    _git(main, "worktree", "add", "-q", "-b", "feature", str(other))
    write(other, "tests/t.aa", f"class T {{}}\n# symbol: {NEW}\n")
    tool = search_symbol.create(replace(config, caller_root=other))
    assert [r["file"] for r in tool(NEW, detail_level="minimal")["results"]] == ["tests/t.aa"]
    assert tool(NEW, exclude_tests=True, detail_level="minimal")["results"] == []
