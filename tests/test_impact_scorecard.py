"""Task 489 — the impact scorecard prints 483's table from a counts-only input, split by build.

Every assertion runs the script as a subprocess on a synthetic JSON written to ``tmp_path``: no
data file is committed, so nothing here can drift toward an anchor's shape (R2.4).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from scripts import impact_scorecard as sc

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "impact_scorecard.py"
OLD, NEW = "1111111", "2222222"


def _answers(build: str | None, outcome: str, n: int) -> list[dict[str, Any]]:
    return [{"tool": "impact", "server_build": build, "outcome": outcome} for _ in range(n)]


def _prs(build: str | None, themes: list[str], n: int) -> list[dict[str, Any]]:
    return [{"server_build": build, "themes": list(themes)} for _ in range(n)]


def _input() -> dict[str, Any]:
    first = {
        "label": "anchor 1",
        "answers": _answers(OLD, "error", 3) + _answers(OLD, "answered", 27)
        + _answers(NEW, "stale", 1) + _answers(None, "answered", 2),
        "refusals": [
            {"server_build": OLD, "next": "code-atlas"},
            {"server_build": OLD, "next": "shell"},
        ],
        "prs": _prs(OLD, ["A", "C"], 2) + _prs(OLD, [], 27) + _prs(NEW, ["B"], 1),
    }  # fmt: skip
    second = {
        "label": "anchor 2",
        "answers": _answers(OLD, "error", 1) + _answers(OLD, "answered", 29),
        "refusals": [],
        "prs": _prs(OLD, ["E"], 1) + _prs(OLD, [], 29),
    }
    return {
        "schema": sc.SCHEMA,
        "collector_version": "c-1",
        "window": {"start": "2026-11-29", "end": "2026-12-12"},
        "anchors": [first, second],
    }


def _run(tmp_path: Path, data: object) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "collected.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True, check=False
    )


def _table(out: str, build: str) -> dict[str, list[str]]:
    """The rows under one build's heading: metric label -> one cell per anchor."""
    section = out.split(f"## server build `{build}`")[1].split("## server build")[0]
    rows = [line for line in section.splitlines() if line.startswith("| ")][1:]
    return {r.split(" | ")[0][2:]: [c.strip(" |") for c in r.split(" | ")[1:]] for r in rows}


@pytest.fixture
def report(tmp_path: Path) -> str:
    done = _run(tmp_path, _input())
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_the_table_prints_every_row_of_483(report: str) -> None:
    """AC1: every row label of 483's table, under every build's heading."""
    for build in (OLD, NEW, sc.UNKNOWN):
        table = _table(report, build)
        assert list(table) == [label for label, _ in sc.ROWS]


def test_rows_the_collectors_do_not_feed_are_marked(report: str) -> None:
    """W2a: B, C, D, E, F and the false-empty rate print, marked, with no number."""
    table = _table(report, OLD)
    unfed = [label for label, ratio in sc.ROWS if ratio is None]
    assert len(unfed) == 6
    for label in unfed:
        assert table[label] == [sc.NOT_COLLECTED, sc.NOT_COLLECTED]


def test_results_split_by_server_build_not_by_date(report: str) -> None:
    """R3: one table per build, sorted, unknown last; each counts only its own build's records."""
    headings = [line for line in report.splitlines() if line.startswith("## server build")]
    assert headings == [f"## server build `{b}`" for b in (OLD, NEW, sc.UNKNOWN)]
    assert _table(report, NEW)["A2: stale answers / calls"][0] == "1/1 (100%) trend only"
    assert _table(report, OLD)["A2: stale answers / calls"][0] == "0/30 (0%)"


def test_a_pr_could_not_answer_when_it_names_any_theme(report: str) -> None:
    """W2a: the north star counts a PR naming any theme A-F; the shares count each theme."""
    table = _table(report, OLD)
    assert table["North star: could not answer (PR names a theme A-F)"] == [
        "2/29 (7%) trend only",
        "1/30 (3%)",
    ]
    assert table["A2: theme A share"][0] == "2/29 (7%) trend only"
    assert table["Coverage: theme C share"][0] == "2/29 (7%) trend only"
    assert table["Coverage: theme E share"][1] == "1/30 (3%)"
    assert table["A1: schema errors / calls"] == ["3/30 (10%)", "1/30 (3%)"]
    assert table["A4: next action after a refusal is code-atlas"] == ["1/2 (50%) trend only", "0/0"]


