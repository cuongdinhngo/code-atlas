"""``redaction.mode: code-only``: keep where a ticket touches the code and none of its words (513).

The text lives in memory for one step: ``strip`` asks the graph which names in it are code, keeps
those and drops the rest. Rows, notes and errors never hold a word that was dropped. What is kept:
``docs/wiki-standard/redaction.md``.
"""

from __future__ import annotations

import re
from typing import Any

from wiki_kit.anchor import MENTIONS, _keys, names_in
from wiki_kit.config import WikiConfig
from wiki_kit.stale import _LINK

REFUSED = "extraction: refused, redaction.mode is code-only, so no ticket text is stored to quote"
_KEPT = ("schema_version", "id", "source", "url", "type", "state", "created", "updated")


def strip(config: WikiConfig, tickets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """``tickets`` without their prose: ``named`` holds the names in it that the graph resolves.

    A pull request also keeps which kept tickets its text names, or its commits would tie to none.
    """
    named = names_in(config, tickets)
    pattern = re.compile(config.key_pattern)
    out = []
    for ticket in tickets:
        links = {(link["rel"], link["target"]) for link in ticket.get("links", [])}
        if ticket["type"] == "pull_request":
            said = _keys(pattern, f"{ticket['title']}\n{ticket['body']}")
            links |= {(MENTIONS, key) for key in said & set(named) - {ticket["id"]}}
        out.append(
            {
                **{key: ticket[key] for key in _KEPT},
                "title": "",
                "body": "",
                "labels": [],
                "links": [{"rel": rel, "target": target} for rel, target in sorted(links)],
                "named": sorted(named[ticket["id"]]),
            }
        )
    return out


def links_a_ticket(page: str, pattern: re.Pattern[str]) -> bool:
    """Whether a page's text links a ticket: only a page compiled from ticket text does."""
    return any(_keys(pattern, match.group(1)) for match in _LINK.finditer(page))
