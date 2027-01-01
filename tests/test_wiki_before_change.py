"""``code-atlas-wiki before-change`` and ``check-answer`` (475, wiki kit K8b).

Proving path is integration: a synthetic git repo indexed through the real Python adapter, with a
``records`` block, read through ``code_atlas.query`` (kept loaded, `warm_query.py`). Every ticket,
module and name is invented (R2.4, epic 465 D7). Each refusal is paired with a positive control
(R6.5).
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.python_adapter_cli import CLI
from tests.test_wiki_stale import Repo
from tests.timing import fastest
from tests.wiki_trackers import hide
from wiki_kit import answer, before, browse, cli, graph
from wiki_kit.config import CONFIG_NAME, WikiConfig, load_config
from wiki_kit.shards import write_shard

pytestmark = CLI.availability

SUBJECT = "app.payments.refunds.record"
HIDDEN = "777"
URL = "https://example.test/issues/{}"
QUOTE = "Refund follows confirmation, never before."

SOURCES = {"app/__init__.py": ""}
for _module in ("payments", "reports", "orders", "users"):
    SOURCES[f"app/{_module}/__init__.py"] = ""
    SOURCES[f"app/{_module}/model.py"] = f"class {_module.title()}:\n    pass\n"
    SOURCES[f"app/{_module}/views.py"] = f"class {_module.title()}View:\n    pass\n"
SOURCES["app/payments/refunds.py"] = "def record(a):\n    return a + 1\n"
SOURCES["app/payments/ledger.py"] = (
    "from app.payments.refunds import record\n\n\ndef post(a):\n    return record(a)\n"
)
SOURCES["app/reports/summary.py"] = (
    "from app.payments.refunds import record\n\n\ndef build(a):\n    return record(a)\n"
)

CAPABILITIES = """schema_version = 1
revision = "{sha}"

[[capability]]
name = "payments"
page = "pages/payments.md"
revision = "{sha}"
stale = "{level}"
paths = ["app/payments/refunds.py"]
symbols = []
strong = ["{subject}"]
weak = []

[[capability]]
name = "orders"
page = "pages/orders.md"
revision = "{sha}"
stale = "strong"
paths = ["app/orders/model.py"]
symbols = []
strong = ["app.orders.model.Orders"]
weak = []
"""


def _ticket(id: str, title: str, body: str) -> dict[str, Any]:
    stamp = "2026-03-04T05:06:07Z"
    return {
        "schema_version": 1,
        "id": id,
        "source": "github",
        "url": URL.format(id),
        "type": "issue",
        "title": title,
        "body": body,
        "state": "open",
        "created": stamp,
        "updated": stamp,
        "labels": [],
    }


def _record(id: str, tier: str, *targets: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": id,
        "title": f"Ticket {id}",
        "url": URL.format(id),
        "targets": list(targets),
        "tier": tier,
        "state": "open",
    }


RECORDS = [
    _record("1", "A", SUBJECT),
    _record("2", "B", "app/reports/summary.py"),
    _record("3", "C", "app.orders.model.Orders"),  # on code the subject's radius never reaches
    _record("5", "C", SUBJECT),
    _record(HIDDEN, "A", SUBJECT),
]
TICKETS = [
    _ticket("1", "Refund order", QUOTE),
    _ticket("2", "Summary report", "The summary reads refunds."),
    _ticket("3", "Orders", "Unrelated."),
    _ticket("5", "Refund note", "A note."),
]
FRAGMENT = {
    "schema_version": 1,
    "id": "1/1",
    "ticket": "1",
    "fact": "A refund is recorded after confirmation.",
    "quote": QUOTE,
    "module": "payments",
    "anchors": [SUBJECT],
}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repo:
    """Indexed at one revision, 407's records block read from ``wiki/records/``."""
    made = Repo(tmp_path / "repo", monkeypatch)
    for path, text in SOURCES.items():
        (made.root / path).parent.mkdir(parents=True, exist_ok=True)
        (made.root / path).write_text(text, encoding="utf-8")
    hide(made.root, HIDDEN)
    wiki = made.root / "wiki"
    write_shard(made.root, wiki / "records" / "tickets.jsonl", RECORDS)
    write_shard(made.root, wiki / "tickets" / "2026-03.jsonl", TICKETS)
    write_shard(made.root, wiki / "fragments" / "2026-03.jsonl", [FRAGMENT])
    block = {
        "sources": ["wiki/records/*.jsonl"],
        "kind": "ticket",
        "fields": {"id": "id", "title": "title", "url": "url", "targets": ["targets"]},
        "attributes": ["tier", "state"],
    }
    (made.root / "rules.json").write_text(json.dumps({"records": block}), encoding="utf-8")
    made.env["CA_INDIRECTION_RULES"] = "rules.json"
    monkeypatch.setenv("CA_INDIRECTION_RULES", "rules.json")
    sha = made.commit("X = 1\n")  # the helper always writes src/orders.py; keep it symbol-free
    made.toml.write_text(
        CAPABILITIES.format(sha=sha, level="weak", subject=SUBJECT), encoding="utf-8"
    )
    return made


