"""``brief-build`` and ``brief`` (530), over a second made-up repo: a garden planner in Python.

Nothing of the library shop of 529 is shared but the git helpers: this repo gets its page from
its settings alone.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.wiki_briefing_repo import run_git, save
from tests.wiki_trackers import hide
from wiki_kit import cli, graph
from wiki_kit.briefing import build as built_by
from wiki_kit.briefing.build import build
from wiki_kit.briefing.diffs import defined, touched, unversioned
from wiki_kit.briefing.index import CHANGES, REQUESTS, ROWS, SQL
from wiki_kit.briefing.repo import BriefingError
from wiki_kit.briefing.settings import settings
from wiki_kit.config import CONFIG_NAME, load_config

BEDS, SEEDS = "garden/beds.py", "garden/seeds.py"
WATER = "sql/V001__watering_plan.sql"
NOTE = "notes/PLOT-3.md"
DATA = "wiki/briefing"
FIRST = {
    BEDS: "class Bed:\n    def plan_watering(self):\n        return 1\n\n"
    "    def label(self):\n        return 'bed'\n",
    SEEDS: "def sow():\n    return 'seed'\n",
    WATER: "CREATE VIEW WateringPlan AS SELECT * FROM Bed\n",
    NOTE: "# Watering skips a dry bed\n\n**Ticket:** PLOT-3\n**Region:** north\n\n## Cause\n\n"
    "The watering plan counted a covered bed as wet, so a dry bed was skipped.\n\n"
    "| Kind | Fact | Basis |\n|---|---|---|\n"
    "| rule | A covered bed is never watered by the plan, on purpose. | stated |\n"
    "| rule | A seed tray is probably watered by hand each day. | assumed |\n",
}
SETTINGS: dict[str, Any] = {
    "code_dirs": ["garden"],
    "record_dirs": ["notes"],
    "since": "2020-01-01T00:00:00Z",
    "sql": {"migrations_dir": "sql"},
    "requests": "merged.json",
    "regions": [{"name": "North", "pattern": "north"}, {"name": "South", "pattern": "south"}],
    "patterns": {"fact_row": r"^rule \| (?P<fact>.*) \| (?P<basis>stated|assumed)$"},
    "limits": {"common_table_share": 1},
}
MERGED = [
    {
        "number": 7,
        "title": "fix: PLOT-3 water a dry bed (#7)",
        "mergedAt": "2030-01-02T00:00:00Z",
        "body": "## Ticket\n[PLOT-3](https://x.example.org) - Dry bed is skipped by watering\n"
        "## Summary\nThe plan waters a dry bed again.\n## Root cause\nCovered beds.\n"
        "Regression from: #5, #6\n",
    },
    {
        "number": 6,
        "title": "PLOT-9 label (#6)",
        "mergedAt": "2030-01-01T00:00:00Z",
        "body": "## Summary\nThe hidden greenhouse has a label.\n",
    },
]
TITLE = "Dry bed is skipped by the watering plan"


def _config(root: Path, **more: Any) -> None:
    config = {
        "schema_version": 3,
        "tracker": {
            "kind": "jira",
            "project": "PLOT",
            "key_pattern": r"PLOT-\d+",
            "base_url": "https://x.example.org",
        },
        "briefing": SETTINGS | more.pop("briefing", {}),
        **more,
    }
    (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")


def garden(root: Path, *hidden: str) -> Path:
    save(root, FIRST, "chore: start the garden")
    fixed = FIRST[BEDS].replace("return 1", "return 2")
    more = {BEDS: fixed, WATER: FIRST[WATER].replace("*", "Dry")}
    save(root, more, "fix: PLOT-3 water a dry bed (#7)")
    save(root, {BEDS: fixed.replace("'bed'", "'box'")}, "fix: PLOT-9 greenhouse label (#6)")
    save(root, {SEEDS: "def sow():\n    return 'xss'\n"}, "fix: PLOT-4 stop an xss in seed names")
    hide(root, *hidden)
    with (root / ".git/info/exclude").open("a", encoding="utf-8") as listed:
        listed.write(f"/{DATA}/\n")
    (root / "merged.json").write_text(json.dumps(MERGED), encoding="utf-8")
    _config(root)
    return root


def _built(root: Path, *hidden: str, commit: str = "") -> dict[str, Any]:
    build(load_config(root), frozenset(hidden), commit)
    folder = built_by.folder_of(settings(load_config(root)), commit)
    out: dict[str, Any] = {
        name: [json.loads(line) for line in (folder / name).read_text("utf-8").splitlines()]
        for name in (ROWS, CHANGES, REQUESTS)
    }
    return out | {SQL: json.loads((folder / SQL).read_text("utf-8"))}


@pytest.fixture
def no_graph(monkeypatch: pytest.MonkeyPatch) -> None:
    def answer(root: Path, requests: Sequence[graph.Request]) -> list[dict[str, Any]]:
        return [{"results": []} for _ in requests]

    monkeypatch.setattr(graph, "ask", answer)
    monkeypatch.setattr(graph, "linked_files", lambda root, paths: {})
    none = {"qname": None, "kind": None}
    monkeypatch.setattr(graph, "table_uses", lambda root, names: dict.fromkeys(names, none))


def test_ac1_the_history_gives_files_methods_and_sql(tmp_path: Path) -> None:
    given = _built(garden(tmp_path))
    by_key = {tuple(row["keys"]): row for row in given[CHANGES]}
    fix = by_key[("PLOT-3",)]
    assert (fix["files"], fix["methods"], fix["request"]) == (
        [BEDS, WATER],
        [[BEDS, "plan_watering"]],
        7,
    )
    assert by_key[("PLOT-9",)]["methods"] == [[BEDS, "label"]]
    assert given[SQL]["objects"] == {"wateringplan": ["WateringPlan", WATER]}
    assert given[SQL]["changes"][fix["id"]] == ["wateringplan"]


def test_ac1_records_facts_and_requests_become_rows(tmp_path: Path) -> None:
    given = _built(garden(tmp_path))
    rows = {src: [r for r in given[ROWS] if r["src"] == src] for src in ("docs", "fact", "change")}
    cause = rows["docs"][0]
    assert (cause["ticket"], cause["head"], cause["region"]) == ("PLOT-3", "Cause", "North")
    assert "covered bed as wet" in cause["text"]
    facts = [(row["text"], row["by_design"]) for row in rows["fact"]]
    assert facts == [("A covered bed is never watered by the plan, on purpose.", True)]
    assert "PLOT-3 water a dry bed" in [row["text"] for row in rows["change"]]
    asked = given[REQUESTS][-1]
    assert asked["ticket_title"] == "Dry bed is skipped by watering"
    assert (asked["summary"], asked["broke"]) == ("The plan waters a dry bed again.", [5, 6])


CONFIRMS = [
    {"label": "client", "says": "the client", "pattern": "client|customer"},
    {"label": "product decision", "says": "a product decision", "pattern": "product owner"},
    {"label": "QA", "says": "QA"},
]


def _confirmed(root: Path, record: str) -> dict[str, str]:
    """Each fact and record line of the garden, with who confirmed it."""
    save(root, {NOTE: record}, "docs: PLOT-3 say who confirmed it")
    patterns = {
        "fact_row": r"^rule \| (?P<fact>.*?) \| (?P<basis>stated|assumed)(?: \| (?P<by>.*))?$"
    }
    more = {"confirmed_field": "confirmed by", "confirmed_by": CONFIRMS, "patterns": patterns}
    _config(root, briefing=more)
    return {row["text"][:14]: row["proof"] for row in _built(root)[ROWS] if row["src"] != "change"}


def test_each_fact_says_who_confirmed_it_and_only_for_itself(tmp_path: Path) -> None:
    rows = (
        "| rule | A covered bed is never watered by the plan. | stated | Product owner |\n"
        "| rule | One bed in the shade gets water every second day. | stated | someone |\n"
        "| rule | Each new seed tray gets water on its first day. | stated | |\n"
    )
    told = FIRST[NOTE].replace(
        "| Kind | Fact | Basis |\n|---|---|---|", "| K | F | B | By |\n|-|-|-|-|"
    )
    told = told.split("| rule |")[0] + rows
    root = garden(tmp_path)
    found = _confirmed(root, told)
    assert found["A covered bed "] == "product decision"
    assert found["One bed in the"] == found["Each new seed "] == found["The watering p"] == ""
    found = _confirmed(
        root, told.replace("**Region:**", "**Confirmed by:** QA, on a test site\n**Region:**")
    )
    assert found["A covered bed "] == "product decision", "the fact's own word goes first"
    assert found["One bed in the"] == "", "a word the settings do not know is not replaced"
    assert found["Each new seed "] == found["The watering p"] == "QA"


def test_ac1_only_what_is_still_there_and_is_a_test_is_named(tmp_path: Path) -> None:
    root = garden(tmp_path)
    (root / SEEDS).unlink()
    more = {
        "garden/trays.py": "def fill():\n    return 1\n",
        "tests/test_trays.py": "def test_fill():\n    pass\n",
        "tests/runner.config.json": "{}\n",
    }
    save(root, more, "fix: PLOT-5 trays replace seeds (#8)")
    run_git(root, "add", "-A", "garden")
    run_git(root, "commit", "-q", "--amend", "--no-edit")
    _config(root, briefing={"test_dirs": ["tests"]})
    made = next(row for row in _built(root)[CHANGES] if row["keys"] == ["PLOT-5"])
    assert made["files"] == [SEEDS, "garden/trays.py"], "a deleted file did change"
    assert made["methods"] == [["garden/trays.py", "fill"]], "its functions are gone"
    assert made["tests"] == ["tests/test_trays.py"]


def test_ac1_a_request_gives_a_title_and_a_cause_only_where_it_states_one(tmp_path: Path) -> None:
    root = garden(tmp_path)
    more = {
        "number": 9,
        "title": "PLOT-4 stop an xss for north (#9)",
        "mergedAt": "2030-01-03T00:00:00Z",
        "body": "PLOT-4: https://x.example.org/PLOT-4\nThis is no regression from #5.\n",
    }
    (root / "merged.json").write_text(json.dumps([*MERGED, more]), encoding="utf-8")
    last = _built(root)[REQUESTS][-1]
    assert (last["ticket_title"], last["broke"]) == ("", [])
    assert (last["title"], last["hidden"], last["region"]) == ("", True, "North")


def test_ac1_a_table_only_a_test_names_was_not_changed(tmp_path: Path) -> None:
    root = garden(tmp_path)
    more = {SEEDS: "Q = 'SELECT 1 FROM tray'\n", "tests/test_q.py": "Q = 'SELECT 1 FROM sample'\n"}
    save(root, more, "fix: PLOT-5 read the trays")
    _config(root, briefing={"test_dirs": ["tests"]})
    made = next(row for row in _built(root)[CHANGES] if row["keys"] == ["PLOT-5"])
    assert made["tables"] == ["tray"]


def test_ac1_a_record_is_read_through_its_anchors_and_bold_labels(tmp_path: Path) -> None:
    root = garden(tmp_path)
    text = (
        "# Frost cover\n\n**Region(s):** both\n**Tested by:** one gardener who has a long name\n\n"
        '## Smoke\n\n<a id="frost"></a>\n### Frost cover, back garden\n\n'
        "The cover stays on until the last night of frost.\n"
    )
    save(root, {"notes/PLOT-5.md": text}, "docs: PLOT-5")
    rows = [row for row in _built(root)[ROWS] if row["doc"] == "notes/PLOT-5.md"]
    assert [(row["head"], row["region"]) for row in rows] == [("Frost cover, back garden", "both")]


def test_ac2_a_ticket_title_with_a_security_label_hides_the_request(tmp_path: Path) -> None:
    root = garden(tmp_path)
    more = {
        "number": 9,
        "title": "PLOT-5 check the gate (#9)",
        "mergedAt": "2030-01-03T00:00:00Z",
        "body": "[PLOT-5](https://x.example.org) - [Security] Anyone opens the gate\n"
        "## Summary\nThe gate asks who is there.\n",
    }
    (root / "merged.json").write_text(json.dumps([*MERGED, more]), encoding="utf-8")
    last = _built(root)[REQUESTS][-1]
    assert (last["hidden"], last["title"], last["summary"]) == (True, "", "")


def test_ac2_security_text_goes_on_no_file(tmp_path: Path) -> None:
    given = _built(garden(tmp_path))
    assert "xss" not in json.dumps(given)
    left = next(row for row in given[CHANGES] if row["keys"] == ["PLOT-4"])
    assert left["title"] == "" and left["files"] == [SEEDS]


def test_ac2_the_name_of_a_published_weakness_is_about_security(tmp_path: Path) -> None:
    root = garden(tmp_path)
    save(root, {SEEDS: "def sow():\n    return 3\n"}, "fix: PLOT-5 patch CVE-2030-0001")
    assert "CVE-" not in json.dumps(_built(root))


def test_ac2_a_hidden_ticket_reaches_no_file(tmp_path: Path) -> None:
    given = _built(garden(tmp_path, "PLOT-9"), "PLOT-9")
    text = json.dumps(given)
    assert "PLOT-9" not in text and "greenhouse" not in text
    assert given[REQUESTS][-1]["broke"] == [5], "the number of its pull request goes too"


@pytest.mark.usefixtures("no_graph")
def test_ac3_a_second_repo_gets_its_page_from_settings_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = garden(tmp_path)
    assert cli.main(["--repo", str(root), "brief-build"]) == 0
    said = capsys.readouterr()
    assert "SQL object(s)" in said.out and "reading" not in said.out
    steps = [line.split("] ")[1] for line in said.err.splitlines() if line.startswith("[")]
    assert steps[0] == "reading the changes from git" and steps[-1] == "done", "each step (538)"
    assert cli.main(["--repo", str(root), "brief", TITLE]) == 0
    page = capsys.readouterr().out
    assert "MEANT TO BE SO, NOT A BUG: PLOT-3 A covered bed is never watered" in page
    assert f"- {BEDS} (PLOT-3" in page and f"WateringPlan: {WATER}" in page


@pytest.mark.usefixtures("no_graph")
def test_ac2_a_ticket_hidden_after_the_build_stops_the_page_and_its_data_goes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = garden(tmp_path)
    run = ["--repo", str(root)]
    assert cli.main([*run, "brief-build"]) == 0
    hide(root, "PLOT-9")
    assert cli.main([*run, "brief", TITLE]) == cli.BRIEF_FAILED
    said = capsys.readouterr().err
    assert "run code-atlas-wiki brief-build" in said and "PLOT-9" not in said
    cli.main([*run, "records"])
    assert not (root / DATA / ROWS).exists(), "any writing command drops the stale data"
    assert cli.main([*run, "brief-build"]) == 0
    assert cli.main([*run, "brief", "Greenhouse label"]) == 0
    assert "PLOT-9" not in capsys.readouterr().out


@pytest.mark.usefixtures("no_graph")
def test_ac2_a_hidden_key_in_the_code_or_a_file_name_stays_off_the_page(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = garden(tmp_path, "PLOT-9")
    noted = "# PLOT-9 and PLOT-8 were here\ndef dry_bed():\n    return 0\n"
    save(root, {"garden/plot_9_dry_bed.py": noted}, "fix: PLOT-8 dry bed watering")
    assert cli.main(["--repo", str(root), "brief-build"]) == 0
    on = ["--on", "garden/plot_9_dry_bed.py"]
    assert cli.main(["--repo", str(root), "brief", TITLE, *on]) == 0
    page = capsys.readouterr().out.lower()
    assert "plot-9" not in page and "plot_9" not in page and "plot-8" in page


@pytest.mark.usefixtures("no_graph")
def test_ac4_a_build_of_the_past_knows_nothing_later(tmp_path: Path) -> None:
    root = garden(tmp_path)
    old = run_git(root, "rev-parse", "HEAD~2")
    (root / "merged.json").write_text(
        json.dumps([MERGED[0] | {"mergedAt": "2020-01-02T00:00:00Z"}, MERGED[1]]), encoding="utf-8"
    )
    given = _built(root, commit=old)
    assert [row["keys"] for row in given[CHANGES]] == [["PLOT-3"], []]
    assert [row["number"] for row in given[REQUESTS]] == [7]
    assert not (root / DATA / ROWS).exists(), "today's data is another folder"


@pytest.mark.parametrize(
    ("setting", "said"),
    [
        ({"code_dirs": ["nowhere"], "sql": {}}, "no change under nowhere"),
        ({"record_dirs": ["nowhere"]}, "no Markdown record under nowhere"),
        ({"requests": "nowhere.json"}, r"nowhere\.json cannot be read"),
        ({"requests": "empty.json"}, r"empty\.json holds no pull request"),
        ({"sql": {"dirs": ["nowhere"]}}, "no file under nowhere"),
        ({"data_dir": "open"}, "open/ is not gitignored"),
    ],
)
def test_ac5_a_missing_or_empty_input_stops_the_build(
    tmp_path: Path, setting: dict[str, Any], said: str
) -> None:
    root = garden(tmp_path)
    (root / "empty.json").write_text("[]", encoding="utf-8")
    _config(root, briefing=setting)
    with pytest.raises(BriefingError, match=said):
        build(load_config(root), frozenset())
    assert not (root / DATA / "built.json").exists()


def test_ac5_a_git_failure_stops_the_build(tmp_path: Path) -> None:
    root = garden(tmp_path)
    with pytest.raises(BriefingError, match="git could not read the history"):
        build(load_config(root), frozenset(), "0" * 40)


def test_ac2_names_are_masked_as_the_config_asks(tmp_path: Path) -> None:
    root = garden(tmp_path)
    note = FIRST[NOTE] + "\nThe gardener Rosalind Fernsby saw the dry bed on the first day.\n"
    save(root, {NOTE: note}, "docs: PLOT-3 note")
    run_git(root, "commit", "-q", "--allow-empty", "-m", "x")
    (root / "wiki/terms.txt").write_text("person: Rosalind Fernsby\n", encoding="utf-8")
    with (root / ".git/info/exclude").open("a", encoding="utf-8") as listed:
        listed.write("/wiki/terms.txt\n")
    _config(root, redaction={"mode": "redact", "terms_file": "wiki/terms.txt"})
    text = json.dumps(_built(root))
    assert "Rosalind" not in text and "Person A saw the dry bed" in text
    _config(root, redaction={"mode": "code-only"})
    with pytest.raises(BriefingError, match="code-only"):
        build(load_config(root), frozenset())
    assert cli.main(["--repo", str(root), "brief", TITLE]) == cli.BRIEF_FAILED, "the old data"


def test_the_diff_reader_skips_comments_and_reads_declarations(tmp_path: Path) -> None:
    made = settings(load_config(garden(tmp_path)))
    diff = (
        "diff --git a/a b.py b/a b.py\n--- a/a b.py\n+++ b/a b.py\n"
        "@@ -1 +1 @@ def old(self):\n+# from ignored\n@@ -3 +3 @@ def used(self):\n"
        "+    run('select 1 from Bed -- join Tray')\n+    def fresh(self):\n+++ x\n"
    )
    found = touched(diff, made)
    assert found.files == ["a b.py"] and found.tables == {"bed"}
    assert found.methods == {("a b.py", "used"), ("a b.py", "fresh")}
    text = "-- create view No\nCREATE OR ALTER PROCEDURE [dbo].[Yes] AS\nPRINT 'create view No'\n"
    assert defined(text) == ["Yes"]
    assert unversioned("sql/V012__plan.sql") == unversioned("sql/V13__plan.sql") == "plan.sql"
