"""CI's test shards (481): every test runs in exactly one shard, and the weights name real files."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import SHARD_ENV, WEIGHTS, shard_of

REPO = Path(__file__).resolve().parent.parent
SHARDS = 4  # ci.yml's `shard: [1, 2, 3, 4]`


# Collects once and hands each shard's own copy of the items to conftest's real hook (545).
SPLIT = f"""
import json, os, sys
import pytest
from tests import conftest

class Probe:
    @pytest.hookimpl(trylast=True)
    def pytest_collection_modifyitems(self, config, items):
        parts = [[item.nodeid for item in items]]
        for index in range(1, {SHARDS} + 1):
            os.environ[{SHARD_ENV!r}] = f"{{index}}/{SHARDS}"
            mine = list(items)
            conftest.pytest_collection_modifyitems(config, mine)
            parts.append([item.nodeid for item in mine])
        with open(sys.argv[1], "w", encoding="utf-8") as out:
            json.dump(parts, out)

sys.exit(pytest.main(["--collect-only", "-qq", "-p", "no:cacheprovider"], plugins=[Probe()]))
"""


def collected(shard: str) -> set[str]:
    env = {**os.environ, SHARD_ENV: shard}
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    ).stdout
    return {line for line in out.splitlines() if "::" in line}


def test_the_shards_partition_the_suite(tmp_path: Path) -> None:
    env = {k: v for k, v in os.environ.items() if k != SHARD_ENV}
    run = subprocess.run(
        [sys.executable, "-c", SPLIT, str(tmp_path / "parts.json")],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    )
    assert run.returncode == 0, run.stdout[-2000:] + run.stderr
    whole, *parts = map(set, json.loads((tmp_path / "parts.json").read_text(encoding="utf-8")))
    assert len(parts) == SHARDS
    # The same split as a CI job's own run with the variable set, not only the hook called by hand.
    assert collected(f"2/{SHARDS}") == parts[1]
    assert len(whole) > 1000, "the collection read almost nothing"  # R6.5
    assert all(parts), "a shard is empty"
    assert sum(len(p) for p in parts) == len(whole), "a test ran in two shards"
    assert set().union(*parts) == whole, "a test ran in no shard"


def test_ci_runs_the_shard_count_this_test_partitions() -> None:
    ci = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    listed = "".join(f"\n          - {i}" for i in range(1, SHARDS + 1))
    assert f"        shard:{listed}\n" in ci
    assert f'{SHARD_ENV}: "${{{{ matrix.shard }}}}/{SHARDS}"' in ci


def test_every_weighted_file_exists() -> None:
    """A renamed slow file would fall back to its test count and unbalance the shards silently."""
    weights = json.loads(WEIGHTS.read_text(encoding="utf-8"))
    assert weights, "no weights; regenerate with scripts/shard_weights.py"
    missing = sorted(f for f in weights if not (REPO / f).is_file())
    assert not missing, f"shard_weights.json names gone files; regenerate: {missing}"


def test_the_split_is_longest_first_and_keeps_files_whole() -> None:
    files = {"a.py": 10, "b.py": 1, "c.py": 1, "d.py": 1}
    owner = shard_of(files, {"b.py": 9, "c.py": 5}, 2)
    assert owner == {"b.py": 0, "c.py": 1, "a.py": 1, "d.py": 1}


def test_a_bad_shard_spec_is_refused() -> None:
    env = {**os.environ, SHARD_ENV: "5/4"}
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "tests/test_test_shards.py"],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    )
    assert run.returncode == pytest.ExitCode.USAGE_ERROR, run.stdout + run.stderr