def _keys(config: WikiConfig) -> frozenset[str]:
    return frozenset(
        line for line in (config.root / config.exclude_file).read_text().split() if line
    )


def _min_tier(repo: Repo, tier: str) -> WikiConfig:
    config = json.loads((repo.root / CONFIG_NAME).read_text(encoding="utf-8"))
    config["pages"] = {"min_tier": tier}
    (repo.root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
    return load_config(repo.root)


def _run(repo: Repo, *argv: str) -> int:
    return cli.main(["--repo", str(repo.root), *argv])


def _check(repo: Repo, text: str) -> list[str]:
    config = repo.config
    return answer.check_answer(config, _keys(config), text).problems


def _before(repo: Repo, *subjects: str, strict: bool = True) -> dict[str, Any]:
    config = repo.config
    return before.before_change(config, _keys(config), subjects, strict)


# --------------------------------------------------------------------------- before-change


def test_before_change_lists_only_graph_resolved_items(repo: Repo) -> None:
    """Every caller is an ``impact`` row, every module a rollup row, every ticket a record."""
    got = _before(repo, SUBJECT)
    ask = {"qnames": [SUBJECT], "records": "radius"}
    impact, modules = graph.ask(
        repo.root, [("impact", ask), ("impact_modules", {"qnames": [SUBJECT]})]
    )
    rows = {r["qname"]: r for r in impact["results"] if r["depth"] >= 1}
    assert rows and {c["qname"] for c in got["callers"]} == set(rows)
    assert all(rows[c["qname"]]["file"] == c["file"] for c in got["callers"])
    assert [c["qname"] for c in got["callers"]] == [
        "app.payments.ledger.post",
        "app.reports.summary.build",
    ]
    assert got["modules"] == sorted(m["module"] for m in modules["results"] if m["assigned"])
    assert got["modules"] == ["payments", "reports"]
    on_file = {r["id"] for r in RECORDS if r["id"] != HIDDEN}
    assert {t["id"] for t in got["tickets"]} == {r["id"] for r in impact["records"]} & on_file
    assert [t["id"] for t in got["tickets"]] == ["1", "2", "5"]  # strongest tier first
    assert got["tickets"][0]["distance"] == 0 and got["tickets"][1]["distance"] >= 1
    assert got["unresolved"] == [] and got["truncated"] is False
    assert got["revision"] == repo.git("rev-parse", "HEAD")
    by_path = {c["qname"] for c in _before(repo, "app/payments/refunds.py")["callers"]}
    assert {c["qname"] for c in got["callers"]} <= by_path  # a path subject reaches at least these


def test_an_unresolved_subject_lists_nothing(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Qnames the graph lacks, and a mix with a good one: failed, or named and skipped."""
    for bad in ("app.nowhere.ghost", "ghost_only"):
        with pytest.raises(before.BeforeChangeError) as raised:
            _before(repo, bad)
        assert bad in str(raised.value)
        assert _run(repo, "before-change", bad) == cli.BROWSE_FAILED
        assert capsys.readouterr().out == ""
        got = _before(repo, bad, strict=False)
        assert got["unresolved"] == [bad]
        assert got["callers"] == got["modules"] == got["tickets"] == []
    with pytest.raises(before.BeforeChangeError):
        _before(repo, SUBJECT, "app.nowhere.ghost")  # one bad subject fails the call
    mixed = _before(repo, SUBJECT, "app.nowhere.ghost", strict=False)
    assert mixed["unresolved"] == ["app.nowhere.ghost"]
    assert [c["qname"] for c in mixed["callers"]] == [
        c["qname"] for c in _before(repo, SUBJECT)["callers"]
    ]


def test_before_change_drops_hidden_and_below_floor_tickets(repo: Repo) -> None:
    """The index lists tickets 5 and 777 on the subject; the kept records alone survive."""
    ask = {"qnames": [SUBJECT], "records": "radius"}
    listed = {r["id"] for r in graph.ask(repo.root, [("impact", ask)])[0]["records"]}
    assert {"1", "5", HIDDEN} <= listed  # positive control: the graph does carry them
    assert [t["id"] for t in _before(repo, SUBJECT)["tickets"]] == ["1", "2", "5"]
    config = _min_tier(repo, "B")
    got = before.before_change(config, _keys(config), [SUBJECT], True)
    assert [t["id"] for t in got["tickets"]] == ["1", "2"]
    assert HIDDEN not in json.dumps(got)


def test_stale_flags_come_from_capabilities_toml(repo: Repo) -> None:
    got = _before(repo, SUBJECT)
    assert got["stale"] == {"known": True, "pages": [{"page": "payments", "level": "weak"}]}
    ghost = "app.nowhere.ghost"  # a flag on a subject the graph lacks is not graph-resolved
    sha = repo.git("rev-parse", "HEAD")
    repo.toml.write_text(CAPABILITIES.format(sha=sha, level="weak", subject=ghost), "utf-8")
    assert _before(repo, ghost, strict=False)["stale"]["pages"] == []
    repo.toml.write_text(CAPABILITIES.format(sha=sha, level="weak", subject=SUBJECT), "utf-8")
    repo.toml.write_text(repo.toml.read_text().replace('"weak"', '"loud"', 1), encoding="utf-8")
    with pytest.raises(before.BeforeChangeError, match="cannot read"):
        _before(repo, SUBJECT)
    repo.toml.unlink()
    assert _before(repo, SUBJECT)["stale"] == {"known": False, "pages": []}


# --------------------------------------------------------------------------- render


def test_render_section_two_comes_from_before_change(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    result = _before(repo, SUBJECT, strict=False)
    assert _run(repo, "render", SUBJECT) == cli.OK
    out = capsys.readouterr().out
    start, end = out.index("**Before you change it.**"), out.index("<details>")
    body = out[start:end]
    assert "\n".join(browse.before_lines(result)) in body
    assert "`app.payments.ledger.post`" in body and "payments" in body and "reports" in body
    assert "[1](https://example.test/issues/1), tier A" in body
    assert body.index("tier A") < body.index("tier B") < body.index("tier C")
    assert "stale (weak)" in body and "page `payments`" in body
    assert "code-atlas-wiki before-change" in out[end:]
    assert HIDDEN not in out


def test_render_without_an_index_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "bare"
    root.mkdir()
    config = {"schema_version": 1, "tracker": {"kind": "github", "project": "o/r"}}
    config["tracker"]["key_pattern"] = "#([0-9]+)"  # type: ignore[index]
    (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
    hide(root)
    write_shard(root, root / "wiki" / "records" / "tickets.jsonl", [_record("1", "A", "x.y")])
    assert cli.main(["--repo", str(root), "render", "x.y"]) == cli.OK
    out = capsys.readouterr()
    assert "callers, modules and stale flags were not listed" in out.out
    assert "no index" in out.err and "Ticket 1" in out.out
    assert cli.main(["--repo", str(root), "before-change", "x.y"]) == cli.BROWSE_FAILED
    assert "no index" in capsys.readouterr().err


# --------------------------------------------------------------------------- check-answer


def test_check_answer_refuses_an_unresolved_ref(repo: Repo) -> None:
    """A path, a line past the end, a qname and a ticket each refuse; its resolving twin passes."""
    cases = {
        "unknown path": ("see `src/ghost.py:3`.", "see `app/payments/refunds.py:1-2`."),
        "line past the end": (
            "see `app/payments/refunds.py:99`.",
            "see `app/payments/refunds.py:2`.",
        ),
        "backwards range": (
            "see `app/payments/refunds.py:2-1`.",
            "see `app/payments/refunds.py:1-2`.",
        ),
        "qname": ("calls `app.payments.refunds.gone`.", f"calls `{SUBJECT}`."),
        "unknown ticket": ("see [9](https://example.test/issues/9), tier A.", "see 1, tier A."),
        "key pattern": ("see #9.", "see #1."),
        "fragment": ("see fragment 1/9.", "see fragment 1/1."),
    }
    for name, (bad, good) in cases.items():
        assert _check(repo, good) == [], name
        problems = _check(repo, bad)
        assert len(problems) == 1 and problems[0].startswith("line 1"), (name, problems)
    mixed = _check(repo, f"fine `{SUBJECT}`\n\nbad `app.nowhere.x` and `src/ghost.py:1`\n")
    assert [p.split(":")[0] for p in mixed] == ["line 3", "line 3"]
    fenced = "```\n`app.nowhere.x` and src/ghost.py:1\n```\n"
    assert _check(repo, fenced) == []  # code is not a reference


def test_check_answer_passes_renders_own_output(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(repo, "render", SUBJECT) == cli.OK
    shown = capsys.readouterr().out
    assert QUOTE in shown and "fragment 1/1" in shown  # the positive control has teeth
    config = repo.config
    checked = answer.check_answer(config, _keys(config), shown)
    assert checked.problems == []
    assert checked.counts["tickets"] >= 2 and checked.counts["qnames"] >= 1
    assert checked.counts["quotes"] == 1 and checked.counts["paths"] >= 1


def test_a_quote_not_in_its_ticket_is_refused(repo: Repo) -> None:
    cite = "[1](https://example.test/issues/1), tier A"
    assert _check(repo, f'- "{QUOTE}" — {cite}') == []
    assert _check(repo, f'- "{QUOTE.replace(", never before", "")}" — {cite}') != []
    assert _check(repo, f'- "{QUOTE}" — 2, tier B')  # real words, the wrong ticket
    assert _check(repo, f'- "{QUOTE}"')  # a quote citing no ticket
    assert _check(repo, f'- "{QUOTE}" — fragment 1/1') == []


def test_an_excluded_key_is_refused_unnamed(repo: Repo) -> None:
    for text in (
        f"see #{HIDDEN}.",
        f"see [{HIDDEN}](https://example.test/issues/{HIDDEN}), tier A.",
        f"see {HIDDEN}, tier A.",
        f"see fragment {HIDDEN}/1.",
        f"```\n#{HIDDEN}\n```",
    ):
        problems = _check(repo, text)
        assert problems and all("excluded" in p for p in problems), (text, problems)
        assert not any(HIDDEN in p for p in problems), problems
    assert _check(repo, "see #1.") == []


# --------------------------------------------------------------------------- the CLI


def _stdin(monkeypatch: pytest.MonkeyPatch, data: bytes) -> None:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(data), encoding="utf-8"))


def test_cli_before_change_and_check_answer_exit_codes(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert "before-change" in cli.BUILT and "check-answer" in cli.BUILT
    assert cli.ANSWER_REFUSED not in {
        cli.OK, cli.BAD_CONFIG, cli.NOT_BUILT, cli.HARVEST_FAILED, cli.ANCHOR_FAILED,
        cli.EXCLUSION_FAILED, cli.RECORDS_FAILED, cli.STALE_FAILED, cli.REPORT_FAILED,
        cli.BROWSE_FAILED, cli.LINT_FAILED,
    }  # fmt: skip
    before_files = sorted(
        p for p in repo.root.rglob("*") if ".git" not in p.parts and ".code-atlas" not in p.parts
    )
    assert _run(repo, "before-change", SUBJECT) == cli.OK
    out = capsys.readouterr().out
    assert "app.payments.ledger.post" in out and "code-atlas-wiki before-change" in out
    with pytest.raises(SystemExit) as exited:
        _run(repo, "before-change")
    assert exited.value.code == 2 and "required" in capsys.readouterr().err
    with pytest.raises(SystemExit) as exited:
        _run(repo, "before-change", "a`b")
    assert exited.value.code == 2
    _stdin(monkeypatch, f"calls `{SUBJECT}`, see 1, tier A.\n".encode())
    assert _run(repo, "check-answer") == cli.OK
    assert "checked" in capsys.readouterr().out
    _stdin(monkeypatch, b"calls `app.nowhere.x`.\nsee #9\n")
    assert _run(repo, "check-answer") == cli.ANSWER_REFUSED
    err = capsys.readouterr().err
    assert "line 1" in err and "line 2" in err
    _stdin(monkeypatch, b"x" * ((1 << 20) + 1))
    assert _run(repo, "check-answer") == cli.ANSWER_REFUSED
    _stdin(monkeypatch, b"\xff\xfe not utf-8")
    assert _run(repo, "check-answer") == cli.ANSWER_REFUSED
    capsys.readouterr()
    after = sorted(
        p for p in repo.root.rglob("*") if ".git" not in p.parts and ".code-atlas" not in p.parts
    )
    assert before_files == after  # both commands only read


def test_patterns_finish_on_hostile_input(repo: Repo) -> None:
    mebibyte = 1 << 20
    for text in (
        '"' * mebibyte,
        "a." * (mebibyte // 2),
        "[" * mebibyte,
        "`" * mebibyte,
        "x " * (mebibyte // 2),
        ("[" + "a" * 200) * (mebibyte // 201),
        ("fragment " + "a" * 200 + "/") * (mebibyte // 210),
        ("1, tier " * (mebibyte // 8)),
    ):
        _, seconds = fastest(lambda: _check(repo, text[:mebibyte]), under=2, rounds=3)  # noqa: B023
        assert seconds < 2, text[:12]
