"""Wiki stale flags and ``capabilities.toml`` (472): 384 fingerprints judge what a page cites.

Proving path is integration: a synthetic git repo indexed through the real Python adapter, so each
``body_hash`` is the adapter's own (recalled ``area:body_hash``), read through ``code_atlas.query``
(kept loaded, `warm_query.py`). Every page, ticket and name is invented (R2.4, epic 465 D7). Each
fail-closed guard is paired with a positive control on the same shape (R6.5).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest

from code_atlas.config import load_config as load_atlas_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from tests.python_adapter_cli import CLI
from tests.wiki_trackers import hide
from wiki_kit import cli, graph, stale
from wiki_kit.config import CONFIG_NAME, WikiConfig, load_config
from wiki_kit.shards import write_shard
from wiki_kit.stale import StaleError

pytestmark = CLI.availability
NONE: frozenset[str] = frozenset()

ORDERS = (
    "class Orders:\n"
    "    def place(self, a):\n"
    "        # keep\n"
    "        return a + 1\n"
    "\n"
    "    def cancel(self, a):\n"
    "        return a - 1\n"
)
PLACE_EDITED = ORDERS.replace("return a + 1", "return a + 2")
CANCEL_EDITED = ORDERS.replace("return a - 1", "return a - 2")
COMMENT_ONLY = ORDERS.replace("# keep", "# reworded, nothing else")
PLACE = "src.orders.Orders::place"

PAGE = """---
module: orders
revision: {revision}
tickets: [1]
kit: test
---
Orders take and cancel requests.

## Placing an order

