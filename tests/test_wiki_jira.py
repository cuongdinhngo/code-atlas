"""The Jira tracker adapter (469): synthetic pages map to the ticket schema, every call is a
guarded GET, and the adapter holds no write verb. No test reaches the network: pages come from
``tests/fixtures/wiki/`` through an injected getter, and the real ``http_get`` meets a fake opener.
"""

from __future__ import annotations

import ast
import base64
import copy
import io
import json
import urllib.request
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError

import pytest

from tests.wiki_scope_jira import FakeJira
from tests.wiki_scope_jira import issue as jira_issue
from tests.wiki_trackers import JIRA_BASE, JIRA_PAGES, hide, jira_config, recorded_jira
from wiki_kit import cli, harvest, jira
from wiki_kit.shards import read_shard
from wiki_kit.ticket import HarvestError, UnreadNodes

KIT = Path(__file__).resolve().parent.parent / "wiki_kit"
SEARCH = f"{JIRA_BASE}/rest/api/3/search/jql"
# A URL with userinfo, split so the address sweep does not read it as an email.
USERINFO = "https://user" + "@tracker.example.org"
PAGES: dict[str, Any] = json.loads(JIRA_PAGES.read_text(encoding="utf-8"))


def _tickets(tmp_path: Path, **tracker: Any) -> dict[str, dict[str, Any]]:
    config = jira_config(tmp_path, **tracker)
    return {t["id"]: t for t in jira.fetch_tickets(config, recorded_jira())}


def _serving(search: dict[str, Any]) -> jira.Getter:
    """A getter whose search replies are ``search`` (page token -> reply)."""
    topup = recorded_jira()
    return lambda url: json.dumps(search[_token(url)]) if "search/jql" in url else topup(url)


def _token(url: str) -> str:
    return url.split("nextPageToken=")[1].split("&")[0] if "nextPageToken=" in url else ""


def _doc(*blocks: dict[str, Any]) -> dict[str, Any]:
    return {"type": "doc", "version": 1, "content": list(blocks)}


def _para(*inline: dict[str, Any]) -> dict[str, Any]:
    return {"type": "paragraph", "content": list(inline)}


def _issue(**fields: Any) -> dict[str, Any]:
    issue = copy.deepcopy(PAGES["search"][""]["issues"][1])
    issue["fields"].update(fields)
    return issue


# --------------------------------------------------------------------------- AC1: the mapping


def test_an_issue_maps_to_a_ticket(tmp_path: Path) -> None:
    assert _tickets(tmp_path)["EXAMPLE-1"] == {
        "schema_version": 1,
        "id": "EXAMPLE-1",
        "source": "jira",
        "url": "https://tracker.example.org/browse/EXAMPLE-1",
        "type": "story",
        "title": "Export totals per region",
        "body": "Goal\nGroup totals by region\nthen export.\nask @pat\n✅ READY\n"
        "https://tracker.example.org/browse/EXAMPLE-2 due 2026-03-06",
        "state": "Done",
        "created": "2026-03-02T09:00:00Z",  # 10:00 at +0100, in UTC
        "updated": "2026-03-03T11:00:00Z",
        "labels": ["audit", "ledger"],
        "comments": [{"created": "2026-03-02T12:00:00Z", "body": "Agreed."}],
        "changelog": [
            {"at": "2026-03-03T09:00:00Z", "field": "status", "from": "In Progress", "to": "Done"},
            {"at": "2026-03-04T08:00:00Z", "field": "labels", "from": "", "to": "audit"},
        ],
        "links": [
            {"rel": "ticket", "target": "EXAMPLE-2"},
            {"rel": "ticket", "target": "EXAMPLE-3"},
            {"rel": "ticket", "target": "EXAMPLE-8"},
        ],
    }


def test_every_page_is_read_and_a_null_description_is_empty(tmp_path: Path) -> None:
    tickets = _tickets(tmp_path)
    assert sorted(tickets) == ["EXAMPLE-1", "EXAMPLE-2", "EXAMPLE-3"]  # issues span two pages
    assert tickets["EXAMPLE-2"]["body"] == ""
    assert tickets["EXAMPLE-3"]["type"] == "sub-task"  # sub-tasks are tickets too
    assert tickets["EXAMPLE-3"]["links"] == [{"rel": "ticket", "target": "EXAMPLE-1"}]


