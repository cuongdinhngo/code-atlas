#!/usr/bin/env python3
"""Cost of the structural-Protocol match on a built index (503, W1-b).

Read-only: opens an existing ``graph.db`` and runs ``find_implementations``' structural read once
per marked Interface, printing counts beside seconds. ``--all-interfaces`` matches unmarked ones
too — the what-if for a language whose interfaces are all structural (TypeScript, 507). No build.

    python scripts/structural_match_cost.py <repo>/.code-atlas/graph.db [--all-interfaces]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from code_atlas.store import GraphStore  # noqa: E402

_ALL = 10**9  # every row: a census, not a page


def measure(db_path: Path, *, all_interfaces: bool = False) -> dict[str, float | int]:
    """Interfaces matched, Class count, the compare bound, matches and the match's seconds."""
    with GraphStore(db_path) as store:
        classes = len(store.nodes_by_kind("Class", limit=_ALL))
        interfaces = sorted(
            {str(row["qualified_name"]) for row in store.nodes_by_kind("Interface", limit=_ALL)}
        )
        matched = 0
        matches = 0
        started = time.perf_counter()
        for qname in interfaces:
            if not all_interfaces and not store.is_structural(qname):
                continue
            matched += 1
            matches += len(store.structural_implementers(qname, require_flag=not all_interfaces))
        seconds = time.perf_counter() - started
    return {
        "interfaces": matched,
        "classes": classes,
        "compare_bound": matched * classes,
        "matches": matches,
        "match_s": round(seconds, 4),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("db", type=Path, help="an existing .code-atlas/graph.db")
    parser.add_argument(
        "--all-interfaces", action="store_true", help="match unmarked interfaces too"
    )
    args = parser.parse_args(argv)
    if not args.db.is_file():
        print(f"no index at {args.db}", file=sys.stderr)
        return 2
    row = measure(args.db, all_interfaces=args.all_interfaces)
    print(" ".join(f"{key}={value}" for key, value in row.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
