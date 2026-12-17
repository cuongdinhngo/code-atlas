"""Task 493 — a changed symbol's base callers that the same change did not touch are a finding.

Real git repos through the Python adapter: a ``/2`` snapshot, an edit, then the whole-diff
``--changed-since``. ``outside_diff`` alone is also driven with a fake store for the live check.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from code_atlas import query, symbol_changes
from code_atlas.symbol_changes import CHANGED, NOT_SEEN_REASONS
from tests.contract.adapter_registry import REGISTRY
from tests.test_symbol_changed_since import Repo

_CALL = "from src.lib import {n}\n\n\ndef {f}():\n    return {n}(1)\n"


def _snapshot(capsys: pytest.CaptureFixture[str], repo: Repo, *flags: str) -> Path:
    out = repo.root.parent / f"{repo.root.name}.snap{len(flags)}.json"
    assert query.main(["--snapshot-symbols", str(out), *flags]) == query.OK
    capsys.readouterr()
    return out


def _by_name(lines: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {line["qname"].rsplit(".", 1)[-1]: line for line in lines}


def test_a_caller_outside_the_diff_is_a_finding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC1 + AC3 + inventory: untouched, edited and deleted callers; one key per judged line."""
    repo = Repo(tmp_path / "py", REGISTRY["python"].cli, monkeypatch)
    repo.write({
        "src/lib.py": "def t_out(a):\n    return 1\n\n\ndef t_in(a):\n    return 2\n\n\n"
                      "def t_gone(a):\n    return 3\n\n\ndef body_fn(a):\n    return 4\n\n\n"
                      "def sig_fn(a):\n    return 5\n\n\ndef mover_fn(a):\n    return 6\n",
        "src/user.py": "from src.lib import t_out, body_fn, sig_fn, mover_fn\n\n\n"
                       "def caller():\n    return t_out(1) + body_fn(1) + sig_fn(1)"
                       " + mover_fn(1)\n",
        "src/edited.py": _CALL.format(n="t_in", f="in_diff"),
        "src/gone.py": _CALL.format(n="t_gone", f="doomed"),
    })
    snapshot = _snapshot(capsys, repo, "--with-callers")
    repo.write({
        "src/lib.py": "def body_fn(a):\n    return 40\n\n\ndef sig_fn(a, b):\n    return 5\n",
        "lib/m.py": "def mover_fn(a):\n    return 6\n",
        "src/edited.py": _CALL.format(n="t_in", f="in_diff") + "# touched\n",
        "src/gone.py": None,
    })
    _, lines = repo.changed(capsys, snapshot)
    row = _by_name(lines)

    [site] = row["t_out"]["callers_outside_diff"]
    assert site[0] == "src.user.caller" and site[1] == "src/user.py" and isinstance(site[2], int)
    assert "not_seen" not in row["t_out"]
    assert "callers_outside_diff" not in row["t_in"]
    assert row["t_in"]["not_seen"] == "every_caller_gone_or_in_diff"
    assert "callers_outside_diff" not in row["t_gone"]
    assert row["t_gone"]["not_seen"] == "every_caller_gone_or_in_diff"
    judged = [line for line in lines if line["status"] in CHANGED]
    assert {line["status"] for line in judged} == CHANGED
    for line in judged:
        assert ("callers_outside_diff" in line) != ("not_seen" in line), line
        assert line.get("not_seen", "every_caller_gone_or_in_diff") in NOT_SEEN_REASONS
    assert not [line for line in lines if line["status"] not in CHANGED
                and ("callers_outside_diff" in line or "not_seen" in line)]
    assert repo.changed(capsys, snapshot)[1] == lines  # R4.2


def test_heuristic_only_and_a_v1_base_are_not_seen_with_distinct_reasons(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC2: a base with no resolved caller and a base that kept none read differently."""
    repo = Repo(tmp_path / "py", REGISTRY["python"].cli, monkeypatch)
    base: dict[str, str | None] = {
        "src/m.py": "class Box:\n    def lone(self):\n        return 2\n\n\n"
                    "def guess(x):\n    return x.lone()\n",
    }
    repo.write(base)
    v2 = _snapshot(capsys, repo, "--with-callers")
    v1 = _snapshot(capsys, repo)
    repo.write({"src/m.py": "def guess(x):\n    return x\n"})

    [heuristic] = [r for r in repo.changed(capsys, v2)[1] if r["qname"].endswith("lone")]
    [legacy] = [r for r in repo.changed(capsys, v1)[1] if r["qname"].endswith("lone")]

    assert heuristic["not_seen"] == "no_resolved_caller_at_base"
    assert legacy["not_seen"] == "snapshot_has_no_callers"
    assert heuristic["not_seen"] != legacy["not_seen"]
    assert {heuristic["not_seen"], legacy["not_seen"]} <= NOT_SEEN_REASONS
    assert "callers_outside_diff" not in heuristic and "callers_outside_diff" not in legacy


class _FakeStore:
    """Holds only the qnames in ``live``; one call is all ``outside_diff`` may make."""

    def __init__(self, live: set[str]) -> None:
        self.live = live
        self.calls = 0

    def nodes_by_qualified_names(self, qnames: Any, *, limit: int) -> dict[str, list[Any]]:
        self.calls += 1
        assert limit == 1
        return {q: [{"qualified_name": q}] for q in qnames if q in self.live}


def test_a_caller_gone_from_the_index_is_no_finding() -> None:
    """AC3 resolve check alone: a file outside the diff whose caller has no live node."""
    verdict = {
        "qname": "m.f", "status": symbol_changes.REMOVED,
        "callers_base": [["m.gone", "m.py", 3], ["m.here", "n.py", 4]],
    }
    store = _FakeStore({"m.here"})
    [out] = symbol_changes.outside_diff(store, [verdict], set())  # type: ignore[arg-type]
    assert out["callers_outside_diff"] == [["m.here", "n.py", 4]]
    assert store.calls == 1

    verdict["callers_base"] = [["m.gone", "m.py", 3]]
    [out] = symbol_changes.outside_diff(store, [verdict], set())  # type: ignore[arg-type]
    assert "callers_outside_diff" not in out
    assert out["not_seen"] == "every_caller_gone_or_in_diff"
    assert json.dumps(out)