def test_one_column_per_anchor_and_no_pooled_column(report: str) -> None:
    """W4a: the header names each anchor once and nothing else."""
    headers = {line for line in report.splitlines() if line.startswith("| Metric")}
    assert headers == {"| Metric | anchor 1 | anchor 2 |"}


def test_trend_only_marks_a_cell_under_thirty() -> None:
    """W5a: 29 is trend only, 30 is not."""
    assert sc.cell(1, 29).endswith("trend only")
    assert not sc.cell(1, 30).endswith("trend only")


def test_an_unstamped_answer_is_counted_under_unknown(report: str) -> None:
    """W5a: a null build is never dropped — it has its own bucket."""
    assert _table(report, sc.UNKNOWN)["A1: schema errors / calls"][0] == "0/2 (0%) trend only"
    assert "- anchor 1: 33 answers, 2 refusals, 30 prs" in report


@pytest.mark.parametrize(
    "spoil",
    [
        lambda d: d["anchors"][0]["answers"][0].update(query="SELECT * FROM orders"),
        lambda d: d.update(repo="client"),
        lambda d: d["anchors"][0]["prs"][0].update(themes=["G"]),
        lambda d: d["anchors"][0]["answers"][0].update(outcome="fine"),
        lambda d: d["anchors"][0]["answers"][0].update(tool="impact; rm -rf /"),
        lambda d: d.update(schema="impact-scorecard/2"),
        lambda d: d["window"].update(end="2026-11-01"),
        lambda d: d["anchors"][1].update(label="anchor 1"),
    ],
)
def test_anything_but_counts_and_shapes_is_refused(tmp_path: Path, spoil: Any) -> None:
    """C1: an extra key, a free-text value or an unknown enum exits 2 and prints no table."""
    data = _input()
    spoil(data)
    done = _run(tmp_path, data)
    assert done.returncode == 2
    assert done.stdout == ""
    assert done.stderr.startswith("impact_scorecard: ")


def test_within_two_and_three_read_the_optional_count(tmp_path: Path) -> None:
    """491 item 4: Round 3/5's measure, from refusals that carry ``first_code_atlas``."""
    data = _input()
    data["anchors"][0]["refusals"] = [
        {"server_build": OLD, "next": "code-atlas", "first_code_atlas": 1},
        {"server_build": OLD, "next": "shell", "first_code_atlas": 2},
        {"server_build": OLD, "next": "shell", "first_code_atlas": 3},
        {"server_build": OLD, "next": "other", "first_code_atlas": None},
    ]
    done = _run(tmp_path, data)
    assert done.returncode == 0, done.stderr
    table = _table(done.stdout, OLD)
    assert table["A4: next action after a refusal is code-atlas"][0] == "1/4 (25%) trend only"
    assert table["A4: code-atlas within the next 2 calls after a refusal"] == [
        "2/4 (50%) trend only",
        sc.NOT_COLLECTED,
    ]
    assert table["A4: code-atlas within the next 3 calls after a refusal"][0] == (
        "3/4 (75%) trend only"
    )


def test_input_without_the_count_still_reads(report: str) -> None:
    """491: the field is optional, so today's collector output keeps working."""
    row = _table(report, OLD)["A4: code-atlas within the next 2 calls after a refusal"]
    assert row == [sc.NOT_COLLECTED, sc.NOT_COLLECTED]


@pytest.mark.parametrize(
    ("first", "next_action"),
    [(0, "shell"), (1, "shell"), (2, "code-atlas"), ("2", "shell"), (True, "code-atlas")],
)
def test_a_count_that_is_not_a_count_or_disagrees_with_next_is_refused(
    tmp_path: Path, first: object, next_action: str
) -> None:
    data = _input()
    data["anchors"][0]["refusals"] = [
        {"server_build": OLD, "next": next_action, "first_code_atlas": first}
    ]
    done = _run(tmp_path, data)
    assert done.returncode == 2 and done.stdout == ""
    assert "first_code_atlas" in done.stderr
