"""Jira tracker adapter: Cloud REST v3 GETs read into the ticket schema (469).

Read-only by construction: ``http_get`` is the one network path and its first act is
``require_read_only``, which admits three GET endpoints under ``base_url`` and nothing else. What
each field means: ``docs/wiki-standard/schemas.md``. No person field (assignee, reporter, author)
is copied out of a reply; a mention in prose keeps its text, as GitHub's ``@name`` does.
"""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit

from wiki_kit.config import WikiConfig
from wiki_kit.ticket import SCHEMA_VERSION, HarvestError

Getter = Callable[[str], str]

JIRA_TIMEOUT_S = 600
MAX_REPLY_BYTES = 32 * 1024 * 1024
PAGE_SIZE = 100
_KEY = r"[A-Z][A-Z0-9_]*-[0-9]+"
_PATHS = re.compile(rf"^/rest/api/3/(search/jql|issue/{_KEY}/(comment|changelog))$")
_PROJECT = re.compile(r"^[A-Z][A-Z0-9_]*$")
_ISSUE_KEY = re.compile(rf"^{_KEY}$")
_SINCE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_HOST = re.compile(r"^[A-Za-z0-9.-]+(:[0-9]+)?$")
_CONTEXT = re.compile(r"^(/[A-Za-z0-9._~-]+)*$")
_TOKEN = re.compile(r"^[A-Za-z0-9_.:=+/-]{1,2000}$")
_TIME = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(\.\d+)?([+-]\d{4})$")
FIELDS = "summary,description,issuetype,status,created,updated,labels,comment,issuelinks,parent"
# The changelog items kept, by Jira's `fieldId`; assignee, reporter and custom fields are not.
CHANGELOG_FIELDS = frozenset(
    {
        "status",
        "resolution",
        "summary",
        "issuetype",
        "priority",
        "labels",
        "fixVersions",
        "versions",
        "components",
    }
)
# ADF nodes read: text blocks hold inline nodes, containers hold blocks; any other kind is refused.
ADF_TEXT_BLOCKS = frozenset({"paragraph", "heading", "codeBlock", "taskItem", "decisionItem"})
ADF_CONTAINERS = frozenset(
    {
        "doc",
        "blockquote",
        "bulletList",
        "orderedList",
        "listItem",
        "panel",
        "table",
        "tableRow",
        "tableHeader",
        "tableCell",
        "expand",
        "nestedExpand",
        "taskList",
        "decisionList",
        "mediaSingle",
        "mediaGroup",
    }
)
ADF_BLOCKS = ADF_TEXT_BLOCKS | ADF_CONTAINERS | {"rule", "media"}
ADF_INLINE = frozenset(
    {"text", "hardBreak", "mention", "emoji", "status", "inlineCard", "date", "mediaInline"}
)
_MAX_DEPTH = 40


def _under(url: str, base_url: str) -> str | None:
    """``url``'s path below ``base_url`` when it is an https URL of the same host, else ``None``."""
    base, target = urlsplit(base_url), urlsplit(url)
    if target.scheme != "https" or target.netloc != base.netloc or target.fragment:
        return None
    if not target.path.startswith(base.path + "/"):
        return None
    return target.path[len(base.path) :]


def require_read_only(url: str, base_url: str) -> None:
    """Refuse every URL but a GET of one allow-listed endpoint under ``base_url``."""
    path = _under(url, base_url)
    if path is None or not _PATHS.match(path):
        raise HarvestError(f"refused: not a read-only Jira call: {url!r}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the Authorization header to another host: refuse it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        raise HarvestError(f"Jira answered HTTP {code}: a redirect is refused")


def _opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_NoRedirect)


def _credentials() -> str:
    email, token = os.environ.get("JIRA_EMAIL", ""), os.environ.get("JIRA_API_TOKEN", "")
    if not email or not token:
        raise HarvestError("set JIRA_EMAIL and JIRA_API_TOKEN to read Jira")
    return "Basic " + base64.b64encode(f"{email}:{token}".encode()).decode("ascii")


def http_get(url: str, base_url: str, opener: urllib.request.OpenerDirector | None = None) -> str:
    """One read-only GET of ``url``: guarded first, Basic auth from the environment, bounded."""
    require_read_only(url, base_url)
    request = urllib.request.Request(  # noqa: S310 - https and host checked by the guard
        url, headers={"Authorization": _credentials(), "Accept": "application/json"}
    )
    try:
        with (opener or _opener()).open(request, timeout=JIRA_TIMEOUT_S) as reply:
            data = reply.read(MAX_REPLY_BYTES + 1)
    except HTTPError as error:
        raise HarvestError(f"Jira answered HTTP {error.code}") from None
    except TimeoutError as error:
        raise HarvestError(f"Jira gave no answer within {JIRA_TIMEOUT_S}s") from error
    except URLError as error:
        raise HarvestError("Jira could not be reached") from error
    if len(data) > MAX_REPLY_BYTES:
        raise HarvestError(f"Jira reply is over {MAX_REPLY_BYTES} bytes")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise HarvestError("Jira reply is not UTF-8") from error


