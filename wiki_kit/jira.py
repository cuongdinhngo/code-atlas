"""Jira tracker adapter: Cloud REST v3 GETs read into the ticket schema (469).

Read-only by construction: ``http_get`` is the one network path and its first act is
``require_read_only``, which admits three GET endpoints under ``base_url`` and nothing else. What
each field means: ``docs/wiki-standard/schemas.md``. No person field (assignee, reporter, author)
reaches a ticket; a mention in prose keeps its text, as GitHub's ``@name`` does. Under ``redact``
the names of mentions and comment authors are kept in memory, to be looked for (514).
"""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.request
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from datetime import UTC, datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit

from wiki_kit.config import Scope, WikiConfig
from wiki_kit.ticket import SCHEMA_VERSION, Fetched, HarvestError, UnreadNodes

Getter = Callable[[str], str]

JIRA_TIMEOUT_S = 600
MAX_REPLY_BYTES = 32 * 1024 * 1024
PAGE_SIZE = 100
# Parent keys per query, so a GET url stays short.
PARENTS_PER_QUERY = 50
EPIC_LEVEL = 1  # Jira's `issuetype.hierarchyLevel` of an epic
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
# ADF nodes read: text blocks hold inline nodes, containers hold blocks, leaves hold neither; any
# other kind is refused. Together: every node of Atlassian's published schema (519).
ADF_TEXT_BLOCKS = frozenset(
    {"paragraph", "heading", "codeBlock", "taskItem", "decisionItem", "caption"}
)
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
        "layoutSection",
        "layoutColumn",
        "blockTaskItem",
        "bodiedExtension",
        "bodiedSyncBlock",
    }
)
ADF_LEAVES = frozenset({"rule", "media", "blockCard", "embedCard", "extension", "syncBlock"})
ADF_INLINE = frozenset(
    {
        "text",
        "hardBreak",
        "mention",
        "emoji",
        "status",
        "inlineCard",
        "date",
        "mediaInline",
        "placeholder",
        "inlineExtension",
    }
)
_CARDS = frozenset({"inlineCard", "blockCard", "embedCard"})
# Nodes whose settings or source hold more than their text; a card does when it has no url.
_IN_PART = frozenset({"extension", "inlineExtension", "bodiedExtension", "syncBlock"})
_MAX_DEPTH = 40


class JiraStatus(HarvestError):
    """Jira answered with an HTTP error; ``code`` is its status."""

    def __init__(self, code: int) -> None:
        super().__init__(f"Jira answered HTTP {code}")
        self.code = code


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
        raise JiraStatus(error.code) from None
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
        raise HarvestError(f"{key}: expected a count, got {type(value).__name__}")
    return value


