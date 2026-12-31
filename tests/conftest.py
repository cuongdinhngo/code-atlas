"""Suite-wide setup: a fixture's ``git add -A`` must not commit the index it built (420).

A tracked ``.code-atlas/`` is refused, as it would be in a user's repo without the ignore line.
Added through ``GIT_CONFIG_COUNT``, so the user's own global config still applies.
"""

import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

_HOME = tempfile.mkdtemp(prefix="code-atlas-tests-")
atexit.register(shutil.rmtree, _HOME, True)
_IGNORE = Path(_HOME) / "exclude"
_IGNORE.write_text(".code-atlas/\n", encoding="utf-8")
_INDEX = int(os.environ.get("GIT_CONFIG_COUNT", "0"))
os.environ["GIT_CONFIG_COUNT"] = str(_INDEX + 1)
os.environ[f"GIT_CONFIG_KEY_{_INDEX}"] = "core.excludesFile"
os.environ[f"GIT_CONFIG_VALUE_{_INDEX}"] = str(_IGNORE)
# The developer's own ~/.config/code-atlas/config.toml must not reach a test (452).
os.environ["XDG_CONFIG_HOME"] = str(Path(_HOME) / "xdg")


SHARD_ENV = "CA_TEST_SHARD"  # "i/n", 1-based: run only shard i of n (CI, 481)
WEIGHTS = Path(__file__).with_name("shard_weights.json")
DEFAULT_SECONDS = 0.05  # per test, for a file below scripts/shard_weights.py's floor


def shard_of(files: dict[str, int], weights: dict[str, float], n: int) -> dict[str, int]:
    """File → shard index, longest file first onto the lightest shard (LPT); deterministic.

    Whole files only: some files' tests share state in order, as `--dist loadfile` assumes."""
    cost = {f: weights.get(f, DEFAULT_SECONDS * count) for f, count in files.items()}
    loads = [0.0] * n
    out: dict[str, int] = {}
    for f in sorted(cost, key=lambda f: (-cost[f], f)):
        out[f] = min(range(n), key=lambda i: (loads[i], i))
        loads[out[f]] += cost[f]
    return out


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    spec = os.environ.get(SHARD_ENV)
    if not spec:
        return
    index, total = (int(part) for part in spec.split("/"))
    if not 1 <= index <= total:
        raise pytest.UsageError(f"{SHARD_ENV}={spec!r}: want i/n with 1 <= i <= n")
    root = Path(str(config.rootpath))
    files: dict[str, int] = {}
    for item in items:
        rel = item.path.relative_to(root).as_posix()
        files[rel] = files.get(rel, 0) + 1
    weights = json.loads(WEIGHTS.read_text(encoding="utf-8"))
    owner = shard_of(files, weights, total)
    mine = [owner[i.path.relative_to(root).as_posix()] == index - 1 for i in items]
    config.hook.pytest_deselected(items=[i for i, m in zip(items, mine, strict=True) if not m])
    items[:] = [i for i, m in zip(items, mine, strict=True) if m]


@pytest.fixture(autouse=True)
def _fake_adapter_switches(monkeypatch: pytest.MonkeyPatch) -> None:
    """The protocol fixture's `CA_FAKE_*` switches reach it; production passes no `CA_*` (430)."""
    from code_atlas import adapter

    prefixes = (*adapter.ADAPTER_ENV_PREFIXES, "CA_FAKE_")
    monkeypatch.setattr(adapter, "ADAPTER_ENV_PREFIXES", prefixes)


@pytest.fixture(autouse=True)
def _own_user_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Each test gets its own user config dir: `code-atlas-setup` writes there (453)."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path_factory.mktemp("xdg")))


@pytest.fixture(scope="session")
def warm_query() -> Iterator[list[str]]:
    """The command that asks a query server this worker keeps loaded (545)."""
    helper = str(Path(__file__).with_name("warm_query.py"))
    address = str(Path(_HOME) / "query")
    server = subprocess.Popen(  # it ends when this worker's end of its stdin closes
        [sys.executable, helper, "serve", address], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    )
    try:
        assert server.stdout is not None and server.stdout.readline() == b"ready\n"
        yield [sys.executable, "-I", "-S", helper, "ask", address]
    finally:
        server.kill()
        server.wait()  # not its output: a question still running would hold that open


@pytest.fixture(autouse=True)
def _kit_asks_the_warm_query(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The wiki kit's tests ask hundreds of questions; a cold start of each is 95% imports."""
    asks = request.path.name.startswith("test_wiki_") and hasattr(os, "fork")
    if not asks or request.node.get_closest_marker("cold_query"):
        return
    from wiki_kit import graph

    warm = request.getfixturevalue("warm_query")
    for name in ("QUERY_ARGV", "BATCH_ARGV", "SNAPSHOT_ARGV"):
        monkeypatch.setattr(graph, name, [*warm, *getattr(graph, name)[3:]])
