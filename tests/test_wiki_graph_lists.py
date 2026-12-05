"""Graph lists on a page (477, pages.md rule 4): lint re-runs ``before-change`` and compares.

Proving path is integration: the synthetic indexed repo of ``test_wiki_before_change`` with one page
holding a list under its caption, read through the real CLI and the real ``graph.ask`` spawn. Every
name is invented (R2.4, epic 465 D7). Each failing arm sits beside a passing control (R6.5).
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.python_adapter_cli import CLI
from tests.test_wiki_before_change import FRAGMENT, SUBJECT, TICKETS, URL, _keys
from tests.test_wiki_before_change import repo as repo  # noqa: F401  (the shared fixture)
from tests.test_wiki_stale import Repo
from wiki_kit import before, browse, cli, exclusion, lint
from wiki_kit.shards import write_shard

pytestmark = CLI.availability

PAGE = """---
module: payments
revision: {revision}
tickets: [1]
kit: 0
---

# payments

A refund is recorded after confirmation [#1]({url}).

{caption}
```
{block}
```
"""


def _anchor(key: str, tier: str, revision: str) -> dict[str, Any]:
    empty: list[str] = []
    return {
        "schema_version": 1,
        "id": key,
        "commits": empty,
        "prs": empty,
        "files": empty,
        "symbols": [SUBJECT] if key == "1" else empty,
        "tables": empty,
        "named": empty,
        "unresolved": empty,
        "tier": tier,
        "revision": revision,
    }


def _list(repo: Repo) -> list[str]:
    """The list a page must hold: ``before-change``'s own lines, as the graph answers them now."""
    config = repo.config
    return browse.before_lines(before.before_change(config, _keys(config), [SUBJECT], True))


def _page(repo: Repo, block: list[str], revision: str | None = None) -> int:
    """Write the page; return its list block's fence line (1-based), where a finding lands."""
    head = repo.git("rev-parse", "HEAD")
    tiers = {"1": "A", "2": "C", "3": "C", "5": "C"}
    wiki = repo.root / "wiki"
    write_shard(repo.root, wiki / "tickets" / "2026-03.jsonl", TICKETS)
    write_shard(
        repo.root,
        wiki / "anchors" / "2026-03.jsonl",
        [_anchor(k, t, head) for k, t in tiers.items()],
    )
    write_shard(repo.root, wiki / "fragments" / "2026-03.jsonl", [FRAGMENT])
    exclusion.purge(repo.config, _keys(repo.config))  # the fixture's records name the hidden key
    caption = f"`{browse.before_command([SUBJECT])}`"
    text = PAGE.format(
        revision=revision or head,
        url=URL.format("1"),
        caption=caption,
        block="\n".join(block),
    )
    path = wiki / "pages" / "payments.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text.split("\n").index("```") + 1


def _lint(repo: Repo) -> lint.Result:
    config = repo.config
    return lint.lint(config, _keys(config))


def test_a_list_equal_to_its_rerun_passes(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    """The control: the list ``before-change`` prints passes, and the count says it was re-run."""
    _page(repo, _list(repo))
    got = _lint(repo)
    assert got.findings == []
    assert got.lists == "graph lists: 1 re-run | 0 not re-run (none)"
    assert cli.main(["--repo", str(repo.root), "lint"]) == cli.OK
    assert capsys.readouterr().out.splitlines()[-1] == got.lists


def test_a_changed_list_fails_graph_list(repo: Repo) -> None:
    """One caller dropped, then one line invented: each is a ``graph-list`` finding at the fence."""
    good = _list(repo)
    assert len(good) > 2  # positive control: there are callers to drop
    for block in (
        [line for line in good if "app.reports.summary.build" not in line],
        [*good, "- a caller the graph does not have"],
    ):
        fence = _page(repo, block)
        got = _lint(repo)
        assert got.findings == [f"wiki/pages/payments.md:{fence} graph-list"]
        assert got.lists == "graph lists: 1 re-run | 0 not re-run (none)"
    assert cli.main(["--repo", str(repo.root), "lint"]) == cli.LINT_FAILED
    stale_free = [line for line in good if not browse.stale_line(line)]
    _page(repo, [*stale_free, "- stale (strong): page `payments`."])
    assert _lint(repo).findings == []  # a stale-flag line is lint's to ignore, not to compare


def test_a_list_at_another_revision_is_not_rerun(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    """A page older than the graph's revision: counted apart, never a pass, never a finding."""
    old = repo.git("rev-parse", "HEAD")
    block = _list(repo)
    repo.commit("X = 2\n")  # builds again: the graph now answers at a newer revision
    assert repo.git("rev-parse", "HEAD") != old
    _page(repo, [*block, "- written when the graph said otherwise"], revision=old)
    got = _lint(repo)
    assert got.findings == []
    assert got.lists == "graph lists: 0 re-run | 1 not re-run (1 graph at another revision)"
    assert cli.main(["--repo", str(repo.root), "lint"]) == cli.OK
    assert capsys.readouterr().out.splitlines()[-1] == got.lists
