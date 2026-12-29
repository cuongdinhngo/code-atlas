"""Task 524 — a table named by a class constant or a static property is read as its name.

``insertRow(self::ORDERS, $row)`` and ``'SELECT … FROM ' . self::ORDERS`` named no table, so the
method was missing from the table's writers and readers. The value is used only when this file
settles it: a late-bound, reassigned or foreign one stays without a name.
"""

from __future__ import annotations

import json
import shlex
import shutil
from pathlib import Path

import pytest

from code_atlas.config import load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from code_atlas.tools import find_references
from tests.adapter_cli import run_adapter_file
from tests.php_adapter_cli import CLI as PHP_CLI
from tests.php_adapter_cli import ENTRY as PHP_ENTRY
from tests.php_adapter_cli import PHP, needs_php

NODE = shutil.which("node")
SQL_ENTRY = Path(__file__).resolve().parent.parent / "adapters" / "sql" / "index.js"

STORE = """<?php
namespace Shop;
class Base { const PARENT_TABLE = 'Clients'; }
class OrderStore extends Base
{
    const ORDERS = 'Orders';
    const FULL = 'dbo.' . self::ORDERS;
    private static $lines = 'Lines';
    private static $moved = 'Orders';
    function write($row) { $this->db->insertRow(self::ORDERS, $row); }
    function named($row) { $this->db->insertRow(row: $row, table: self::ORDERS); }
    function prop($row) { $this->db->insertRow(self::$lines, $row); }
    function inherited($row) { $this->db->insertRow(self::PARENT_TABLE, $row); }
    function read() { return 'SELECT Total FROM ' . self::ORDERS . ' WHERE Id = 1'; }
    function full() { return 'SELECT o.Total FROM ' . self::FULL . ' o WHERE o.Id = ' . $this->id; }
    function drop() { return "DELETE FROM dbo." . self::ORDERS . " WHERE Id = {$this->id}"; }
    function lines() {
        return 'SELECT o.Id, l.Qty '
            . 'FROM dbo.Orders o '
            . 'JOIN ' . self::$lines . ' l ON l.OrderId = o.Id';
    }
    function both() {
        return 'INSERT INTO dbo.Lines (Id) '
            . 'SELECT Id FROM dbo.Orders';
    }
    function change() { self::$moved = 'Lines'; }
    function reassigned($row) { $this->db->insertRow(self::$moved, $row); }
    function late($row) { $this->db->insertRow(static::ORDERS, $row); }
    function foreign($row) { $this->db->insertRow(Elsewhere::ORDERS, $row); }
    function foreignSql() { return 'SELECT Total FROM ' . Elsewhere::ORDERS . ' WHERE Id = 1'; }
}
"""
SCHEMA = """CREATE TABLE dbo.Orders (Id int, Total int);
GO
CREATE TABLE dbo.Lines (Id int, OrderId int, Qty int);
GO
CREATE TABLE dbo.Clients (Id int);
"""
RULES = {
    "keyed_calls": [
        {
            "setter": "insertRow",
            "key_arg": 1,
            "key_kw": "table",
            "kind": "WRITES",
            "target_template": "dbo.{key}",
        }
    ]
}


@needs_php
def test_joined_sql_is_read_through_a_constant(tmp_path: Path) -> None:
    (tmp_path / "a.php").write_text(STORE, encoding="utf-8")
    done = run_adapter_file(PHP_CLI.entry_argv, "a.php", cwd=tmp_path)
    result = json.loads(done.stdout)
    assert result["ok"], result
    rows: dict[str, list[tuple[str, str]]] = {}
    lines: dict[str, set[int]] = {}
    for edge in result["edges"]:
        if edge["kind"] in ("READS", "WRITES", "DELETES"):
            method = edge["source_qname"].split("::")[-1]
            rows.setdefault(method, []).append((edge["kind"], edge["target_raw"]))
            lines.setdefault(method, set()).add(edge["line"])
    assert rows == {
        "read": [("READS", "Orders"), ("READS", "Orders::Total"), ("READS", "Orders::Id")],
        "full": [
            ("READS", "dbo.Orders"),
            ("READS", "dbo.Orders::Total"),
            ("READS", "dbo.Orders::Id"),
        ],
        "drop": [("DELETES", "dbo.Orders")],
        "lines": [
            ("READS", "dbo.Orders"),
            ("READS", "dbo.Orders::Id"),
            ("READS", "Lines"),
            ("READS", "Lines::Qty"),
            ("READS", "Lines::OrderId"),
        ],
        # A later literal that is a statement of its own is still read, once, on its own line.
        "both": [("WRITES", "dbo.Lines"), ("READS", "dbo.Orders"), ("READS", "dbo.Orders::Id")],
        "foreignSql": [("READS", "(dynamic)")],  # another class's constant: unknown here (525)
    }
    first = STORE.split("\n").index("        return 'SELECT o.Id, l.Qty '") + 1
    assert lines["lines"] == {first}


@needs_php
@pytest.mark.skipif(NODE is None, reason=f"needs the Node CLI to run {SQL_ENTRY}")
def test_a_keyed_write_takes_its_table_from_a_constant(tmp_path: Path) -> None:
    (tmp_path / "db").mkdir()
    (tmp_path / "db" / "schema.sql").write_text(SCHEMA, encoding="utf-8")
    (tmp_path / "a.php").write_text(STORE, encoding="utf-8")
    (tmp_path / "rules.json").write_text(json.dumps(RULES), encoding="utf-8")
    env = {
        "CA_WORKERS": "1",
        "CA_PHP_CMD": shlex.join([str(PHP), str(PHP_ENTRY), "--server"]),
        "CA_SQL_CMD": shlex.join([str(NODE), str(SQL_ENTRY), "--server"]),
        "CA_INDIRECTION_RULES": "rules.json",
    }
    config = load_config(tmp_path, env)
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).failed == 0
    found = {
        (str(hit["qname"]).split("::")[-1], table)
        for table in ("dbo.Orders", "dbo.Lines", "dbo.Clients")
        for hit in find_references.create(config)(table)["results"]
        if hit["kind"] == "WRITES"
    }
    assert found == {
        ("write", "dbo.Orders"),
        ("named", "dbo.Orders"),
        ("prop", "dbo.Lines"),
        ("inherited", "dbo.Clients"),
        ("both", "dbo.Lines"),
    }