def test_adf_becomes_text() -> None:
    marked = {"type": "text", "text": "bold", "marks": [{"type": "strong"}]}
    document = _doc(
        {"type": "heading", "attrs": {"level": 1}, "content": [{"type": "text", "text": "T"}]},
        _para({"type": "text", "text": "a"}, {"type": "hardBreak"}, marked),
        {
            "type": "orderedList",
            "content": [
                {"type": "listItem", "content": [_para({"type": "text", "text": "one"})]},
                {"type": "listItem", "content": [_para({"type": "text", "text": "two"})]},
            ],
        },
        {"type": "codeBlock", "content": [{"type": "text", "text": "x = 1"}]},
        {"type": "mediaSingle", "content": [{"type": "media", "attrs": {"id": "m"}}]},
    )
    assert jira.adf_text(document) == "T\na\nbold\none\ntwo\nx = 1"


def _caption(*inline: dict[str, Any]) -> dict[str, Any]:
    media = {"type": "media", "attrs": {"id": "m", "type": "file", "collection": ""}}
    return {"type": "mediaSingle", "content": [media, {"type": "caption", "content": list(inline)}]}


def test_the_caption_of_an_image_is_text() -> None:
    said = {"type": "text", "text": "Totals, seen by "}
    mention = {"type": "mention", "attrs": {"id": "7", "text": "@pat"}}
    rest = {"type": "text", "text": "after the export"}
    document = _doc(_caption(said, mention, {"type": "hardBreak"}, rest))
    assert jira.adf_text(document) == "Totals, seen by @pat\nafter the export"


@pytest.mark.parametrize(
    ("label", "document"),
    [
        ("an unknown block", _doc({"type": "novelBlock", "content": []})),
        ("an unknown inline node", _doc(_para({"type": "novelInline"}))),
        ("an unknown inline node in a caption", _doc(_caption({"type": "novelInline"}))),
        ("a block inside a paragraph", _doc(_para(_para()))),
        ("a string where ADF is expected", "plain text"),
        ("a document of the wrong type", {"type": "paragraph", "content": []}),
        ("content that is not a list", _doc({"type": "paragraph", "content": "x"})),
        ("a text that is a number", _doc(_para({"type": "text", "text": 1}))),
        ("a date that is not a timestamp", _doc(_para({"type": "date", "attrs": {}}))),
    ],
)
def test_an_unknown_adf_node_fails_closed(label: str, document: Any) -> None:
    with pytest.raises(HarvestError):
        jira.adf_text(document)


_SAID = _para({"type": "text", "text": "inner"})
_CARD = {"attrs": {"url": "https://example.org/a"}}
_APP = {"extensionType": "com.example.app", "extensionKey": "chart", "parameters": {"q": "hid"}}


@pytest.mark.parametrize(
    ("node", "text", "in_part"),
    [
        ({"type": "blockCard"} | _CARD, "https://example.org/a", 0),
        ({"type": "embedCard"} | _CARD, "https://example.org/a", 0),
        ({"type": "blockCard", "attrs": {"data": {"name": "hid"}}}, "", 1),
        (_para({"type": "inlineCard", "attrs": {"data": {"name": "hid"}}}), "", 1),
        (
            {"type": "layoutSection", "content": [{"type": "layoutColumn", "content": [_SAID]}]},
            "inner",
            0,
        ),
        (
            {"type": "taskList", "content": [{"type": "blockTaskItem", "content": [_SAID]}]},
            "inner",
            0,
        ),
        (
            _para({"type": "placeholder", "attrs": {"text": "Steps to repeat"}}),
            "Steps to repeat",
            0,
        ),
        ({"type": "extension", "attrs": _APP | {"text": "shown"}}, "shown", 1),
        (_para({"type": "inlineExtension", "attrs": _APP | {"text": "shown"}}), "shown", 1),
        ({"type": "bodiedExtension", "attrs": _APP, "content": [_SAID]}, "inner", 1),
        ({"type": "bodiedSyncBlock", "content": [_SAID]}, "inner", 0),
        ({"type": "syncBlock", "attrs": {"resourceId": "r", "localId": "l"}}, "", 1),
    ],
    ids=lambda value: value["type"] if isinstance(value, dict) else None,
)
def test_every_published_node_is_read_and_a_part_not_read_is_counted(
    tmp_path: Path, node: dict[str, Any], text: str, in_part: int
) -> None:
    assert jira.adf_text(_doc(node)) == text
    got = jira.fetch_tickets(
        jira_config(tmp_path), FakeJira(jira_issue("EXAMPLE-1", description=_doc(node)))
    )
    want = [f"{in_part} app block(s), synced block(s) or card(s) in 1 ticket(s) were read in part: "
            "their settings or source hold more"]  # fmt: skip
    assert list(got.notes) == (want if in_part else [])


