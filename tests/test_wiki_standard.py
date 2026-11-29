"""The domain wiki standard (466): every topic K1 names has its file, and the config schema holds.

The standard is what K2-K13 build to, so a topic missing from it, a config key the schema leaves
open, or a tier letter the docs and the schema disagree on would reach every later ticket.
The schema is checked by the kit's own validator (`wiki_kit.schema`, 467); no dependency added.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from wiki_kit.schema import errors

REPO = Path(__file__).resolve().parent.parent
STANDARD = REPO / "docs" / "wiki-standard"
# The schema ships inside the kit, which reads it at run time (467); the standard links to it.
SCHEMA_PATH = REPO / "wiki_kit" / "wiki.config.schema.json"

# The topics 466's Scope names, each by the file that holds it (the ticket's own list is the bar).
TOPIC_FILES = {
    "layout": "README.md",
    "ticket/fragment/record schemas": "schemas.md",
    "tiers A-D": "tiers.md",
    "page rules": "pages.md",
    "answer format": "answers.md",
    "exclusion gate": "exclusion.md",
}
EXAMPLE_MARKER = "<!-- example: wiki.config.json -->"


def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _objects(node: object):
    """Every schema object node that declares properties, at any depth; an `if` test is not one."""
    if isinstance(node, dict):
        if "properties" in node:
            yield node
        for key, sub in node.items():
            if key != "if":
                yield from _objects(sub)
    elif isinstance(node, list):
        for sub in node:
            yield from _objects(sub)


def _example_config() -> dict:
    text = (STANDARD / "README.md").read_text(encoding="utf-8")
    assert EXAMPLE_MARKER in text, "README.md carries no example config to check"
    block = text.split(EXAMPLE_MARKER, 1)[1]
    match = re.search(r"```json\n(.*?)\n```", block, re.S)
    assert match, "the example marker is not followed by a ```json block"
    return json.loads(match.group(1))


@pytest.mark.parametrize("topic,name", sorted(TOPIC_FILES.items()))
def test_every_scope_topic_has_its_file(topic: str, name: str) -> None:
    path = STANDARD / name
    assert path.is_file(), f"466 Scope names '{topic}'; {path} does not exist"
    assert path.read_text(encoding="utf-8").startswith("# "), f"{name} has no title"


def test_schema_is_2020_12_and_closed_at_every_level() -> None:
    schema = _schema()
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    for node in _objects(schema):
        keys = sorted(node["properties"])
        assert node.get("additionalProperties") is False, f"open object: {keys}"
        assert set(node.get("required", [])) <= set(node["properties"]), node.get("required")


def test_the_documented_example_config_validates() -> None:
    assert errors(_example_config(), _schema()) == []


@pytest.mark.parametrize(
    "mutate,expect",
    [
        (lambda c: c.update(colour="red"), "unknown key colour"),
        (lambda c: c.pop("tracker"), "missing tracker"),
        (
            lambda c: c["tracker"].update(kind="jira") or c["tracker"].pop("base_url", None),
            "missing base_url",
        ),
        (lambda c: c.setdefault("trust", {}).update(a_resolved_share=1.5), "above 1"),
        (lambda c: c.setdefault("pages", {}).update(min_tier="D"), "not in"),
    ],
)
def test_a_bad_config_is_refused(mutate, expect: str) -> None:
    config = _example_config()
    mutate(config)
    problems = errors(config, _schema())
    assert any(expect in e for e in problems), problems


def test_tiers_doc_and_schema_name_the_same_tiers() -> None:
    tiers = _schema()["$defs"]["tier"]["enum"]
    text = (STANDARD / "tiers.md").read_text(encoding="utf-8")
    assert re.findall(r"^## Tier ([A-Z])\b", text, re.M) == tiers
    page_tiers = _schema()["properties"]["pages"]["properties"]["min_tier"]["enum"]
    assert set(page_tiers) < set(tiers) and tiers[-1] not in page_tiers


def test_every_relative_link_in_the_standard_resolves() -> None:
    docs = sorted(STANDARD.glob("*.md"))
    assert docs, f"no standard under {STANDARD}"
    for doc in docs:
        # A link inside inline code is an example, not a link.
        prose = re.sub(r"`[^`\n]*`", "", doc.read_text(encoding="utf-8"))
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", prose):
            if "://" in target:
                continue
            assert (doc.parent / target).exists(), f"{doc.name} links to missing {target}"