def _object(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as error:
        raise HarvestError(f"Jira replied with something that is not JSON: {error}") from error
    if not isinstance(value, dict):
        raise HarvestError("Jira replied with something that is not an object")
    return value


def _node(node: dict[str, Any], key: str) -> dict[str, Any]:
    """The object at ``key``; ``None`` reads as empty, any other shape is refused."""
    value = node.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise HarvestError(f"{key}: expected an object, got {type(value).__name__}")
    return value


def _items(node: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = node.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise HarvestError(f"{key}: expected a list of objects")
    return value


def _text(node: dict[str, Any], key: str) -> str:
    value = node.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise HarvestError(f"{key}: expected a string, got {type(value).__name__}")
    return value


def _count(node: dict[str, Any], key: str) -> int:
    value = node.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise HarvestError(f"{key}: expected a count, got {value!r}")
    return value


def utc(stamp: str) -> str:
    """Jira's ``2026-03-04T05:06:07.000+0000`` as ``2026-03-04T05:06:07Z``; anything else fails."""
    match = _TIME.match(stamp)
    if match is None:
        raise HarvestError(f"time {stamp!r} is not a Jira timestamp")
    try:
        moment = datetime.strptime(match.group(1) + match.group(3), "%Y-%m-%dT%H:%M:%S%z")
    except ValueError as error:
        raise HarvestError(f"time {stamp!r} is not a Jira timestamp") from error
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _attr(node: dict[str, Any], *keys: str) -> str:
    attrs = _node(node, "attrs")
    for key in keys:
        value = attrs.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def _inline(node: dict[str, Any]) -> str:
    kind = node["type"]
    if kind == "text":
        return _text(node, "text")
    if kind == "hardBreak":
        return "\n"
    if kind == "mention" or kind == "status":
        return _attr(node, "text")
    if kind == "emoji":
        return _attr(node, "text", "shortName")
    if kind == "inlineCard":
        return _attr(node, "url")
    if kind == "date":
        millis = _attr(node, "timestamp")
        if not millis.isdigit():
            raise HarvestError("ADF date: expected epoch milliseconds")
        try:
            return datetime.fromtimestamp(int(millis) // 1000, UTC).strftime("%Y-%m-%d")
        except (OverflowError, OSError, ValueError) as error:
            raise HarvestError("ADF date: epoch milliseconds out of range") from error
    return ""  # mediaInline


def _walk(node: Any, depth: int) -> str:
    if not isinstance(node, dict) or not isinstance(node.get("type"), str):
        raise HarvestError("ADF: expected a node object with a type")
    kind = node["type"]
    if depth > _MAX_DEPTH:
        raise HarvestError("ADF: nested too deep")
    if kind in ("rule", "media"):
        return ""
    if kind not in ADF_TEXT_BLOCKS | ADF_CONTAINERS:
        raise HarvestError(f"ADF: unknown node type {kind!r}")
    children = _items(node, "content")
    if kind in ADF_TEXT_BLOCKS:
        for child in children:
            if child.get("type") not in ADF_INLINE:
                raise HarvestError(f"ADF: unknown inline node type {child.get('type')!r}")
        return "".join(_inline(child) for child in children)
    return "\n".join(_walk(child, depth + 1) for child in children)


def adf_text(document: Any) -> str:
    """The text of an ADF document; a string, a wrong shape or an unknown node kind is refused."""
    if not isinstance(document, dict) or document.get("type") != "doc":
        raise HarvestError("expected an ADF document (Jira Cloud REST v3)")
    return _walk(document, 0).strip("\n")


def _project(config: WikiConfig) -> str:
    if not _PROJECT.match(config.project):
        raise HarvestError(f"tracker.project {config.project!r} is not a Jira project key")
    return config.project


def _base_url(config: WikiConfig) -> str:
    url = (config.base_url or "").rstrip("/")
    parts = urlsplit(url)
    ok = parts.scheme == "https" and _HOST.match(parts.netloc) and _CONTEXT.match(parts.path)
    dotted = {".", ".."} & set(parts.path.split("/"))
    if (
        not ok
        or dotted
        or parts.query
        or parts.fragment
        or url != f"https://{parts.netloc}{parts.path}"
    ):
        raise HarvestError(f"tracker.base_url {config.base_url!r} is not https://host[/context]")
    return url


def _page(getter: Getter, base: str, path: str, **params: str | int) -> dict[str, Any]:
    return _object(getter(f"{base}{path}?{urlencode(params)}"))


def _comments(issue: dict[str, Any], getter: Getter, base: str, key: str) -> list[dict[str, Any]]:
    block = _node(_node(issue, "fields"), "comment")
    rows = _items(block, "comments")
    if _count(block, "total") <= len(rows):
        return rows
    rows = []
    while True:
        reply = _page(getter, base, f"/rest/api/3/issue/{key}/comment", startAt=len(rows),
                      maxResults=PAGE_SIZE)  # fmt: skip
        got = _items(reply, "comments")
        rows += got
        if not got or len(rows) >= _count(reply, "total"):
            return rows


def _histories(issue: dict[str, Any], getter: Getter, base: str, key: str) -> list[dict[str, Any]]:
    block = _node(issue, "changelog")
    rows = _items(block, "histories")
    if _count(block, "total") <= len(rows):
        return rows
    rows = []
    while True:
        reply = _page(getter, base, f"/rest/api/3/issue/{key}/changelog", startAt=len(rows),
                      maxResults=PAGE_SIZE)  # fmt: skip
        got = _items(reply, "values")
        rows += got
        if not got or len(rows) >= _count(reply, "total"):
            return rows


def _changes(histories: list[dict[str, Any]]) -> list[dict[str, str]]:
    out = set()
    for history in histories:
        for item in _items(history, "items"):
            field = _text(item, "fieldId")
            if field in CHANGELOG_FIELDS:
                out.add(
                    (
                        utc(_text(history, "created")),
                        field,
                        _text(item, "fromString"),
                        _text(item, "toString"),
                    )
                )
    return [dict(zip(("at", "field", "from", "to"), row, strict=True)) for row in sorted(out)]


def _links(fields: dict[str, Any]) -> list[dict[str, str]]:
    keys = set()
    for link in _items(fields, "issuelinks"):
        for side in ("inwardIssue", "outwardIssue"):
            if side in link:
                keys.add(_text(_node(link, side), "key"))
    keys.add(_text(_node(fields, "parent"), "key"))
    keys.discard("")
    for key in keys:
        if not _ISSUE_KEY.match(key):
            raise HarvestError(f"link target {key!r} is not a Jira key")
    return [{"rel": "ticket", "target": key} for key in sorted(keys)]


def _public(comment: dict[str, Any]) -> bool:
    """False for a comment the tracker restricted or marked internal (below the ticket's reach)."""
    return not comment.get("visibility") and comment.get("jsdPublic") is not False


def _ticket(
    issue: dict[str, Any], config: WikiConfig, getter: Getter, base: str, project: str
) -> dict[str, Any]:
    key = _text(issue, "key")
    if not re.match(rf"^{re.escape(project)}-[0-9]+$", key):
        raise HarvestError(f"issue key {key!r} is not in project {project}")
    fields = _node(issue, "fields")
    labels = fields.get("labels")
    if labels is None:
        labels = []
    if not isinstance(labels, list) or not all(isinstance(label, str) for label in labels):
        raise HarvestError("labels: expected a list of strings")
    description = fields.get("description")
    ticket: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "id": key,
        "source": "jira",
        "url": f"{base}/browse/{key}",
        "type": _text(_node(fields, "issuetype"), "name").lower(),
        "title": _text(fields, "summary"),
        "body": "" if description is None else adf_text(description),
        "state": _text(_node(fields, "status"), "name"),
        "created": utc(_text(fields, "created")),
        "updated": utc(_text(fields, "updated")),
        "labels": sorted({label for label in labels if label}),
        "links": _links(fields),
    }
    if config.harvest_comments:
        rows = {
            (utc(_text(c, "created")), adf_text(c.get("body")))
            for c in _comments(issue, getter, base, key)
            if _public(c)
        }
        ticket["comments"] = [{"created": at, "body": body} for at, body in sorted(rows)]
    if config.harvest_changelog:
        ticket["changelog"] = _changes(_histories(issue, getter, base, key))
    return ticket


def fetch_tickets(config: WikiConfig, getter: Getter | None = None) -> list[dict[str, Any]]:
    """Every issue of ``config.project`` created on or after ``since``, as tickets."""
    project, base = _project(config), _base_url(config)
    if config.since is not None and not _SINCE.match(config.since):
        raise HarvestError(f"tracker.since {config.since!r} is not YYYY-MM-DD")
    get = getter or (lambda url: http_get(url, base))
    # created >= is read in the Jira user's zone, a superset; filtered on the UTC time below.
    floor = f' AND created >= "{config.since}"' if config.since else ""
    params: dict[str, str | int] = {
        "jql": f'project = "{project}"{floor} ORDER BY created ASC, key ASC',
        "fields": FIELDS,
        "maxResults": PAGE_SIZE,
    }
    if config.harvest_changelog:
        params["expand"] = "changelog"
    tickets: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    token = ""
    while True:
        reply = _page(get, base, "/rest/api/3/search/jql", **params | _after(token))
        for issue in _items(reply, "issues"):
            row = _ticket(issue, config, get, base, project)
            if not config.since or row["created"] >= f"{config.since}T00:00:00Z":
                tickets[row["id"]] = row
        token = _text(reply, "nextPageToken")
        if reply.get("isLast") is True:
            break
        if not token or not _TOKEN.match(token) or token in seen:
            raise HarvestError("Jira gave a next-page token that is empty, malformed or repeated")
        seen.add(token)
    return sorted(tickets.values(), key=lambda row: (row["created"], row["id"]))


def _after(token: str) -> dict[str, str]:
    return {"nextPageToken": token} if token else {}