Placing adds one ([#1](https://example.test/issues/1)).

## The file

The service lives in `src/orders.py:1-7`, see [the guide](docs/guide.md:3).

```python
src/orders.py:2 is code here, not a citation
```
"""


class Repo:
    """A git repo indexed by the Python adapter, with a wiki beside it."""

    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.root = root
        root.mkdir(parents=True)
        argv = ", ".join(json.dumps(part) for part in (*CLI.entry_argv, "--server"))
        (root / ".code-atlas.toml").write_text(
            f"[adapter_cmd]\n{CLI.name} = [{argv}]\n", encoding="utf-8"
        )
        (root / ".gitignore").write_text(".code-atlas/\nwiki/\n", encoding="utf-8")
        self.git("init", "-q")
        self.git("config", "user.email", "t@t")
        self.git("config", "user.name", "t")
        env = {
            "CA_TRUST_PROJECT_FILE": "1",
            "CA_WORKERS": "1",
            "CA_DB_PATH": str(root / ".code-atlas" / "graph.db"),
        }
        self.env = env
        self.enter(monkeypatch)
        config = {
            "schema_version": 1,
            "tracker": {
                "kind": "github",
                "project": "example-org/example-repo",
                "key_pattern": "#([0-9]+)",
            },
        }
        (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
        hide(root)

    def enter(self, monkeypatch: pytest.MonkeyPatch) -> None:
        for key, value in {**self.env, "CLAUDE_PROJECT_DIR": str(self.root)}.items():
            monkeypatch.setenv(key, value)

    def git(self, *args: str) -> str:
        done = subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        return done.stdout.decode().strip()

    def commit(self, source: str, *, build: bool = True) -> str:
        target = self.root / "src" / "orders.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "edit")
        if build:
            atlas = load_atlas_config(self.root, self.env)
            with GraphStore(atlas.db_path) as store:
                assert full_build(atlas, store).nodes > 0
        return self.git("rev-parse", "HEAD")

    @property
    def config(self) -> WikiConfig:
        return load_config(self.root)

    @property
    def page(self) -> Path:
        return self.root / "wiki" / "pages" / "orders.md"

    @property
    def toml(self) -> Path:
        return self.root / "wiki" / "capabilities.toml"


@pytest.fixture(scope="module")
def first_run(tmp_path_factory: pytest.TempPathFactory) -> tuple[Repo, Path]:
    """The repo after its first ``stale`` run, and a saved copy each test starts from (545)."""
    base = tmp_path_factory.mktemp("stale")
    with pytest.MonkeyPatch.context() as patch:
        made = _first_run(base / "repo", patch)
    shutil.copytree(made.root, base / "saved")
    return made, base / "saved"


@pytest.fixture
def repo(first_run: tuple[Repo, Path], monkeypatch: pytest.MonkeyPatch) -> Repo:
    made, saved = first_run
    shutil.rmtree(made.root)
    shutil.copytree(saved, made.root)
    made.enter(monkeypatch)
    return made


def _first_run(root: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    """The page written at the first revision, its snapshot taken by a first ``stale`` run."""
    made = Repo(root, monkeypatch)
    base = made.commit(ORDERS)
    made.page.parent.mkdir(parents=True)
    made.page.write_text(PAGE.format(revision=base), encoding="utf-8")
    fragment = {
        "schema_version": 1,
        "id": "1/1",
        "ticket": "1",
        "fact": "Placing adds one.",
        "quote": "adds one",
        "module": "orders",
        "anchors": [PLACE],
    }
    write_shard(made.root, made.root / "wiki" / "fragments" / "2026-03.jsonl", [fragment])
    outcome = stale.stale(made.config, NONE)
    assert outcome.snapshot == "written"
    assert (made.root / "wiki" / "snapshots" / f"{base}.json").is_file()
    assert outcome.counts == {"none": 1, "weak": 0, "strong": 0}
    return made


def flags(page: Path) -> dict[str, str]:
    """``section heading -> level`` for every flag line on the page."""
    out, heading = {}, "(top)"
    for line in page.read_text(encoding="utf-8").split("\n"):
        if line.startswith("## "):
            heading = line[3:]
        elif match := re.match(r"^> \*\*Stale \((\w+)\)\*\*", line):
            out[heading] = match.group(1)
    return out


# --------------------------------------------------------------------------- AC1


def test_a_cited_body_edit_flags_strong(repo: Repo) -> None:
    """The cited symbol's body changes: its section strong; the cited file's section weak."""
    repo.commit(PLACE_EDITED)
    outcome = stale.stale(repo.config, NONE)
    assert flags(repo.page) == {"Placing an order": "strong", "The file": "weak"}
    assert outcome.counts == {"none": 0, "weak": 0, "strong": 1}
    assert f"`{PLACE}` body_changed" in repo.page.read_text(encoding="utf-8")


def test_an_uncited_edit_in_a_cited_file_flags_weak(repo: Repo) -> None:
    repo.commit(CANCEL_EDITED)
    stale.stale(repo.config, NONE)
    assert flags(repo.page) == {"The file": "weak"}


def test_a_comment_only_edit_flags_nothing(repo: Repo) -> None:
    before = repo.page.read_bytes()
    repo.commit(COMMENT_ONLY)
    stale.stale(repo.config, NONE)
    assert flags(repo.page) == {}
    assert repo.page.read_bytes() == before


def test_a_flag_clears_when_the_body_returns(repo: Repo) -> None:
    original = repo.page.read_text(encoding="utf-8")
    repo.commit(PLACE_EDITED)
    stale.stale(repo.config, NONE)
    assert flags(repo.page)  # positive control: the edit flagged
    repo.commit(ORDERS)
    stale.stale(repo.config, NONE)
    assert flags(repo.page) == {}
    assert repo.page.read_text(encoding="utf-8") == original


def test_a_hidden_tickets_fragment_cites_nothing(repo: Repo) -> None:
    hide(repo.root, "1")
    repo.commit(PLACE_EDITED)
    assert cli.main(["--repo", str(repo.root), "stale"]) == cli.OK
    assert flags(repo.page) == {"The file": "weak"}


def test_the_section_parser_reads_links_citations_and_fences(repo: Repo) -> None:
    page = stale.read_page(repo.page, repo.root, re.compile("#([0-9]+)"))
    top, placing, file = page.sections
    assert (top.tickets, top.paths) == (set(), set())
    assert (placing.tickets, placing.paths) == ({"1"}, set())
    assert (file.tickets, file.paths) == (set(), {"src/orders.py"})  # not the link URL nor fence


# --------------------------------------------------------------------------- AC2


def test_a_rerun_gives_the_same_bytes(repo: Repo) -> None:
    repo.commit(PLACE_EDITED)
    stale.stale(repo.config, NONE)
    first = (repo.page.read_bytes(), repo.toml.read_bytes())
    assert stale.stale(repo.config, NONE).snapshot == "kept"
    assert (repo.page.read_bytes(), repo.toml.read_bytes()) == first


def test_capabilities_toml_reads_back(repo: Repo) -> None:
    head = repo.commit(PLACE_EDITED)
    stale.stale(repo.config, NONE)
    data = tomllib.loads(repo.toml.read_text(encoding="utf-8"))
    base = re.search(r"revision: (\w+)", repo.page.read_text(encoding="utf-8"))
    assert base is not None
    assert data == {
        "schema_version": 1,
        "revision": head,
        "capability": [
            {
                "name": "orders",
                "page": "pages/orders.md",
                "revision": base.group(1),
                "stale": "strong",
                "paths": ["src/orders.py"],
                "symbols": [PLACE],
                "strong": [PLACE],
                "weak": [
                    "src.orders.Orders",
                    PLACE,
                ],
            }
        ],
    }


def test_a_toml_string_escapes_what_toml_forbids() -> None:
    text = 'a"b\\c\nd\x7fé'
    assert tomllib.loads(f"v = {stale._string(text)}")["v"] == text


def test_no_pages_writes_the_header_alone(repo: Repo) -> None:
    repo.page.unlink()
    assert stale.stale(repo.config, NONE).counts == {"none": 0, "weak": 0, "strong": 0}
    assert tomllib.loads(repo.toml.read_text(encoding="utf-8")) == {
        "schema_version": 1,
        "revision": repo.git("rev-parse", "HEAD"),
    }


# --------------------------------------------------------------------------- R1: fail closed


def _reply(monkeypatch: pytest.MonkeyPatch, line: dict[str, Any]) -> None:
    real = subprocess.run

    def run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if not any(part.startswith("--changed-since=") for part in argv):
            return real(argv, **kwargs)
        return subprocess.CompletedProcess(argv, 3, json.dumps(line) + "\n", "")

    monkeypatch.setattr(graph.subprocess, "run", run)


def test_an_unknown_verdict_status_fails_closed(
    repo: Repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo.commit(PLACE_EDITED)
    before = repo.page.read_bytes()
    _reply(monkeypatch, {"subject": PLACE, "qname": PLACE, "status": "body_changed"})
    stale.stale(repo.config, NONE)  # positive control: a known status is read
    repo.page.write_bytes(before)
    _reply(monkeypatch, {"subject": PLACE, "qname": PLACE, "status": "rewritten"})
    with pytest.raises(StaleError, match="status stale does not know"):
        stale.stale(repo.config, NONE)
    _reply(monkeypatch, {"subject": "nobody.asked", "qname": PLACE, "status": "unchanged"})
    with pytest.raises(StaleError, match="nobody asked about"):
        stale.stale(repo.config, NONE)
    assert repo.page.read_bytes() == before
    assert cli.main(["--repo", str(repo.root), "stale"]) == cli.STALE_FAILED


def test_a_page_without_its_snapshot_fails(repo: Repo) -> None:
    repo.commit(PLACE_EDITED)
    before = repo.page.read_bytes()
    for snapshot in (repo.root / "wiki" / "snapshots").glob("*.json"):
        snapshot.unlink()
    repo.toml.unlink()
    with pytest.raises(StaleError, match="no snapshot"):
        stale.stale(repo.config, NONE)
    assert repo.page.read_bytes() == before
    assert not repo.toml.exists()
    assert not list((repo.root / "wiki" / "snapshots").glob("*.json"))


def test_a_stale_graph_is_refused(repo: Repo) -> None:
    repo.commit(PLACE_EDITED, build=False)
    with pytest.raises(StaleError, match="not current"):
        stale.stale(repo.config, NONE)
    assert cli.main(["--repo", str(repo.root), "stale"]) == cli.STALE_FAILED


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("# no front matter\n", "no front matter", id="no-front-matter"),
        pytest.param("---\nmodule: orders\n", "never closed", id="unclosed"),
        pytest.param("---\nrevision: {rev}\n---\n", "names no module", id="no-module"),
        pytest.param("---\nmodule: orders\nrevision: abc\n---\n", "full commit id", id="short"),
    ],
)
def test_a_page_the_parser_does_not_expect_fails(repo: Repo, text: str, message: str) -> None:
    repo.page.write_text(text.format(rev=repo.git("rev-parse", "HEAD")), encoding="utf-8")
    with pytest.raises(StaleError, match=message):
        stale.stale(repo.config, NONE)


def test_a_malformed_fragment_fails(repo: Repo) -> None:
    shard = repo.root / "wiki" / "fragments" / "2026-03.jsonl"
    write_shard(repo.root, shard, [{"id": "1/1", "ticket": "1", "module": "orders"}])
    with pytest.raises(StaleError, match="no ticket, module or anchors"):
        stale.stale(repo.config, NONE)


@pytest.mark.cold_query
def test_the_fingerprint_spawns_are_argv_lists_with_flag_values(
    repo: Repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[list[str], dict[str, Any]]] = []
    real = subprocess.run

    def spy(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        if argv[:3] == graph.QUERY_ARGV:
            seen.append((argv, kwargs))
        return real(argv, **kwargs)

    repo.commit(PLACE_EDITED)
    monkeypatch.setattr(graph.subprocess, "run", spy)
    stale.stale(repo.config, NONE)
    tails = [argv[3:] for argv, _ in seen]
    assert len(tails) == 3
    assert tails[1] == ["--snapshot-symbols=-"]
    assert tails[2][0].startswith("--changed-since=")
    assert tails[2][1:] == [f"--qname={PLACE}", "--path=src/orders.py"]
    assert all(not kwargs.get("shell") and kwargs["timeout"] > 0 for _, kwargs in seen)


def test_an_anchor_on_a_file_without_symbols_is_a_cited_file(repo: Repo) -> None:
    """A fragment anchored on a doc file git holds is a path, never an unknown symbol."""
    (repo.root / "docs").mkdir()
    (repo.root / "docs" / "guide.md").write_text("guide\n", encoding="utf-8")
    base = repo.commit(ORDERS)
    repo.page.write_text(PAGE.format(revision=base), encoding="utf-8")
    shard = repo.root / "wiki" / "fragments" / "2026-03.jsonl"
    row = {"id": "1/1", "ticket": "1", "module": "orders", "anchors": ["docs/guide.md"]}
    write_shard(repo.root, shard, [row])
    stale.stale(repo.config, NONE)  # takes the snapshot at the new base
    repo.commit(COMMENT_ONLY)
    stale.stale(repo.config, NONE)
    assert flags(repo.page) == {}
    write_shard(repo.root, shard, [{**row, "anchors": ["docs.guide.nothing"]}])
    stale.stale(repo.config, NONE)  # control: a name git does not hold is a symbol, unknown
    assert flags(repo.page) == {"Placing an order": "weak"}


def test_two_pages_for_one_module_fail(repo: Repo) -> None:
    (repo.page.parent / "orders-2.md").write_bytes(repo.page.read_bytes())
    with pytest.raises(StaleError, match="one page per module"):
        stale.stale(repo.config, NONE)
