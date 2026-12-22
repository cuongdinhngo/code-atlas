"""Per-symbol body fingerprint (384): the tokens a symbol spans, comments and layout dropped.

``extra.body_hash`` lets the core answer "did this body change since revision X" without diffing
files. Opaque: equal within this adapter, never compared across languages. A template's layout is
its whitespace and its ``{# #}`` comments, so neither moves the hash; its words and tags do.
"""

from __future__ import annotations

import bisect
import hashlib
from typing import Any

BODY_HASH = "body_hash"
HASH_CHARS = 16
# A File spans unrelated symbols; a fingerprint of one is no symbol's body.
_UNHASHED_KINDS = frozenset({"File", "Namespace"})


def stamp(nodes: list[dict[str, Any]], pieces: list[tuple[int, str]]) -> None:
    """Add ``extra.body_hash`` to every symbol node, over the pieces on its lines."""
    rows = [line for line, _ in pieces]
    spans: dict[str, tuple[int, int]] = {}
    for node in nodes:
        start, end = node.get("line_start"), node.get("line_end")
        if node.get("kind") in _UNHASHED_KINDS or not isinstance(start, int):
            continue
        end = end if isinstance(end, int) else start
        # A name defined twice is stored once, so its fingerprint covers every definition.
        low, high = spans.get(node["qualified_name"], (start, end))
        spans[node["qualified_name"]] = (min(low, start), max(high, end))
    for node in nodes:
        if node["qualified_name"] not in spans or node.get("kind") in _UNHASHED_KINDS:
            continue
        start, end = spans[node["qualified_name"]]
        low, high = bisect.bisect_left(rows, start), bisect.bisect_right(rows, end)
        span = [text for _, text in pieces[low:high]]
        digest = hashlib.sha256("\x00".join(span).encode("utf-8")).hexdigest()[:HASH_CHARS]
        node["extra"] = {**(node.get("extra") or {}), BODY_HASH: digest}
