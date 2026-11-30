"""Synthetic tracker pages and the adapters that read them, shared by the wiki adapter tests.

``ADAPTERS`` is the list the shared schema test runs (468); 469 adds Jira to it. Every page here
is synthetic (R2.4, epic 465 D7): no tracker is reached, and no real project's data is held.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from wiki_kit import github
from wiki_kit.config import CONFIG_NAME, WikiConfig, load_config

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "wiki"
GITHUB_PAGES = FIXTURES / "github_pages.json"


def github_config(root: Path, **tracker: Any) -> WikiConfig:
    """A synthetic GitHub repo's checked config; tracker keys and harvest toggles override."""
    harvest = {k: tracker.pop(k) for k in ("comments", "changelog") if k in tracker}
    config = {
        "schema_version": 1,
        "tracker": {"kind": "github", "project": "example-org/example-repo"}
        | {"key_pattern": "#([0-9]+)"}
        | tracker,
        "harvest": harvest,
    }
    (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
    return load_config(root)


def endpoint_of(argv: list[str]) -> str:
    """``issues/comments`` from ``... repos/<owner>/<name>/issues/comments?per_page=100``."""
    return argv[-1].split("?", 1)[0].split("/", 3)[3]


def recorded_gh(calls: list[list[str]] | None = None) -> github.GhRunner:
    """A ``gh`` stand-in printing the recorded pages the way ``--paginate`` does, one array each."""
    pages = json.loads(GITHUB_PAGES.read_text(encoding="utf-8"))

    def run(argv: list[str]) -> str:
        github.require_read_only(argv)
        if calls is not None:
            calls.append(argv)
        return "\n".join(json.dumps(page) for page in pages[endpoint_of(argv)])

    return run


def github_tickets(root: Path, comments: bool, changelog: bool) -> list[dict[str, Any]]:
    config = github_config(root, comments=comments, changelog=changelog)
    return github.fetch_tickets(config, recorded_gh())


# name -> (repo root, comments?, changelog?) -> tickets read from that tracker's synthetic pages
ADAPTERS: dict[str, Callable[[Path, bool, bool], list[dict[str, Any]]]] = {
    "github": github_tickets,
}
