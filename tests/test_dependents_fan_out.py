"""Task 498 — an incremental re-parses a dependent only when what it links to can move.

A dependent is a file whose resolved edge targets a qname of a changed file. Re-parsing every one
made a 10-file pull re-parse ~1,700 files on the PHP anchor. An edit that leaves the changed
file's resolve surface equal links every dependent's edges exactly as before, so it re-parses
none; every other edit re-parses them as before. Delta == full build (R4.2) holds for each.
"""

from __future__ import annotations

from pathlib import Path

from code_atlas import gitutil
from code_atlas.config import load_config
from code_atlas.indexer import full_build, incremental_update
from code_atlas.store import LAST_COMMIT_KEY, GraphStore
from tests.test_incremental import committed, config_for, fake_env, snapshot
from tests.test_resolver import edge, node, seed_file

CORE = "lib/core.aa"


def _users(count: int, target: str) -> dict[str, str]:
    return {f"use/u{index:04d}.aa": f"# calls: {target}\n" for index in range(count)}


def _edit(root: Path, files: dict[str, str], gone: tuple[str, ...] = ()) -> tuple[int, bool]:
    """Build, commit the edit, run one incremental: (files re-parsed, delta == full build)."""
    config = config_for(root)
    with GraphStore(config.db_path) as store:
        full_build(config, store)
        last = store.get_meta(LAST_COMMIT_KEY)
        linked = store._conn.execute(
            "SELECT COUNT(*) FROM edges WHERE kind = 'CALLS' AND target_qname IS NOT NULL"
        ).fetchone()[0]
    assert last is not None
    assert linked, "fixture is inert: no user call is linked"
    for path in gone:
        (root / path).unlink()
    committed(root, files, message="edit")
    changed = gitutil.changed_paths(root, last)
    with GraphStore(config.db_path) as store:
        report = incremental_update(config, store, changed)
        after = snapshot(store)
    fresh = config_for(root, "fresh.db")
    with GraphStore(fresh.db_path) as store:
        full_build(fresh, store)
        return report.files, after == snapshot(store)


def test_a_body_edit_to_a_file_a_thousand_files_depend_on_re_parses_it_alone(
    tmp_path: Path,
) -> None:
    """Proving (AC1): only ``body_hash`` moves, so no dependent is re-parsed."""
    committed(tmp_path, {CORE: "# body: one\n", **_users(1000, f"{CORE}::Thing")})
    parsed, same = _edit(tmp_path, {CORE: "# body: two\n"})
    assert parsed == 1
    assert same


def test_a_re_signed_target_re_parses_its_dependents(tmp_path: Path) -> None:
    """AC1: a declared type is read by the resolve, so its dependents follow."""
    committed(tmp_path, {CORE: "# type: One\n", **_users(3, f"{CORE}::Thing")})
    parsed, same = _edit(tmp_path, {CORE: "# type: Two\n"})
    assert parsed == 4
    assert same


def test_a_removed_target_re_parses_its_dependents(tmp_path: Path) -> None:
    """AC1/AC2: the edges into a removed qname unlink, as a full build leaves them."""
    committed(tmp_path, {CORE: "# symbol: helper\n", **_users(3, f"{CORE}::helper")})
    parsed, same = _edit(tmp_path, {CORE: "\n"})
    assert parsed == 4
    assert same


def test_a_renamed_target_re_parses_its_dependents(tmp_path: Path) -> None:
    """AC1/AC2: a rename is a removal and an addition; the dependents re-link as a full build."""
    committed(tmp_path, {CORE: "# symbol: helper\n", **_users(3, f"{CORE}::helper")})
    parsed, same = _edit(tmp_path, {CORE: "# symbol: assist\n"})
    assert parsed == 4
    assert same


def test_a_deleted_target_file_re_parses_its_dependents(tmp_path: Path) -> None:
    """AC2: a path that left the tree takes its qnames with it."""
    committed(tmp_path, {CORE: "# body: one\n", **_users(3, f"{CORE}::Thing")})
    parsed, same = _edit(tmp_path, {}, gone=(CORE,))
    assert parsed == 3
    assert same


def test_the_surface_ignores_lines_and_body_hash_and_reads_hierarchy(tmp_path: Path) -> None:
    """The surface is what a resolve reads of a file: not its lines, not its body hash."""
    from code_atlas.resolver import target_surface  # here, so the base code fails per test

    path = "a.aa"
    base = {**node("Class", "A", "\\A", path), "extra": {"type": "T", "body_hash": "1"}}
    with GraphStore(tmp_path / "graph.db") as store:
        seed_file(store, path, [base], [edge("EXTENDS", "\\A", "\\B", path)])
        before = target_surface(store, [path])
        seed_file(
            store,
            path,
            [{**base, "line_start": 9, "extra": {"type": "T", "body_hash": "2"}}],
            [{**edge("EXTENDS", "\\A", "\\B", path), "line": 9}],
        )
        assert target_surface(store, [path]) == before
        seed_file(store, path, [base], [edge("EXTENDS", "\\A", "\\C", path)])
        assert target_surface(store, [path]) != before


def test_followers_parse_after_the_shared_adapter_died_in_the_first_wave(tmp_path: Path) -> None:
    """Review F1: a crash in wave 1 stops the announced adapter; wave 2 starts its own."""
    committed(tmp_path, {CORE: "# symbol: helper\n", **_users(3, f"{CORE}::helper")})
    env = {**fake_env(workers=1), "CA_DB_PATH": str(tmp_path / ".code-atlas" / "graph.db")}
    config = load_config(tmp_path, env)
    with GraphStore(config.db_path) as store:
        full_build(config, store)
        last = store.get_meta(LAST_COMMIT_KEY)
    assert last is not None
    committed(tmp_path, {"die/x.aa": "x\n", CORE: "\n"}, message="edit")
    with GraphStore(config.db_path) as store:
        report = incremental_update(config, store, gitutil.changed_paths(tmp_path, last))
        after = snapshot(store)
    assert (report.files, report.failed) == (5, 1)
    fresh = config_for(tmp_path, "fresh.db")
    with GraphStore(fresh.db_path) as store:
        full_build(fresh, store)
        assert snapshot(store) == after
