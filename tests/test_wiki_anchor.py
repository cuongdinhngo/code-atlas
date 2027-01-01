"""The wiki anchor and trust tiers (470): tickets tied to commits, files, symbols and tables.

Proving path is integration: a synthetic git repo in ``tmp_path`` whose index is stamped by hand at
HEAD, read through ``code_atlas.query`` (kept loaded, `warm_query.py`) and the real ``git``. Every
ticket, commit and name here is invented (R2.4, epic 465 D7). Each fail-closed guard is paired with
a positive control on the same shape (R6.5).
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any, NamedTuple

import pytest

from code_atlas import gitutil
from code_atlas.store import INDEXED_SUFFIXES_KEY, LAST_COMMIT_KEY, LAST_REF_KEY, GraphStore
from tests.test_incremental import git
from tests.wiki_trackers import hide
from wiki_kit import anchor, cli, graph
from wiki_kit.anchor import AnchorError, anchor_problems, tokens
from wiki_kit.config import CONFIG_NAME, WikiConfig, load_config
from wiki_kit.shards import month_of, read_shard, write_shard

REPO = Path(__file__).resolve().parent.parent
KIT = REPO / "wiki_kit"
SCHEMAS = REPO / "docs" / "wiki-standard" / "schemas.md"
PR_URL = "https://example.test/pull/9"
NONE: frozenset[str] = frozenset()  # no hidden key

ORDERS = "<?php\nclass Orders {\n  function place() {}\n  function cancel() {}\n}\n"
ORDERS_FIXED = ORDERS.replace("function cancel() {}", "function cancel() { return; }")
LEGACY = "<?php\nclass Legacy {\n}\n"
REWRITTEN = "<?php // v2\nclass Old {} // v2\n// v2\n"
SCHEMA_SQL = "CREATE TABLE orders (\n  id INT\n);\n"


class World(NamedTuple):
    root: Path
    commits: dict[str, str]
    head: str


def _node(kind: str, name: str, qname: str, path: str, start: int, end: int) -> dict[str, object]:
    return {
        "kind": kind,
        "name": name,
        "qualified_name": qname,
        "file_path": path,
        "line_start": start,
        "line_end": end,
    }


def _commit(root: Path, files: dict[str, str | None], message: str) -> str:
    for path, body in files.items():
        target = root / path
        if body is None:
            target.unlink()
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD")


def _stamp(root: Path, indexed: dict[str, tuple[str, list[dict[str, object]]]]) -> None:
    """An index at HEAD; a file hash that is not its real bytes reads as a stale file."""
    db = root / ".code-atlas" / "graph.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    with GraphStore(db) as store:
        for path, (language, nodes) in indexed.items():
            digest = hashlib.sha256((root / path).read_bytes()).hexdigest()
            store.upsert_file(path, digest, language)
            store.replace_file_rows(path, nodes, [])
        store.set_meta(LAST_COMMIT_KEY, git(root, "rev-parse", "HEAD"))
        ref = gitutil.head_ref(root)
        if ref is not None:
            store.set_meta(LAST_REF_KEY, ref)
        store.set_meta(INDEXED_SUFFIXES_KEY, ".php,.sql")


def build_repo(root: Path) -> World:
    """Eight commits naming tickets 1-9 the way a squash-merge does, and an index at HEAD."""
    root.mkdir(parents=True)
    git(root, "init", "-q")
    (root / ".gitignore").write_text(".code-atlas/\n", encoding="utf-8")
    c: dict[str, str] = {}
    c["gone"] = _commit(root, {"old/gone.php": "<?php\n"}, "Add gone file")
    c["1"] = _commit(root, {"src/orders.php": ORDERS}, "Add orders service (#1)")
    c["2"] = _commit(root, {"db/schema.sql": SCHEMA_SQL}, "Add orders table (#2)")
    c["3"] = _commit(root, {"docs/NOTES.md": "notes\n"}, "Reword notes (#3)")
    c["4"] = _commit(root, {"src/legacy.php": LEGACY}, "Add legacy (#4)")
    c["99"] = _commit(root, {"src/legacy.php": REWRITTEN}, "Rewrite (#99)")
    c["9"] = _commit(root, {"src/orders.php": ORDERS_FIXED}, "Fix cancel (#9)")
    c["7"] = _commit(
        root,
        {
            "src/f1.php": "<?php\nclass F1 {}\n",
            "src/f2.php": "<?php\n",
            "src/f3.php": "<?php\n",
            "old/gone.php": None,
        },
        "Rework (#7)",
    )
    ns = "\\App\\"
    _stamp(
        root,
        {
            "src/orders.php": (
                "php",
                [
                    _node("File", "orders.php", "src/orders.php", "src/orders.php", 1, 5),
                    _node("Class", "Orders", ns + "Orders", "src/orders.php", 2, 5),
                    _node("Method", "place", ns + "Orders::place", "src/orders.php", 3, 3),
                    _node("Method", "cancel", ns + "Orders::cancel", "src/orders.php", 4, 4),
                ],
            ),
            "db/schema.sql": (
                "sql",
                [
                    _node("File", "schema.sql", "db/schema.sql", "db/schema.sql", 1, 3),
                    _node("Table", "orders", "orders", "db/schema.sql", 1, 3),
                ],
            ),
            "src/legacy.php": (
                "php",
                [
                    _node("File", "legacy.php", "src/legacy.php", "src/legacy.php", 1, 3),
                    _node("Class", "Old", ns + "Old", "src/legacy.php", 2, 3),
                ],
            ),
            "src/f1.php": (
                "php",
                [
                    _node("File", "f1.php", "src/f1.php", "src/f1.php", 1, 2),
                    _node("Class", "F1", ns + "F1", "src/f1.php", 2, 2),
                ],
            ),
            "src/f2.php": ("php", [_node("File", "f2.php", "src/f2.php", "src/f2.php", 1, 1)]),
            "src/f3.php": ("php", [_node("File", "f3.php", "src/f3.php", "src/f3.php", 1, 1)]),
        },
    )
    return World(root, c, git(root, "rev-parse", "HEAD"))


def _ticket(
    id: str,
    title: str,
    body: str = "",
    *,
    created: str = "2026-03-04T05:06:07Z",
    type: str = "issue",
    state: str = "open",
    url: str | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": id,
        "source": "github",
        "url": url or f"https://example.test/issues/{id}",
        "type": type,
        "title": title,
        "body": body,
        "state": state,
        "created": created,
        "updated": created,
        "labels": [],
    }


def tickets() -> list[dict[str, Any]]:
    april = "2026-04-09T10:00:00Z"
    return [
        _ticket("1", "Orders service"),
        _ticket("2", "Orders table"),
        _ticket("3", "Notes", "Related to `\\App\\Orders::place`"),
        _ticket("4", "Legacy", created=april),
        _ticket("5", "Slow", "Customers see slowness, maybe no_such_helper.", created=april),
        _ticket(
            "6",
            "Check cancel",
            "Look at `cancel`, the OrderService and missing_helper; see https://x.test/a_b_c",
            created=april,
        ),
        _ticket("7", "Rework"),
        _ticket("8", "Orders cancel is broken"),
        _ticket(
            "9",
            "Fix cancel",
            "Fixes #8",
            type="pull_request",
            state="merged",
            url=PR_URL,
        ),
    ]


def configure(root: Path, share: float | None = None) -> WikiConfig:
    config: dict[str, Any] = {
        "schema_version": 1,
        "tracker": {"kind": "github", "project": "example-org/example-repo"}
        | {"key_pattern": "#([0-9]+)"},
    }
    if share is not None:
        config["trust"] = {"a_resolved_share": share}
    (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
    hide(root)
    return load_config(root)


def seed(root: Path, rows: list[dict[str, Any]]) -> None:
    by_month: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_month.setdefault(month_of(row["created"]), []).append(row)
    for month, group in by_month.items():
        write_shard(root, root / "wiki" / "tickets" / f"{month}.jsonl", group)


def written(root: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for path in sorted((root / "wiki" / "anchors").glob("*.jsonl")):
        rows |= {r["id"]: r for r in read_shard(root, path)}
    return rows


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> World:
    made = build_repo(tmp_path_factory.mktemp("anchor") / "repo")
    seed(made.root, tickets())
    return made


@pytest.fixture
def fresh(world: World) -> World:
    """The shared repo with no anchors written yet."""
    anchors = world.root / "wiki" / "anchors"
    if anchors.exists():
        for path in anchors.iterdir():
            path.unlink()
        anchors.rmdir()
    return world


# --------------------------------------------------------------------------- AC1: every tier


def test_every_tier_from_a_synthetic_repo(fresh: World) -> None:
    counts = anchor.anchor(configure(fresh.root), NONE)
    rows = written(fresh.root)
    assert {i: r["tier"] for i, r in rows.items()} == {
        "1": "A", "2": "A", "3": "C", "4": "B", "5": "D", "6": "C", "7": "A", "8": "A", "9": "A",
    }  # fmt: skip
    assert counts == {"A": 5, "B": 1, "C": 2, "D": 1}
    ns, c = "\\App\\", fresh.commits
    # Ticket 1: cancel was rewritten by a later commit, so only what is still its own counts.
    assert rows["1"] | {"tier": "A"} == {
        "schema_version": 1, "id": "1", "commits": [c["1"]], "prs": [],
        "files": ["src/orders.php"], "symbols": [ns + "Orders", ns + "Orders::place"],
        "tables": [], "named": [], "unresolved": [], "tier": "A", "revision": fresh.head,
    }  # fmt: skip
    assert (rows["2"]["tables"], rows["2"]["symbols"]) == (["orders"], [])
    # Ticket 3: linked, but its one commit changed a file that is not code; the text names code.
    assert (rows["3"]["files"], rows["3"]["named"]) == ([], [ns + "Orders::place"])
    # Ticket 4: the file resolves, no line of it is still the ticket's: tier B.
    assert (rows["4"]["files"], rows["4"]["symbols"]) == (["src/legacy.php"], [])
    # Ticket 5: nothing resolves, and the unresolved name is kept apart.
    assert (rows["5"]["commits"], rows["5"]["unresolved"]) == ([], ["no_such_helper"])
    # Ticket 6: a bare CamelCase word that resolves to nothing is prose, a URL holds no name.
    assert (rows["6"]["named"], rows["6"]["unresolved"]) == (
        [ns + "Orders::cancel"],
        ["missing_helper"],
    )
    assert all(r["revision"] == fresh.head and anchor_problems(r) == [] for r in rows.values())


def test_anchors_land_in_the_month_of_the_ticket(fresh: World) -> None:
    anchor.anchor(configure(fresh.root), NONE)
    months = {
        p.name: sorted(r["id"] for r in read_shard(fresh.root, p))
        for p in (fresh.root / "wiki" / "anchors").glob("*.jsonl")
    }
    assert months == {
        "2026-03.jsonl": ["1", "2", "3", "7", "8", "9"],
        "2026-04.jsonl": ["4", "5", "6"],
    }


def test_a_merged_pr_links_its_issue(fresh: World) -> None:
    anchor.anchor(configure(fresh.root), NONE)
    issue, pull = written(fresh.root)["8"], written(fresh.root)["9"]
    assert issue["prs"] == [PR_URL] and issue["commits"] == [fresh.commits["9"]]
    assert issue["symbols"] == ["\\App\\Orders::cancel"] and issue["tier"] == "A"
    assert pull["commits"] == [fresh.commits["9"]] and pull["prs"] == []


@pytest.mark.parametrize(("share", "tier"), [(0.8, "A"), (0.81, "B")])
def test_the_share_boundary_splits_a_from_b(fresh: World, share: float, tier: str) -> None:
    """Ticket 7 resolves 3 files and a class and loses one deleted path: 4 of 5 anchors."""
    anchor.anchor(configure(fresh.root, share), NONE)
    row = written(fresh.root)["7"]
    assert (len(row["files"]), row["symbols"]) == (3, ["\\App\\F1"])
    assert row["tier"] == tier


def test_a_commit_link_in_the_ticket_counts(tmp_path: Path) -> None:
    made = build_repo(tmp_path / "repo")
    linked = _ticket("20", "Orders")
    linked["links"] = [{"rel": "commit", "target": made.commits["1"]}]
    seed(made.root, [linked, _ticket("21", "Orders", "x")])
    anchor.anchor(configure(made.root), NONE)
    rows = written(made.root)
    assert rows["20"]["commits"] == [made.commits["1"]] and rows["20"]["tier"] == "A"
    assert rows["21"]["commits"] == []


# --------------------------------------------------------------------------- AC2: no model


def test_only_anchor_writes_anchors() -> None:
    """No kit module but anchor.py names the ``anchors`` directory, so none can write there."""
    naming = []
    for path in sorted(KIT.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        # A fragment's ``anchors`` field read with ``row.get("anchors")`` names no directory (472),
        # nor does it as a member of a field-name set (474).
        keys = {
            id(n.args[0])
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "get"
            and n.args
        } | {id(e) for n in ast.walk(tree) if isinstance(n, ast.Set) for e in n.elts}
        if any(
            isinstance(n, ast.Constant) and n.value == "anchors" and id(n) not in keys
            for n in ast.walk(tree)
        ):
            naming.append(path.name)
    assert naming == ["anchor.py"]


def test_a_rerun_gives_the_same_bytes(fresh: World) -> None:
    config = configure(fresh.root)
    anchor.anchor(config, NONE)
    first = {p.name: p.read_bytes() for p in (fresh.root / "wiki" / "anchors").glob("*.jsonl")}
    anchor.anchor(config, NONE)
    second = {p.name: p.read_bytes() for p in (fresh.root / "wiki" / "anchors").glob("*.jsonl")}
    assert first and first == second


def test_a_month_no_ticket_falls_in_any_more_is_removed(tmp_path: Path) -> None:
    made = build_repo(tmp_path / "repo")
    seed(made.root, tickets())
    anchor.anchor(configure(made.root), NONE)
    stale = made.root / "wiki" / "tickets" / "2026-04.jsonl"
    stale.unlink()
    anchor.anchor(configure(made.root), NONE)
    assert sorted(p.name for p in (made.root / "wiki" / "anchors").glob("*")) == ["2026-03.jsonl"]


# --------------------------------------------------------------------------- R6.5: fail closed


def _reply(monkeypatch: pytest.MonkeyPatch, stdout: str, code: int = 0) -> None:
    real = subprocess.run

    def run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if argv != graph.BATCH_ARGV:
            return real(argv, **kwargs)
        return subprocess.CompletedProcess(argv, code, stdout, "boom\n")

    monkeypatch.setattr(graph.subprocess, "run", run)


BAD_REPLIES = [
    pytest.param("", 0, "answered 0 line", id="short"),
    pytest.param("[1]\n", 0, "not a JSON object", id="non-object"),
    pytest.param("{nope\n", 0, "not JSON", id="not-json"),
    pytest.param('{"indexed": true}\n{"indexed": true}\n', 0, "answered 2 line", id="long"),
    pytest.param('{"indexed": true}\n', 1, "exited 1: boom", id="exit"),
]


@pytest.mark.parametrize(("stdout", "code", "message"), BAD_REPLIES)
def test_a_bad_batch_reply_fails_closed(
    fresh: World, monkeypatch: pytest.MonkeyPatch, stdout: str, code: int, message: str
) -> None:
    config = configure(fresh.root)
    assert graph.ask(fresh.root, [("get_index_status", {})])[0]["staleness"] == "current"
    _reply(monkeypatch, stdout, code)
    with pytest.raises(AnchorError, match=message):
        anchor.anchor(config, NONE)
    assert not (fresh.root / "wiki" / "anchors").exists()
    assert cli.main(["--repo", str(fresh.root), "anchor"]) == cli.ANCHOR_FAILED


@pytest.mark.parametrize(
    "answer",
    [{"error": "bad args", "results": []}, {"results": {}}, {"results": [1]}, {}],
    ids=["error", "not-a-list", "not-objects", "no-results"],
)
def test_an_unexpected_tool_answer_fails_closed(answer: dict[str, Any]) -> None:
    with pytest.raises(AnchorError, match="something unexpected"):
        anchor._rows(answer)
    assert anchor._rows({"results": [{"qname": "a"}]}) == [{"qname": "a"}]  # control


def test_a_graph_that_never_answers_fails_closed(
    fresh: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def hang(argv: list[str], **kwargs: Any) -> None:
        raise subprocess.TimeoutExpired(argv, 1)

    monkeypatch.setattr(graph.subprocess, "run", hang)
    with pytest.raises(AnchorError, match="no answer"):
        anchor.anchor(configure(fresh.root), NONE)


@pytest.mark.cold_query
def test_the_batch_spawn_is_an_argv_list_with_the_repo_named(
    fresh: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}
    real = subprocess.run

    def spy(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        seen.update(kwargs, argv=argv)
        return real(argv, **kwargs)

    monkeypatch.setattr(graph.subprocess, "run", spy)
    graph.ask(fresh.root, [("get_index_status", {})])
    assert seen["argv"][1:] == ["-m", "code_atlas.query", "--batch", "-"]
    assert not seen.get("shell") and seen["timeout"] > 0
    assert seen["env"]["CLAUDE_PROJECT_DIR"] == str(fresh.root)


def test_a_stale_graph_is_refused(tmp_path: Path) -> None:
    made = build_repo(tmp_path / "repo")
    seed(made.root, tickets())
    config = configure(made.root)
    assert anchor.anchor(config, NONE)  # positive control: the same repo, current, anchors
    for path in (made.root / "wiki" / "anchors").glob("*"):
        path.unlink()
    _commit(made.root, {"src/orders.php": ORDERS_FIXED + "// later\n"}, "Later (#1)")
    with pytest.raises(AnchorError, match="not current"):
        anchor.anchor(config, NONE)
    assert list((made.root / "wiki" / "anchors").glob("*")) == []
    assert cli.main(["--repo", str(made.root), "anchor"]) == cli.ANCHOR_FAILED


def test_no_index_and_no_tickets_are_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    made = build_repo(tmp_path / "repo")
    configure(made.root)
    assert cli.main(["--repo", str(made.root), "anchor"]) == cli.ANCHOR_FAILED
    assert "no tickets" in capsys.readouterr().err
    seed(made.root, tickets())
    (made.root / ".code-atlas" / "graph.db").unlink()
    assert cli.main(["--repo", str(made.root), "anchor"]) == cli.ANCHOR_FAILED
    assert "graph query exited" in capsys.readouterr().err
    assert not (made.root / "wiki" / "anchors").exists()


def test_a_ticket_that_breaks_the_schema_is_refused(tmp_path: Path) -> None:
    made = build_repo(tmp_path / "repo")
    seed(made.root, [{**_ticket("1", "x"), "assignee": "someone"}])
    with pytest.raises(AnchorError, match="unknown field assignee"):
        anchor.anchor(configure(made.root), NONE)


def test_the_anchor_command_prints_the_tier_mix(
    fresh: World, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--repo", str(fresh.root), "anchor"]) == cli.OK
    assert "anchored 9 ticket(s): A=5 B=1 C=2 D=1" in capsys.readouterr().out


# --------------------------------------------------------------------------- the checker


def _schema_fields() -> list[str]:
    """The Anchor table's field names, read from the standard and never copied (R6.7)."""
    section = SCHEMAS.read_text(encoding="utf-8").split("## Anchor")[1].split("\n## ")[0]
    return re.findall(r"^\| `([a-z_]+)` \|", section, re.M)


