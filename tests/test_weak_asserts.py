"""Task 495 (483 E1): the weak-assert lint refuses a floor on a count in a fixture test."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from scripts.weak_asserts import ALLOWLIST, REPO, is_weak, main, read_allowlist, scan


def _tree(root: Path, body: str, name: str = "test_planted.py") -> Path:
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests" / name).write_text(body, encoding="utf-8")
    return root


@pytest.mark.parametrize(
    "expr",
    [
        "len(rows) > 0",
        "len(rows) >= 1",
        "len(rows) != 0",
        "0 < len(rows)",
        "1 <= len(rows)",
        "payload['total_count'] >= 1",
        "page.total_count > 0",
        "len(rows)",
        "payload['total_count']",
        "int(page['total_count']) > 0",
        "ok and len(rows) > 0",
    ],
)
def test_a_floor_on_a_count_is_weak(expr: str) -> None:
    assert is_weak(ast.parse(expr, mode="eval").body) is True


@pytest.mark.parametrize(
    "expr",
    [
        "len(rows) == 3",
        "payload['total_count'] == 0",
        "len(rows) >= 3",
        "len(rows) > 0 or ok",
        "int(len) > 0",
        "report.parsed > 0",
        "len(rows) >= True",
        "payload['results']",
    ],
)
def test_an_exact_or_out_of_scope_assert_is_not(expr: str) -> None:
    assert is_weak(ast.parse(expr, mode="eval").body) is False


def test_a_planted_weak_assert_fails_then_its_exact_form_passes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """R6.5: the lint is seen failing on a planted floor, then passing once it is exact."""
    root = _tree(tmp_path, "def test_x():\n    rows = [1, 2]\n    assert len(rows) > 0\n")
    missing = tmp_path / "allow.txt"
    assert main(root, missing) == 1
    assert "tests/test_planted.py:3: weak count assert `len(rows) > 0`" in capsys.readouterr().out
    _tree(root, "def test_x():\n    rows = [1, 2]\n    assert len(rows) == 2\n")
    assert main(root, missing) == 0


def test_an_allowlisted_floor_passes_and_a_stale_entry_fails(tmp_path: Path) -> None:
    root = _tree(tmp_path, "def test_x(rows):\n    assert len(rows) >= 1\n")
    allow = tmp_path / "allow.txt"
    entry = "tests/test_planted.py::len(rows) >= 1 | a sampled repo grows\n"
    allow.write_text(entry, encoding="utf-8")
    assert main(root, allow) == 0
    _tree(root, "def test_x(rows):\n    assert len(rows) == 4\n")
    assert main(root, allow) == 1


def test_an_entry_without_a_reason_is_refused(tmp_path: Path) -> None:
    allow = tmp_path / "allow.txt"
    allow.write_text("tests/test_planted.py::len(rows) >= 1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="allow.txt:1"):
        read_allowlist(allow)


def test_a_fixture_tree_is_not_scanned_and_an_empty_tree_cannot_pass(tmp_path: Path) -> None:
    fixture = tmp_path / "tests" / "fixtures" / "repo"
    fixture.mkdir(parents=True)
    (fixture / "test_sample.py").write_text("assert len([]) > 0\n", encoding="utf-8")
    assert scan(tmp_path) == ([], 0)
    assert main(tmp_path, tmp_path / "allow.txt") == 2


def test_this_repo_has_no_refused_weak_assert() -> None:
    """After the burn-down every hit is exact or allowlisted with a reason; no entry is stale."""
    assert main(REPO, ALLOWLIST) == 0
