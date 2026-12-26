"""The shared ticket schema test (468): every tracker adapter's tickets pass the one checker.

Each adapter in ``tests/wiki_trackers.ADAPTERS`` reads its own synthetic pages; 469 adds Jira
there and inherits every test below. The checker itself is held to schemas.md's Ticket table.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests.wiki_trackers import ADAPTERS
from wiki_kit.shards import decode, encode
from wiki_kit.ticket import FIELDS, OBJECT_LISTS, REQUIRED, SOURCES, ticket_problems

SCHEMAS_MD = Path(__file__).resolve().parent.parent / "docs" / "wiki-standard" / "schemas.md"
TOGGLES = [(True, True), (False, False), (True, False), (False, True)]


def _table_fields() -> dict[str, bool]:
    """Field -> required, read from schemas.md's Ticket table."""
    text = SCHEMAS_MD.read_text(encoding="utf-8")
    section = text.split("## Ticket", 1)[1].split("\n## ", 1)[0]
    out = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.replace("\\|", "/").strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0].startswith("`"):
            for name in re.findall(r"`([a-z_]+)`", cells[0]):
                out[name] = cells[2] == "yes"
    return out


def test_the_checker_names_every_field_of_the_schema_table() -> None:
    table = _table_fields()
    assert len(table) >= 13, table  # the floor: an empty read would make the check below vacuous
    assert set(table) == FIELDS
    assert {name for name, required in table.items() if required} == set(REQUIRED)
    assert set(SOURCES) == {"github", "jira"}


@pytest.mark.parametrize("adapter", sorted(ADAPTERS))
@pytest.mark.parametrize(("comments", "changelog"), TOGGLES)
def test_every_adapter_ticket_passes_the_schema(
    tmp_path: Path, adapter: str, comments: bool, changelog: bool
) -> None:
    tickets = ADAPTERS[adapter](tmp_path, comments, changelog)
    assert tickets, "the synthetic pages produced no ticket"
    for ticket in tickets:
        assert ticket_problems(ticket) == [], ticket["id"]
        assert ticket["source"] == adapter
        assert ("comments" in ticket) is comments
        assert ("changelog" in ticket) is changelog


@pytest.mark.parametrize("adapter", sorted(ADAPTERS))
def test_every_adapter_ticket_round_trips_a_shard_byte_identical(
    tmp_path: Path, adapter: str
) -> None:
    data = encode(ADAPTERS[adapter](tmp_path, True, True))
    assert encode(decode(data)) == data
    assert data == encode(ADAPTERS[adapter](tmp_path, True, True))  # the same pages, the same bytes


@pytest.mark.parametrize("adapter", sorted(ADAPTERS))
def test_no_ticket_holds_a_person(tmp_path: Path, adapter: str) -> None:
    """The synthetic pages name `example-user` as author, assignee and actor; none of it is kept."""
    text = json.dumps(ADAPTERS[adapter](tmp_path, True, True))
    assert "example-user" not in text


GOOD: dict[str, Any] = {
    "schema_version": 1,
    "id": "7",
    "source": "github",
    "url": "https://tracker.example/7",
    "type": "issue",
    "title": "A title",
    "body": "",
    "state": "open",
    "created": "2026-03-04T05:06:07Z",
    "updated": "2026-03-04T05:06:07Z",
    "labels": ["a", "b"],
    "comments": [{"created": "2026-03-04T05:06:07Z", "body": "x"}],
    "changelog": [{"at": "2026-03-04T05:06:07Z", "field": "state", "from": "open", "to": "closed"}],
    "links": [{"rel": "commit", "target": "0" * 40}],
}
COMMENT = {"created": "2026-03-04T05:06:07Z", "body": "x"}
BROKEN: dict[str, dict[str, Any]] = {
    "an unknown field": {"author": "someone"},
    "a hash in the id": {"id": "#7"},
    "an empty id": {"id": ""},
    "an unknown source": {"source": "gitlab"},
    "a boolean version": {"schema_version": True},
    "a version it does not know": {"schema_version": 2},
    "a local time": {"created": "2026-03-04T05:06:07+02:00"},
    "an impossible date": {"updated": "2026-02-30T00:00:00Z"},
    "a null body": {"body": None},
    "unsorted labels": {"labels": ["b", "a"]},
    "a duplicate label": {"labels": ["a", "a"]},
    "an empty label": {"labels": [""]},
    "a duplicate comment": {"comments": [COMMENT, COMMENT]},
    "a comment with a person": {"comments": [{**COMMENT, "author": "someone"}]},
    "a comment not a string": {"comments": [{"created": "2026-03-04T05:06:07Z", "body": 1}]},
    "a changelog time not in UTC": {
        "changelog": [{"at": "yesterday", "field": "state", "from": "", "to": "x"}]
    },
    "links not a list": {"links": {"rel": "commit"}},
}


def test_a_good_ticket_passes() -> None:
    assert ticket_problems(GOOD) == []
    assert set(GOOD) == FIELDS - {"named"}, "a row with text never holds the code-only field (513)"
    assert set(OBJECT_LISTS) == FIELDS - set(REQUIRED) - {"named"}


@pytest.mark.parametrize("label", sorted(BROKEN))
def test_the_checker_refuses_each_broken_shape(label: str) -> None:
    assert ticket_problems(GOOD | BROKEN[label]), label


@pytest.mark.parametrize("field", sorted(REQUIRED))
def test_a_missing_required_field_is_refused(field: str) -> None:
    row = {k: v for k, v in GOOD.items() if k != field}
    assert f"missing {field}" in ticket_problems(row)
