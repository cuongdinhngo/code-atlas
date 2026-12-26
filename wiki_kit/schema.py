"""The JSON Schema 2020-12 subset ``wiki.config.schema.json`` uses, checked with the stdlib (R8.2).

A partial reader must fail closed (R6.5): a keyword outside the subset raises ``SchemaError``
instead of being skipped, so a schema change the reader cannot honour never reads as valid.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from typing import Any

# Keywords that only annotate; they never change whether a value is valid.
ANNOTATIONS = frozenset({"$schema", "title", "description", "default", "$defs"})
ASSERTIONS = frozenset(
    {
        "type",
        "const",
        "enum",
        "minLength",
        "pattern",
        "minimum",
        "maximum",
        "items",
        "minItems",
        "uniqueItems",
        "properties",
        "required",
        "additionalProperties",
        "allOf",
        "if",
        "then",
    }
)
_TYPES: Mapping[str, type | tuple[type, ...]] = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "integer": int,
    "number": (int, float),
}


class SchemaError(ValueError):
    """The schema itself uses something this reader does not implement."""


def _subschemas(node: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    yield from node.get("properties", {}).values()
    yield from node.get("$defs", {}).values()
    yield from node.get("allOf", [])
    yield from (node[key] for key in ("if", "then", "items") if key in node)


def check_schema(node: Mapping[str, Any], at: str = "#") -> None:
    """Raise ``SchemaError`` on a keyword, type or ``additionalProperties`` form not handled."""
    unknown = set(node) - ANNOTATIONS - ASSERTIONS
    if unknown:
        raise SchemaError(f"{at}: unsupported keyword(s) {sorted(unknown)}")
    if "type" in node and node["type"] not in _TYPES:
        raise SchemaError(f"{at}: unsupported type {node['type']!r}")
    if node.get("additionalProperties", False) is not False:
        raise SchemaError(f"{at}: only additionalProperties: false is supported")
    for index, sub in enumerate(_subschemas(node)):
        check_schema(sub, f"{at}/{index}")


def _type_ok(value: object, expected: str) -> bool:
    if isinstance(value, bool) and expected in ("integer", "number"):
        return False
    return isinstance(value, _TYPES[expected])


def errors(value: object, node: Mapping[str, Any], at: str = "$") -> list[str]:
    """Every violation of ``node`` by ``value``, each prefixed by its JSON path."""
    expected = node.get("type")
    if expected is not None and not _type_ok(value, expected):
        return [f"{at}: expected {expected}"]
    out: list[str] = []
    if "const" in node and value != node["const"]:
        out.append(f"{at}: expected {node['const']!r}")
    if "enum" in node and value not in node["enum"]:
        out.append(f"{at}: {value!r} not in {node['enum']}")
    if isinstance(value, str):
        if len(value) < node.get("minLength", 0):
            out.append(f"{at}: shorter than {node['minLength']}")
        if "pattern" in node and not re.search(node["pattern"], value):
            out.append(f"{at}: does not match {node['pattern']}")
    if isinstance(value, int | float) and not isinstance(value, bool):
        if "minimum" in node and value < node["minimum"]:
            out.append(f"{at}: below {node['minimum']}")
        if "maximum" in node and value > node["maximum"]:
            out.append(f"{at}: above {node['maximum']}")
    if isinstance(value, list):
        if len(value) < node.get("minItems", 0):
            out.append(f"{at}: fewer than {node['minItems']} item(s)")
        if node.get("uniqueItems") and any(v in value[:i] for i, v in enumerate(value)):
            out.append(f"{at}: holds a duplicate")
        for index, item in enumerate(value):
            out += errors(item, node.get("items", {}), f"{at}[{index}]")
    if isinstance(value, dict):
        props = node.get("properties", {})
        out += [f"{at}: missing {key}" for key in node.get("required", []) if key not in value]
        if node.get("additionalProperties") is False:
            out += [f"{at}: unknown key {key}" for key in sorted(value) if key not in props]
        for key in sorted(value):
            if key in props:
                out += errors(value[key], props[key], f"{at}.{key}")
    for clause in node.get("allOf", []):
        if "if" not in clause:
            out += errors(value, clause, at)
        elif not errors(value, clause["if"], at):
            out += errors(value, clause.get("then", {}), at)
    return out