def _refusing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *hidden: str) -> int:
    """Harvest three tickets, two of them with nodes the adapter does not read."""
    novel = {"type": "novelBlock", "content": [_para({"type": "text", "text": "Zebulon"})]}
    comment = {"created": "2026-03-04T05:06:07.000+0000", "body": _doc(novel)}
    tracker = FakeJira(
        jira_issue("EXAMPLE-1", description=_doc(novel, novel, _para({"type": "novelInline"}))),
        jira_issue("EXAMPLE-2", description=_doc(_SAID)),
        jira_issue("EXAMPLE-3", comment={"comments": [comment], "total": 1}),
    )
    jira_config(tmp_path)
    hide(tmp_path, *hidden)
    monkeypatch.setitem(harvest.FETCHERS, "jira", lambda c: jira.fetch_tickets(c, tracker))
    return cli.main(["--repo", str(tmp_path), "harvest"])


def test_one_run_names_every_unknown_node_and_its_tickets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _refusing(tmp_path, monkeypatch) == cli.HARVEST_FAILED
    assert capsys.readouterr().err == (
        "code-atlas-wiki harvest: ADF: unknown node type(s), nothing was written: "
        "novelBlock 3 in 2 ticket(s) (EXAMPLE-1, EXAMPLE-3); "
        "novelInline 1 in 1 ticket(s) (EXAMPLE-1)\n"
    )
    assert not (tmp_path / "wiki" / "tickets").exists()


def test_a_hidden_ticket_with_an_unknown_node_is_not_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _refusing(tmp_path, monkeypatch, "EXAMPLE-1") == cli.HARVEST_FAILED
    said = capsys.readouterr().err
    assert "novelBlock 1 in 1 ticket(s) (EXAMPLE-3)" in said
    assert "EXAMPLE-1" not in said and "novelInline" not in said


def test_hidden_tickets_alone_do_not_stop_the_harvest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _refusing(tmp_path, monkeypatch, "EXAMPLE-1", "EXAMPLE-3") == cli.OK
    printed = capsys.readouterr()
    assert "harvested 1 ticket(s)" in printed.out
    assert "EXAMPLE-" not in printed.out + printed.err


def test_a_long_list_of_tickets_is_cut_and_says_so() -> None:
    error = UnreadNodes({f"FIELD-{n}": {"novel": 1} for n in range(1, 26)})
    assert "novel 25 in 25 ticket(s) (FIELD-1, FIELD-2, " in str(error)
    assert str(error).endswith("FIELD-20 and 5 more)")


def test_an_adf_nest_that_is_too_deep_fails_closed() -> None:
    node: dict[str, Any] = _para()
    for _ in range(jira._MAX_DEPTH + 2):
        node = {"type": "blockquote", "content": [node]}
    with pytest.raises(HarvestError, match="too deep"):
        jira.adf_text(_doc(node))


@pytest.mark.parametrize(
    ("label", "reply"),
    [
        ("not JSON", "{} garbage"),
        ("not an object", "[]"),
        ("issues that are not a list", '{"issues": {}}'),
        ("issues that are scalars", '{"issues": [1]}'),
        ("a key that is a number", '{"issues": [{"key": 1}]}'),
        ("a key of another project", '{"issues": [{"key": "OTHER-1", "fields": {}}]}'),
        (
            "a time that is not Jira's",
            '{"issues": [{"key": "EXAMPLE-1", "fields": {"created": "x"}}]}',
        ),
        (
            "labels that are a string",
            '{"issues": [{"key": "EXAMPLE-1", "fields": {"labels": "a"}}]}',
        ),
        (
            "a description that is a string",
            '{"issues": [{"key": "EXAMPLE-1", "fields": {'
            '"created": "2026-03-04T05:06:07.000+0000", "updated": "2026-03-04T05:06:07.000+0000",'
            '"description": "wiki markup"}}]}',
        ),
    ],
)
def test_a_reply_of_the_wrong_shape_fails_closed(tmp_path: Path, label: str, reply: str) -> None:
    config = jira_config(tmp_path)
    with pytest.raises(HarvestError):
        jira.fetch_tickets(config, lambda url: reply)


