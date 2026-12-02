"""Write `tests/shard_weights.json`, each slow test file's seconds, from a JUnit report (481).

CI splits the suite into shards by file (`tests/conftest.py`); these weights balance them. Refresh
after a test file grows slow: `pytest -n auto --dist loadfile --junitxml=r.xml`, then this on it.
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "tests" / "shard_weights.json"
FLOOR_SECONDS = 2.0  # below this a file is weighed by its test count (conftest.DEFAULT_SECONDS)


def file_of(classname: str) -> str:
    """`tests.contract.test_x.TestY` → `tests/contract/test_x.py`."""
    parts = classname.split(".")
    while parts and not parts[-1].startswith("test_"):
        parts.pop()
    return "/".join(parts) + ".py"


def weights(report: Path) -> dict[str, int]:
    seconds: Counter[str] = Counter()
    for case in ET.parse(report).iter("testcase"):
        seconds[file_of(case.get("classname", ""))] += float(case.get("time") or 0)
    return {
        f: round(s)
        for f, s in sorted(seconds.items())
        if s >= FLOOR_SECONDS and (REPO / f).is_file()
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path, help="a pytest --junitxml report of the whole suite")
    args = parser.parse_args(argv)
    found = weights(args.report)
    if not found:
        print("no test file reached the floor; is this a whole-suite report?", file=sys.stderr)
        return 1
    OUT.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(found)} weighted file(s) -> {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
