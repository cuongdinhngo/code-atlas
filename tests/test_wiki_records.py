"""The exclusion gate and the records export (471).

Proving path is integration: the synthetic git repo and hand-stamped index of 470's tests, read
through the real ``git`` and ``code_atlas.query`` (kept loaded, `warm_query.py`), then 407's own
records reader. Every ticket, key and record here is synthetic (R2.4, epic 465 D7).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from code_atlas.records import exclude_ids, read_blocks
from tests.test_wiki_anchor import NONE, World, build_repo, configure, seed, tickets, written
from tests.wiki_trackers import HIDDEN_KEYS, github_config, hide, recorded_gh
from wiki_kit import cli, github, harvest
from wiki_kit.config import CONFIG_NAME, load_config
from wiki_kit.exclusion import ExclusionError, hidden, load
from wiki_kit.records import FIELDS, TIERS, RecordsError, record_problems, records
from wiki_kit.shards import read_shard, write_shard

REPO = Path(__file__).resolve().parent.parent
SCHEMAS = REPO / "docs" / "wiki-standard" / "schemas.md"
# These work without the file and say so on stderr (540, 541): tests/test_wiki_rules*.py.
NO_CONFIG = ("rules", "rules-check", "rules-changed", "ask", "feedback")
CONFIGURED = [name for name in ["config", *cli.COMMANDS] if name not in NO_CONFIG]
RECORDS = Path("wiki") / "records" / "tickets.jsonl"
# Ticket 6 ("Check cancel", tier C) is the one hidden below; its words appear nowhere else.
SECRET = "6"
SECRET_TEXT = ("Check cancel", "missing_helper", "issues/6")


def _run(root: Path, command: str) -> int:
    return cli.main(["--repo", str(root), command])


def _files(root: Path) -> dict[str, bytes]:
    """Every file the kit owns under ``wiki/``, the hidden-keys file aside."""
    wiki = root / "wiki"
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(wiki.rglob("*"))
        if p.is_file() and p.relative_to(root).as_posix() != HIDDEN_KEYS
    }


def _assert_absent(root: Path, *printed: str) -> None:
    """No file under ``wiki/`` and no printed line holds the secret ticket."""
    for name, data in _files(root).items():
        text = data.decode("utf-8")
        assert not any(word in text for word in SECRET_TEXT), name
        for row in read_shard(root, root / name) if name.endswith(".jsonl") else []:
            assert not hidden(row, frozenset({SECRET})), (name, row)
    for words in printed:
        assert not any(word in words for word in SECRET_TEXT)


@pytest.fixture(scope="module")
def anchored(tmp_path_factory: pytest.TempPathFactory) -> World:
    """470's world, anchored with nothing hidden: tickets and anchors under ``wiki/``."""
    made = build_repo(tmp_path_factory.mktemp("records") / "repo")
    seed(made.root, tickets())
    configure(made.root)
    assert _run(made.root, "anchor") == cli.OK
    return made


@pytest.fixture
def copy(anchored: World, tmp_path: Path) -> Path:
    """A private copy of the anchored repo; records reads shards only, so no index is needed."""
    root = tmp_path / "repo"
    shutil.copytree(anchored.root, root, symlinks=True)
    return root


# --------------------------------------------------------------------------- AC2: the gate


@pytest.mark.parametrize("command", CONFIGURED)
def test_a_missing_hidden_keys_file_stops_every_command(
    command: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    github_config(tmp_path)
    (tmp_path / HIDDEN_KEYS).unlink()
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if ".git" not in p.parts)
    assert _run(tmp_path, command) == cli.EXCLUSION_FAILED
    assert f"{HIDDEN_KEYS}: no hidden-keys file" in capsys.readouterr().err
    after = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if ".git" not in p.parts)
    assert after == before, "nothing is written"


def _tracked(root: Path) -> None:
    hide(root)
    subprocess.run(["git", "add", "-f", HIDDEN_KEYS], cwd=root, check=True)


def _unignored(root: Path) -> None:
    hide(root)
    (root / ".git" / "info" / "exclude").write_text("", encoding="utf-8")


def _not_a_repo(root: Path) -> None:
    hide(root)
    shutil.rmtree(root / ".git")