@pytest.mark.parametrize(
    "stamp",
    [
        "2026-03-04",
        "2026-03-04T05:06:07Z",
        "2026-03-04T05:06:07.000",
        "2026-13-04T05:06:07+0000",
        "",
    ],
)
def test_a_time_that_is_not_a_jira_stamp_is_refused(stamp: str) -> None:
    with pytest.raises(HarvestError):
        jira.utc(stamp)


def test_times_are_converted_to_utc_without_milliseconds() -> None:
    assert jira.utc("2026-03-04T05:06:07.123+0000") == "2026-03-04T05:06:07Z"
    assert jira.utc("2026-03-04T23:30:00.000-0200") == "2026-03-05T01:30:00Z"
    assert jira.utc("2026-03-04T00:30:00+0100") == "2026-03-03T23:30:00Z"


@pytest.mark.parametrize("project", ["example", "EX AMPLE", 'EX"X', "1EX", "EX-1"])
def test_a_project_that_is_not_a_jira_key_is_refused(tmp_path: Path, project: str) -> None:
    config = jira_config(tmp_path, project=project)
    with pytest.raises(HarvestError, match="Jira project key"):
        jira.fetch_tickets(config, recorded_jira())


@pytest.mark.parametrize(
    "base_url",
    [
        "https://",
        USERINFO,
        "https://tracker.example.org?x=1",
        "https://tracker.example.org#x",
        "https://tracker.example.org/a b",
        "https://tracker.example.org/../x",
    ],
)
def test_a_base_url_that_is_not_https_host_context_is_refused(
    tmp_path: Path, base_url: str
) -> None:
    config = jira_config(tmp_path, base_url=base_url)
    with pytest.raises(HarvestError, match="base_url"):
        jira.fetch_tickets(config, recorded_jira())


def test_a_trailing_slash_and_a_context_path_are_kept_right(tmp_path: Path) -> None:
    config = jira_config(tmp_path, base_url="https://tracker.example.org/jira/")
    calls: list[str] = []
    getter = _serving({"": {"issues": [], "isLast": True}})

    def spy(url: str) -> str:
        calls.append(url)
        return getter(url)

    assert jira.fetch_tickets(config, spy) == []
    assert calls[0].startswith("https://tracker.example.org/jira/rest/api/3/search/jql?")


def test_since_keeps_tickets_created_on_or_after_it(tmp_path: Path) -> None:
    calls: list[str] = []
    config = jira_config(tmp_path, since="2026-03-15")
    tickets = jira.fetch_tickets(config, recorded_jira(calls))
    assert [t["id"] for t in tickets] == ["EXAMPLE-2", "EXAMPLE-3"]
    assert "created+%3E%3D+%222026-03-15%22" in calls[0]


def test_tickets_are_deduplicated_and_sorted(tmp_path: Path) -> None:
    first = PAGES["search"][""]["issues"]
    reply = {
        "": {"issues": [first[1], first[0]], "nextPageToken": "t2"},
        "t2": {"issues": [first[0]], "isLast": True},
    }
    config = jira_config(tmp_path)
    tickets = jira.fetch_tickets(config, _serving(reply))
    assert [t["id"] for t in tickets] == ["EXAMPLE-1", "EXAMPLE-2"]


def test_a_repeated_next_page_token_fails_instead_of_looping(tmp_path: Path) -> None:
    reply = {"": {"issues": [], "nextPageToken": "t"}, "t": {"issues": [], "nextPageToken": "t"}}
    with pytest.raises(HarvestError, match="next-page token"):
        jira.fetch_tickets(jira_config(tmp_path), _serving(reply))


