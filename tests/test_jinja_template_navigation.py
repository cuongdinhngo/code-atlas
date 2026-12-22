"""504 AC1 — a template's blocks, overrides and macro callers are answered by the tools.

A base template with a bodiless ``content`` block, two children that extend it and override the
block, and a macro file with callers are indexed by the real indexer through ``CA_JINJA_CMD`` and
then asked through ``find_implementations``, ``read_symbol`` and ``find_callers``.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from code_atlas.config import Config, load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from code_atlas.tools import find_callers, find_implementations, read_symbol
from tests.jinja_adapter_cli import CLI

pytestmark = CLI.availability

SITE = CLI.fixtures_dir / "site"
BASE = "templates/layout/base.html.j2"
HOME = "templates/pages/home.html.j2"
ABOUT = "templates/pages/about.html.j2"
MACROS = "templates/macros/ui.html.j2"


def _index(root: Path, monkeypatch: pytest.MonkeyPatch) -> Config:
    shutil.copytree(SITE, root)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    env = {
        "CA_JINJA_CMD": " ".join((*CLI.entry_argv, "--server")),
        "CA_WORKERS": "1",
        "CA_DB_PATH": str(root / ".code-atlas" / "graph.db"),
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    config = load_config(root, env)
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).nodes > 0
    return config


def _qnames(rows: list[dict[str, Any]], key: str = "qname") -> list[str]:
    return sorted(str(row[key]) for row in rows)


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Config:
    return _index(tmp_path / "site", monkeypatch)


def test_find_implementations_of_a_base_template_is_both_children(config: Config) -> None:
    answer = find_implementations.create(config)(BASE)
    assert _qnames(answer["results"]) == sorted([HOME, ABOUT])  # type: ignore[arg-type]


def test_a_bodiless_block_is_implemented_by_both_overrides(config: Config) -> None:
    answer = read_symbol.create(config)(f"{BASE}::content")
    overrides = answer["implemented_by"]
    assert _qnames(overrides) == sorted([f"{HOME}::content", f"{ABOUT}::content"])  # type: ignore[arg-type]


def test_a_macro_is_called_from_both_pages(config: Config) -> None:
    answer = find_callers.create(config)(f"{MACROS}::card")
    sources = {str(hit["qname"]) for hit in answer["results"]}  # type: ignore[attr-defined]
    assert sources == {f"{HOME}::content", f"{ABOUT}::content"}