def utc(stamp: str) -> str:
    """Jira's ``2026-03-04T05:06:07.000+0000`` as ``2026-03-04T05:06:07Z``; anything else fails."""
    match = _TIME.match(stamp)
    if match is None:
        raise HarvestError("a time is not a Jira timestamp")
    try:
        moment = datetime.strptime(match.group(1) + match.group(3), "%Y-%m-%dT%H:%M:%S%z")
    except ValueError as error:
        raise HarvestError("a time is not a Jira timestamp") from error
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _attr(node: dict[str, Any], *keys: str) -> str:
    attrs = _node(node, "attrs")
    for key in keys:
        value = attrs.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def _leaf(node: dict[str, Any]) -> str:
    kind = node["type"]
    if kind == "text":
        return _text(node, "text")
    if kind == "hardBreak":
        return "\n"
    if kind in ("mention", "status", "placeholder", "extension", "inlineExtension"):
        return _attr(node, "text")
    if kind == "emoji":
        return _attr(node, "text", "shortName")
    if kind in _CARDS:
        return _attr(node, "url")
    if kind == "date":
        millis = _attr(node, "timestamp")
        if not millis.isdigit():
            raise HarvestError("ADF date: expected epoch milliseconds")
        try:
            return datetime.fromtimestamp(int(millis) // 1000, UTC).strftime("%Y-%m-%d")
        except (OverflowError, OSError, ValueError) as error:
            raise HarvestError("ADF date: epoch milliseconds out of range") from error
    return ""  # rule, media, mediaInline, syncBlock


def _kind(kind: object) -> str:
    """An ADF node type for a message; anything that is not one plain word is not repeated."""
    return kind if isinstance(kind, str) and re.fullmatch(r"[A-Za-z]{1,40}", kind) else "?"


def _walk(node: Any, depth: int, unread: Counter[str]) -> str:
    """The text of ``node``; an unknown kind reads as empty and is counted in ``unread``."""
    if not isinstance(node, dict) or not isinstance(node.get("type"), str):
        raise HarvestError("ADF: expected a node object with a type")
    kind = node["type"]
    if depth > _MAX_DEPTH:
        raise HarvestError("ADF: nested too deep")
    if kind in ADF_LEAVES:
        return _leaf(node)
    if kind not in ADF_TEXT_BLOCKS | ADF_CONTAINERS:
        unread[_kind(kind)] += 1
        return ""
    children = _items(node, "content")
    if kind in ADF_TEXT_BLOCKS:
        known = [child for child in children if child.get("type") in ADF_INLINE]
        unread.update(_kind(c.get("type")) for c in children if c.get("type") not in ADF_INLINE)
        return "".join(_leaf(child) for child in known)
    return "\n".join(_walk(child, depth + 1, unread) for child in children)


def adf_text(document: Any, unread: Counter[str] | None = None) -> str:
    """The text of an ADF document; a string or a wrong shape is refused. So is an unknown node
    kind, unless the caller passes ``unread`` to collect them and refuses the ticket itself."""
    if not isinstance(document, dict) or document.get("type") != "doc":
        raise HarvestError("expected an ADF document (Jira Cloud REST v3)")
    found: Counter[str] = Counter()
    text = _walk(document, 0, found).strip("\n")
    if found and unread is None:
        raise HarvestError(f"ADF: unknown node type(s) {', '.join(sorted(found))}")
    if unread is not None:
        unread.update(found)
    return text


def _project(config: WikiConfig) -> str:
    if not _PROJECT.fullmatch(config.project):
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
        if not _ISSUE_KEY.fullmatch(key):
            raise HarvestError("a link target is not a Jira key")
    return [{"rel": "ticket", "target": key} for key in sorted(keys)]


def _public(comment: dict[str, Any]) -> bool:
    """False for a comment the tracker restricted or marked internal (below the ticket's reach)."""
    return not comment.get("visibility") and comment.get("jsdPublic") is not False


def _nodes(node: Any) -> Iterator[dict[str, Any]]:
    """Every node of an ADF document ``adf_text`` has already accepted."""
    if isinstance(node, dict):
        yield node
        for child in _items(node, "content"):
            yield from _nodes(child)


def _mentions(document: Any) -> Iterator[str]:
    return (_attr(node, "text") for node in _nodes(document) if node.get("type") == "mention")


def _in_part(document: Any) -> int:
    """How many nodes of an accepted document hold more than the text read from them."""
    return sum(
        node.get("type") in _IN_PART or (node.get("type") in _CARDS and not _attr(node, "url"))
        for node in _nodes(document)
    )


def _authors(comments: Iterable[dict[str, Any]]) -> Iterator[str]:
    for comment in comments:
        author = _node(comment, "author")
        if _text(author, "accountType") != "app":
            yield _text(author, "displayName")


def _ticket(
    issue: dict[str, Any],
    config: WikiConfig,
    getter: Getter,
    base: str,
    project: str,
    people: dict[str, set[str]],
    unread: Counter[str],
    in_part: Counter[str],
) -> dict[str, Any]:
    key = _text(issue, "key")
    if not re.match(rf"^{re.escape(project)}-[0-9]+$", key):
        raise HarvestError(f"an issue key in the reply is not in project {project}")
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
        "body": "" if description is None else adf_text(description, unread),
        "state": _text(_node(fields, "status"), "name"),
        "created": utc(_text(fields, "created")),
        "updated": utc(_text(fields, "updated")),
        "labels": sorted({label for label in labels if label}),
        "links": _links(fields),
    }
    comments: list[dict[str, Any]] = []
    if config.harvest_comments:
        comments = _comments(issue, getter, base, key)
        rows = {
            (utc(_text(c, "created")), adf_text(c.get("body"), unread))
            for c in comments
            if _public(c)
        }
        ticket["comments"] = [{"created": at, "body": body} for at, body in sorted(rows)]
    if config.harvest_changelog:
        ticket["changelog"] = _changes(_histories(issue, getter, base, key))
    if unread:
        return ticket  # refused by the caller: its documents are not safe to read further
    if parts := sum(map(_in_part, [description, *(c.get("body") for c in comments if _public(c))])):
        in_part[key] = parts
    if config.redaction_mode == "redact":
        names = {*_mentions(description), *_authors(comments)}
        names.update(*(_mentions(c.get("body")) for c in comments))
        people[key] = names - {""}
    return ticket


def _search(
    get: Getter, base: str, jql: str, fields: str = FIELDS, changelog: bool = False
) -> Iterator[dict[str, Any]]:
    """Every issue ``jql`` finds, page by page."""
    params: dict[str, str | int] = {"jql": jql, "fields": fields, "maxResults": PAGE_SIZE}
    if changelog:
        params["expand"] = "changelog"
    seen: set[str] = set()
    token = ""
    while True:
        reply = _page(get, base, "/rest/api/3/search/jql", **params | _after(token))
        yield from _items(reply, "issues")
        token = _text(reply, "nextPageToken")
        if reply.get("isLast") is True:
            return
        if not token or not _TOKEN.match(token) or token in seen:
            raise HarvestError("Jira gave a next-page token that is empty, malformed or repeated")
        seen.add(token)