def test_a_next_page_token_that_is_not_plain_text_is_refused(tmp_path: Path) -> None:
    reply = {"": {"issues": [], "nextPageToken": "a b\n"}}
    with pytest.raises(HarvestError, match="next-page token"):
        jira.fetch_tickets(jira_config(tmp_path), _serving(reply))


def test_a_page_with_no_token_that_is_not_last_fails_closed(tmp_path: Path) -> None:
    reply = {"": {"issues": [], "isLast": False}}
    with pytest.raises(HarvestError, match="next-page token"):
        jira.fetch_tickets(jira_config(tmp_path), _serving(reply))


def test_an_embedded_list_without_a_total_fails_closed(tmp_path: Path) -> None:
    issue = json.loads(json.dumps(PAGES["search"][""]["issues"][0]))
    del issue["changelog"]["total"]
    reply = {"": {"issues": [issue], "isLast": True}}
    with pytest.raises(HarvestError, match="total"):
        jira.fetch_tickets(jira_config(tmp_path), _serving(reply))


def test_an_adf_date_out_of_range_fails_closed() -> None:
    date = {"type": "date", "attrs": {"timestamp": "9" * 30}}
    doc = {"type": "doc", "content": [{"type": "paragraph", "content": [date]}]}
    with pytest.raises(HarvestError, match="out of range"):
        jira.adf_text(doc)


# --------------------------------------------------------------------------- R2: what is kept


def test_the_changelog_keeps_only_listed_fields(tmp_path: Path) -> None:
    ticket = _tickets(tmp_path)["EXAMPLE-1"]
    assert {c["field"] for c in ticket["changelog"]} == {"status", "labels"}
    assert "assignee" not in json.dumps(ticket) and "Story points" not in json.dumps(ticket)
    every = {"fieldId": "x", "fromString": "a", "toString": "b"}
    history = {"created": "2026-03-04T05:06:07.000+0000"}
    rows = jira._changes(
        [history | {"items": [every | {"fieldId": fid} for fid in sorted(jira.CHANGELOG_FIELDS)]}]
    )
    assert sorted(r["field"] for r in rows) == sorted(jira.CHANGELOG_FIELDS)
    skipped = ("assignee", "reporter", "customfield_10001", "description", "")
    assert jira._changes([history | {"items": [every | {"fieldId": f} for f in skipped]}]) == []
    assert jira._changes([history | {"items": [{"field": "status"}]}]) == []  # no fieldId at all


def test_a_changelog_value_that_is_null_reads_as_empty() -> None:
    history = {"created": "2026-03-04T05:06:07.000+0000"}
    item = {"fieldId": "resolution", "fromString": None, "toString": "Done"}
    assert jira._changes([history | {"items": [item]}]) == [
        {"at": "2026-03-04T05:06:07Z", "field": "resolution", "from": "", "to": "Done"}
    ]


def test_a_truncated_list_is_topped_up(tmp_path: Path) -> None:
    calls: list[str] = []
    config = jira_config(tmp_path)
    tickets = {t["id"]: t for t in jira.fetch_tickets(config, recorded_jira(calls))}
    topped = [c.split("?")[0] for c in calls if "/issue/" in c]
    assert topped == [
        f"{JIRA_BASE}/rest/api/3/issue/EXAMPLE-2/comment",
        f"{JIRA_BASE}/rest/api/3/issue/EXAMPLE-2/changelog",
    ]  # only the issue whose embedded lists are short
    assert [c["body"] for c in tickets["EXAMPLE-2"]["comments"]] == ["First.", "Second."]
    assert [c["field"] for c in tickets["EXAMPLE-2"]["changelog"]] == ["summary", "status"]


def test_a_complete_list_makes_no_extra_call(tmp_path: Path) -> None:
    calls: list[str] = []
    config = jira_config(tmp_path)
    reply = {"": {"issues": [PAGES["search"][""]["issues"][0]], "isLast": True}}
    serve = _serving(reply)

    def spy(url: str) -> str:
        calls.append(url)
        return serve(url)

    jira.fetch_tickets(config, spy)
    assert len(calls) == 1


def test_a_restricted_comment_is_skipped(tmp_path: Path) -> None:
    comments = _tickets(tmp_path)["EXAMPLE-1"]["comments"]
    assert [c["body"] for c in comments] == ["Agreed."]  # a role-restricted and an internal one go
    assert jira._public({"jsdPublic": True}) and jira._public({"visibility": None})
    assert not jira._public({"visibility": {"type": "group", "value": "x"}})
    assert not jira._public({"jsdPublic": False})