def test_the_checker_reads_the_standards_field_set() -> None:
    fields = _schema_fields()
    assert len(fields) == 11 and set(fields) == anchor.FIELDS
    tier_row = next(
        line
        for line in SCHEMAS.read_text(encoding="utf-8").splitlines()
        if line.startswith("| `tier`")
    )
    assert set(re.findall(r"`([A-D])`", tier_row)) == set(anchor.TIERS)


def _good() -> dict[str, Any]:
    sha = "a" * 40
    return {
        "schema_version": 1, "id": "1", "commits": [sha], "prs": [], "files": ["a.php"],
        "symbols": ["x", "y"], "tables": [], "named": [], "unresolved": [], "tier": "A",
        "revision": sha,
    }  # fmt: skip


BROKEN = [
    pytest.param({"extra": 1}, "unknown field extra", id="extra-field"),
    pytest.param({"schema_version": 2}, "schema_version", id="version"),
    pytest.param({"schema_version": True}, "schema_version", id="bool-version"),
    pytest.param({"id": ""}, "id:", id="empty-id"),
    pytest.param({"tier": "E"}, "tier:", id="tier"),
    pytest.param({"tier": ["A"]}, "tier:", id="tier-list"),
    pytest.param({"revision": "main"}, "revision:", id="revision"),
    pytest.param({"commits": ["abc"]}, "full commit id", id="short-sha"),
    pytest.param({"symbols": ["y", "x"]}, "not sorted", id="unsorted"),
    pytest.param({"files": ["a", "a"]}, "not sorted", id="duplicate"),
    pytest.param({"named": "x"}, "named: must be a list", id="not-a-list"),
    pytest.param({"unresolved": [1]}, "unresolved: must be a list", id="non-string"),
    pytest.param({"tables": [""]}, "tables: must be a list", id="empty-string"),
]


