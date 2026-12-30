"""Task 539 — an object that ``EXEC('CREATE …')`` makes is a symbol, with what its body does.

T-SQL wants ``CREATE TRIGGER`` first in its batch, so a script that guards it with ``IF`` puts it in
a string. The scanner dropped the string, and the index held no such trigger.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

ENTRY = Path(__file__).resolve().parent.parent / "adapters" / "sql" / "src" / "scan.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="needs node (SQL adapter)")

GUARDED = """IF OBJECT_ID('dbo.trg_Refund') IS NULL EXEC('
-- keeps the total
CREATE TRIGGER dbo.trg_Refund ON dbo.Refunds AFTER INSERT AS
BEGIN
  UPDATE dbo.Orders SET Total = 0, Note = ''it''''s back'' WHERE Id IN (SELECT Id FROM inserted)
  INSERT INTO dbo.OrderLines (Kind) SELECT Kind FROM dbo.Rates
  EXEC dbo.Recount
END')
UPDATE dbo.Settings SET Ready = 1
"""


def _scan(tmp_path: Path, sql: str) -> dict[str, Any]:
    path = tmp_path / "one.sql"
    path.write_text(sql, encoding="utf-8")
    script = (
        "const {parseFile} = require(process.argv[1]);"
        "console.log(JSON.stringify(parseFile(process.argv[2])))"
    )
    done = subprocess.run(
        [str(NODE), "-e", script, str(ENTRY), str(path)],
        capture_output=True,
        text=True,
        check=True,
        encoding="utf-8",
    )
    found: dict[str, Any] = json.loads(done.stdout)
    return found


def _made(found: dict[str, Any]) -> dict[str, tuple[int, int]]:
    return {
        node["qualified_name"]: (node["line_start"], node["line_end"])
        for node in found["nodes"]
        if node["kind"] in ("Function", "View")
    }


def _does(found: dict[str, Any], source: str) -> set[tuple[str, str, int]]:
    return {
        (edge["kind"], edge["target_raw"], edge["line"])
        for edge in found["edges"]
        if edge["source_qname"] == source and edge["kind"] != "CONTAINS"
    }


def test_a_trigger_made_by_exec_has_its_lines_and_its_edges(tmp_path: Path) -> None:
    found = _scan(tmp_path, GUARDED)
    assert _made(found) == {"dbo.trg_Refund": (3, 8)}
    trigger = next(node for node in found["nodes"] if node["kind"] == "Function")
    assert trigger["extra"]["object_type"] == "trigger" and trigger["extra"]["on"] == "dbo.Refunds"
    assert _does(found, "dbo.trg_Refund") == {
        ("WRITES", "dbo.Orders::Total", 5),
        ("WRITES", "dbo.Orders::Note", 5),
        ("WRITES", "dbo.OrderLines::Kind", 6),
        ("READS", "dbo.Rates", 6),
        ("CALLS", "dbo.Recount", 7),
    }
    file = found["nodes"][0]["qualified_name"]
    assert ("WRITES", "dbo.Settings::Ready", 9) in _does(found, file), "the file goes on after it"


@pytest.mark.parametrize(
    "sql",
    [
        "EXEC sp_executesql N'CREATE FUNCTION dbo.One() RETURNS INT AS BEGIN RETURN 1 END'\n",
        "EXECUTE (N'create or alter view dbo.One as select 1 as a')\nGO\n",
        "EXEC('CREATE PROCEDURE dbo.One AS SELECT 1'\n)\n",
        "EXEC('/* why */ CREATE PROC dbo.One AS SELECT 1');",
    ],
)
def test_every_kind_of_object_and_way_to_run_it(tmp_path: Path, sql: str) -> None:
    assert _made(_scan(tmp_path, sql)) == {"dbo.One": (1, 1)}


@pytest.mark.parametrize(
    "sql",
    [
        "EXEC('CREATE VIEW dbo.One_' + @year + ' AS SELECT 1 AS a')\n",
        "EXEC('CREATE VIEW dbo.One'\n  + @year)\n",
        "EXEC('CREATE VIEW dbo.One AS SELECT 1 AS a') AT OtherServer\n",
        "PRINT 'CREATE VIEW dbo.One AS SELECT 1 AS a'\n",
        "EXEC('SELECT 1 -- CREATE VIEW dbo.One AS')\n",
    ],
)
def test_a_part_of_a_text_or_one_not_run_here_makes_nothing(tmp_path: Path, sql: str) -> None:
    """A name cut in half would be a guess; a file that runs text it was not read for says so."""
    found = _scan(tmp_path, sql)
    assert _made(found) == {}
    if sql.startswith("EXEC"):
        assert found["nodes"][0]["extra"]["unmodelled_resolution"] == ["dynamic_sql"]


def test_a_stand_in_before_the_real_definition_is_not_a_second_one(tmp_path: Path) -> None:
    stub = "EXEC('CREATE VIEW dbo.OpenOnes AS SELECT z FROM dbo.Stub')\n"
    found = _scan(tmp_path, stub + "GO\nALTER VIEW dbo.OpenOnes AS SELECT Id FROM dbo.Orders\nGO\n")
    assert _made(found) == {"dbo.OpenOnes": (3, 3)}
    assert {target for _, target, _ in _does(found, "dbo.OpenOnes")} == {
        "dbo.Orders",
        "dbo.Orders::Id",
    }


def test_a_name_on_the_line_after_create_is_read(tmp_path: Path) -> None:
    header = "\nCREATE TRIGGER\n  [dbo].[trg_One]\nON dbo.Refunds AFTER INSERT AS\n"
    body = f"{header}DELETE FROM dbo.Rates\n"
    for sql, at in ((f"EXEC('{body}')\n", 2), (body, 2)):
        found = _scan(tmp_path, sql)
        assert [start for start, _ in _made(found).values()] == [at]
        assert _does(found, "dbo.trg_One") == {("DELETES", "dbo.Rates", 5)}


def test_a_view_named_on_the_next_line_keeps_the_lines_of_its_reads(tmp_path: Path) -> None:
    sql = "CREATE OR ALTER VIEW\n\n  dbo.One AS\nSELECT Id\nFROM dbo.Orders\nGO\n"
    found = _scan(tmp_path, sql)
    assert _made(found) == {"dbo.One": (1, 5)}
    assert ("READS", "dbo.Orders", 5) in _does(found, "dbo.One")


def test_a_trigger_header_over_lines_writes_nothing(tmp_path: Path) -> None:
    """``AFTER INSERT`` / ``AS`` was read as a write to a table named ``AS``."""
    sql = """CREATE TRIGGER dbo.trg_One
ON [dbo].[Refunds]
WITH EXECUTE AS OWNER
AFTER INSERT, UPDATE
AS UPDATE dbo.Orders SET Total = 1
GO
UPDATE dbo.Settings SET Ready = 1
"""
    found = _scan(tmp_path, sql)
    assert found["nodes"][1]["extra"]["on"] == "dbo.Refunds"
    assert _does(found, "dbo.trg_One") == {("WRITES", "dbo.Orders::Total", 5)}
    file = found["nodes"][0]["qualified_name"]
    assert _does(found, file) == {("WRITES", "dbo.Settings::Ready", 7)}


def test_a_procedure_goes_on_after_the_text_it_runs(tmp_path: Path) -> None:
    sql = """CREATE PROCEDURE dbo.Outer_One AS
BEGIN
  EXEC('CREATE VIEW dbo.Inner_One AS SELECT Id FROM dbo.Orders')
  DELETE FROM dbo.Refunds
END
"""
    found = _scan(tmp_path, sql)
    assert _made(found) == {"dbo.Outer_One": (1, 5), "dbo.Inner_One": (3, 3)}
    assert ("DELETES", "dbo.Refunds", 4) in _does(found, "dbo.Outer_One")