def test_toggles_off_skip_the_comment_and_changelog_work(tmp_path: Path) -> None:
    calls: list[str] = []
    config = jira_config(tmp_path, comments=False, changelog=False)
    jira.fetch_tickets(config, recorded_jira(calls))
    assert len(calls) == 2  # two search pages, no top-up
    assert "expand" not in calls[0]
    assert all(
        "comment" not in t and "changelog" not in t
        for t in jira.fetch_tickets(config, recorded_jira())
    )


# --------------------------------------------------------------------------- AC2: no write verb

REFUSED = {
    "http": SEARCH.replace("https", "http"),
    "another host": "https://elsewhere.example.org/rest/api/3/search/jql",
    "a host that only starts the same": "https://tracker.example.org.elsewhere.org/rest/api/3/search/jql",
    "userinfo": f"{USERINFO}/rest/api/3/search/jql",
    "a fragment": f"{SEARCH}#x",
    "an endpoint off the list": f"{JIRA_BASE}/rest/api/3/issue/EXAMPLE-1",
    "the old search": f"{JIRA_BASE}/rest/api/3/search",
    "a write endpoint": f"{JIRA_BASE}/rest/api/3/issue/EXAMPLE-1/transitions",
    "a comment of no issue": f"{JIRA_BASE}/rest/api/3/issue//comment",
    "an issue that is not a key": f"{JIRA_BASE}/rest/api/3/issue/1/comment",
    "a dot-dot segment": f"{JIRA_BASE}/rest/api/3/issue/EXAMPLE-1/../comment",
    "a path below an allowed one": f"{SEARCH}/x",
    "another API version": f"{JIRA_BASE}/rest/api/2/search/jql",
    "a bare host": JIRA_BASE,
    "not a URL": "search/jql",
    "a file URL": "file:///etc/passwd",
}


@pytest.mark.parametrize("label", sorted(REFUSED))
def test_require_read_only_refuses_every_other_url(label: str) -> None:
    with pytest.raises(HarvestError, match="refused"):
        jira.require_read_only(REFUSED[label], JIRA_BASE)


@pytest.mark.parametrize(
    "url",
    [
        f"{SEARCH}?jql=x",
        f"{JIRA_BASE}/rest/api/3/issue/EXAMPLE-7/comment?startAt=0",
        f"{JIRA_BASE}/rest/api/3/issue/AB_C1-7/changelog?startAt=0&maxResults=100",
    ],
)
def test_require_read_only_admits_the_three_endpoints(url: str) -> None:
    jira.require_read_only(url, JIRA_BASE)


def test_a_context_path_is_part_of_the_base() -> None:
    base = f"{JIRA_BASE}/jira"
    jira.require_read_only(f"{base}/rest/api/3/search/jql?x=1", base)
    with pytest.raises(HarvestError, match="refused"):
        jira.require_read_only(SEARCH, base)  # outside the context path


class _Reply:
    def __init__(self, data: bytes) -> None:
        self.data = data

    def read(self, size: int = -1) -> bytes:
        return self.data if size < 0 else self.data[:size]

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None


class _Opener:
    """Stands in for ``OpenerDirector``: records each request and its timeout, answers once."""

    def __init__(self, answer: bytes | BaseException = b"{}") -> None:
        self.answer = answer
        self.opened: list[tuple[urllib.request.Request, float | None]] = []

    def open(self, request: urllib.request.Request, timeout: float | None = None) -> _Reply:
        self.opened.append((request, timeout))
        if isinstance(self.answer, BaseException):
            raise self.answer
        return _Reply(self.answer)


@pytest.fixture
def credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JIRA_EMAIL", "bot@example.org")
    monkeypatch.setenv("JIRA_API_TOKEN", "s3cret-token")


def _get(opener: _Opener, url: str = SEARCH) -> str:
    return jira.http_get(url, JIRA_BASE, opener=opener)  # type: ignore[arg-type]


