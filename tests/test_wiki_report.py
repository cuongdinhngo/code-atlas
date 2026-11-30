"""``code-atlas-wiki fit`` and ``weekly`` (476, wiki kit K9).

Proving path is integration: synthetic shards in a synthetic git repo whose commits carry fixed
dates, read through the real ``git`` and the real CLI. Every ticket and id here is synthetic
(R2.4, epic 465 D7).
"""

from __future__ import annotations

import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from code_atlas import gitutil
from tests.wiki_trackers import HIDDEN_KEYS, github_config, hide
from wiki_kit import cli
from wiki_kit.config import CONFIG_NAME, load_config
from wiki_kit.report import extractable, quote
from wiki_kit.shards import write_shard

MARCH = "2026-03-04T05:06:07Z"


def _git(root: Path, *args: str, day: str = "2026-01-01") -> str:
    stamp = f"{day}T12:00:00+00:00"
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env |= {"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
    done = subprocess.run(
        ["git", "-c", "user.email=t@t", "-c", "user.name=t", *args],
        cwd=root,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout.strip()


def _commit(root: Path, day: str) -> str:
    _git(root, "add", "-A", day=day)
    _git(root, "commit", "-qm", f"state on {day}", "--allow-empty", day=day)
    return _git(root, "rev-parse", "HEAD")


def _ticket(id: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": id,
        "source": "github",
        "url": f"https://example.test/issues/{id}",
        "type": "issue",
        "title": f"Ticket {id}",
        "body": "",
        "state": "open",
        "created": MARCH,
        "updated": MARCH,
        "labels": [],
    }


def _anchor(id: str, tier: str, revision: str, linked: bool | None = None) -> dict[str, Any]:
    commits = [revision] if (tier in "AB" if linked is None else linked) else []
    return {
        "schema_version": 1,
        "id": id,
        "tier": tier,
        "revision": revision,
        "commits": commits,
        "prs": [],
        "files": [],
        "symbols": [],
        "tables": [],
        "named": [],
        "unresolved": [],
    }


def _seed(root: Path, mix: dict[str, str], revision: str, **over: dict[str, Any]) -> None:
    """Tickets ``mix`` names and one anchor line each, at ``revision``; ``over`` replaces a line."""
    wiki = root / "wiki"
    write_shard(root, wiki / "tickets" / "2026-03.jsonl", [_ticket(i) for i in mix])
    lines = [over.get(i, _anchor(i, tier, revision)) for i, tier in mix.items()]
    write_shard(root, wiki / "anchors" / "2026-03.jsonl", lines)


def _repo(tmp_path: Path) -> tuple[Path, str]:
    root = tmp_path / "repo"
    root.mkdir()
    github_config(root)
    (root / "src.txt").write_text("code\n", encoding="utf-8")
    return root, _commit(root, "2026-01-01")


def _run(root: Path, *argv: str) -> int:
    return cli.main(["--repo", str(root), *argv])


def _tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file() and ".git" not in p.relative_to(root).parts
    }


# Ten tickets: A 2, B 1, C 3, D 4; A and B are the linked ones.
MIX = {str(i): t for i, t in enumerate("AABCCCDDDD", start=1)}


# --------------------------------------------------------------------------- fit (AC1-AC4)


def test_fit_prints_every_number_the_ac_names(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, head = _repo(tmp_path)
    _seed(root, MIX, head)
    before = _tree(root)
    assert _run(root, "fit") == cli.OK
    assert capsys.readouterr().out.splitlines() == [
        f"fit at {head[:12]}",
        "tickets: 10",
        "% linked to a commit: 3 of 10 (30.0 %)",
        "tier mix: A 2 (20.0 %), B 1 (10.0 %), C 3 (30.0 %), D 4 (40.0 %)",
        "A+B: 3 of 10 (30.0 %)",
        "quote: 6 ticket(s) at tier C or above x 7000 tokens = 42000, +20 % = 50400 tokens",
    ]
    assert _tree(root) == before, "fit writes nothing"


def test_fit_is_byte_identical_on_a_rerun(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, head = _repo(tmp_path)
    _seed(root, {"9": "A", "10": "C", "2": "D"}, head)
    outs = []
    for _ in range(2):
        assert _run(root, "fit") == cli.OK
        outs.append(capsys.readouterr().out)
    assert outs[0] == outs[1]
    assert "% linked to a commit: 1 of 3 (33.3 %)" in outs[0]


def test_the_quote_prices_tiers_down_to_min_tier(tmp_path: Path) -> None:
    root, _ = _repo(tmp_path)
    config = json.loads((root / CONFIG_NAME).read_text(encoding="utf-8"))
    config |= {"pages": {"min_tier": "B"}, "budget": {"tokens_per_ticket": 7, "margin": 0.15}}
    (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
    loaded = load_config(root)
    priced = quote(loaded, ["A", "B", "C", "D"])
    assert (priced.tickets, priced.base, priced.total) == (2, 14, 17)  # 16.1 rounds up
    assert [extractable(t, "C") for t in "ABCD"] == [True, True, True, False]
    assert [extractable(t, "A") for t in "ABCD"] == [True, False, False, False]


def test_a_ticket_without_an_anchor_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, head = _repo(tmp_path)
    assert _run(root, "fit") == cli.REPORT_FAILED
    assert "harvest` first" in capsys.readouterr().err
    _seed(root, MIX, head)
    write_shard(root, root / "wiki" / "anchors" / "2026-03.jsonl", [_anchor("1", "A", head)])
    assert _run(root, "fit") == cli.REPORT_FAILED
    assert "9 ticket(s) without an anchor line" in capsys.readouterr().err


def test_a_broken_shard_fails_closed(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root, head = _repo(tmp_path)
    _seed(root, MIX, head, **{"3": _anchor("3", "E", head)})
    assert _run(root, "fit") == cli.REPORT_FAILED
    assert "tier: invalid value 'E'" in capsys.readouterr().err


def test_fit_names_a_stale_or_mixed_anchor_set(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, old = _repo(tmp_path)
    _seed(root, MIX, old)
    head = _commit(root, "2026-02-01")
    assert _run(root, "fit") == cli.OK
    assert f"HEAD is {head[:12]}: rerun anchor for a current mix" in capsys.readouterr().out
    _seed(root, MIX, head, **{"1": _anchor("1", "A", old)})
    assert _run(root, "fit") == cli.REPORT_FAILED
    assert "holds 2 revisions" in capsys.readouterr().err


def test_fit_drops_a_hidden_ticket(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root, head = _repo(tmp_path)
    _seed(root, MIX, head)
    hide(root, "1")
    assert _run(root, "fit") == cli.OK
    out = capsys.readouterr().out
    assert "tickets: 9" in out and "% linked to a commit: 2 of 9 (22.2 %)" in out


# --------------------------------------------------------------------------- weekly (R2)


def _history(tmp_path: Path) -> Path:
    """Anchors committed on 2026-03-01, then a moved state committed on 2026-03-10."""
    root, first = _repo(tmp_path)
    _seed(root, {"1": "A", "2": "C", "3": "B", "4": "D"}, first)
    _commit(root, "2026-03-01")
    _seed(root, {"1": "A", "2": "B", "3": "C", "5": "C", "6": "A", "10": "D"}, first)
    _commit(root, "2026-03-10")
    return root


def test_weekly_reports_new_and_moved_tiers(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _history(tmp_path)
    earlier = _git(root, "rev-parse", "HEAD~1")
    before = _tree(root)
    assert _run(root, "weekly", "--since", "2026-03-05") == cli.OK
    assert capsys.readouterr().out.splitlines() == [
        "weekly since 2026-03-05",
        f"earlier state: anchors/ at {earlier[:12]}",
        "tickets: 6 now, 3 new",
        "new by tier: A 1, B 0, C 1, D 1",
        "tier raised: 2 C->B",
        "tier lowered: 3 B->C",
        "quote for new: 2 ticket(s) at tier C or above x 7000 tokens = 14000, +20 % = 16800 tokens",
    ]
    assert _tree(root) == before, "weekly writes nothing"


def test_weekly_never_names_a_hidden_ticket(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _history(tmp_path)
    hide(root, "2", "6")
    assert _run(root, "weekly", "--since", "2026-03-05") == cli.OK
    out = capsys.readouterr().out
    assert "tickets: 4 now, 2 new" in out and "tier raised: none" in out
    assert "2 C->B" not in out


def test_weekly_without_an_earlier_state_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _history(tmp_path)
    assert _run(root, "weekly", "--since", "2025-12-01") == cli.OK
    out = capsys.readouterr().out.splitlines()
    assert out[1] == "earlier state: none (no commit on or before 2025-12-01)"
    assert out[2] == "tickets: 6 now, 6 new"
    first = _git(root, "rev-list", "--max-parents=0", "HEAD")
    assert _run(root, "weekly", "--since", "2026-02-01") == cli.OK
    assert f"earlier state: none (no wiki/anchors/ at {first[:12]})" in capsys.readouterr().out


def test_weekly_refuses_a_broken_earlier_shard(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, head = _repo(tmp_path)
    _seed(root, {"1": "A", "2": "B"}, head, **{"1": _anchor("1", "Z", head)})
    _commit(root, "2026-03-01")
    _seed(root, {"1": "A", "2": "B"}, head)
    assert _run(root, "weekly", "--since", "2026-03-05") == cli.REPORT_FAILED
    assert "tier: invalid value 'Z'" in capsys.readouterr().err
    hide(root, "1")  # a hidden ticket's earlier row is dropped before it is checked
    assert _run(root, "weekly", "--since", "2026-03-05") == cli.OK
    assert "'1'" not in capsys.readouterr().err


@pytest.mark.parametrize("since", ["2026-13-01", "last week", "2999-01-01"])
def test_a_bad_or_future_since_is_a_usage_error(
    tmp_path: Path, since: str, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _repo(tmp_path)
    with pytest.raises(SystemExit) as exited:
        _run(root, "weekly", "--since", since)
    assert exited.value.code == 2
    assert "--since" in capsys.readouterr().err


def test_fit_and_weekly_need_the_hidden_keys_file(tmp_path: Path) -> None:
    root, head = _repo(tmp_path)
    _seed(root, MIX, head)
    (root / HIDDEN_KEYS).unlink()
    assert _run(root, "fit") == cli.EXCLUSION_FAILED
    assert _run(root, "weekly") == cli.EXCLUSION_FAILED


# --------------------------------------------------------------------------- the two git reads


def test_the_git_readers_tell_absent_from_unanswerable(tmp_path: Path) -> None:
    root = _history(tmp_path)
    head = _git(root, "rev-parse", "HEAD")
    assert gitutil.paths_at(root, head, "wiki/anchors") == ("wiki/anchors/2026-03.jsonl",)
    assert gitutil.paths_at(root, head, "nowhere") == ()
    spawned: list[tuple[str, ...]] = []
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(gitutil, "_run", lambda _root, *argv, **_kw: spawned.append(argv))
        assert gitutil.paths_at(root, "--output=x", "wiki") is None
    assert spawned == [], "a non-object id never reaches git"
    assert gitutil.paths_at(tmp_path / "missing", head, "wiki") is None
    moment = datetime(2026, 3, 5, tzinfo=UTC)
    assert gitutil.commit_before(root, moment) == _git(root, "rev-parse", "HEAD~1")
    assert gitutil.commit_before(root, datetime(2025, 1, 1, tzinfo=UTC)) == ""
    assert gitutil.commit_before(tmp_path, moment) is None