def _linked_out(root: Path) -> None:
    hide(root)
    outside = root.parent / "outside-keys"
    outside.write_text("1\n", encoding="utf-8")
    (root / HIDDEN_KEYS).unlink()
    (root / HIDDEN_KEYS).symlink_to(outside)


def _linked_in(root: Path) -> None:
    """A link to a file git tracks: the link is ignored, the list it reads is committed."""
    hide(root)
    (root / "keys.txt").write_text("1\n", encoding="utf-8")
    subprocess.run(["git", "add", "keys.txt"], cwd=root, check=True)
    (root / HIDDEN_KEYS).unlink()
    (root / HIDDEN_KEYS).symlink_to(root / "keys.txt")


BAD_STATES = [
    pytest.param(lambda root: None, "no hidden-keys file", id="missing"),
    pytest.param(_tracked, "is tracked by git", id="tracked"),
    pytest.param(_unignored, "is not gitignored", id="not-ignored"),
    pytest.param(_not_a_repo, "git cannot say", id="no-git"),
    pytest.param(_linked_out, "symbolic link", id="linked-out-of-the-repo"),
    pytest.param(_linked_in, "symbolic link", id="linked-to-a-tracked-file"),
]


@pytest.mark.parametrize("plant,message", BAD_STATES)
def test_the_gate_refuses_each_bad_state(plant: Any, message: str, tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    tracker = {"kind": "github", "project": "a/b", "key_pattern": "#([0-9]+)"}
    config = {"schema_version": 1, "tracker": tracker}
    (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
    plant(root)
    with pytest.raises(ExclusionError, match=message):
        load(load_config(root))


def test_the_gate_reads_407s_format_through_407s_parser(tmp_path: Path) -> None:
    github_config(tmp_path)
    keys = "# sensitive\n12  # a customer's incident\n\nFIELD-3\n"
    (tmp_path / HIDDEN_KEYS).write_text(keys, encoding="utf-8")
    assert load(load_config(tmp_path)) == exclude_ids(keys.encode()) == {"12", "FIELD-3"}


def test_an_empty_file_hides_nothing(tmp_path: Path) -> None:
    github_config(tmp_path)
    assert load(load_config(tmp_path)) == frozenset()


def test_the_drop_rule_reads_ids_tickets_and_fragment_ids() -> None:
    keys = frozenset({"6", "FIELD-3"})
    assert hidden({"id": "6"}, keys) and hidden({"id": 6}, keys)
    assert hidden({"id": "6/2", "ticket": "6"}, keys)
    assert hidden({"id": "x", "ticket": "FIELD-3"}, keys)
    assert not hidden({"id": "61"}, keys) and not hidden({"id": "FIELD-30"}, keys)
    assert not hidden({"title": "6"}, keys) and not hidden({"id": True}, keys)


# --------------------------------------------------------------------------- AC1: drop on read


def test_an_excluded_key_reaches_no_file_log_or_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    made = build_repo(tmp_path / "repo")
    seed(made.root, tickets())
    configure(made.root)
    hide(made.root, SECRET)
    assert _run(made.root, "anchor") == cli.OK
    assert _run(made.root, "records") == cli.OK
    out = capsys.readouterr()
    assert "anchored 8 ticket(s): A=5 B=1 C=1 D=1" in out.out
    assert "recorded 7 ticket(s): A=5 B=1 C=1" in out.out
    assert SECRET not in written(made.root)
    _assert_absent(made.root, out.out, out.err)


def test_a_hidden_pr_links_no_ticket(tmp_path: Path) -> None:
    """Ticket 9 is the merged PR that fixes 8: hidden, its commit and URL reach 8 no more."""
    made = build_repo(tmp_path / "repo")
    seed(made.root, tickets())
    configure(made.root)
    hide(made.root, "9")
    assert _run(made.root, "anchor") == cli.OK
    rows = written(made.root)
    assert "9" not in rows
    assert rows["8"]["prs"] == [] and rows["8"]["commits"] == [] and rows["8"]["tier"] != "A"


def test_harvest_drops_a_hidden_ticket_before_its_schema_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    github_config(tmp_path)

    def fetch(config: Any) -> list[dict[str, Any]]:
        rows = github.fetch_tickets(config, recorded_gh())
        rows[0]["author"] = "planted"  # breaks the schema: refused unless it is dropped first
        return rows

    monkeypatch.setitem(harvest.FETCHERS, "github", fetch)
    assert _run(tmp_path, "harvest") == cli.HARVEST_FAILED, "control: the broken row is refused"
    broken = fetch(load_config(tmp_path))[0]["id"]
    hide(tmp_path, broken)
    capsys.readouterr()
    assert _run(tmp_path, "harvest") == cli.OK
    out = capsys.readouterr()
    assert broken not in out.err
    shards = sorted((tmp_path / "wiki" / "tickets").glob("*.jsonl"))
    ids = {row["id"] for path in shards for row in read_shard(tmp_path, path)}
    assert ids and broken not in ids
    assert f"harvested {len(ids)} ticket(s)" in out.out


# --------------------------------------------------------------------------- purge


def test_a_key_added_later_is_purged_on_the_next_writing_run(copy: Path) -> None:
    assert _run(copy, "records") == cli.OK
    fragments = copy / "wiki" / "fragments" / "2026-04.jsonl"
    write_shard(copy, fragments, [{"id": "6/1", "ticket": "6"}, {"id": "4/1", "ticket": "4"}])
    before = _files(copy)
    assert any(SECRET_TEXT[0].encode() in data for data in before.values()), "control"
    hide(copy, SECRET)
    assert _run(copy, "config") == cli.OK
    assert _files(copy) == before, "a read command writes nothing; lint fails until a write"
    assert _run(copy, "records") == cli.OK
    after = _files(copy)
    _assert_absent(copy)
    assert read_shard(copy, fragments) == [{"id": "4/1", "ticket": "4"}]
    held = {name for name, data in before.items() if any(w.encode() in data for w in SECRET_TEXT)}
    untouched = sorted(set(before) - held - {fragments.relative_to(copy).as_posix()})
    assert untouched and all(after[name] == before[name] for name in untouched)


def test_a_shard_the_purge_cannot_read_stops_the_run(
    copy: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (copy / "wiki" / "fragments").mkdir()
    (copy / "wiki" / "fragments" / "2026-04.jsonl").write_text("{not json\n", encoding="utf-8")
    hide(copy, SECRET)
    assert _run(copy, "records") == cli.EXCLUSION_FAILED
    assert "cannot be purged" in capsys.readouterr().err


# --------------------------------------------------------------------------- R1: the records


def test_records_writes_tiers_a_to_c_in_the_407_shape(copy: Path) -> None:
    assert _run(copy, "records") == cli.OK
    rows = {r["id"]: r for r in read_shard(copy, copy / RECORDS)}
    tiers = {i: r["tier"] for i, r in written(copy).items()}
    assert set(rows) == {i for i, t in tiers.items() if t != "D"} and "5" not in rows
    assert all(record_problems(r) == [] for r in rows.values())
    ns = "\\App\\"
    assert rows["1"] == {
        "schema_version": 1,
        "id": "1",
        "title": "Orders service",
        "url": "https://example.test/issues/1",
        "targets": [ns + "Orders", ns + "Orders::place", "src/orders.php"],
        "tier": "A",
        "state": "open",
    }
    # Symbols, files, tables, then named; a table named in the text is listed once.
    assert rows["2"]["targets"] == ["db/schema.sql", "orders"]
    assert rows["3"]["targets"] == [ns + "Orders::place"]


def test_a_rerun_gives_the_same_bytes(copy: Path) -> None:
    assert _run(copy, "records") == cli.OK
    first = (copy / RECORDS).read_bytes()
    assert _run(copy, "records") == cli.OK
    assert (copy / RECORDS).read_bytes() == first


def _block() -> dict[str, Any]:
    text = SCHEMAS.read_text(encoding="utf-8").split("## Record")[1]
    found = re.search(r"```json\n(.*?)```", text, re.S)
    assert found is not None
    block: dict[str, Any] = json.loads(found.group(1))
    return block


def test_the_index_reads_the_records_and_the_same_exclusion(copy: Path) -> None:
    """407 reads the file with the standard's own block; one hidden-keys file feeds both."""
    assert _run(copy, "records") == cli.OK
    expected = {r["id"]: r for r in read_shard(copy, copy / RECORDS)}
    block = _block()["records"]
    [read] = read_blocks(block, "wiki", copy, lambda data: None)
    assert {r.id: (r.title, r.url, r.targets) for r in read.records} == {
        i: (r["title"], r["url"], tuple(r["targets"])) for i, r in expected.items()
    }
    assert {r.id: dict(r.attributes) for r in read.records} == {
        i: {"tier": r["tier"], "state": r["state"]} for i, r in expected.items()
    }
    hide(copy, SECRET)  # added after the export: 407 drops it at once, records on its next run
    [read] = read_blocks(block, "wiki", copy, lambda data: None)
    assert SECRET not in {r.id for r in read.records} and read.excluded == 1
    assert _run(copy, "records") == cli.OK
    [read] = read_blocks(block, "wiki", copy, lambda data: None)
    assert read.excluded == 0 and len(read.records) == len(expected) - 1


def test_records_refuses_anchors_out_of_step(
    copy: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    march = copy / "wiki" / "anchors" / "2026-03.jsonl"
    write_shard(copy, march, [r for r in read_shard(copy, march) if r["id"] != "1"])
    assert _run(copy, "records") == cli.RECORDS_FAILED
    assert "run `code-atlas-wiki anchor`" in capsys.readouterr().err
    assert not (copy / RECORDS).exists(), "nothing written"


def test_a_hidden_anchor_line_left_behind_is_not_a_mismatch(copy: Path) -> None:
    """Ticket 6 gone from tickets/ but its anchor line left: refused, unless 6 is hidden."""
    april = copy / "wiki" / "tickets" / "2026-04.jsonl"
    write_shard(copy, april, [r for r in read_shard(copy, april) if r["id"] != SECRET])
    with pytest.raises(RecordsError, match="0 ticket"):
        records(load_config(copy), NONE)
    assert records(load_config(copy), frozenset({SECRET})) == {"A": 5, "B": 1, "C": 1}


# --------------------------------------------------------------------------- the record shape


def _schema_fields() -> list[str]:
    table = SCHEMAS.read_text(encoding="utf-8").split("## Record")[1].split("```")[0]
    cells = re.findall(r"^\| (`[^|]+`) \|", table, re.M)
    return [name for cell in cells for name in re.findall(r"`([a-z_]+)`", cell)]


def test_the_checker_reads_the_standards_field_set() -> None:
    assert sorted(_schema_fields()) == sorted(FIELDS)
    assert TIERS == ("A", "B", "C")


def _good() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": "1",
        "title": "t",
        "url": "https://example.test/issues/1",
        "targets": ["b", "a"],
        "tier": "A",
        "state": "open",
    }


BROKEN = [
    pytest.param({"author": "x"}, "unknown field author", id="unknown"),
    pytest.param({"schema_version": 2}, "schema_version", id="version"),
    pytest.param({"schema_version": True}, "schema_version", id="bool-version"),
    pytest.param({"id": ""}, "id: must be", id="empty-id"),
    pytest.param({"url": None}, "url: must be", id="no-url"),
    pytest.param({"title": 3}, "title: must be", id="title"),
    pytest.param({"tier": "D"}, "tier: invalid", id="tier-d"),
    pytest.param({"targets": "a"}, "targets: must be", id="targets-type"),
    pytest.param({"targets": ["a", "a"]}, "duplicate", id="targets-dup"),
]


@pytest.mark.parametrize("change,message", BROKEN)
def test_the_checker_refuses_each_broken_record(change: dict[str, Any], message: str) -> None:
    assert record_problems(_good()) == []
    assert any(message in p for p in record_problems(_good() | change))


def test_a_missing_field_is_named() -> None:
    row = _good()
    del row["state"]
    assert record_problems(row) == ["missing state"]


def test_a_broken_record_is_never_written(copy: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import wiki_kit.records as module

    monkeypatch.setattr(module, "build", lambda t, line: _good() | {"id": t["id"], "tier": "D"})
    with pytest.raises(RecordsError, match="tier: invalid"):
        records(load_config(copy), NONE)
    assert not (copy / RECORDS).exists()
