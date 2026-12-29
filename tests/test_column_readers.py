"""Task 410 — `READS` onto a `Table::Column`: who reads this column, and what could not be told."""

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
from code_atlas.tools import find_references
from tests.adapter_cli import run_adapter_file

REPO = Path(__file__).resolve().parent.parent
PHP_ENTRY = REPO / "adapters" / "php" / "index.php"
PHP_AUTOLOAD = REPO / "adapters" / "php" / "vendor" / "autoload.php"
SQL_ENTRY = REPO / "adapters" / "sql" / "index.js"
PHP = shutil.which("php")
NODE = shutil.which("node")
needs_adapters = pytest.mark.skipif(
    PHP is None or NODE is None or not PHP_AUTOLOAD.is_file(),
    reason="needs php+composer vendor and node for the SQL adapter",
)

SCHEMA = """CREATE TABLE dbo.T (Id int, Flag bit, Other int, Name nvarchar(10));
GO
CREATE VIEW dbo.vFlags AS SELECT t.Flag, t.Id FROM dbo.T t;
GO
CREATE PROCEDURE dbo.pFlag AS
BEGIN
  SELECT Id, Name FROM dbo.T WHERE Flag = 1 AND Name <> 'Flag' ORDER BY Id;
END
GO
CREATE PROCEDURE dbo.pOther AS
  SELECT a.Other FROM dbo.T a JOIN dbo.U u ON a.Id = u.TId WHERE Flag = 0;
GO
CREATE PROCEDURE dbo.pStar AS
  SELECT * FROM dbo.T WHERE Other > 1;
GO
CREATE PROCEDURE dbo.pWrite AS
  INSERT INTO dbo.T (Flag) SELECT Flag FROM dbo.Staging;
GO
"""
PAGE = """<?php
namespace App;

class Tiles
{
    public function load($db): array
    {
        return $db->query("SELECT Flag FROM dbo.T WHERE Id = ?");
    }
}
"""


def _built(root: Path) -> Config:
    _write(root / "db" / "schema.sql", SCHEMA)
    _write(root / "src" / "Tiles.php", PAGE)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    config = load_config(
        root,
        {
            "CA_WORKERS": "2",
            "CA_PHP_CMD": shlex.join([str(PHP), str(PHP_ENTRY), "--server"]),
            "CA_SQL_CMD": shlex.join([str(NODE), str(SQL_ENTRY), "--server"]),
        },
    )
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).failed == 0
    return config


