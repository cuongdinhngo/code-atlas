"""What the search for a written definition copies, and that it finds the same (555).

The cost is counted in characters, not in seconds, so the answer is the same on every machine.
"""

from __future__ import annotations

import io
import json
import re
import sys
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import pytest

from code_atlas import contract, curated_code, gitutil, indexer, query
from code_atlas.config import load_config
from code_atlas.containment import read_bytes
from code_atlas.curated import anchor
from code_atlas.store import GraphStore
from tests.curated_repo import commit, git
from wiki_kit import ask, graph, prints, written

MANY = 400


class Counted(str):
    """A text that counts the characters each slice of it copies."""

    copied = 0

    def __getitem__(self, key: object) -> str:
        part = super().__getitem__(key)  # type: ignore[index]
        if isinstance(key, slice):
            Counted.copied += len(part)
        return part


def defined(text: str) -> object:
    return written.defined(Path(), ["dbo.Item7"])


def object_print(text: str) -> object:
    return written.object_prints(Path(), ["dbo.Item7"])


def member(text: str) -> object:
    return written.member_print(text, "limit")


SQL = "".join(f"CREATE VIEW dbo.Item{n} AS SELECT {n} AS a\nGO\n" for n in range(MANY))
LINES = "".join(f"a{n}.limit = function () {{ return {n}; }};\n" for n in range(MANY))
DEFS = "".join(f"class A{n}:\n    def limit(self):\n        return {n}\n" for n in range(MANY))


@pytest.mark.parametrize(
    ("search", "text"),
    [
        (defined, SQL),
        (object_print, SQL),
        (member, LINES),
        (member, DEFS),
        (defined, SQL.replace("\nGO\n", "; ")),
    ],
    ids=["defined", "object_prints", "member_print", "indented", "one line"],
)
def test_a_search_does_not_copy_the_file_for_every_definition(
    monkeypatch: pytest.MonkeyPatch, search: Callable[[str], object], text: str
) -> None:
    counted = Counted(text)
    monkeypatch.setattr(written, "_naming", lambda *_: {"a.sql"})
    monkeypatch.setattr(written.gitutil, "ls_untracked", lambda *_: ())
    monkeypatch.setattr(written.gitutil, "unlike_head", lambda *_: frozenset())
    monkeypatch.setattr(written, "texts_of", lambda *_: iter([("a.sql", counted)]))
    monkeypatch.setattr(written.gitutil, "entries_at", lambda *_: None)
    Counted.copied = 0
    assert search(counted)
    assert Counted.copied <= 3 * len(text)


@pytest.mark.parametrize(
    ("before", "after", "counts"),
    [
        ("", "", True),
        ("", "\nGO\n", True),
        ("SELECT 1\nGO\n", "", True),
        ("SELECT 1; ", "", True),
        (" \t", "", True),
        ("-- ", "", False),
        ("SELECT 1\n \t-- old: ", "\nGO\n", False),
        ("/* ", " */", False),
        ("/*\n * ", "\n */", False),
        ("# ", "", False),
        ("SELECT 1 -- ", "", True),
        ("-- a note\n", "", True),
    ],
)
def test_a_definition_in_a_comment_is_none_wherever_it_stands(
    monkeypatch: pytest.MonkeyPatch, before: str, after: str, counts: bool
) -> None:
    text = f"{before}CREATE VIEW dbo.Item7 AS SELECT 1{after}"
    monkeypatch.setattr(written, "_naming", lambda *_: {"a.sql"})
    monkeypatch.setattr(written.gitutil, "ls_untracked", lambda *_: ())
    monkeypatch.setattr(written.gitutil, "unlike_head", lambda *_: frozenset())
    monkeypatch.setattr(written, "texts_of", lambda *_: iter([("a.sql", text)]))
    monkeypatch.setattr(written, "text_of", lambda *_: text)
    monkeypatch.setattr(written.gitutil, "entries_at", lambda *_: None)
    assert bool(written.defined(Path(), ["dbo.Item7"])) is counts
    found = written.object_prints(Path(), ["dbo.Item7"])["dbo.Item7"]
    assert (found.state == written.UNCHANGED) is counts


@pytest.mark.parametrize(
    ("text", "counts"),
    [
        ("a.limit = function () { return 1; }", True),
        ("x = 1;\na.limit = function () { return 1; }", True),
        ("// a.limit = function () { return 1; }", False),
        ("x = 1;\n  * a.limit = function () { return 1; }", False),
    ],
)
def test_a_member_in_a_comment_is_none_wherever_it_stands(text: str, counts: bool) -> None:
    assert (written.member_print(text, "limit") is not None) is counts


@pytest.mark.parametrize("letter", ["", "\u0130"])
def test_a_letter_that_grows_in_lower_case_moves_no_definition(letter: str) -> None:
    text = f"-- {letter}\ncreate or alter view dbo.A AS SELECT 1\nGO\nCREATE TABLE [b] (c int)"
    patterns = (written._TABLE, written._MADE)
    plain = [found.span() for pattern in patterns for found in pattern.finditer(text)]
    assert [found.span() for found in written._every(text, *patterns)] == plain
    assert len(plain) == 2


