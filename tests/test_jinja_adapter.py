"""504 — the Jinja adapter: constructs, spans, name resolution, tolerance and determinism.

The grammar fixtures sit in ``tests/fixtures/jinja``; the histograms of each are frozen in the
conformance registry, so this module asserts the meaning of the rows, not their count.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from code_atlas.config import load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from tests.contract.adapter_registry import REGISTRY
from tests.jinja_adapter_cli import CLI

pytestmark = CLI.availability

FIXTURES = "tests/fixtures/jinja"


def parse(name: str) -> dict[str, Any]:
    return CLI.parse_file(f"{FIXTURES}/{name}")


def serve(root: Path, requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One ``--server`` session from ``root``: the meta line is dropped, one result per request."""
    lines = "".join(json.dumps(request) + "\n" for request in requests)
    done = subprocess.run(
        [*CLI.entry_argv, "--server"],
        cwd=root,
        input=lines,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return [json.loads(line) for line in done.stdout.splitlines()[1:]]


def edges(result: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    return [e for e in result["edges"] if e["kind"] == kind]


def node(result: dict[str, Any], suffix: str) -> dict[str, Any]:
    [found] = [n for n in result["nodes"] if n["qualified_name"].endswith(suffix)]
    return found


def test_a_template_is_its_file_with_blocks_as_methods_and_macros_as_functions() -> None:
    result = parse("macros.j2")
    assert node(result, "j2")["kind"] == "File"
    field = node(result, "::field")
    assert field["kind"] == "Function"
    assert [p["name"] for p in field["params"]] == ["name", "value", "required"]
    assert node(result, "::body")["kind"] == "Method"
    assert node(result, "::inside")["kind"] == "Function", "a macro in a block is still a macro"


def test_block_modifiers_carry_scoped_and_required() -> None:
    result = parse("blocks.j2")
    assert node(result, "::outer")["modifiers"] == ["scoped"]
    assert node(result, "::inner")["modifiers"] == ["required"]
    assert not node(result, "::footer").get("modifiers")


def test_every_symbol_but_the_file_carries_a_body_hash() -> None:
    result = parse("macros.j2")
    for found in result["nodes"]:
        has = bool((found.get("extra") or {}).get("body_hash"))
        assert has is (found["kind"] != "File"), found["qualified_name"]


def test_extends_is_an_edge_from_the_file() -> None:
    [extends] = edges(parse("extends.j2"), "EXTENDS")
    assert extends["source_qname"] == f"{FIXTURES}/extends.j2"
    assert (extends["target_raw"], extends["confidence_tier"]) == ("/layout/base.j2", "HEURISTIC")


def test_imports_includes_and_from_imports_are_imports_from_the_file() -> None:
    result = parse("imports.j2")
    assert sorted(e["target_raw"] for e in edges(result, "IMPORTS")) == [
        "/forms/buttons.j2",
        "/forms/inputs.j2",
        "/partials/footer.j2",
        "/partials/header.j2",
    ]


def test_a_member_called_through_an_import_alias_names_the_imported_template() -> None:
    raws = {e["target_raw"] for e in edges(parse("imports.j2"), "CALLS")}
    assert raws == {
        "/forms/inputs.j2::text",
        "/forms/buttons.j2::button",  # `button as btn`: the call names the member, not the alias
        "/forms/buttons.j2::link",
    }


def test_call_arguments_are_recorded_by_category() -> None:
    [helper] = [e for e in edges(parse("calls.j2"), "CALLS") if e["target_raw"] == "helper"]
    assert helper["args"] == ["number", "string", "array", "null", "true"]
    assert helper["arg_strings"][1] == "two"
    assert helper["kwargs"] == {"name": "number", "label": "string"}


def test_jinja_builtins_and_non_calls_are_not_links() -> None:
    raws = {e["target_raw"] for e in edges(parse("calls.j2"), "CALLS")}
    for builtin in ("range", "super", "dict", "caller", "loop", "self", "divisibleby", "default"):
        assert not any(raw.endswith(builtin) for raw in raws), builtin
    assert not any(raw.endswith("formatter") for raw in raws), "a parameter is not a function"


def test_calls_in_raw_comments_and_string_literals_are_not_calls() -> None:
    assert [e["target_raw"] for e in edges(parse("literal_text.j2"), "CALLS")] == ["real_call"]


def test_a_call_is_sourced_at_its_enclosing_macro_or_block() -> None:
    sources = {
        (e["source_qname"].rsplit("::", 1)[-1], e["target_raw"].rsplit("::", 1)[-1])
        for e in edges(parse("macros.j2"), "CALLS")
    }
    assert sources == {("panel", "field"), ("body", "inside"), ("body", "panel")}


def test_a_dynamic_name_is_a_dynamic_edge_and_stamps_the_file() -> None:
    result = parse("dynamic_names.jinja")
    assert {e["confidence_tier"] for e in result["edges"]} == {"DYNAMIC"}
    assert node(result, "jinja")["extra"]["unmodelled_resolution"] == ["dynamic_import"]


def test_a_static_template_does_not_claim_unmodelled_resolution() -> None:
    assert not (node(parse("imports.j2"), "j2").get("extra") or {}).get("unmodelled_resolution")


@pytest.mark.parametrize(
    "source",
    [
        "{%- if a -%}x{%- endif -%}",
        "{%+ if a +%}x{%+ endif +%}",
        '{{ "a %} b" }}{% set s = "%}" %}',
        "{% for a in b %}{% for c in a %}{% block x %}{% endblock x %}{% endfor %}{% endfor %}",
        "{% call(row) m() %}{{ row }}{% endcall %}",
        "{% block a %}{% macro m() %}{% endmacro %}{% endblock %}",
        "{% raw %}{% endif %}{% endraw %}",
        "{% endblock %}{% endif %}",
        "{{ a(b(c(d()))) }}",
        "{% if x %}",
        "",
    ],
)
def test_odd_but_legal_templates_never_crash(tmp_path: Path, source: str) -> None:
    (tmp_path / "t.j2").write_text(source, encoding="utf-8")
    [result] = serve(tmp_path, [{"path": "t.j2"}])
    assert result["path"] == "t.j2"
    assert isinstance(result["ok"], bool)


@pytest.mark.parametrize(
    "name, source",
    [
        ("syntax_error.j2", "unterminated expression"),
        ("syntax_error_comment.j2", "unterminated comment"),
    ],
)
def test_a_broken_template_is_a_failed_result_and_the_server_lives_on(
    name: str, source: str
) -> None:
    bad, good = serve(
        CLI.root, [{"path": f"{FIXTURES}/{name}"}, {"path": f"{FIXTURES}/extends.j2"}]
    )
    assert bad["ok"] is False and source in bad["error"]
    assert "nodes" not in bad and "edges" not in bad
    assert good["ok"] is True


def test_a_file_that_is_not_utf8_is_a_failed_result(tmp_path: Path) -> None:
    (tmp_path / "bad.j2").write_bytes(b"\xff\xfe{% block a %}")
    [result] = serve(tmp_path, [{"path": "bad.j2"}, {"path": "missing.j2"}][:1])
    assert result["ok"] is False and result["error"]


def test_a_missing_file_is_a_failed_result(tmp_path: Path) -> None:
    [result] = serve(tmp_path, [{"path": "missing.j2"}])
    assert result["ok"] is False and result["error"]


# ── names: the first loader root that holds the template, inside the repo ───────────────────────


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    for path, text in files.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, encoding="utf-8")
    return tmp_path


def _target(root: Path, roots: list[str], name: str = "base.j2") -> tuple[str, Any]:
    request = {"path": "page.j2", "source_roots": roots}
    [result] = serve(root, [request])
    [extends] = edges(result, "EXTENDS")
    assert extends["target_raw"].endswith(name) or extends["target_raw"] == name
    return extends["target_raw"], extends.get("confidence_tier")


def test_a_template_found_under_a_source_root_resolves_to_its_repo_path(tmp_path: Path) -> None:
    root = _repo(
        tmp_path,
        {"page.j2": '{% extends "base.j2" %}', "templates/base.j2": "", "other/base.j2": ""},
    )
    assert _target(root, ["templates", "other"]) == ("templates/base.j2", None)


def test_the_order_of_two_source_roots_decides_which_template_wins(tmp_path: Path) -> None:
    root = _repo(
        tmp_path,
        {"page.j2": '{% extends "base.j2" %}', "templates/base.j2": "", "other/base.j2": ""},
    )
    assert _target(root, ["other", "templates"]) == ("other/base.j2", None)


def test_a_template_no_root_holds_falls_back_to_the_path_tail(tmp_path: Path) -> None:
    root = _repo(tmp_path, {"page.j2": '{% extends "layout/base.j2" %}'})
    assert _target(root, ["templates"], "layout/base.j2") == ("/layout/base.j2", "HEURISTIC")


def test_a_name_that_climbs_out_of_the_repo_is_never_resolved(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo", {"page.j2": '{% extends "../outside.j2" %}'})
    (tmp_path / "outside.j2").write_text("", encoding="utf-8")
    raw, tier = _target(root, ["templates", "."], "outside.j2")
    assert tier == "HEURISTIC" and not raw.startswith("..")


def test_a_root_whose_name_starts_with_two_dots_is_inside_the_repo(tmp_path: Path) -> None:
    root = _repo(tmp_path, {"page.j2": '{% extends "base.j2" %}', "..views/base.j2": ""})
    assert _target(root, ["..views"]) == ("..views/base.j2", None)


# ── small readings the grammar fixtures do not hold ─────────────────────────────────────────────


def _parsed(tmp_path: Path, source: str) -> dict[str, Any]:
    [result] = serve(_repo(tmp_path, {"t.j2": source}), [{"path": "t.j2"}])
    return result


def test_a_macro_default_calls_from_the_macro(tmp_path: Path) -> None:
    result = _parsed(tmp_path, "{% macro m(p=pick(1)) %}{{ p }}{% endmacro %}")
    assert [(e["source_qname"], e["target_raw"]) for e in edges(result, "CALLS")] == [
        ("t.j2::m", "pick")
    ]


def test_setting_an_attribute_binds_no_name(tmp_path: Path) -> None:
    result = _parsed(tmp_path, "{% set ns.count = 1 %}{{ count() }}")
    assert [e["target_raw"] for e in edges(result, "CALLS")] == ["count"]


def test_a_form_feed_is_not_a_line_break(tmp_path: Path) -> None:
    assert node(_parsed(tmp_path, "a\x0cb\nc\n"), "t.j2")["line_end"] == 2


# ── spans: the JavaScript inside a template, as byte offsets into the template ──────────────────


def _slices(name: str) -> list[tuple[str, str]]:
    source = (CLI.fixtures_dir / name).read_bytes()
    result = parse(name)
    return [
        (region["suffix"], source[start:end].decode("utf-8"))
        for region in result["embedded"]
        for start, end in region["spans"]
    ]


def test_script_regions_cut_javascript_around_template_holes() -> None:
    pieces = _slices("script_regions.html.j2")
    text = "".join(piece for _, piece in pieces)
    assert "function boot()" in text and "export const ready" in text
    assert "<script" not in text and "visible: none" not in text


def test_only_executable_script_tags_are_regions() -> None:
    text = "".join(piece for _, piece in _slices("script_regions.html.j2"))
    for skipped in ("commented", "skipped", "not_js", '"data"', "content:"):
        assert skipped not in text, skipped


def test_a_module_script_is_handed_to_the_module_suffix() -> None:
    by_suffix = {suffix for suffix, _ in _slices("script_regions.html.j2")}
    assert by_suffix == {".js", ".mjs"}


def test_a_js_template_is_one_region_per_run_between_holes() -> None:
    pieces = _slices("script_template.js.j2")
    assert {suffix for suffix, _ in pieces} == {".js"}
    assert "".join(piece for _, piece in pieces).count("function ") >= 2
    assert not any("{%" in piece or "{{" in piece for _, piece in pieces)


def test_a_template_with_no_script_has_no_regions() -> None:
    assert "embedded" not in parse("extends.j2")


def test_js_template_functions_are_indexed_as_js(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ts = REGISTRY["typescript"].cli
    if ts.availability.args[0]:
        pytest.skip("needs the TypeScript adapter (node) to read the embedded regions")
    root = tmp_path / "site"
    root.mkdir()
    shutil.copy(CLI.fixtures_dir / "script_template.js.j2", root / "app.js.j2")
    config = _config(root, monkeypatch, {"typescript": ts})
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).nodes > 0
        rows = store._conn.execute(
            "SELECT name, kind, file_path FROM nodes WHERE name = 'start'"
        ).fetchall()
    assert [(r[0], r[1], r[2]) for r in rows] == [("start", "Function", "app.js.j2")]


# ── determinism ─────────────────────────────────────────────────────────────────────────────────


def _config(root: Path, monkeypatch: pytest.MonkeyPatch, extra: dict[str, Any] | None = None):  # type: ignore[no-untyped-def]
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    env = {"CA_WORKERS": "1", "CA_DB_PATH": str(root / ".code-atlas" / "graph.db")}
    env["CA_JINJA_CMD"] = " ".join((*CLI.entry_argv, "--server"))
    for key, cli in (extra or {}).items():
        env[f"CA_{key.upper()}_CMD"] = " ".join((*cli.entry_argv, "--server"))
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    return load_config(root, env)


def _digest(store: GraphStore) -> str:
    nodes = store._conn.execute(
        "SELECT kind, qualified_name, file_path, line_start, line_end FROM nodes "
        "ORDER BY qualified_name, file_path, line_start"
    ).fetchall()
    rows = store._conn.execute(
        "SELECT kind, source_qname, target_raw, target_qname, confidence_tier, line FROM edges "
        "ORDER BY source_qname, kind, target_raw, file_path, line"
    ).fetchall()
    return hashlib.sha256(json.dumps([nodes, rows]).encode()).hexdigest()


def test_two_full_builds_hash_equal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "site"
    shutil.copytree(CLI.fixtures_dir / "site", root)
    config = _config(root, monkeypatch)
    digests = []
    for name in ("one.db", "two.db"):
        db = root / ".code-atlas" / name
        monkeypatch.setenv("CA_DB_PATH", str(db))
        again = load_config(
            root,
            {
                **{"CA_WORKERS": "1"},
                "CA_DB_PATH": str(db),
                "CA_JINJA_CMD": " ".join((*CLI.entry_argv, "--server")),
            },
        )
        with GraphStore(db) as store:
            assert full_build(again, store).nodes > 0
            digests.append(_digest(store))
    assert config.root == root
    assert digests[0] == digests[1]


def test_one_template_parses_to_identical_rows_each_time() -> None:
    first, second = parse("macros.j2"), parse("macros.j2")
    assert first == second
    assert first["nodes"] == sorted(
        first["nodes"], key=lambda n: (n["line_start"], n["qualified_name"])
    )
