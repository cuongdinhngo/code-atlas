"""Task 526 — a column named without an alias inside a subquery is read by that subquery's table."""

from __future__ import annotations

import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from code_atlas.config import Config, load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from code_atlas.tools import find_references
from tests.php_adapter_cli import ENTRY as PHP_ENTRY
from tests.php_adapter_cli import PHP, needs_php

NODE = shutil.which("node")
SQL_ENTRY = Path(__file__).resolve().parent.parent / "adapters" / "sql" / "index.js"
needs_node = pytest.mark.skipif(NODE is None, reason=f"needs the Node CLI to run {SQL_ENTRY}")

SCHEMA = """CREATE TABLE dbo.Orders (Id int, CustomerId int, PlacedOn date, Total money);
GO
CREATE TABLE dbo.Customers (Id int, Name nvarchar(50), Region int);
GO
CREATE PROCEDURE dbo.LateNames AS
SELECT Name FROM dbo.Customers WHERE EXISTS (SELECT 1 FROM dbo.Orders WHERE PlacedOn > 1);
GO
CREATE PROCEDURE dbo.CloseRegion AS
UPDATE dbo.Customers SET Region = 0 WHERE Id IN (SELECT CustomerId FROM dbo.Orders WHERE Total = 0);
GO
CREATE VIEW dbo.EveryDate AS
WITH recent AS (SELECT o.PlacedOn FROM dbo.Orders o)
SELECT c.Region FROM dbo.Customers c UNION ALL SELECT o.* FROM recent o;
GO
"""
CASES = {
    "applied": "SELECT c.Name FROM dbo.Customers c OUTER APPLY "
    "(SELECT TOP 1 Total, PlacedOn FROM Orders WHERE CustomerId = c.Id ORDER BY PlacedOn DESC) o",
    "exists": "SELECT Name FROM dbo.Customers WHERE EXISTS "
    "(SELECT 1 FROM dbo.Orders WHERE PlacedOn > 1)",
    "derived": "SELECT c.Name FROM dbo.Customers c JOIN "
    "(SELECT Total, CustomerId FROM dbo.Orders WHERE (PlacedOn > 1)) o ON o.CustomerId = c.Id",
    "outer_name": "SELECT Id FROM dbo.Customers WHERE EXISTS "
    "(SELECT 1 FROM dbo.Orders WHERE CustomerId = Region)",
    "two_tables": "SELECT 1 FROM dbo.Customers x WHERE x.Id IN "
    "(SELECT CustomerId FROM dbo.Orders o JOIN dbo.Customers c ON o.CustomerId = c.Id "
    "WHERE PlacedOn > 1)",
    "star": "SELECT Name FROM dbo.Customers WHERE Id IN (SELECT * FROM dbo.Orders)",
}


@pytest.fixture(scope="module")
def shop(tmp_path_factory: pytest.TempPathFactory) -> Config:
    root = tmp_path_factory.mktemp("shop")
    (root / "db").mkdir()
    (root / "db" / "schema.sql").write_text(SCHEMA, encoding="utf-8")
    methods = "".join(
        f'  function {name}($db) {{ return $db->query("{sql}"); }}\n' for name, sql in CASES.items()
    )
    (root / "a.php").write_text(f"<?php\nnamespace Shop;\nclass Q {{\n{methods}}}\n")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    env = {
        "CA_WORKERS": "1",
        "CA_PHP_CMD": shlex.join([str(PHP), str(PHP_ENTRY), "--server"]),
        "CA_SQL_CMD": shlex.join([str(NODE), str(SQL_ENTRY), "--server"]),
    }
    config = load_config(root, env)
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).failed == 0
    return config


def _answer(config: Config, column: str) -> tuple[set[str], set[str]]:
    """The methods that read ``column``, and those named as not known to."""
    answer = find_references.create(config)(column, kinds=["READS"])
    rows = answer["results"]
    unread = answer.get("column_reads_unknown_files", [])
    assert isinstance(rows, list) and isinstance(unread, list)
    names = list(CASES)
    return (
        {str(row["qname"]).rsplit("::", 1)[-1] for row in rows},
        {names[line - 4] for row in unread for line in row["lines"]},
    )


@needs_php
@needs_node
def test_a_bare_column_belongs_to_the_one_table_of_its_query(shop: Config) -> None:
    readers, unread = _answer(shop, "dbo.Orders::PlacedOn")
    assert readers == {"applied", "exists", "derived", "dbo.LateNames", "dbo.EveryDate"}
    # Beside a second table the owner is not known, and a star names no column: both are named.
    assert unread == {"star"}
    assert _answer(shop, "dbo.Orders::Total")[0] == {"applied", "derived", "dbo.CloseRegion"}


@needs_php
@needs_node
def test_the_outer_query_keeps_its_own_bare_columns(shop: Config) -> None:
    named = {"applied", "exists", "derived", "star"}
    assert _answer(shop, "dbo.Customers::Name")[0] == {*named, "dbo.LateNames"}


@needs_php
@needs_node
def test_a_name_the_inner_table_lacks_is_not_linked(shop: Config) -> None:
    assert _answer(shop, "dbo.Customers::Region")[0] == {"dbo.EveryDate"}  # never `outer_name`
    assert "outer_name" in _answer(shop, "dbo.Orders::CustomerId")[0]