def test_an_edited_file_is_read_as_it_is_now(tmp_path: Path) -> None:
    commit_sql(tmp_path, "CREATE VIEW dbo.Old AS SELECT 1")
    assert written.defined(tmp_path, ["dbo.Old", "dbo.New"]) == {"dbo.Old"}
    (tmp_path / "a.sql").write_text("CREATE VIEW dbo.New AS SELECT 1", encoding="utf-8")
    assert written.defined(tmp_path, ["dbo.Old", "dbo.New"]) == {"dbo.New"}


def test_the_print_of_an_object_is_of_the_file_as_it_stands(tmp_path: Path) -> None:
    """Git holds ``$Id$``, the file holds what git made of it: the print was always the file's."""
    (tmp_path / ".gitattributes").write_text("*.sql ident\n", encoding="utf-8")
    commit_sql(tmp_path, "CREATE VIEW dbo.Old AS SELECT '$Id$' AS a")
    (tmp_path / "a.sql").unlink()
    git(tmp_path, "checkout", "--", "a.sql")
    text = (tmp_path / "a.sql").read_text(encoding="utf-8")
    assert "$Id: " in text
    found = written.object_prints(tmp_path, ["dbo.Old"])["dbo.Old"]
    now = {"a.sql": text.encode()}
    assert found == written.object_prints(tmp_path, ["dbo.Old"], now)["dbo.Old"]


