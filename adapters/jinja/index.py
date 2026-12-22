#!/usr/bin/env python3
"""Jinja adapter entry — handshake then JSONL serve, same shape as the Python adapter."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Launch cwd is the repo root; make `src.parse` importable from this directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.parse import parse_file  # noqa: E402

# One-line literal — gen_skill.py reads this without a subprocess.
META = {
    "name": "jinja",
    "extensions": [".j2", ".jinja", ".jinja2"],
    "capabilities": {"params": True, "args": True, "modifiers": True, "inheritance": True},
    "contract_version": 21,
    # What a grep for a Jinja symbol looks like: a block or macro, a template name, a call.
    "symbol_shapes": [
        {"kind": "declaration", "pattern": r"\{%-?\s*(block|macro)\s+\w+"},
        {"kind": "reference", "pattern": r"\{%-?\s*(extends|include|import|from)\b"},
        {"kind": "call", "pattern": r"^\w+\\?\($"},
        # A symbol as a doc writes it whole: a template path and a member (438).
        {"kind": "qualified", "pattern": r"^[\w./-]+\.(?:j2|jinja2?)::\w+$"},
    ],
}


def emit(result: object) -> None:
    sys.stdout.write(json.dumps(result, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def serve() -> None:
    emit(META)
    for raw in sys.stdin:
        trimmed = raw.strip()
        if not trimmed:
            continue
        try:
            request = json.loads(trimmed)
        except json.JSONDecodeError:
            sys.stderr.write("code-atlas jinja adapter: skipped an unusable request line\n")
            continue
        path = request.get("path") if isinstance(request, dict) else None
        if not isinstance(path, str):
            sys.stderr.write("code-atlas jinja adapter: skipped an unusable request line\n")
            continue
        roots_raw = request.get("source_roots")
        roots: list[str] = []
        if isinstance(roots_raw, list):
            roots = [r for r in roots_raw if isinstance(r, str) and r.strip()]
        emit(
            parse_file(
                path,
                declarations_only=bool(request.get("declarations_only")),
                source_roots=roots or None,
            )
        )


def main(argv: list[str]) -> int:
    # The grammar floor is the Python adapter's, so one interpreter serves every adapter.
    if sys.version_info < (3, 12):  # noqa: UP036
        ver = sys.version_info
        sys.stderr.write(
            f"code-atlas jinja adapter requires Python >= 3.12 (running {ver[0]}.{ver[1]})\n"
        )
        return 2
    if len(argv) == 1 and argv[0] == "--server":
        serve()
        return 0
    if len(argv) == 2 and argv[0] == "--file":
        emit(parse_file(argv[1], declarations_only=False))
        return 0
    sys.stderr.write("usage: python index.py --file <path> | --server\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
