"""Task 525 — an answer names the SQL it could not read, by file and line.

SQL joined with a value nobody can know used to leave no trace: the table named by a variable, the
filter added to a query, the procedure run by name. Each now shows on the answer it may belong to.
"""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from code_atlas.config import Config, load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from code_atlas.tools import find_callers, find_references
from tests.adapter_cli import run_adapter_file
from tests.php_adapter_cli import CLI as PHP_CLI
from tests.php_adapter_cli import ENTRY as PHP_ENTRY
from tests.php_adapter_cli import PHP, needs_php

NODE = shutil.which("node")
SQL_ENTRY = Path(__file__).resolve().parent.parent / "adapters" / "sql" / "index.js"
needs_node = pytest.mark.skipif(NODE is None, reason=f"needs the Node CLI to run {SQL_ENTRY}")

SCHEMA = """CREATE TABLE dbo.Orders (Id int, Total int, PlacedOn date);
GO
CREATE TABLE dbo.Lines (Id int, OrderId int);
GO
CREATE PROCEDURE dbo.InsertOrder AS INSERT INTO dbo.Orders (Id) VALUES (1);
"""
# One statement a line, so a line number names the case.
CASES = {
    "filter": 'return "SELECT o.Total FROM dbo.Orders o WHERE o.Id = 1 $x";',
    "filter_bare": "return 'SELECT o.Total FROM Orders o WHERE o.Id = 1 ' . $x;",
    "columns": 'return "SELECT $x o.PlacedOn FROM dbo.Orders o WHERE o.Id = 1";',
    "joins": 'return "SELECT l.Id FROM dbo.Lines l $x WHERE l.Id = 1";',
    "table": 'return "SELECT Total FROM $x WHERE Id = 1";',
    "foreign": "return 'SELECT Total FROM ' . Elsewhere::ORDERS . ' WHERE Id = 1';",
    "late": "return 'DELETE FROM ' . static::ORDERS . ' WHERE Id = 1';",
    "template": "return sprintf('SELECT Total FROM %s WHERE Id = %d', $x, 1);",
    "assigned": 'return "UPDATE dbo.Orders SET $x WHERE Id = 1";',
    "run": 'return "EXEC $x @Id = 1";',
    "keyed": "$this->db->insertRow($x, []);",
    "value": "return 'SELECT Total FROM dbo.Orders WHERE Id = ' . $x;",
    "listed": "return \"SELECT Total FROM dbo.Orders WHERE Id IN ($x) AND Total LIKE '%$x%'\";",
    "paged": 'return "SELECT TOP $x Total FROM dbo.Orders ORDER BY Total $x";',
    "prose": 'return "Select one from $x";',
    "message": 'return "Update $x settings";',
}
STORE = "<?php\nnamespace Shop;\nclass OrderStore {\n  const ORDERS = 'Orders';\n" + "".join(
    f"  function {name}($x) {{ {body} }}\n" for name, body in CASES.items()
)
RULES = {
    "keyed_calls": [
        {"setter": "insertRow", "key_arg": 1, "kind": "WRITES", "target_template": "dbo.{key}"}
    ]
}


def _line(name: str) -> int:
    return list(CASES).index(name) + 5


def _named(answer: dict[str, object], field: str, file: str = "src/OrderStore.php") -> set[str]:
    rows = answer.get(field, [])
    assert isinstance(rows, list)
    names = list(CASES)
    return {names[line - 5] for row in rows if row["file"] == file for line in row["lines"]}


@pytest.fixture(scope="module")
def shop(tmp_path_factory: pytest.TempPathFactory) -> Config:
    root = tmp_path_factory.mktemp("shop")
    for path, body in (
        ("db/schema.sql", SCHEMA),
        ("src/OrderStore.php", STORE + "}\n"),
        ("rules.json", json.dumps(RULES)),
    ):
        (root / path).parent.mkdir(exist_ok=True)
        (root / path).write_text(body, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    env = {
        "CA_WORKERS": "1",
        "CA_PHP_CMD": shlex.join([str(PHP), str(PHP_ENTRY), "--server"]),
        "CA_SQL_CMD": shlex.join([str(NODE), str(SQL_ENTRY), "--server"]),
        "CA_INDIRECTION_RULES": "rules.json",
    }
    config = load_config(root, env)
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).failed == 0
    return config