def _write(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def _readers(answer: dict[str, object]) -> dict[str, str]:
    rows = answer["results"]
    assert isinstance(rows, list)
    return {str(row["qname"]): str(row["confidence_tier"]) for row in rows}


@needs_adapters
def test_ac1_ac2_a_column_lists_the_statements_that_read_it(tmp_path: Path) -> None:
    answer = find_references.create(_built(tmp_path))("dbo.T::Flag", kinds=["READS"])
    readers = _readers(answer)
    assert readers == {
        "dbo.vFlags": "RESOLVED",
        "dbo.pFlag": "RESOLVED",
        "\\App\\Tiles::load": "HEURISTIC",
    }, answer
    assert "kinds_ignored" not in answer
    # `pOther` names `Flag` bare beside two sources: not attributed (W2), nor counted unknown,
    # since the statement named other columns of the table.
    assert "dbo.pOther" not in readers


@needs_adapters
def test_ac3_select_star_is_counted_not_listed(tmp_path: Path) -> None:
    answer = find_references.create(_built(tmp_path))("dbo.T::Other", kinds=["READS"])
    assert set(_readers(answer)) == {"dbo.pOther"}
    assert answer["column_reads_unknown"] == 1  # `pStar`: `select *` names no column


@needs_adapters
def test_ac4_the_table_answer_folds_columns_into_one_row_per_statement(tmp_path: Path) -> None:
    answer = find_references.create(_built(tmp_path))("dbo.T", kinds=["READS"])
    rows = answer["results"]
    assert isinstance(rows, list)
    by_reader = {str(row["qname"]): row for row in rows}
    assert set(by_reader) == {
        "dbo.vFlags", "dbo.pFlag", "dbo.pOther", "dbo.pStar", "\\App\\Tiles::load"
    }
    assert answer["total_count"] == len(rows) == 5
    assert sorted(by_reader["dbo.vFlags"]["columns"]) == ["Flag", "Id"]
    assert "columns" not in by_reader["dbo.pStar"]


@needs_adapters
def test_a_written_table_and_a_string_literal_are_not_read_columns(tmp_path: Path) -> None:
    config = _built(tmp_path)
    flag = find_references.create(config)("dbo.T::Flag", kinds=["READS"])
    # `INSERT INTO dbo.T (Flag) SELECT Flag FROM dbo.Staging` reads Staging, not T's Flag;
    # `Name <> 'Flag'` compares to a literal.
    assert "dbo.pWrite" not in _readers(flag)
    name = find_references.create(config)("dbo.T::Name", kinds=["READS"])
    assert set(_readers(name)) == {"dbo.pFlag"}


@needs_adapters
def test_the_default_column_answer_is_still_its_writers(tmp_path: Path) -> None:
    answer = find_references.create(_built(tmp_path))("dbo.T::Flag")
    assert set(_readers(answer)) == {"dbo.pWrite"}
    assert "column_reads_unknown" not in answer


@needs_adapters
def test_review_names_a_keyword_list_would_drop_and_aliases_it_would_misread(
    tmp_path: Path,
) -> None:
    """410 review (challenger F1, F2, F5, F8): bind by place, never guess across scopes."""
    body = """CREATE PROCEDURE dbo.pDates AS
  SELECT Year, Path FROM dbo.S WHERE Day = 1 AND Rows > 2;
GO
CREATE PROCEDURE dbo.pReused AS
  SELECT a.Id FROM dbo.T a WHERE EXISTS (SELECT 1 FROM dbo.U a WHERE a.Flag = 1);
GO
CREATE PROCEDURE dbo.pAliases AS
  SELECT ROW_NUMBER() OVER (ORDER BY Id) rn, Other g, 1.5e3 FROM dbo.T;
GO
CREATE TRIGGER dbo.trT ON dbo.T AFTER UPDATE AS
  SELECT Name FROM inserted i JOIN dbo.T t ON t.Id = i.Id;
GO
CREATE PROCEDURE dbo.pSelf AS
  SELECT Status FROM dbo.Status WHERE DATEDIFF(day, Created, GETDATE()) > 1;
GO
"""
    _write(tmp_path / "db" / "more.sql", body)
    done = run_adapter_file([str(NODE), str(SQL_ENTRY)], "db/more.sql", cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    reads = {
        (edge["source_qname"], edge["target_raw"])
        for edge in json.loads(done.stdout)["edges"]
        if edge["kind"] == "READS" and "::" in edge["target_raw"]
    }
    assert reads == {
        # `a` is `T` in the outer query and `U` in the inner one, so each binds in its own (526).
        ("dbo.pReused", "dbo.T::Id"),
        ("dbo.pReused", "dbo.U::Flag"),
        ("dbo.pDates", "dbo.S::Year"),
        ("dbo.pDates", "dbo.S::Path"),
        ("dbo.pDates", "dbo.S::Day"),
        ("dbo.pDates", "dbo.S::Rows"),
        ("dbo.pAliases", "dbo.T::Id"),
        ("dbo.pAliases", "dbo.T::Other"),
        # `inserted` is a second item, so the trigger's bare `Name` binds to neither.
        ("dbo.trT", "dbo.T::Id"),
        ("dbo.pSelf", "dbo.Status::Status"),
        ("dbo.pSelf", "dbo.Status::Created"),
    }, reads


@needs_adapters
def test_a_column_read_in_another_case_links_to_the_declared_column(tmp_path: Path) -> None:
    """410 PR review: T-SQL names are case-insensitive, so `t.id` reads the declared `T::Id`."""
    body = "CREATE PROCEDURE dbo.pMixed AS\n  SELECT t.id FROM dbo.t t;\nGO\n"
    _write(tmp_path / "db" / "mixed.sql", body)
    answer = find_references.create(_built(tmp_path))("dbo.T::Id", kinds=["READS"])
    assert _readers(answer).get("dbo.pMixed") == "RESOLVED", answer


@needs_adapters
def test_aliases_types_collations_and_prefixes_are_never_columns(tmp_path: Path) -> None:
    """410 PR review: an ORDER BY alias, `x = expr`, a CONVERT type, a collation, an INDEX hint
    and `N'…'` read no column; `TOP (@n)` and a Unicode name still do."""
    body = """CREATE PROCEDURE dbo.pReview AS
  SELECT Id, Name AS Label, Lbl = Other, CONVERT(int, Flag) FROM dbo.T WITH (INDEX(ix_t), NOLOCK)
  WHERE Name = N'x' COLLATE Latin1_General_CI_AS ORDER BY Label, Lbl;
GO
CREATE PROCEDURE dbo.pTop AS
  SELECT TOP (@n) Số FROM dbo.T;
GO
"""
    _write(tmp_path / "db" / "review.sql", body)
    done = run_adapter_file([str(NODE), str(SQL_ENTRY)], "db/review.sql", cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    reads = {
        (edge["source_qname"], edge["target_raw"])
        for edge in json.loads(done.stdout)["edges"]
        if edge["kind"] == "READS" and "::" in edge["target_raw"]
    }
    assert reads == {
        ("dbo.pReview", "dbo.T::Id"),
        ("dbo.pReview", "dbo.T::Name"),
        ("dbo.pReview", "dbo.T::Other"),
        ("dbo.pReview", "dbo.T::Flag"),
        ("dbo.pTop", "dbo.T::Số"),
    }, reads


# 520: the readers a host string holds past its first FROM, and the ones nothing can bind.
ORDERS = """CREATE TABLE dbo.Orders (Id int, PlacedOn datetime, Total int);
GO
CREATE TABLE dbo.Lines (Id int, OrderId int, PlacedOn datetime);
GO
CREATE PROCEDURE dbo.pTouch AS
  INSERT INTO dbo.Orders (PlacedOn) VALUES (GETDATE());
GO
CREATE PROCEDURE dbo.pAll AS
  SELECT * FROM dbo.Orders;
GO
"""
REPORT = """<?php
namespace App;

class Report
{
    public function latest($db): array
    {
        return $db->query("SELECT * FROM (
            SELECT l.Id FROM dbo.Lines l
            INNER JOIN dbo.Orders o ON o.Id = l.OrderId
            WHERE l.Id > 0 ORDER BY o.PlacedOn DESC) x");
    }

    public function unsure($db): array
    {
        return $db->query("SELECT PlacedOn FROM dbo.Lines l JOIN dbo.Orders o ON l.OrderId = 1");
    }

    public function reused($db): array
    {
        return $db->query("SELECT a.PlacedOn FROM dbo.Orders a
            WHERE EXISTS (SELECT 1 FROM dbo.Lines a WHERE a.OrderId = 1)");
    }
}
"""


def _orders(root: Path) -> Config:
    _write(root / "db" / "orders.sql", ORDERS)
    _write(root / "src" / "Report.php", REPORT)
    _write(root / "tests" / "ReportTest.php", REPORT.replace("App;", "Tests;"))
    return _built(root)


@needs_adapters
def test_520_a_reader_in_a_joined_or_nested_host_query_is_linked(tmp_path: Path) -> None:
    answer = find_references.create(_orders(tmp_path))(
        "dbo.Orders::PlacedOn", kinds=["READS"], exclude_tests=True
    )
    # `unsure` names it bare beside two sources and `reused` shares its alias: never listed.
    assert _readers(answer) == {"\\App\\Report::latest": "HEURISTIC"}, answer


@needs_adapters
def test_520_reads_naming_no_column_are_listed_by_file(tmp_path: Path) -> None:
    find = find_references.create(_orders(tmp_path))
    answer = find("dbo.Orders::PlacedOn", kinds=["READS"], exclude_tests=True)
    assert answer["column_reads_unknown"] == 3
    assert answer["column_reads_unknown_files"] == [
        {"file": "db/orders.sql", "lines": [9]},
        {"file": "src/Report.php", "lines": [16, 21]},
    ]
    assert "column_reads_unknown_file_count" not in answer
    everything = find("dbo.Orders::PlacedOn", kinds=["READS"])
    assert everything["column_reads_unknown"] == 5
    scoped = find("dbo.Orders::PlacedOn", kinds=["READS"], path_prefix="db/")
    assert scoped["column_reads_unknown_files"] == [{"file": "db/orders.sql", "lines": [9]}]
    cut = find("dbo.Orders::PlacedOn", kinds=["READS"], limit=1)
    assert len(cut["column_reads_unknown_files"]) == 1
    assert (cut["column_reads_unknown"], cut["column_reads_unknown_file_count"]) == (5, 3)


@needs_adapters
def test_520_a_default_column_answer_says_readers_were_left_out(tmp_path: Path) -> None:
    find = find_references.create(_orders(tmp_path))
    default = find("dbo.Orders::PlacedOn")
    assert set(_readers(default)) == {"dbo.pTouch"}
    assert 'kinds=["READS"]' in str(default["readers_left_out"])
    for kinds in (["READS"], ["WRITES"]):
        assert "readers_left_out" not in find("dbo.Orders::PlacedOn", kinds=kinds)


def test_520_an_unlinked_read_that_spells_the_table_is_counted(tmp_path: Path) -> None:
    """A bare name two schemas share links to neither; it still may read this column."""
    with GraphStore(tmp_path / "graph.db") as store:
        rows = [
            ("f1", "Orders", None, 1), ("f2", "other.dbo.orders", None, 2),
            ("f3", "dbo.Orders", "dbo.Orders", 3), ("f3", "dbo.Orders::Id", "dbo.Orders::Id", 3),
            ("f4", "MyOrders", None, 4), ("f5", "dbo.Orders", "dbo.Orders", 5),
            ("f6", "sales.Orders", None, 6),
        ]
        store._conn.executemany(
            "INSERT INTO edges (source_qname, file_path, line, target_raw, target_qname, kind) "
            "VALUES ('s', ?, ?, ?, ?, 'READS')",
            [(file, line, raw, qname) for file, raw, qname, line in rows],
        )
        assert store.reads_naming_no_column("dbo.Orders") == [("f1", 1), ("f2", 2), ("f5", 5)]
