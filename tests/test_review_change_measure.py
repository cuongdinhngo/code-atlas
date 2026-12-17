"""Task 488: the review_change design's measuring script, and the design doc it feeds."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

from code_atlas import contract
from tests.contract.adapter_registry import REGISTRY
from tests.test_symbol_changed_since import Repo

REPO = Path(__file__).resolve().parent.parent
DESIGN = REPO / "docs" / "design" / "review-change.md"
FILES: dict[str, str | None] = {
    "lib/util.py": "def helper(x):\n    return x + 1\n",
    "app/main.py": "from lib.util import helper\n\n\ndef run():\n    return helper(1)\n",
    "app/other.py": "from lib.util import helper\n\n\ndef again():\n    return helper(2)\n",
}


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "adapter", [pytest.param("python", marks=REGISTRY["python"].cli.availability)]
)
def test_measure_reports_every_number(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, adapter: str
) -> None:
    """R5–R8: every number the design cites comes out of one run, and the tree ends as it began."""
    script = _load("measure_review_change")
    repo = Repo(tmp_path / "py", REGISTRY[adapter].cli, monkeypatch)
    repo.write(FILES)
    before = {path: (repo.root / path).read_bytes() for path in FILES}

    report = script.measure(repo.root, db_path=None, diffs=[1, 2])

    assert report["format"] == "code-atlas-review-measure/1"
    assert report["stamp"]["contract_version"] == contract.CONTRACT_VERSION
    assert report["stamp"]["index_commit"]
    snap = report["snapshot"]
    assert snap["symbols"] >= 3
    assert snap["v2_callers_pass"]["resolved_call_sites"] >= 2
    assert snap["v2"]["raw_bytes"] > snap["v1"]["raw_bytes"]
    assert report["compare"]["files"] == len(FILES)
    assert report["compare"]["symbols_judged"] >= 3
    assert [row["diff_files"] for row in report["incremental"]] == [1, 2]
    for row in report["incremental"]:
        assert row["wall_seconds"] >= 0.0
    for key in ("as_built", "after_incremental"):
        assert report["graph_db"][key]["raw_bytes"] > report["graph_db"][key]["gzip_bytes"] > 0
    assert {path: (repo.root / path).read_bytes() for path in FILES} == before
    _load("profile_incremental").assert_tree_matches_index(repo.config)


def _section(text: str, heading: str) -> str:
    start = text.index(f"## {heading}")
    end = text.find("\n## ", start + 1)
    return text[start : end if end != -1 else len(text)]


def _rows(section: str) -> list[list[str]]:
    lines = [line for line in section.splitlines() if line.startswith("| ")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[1:]]


def test_design_names_each_child() -> None:
    """AC1: one row per 0.15 child in 484, each naming base, head, a number or pending, a host."""
    rows = _rows(_section(DESIGN.read_text(encoding="utf-8"), "Base and head per 0.15 child"))
    assert [row[0] for row in rows] == [str(n) for n in range(1, 8)]
    for row in rows:
        assert len(row) == 6 and all(row), row
        assert re.search(r"\d|pending \(X\d\)", row[4]), row


def test_design_rejects_each_alternative() -> None:
    """AC2: two databases, overlay-only and waiting for 0.17, each with a number or a citation."""
    rows = _rows(_section(DESIGN.read_text(encoding="utf-8"), "Rejected alternatives"))
    assert [row[0] for row in rows] == ["A1", "A2", "A3"]
    for row in rows:
        assert re.search(r"\d|§|\.py:\d", row[2]), row


def test_design_names_the_stamp() -> None:
    """AC4: the stamp's fields, the review schema's own version, and the --verify-claims reuse."""
    section = _section(DESIGN.read_text(encoding="utf-8"), "The stamp")
    for field in (
        "merge-base",
        "head",
        "contract_version",
        "code-atlas-review/1",
        "--verify-claims",
    ):
        assert field in section, field
