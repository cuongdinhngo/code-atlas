"""A synthetic Jira that answers the JQL the scoped harvest sends (512), and nothing else.

It fails a query on an unknown key with HTTP 400, as Jira does, and finds direct children only.
"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import parse_qs, urlsplit

from tests.wiki_trackers import JIRA_BASE
from wiki_kit import jira

_CLAUSE = {
    "project": re.compile(r'project (!?=) "([A-Z]+)"'),
    "key": re.compile(r'key = "([^"]+)"'),
    "parent": re.compile(r"parent in \(([^)]*)\)"),
    "since": re.compile(r'created >= "([0-9-]+)"'),
}
_ORDER = " ORDER BY created ASC, key ASC"


def issue(
    key: str, parent: str = "", level: int | None = 0, day: str = "2026-03-04", **fields: Any
) -> dict[str, Any]:
    kind: dict[str, Any] = {"name": {1: "Epic", -1: "Sub-task"}.get(level or 0, "Story")}
    if level is not None:
        kind["hierarchyLevel"] = level
    stamp = f"{day}T05:06:07.000+0000"
    base = {
        "summary": f"Ticket {key}",
        "issuetype": kind,
        "status": {"name": "Open"},
        "created": stamp,
        "updated": stamp,
        "labels": [],
        "description": None,
        "issuelinks": [],
        "comment": {"comments": [], "total": 0, "startAt": 0, "maxResults": 100},
    }
    if parent:
        base["parent"] = {"key": parent}
    changelog = {"histories": [], "total": 0, "startAt": 0, "maxResults": 100}
    return {"key": key, "fields": base | fields, "changelog": changelog}


class FakeJira:
    """Serves ``issues`` two to a page; ``asked`` keeps every JQL's first page."""

    def __init__(self, *issues: dict[str, Any], page: int = 2) -> None:
        self.issues = {i["key"]: i for i in issues}
        self.page = page
        self.asked: list[str] = []
        self.urls: list[str] = []

    def __call__(self, url: str) -> str:
        jira.require_read_only(url, JIRA_BASE)
        self.urls.append(url)
        parts = urlsplit(url)
        assert parts.path.endswith("/search/jql"), "a scoped harvest needs no other call here"
        query = {k: v[0] for k, v in parse_qs(parts.query).items()}
        start = int(query.get("nextPageToken", "0"))
        if not start:
            self.asked.append(query["jql"])
        rows = self._find(query["jql"])
        reply: dict[str, Any] = {"issues": rows[start : start + self.page]}
        if start + self.page < len(rows):
            reply["nextPageToken"] = str(start + self.page)
        else:
            reply["isLast"] = True
        return json.dumps(reply)

    def _find(self, jql: str) -> list[dict[str, Any]]:
        rows = list(self.issues.values())
        for clause in jql.removesuffix(_ORDER).split(" AND "):
            name, match = next(
                (n, m) for n, p in _CLAUSE.items() if (m := p.fullmatch(clause)) is not None
            )
            if name == "project":
                same, project = match[1] == "=", match[2]
                rows = [r for r in rows if (r["key"].split("-")[0] == project) is same]
            elif name == "key":
                self._known(match[1])
                rows = [r for r in rows if r["key"] == match[1]]
            elif name == "parent":
                keys = {self._known(k.strip('"')) for k in match[1].split(", ")}
                rows = [r for r in rows if r["fields"].get("parent", {}).get("key") in keys]
            else:
                rows = [r for r in rows if r["fields"]["created"][:10] >= match[1]]
        return sorted(rows, key=lambda r: (r["fields"]["created"], r["key"]))

    def _known(self, key: str) -> str:
        if key not in self.issues:
            raise jira.JiraStatus(400)
        return key
