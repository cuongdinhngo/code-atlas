"""The ``code-atlas`` command: ``query`` starts without the MCP server library (545)."""

import sys


def main() -> None:
    """``code-atlas query …`` from a shell, else what ``python -m code_atlas.main`` does."""
    if sys.argv[1:2] == ["query"]:
        from code_atlas import query

        raise SystemExit(query.main(sys.argv[2:]))
    from code_atlas import main as server

    server.main()