def test_the_getter_checks_before_it_opens(
    monkeypatch: pytest.MonkeyPatch, credentials: None
) -> None:
    opener = _Opener()
    for url in sorted(REFUSED.values()):
        with pytest.raises(HarvestError, match="refused"):
            _get(opener, url)
    assert opener.opened == []  # nothing was opened for any refused URL
    monkeypatch.delenv("JIRA_EMAIL")
    with pytest.raises(HarvestError, match="refused"):  # the guard comes before the credentials
        _get(opener, REFUSED["http"])


def test_the_getter_sends_one_get_with_basic_auth(credentials: None) -> None:
    opener = _Opener(b'{"ok": true}')
    assert _get(opener) == '{"ok": true}'
    ((request, timeout),) = opener.opened
    assert request.get_method() == "GET" and request.data is None
    wanted = "Basic " + base64.b64encode(b"bot@example.org:s3cret-token").decode()
    assert request.get_header("Authorization") == wanted
    assert timeout == jira.JIRA_TIMEOUT_S == 600


def test_missing_credentials_name_both_variables_and_open_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opener = _Opener()
    monkeypatch.delenv("JIRA_EMAIL", raising=False)
    monkeypatch.delenv("JIRA_API_TOKEN", raising=False)
    with pytest.raises(HarvestError, match="JIRA_EMAIL and JIRA_API_TOKEN"):
        _get(opener)
    monkeypatch.setenv("JIRA_API_TOKEN", "s3cret-token")  # one of the two is not enough
    with pytest.raises(HarvestError, match="JIRA_EMAIL and JIRA_API_TOKEN") as raised:
        _get(opener)
    assert "s3cret-token" not in str(raised.value)
    assert opener.opened == []


def test_a_redirect_is_refused() -> None:
    handler = jira._NoRedirect()
    request = urllib.request.Request(SEARCH)
    with pytest.raises(HarvestError, match="HTTP 302.*redirect is refused"):
        handler.redirect_request(
            request,
            io.BytesIO(),
            302,
            "Found",
            {},
            "https://elsewhere.example.org/x",  # type: ignore[arg-type]
        )
    handlers = [type(h) for h in jira._opener().handlers]  # type: ignore[attr-defined]
    assert jira._NoRedirect in handlers and urllib.request.HTTPRedirectHandler not in handlers


def test_a_reply_url_is_never_followed(tmp_path: Path) -> None:
    foreign = "https://elsewhere.example.org/rest/api/3/search/jql?nextPageToken=bad"
    pages = copy.deepcopy(PAGES)
    pages["search"][""] |= {"self": foreign, "next": foreign, "nextPageUrl": foreign}
    for issue in pages["search"][""]["issues"]:
        issue["self"] = foreign
        issue["fields"]["issuelinks"] = [{"outwardIssue": {"key": "EXAMPLE-3", "self": foreign}}]
    calls: list[str] = []
    topup = recorded_jira()

    def getter(url: str) -> str:
        calls.append(url)
        return json.dumps(pages["search"][_token(url)]) if "search/jql" in url else topup(url)

    tickets = jira.fetch_tickets(jira_config(tmp_path), getter)
    assert tickets and calls
    assert all(url.startswith(JIRA_BASE + "/rest/api/3/") for url in calls)
    assert not any("elsewhere" in url or "bad" in url.split("nextPageToken=")[-1] for url in calls)


def test_a_reply_url_that_reaches_the_guard_is_refused(credentials: None) -> None:
    opener = _Opener()
    with pytest.raises(HarvestError, match="refused"):
        _get(opener, "https://elsewhere.example.org/rest/api/3/search/jql?nextPageToken=x")
    assert opener.opened == []


def test_a_getter_that_hangs_is_stopped_by_the_timeout(credentials: None) -> None:
    opener = _Opener(TimeoutError("timed out"))
    with pytest.raises(HarvestError, match="no answer within 600s"):
        _get(opener)
    assert opener.opened[0][1] == jira.JIRA_TIMEOUT_S


def test_a_reply_over_the_size_cap_is_refused(
    monkeypatch: pytest.MonkeyPatch, credentials: None
) -> None:
    monkeypatch.setattr(jira, "MAX_REPLY_BYTES", 8)
    assert _get(_Opener(b"x" * 8)) == "x" * 8  # exactly the cap passes
    with pytest.raises(HarvestError, match="over 8 bytes"):
        _get(_Opener(b"x" * 9))


