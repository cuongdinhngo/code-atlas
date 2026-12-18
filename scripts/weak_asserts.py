"""Refuse a lower-bound or truthiness assert on a count in a fixture test (task 495, 483 E1).

A test over a fixed fixture knows its exact count: `> 0`, `>= 1`, `!= 0` or a bare truthiness check
on `len(...)` or a `total_count` passes when a change silently drops rows. A test over a real or
sampled repo, where a floor is the honest assert, is named in the allowlist with its reason.

    python3 scripts/weak_asserts.py   # exit 0 clean · 1 a hit or stale entry · 2 nothing scanned
"""

from __future__ import annotations

import ast
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ALLOWLIST = REPO / "scripts" / "weak_asserts_allowlist.txt"
COUNT_KEY = "total_count"
# (operator, constant) pairs that only bound a count from below at its smallest non-empty value.
_WEAK = {(ast.Gt, 0), (ast.GtE, 1), (ast.NotEq, 0)}
_MIRROR = {ast.Lt: ast.Gt, ast.LtE: ast.GtE, ast.NotEq: ast.NotEq}


@dataclass(frozen=True)
class Hit:
    path: str
    line: int
    expr: str

    @property
    def key(self) -> str:
        return f"{self.path}::{self.expr}"


def _is_count(node: ast.expr) -> bool:
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1:
        if node.func.id == "len":
            return True
        return node.func.id == "int" and _is_count(node.args[0])  # `int(x["total_count"])`
    if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
        return node.slice.value == COUNT_KEY
    return isinstance(node, ast.Attribute) and node.attr == COUNT_KEY


def _int(node: ast.expr) -> int | None:
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    return None


def is_weak(test: ast.expr) -> bool:
    """True for `count > 0`, `count >= 1`, `count != 0`, their mirrors, and a bare count."""
    if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And):
        return any(is_weak(value) for value in test.values)  # every `and` operand must hold
    if _is_count(test):
        return True
    if not isinstance(test, ast.Compare) or len(test.ops) != 1:
        return False
    left, op, right = test.left, type(test.ops[0]), test.comparators[0]
    if _is_count(left) and (value := _int(right)) is not None:
        return (op, value) in _WEAK
    if _is_count(right) and (value := _int(left)) is not None and op in _MIRROR:
        return (_MIRROR[op], value) in _WEAK
    return False


def test_files(root: Path) -> Iterator[Path]:
    """Test modules under `tests/`; a fixture tree is code under index, never a test."""
    for path in sorted((root / "tests").rglob("test_*.py")):
        if "fixtures" not in path.relative_to(root).parts:
            yield path


def scan(root: Path) -> tuple[list[Hit], int]:
    hits: list[Hit] = []
    scanned = 0
    for path in test_files(root):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        scanned += 1
        rel = path.relative_to(root).as_posix()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert) and is_weak(node.test):
                hits.append(Hit(rel, node.lineno, ast.unparse(node.test)))
    return sorted(hits, key=lambda h: (h.path, h.line)), scanned


def read_allowlist(path: Path) -> dict[str, str]:
    """`<path>::<assert expression> | <reason>` per line; a missing reason is itself an error."""
    entries: dict[str, str] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, reason = line.rpartition(" | ")
        if not sep or not key.strip() or not reason.strip():
            raise ValueError(f"{path.name}:{number}: expected `<path>::<expr> | <reason>`")
        entries[key.strip()] = reason.strip()
    return entries


def main(root: Path = REPO, allowlist: Path = ALLOWLIST) -> int:
    hits, scanned = scan(root)
    if scanned == 0:
        print("WEAK-ASSERTS: no test module scanned - this lint cannot pass vacuously")
        return 2
    allowed = read_allowlist(allowlist) if allowlist.is_file() else {}
    refused = [h for h in hits if h.key not in allowed]
    stale = sorted(set(allowed) - {h.key for h in hits})
    for hit in refused:
        print(f"{hit.path}:{hit.line}: weak count assert `{hit.expr}` - assert the exact value")
    for key in stale:
        print(f"{allowlist.name}: stale entry `{key}` matches no assert - remove it")
    print(
        f"WEAK-ASSERTS: {scanned} module(s) | {len(hits)} hit(s) | "
        f"{len(hits) - len(refused)} allowlisted | {len(refused)} refused | {len(stale)} stale"
    )
    return 1 if refused or stale else 0


if __name__ == "__main__":
    sys.exit(main())
