"""GitHub tracker adapter: Issues and PRs read through ``gh api`` into the ticket schema (468).

Read-only by construction: the one spawn is ``gh api --method GET --paginate <endpoint>``, and
``require_read_only`` refuses any other argv, so the adapter holds no verb that writes. What
each field means: ``docs/wiki-standard/schemas.md``. No person is copied out of a reply.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from collections.abc import Callable, Iterable, Iterator
from typing import Any
from urllib.parse import urlencode

from wiki_kit.config import WikiConfig
from wiki_kit.ticket import SCHEMA_VERSION, Fetched, HarvestError

GhRunner = Callable[[list[str]], str]

GH_TIMEOUT_S = 600
READ_ONLY = ("gh", "api", "--method", "GET", "--paginate")
ENDPOINTS = ("issues", "issues/comments", "issues/events")
_PROJECT = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$")
_ENDPOINT = re.compile(
    rf"^repos/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/({'|'.join(map(re.escape, ENDPOINTS))})"
    r"\?[A-Za-z0-9=&_.%-]+$"
)
_SHA = re.compile(r"^[0-9a-f]{40}$")
_ISSUE_URL_NUMBER = re.compile(r"/issues/([0-9]+)$")

# The issue events that record a field change: kind -> (field, from, to) read from the event.
_CHANGES: dict[str, Callable[[dict[str, Any]], tuple[str, str, str]]] = {
    "renamed": lambda e: ("title", _text(e, "rename", "from"), _text(e, "rename", "to")),
    "labeled": lambda e: ("labels", "", _text(e, "label", "name")),
    "unlabeled": lambda e: ("labels", _text(e, "label", "name"), ""),
    "milestoned": lambda e: ("milestone", "", _text(e, "milestone", "title")),
    "demilestoned": lambda e: ("milestone", _text(e, "milestone", "title"), ""),
    "closed": lambda e: ("state", "open", "closed"),
    "reopened": lambda e: ("state", "closed", "open"),
    "merged": lambda e: ("state", "open", "merged"),
}
# The issue events whose ``commit_id`` is a commit the tracker itself ties to the ticket.
_COMMIT_EVENTS = frozenset({"referenced", "closed", "merged"})


def require_read_only(argv: list[str]) -> None:
    """Refuse every argv but a paginated GET of one allow-listed endpoint: no write verb exists."""
    if tuple(argv[:-1]) != READ_ONLY or len(argv) != len(READ_ONLY) + 1:
        raise HarvestError(f"refused: not a read-only gh call: {argv}")
    if not _ENDPOINT.match(argv[-1]) or {".", ".."} & set(argv[-1].split("?")[0].split("/")):
        raise HarvestError(f"refused: endpoint not on the read-only list: {argv[-1]!r}")


def _gh_env() -> dict[str, str]:
    return {**os.environ, "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1"}


def run_gh(argv: list[str]) -> str:
    """Run one read-only ``gh`` call: argv list, no shell, a timeout, outside the consumer repo."""
    require_read_only(argv)
    try:
        done = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            encoding="utf-8",
            stdin=subprocess.DEVNULL,
            timeout=GH_TIMEOUT_S,
            env=_gh_env(),
            cwd=tempfile.gettempdir(),
            check=False,
        )
    except FileNotFoundError as error:
        message = "gh not found: install the GitHub CLI and run `gh auth login`"
        raise HarvestError(message) from error
    except subprocess.TimeoutExpired as error:
        raise HarvestError(f"gh gave no answer within {GH_TIMEOUT_S}s") from error
    if done.returncode != 0:
        last = (done.stderr.strip().splitlines() or ["no message"])[-1][:200]
        raise HarvestError(f"gh exited {done.returncode}: {last}")
    return done.stdout


def pages(text: str) -> Iterator[dict[str, Any]]:
    """The objects of ``--paginate`` output: one JSON array per page, concatenated. Fails closed."""
    decoder = json.JSONDecoder()
    at = 0
    while at < len(text):
        if text[at].isspace():
            at += 1
            continue
        try:
            page, at = decoder.raw_decode(text, at)
        except json.JSONDecodeError as error:
            raise HarvestError(f"gh printed something that is not JSON: {error}") from error
        if not isinstance(page, list) or not all(isinstance(item, dict) for item in page):
            raise HarvestError("gh printed a page that is not a list of objects")
        yield from page


def _text(node: dict[str, Any], *path: str) -> str:
    """The string at ``path``; ``None`` reads as empty, any other shape is refused."""
    value: Any = node
    for key in path:
        value = value.get(key) if isinstance(value, dict) else None
    if value is None:
        return ""
    if not isinstance(value, str):
        raise HarvestError(f"{'.'.join(path)}: expected a string, got {type(value).__name__}")
    return value


def _number(node: dict[str, Any], key: str = "number") -> int:
    value = node.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise HarvestError(f"{key}: expected a positive integer, got {type(value).__name__}")
    return value


def _fetch(runner: GhRunner, project: str, endpoint: str, **params: str) -> list[dict[str, Any]]:
    query = urlencode({"per_page": "100", **params})
    return list(pages(runner([*READ_ONLY, f"repos/{project}/{endpoint}?{query}"])))


def _changes(events: list[dict[str, Any]]) -> list[dict[str, str]]:
    out = set()
    for event in events:
        change = _CHANGES.get(_text(event, "event"))
        if change is not None:
            out.add((_text(event, "created_at"), *change(event)))
    return [dict(zip(("at", "field", "from", "to"), row, strict=True)) for row in sorted(out)]


def _links(events: list[dict[str, Any]]) -> list[dict[str, str]]:
    commits = {
        sha
        for event in events
        if _text(event, "event") in _COMMIT_EVENTS and _SHA.match(sha := _text(event, "commit_id"))
    }
    return [{"rel": "commit", "target": sha} for sha in sorted(commits)]


def _ticket(
    issue: dict[str, Any],
    comments: list[dict[str, Any]] | None,
    events: list[dict[str, Any]],
    changelog: bool,
) -> dict[str, Any]:
    pull = issue.get("pull_request")
    merged = isinstance(pull, dict) and bool(_text(pull, "merged_at"))
    labels = issue.get("labels")
    if not isinstance(labels, list) or not all(isinstance(label, dict) for label in labels):
        raise HarvestError("labels: expected a list of objects")
    ticket: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "id": str(_number(issue)),
        "source": "github",
        "url": _text(issue, "html_url"),
        "type": "pull_request" if isinstance(pull, dict) else "issue",
        "title": _text(issue, "title"),
        "body": _text(issue, "body"),
        "state": "merged" if merged else _text(issue, "state"),
        "created": _text(issue, "created_at"),
        "updated": _text(issue, "updated_at"),
        "labels": sorted({_text(label, "name") for label in labels}),
        "links": _links(events),
    }
    if comments is not None:
        rows = {(_text(c, "created_at"), _text(c, "body")) for c in comments}
        ticket["comments"] = [{"created": at, "body": body} for at, body in sorted(rows)]
    if changelog:
        ticket["changelog"] = _changes(events)
    return ticket


Objects = list[dict[str, Any]]


def _logins(nodes: Iterable[dict[str, Any]]) -> set[str]:
    """Who wrote these, bots aside: for ``redact`` to look for in the text, never written (514)."""
    users = [node["user"] for node in nodes if isinstance(node.get("user"), dict)]
    return {_text(user, "login") for user in users if _text(user, "type") != "Bot"} - {""}


def _by_number(
    items: Objects, number: Callable[[dict[str, Any]], int | None]
) -> dict[int, Objects]:
    out: dict[int, Objects] = {}
    for item in items:
        key = number(item)
        if key is not None:
            out.setdefault(key, []).append(item)
    return out


def _comment_number(comment: dict[str, Any]) -> int | None:
    match = _ISSUE_URL_NUMBER.search(_text(comment, "issue_url"))
    return int(match.group(1)) if match else None


def _event_number(event: dict[str, Any]) -> int | None:
    issue = event.get("issue")
    return _number(issue) if isinstance(issue, dict) else None


def fetch_tickets(config: WikiConfig, runner: GhRunner = run_gh) -> Fetched:
    """Every issue and PR of ``config.project`` created on or after ``since``, as tickets."""
    project = config.project
    if not _PROJECT.match(project) or ".." in project:
        raise HarvestError(f"tracker.project {project!r} is not a GitHub owner/name")
    since = {"since": f"{config.since}T00:00:00Z"} if config.since else {}
    # The API's `since` filters on update time, a superset of created-since; filtered below.
    issues = _fetch(runner, project, "issues", state="all", **since)
    events = _by_number(_fetch(runner, project, "issues/events"), _event_number)
    comments = (
        _by_number(_fetch(runner, project, "issues/comments", **since), _comment_number)
        if config.harvest_comments
        else None
    )
    floor = since.get("since", "")
    kept = [issue for issue in issues if _text(issue, "created_at") >= floor]
    said = comments or {}
    people = {str(_number(i)): _logins([i, *said.get(_number(i), [])]) for i in kept}
    return Fetched(
        (
            _ticket(
                issue,
                None if comments is None else comments.get(_number(issue), []),
                events.get(_number(issue), []),
                config.harvest_changelog,
            )
            for issue in kept
        ),
        people=people if config.redaction_mode == "redact" else None,
    )
