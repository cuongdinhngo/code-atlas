"""``code-atlas-wiki lint`` (473, wiki kit K7b).

Proving path: a synthetic git repo with tickets, anchors, fragments and one page in ``tmp_path``,
read through the real CLI. Every ticket, id and file here is synthetic (R2.4, epic 465 D7).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.wiki_trackers import hide
from wiki_kit import cli, lint
from wiki_kit.config import CONFIG_NAME
from wiki_kit.shards import write_shard

PAY = "def refund():\n    return 1\n\n\ndef void():\n    return 0\n"
URL = "https://example.test/issues/{}"
PAGE = """---
module: pay
revision: {revision}
tickets: [1]
kit: 0
---

# pay

Refunds wait for payment, "Refunds follow payment confirmation." [#1]({url1})

- The refund code lives in src/pay.py:1.
{extra}
`src/pay.py:1-2`
```python
{code}
```
"""
CODE = "def refund():\n    return 1"


def _ticket(key: str, body: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": key,
        "source": "github",
        "url": URL.format(key),
        "type": "issue",
        "title": f"Ticket {key}",
        "body": body,
        "state": "open",
        "created": "2026-03-04T05:06:07Z",
        "updated": "2026-03-04T05:06:07Z",
        "labels": [],
    }


def _anchor(key: str, tier: str, revision: str, files: list[str]) -> dict[str, Any]:
    empty: list[str] = []
    return {
        "schema_version": 1,
        "id": key,
        "commits": empty,
        "prs": empty,
        "files": files,
        "symbols": ["pay.refund"],
        "tables": empty,
        "named": empty,
        "unresolved": empty,
        "tier": tier,
        "revision": revision,
    }


def _fragment(key: str, quote: str, *anchors: str, fact: str = "A fact.") -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": f"{key}/1",
        "ticket": key,
        "fact": fact,
        "quote": quote,
        "module": "pay",
        "anchors": list(anchors),
    }


class World:
    """A git repo with ``src/pay.py`` committed and a wiki whose one page passes lint."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()
        config = {
            "schema_version": 1,
            "tracker": {
                "kind": "github",
                "project": "example-org/example-repo",
                "key_pattern": "#([0-9]+)",
            },
            "pages": {"min_tier": "B"},
        }
        (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
        hide(root)
        self.git("config", "user.email", "t@t")
        self.git("config", "user.name", "t")
        self.revision = self.commit("src/pay.py", PAY)
        self.wiki = root / "wiki"
        body = "Refunds follow payment confirmation."
        self.tickets = [_ticket("1", body), _ticket("2", "Old."), _ticket("3", "Other.")]
        self.anchors = [
            _anchor("1", "A", self.revision, ["src/pay.py"]),
            _anchor("2", "C", self.revision, ["src/pay.py"]),
            _anchor("3", "A", self.revision, ["src/pay.py"]),
        ]
        self.fragments = [_fragment("1", "payment confirmation", "src/pay.py")]
        self.write()
        self.page(extra="", code=CODE)

    def git(self, *args: str) -> str:
        done = subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        return done.stdout.decode().strip()

    def commit(self, path: str, text: str) -> str:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        self.git("add", "--", path)
        self.git("commit", "-qm", f"edit {path}")
        return self.git("rev-parse", "HEAD")

    def write(self) -> None:
        write_shard(self.root, self.wiki / "tickets" / "2026-03.jsonl", self.tickets)
        write_shard(self.root, self.wiki / "anchors" / "2026-03.jsonl", self.anchors)
        write_shard(self.root, self.wiki / "fragments" / "2026-03.jsonl", self.fragments)

    def page(self, extra: str, code: str = CODE, revision: str = "") -> Path:
        path = self.wiki / "pages" / "pay.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        text = PAGE.format(
            revision=revision or self.revision, url1=URL.format(1), extra=extra, code=code
        )
        path.write_text(text, encoding="utf-8")
        return path

    def line_of(self, text: str) -> int:
        lines = (self.wiki / "pages" / "pay.md").read_text(encoding="utf-8").split("\n")
        return next(i for i, line in enumerate(lines, start=1) if text in line)

    def run(self, *argv: str) -> int:
        return cli.main(["--repo", str(self.root), "lint", *argv])


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path / "repo")


