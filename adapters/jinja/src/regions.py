"""The JavaScript a template holds, as byte spans another adapter can read (399).

A ``.js`` / ``.mjs`` template (``app.js.j2``) is JavaScript with holes: every data byte outside a
Jinja tag. In any other template, which ``<script>`` elements count is the HTML standard's rule:
the element's start tag decides the suffix, a script with ``src`` or a data MIME type is no code,
and ``<script`` inside a comment or a raw-text element is no element. A Jinja tag is a hole the
spans step over; in a start tag it reads as one space.
"""

from __future__ import annotations

import re

# The MIME Sniffing standard's JavaScript MIME type essences.
_JS_TYPES = frozenset(
    {
        "application/ecmascript",
        "application/javascript",
        "application/x-ecmascript",
        "application/x-javascript",
        "text/ecmascript",
        "text/javascript",
        "text/javascript1.0",
        "text/javascript1.1",
        "text/javascript1.2",
        "text/javascript1.3",
        "text/javascript1.4",
        "text/javascript1.5",
        "text/jscript",
        "text/livescript",
        "text/x-ecmascript",
        "text/x-javascript",
    }
)
# Elements whose content the HTML parser reads as text, so a `<script` inside is no tag.
_RAW_TEXT = (b"style", b"textarea", b"title")
_CLASSIC = ".js"
_MODULE = ".mjs"
_BOUNDARY = b">/ \t\n\r\x0b\x0c"  # what may follow a tag name; the empty end of data counts too
_BLANK = b" \t\n\r\x00\x0b\x0c"
_ATTRIBUTE = re.compile(rb"""([^\s=/>"']+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s>]+))?""")

Span = tuple[int, int]
Piece = tuple[int, bytes] | None  # (offset, data), or None for a Jinja hole


def _find_tag(lower: bytes, at: int, needle: bytes) -> int | None:
    """Where ``needle`` (``<name`` or ``</name``) begins as a whole tag name, or None."""
    while (found := lower.find(needle, at)) >= 0:
        stop = found + len(needle)
        if lower[stop : stop + 1] in _BOUNDARY:
            return found
        at = stop
    return None


def _start_of(lower: bytes, at: int) -> tuple[bytes, int] | None:
    """The first ``<!--``, ``<script`` or raw-text start tag at or after ``at``."""
    first: tuple[bytes, int] | None = None
    comment = lower.find(b"<!--", at)
    if comment >= 0:
        first = (b"comment", comment)
    for name in (b"script", *_RAW_TEXT):
        opened = _find_tag(lower, at, b"<" + name)
        if opened is not None and (first is None or opened < first[1]):
            first = (name, opened)
    return first


def _open_quote(tag: bytes) -> bytes | None:
    quote: bytes | None = None
    for i in range(len(tag)):
        char = tag[i : i + 1]
        if quote is not None:
            quote = None if char == quote else quote
        elif char in (b'"', b"'"):
            quote = char
    return quote


def _tag_end(text: bytes, at: int, sofar: bytes) -> int | None:
    """The ``>`` that closes a start tag, outside a quoted attribute value."""
    quote = _open_quote(sofar)
    for i in range(at, len(text)):
        char = text[i : i + 1]
        if quote is not None:
            quote = None if char == quote else quote
        elif char in (b'"', b"'"):
            quote = char
        elif char == b">":
            return i
    return None


def _suffix_of(attributes: bytes) -> str | None:
    """The suffix a start tag's script is read as, or None for a data block or external script."""
    attrs: dict[str, str] = {}
    for match in _ATTRIBUTE.finditer(attributes):
        name = match.group(1).lower().decode("latin-1")
        attrs.setdefault(name, (match.group(2) or b"").strip(b"\"'").decode("latin-1"))
    if "src" in attrs:
        return None
    if "type" in attrs:
        kind = attrs["type"].strip().lower()
    elif attrs.get("language"):
        kind = "text/" + attrs["language"].strip().lower()
    else:
        return _CLASSIC
    if kind == "module":
        return _MODULE
    return _CLASSIC if kind == "" or kind.split(";")[0].strip() in _JS_TYPES else None


def _blank(source: bytes, spans: list[Span]) -> bool:
    return not b"".join(source[start:end] for start, end in spans).strip(_BLANK)


def script_regions(source: bytes, pieces: list[Piece]) -> list[tuple[str, list[Span]]]:
    """One ``(suffix, spans)`` per suffix, in order of first appearance; blank ones are dropped."""
    if b"<script" not in source.lower():
        return []
    found: dict[str, list[Span]] = {}
    state = b"text"
    tag = b""
    suffix: str | None = None
    for piece in pieces:
        if piece is None:
            if state == b"tag":
                tag += b" "
            continue
        base, text = piece
        lower = text.lower()
        at = 0
        while at < len(text):
            if state == b"comment":
                end = text.find(b"-->", at)
                if end < 0:
                    break
                state, at = b"text", end + 3
            elif state.startswith(b"raw:"):
                closed = _find_tag(lower, at, b"</" + state[4:])
                if closed is None:
                    break
                state, at = b"text", closed + 2
            elif state == b"tag":
                close = _tag_end(text, at, tag)
                if close is None:
                    tag += text[at:]
                    break
                tag += text[at:close]
                suffix = _suffix_of(tag)
                state, at = b"script", close + 1
            elif state == b"script":
                closed = _find_tag(lower, at, b"</script")
                stop = len(text) if closed is None else closed
                if suffix is not None and stop > at:
                    found.setdefault(suffix, []).append((base + at, base + stop))
                if closed is None:
                    break
                state, at = b"text", closed + 8
            else:
                nxt = _start_of(lower, at)
                if nxt is None:
                    break
                kind, offset = nxt
                if kind == b"comment":
                    state, at = b"comment", offset + 4
                elif kind == b"script":
                    state, tag, at = b"tag", b"", offset + 7
                else:
                    state, at = b"raw:" + kind, offset + len(kind) + 1
    return [(name, spans) for name, spans in found.items() if not _blank(source, spans)]


def whole_regions(source: bytes, pieces: list[Piece], suffix: str) -> list[tuple[str, list[Span]]]:
    """Every data piece outside a Jinja tag, read as ``suffix`` (a ``.js.j2`` template)."""
    spans = [(piece[0], piece[0] + len(piece[1])) for piece in pieces if piece and piece[1]]
    return [] if not spans or _blank(source, spans) else [(suffix, spans)]
