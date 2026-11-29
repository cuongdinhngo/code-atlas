"""The domain wiki standard (466): every topic K1 names has its file, and the config schema holds.

The standard is what K2-K13 build to, so a topic missing from it, a config key the schema leaves
open, or a tier letter the docs and the schema disagree on would reach every later ticket.
The validator below walks only the JSON Schema subset the config schema uses; no dependency added.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
STANDARD = REPO / "docs" / "wiki-standard"
SCHEMA_PATH = STANDARD / "wiki.config.schema.json"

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


def _resolve(node: dict, root: dict) -> dict:
    ref = node.get("$ref")
    if ref is None:
        return node
    assert ref.startswith("#/$defs/"), f"only local $defs refs are used, found {ref}"
    return root["$defs"][ref.removeprefix("#/$defs/")]


_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "integer": int,
    "number": (int, float),
}


def _errors(value: object, node: dict, root: dict, at: str = "$") -> list[str]:
    """Every violation of `node` by `value` — the subset of 2020-12 the config schema uses."""
    node = _resolve(node, root)
    out: list[str] = []
    expected = node.get("type")
    if expected is not None:
        ok = isinstance(value, _TYPES[expected])
        if isinstance(value, bool) and expected in ("integer", "number"):
            ok = False
        if not ok:
            return [f"{at}: expected {expected}"]
    if "const" in node and value != node["const"]:
        out.append(f"{at}: expected {node['const']!r}")
    if "enum" in node and value not in node["enum"]:
        out.append(f"{at}: {value!r} not in {node['enum']}")
    if isinstance(value, str):
        if len(value) < node.get("minLength", 0):
            out.append(f"{at}: shorter than {node['minLength']}")
        if "pattern" in node and not re.search(node["pattern"], value):
            out.append(f"{at}: does not match {node['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in node and value < node["minimum"]:
            out.append(f"{at}: below {node['minimum']}")
        if "maximum" in node and value > node["maximum"]:
            out.append(f"{at}: above {node['maximum']}")
    if isinstance(value, list) and "items" in node:
        for i, item in enumerate(value):
            out += _errors(item, node["items"], root, f"{at}[{i}]")
    if isinstance(value, dict):
        props = node.get("properties", {})
        out += [f"{at}: missing {k}" for k in node.get("required", []) if k not in value]
        if node.get("additionalProperties") is False:
            out += [f"{at}: unknown key {k}" for k in value if k not in props]
        for key, sub in value.items():
            if key in props:
                out += _errors(sub, props[key], root, f"{at}.{key}")
    for clause in node.get("allOf", []):
        if not _errors(value, clause["if"], root, at):
            out += _errors(value, clause["then"], root, at)
    return out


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
    assert _errors(_example_config(), _schema(), _schema()) == []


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
    errors = _errors(config, _schema(), _schema())
    assert any(expect in e for e in errors), errors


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