def test_the_checker_refuses_each_broken_anchor() -> None:
    assert anchor_problems(_good()) == []  # positive control
    for field in _schema_fields():
        row = _good()
        del row[field]
        assert anchor_problems(row) == [f"missing {field}"], field


@pytest.mark.parametrize(("change", "message"), BROKEN)
def test_the_checker_names_each_planted_break(change: dict[str, Any], message: str) -> None:
    problems = anchor_problems(_good() | change)
    assert problems and any(message in p for p in problems), problems


def test_a_broken_row_is_never_written(fresh: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(anchor, "_tier", lambda *args: "Z")
    with pytest.raises(AnchorError, match="tier:"):
        anchor.anchor(configure(fresh.root), NONE)
    assert not (fresh.root / "wiki" / "anchors").exists()


# --------------------------------------------------------------------------- ticket text (H8)


def test_the_text_tokens_are_code_shaped_only() -> None:
    ticket = _ticket(
        "1",
        "The `Orders::place()` call",
        "See src/orders.php:12 and ../up/x.php and https://h.test/a/b.py; the snake_case_name "
        "helper, `\\App\\Orders::cancel`, Orders\\Service->run and UserRepo. Not v1.2/3.4.",
    )
    assert tokens(ticket) == {
        "Orders::place": "name",
        "src/orders.php": "path",
        "snake_case_name": "name",
        "\\App\\Orders::cancel": "name",
        "Orders\\Service->run": "name",
        "UserRepo": "camel",
    }


# --------------------------------------------------------------------------- the git readers


def _tiny(root: Path) -> list[str]:
    root.mkdir()
    git(root, "init", "-q")
    first = _commit(root, {"a.txt": "one\ntwo\n", "b.txt": "x\n"}, "first\n\nbody (#1)")
    second = _commit(root, {"a.txt": "one\nTWO\n", "b.txt": None}, "second")
    return [first, second]


def test_commit_log_reads_messages_and_paths(tmp_path: Path) -> None:
    first, second = _tiny(tmp_path / "r")
    log = gitutil.commit_log(tmp_path / "r", second)
    assert log is not None
    assert [(c.sha, c.paths) for c in log] == [
        (second, ("a.txt", "b.txt")),
        (first, ("a.txt", "b.txt")),
    ]
    assert log[1].message == "first\n\nbody (#1)\n"
    assert gitutil.commit_log(tmp_path / "r", "HEAD~1") is None  # not a full object id


def test_commit_log_diffs_a_merge_against_its_first_parent(tmp_path: Path) -> None:
    root = tmp_path / "r"
    _tiny(root)
    git(root, "checkout", "-q", "-b", "side")
    _commit(root, {"side.txt": "s\n"}, "side work")
    git(root, "checkout", "-q", "-")
    git(root, "merge", "-q", "--no-ff", "-m", "Merge side (#5)", "side")
    log = gitutil.commit_log(root, git(root, "rev-parse", "HEAD"))
    assert (
        log is not None
        and log[0].message.startswith("Merge side")
        and log[0].paths == ("side.txt",)
    )


@pytest.mark.parametrize("output", ["junk\0", "\x01" + "a" * 40 + "\x02m\x03\0\0", ""])
def test_commit_log_refuses_a_shape_it_did_not_ask_for(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, output: str
) -> None:
    _, second = _tiny(tmp_path / "r")
    monkeypatch.setattr(gitutil, "_run", lambda *a, **k: output)
    log = gitutil.commit_log(tmp_path / "r", second)
    assert log is None or output == ""  # an empty history is the one empty answer


def test_blame_names_the_commit_of_each_line(tmp_path: Path) -> None:
    first, second = _tiny(tmp_path / "r")
    assert gitutil.blame_commits(tmp_path / "r", second, "a.txt") == {1: first, 2: second}
    assert gitutil.blame_commits(tmp_path / "r", "HEAD", "a.txt") is None
    assert gitutil.blame_commits(tmp_path / "r", second, "missing.txt") is None


def test_blame_never_runs_a_textconv_driver(tmp_path: Path) -> None:
    root, marker = tmp_path / "r", tmp_path / "ran"
    root.mkdir()
    git(root, "init", "-q")
    _commit(root, {".gitattributes": "*.x diff=evil\n", "f.x": "a\n"}, "one")
    head = _commit(root, {"f.x": "b\n"}, "two")
    git(root, "config", "diff.evil.textconv", f"sh -c 'touch {marker}; cat \"$0\"'")
    # Control: git itself runs the driver on this repo, so the guard below can fail.
    subprocess.run(["git", "blame", head, "--", "f.x"], cwd=root, check=True, capture_output=True)
    assert marker.exists()
    marker.unlink()
    assert gitutil.blame_commits(root, head, "f.x") == {1: head}
    assert not marker.exists()
