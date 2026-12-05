"""Synthetic tracker pages and the adapters that read them, shared by the wiki adapter tests.

``ADAPTERS`` is the list the shared schema test runs (468); 469 adds Jira to it. Every page here
is synthetic (R2.4, epic 465 D7): no tracker is reached, and no real project's data is held.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from wiki_kit import github, jira
from wiki_kit.config import CONFIG_NAME, WikiConfig, load_config

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "wiki"
GITHUB_PAGES = FIXTURES / "github_pages.json"
JIRA_PAGES = FIXTURES / "jira_pages.json"
JIRA_BASE = "https://tracker.example.org"
HIDDEN_KEYS = "wiki/.hidden-keys"


def hide(root: Path, *keys: str, path: str = HIDDEN_KEYS) -> Path:
    """Make ``root`` a git repo whose hidden-keys file lists ``keys`` and is ignored (471).

    Ignored through ``.git/info/exclude``, so the working tree gains nothing but the file itself.
    """
    if not (root / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
    exclude = root / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    listed = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
    if f"/{path}\n" not in listed:
        exclude.write_text(f"{listed}/{path}\n", encoding="utf-8")
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(f"{key}\n" for key in keys), encoding="utf-8")
    return target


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
    hide(root)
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


def jira_config(root: Path, **tracker: Any) -> WikiConfig:
    """A synthetic Jira project's checked config; tracker keys and harvest toggles override."""
    harvest = {k: tracker.pop(k) for k in ("comments", "changelog") if k in tracker}
    config = {
        "schema_version": 1,
        "tracker": {"kind": "jira", "project": "EXAMPLE", "base_url": JIRA_BASE}
        | {"key_pattern": "EXAMPLE-[0-9]+"}
        | tracker,
        "harvest": harvest,
    }
    (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
    hide(root)
    return load_config(root)


def recorded_jira(calls: list[str] | None = None) -> jira.Getter:
    """A getter serving the recorded pages by URL: search by page token, top-ups by issue key."""
    pages = json.loads(JIRA_PAGES.read_text(encoding="utf-8"))

    def get(url: str) -> str:
        jira.require_read_only(url, JIRA_BASE)
        if calls is not None:
            calls.append(url)
        parts = urlsplit(url)
        path = parts.path.removeprefix("/rest/api/3/")
        if path == "search/jql":
            token = parse_qs(parts.query).get("nextPageToken", [""])[0]
            return json.dumps(pages["search"][token])
        _, key, kind = path.split("/")
        return json.dumps(pages[kind][key])

    return get


def jira_tickets(root: Path, comments: bool, changelog: bool) -> list[dict[str, Any]]:
    config = jira_config(root, comments=comments, changelog=changelog)
    return jira.fetch_tickets(config, recorded_jira())


# name -> (repo root, comments?, changelog?) -> tickets read from that tracker's synthetic pages
ADAPTERS: dict[str, Callable[[Path, bool, bool], list[dict[str, Any]]]] = {
    "github": github_tickets,
    "jira": jira_tickets,
}