def _named(get: Getter, base: str, project: str, scope: Scope, changelog: bool) -> list[Any]:
    """The issues ``scope`` names, one query each: Jira fails a whole ``key in`` list on one bad
    key without saying which. A missing one, or an epic that is no epic, is an error naming it."""
    found, missing, not_epics = [], [], []
    for key in sorted(scope.keys):
        jql = f'project = "{project}" AND key = "{key}"'
        try:
            issues = list(_search(get, base, jql, changelog=changelog))
        except JiraStatus as error:
            if error.code not in (400, 404):
                raise
            issues = []
        if [_text(issue, "key") for issue in issues] != [key]:
            missing.append(key)
            continue
        level = _node(_node(issues[0], "fields"), "issuetype").get("hierarchyLevel", EPIC_LEVEL)
        if key in scope.epics and level != EPIC_LEVEL:
            not_epics.append(key)
        found += issues
    problems = []
    if missing:
        problems.append(f"missing, moved or not readable with this login: {', '.join(missing)}")
    if not_epics:
        problems.append(f"not an epic: {', '.join(not_epics)}")
    if problems:
        raise HarvestError("tracker.scope: " + "; ".join(problems))
    return found


def _in(keys: list[str]) -> str:
    for key in keys:
        if not _ISSUE_KEY.fullmatch(key):
            raise HarvestError("Jira gave an issue key that is not a Jira key")
    return "parent in (" + ", ".join(f'"{key}"' for key in keys) + ")"


def _scoped(
    get: Getter, base: str, project: str, scope: Scope, floor: str, changelog: bool
) -> tuple[list[Any], list[str]]:
    """The issues in ``scope`` and what to tell the person. ``parent`` finds direct children only,
    so an epic's children are listed first and then asked for their own (sub-tasks)."""
    issues = _named(get, base, project, scope, changelog)
    notes: list[str] = []
    if scope.epics:
        epics = _in(list(scope.epics))
        # Listed without the date floor: an old child may hold a new sub-task.
        listed = _search(get, base, f'project = "{project}" AND {epics}', fields="issuetype")
        parents = sorted({*scope.epics, *(_text(issue, "key") for issue in listed)})
        for at in range(0, len(parents), PARENTS_PER_QUERY):
            under = _in(parents[at : at + PARENTS_PER_QUERY])
            jql = f'project = "{project}" AND {under}{floor} ORDER BY created ASC, key ASC'
            issues += _search(get, base, jql, changelog=changelog)
        others = _search(get, base, f'project != "{project}" AND {epics}', fields="issuetype")
        if count := sum(1 for _ in others):
            notes.append(f"{count} child ticket(s) in another project were not read")
    return list({_text(issue, "key"): issue for issue in issues}.values()), notes


def fetch_tickets(config: WikiConfig, getter: Getter | None = None) -> Fetched:
    """The issues of ``config.project`` created on or after ``since``, as tickets: every one, or
    those ``tracker.scope`` names (512)."""
    project, base = _project(config), _base_url(config)
    if config.since is not None and not _SINCE.fullmatch(config.since):
        raise HarvestError(f"tracker.since {config.since!r} is not YYYY-MM-DD")
    get = getter or (lambda url: http_get(url, base))
    # created >= is read in the Jira user's zone, a superset; filtered on the UTC time below.
    floor = f' AND created >= "{config.since}"' if config.since else ""
    notes: list[str] = []
    issues: Iterable[dict[str, Any]]
    if config.scope is None:
        jql = f'project = "{project}"{floor} ORDER BY created ASC, key ASC'
        issues = _search(get, base, jql, changelog=config.harvest_changelog)
    else:
        issues, notes = _scoped(get, base, project, config.scope, floor, config.harvest_changelog)
    tickets: dict[str, dict[str, Any]] = {}
    people: dict[str, set[str]] = {}
    refused: dict[str, Counter[str]] = {}
    in_part: Counter[str] = Counter()
    for issue in issues:
        unread: Counter[str] = Counter()
        row = _ticket(issue, config, get, base, project, people, unread, in_part)
        if config.since and row["created"] < f"{config.since}T00:00:00Z":
            in_part.pop(row["id"], None)
        elif unread:
            refused[row["id"]] = unread
        else:
            tickets[row["id"]] = row
    if config.scope and (early := sorted(config.scope.keys - set(tickets))):
        notes.append(f"named in scope but created before since, not kept: {', '.join(early)}")
    if in_part:
        notes.append(
            f"{in_part.total()} app block(s), synced block(s) or card(s) in {len(in_part)} "
            "ticket(s) were read in part: their settings or source hold more"
        )
    rows = sorted(tickets.values(), key=lambda row: (row["created"], row["id"]))
    fetched = Fetched(rows, notes, people)
    if refused:
        raise UnreadNodes(refused, fetched)
    return fetched


def _after(token: str) -> dict[str, str]:
    return {"nextPageToken": token} if token else {}
