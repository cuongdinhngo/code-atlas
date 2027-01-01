"""The ``code-atlas`` command: ``query`` and ``--version`` start without the MCP library (545)."""

import sys


def main() -> None:
    """``code-atlas query …`` from a shell, else what ``python -m code_atlas.main`` does."""
    if sys.argv[1:2] == ["query"]:
        from code_atlas import query

        raise SystemExit(query.main(sys.argv[2:]))
    if sys.argv[1:] == ["--version"]:
        from code_atlas.build_info import package_version

        print(f"code-atlas {package_version()}")
        raise SystemExit(0)
    from code_atlas import main as server

    server.main()