def _out(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().out.strip().split("\n")


# --------------------------------------------------------------------------- the three AC failures


def test_a_clean_wiki_passes_and_reports_coverage(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    assert world.run() == cli.OK
    # Tickets 1 and 3 are tier B or above; only 1 is linked by a page.
    coverage = "coverage: 1 of 2 (50.0 %) ticket(s) at tier B or above cited by a page"
    assert _out(capsys) == [coverage]


def test_an_uncited_unit_fails(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    world.page(extra="\nRefunds are final. They cite src/pay.py:5 here.\n")
    assert world.run() == cli.LINT_FAILED
    out = _out(capsys)
    line = world.line_of("Refunds are final.")
    assert out[:-1] == [f"wiki/pages/pay.md:{line} uncited"]


def test_a_quote_not_in_its_ticket_fails(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    world.page(extra='\nRefunds wait, "Refunds are instant." [#1](https://example.test/issues/1)\n')
    world.fragments = [_fragment("1", "payment is instant", "src/pay.py")]
    world.write()
    assert world.run() == cli.LINT_FAILED
    line = world.line_of("Refunds are instant.")
    assert _out(capsys)[:-1] == [
        "wiki/fragments/2026-03.jsonl:1 quote",
        f"wiki/pages/pay.md:{line} quote",
    ]


def test_an_excluded_key_fails_without_printing_it(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    hide(world.root, "9")
    world.page(extra="\nSee [#9](https://example.test/issues/9) at src/pay.py:1.\n")
    world.fragments.append(_fragment("3", "Other", "src/pay.py", fact="Unlike #9, it is kept."))
    world.write()
    record = {"schema_version": 1, "id": "9", "title": "x", "url": "u", "targets": []}
    write_shard(world.root, world.wiki / "records" / "tickets.jsonl", [record])
    assert world.run() == cli.LINT_FAILED
    captured = capsys.readouterr()
    line = world.line_of("See [#9]")
    assert captured.out.strip().split("\n")[:-1] == [
        "wiki/fragments/2026-03.jsonl:2 excluded-key",
        f"wiki/pages/pay.md:{line} excluded-key",
        "wiki/records/tickets.jsonl:1 excluded-key",
    ]
    assert "#9" not in captured.out + captured.err
    assert "issues/9" not in captured.out + captured.err


# ----------------------------------------------------------------------- tiers, backing, anchors


def test_a_citation_below_min_tier_fails(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    world.page(extra="\nThe old path is in src/pay.py:5 [#2](https://example.test/issues/2).\n")
    assert world.run() == cli.LINT_FAILED
    line = world.line_of("The old path")
    assert _out(capsys)[:-1] == [f"wiki/pages/pay.md:{line} tier"]


def test_a_ticket_link_without_its_fragment_is_uncited(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.page(extra="\nVoids are separate [#3](https://example.test/issues/3).\n")
    assert world.run() == cli.LINT_FAILED
    line = world.line_of("Voids are separate")
    assert _out(capsys)[:-1] == [f"wiki/pages/pay.md:{line} uncited"]


def test_a_fragment_outside_its_anchor_line_fails(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.fragments = [_fragment("1", "payment confirmation", "src/other.py")]
    world.write()
    assert world.run() == cli.LINT_FAILED
    assert _out(capsys)[:-1] == ["wiki/fragments/2026-03.jsonl:1 anchor-line"]


def test_a_fragment_of_a_tier_d_ticket_fails(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.anchors[0]["tier"] = "D"
    world.write()
    assert world.run() == cli.LINT_FAILED
    line = world.line_of("Refunds wait for payment")
    assert _out(capsys)[:-1] == [
        "wiki/fragments/2026-03.jsonl:1 tier",
        f"wiki/pages/pay.md:{line} tier",
    ]


# --------------------------------------------------------------------------- code blocks (rule 3)


def test_a_code_block_must_equal_the_file_at_revision(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    world.page(extra="", code="def refund():\n    return 2")
    assert world.run() == cli.LINT_FAILED
    fence = world.line_of("```python")
    assert _out(capsys)[:-1] == [f"wiki/pages/pay.md:{fence} code"]
    # The file changing after the page's revision does not matter: the block is read at revision.
    world.commit("src/pay.py", "def refund():\n    return 2\n")
    world.page(extra="", code=CODE)
    assert world.run() == cli.OK


@pytest.mark.parametrize("caption", ["", "`../pay.py:1-2`", "`src/pay.py:2-1`", "`src/no.py:1-2`"])
def test_a_code_block_without_a_good_caption_fails(
    world: World, capsys: pytest.CaptureFixture[str], caption: str
) -> None:
    path = world.page(extra="")
    text = path.read_text(encoding="utf-8").replace("`src/pay.py:1-2`", caption)
    path.write_text(text, encoding="utf-8")
    assert world.run() == cli.LINT_FAILED
    assert [line.rsplit(" ", 1)[1] for line in _out(capsys)[:-1]] == ["code"]


def test_a_page_without_front_matter_fails(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    (world.wiki / "pages" / "pay.md").write_text("# pay\n\nNo front matter.\n", encoding="utf-8")
    assert world.run() == cli.LINT_FAILED
    assert _out(capsys)[:-1] == ["wiki/pages/pay.md:1 page"]


# --------------------------------------------------------------------------- --retest A..B


def _snapshot(world: World) -> None:
    symbols = [
        {
            "qname": "pay.refund",
            "file": "src/pay.py",
            "kind": "function",
            "name": "refund",
            "signature": "{}",
            "body_hash": None,
        }
    ]
    data = {"format": "code-atlas-symbols/1", "rev": world.revision, "ref": None}
    data |= {"drifted": [], "symbols": symbols}
    path = world.wiki / "snapshots" / f"{world.revision}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_retest_checks_only_pages_whose_cited_files_changed(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _snapshot(world)
    world.page(extra="\nAn uncited claim.\n")
    a = world.revision
    b = world.commit("src/other.py", "x = 1\n")
    assert world.run("--retest", f"{a}..{b}") == cli.OK  # the page cites nothing that changed
    c = world.commit("src/pay.py", PAY + "\n")
    assert world.run("--retest", f"{b}..{c}") == cli.LINT_FAILED
    assert _out(capsys)[-2].endswith(" uncited")


def test_retest_checks_a_page_whose_anchors_cannot_be_resolved(world: World) -> None:
    world.page(extra="\nAn uncited claim.\n")  # no snapshot: its anchor's file is unknown
    a = world.revision
    b = world.commit("src/other.py", "x = 1\n")
    assert world.run("--retest", f"{a}..{b}") == cli.LINT_FAILED


def test_retest_refuses_a_range_that_is_not_two_object_ids(world: World) -> None:
    for bad in ("HEAD..HEAD", "--output=x..y", world.revision):
        with pytest.raises(SystemExit) as raised:
            world.run("--retest", bad)
        assert raised.value.code == 2
    with pytest.raises(ValueError):
        lint.parse_range("a" * 40)


def test_retest_fails_when_git_cannot_answer(world: World) -> None:
    missing = "b" * 40
    assert world.run("--retest", f"{world.revision}..{missing}") == cli.LINT_FAILED


# --------------------------------------------------------------------------- the process boundary


def test_cli_lint_exits_11_and_writes_nothing(world: World) -> None:
    world.page(extra="\nAn uncited claim.\n")

    def tree() -> dict[str, bytes]:
        return {
            p.relative_to(world.root).as_posix(): p.read_bytes()
            for p in sorted(world.root.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(world.root).parts
        }

    before = tree()
    assert world.run() == cli.LINT_FAILED == 11
    assert tree() == before


def test_retest_checks_a_page_that_cites_nothing(world: World) -> None:
    text = f"---\nmodule: pay\nrevision: {world.revision}\n---\n\nAn uncited claim.\n"
    (world.wiki / "pages" / "pay.md").write_text(text, encoding="utf-8")
    a = world.revision
    b = world.commit("src/other.py", "x = 1\n")
    assert world.run("--retest", f"{a}..{b}") == cli.LINT_FAILED
