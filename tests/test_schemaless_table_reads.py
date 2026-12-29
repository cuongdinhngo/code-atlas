"""Task 522 — a table or view read without its schema links when exactly one schema has it."""

from __future__ import annotations

import json
import shlex
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from code_atlas.config import Config, load_config
from code_atlas.indexer import full_build, incremental_update
from code_atlas.store import GraphStore
from code_atlas.tools import find_references
from tests.adapter_cli import run_adapter_file

REPO = Path(__file__).resolve().parent.parent
PHP_ENTRY = REPO / "adapters" / "php" / "index.php"
SQL_ENTRY = REPO / "adapters" / "sql" / "index.js"
PHP = shutil.which("php")
NODE = shutil.which("node")
needs_adapters = pytest.mark.skipif(
    PHP is None or NODE is None or not (PHP_ENTRY.parent / "vendor" / "autoload.php").is_file(),
    reason="needs php+composer vendor and node for the SQL adapter",
)

SCHEMA = """CREATE TABLE dbo.Orders (Id int, Total money);
GO
CREATE TABLE dbo.Notes (Id int);
GO
CREATE TABLE audit.Notes (Id int);
GO
CREATE VIEW dbo.vOpen AS SELECT o.Id FROM Orders o;
GO
CREATE PROCEDURE dbo.pList AS
  SELECT v.Id FROM vOpen v JOIN Notes n ON n.Id = v.Id;
GO
"""
REPO_PHP = """<?php
namespace Shop;
class OrderRepo
{
    public function all($db) { return $db->query('SELECT o.Id FROM orders o WHERE o.Id > 1'); }
    public function open($db) { return $db->query('SELECT v.Id FROM vOpen v WHERE v.Id > 1'); }
    public function notes($db) { return $db->query('SELECT n.Id FROM Notes n WHERE n.Id > 1'); }
    public function old($db) { return $db->query('SELECT COUNT(*) FROM Archive.dbo.Orders'); }
    public function wrong($db) { return $db->query('SELECT COUNT(*) FROM sales.Orders'); }
    public function late($db) { return $db->query('SELECT Code FROM Coupons WHERE Code > 1'); }
}
"""
SOURCES = {"db/schema.sql": SCHEMA, "src/OrderRepo.php": REPO_PHP}


def _config(root: Path, sources: dict[str, str]) -> Config:
    for path, body in sources.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(body, encoding="utf-8")
    env = {
        "CA_WORKERS": "1",
        "CA_PHP_CMD": shlex.join([str(PHP), str(PHP_ENTRY), "--server"]),
        "CA_SQL_CMD": shlex.join([str(NODE), str(SQL_ENTRY), "--server"]),
    }
    return load_config(root, env)


def _full(root: Path, sources: dict[str, str]) -> Config:
    config = _config(root, sources)
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).failed == 0
    return config


def _reads(config: Config) -> set[tuple[str, str, str, str]]:
    with closing(sqlite3.connect(config.db_path)) as db:
        return {
            (str(source), str(raw), str(target), str(tier))
            for source, raw, target, tier in db.execute(
                "SELECT source_qname, target_raw, target_qname, confidence_tier"
                " FROM edges WHERE kind = 'READS'"
            )
        }


@needs_adapters
def test_a_bare_name_links_to_the_one_table_or_view(tmp_path: Path) -> None:
    rows = _reads(_full(tmp_path, SOURCES))
    assert ("\\Shop\\OrderRepo::all", "orders", "dbo.Orders", "HEURISTIC") in rows
    assert ("\\Shop\\OrderRepo::open", "vOpen", "dbo.vOpen", "HEURISTIC") in rows
    assert ("dbo.vOpen", "Orders", "dbo.Orders", "RESOLVED") in rows
    assert ("dbo.pList", "vOpen", "dbo.vOpen", "RESOLVED") in rows


@needs_adapters
def test_two_schemas_another_schema_or_another_database_stay_unlinked(tmp_path: Path) -> None:
    config = _full(tmp_path, SOURCES)
    tables = {(raw, to) for _, raw, to, _ in _reads(config) if "::" not in raw}
    assert {("Notes", "None"), ("Archive.dbo.Orders", "None"), ("sales.Orders", "None")} <= tables
    answer = find_references.create(config)("dbo.Orders", kinds=["READS"])
    hits = answer["results"]
    assert isinstance(hits, list)
    assert {hit["qname"] for hit in hits} == {"\\Shop\\OrderRepo::all", "dbo.vOpen"}
    assert answer["unlinked_reads_count"] == 2  # the two other copies


@needs_adapters
@pytest.mark.parametrize(
    "body",
    [
        "CREATE TABLE sales.Orders (Id int);\nGO\n",
        "CREATE VIEW audit.vOpen AS SELECT 1 AS Id;\nGO\n",
        "CREATE TABLE dbo.Coupons (Code int);\nGO\n",
    ],
)
def test_an_incremental_build_agrees_with_a_full_one(tmp_path: Path, body: str) -> None:
    alone = _reads(_full(tmp_path / "alone", SOURCES))
    beside = _reads(_full(tmp_path / "beside", {**SOURCES, "db/more.sql": body}))
    assert alone != beside
    config = _full(tmp_path / "moving", SOURCES)

    _config(tmp_path / "moving", {"db/more.sql": body})
    with GraphStore(config.db_path) as store:
        incremental_update(config, store, ["db/more.sql"])
    assert _reads(config) == beside

    (tmp_path / "moving" / "db/more.sql").unlink()
    with GraphStore(config.db_path) as store:
        incremental_update(config, store, ["db/more.sql"])
    assert _reads(config) == alone


@pytest.mark.skipif(NODE is None, reason="needs node for the SQL adapter")
def test_a_cte_and_a_deletes_alias_are_not_tables(tmp_path: Path) -> None:
    (tmp_path / "p.sql").write_text(
        "CREATE PROCEDURE dbo.p AS\nBEGIN\n"
        "WITH Orders AS\n(\n  SELECT Id FROM dbo.Raw\n), Recent (Id) AS (\n"
        "  SELECT Id FROM Orders\n)\n"
        "UPDATE t SET t.Id = r.Id FROM dbo.Target t JOIN Recent r ON r.Id = t.Id;\n"
        "DELETE FROM Notes FROM dbo.Drafts Notes WHERE Notes.Id = 1;\n"
        "END\nGO\n"
        "CREATE PROCEDURE dbo.q AS\nSELECT Id FROM Orders;\nGO\n",
        encoding="utf-8",
    )
    done = run_adapter_file([str(NODE), str(SQL_ENTRY)], "p.sql", cwd=tmp_path)
    edges = json.loads(done.stdout)["edges"]
    tables = {
        (e["source_qname"], e["target_raw"])
        for e in edges
        if e["kind"] == "READS" and "::" not in e["target_raw"]
    }
    assert tables == {("dbo.p", "dbo.Raw"), ("dbo.q", "Orders")}
    assert [e["target_raw"] for e in edges if e["kind"] == "DELETES"] == ["dbo.Drafts"]