def test_a_file_git_cannot_give_is_opened(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    commit_sql(tmp_path, "CREATE VIEW dbo.Old AS SELECT 1")
    monkeypatch.setattr(written.gitutil, "blob_contents", lambda *_: None)
    assert written.defined(tmp_path, ["dbo.Old"]) == {"dbo.Old"}


def test_files_are_read_from_git_in_parts_that_fit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A file that is too large to open is not read from git either, and ends no search."""
    for name, size in (("b", 60), ("c", 60), ("large", 900)):
        text = f"CREATE VIEW dbo.{name} AS SELECT 1 --".ljust(size, "x")
        (tmp_path / f"{name}.sql").write_text(text, encoding="utf-8")
    commit_sql(tmp_path, "CREATE VIEW dbo.a AS SELECT 1")
    given: list[int] = []
    real = gitutil.blob_contents

    def blobs(root: Path, ids: Sequence[str]) -> dict[str, bytes] | None:
        given.append(len(ids))
        return real(root, ids)

    monkeypatch.setattr(gitutil, "blob_contents", blobs)
    monkeypatch.setattr(written, "MAX_READ_BYTES", 100)
    monkeypatch.setattr(written, "read_bytes", lambda root, path: read_bytes(root, path, limit=100))
    names = ["dbo.a", "dbo.b", "dbo.c", "dbo.large"]
    assert written.defined(tmp_path, names) == {"dbo.a", "dbo.b", "dbo.c"}
    assert given == [2, 1]


def test_a_file_that_git_holds_in_another_encoding_is_read_from_the_disk(tmp_path: Path) -> None:
    (tmp_path / ".gitattributes").write_text(
        "a.sql working-tree-encoding=UTF-16LE\n", encoding="utf-8"
    )
    git(tmp_path, "init", "-q")
    (tmp_path / "a.sql").write_bytes("CREATE VIEW dbo.Wide AS SELECT 1".encode("utf-16-le"))
    commit(tmp_path)
    assert written.search(tmp_path, ["dbo.Wide"]) == (set(), True)


@pytest.mark.parametrize(("form", "code"), [("(", 2), ("NAME", 0)])
def test_a_form_that_is_no_pattern_is_a_usage_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, form: str, code: int
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"at": "sql:a", "form": form})))
    assert query.main(["--curated-code"]) == code


def commit_sql(root: Path, text: str) -> None:
    git(root, "init", "-q")
    (root / "a.sql").write_text(text, encoding="utf-8")
    commit(root)


# --------------------------------------------------------------------------- a file left out


def makes(text: str, name: str = "refund") -> bool:
    return re.search(written.MAKES.replace("NAME", name), text.lower()) is not None


@pytest.mark.parametrize(
    "text",
    [
        "CREATE VIEW dbo.Refund AS SELECT 1",
        "create or alter procedure [dbo] . [Refund] @Id INT AS",
        "CREATE OR REPLACE FUNCTION refund() RETURNS INT",
        'CREATE VIEW "dbo"."Refund" AS SELECT 1',
        "ALTER\nTRIGGER\n  refund ON dbo.T",
        "CREATE /* as it was (2020); */ VIEW refund AS",
        "CREATE -- as (old);\nVIEW refund AS",
        "CREATE DEFINER=CURRENT_USER() PROCEDURE refund (x INT)",
        "EXEC('CREATE VIEW dbo.Refund AS SELECT 1')",
        "CREATE VIEW [dbo (old)].Refund AS SELECT 1",
        "CREATE VIEW [old--new].[Refund] AS SELECT 1",
        'CREATE VIEW "x (archive)"."Refund" AS SELECT 1',
        "CREATE VIEW `x;y`.`Refund` AS SELECT 1",
        "CREATE PROCEDURE [Same As].Refund AS",
        "CREATE VIEW [a]](b)].[ Refund ] AS SELECT 1",
        "CREATE /* a /* nested */ (x) */ VIEW Refund AS",
        "CREATE DEFINER = CURRENT_USER ( ) PROCEDURE refund()",
        f"CREATE VIEW{' ' * 900}Refund AS SELECT 1",
    ],
)
def test_the_form_of_an_object_is_seen_wherever_the_adapter_may_see_one(text: str) -> None:
    assert makes(text)


@pytest.mark.parametrize(
    "text",
    [
        "-- refund the order\nCREATE VIEW dbo.Other AS SELECT refund FROM dbo.T",
        "CREATE TABLE dbo.Other (refund INT)",
        "CREATE PROC dbo.RefundAll AS SELECT 1",
        "SELECT refund FROM dbo.T",
        "recreate refund",
    ],
)
def test_a_name_that_is_only_used_has_not_the_form(text: str) -> None:
    assert not makes(text)


def left_out(root: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """An index that holds ``small.sql`` but not ``large.sql``; the list gets what is parsed."""
    git(root, "init", "-q")
    (root / "small.sql").write_text("SELECT 1\n", encoding="utf-8")
    (root / "large.sql").write_text(
        "-- refund\nCREATE VIEW dbo.Made AS SELECT refund FROM dbo.T\nGO\n", encoding="utf-8"
    )
    commit(root)
    head = gitutil.head_commit(root)
    (root / ".code-atlas").mkdir()
    with GraphStore(root / ".code-atlas" / "graph.db") as store:
        store.upsert_file("small.sql", "x", "sql")
        store.set_meta(indexer.INDEXED_SUFFIXES_KEY, ".sql")
        store.set_meta(indexer.LAST_COMMIT_KEY, str(head))
    parsed: list[str] = []

    def parse(_config: object, paths: Iterable[str]) -> dict[str, object]:
        parsed.extend(paths)
        return {}

    monkeypatch.setattr(curated_code, "parse_files", parse)
    return parsed


def test_a_file_left_out_of_the_index_is_parsed_only_when_it_may_make_the_object(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A word in a comment of a large file cost a parse of the whole file, on every ask (555)."""
    parsed = left_out(tmp_path, monkeypatch)
    config = load_config(tmp_path, {})
    asks = [prints._ask(anchor("sql:refund"))]
    assert [row["state"] for row in curated_code.places(config, asks)] == ["none"]
    assert parsed == []
    curated_code.places(config, [{"at": "sql:refund"}])  # without the form, only a parse can tell
    assert set(parsed) == {"large.sql"}
    parsed.clear()
    curated_code.places(config, [*asks, prints._ask(anchor("sql:dbo.Made"))])
    assert set(parsed) == {"large.sql"}


def test_the_form_of_one_language_says_nothing_of_another(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "left.php").write_text("<?php\nfunction refund() {}\n", encoding="utf-8")
    parsed = left_out(tmp_path, monkeypatch)
    with GraphStore(tmp_path / ".code-atlas" / "graph.db") as store:
        store.upsert_file("read.php", "x", "php")
    asks = [prints._ask(anchor("sql:refund")), {"at": "php:refund"}]
    curated_code.places(load_config(tmp_path, {}), asks)
    assert set(parsed) == {"left.php"}


def test_a_word_is_looked_for_in_the_sql_files_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    left_out(tmp_path, monkeypatch)
    monkeypatch.setattr(graph, "curated_code", lambda root, asks: [
        {"state": "none"} if "at" in row else {"known": False} for row in asks
    ])  # fmt: skip
    monkeypatch.setattr(written, "object_prints", None)
    assert ask._known(tmp_path, ["refund", "nobody"]) == set()


def test_the_edges_without_a_target_answer_for_many_tables_as_for_one(tmp_path: Path) -> None:
    names = ["dbo.Orders", "orders", "Lines", "dbo.Nobody", "", "x.LINES"]
    raws = ["dbo.Orders", "shop.dbo.lines::Id", "Other", f"dbo.Nobody::{contract.UNKNOWN_NAME}"]
    with GraphStore(tmp_path / "graph.db") as store:
        edges = [
            {"kind": kind, "source_qname": "a", "target_raw": raw, "file_path": "a.sql", "line": n}
            for n, (raw, kind) in enumerate(zip(raws, ["READS", "WRITES"] * 2, strict=True))
        ]
        store.replace_file_rows("a.sql", [], edges)
        kinds = ("READS", "WRITES")
        alone = {n for n in names for k in kinds if store.unlinked_relating_to(n, kind=k)}
        assert store.unlinked_naming(names, kinds) == alone == {
            "dbo.Orders", "orders", "Lines", "x.LINES"
        }  # fmt: skip