@needs_php
def test_the_adapter_marks_what_it_could_not_read(tmp_path: Path) -> None:
    (tmp_path / "a.php").write_text(STORE + "}\n", encoding="utf-8")
    result = json.loads(run_adapter_file(PHP_CLI.entry_argv, "a.php", cwd=tmp_path).stdout)
    marks: dict[str, set[tuple[str, str]]] = {}
    for edge in result["edges"]:
        if edge.get("confidence_tier") == "DYNAMIC" and edge["target_raw"].endswith("(dynamic)"):
            name = list(CASES)[edge["line"] - 5]
            marks.setdefault(name, set()).add((edge["kind"], edge["target_raw"]))
    assert marks == {
        "filter": {("READS", "dbo.Orders::(dynamic)")},
        "filter_bare": {("READS", "Orders::(dynamic)")},
        "columns": {("READS", "dbo.Orders::(dynamic)")},
        "joins": {("READS", "dbo.Lines::(dynamic)"), ("READS", "(dynamic)")},
        "table": {("READS", "(dynamic)")},
        "foreign": {("READS", "(dynamic)")},
        "late": {("DELETES", "(dynamic)")},
        "template": {("READS", "(dynamic)")},
        "assigned": {("WRITES", "dbo.Orders::(dynamic)")},
        "run": {("CALLS", "sql:(dynamic)")},
    }


@needs_php
@needs_node
def test_a_table_answer_names_its_unread_sql(shop: Config) -> None:
    ask = find_references.create(shop)
    reads = ask("dbo.Orders", kinds=["READS"])
    assert _named(reads, "joined_sql_files") == {"filter", "filter_bare", "columns"}
    assert _named(reads, "unknown_table_files") == {"joins", "table", "foreign", "template"}
    writes = ask("dbo.Orders")
    assert _named(writes, "joined_sql_files") == {"assigned"}
    assert _named(writes, "unknown_table_files") == {"late", "keyed"}
    assert "unlinked_writes_count" not in writes  # unread text is not a use that failed to link


@needs_php
@needs_node
def test_a_column_answer_names_the_same(shop: Config) -> None:
    column = find_references.create(shop)("dbo.Orders::PlacedOn", kinds=["READS"])
    assert _named(column, "joined_sql_files") == {"filter", "filter_bare", "columns"}
    assert _named(column, "unknown_table_files") == {"joins", "table", "foreign", "template"}


@needs_php
@needs_node
def test_a_procedure_answer_names_calls_by_value(shop: Config) -> None:
    for tool in (find_callers, find_references):
        assert _named(tool.create(shop)("dbo.InsertOrder"), "unknown_procedure_files") == {"run"}
    # The host's own functions are not procedures.
    assert "unknown_procedure_files" not in find_callers.create(shop)("\\Shop\\OrderStore::run")


@needs_php
@needs_node
def test_a_list_is_narrowed_by_path_and_cut_with_its_count(shop: Config) -> None:
    ask = find_references.create(shop)
    assert "unknown_table_files" not in ask("dbo.Orders", kinds=["READS"], path_prefix="db/")


def test_a_cut_list_says_how_many_files_there_are() -> None:
    from code_atlas.tools.unread_sql import named

    places = [("s", "b.php", 2), ("s", "a.php", 9), ("s", "a.php", 3), ("t", None, 1)]
    assert named("joined_sql_files", places, 1) == {
        "joined_sql_files": [{"file": "a.php", "lines": [3, 9]}],
        "joined_sql_file_count": 3,
    }
    assert named("joined_sql_files", places, 3)["joined_sql_files"] == [
        {"file": "a.php", "lines": [3, 9]},
        {"file": "b.php", "lines": [2]},
        {"source": "t", "lines": [1]},
    ]
    assert named("joined_sql_files", [], 3) == {}


@needs_php
@needs_node
def test_a_table_answer_names_the_files_behind_its_unlinked_count(tmp_path: Path) -> None:
    (tmp_path / "db").mkdir()
    two = SCHEMA + "GO\nCREATE TABLE sales.Orders (Id int);\n"
    (tmp_path / "db" / "schema.sql").write_text(two, encoding="utf-8")
    body = "<?php\nfunction a() { return 'SELECT Id FROM Orders WHERE Id = 1'; }\n"
    (tmp_path / "a.php").write_text(body, encoding="utf-8")
    env = {
        "CA_WORKERS": "1",
        "CA_PHP_CMD": shlex.join([str(PHP), str(PHP_ENTRY), "--server"]),
        "CA_SQL_CMD": shlex.join([str(NODE), str(SQL_ENTRY), "--server"]),
    }
    config = load_config(tmp_path, env)
    with GraphStore(config.db_path) as store:
        full_build(config, store)
    answer = find_references.create(config)("dbo.Orders", kinds=["READS"])
    assert answer["unlinked_reads_files"] == [{"file": "a.php", "lines": [2]}]
