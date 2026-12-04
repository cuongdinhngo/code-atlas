"""``code-atlas-wiki show``, ``retrieve`` and ``render`` (474, wiki kit K8a).

Proving path is integration: synthetic records, fragments and pages in ``tmp_path``, read through
the real CLI. Every ticket and id here is synthetic (R2.4, epic 465 D7).
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import pytest

from tests.wiki_trackers import github_config, hide
from wiki_kit import browse, cli
from wiki_kit.config import WikiConfig
from wiki_kit.shards import write_shard

REPO = Path(__file__).resolve().parent.parent
ZERO = "0" * 40


def _record(id: str, tier: str, *targets: str, title: str = "") -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": id,
        "title": title or f"Ticket {id}",
        "url": f"https://example.test/issues/{id}",
        "targets": list(targets),
        "tier": tier,
        "state": "open",
    }


def _fragment(
    ticket: str, n: int, module: str, *anchors: str, fact: str = "", quote: str = ""
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "id": f"{ticket}/{n}",
        "ticket": ticket,
        "fact": fact or f"fact {ticket}/{n}",
        "quote": quote or f"quote {ticket}/{n}",
        "module": module,
        "anchors": list(anchors),
    }


def _world(
    tmp_path: Path,
    records: list[dict[str, Any]],
    fragments: list[dict[str, Any]],
    *hide_keys: str,
    **tracker: Any,
) -> tuple[Path, WikiConfig]:
    root = tmp_path / "repo"
    root.mkdir()
    config = github_config(root, **tracker)
    hide(root, *hide_keys)
    wiki = root / "wiki"
    write_shard(root, wiki / "records" / "tickets.jsonl", records)
    write_shard(root, wiki / "fragments" / "2026-03.jsonl", fragments)
    return root, config


def _keys(config: WikiConfig) -> frozenset[str]:
    return frozenset(
        line for line in (config.root / config.exclude_file).read_text().split() if line
    )


def _run(root: Path, *argv: str) -> int:
    return cli.main(["--repo", str(root), *argv])


STANDARD = (
    [
        _record("1", "A", "pay.refunds.record", "src/pay/refunds.py", title="Refund order"),
        _record("2", "B", "pay.refunds.void"),
        _record("3", "C", "pay.ledger"),
    ],
    [
        _fragment("1", 1, "pay", "pay.refunds.record", fact="Refund follows confirmation."),
        _fragment("1", 2, "pay", "src/pay/refunds.py"),
        _fragment("3", 1, "pay", "pay.ledger", fact="The ledger is append-only."),
    ],
)


# --------------------------------------------------------------------------- render


def test_a_fixture_question_renders_in_d4_order(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _world(tmp_path, *STANDARD)
    assert _run(root, "render", "pay.refunds.record") == cli.OK
    out = capsys.readouterr().out
    a, b = out.index("**Explanation.**"), out.index("**Before you change it.**")
    c = out.index("<details><summary>Evidence</summary>")
    assert a < b < c
    assert "Refund follows confirmation." in out[a:b]
    assert "Refund order" in out[b:c]
    evidence = out[c : out.index("</details>")]
    assert "quote 1/1" in evidence and "code-atlas-wiki retrieve pay.refunds.record" in evidence
    assert out.count("</details>") == 1 and out.rstrip().endswith("</details>")


def test_an_empty_answer_says_so_and_exits_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _world(tmp_path, *STANDARD)
    assert _run(root, "render", "nothing.here") == cli.OK
    out = capsys.readouterr().out
    assert "no fact extracted" in out and "no ticket recorded" in out and "no quote recorded" in out


def test_a_tier_c_citation_is_named_not_linked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _world(tmp_path, *STANDARD)
    assert _run(root, "render", "pay.ledger") == cli.OK
    out = capsys.readouterr().out
    assert "3, tier C, named, not linked" in out
    assert "issues/3" not in out
    _run(root, "render", "pay.refunds.record")
    assert "[1](https://example.test/issues/1), tier A" in capsys.readouterr().out


def test_untrusted_text_cannot_close_the_evidence_block(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evil = "x</details>\n<script>alert(1)</script> [a](b) `c` &"
    records = [_record("1", "A", "m.f", title=evil)]
    fragments = [_fragment("1", 1, "m", "m.f", fact=evil, quote=evil)]
    root, _ = _world(tmp_path, records, fragments)
    assert _run(root, "render", "m.f", "</details>") == cli.OK
    out = capsys.readouterr().out
    assert out.count("</details>") == 1 and "<script>" not in out
    assert "&lt;/details&gt;" in out and "&lt;script&gt;" in out and "&amp;" in out
    for line in out.splitlines():
        assert not line.startswith("<script")


# --------------------------------------------------------------------------- retrieve


def test_retrieve_matches_exactly_or_at_a_separator(tmp_path: Path) -> None:
    records = [
        _record("1", "B", "pay.refunds.record"),
        _record("2", "A", "pay.refunds::void"),
        _record("3", "A", "pay.refundsX"),
        _record("4", "C", "src/pay/refunds.py"),
        _record("10", "A", "other"),
        _record("9", "A", "other"),
    ]
    root, config = _world(tmp_path, records, [_fragment("4", 1, "ui", "src/pay/x.py")])
    keys = _keys(config)
    got = browse.retrieve(config, keys, ["pay.refunds"])
    assert [r["id"] for r in got["records"]] == [
        "2",
        "1",
    ]  # tier A before B, no fuzzy "pay.refundsX"
    assert browse.retrieve(config, keys, ["pay.refu"])["records"] == []
    assert [r["id"] for r in browse.retrieve(config, keys, ["other"])["records"]] == ["9", "10"]
    by_anchor = browse.retrieve(config, keys, ["src/pay"])
    assert [f["id"] for f in by_anchor["fragments"]] == ["4/1"]
    assert [r["id"] for r in by_anchor["records"]] == ["4"]  # the record behind the fragment
    assert [f["id"] for f in browse.retrieve(config, keys, ["ui"])["fragments"]] == ["4/1"]
    assert [f["id"] for f in browse.retrieve(config, keys, ["4"])["fragments"]] == ["4/1"]
    again = browse.retrieve(config, keys, ["pay.refunds", "other"])
    assert json.dumps(again, sort_keys=True) == json.dumps(
        browse.retrieve(config, keys, ["pay.refunds", "other"]), sort_keys=True
    )


def test_retrieve_drops_hidden_and_below_floor_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    records = [_record("1", "A", "m.f"), _record("2", "B", "m.f"), _record("5", "C", "m.f")]
    fragments = [
        _fragment("1", 1, "m", "m.f"),
        _fragment("2", 1, "m", "m.f"),
        _fragment("5", 1, "m", "m.f"),
    ]
    root, config = _world(tmp_path, records, fragments, "2")
    _run(root, "retrieve", "m.f")
    ids = json.loads(capsys.readouterr().out)
    assert [r["id"] for r in ids["records"]] == ["1", "5"]
    assert [f["id"] for f in ids["fragments"]] == ["1/1", "5/1"]
    assert _run(root, "retrieve", "2") == cli.OK  # a hidden subject answers as an unknown one
    assert json.loads(capsys.readouterr().out)["records"] == []
    # the floor: min_tier B drops tier C and its fragment
    root2 = tmp_path / "floor"
    root2.mkdir()
    cfg = json.loads((root / "wiki.config.json").read_text())
    cfg["pages"] = {"min_tier": "B"}
    (root2 / "wiki.config.json").write_text(json.dumps(cfg), encoding="utf-8")
    hide(root2)
    write_shard(root2, root2 / "wiki" / "records" / "tickets.jsonl", records)
    write_shard(root2, root2 / "wiki" / "fragments" / "2026-03.jsonl", fragments)
    _run(root2, "retrieve", "m.f")
    got = json.loads(capsys.readouterr().out)
    assert [r["id"] for r in got["records"]] == ["1", "2"]
    assert [f["id"] for f in got["fragments"]] == ["1/1", "2/1"]


@pytest.mark.parametrize(
    "records,fragments",
    [
        pytest.param([_record("1", "E", "m.f")], [], id="tier-E"),
        pytest.param([_record("1", "A", "m.f") | {"extra": 1}], [], id="record-field"),
        pytest.param(
            [_record("1", "A", "m.f")], [_fragment("1", 1, "m") | {"x": 1}], id="frag-field"
        ),
        pytest.param(
            [_record("1", "A", "m.f")], [_fragment("1", 1, "m") | {"anchors": "m"}], id="anchors"
        ),
        pytest.param([_record("1", "A", "m.f")], [_fragment("2", 1, "m") | {"id": "1/1"}], id="id"),
    ],
)
def test_a_bad_row_fails_and_prints_nothing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    records: list[dict[str, Any]],
    fragments: list[dict[str, Any]],
) -> None:
    root, _ = _world(tmp_path, records, fragments)
    for command in ("retrieve", "render"):
        assert _run(root, command, "m.f") == cli.BROWSE_FAILED
        captured = capsys.readouterr()
        assert captured.out == "" and "code-atlas-wiki" in captured.err


# --------------------------------------------------------------------------- show


def _page(root: Path, module: str, text: str) -> None:
    pages = root / "wiki" / "pages"
    pages.mkdir(parents=True, exist_ok=True)
    (pages / f"{module}.md").write_text(text, encoding="utf-8")


def test_show_prints_a_page_and_refuses_a_hidden_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _world(tmp_path, *STANDARD, "77")
    _page(root, "pay", "# pay\nsee [#1](u) done\n")
    _page(root, "leak", "# leak\nsee [#77](u)\n")
    assert _run(root, "show", "pay") == cli.OK
    assert capsys.readouterr().out == "# pay\nsee [#1](u) done\n\n"
    assert _run(root, "show", "leak") == cli.BROWSE_FAILED
    captured = capsys.readouterr()
    assert captured.out == "" and "77" not in captured.err


def test_a_missing_page_names_the_module_and_the_page_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _world(tmp_path, *STANDARD)
    _page(root, "pay", "# pay\n")
    assert _run(root, "show", "ghost") == cli.BROWSE_FAILED
    err = capsys.readouterr().err
    assert "'ghost'" in err and "1 page(s)" in err


def test_show_builds_no_path_from_its_argument(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _world(tmp_path, *STANDARD)
    (root / "secret.md").write_text("# outside\n", encoding="utf-8")
    _page(root, "pay", "# pay\n")
    for module in (
        "../secret",
        "..",
        "pay/../../secret",
        "pay.md",
        "/etc/passwd",
        "wiki/pages/pay",
    ):
        assert _run(root, "show", module) == cli.BROWSE_FAILED, module
        assert capsys.readouterr().out == ""
    tree = ast.parse((REPO / "wiki_kit" / "browse.py").read_text(encoding="utf-8"))
    func = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "show")
    for node in ast.walk(func):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            assert not any(isinstance(x, ast.Name) and x.id == "module" for x in ast.walk(node)), (
                "show joins its argument into a path"
            )


# --------------------------------------------------------------------------- the CLI


def test_cli_runs_show_retrieve_render(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root, _ = _world(tmp_path, *STANDARD)
    _page(root, "pay", "# pay\n")
    before = sorted(
        p.relative_to(root).as_posix() for p in root.rglob("*") if ".git" not in p.parts
    )
    assert _run(root, "show", "pay") == cli.OK
    assert _run(root, "retrieve", "pay", "pay.ledger") == cli.OK
    got = json.loads(capsys.readouterr().out.split("\n", 2)[2])
    assert got["subjects"] == ["pay", "pay.ledger"]
    assert list(got) == sorted(got) and [r["id"] for r in got["records"]] == ["1", "2", "3"]
    assert _run(root, "render", "pay") == cli.OK
    after = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if ".git" not in p.parts)
    assert before == after
    assert "show" in cli.BUILT and "retrieve" in cli.BUILT and "render" in cli.BUILT


@pytest.mark.parametrize("bad", ["", "  ", "a`b", "a\nb", "a\x00b"])
@pytest.mark.parametrize("command", ["show", "retrieve", "render"])
def test_a_bad_subject_is_a_usage_error(
    command: str, bad: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _world(tmp_path, *STANDARD)
    with pytest.raises(SystemExit) as exited:
        _run(root, command, bad)
    assert exited.value.code == 2
    assert capsys.readouterr().out == ""


def test_browse_reads_no_graph_and_no_git() -> None:
    tree = ast.parse((REPO / "wiki_kit" / "browse.py").read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported |= {f"{node.module}.{a.name}" for a in node.names} | {node.module or ""}
    for banned in ("graph", "gitutil", "subprocess", "stale"):
        assert not any(banned in name.split(".") for name in imported), (banned, imported)


@pytest.mark.parametrize("command", ["show", "retrieve", "render"])
def test_no_subject_is_a_usage_error_after_the_config_check(
    command: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _world(tmp_path, *STANDARD)
    with pytest.raises(SystemExit) as exited:
        _run(root, command)
    assert exited.value.code == 2 and "required" in capsys.readouterr().err