def test_a_reply_that_is_not_utf8_is_refused(credentials: None) -> None:
    with pytest.raises(HarvestError, match="not UTF-8"):
        _get(_Opener(b"\xff\xfe"))


def test_an_http_error_names_the_status_and_nothing_else(credentials: None) -> None:
    body = io.BytesIO(b"s3cret-token bot@example.org")
    error = HTTPError(SEARCH, 401, "Unauthorized", {"Set-Cookie": "k=v"}, body)  # type: ignore[arg-type]
    with pytest.raises(HarvestError) as raised:
        _get(_Opener(error))
    assert str(raised.value) == "Jira answered HTTP 401"
    assert raised.value.__cause__ is None and raised.value.__suppress_context__


def test_an_unreachable_host_is_a_harvest_error(credentials: None) -> None:
    with pytest.raises(HarvestError, match="could not be reached"):
        _get(_Opener(URLError("nodename nor servname provided")))


def test_the_adapter_holds_no_write_verb() -> None:
    """No spawn, no request body or method, and the getter's first act is the guard."""
    tree = ast.parse((KIT / "jira.py").read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not imports & {"subprocess", "http.client", "requests", "socket"}
    keywords = {k.arg for n in ast.walk(tree) if isinstance(n, ast.Call) for k in n.keywords}
    assert not keywords & {"data", "method", "json"}
    http_get = next(
        n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "http_get"
    )
    first = http_get.body[1]  # body[0] is the docstring
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call)
    assert ast.unparse(first.value.func) == "require_read_only"
    # The sweep sees a planted keyword (R6.5).
    planted = ast.parse("urllib.request.Request(url, data=b'x', method='POST')")
    seen = {k.arg for n in ast.walk(planted) if isinstance(n, ast.Call) for k in n.keywords}
    assert seen == {"data", "method"}


# --------------------------------------------------------------------------- harvest


def _harvest_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **tracker: Any) -> Path:
    jira_config(tmp_path, **tracker)
    fetch = lambda config: jira.fetch_tickets(config, recorded_jira())  # noqa: E731
    monkeypatch.setitem(harvest.FETCHERS, "jira", fetch)
    return tmp_path


def test_a_jira_harvest_writes_one_shard_per_created_month(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _harvest_repo(tmp_path, monkeypatch)
    assert cli.main(["--repo", str(root), "harvest"]) == cli.OK
    assert "harvested 3 ticket(s) into 2 shard(s)" in capsys.readouterr().out
    march = read_shard(root, root / "wiki" / "tickets" / "2026-03.jsonl")
    assert [t["id"] for t in march] == ["EXAMPLE-1", "EXAMPLE-2"]
    first = {p.name: p.read_bytes() for p in (root / "wiki" / "tickets").glob("*.jsonl")}
    assert sorted(first) == ["2026-03.jsonl", "2026-04.jsonl"]
    assert cli.main(["--repo", str(root), "harvest"]) == cli.OK
    again = {p.name: p.read_bytes() for p in (root / "wiki" / "tickets").glob("*.jsonl")}
    assert again == first  # the same tracker, the same bytes (R4.2)


def test_a_jira_harvest_without_credentials_exits_4_naming_the_variables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    jira_config(tmp_path)
    monkeypatch.delenv("JIRA_EMAIL", raising=False)
    monkeypatch.delenv("JIRA_API_TOKEN", raising=False)
    assert cli.main(["--repo", str(tmp_path), "harvest"]) == cli.HARVEST_FAILED
    assert "JIRA_EMAIL and JIRA_API_TOKEN" in capsys.readouterr().err
    assert not (tmp_path / "wiki" / "tickets").exists()


def test_a_jira_harvest_with_a_bad_ticket_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    jira_config(tmp_path)
    bad = {"": {"issues": [_issue(description="wiki markup")], "isLast": True}}
    monkeypatch.setitem(harvest.FETCHERS, "jira", lambda c: jira.fetch_tickets(c, _serving(bad)))
    assert cli.main(["--repo", str(tmp_path), "harvest"]) == cli.HARVEST_FAILED
    assert "ADF" in capsys.readouterr().err
    assert not (tmp_path / "wiki" / "tickets").exists()
