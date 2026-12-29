"""``brief-measure`` (531): counted by hand over the made-up garden planner of 530."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.test_wiki_brief_build import BEDS, FIRST, MERGED, SEEDS, WATER, garden, no_graph
from tests.wiki_briefing_repo import run_git, save
from wiki_kit import cli
from wiki_kit.briefing.measure import HALVES, cases, half_of, measure
from wiki_kit.briefing.repo import BriefingError
from wiki_kit.briefing.settings import settings
from wiki_kit.config import load_config

__all__ = ["no_graph"]
EARLIER = [request | {"mergedAt": "2020-01-02T00:00:00Z"} for request in MERGED]
pytestmark = pytest.mark.usefixtures("no_graph")


def _asked(number: int, key: str, title: str) -> dict[str, Any]:
    body = f"[{key}](https://x.example.org) - {title}\n" if title else "nothing\n"
    at = "2030-01-03T00:00:00Z"
    return {"number": number, "title": f"fix: {key} (#{number})", "mergedAt": at, "body": body}


def _later(root: Path) -> str:
    """Three fixes after the commit it returns: a known method, an unknown word, no title."""
    cut = run_git(root, "rev-parse", "HEAD")
    beds = FIRST[BEDS].replace("return 1", "return 3").replace("'bed'", "'box'")
    sql = FIRST[WATER].replace("*", "Wet")
    save(root, {BEDS: beds, WATER: sql, "garden/new.py": "x = 1\n"}, "fix: PLOT-5 plan (#8)")
    save(root, {SEEDS: "def sow():\n    return 5\n"}, "fix: PLOT-6 trays (#10)")
    save(root, {SEEDS: "def sow():\n    return 6\n"}, "fix: PLOT-7 trays (#11)")
    save(root, {SEEDS: "def sow():\n    return 7\n"}, "feat: PLOT-8 trays (#12)")
    more = [
        _asked(8, "PLOT-5", "Dry bed is watered twice by the watering plan"),
        _asked(10, "PLOT-6", "Zzyzx frobnicate"),
        _asked(11, "PLOT-7", ""),
    ]
    (root / "merged.json").write_text(json.dumps([*EARLIER, *more]), encoding="utf-8")
    return cut


def _build_both(root: Path, cut: str) -> None:
    for at in ([], ["--at", cut]):
        assert cli.main(["--repo", str(root), "brief-build", *at]) == 0


def test_ac1_a_case_is_a_fix_after_the_commit_with_what_was_there_before(tmp_path: Path) -> None:
    root = garden(tmp_path)
    cut = _later(root)
    _build_both(root, cut)
    now = settings(load_config(root))
    past = settings(load_config(root))
    past = type(past)(**{**vars(past), "data": now.data / f"at-{cut[:12]}"})
    found = {case.key: case for case in cases(now, past, cut)}
    assert set(found) == {"PLOT-5", "PLOT-6", "PLOT-7"}, "a feature is no fix"
    first = found["PLOT-5"]
    assert first.files == {BEDS}, "a file the fix added could not have been named"
    assert (first.objects, first.earlier) == ({"wateringplan"}, {"PLOT-3"})


def test_ac1_the_counts_are_the_pages_that_name_it(tmp_path: Path) -> None:
    root = garden(tmp_path)
    cut = _later(root)
    _build_both(root, cut)
    found = measure(load_config(root), cut, frozenset())
    assert tuple(half.name for half in found.halves) == HALVES and found.no_title == 1

    def total(count: str) -> tuple[int, int]:
        shown = [getattr(half, count) for half in found.halves]
        return sum(one.hit for one in shown), sum(one.of for one in shown)

    assert (total("files"), total("objects")) == ((1, 2), (1, 1))
    assert total("by_title") == (1, 2), "the title of PLOT-6 shares no word with any ticket"
    assert total("by_code") == (1, 2), "PLOT-4 is about security: named in a list, not described"
    place = HALVES.index(half_of("PLOT-5"))
    assert found.halves[place].objects.of == 1, "each ticket is counted in its own half"


def test_ac2_a_ticket_stays_in_its_half() -> None:
    halves = [half_of(f"PLOT-{number}") for number in range(200)]
    assert halves == [half_of(f"PLOT-{number}") for number in range(200)]
    assert 70 < halves.count(HALVES[0]) < 130


def test_ac3_it_needs_both_builds_and_a_title(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = garden(tmp_path)
    cut = _later(root)
    run = ["--repo", str(root)]
    assert cli.main([*run, "brief-build"]) == 0
    assert cli.main([*run, "brief-measure", "--at", cut]) == cli.BRIEF_FAILED
    assert "run code-atlas-wiki brief-build" in capsys.readouterr().err
    assert cli.main([*run, "brief-build", "--at", cut]) == 0
    assert cli.main([*run, "brief-measure", "--at", cut]) == 0
    assert "not whether it makes a fix better" in capsys.readouterr().out
    (root / "merged.json").write_text(json.dumps(EARLIER), encoding="utf-8")
    _build_both(root, cut)
    with pytest.raises(BriefingError, match="has a ticket title"):
        measure(load_config(root), cut, frozenset())
