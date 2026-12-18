"""Task 494 — the whole-diff ``--changed-since`` ends with one change line: the candidate tests
seeded from the diff, and the doc references whose target the change removed, moved or re-signed.

Real git repos through the Python adapter, driven from the shell entry point like 492/493.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from code_atlas import candidate_tests, doc_refs, query
from code_atlas.store import GraphStore
from tests.contract.adapter_registry import REGISTRY
from tests.test_symbol_changed_since import Repo

_UNMEASURED = {
    candidate_tests.UNMEASURED_TRUNCATED,
    candidate_tests.UNMEASURED_STALE,
    candidate_tests.UNMEASURED_UNINDEXED,
    candidate_tests.UNMEASURED_UNLINKED,
    candidate_tests.UNMEASURED_NO_RUNNER,
    candidate_tests.UNMEASURED_DEPTH_BOUND,
}

_BASE_LIB = (
    "def gone_fn(a):\n    return 1\n\n\ndef kept_fn(a):\n    return 2\n\n\n"
    "def sig_fn(a):\n    return 3\n\n\ndef mover_fn(a):\n    return 4\n\n\n"
    "class K:\n    def m(self):\n        return 5\n\n    def n(self):\n        return 6\n"
)
_HEAD_LIB = (
    "def kept_fn(a):\n    return 20\n\n\ndef sig_fn(a, b):\n    return 3\n\n\n"
    "class K:\n    def n(self):\n        return 6\n"
)
_DOC = (
    "# Notes\n\n"
    "- `src.lib.gone_fn` is removed.\n"
    "- `K.m` is a removed member.\n"
    "- `src.lib.sig_fn` is re-signed.\n"
    "- `src.lib.mover_fn` moves.\n"
    "- `src/old.py` is deleted.\n"
    "- `src.other.untouched_fn` is untouched.\n"
    "- `src.lib.never_was` never existed.\n"
    "- `ext.gone_fn` is someone else's.\n"
    "- `pkg/` is a removed folder.\n"
)


def _change(repo: Repo, capsys: pytest.CaptureFixture[str], snapshot: Path) -> dict[str, Any]:
    _, lines = repo.run_changed(capsys, snapshot)
    [line] = [line for line in lines if "report" in line]
    assert lines[-1] is line  # after every verdict line
    return line


@pytest.fixture
def changed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> tuple[Repo, Path]:
    repo = Repo(tmp_path / "py", REGISTRY["python"].cli, monkeypatch)
    repo.write({
        ".gitignore": ".code-atlas/\n",
        "src/__init__.py": "",
        "src/lib.py": _BASE_LIB,
        "src/old.py": "def old_fn():\n    return 7\n",
        "src/other.py": "def untouched_fn():\n    return 8\n",
        "pkg/a.py": "def a():\n    return 9\n",
        "tests/test_hit.py": "from src.lib import kept_fn\n\n\ndef test_hit():\n"
                             "    assert kept_fn(1)\n",
        "tests/test_miss.py": "from src.other import untouched_fn\n\n\ndef test_miss():\n"
                              "    assert untouched_fn()\n",
        "AGENTS.md": _DOC,
    })
    snapshot = repo.snapshot(capsys)
    repo.write({
        "src/lib.py": _HEAD_LIB,
        "lib2/m.py": "def mover_fn(a):\n    return 4\n",
        "src/old.py": None,
        "pkg/a.py": None,
    })
    return repo, snapshot


def test_candidate_tests_follow_the_diff(
    changed: tuple[Repo, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    """AC1: the test calling a changed function is listed, the other is not; two runs agree."""
    repo, snapshot = changed
    line = _change(repo, capsys, snapshot)
    report = line["candidate_tests"]
    listed = {row["test_path"] for row in report["candidates"]}
    assert "tests/test_hit.py" in listed
    assert "tests/test_miss.py" not in listed
    assert set(report["unmeasured"]) <= _UNMEASURED
    assert _change(repo, capsys, snapshot) == line  # R4.2


def test_refs_name_only_the_changes_targets(
    changed: tuple[Repo, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    """AC2 + inventory: one row per target kind; an untouched or never-existed name is no row."""
    repo, snapshot = changed
    refs = _change(repo, capsys, snapshot)["doc_refs"]
    by_ref = {row["ref"]: row for row in refs["rows"]}
    assert "src.lib.gone_fn" in by_ref  # removed symbol
    assert "K.m" in by_ref  # removed member
    assert "src.lib.sig_fn" in by_ref  # re-signed symbol
    assert "src.lib.mover_fn" in by_ref  # moved symbol
    assert "src/old.py" in by_ref  # removed path
    assert "src.other.untouched_fn" not in by_ref
    assert "src.lib.never_was" not in by_ref
    assert "ext.gone_fn" not in by_ref  # same last name, not the removed symbol
    assert "pkg/" in by_ref  # removed folder
    assert {row["file"] for row in refs["rows"]} == {"AGENTS.md"}
    assert "src/old.py" in refs["targets"] and refs["docs_scanned"] >= 1


def test_the_seed_drops_no_in_scope_row(changed: tuple[Repo, Path]) -> None:
    """The seeded scan keeps every row the unseeded scan would keep in scope."""
    repo, _ = changed
    qnames = ["src.lib.K::m", "src.lib.gone_fn", "src.lib.mover_fn", "src.lib.sig_fn"]
    paths = ["src/old.py"]
    with GraphStore(repo.config.db_path) as store:
        whole = doc_refs.scan(repo.config, store).rows
        seeded = doc_refs.scan(
            repo.config, store, names=doc_refs.target_names(qnames, paths)
        ).rows
    expected = [row for row in whole if doc_refs.in_scope(row, qnames, paths)]
    assert expected
    assert [row for row in seeded if doc_refs.in_scope(row, qnames, paths)] == expected


def test_an_unindexed_only_change_is_unmeasured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC3: a change to a source file the index does not hold says so, never an empty pass."""
    repo = Repo(tmp_path / "py", REGISTRY["python"].cli, monkeypatch)
    repo.write({
        ".gitignore": ".code-atlas/\n",
        ".codeatlasignore": "gen/\n",
        "src/lib.py": "def kept_fn(a):\n    return 2\n",
    })
    snapshot = repo.snapshot(capsys)
    repo.write({"gen/made.py": "def made():\n    return 1\n"})
    code, lines = repo.run_changed(capsys, snapshot)
    assert code == query.OK
    [line] = lines  # no verdict line: only the change line
    assert line["report"] == "change"
    assert candidate_tests.UNMEASURED_UNINDEXED in line["candidate_tests"]["unmeasured"]
    assert line["candidate_tests"]["candidates"] == []
    assert line["doc_refs"] == {"targets": [], "docs_scanned": 0, "rows": []}
