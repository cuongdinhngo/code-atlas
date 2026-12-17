#!/usr/bin/env python3
"""Measure what a two-revision ``review_change`` would cost on one indexed checkout (task 488).

Prints one JSON report: the ``code-atlas-symbols/1`` export, the extra RESOLVED-caller pass a
``/2`` snapshot adds, ``compare`` over a 10-file path set, the incremental build for each diff
size (via ``profile_incremental.profile``: touch, time, restore, re-hash), and ``graph.db``'s
size raw and gzip, as built and after those runs. Reads the index through ``GraphStore``
only (R1.4); the tree ends as it began.

Example::

  python scripts/measure_review_change.py --root /abs/path/to/checkout --diffs 10,50,100

The report holds counts and timings only — no path — so an anchor's output can be pasted (R2.4).
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import platform
import sys
import time
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parent.parent
for _path in (_REPO, _REPO / "scripts"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from profile_incremental import bind_index, profile  # noqa: E402

from code_atlas import contract, symbol_changes  # noqa: E402
from code_atlas.store import LAST_COMMIT_KEY, GraphStore  # noqa: E402

REPORT_FORMAT = "code-atlas-review-measure/1"
COMPARE_FILES = 10
CALLER_BATCH = 500
# One page holds every RESOLVED caller of a batch; the store refuses a limit below 1 only.
CALLER_PAGE = 10**9


def _seconds(started: float) -> float:
    return round(time.perf_counter() - started, 4)


def _sizes(text: str) -> dict[str, int]:
    raw = text.encode("utf-8")
    return {"raw_bytes": len(raw), "gzip_bytes": len(gzip.compress(raw, compresslevel=6))}


def _resolved_callers(store: GraphStore, qnames: list[str]) -> dict[str, list[list[object]]]:
    """Each symbol's RESOLVED inbound call sites, as ``[source_qname, file, line]``, sorted."""
    callers: dict[str, list[list[object]]] = {}
    for start in range(0, len(qnames), CALLER_BATCH):
        rows = store.edges_by_targets(
            qnames[start : start + CALLER_BATCH],
            kinds=contract.CALLER_KINDS,
            limit=CALLER_PAGE,
            confidence_tier="RESOLVED",
        )
        for row in rows:
            site = [row["source_qname"], row["file_path"], row["line"]]
            callers.setdefault(str(row["target_qname"]), []).append(site)
    return {qname: sorted(sites, key=str) for qname, sites in sorted(callers.items())}


def measure_snapshot(store: GraphStore) -> tuple[dict[str, Any], list[symbol_changes.Symbol]]:
    started = time.perf_counter()
    data = symbol_changes.snapshot(
        store.iter_nodes(), rev=store.get_meta(LAST_COMMIT_KEY), ref=None
    )
    v1_text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    v1_seconds = _seconds(started)

    qnames = sorted({entry["qname"] for entry in data["symbols"]})
    started = time.perf_counter()
    callers = _resolved_callers(store, qnames)
    for entry in data["symbols"]:
        entry["callers"] = callers.get(entry["qname"], [])
    v2_text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    callers_seconds = _seconds(started)

    _, base = symbol_changes.read_snapshot(json.loads(v1_text))
    report = {
        "symbols": len(data["symbols"]),
        "v1": {"seconds": v1_seconds, **_sizes(v1_text)},
        "v2_callers_pass": {
            "seconds": callers_seconds,
            "symbols_with_resolved_callers": len(callers),
            "resolved_call_sites": sum(len(sites) for sites in callers.values()),
        },
        "v2": {"seconds": round(v1_seconds + callers_seconds, 4), **_sizes(v2_text)},
    }
    return report, base


def measure_compare(store: GraphStore, base: list[symbol_changes.Symbol]) -> dict[str, Any]:
    by_size: dict[str, int] = {}
    for symbol in base:
        by_size[symbol.file] = by_size.get(symbol.file, 0) + 1
    # The ten files holding the most symbols: the costliest 10-file diff this index can name.
    paths = sorted(by_size, key=lambda path: (-by_size[path], path))[:COMPARE_FILES]
    started = time.perf_counter()
    verdicts = symbol_changes.compare(store, base, paths=paths)
    return {
        "files": len(paths),
        "symbols_judged": len(verdicts),
        "seconds": _seconds(started),
    }


def measure_db(db_path: Path) -> dict[str, Any]:
    raw = db_path.read_bytes()
    started = time.perf_counter()
    packed = len(gzip.compress(raw, compresslevel=6))
    return {"raw_bytes": len(raw), "gzip_bytes": packed, "gzip_seconds": _seconds(started)}


def measure_incremental(root: Path, db_path: Path, diffs: list[int]) -> list[dict[str, Any]]:
    rows = []
    for size in diffs:
        report = profile(root, db_path=db_path, pull_files=size)
        pull = next(s for s in report["scenarios"] if s["scenario"] == "pull_shaped")
        rows.append(
            {
                "diff_files": pull["changed_files"],
                "wall_seconds": pull["wall_seconds"],
                "phases": pull["phases"],
            }
        )
    return rows


def measure(root: Path, *, db_path: Path | None, diffs: list[int]) -> dict[str, Any]:
    config = bind_index(root, db_path)
    with GraphStore(config.db_path) as store:
        head = store.get_meta(LAST_COMMIT_KEY)
        counts = store.counts()
        snapshot_report, base = measure_snapshot(store)
        compare_report = measure_compare(store, base)
    built = measure_db(config.db_path)
    incremental = measure_incremental(root, config.db_path, diffs)
    return {
        "format": REPORT_FORMAT,
        "stamp": {
            "index_commit": head,
            "contract_version": contract.CONTRACT_VERSION,
            "snapshot_format": symbol_changes.SNAPSHOT_FORMAT,
            "host": f"{platform.system()} {platform.release()} · {os.cpu_count()} CPU",
            "python": platform.python_version(),
        },
        "index": {
            "files": counts.get("files"),
            "nodes": counts.get("nodes"),
            "edges": counts.get("edges"),
        },
        "snapshot": snapshot_report,
        "compare": compare_report,
        "incremental": incremental,
        # A cache holds the DB as built; the incremental runs above leave free pages behind.
        "graph_db": {"as_built": built, "after_incremental": measure_db(config.db_path)},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, required=True, help="An already-indexed checkout.")
    parser.add_argument("--db", type=Path, default=None, help="graph.db path, if not the default.")
    parser.add_argument("--diffs", default="10,50,100", help="Diff sizes to time (comma list).")
    args = parser.parse_args(argv)
    root = args.root.expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"--root is not a directory: {root}")
    diffs = [int(part) for part in args.diffs.split(",") if part.strip()]
    if not diffs or min(diffs) < 1:
        raise SystemExit("--diffs must name sizes >= 1")
    report = measure(root, db_path=args.db, diffs=diffs)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
