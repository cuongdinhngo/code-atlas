"""The wiki kit under a console that is not UTF-8, as every Windows pipe is (516).

``PYTHONIOENCODING=cp1252`` gives any host the Windows default. Every name is invented (R2.4).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from tests.python_adapter_cli import CLI
from tests.test_wiki_anchor import _ticket
from tests.test_wiki_stale import Repo
from wiki_kit import cli, harvest

TITLE = "Commande annul\u00e9e \u2192 \u7530\u4e2d"
REPO = Path(__file__).resolve().parent.parent


@CLI.availability
def test_the_kit_reads_the_graph_and_prints_in_utf8(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    monkeypatch.setenv("PYTHONPATH", str(REPO))
    repo = Repo(tmp_path / "repo", monkeypatch)
    repo.commit("X = 1\n")
    rows = [_ticket("5", TITLE, "`src/orders.py` and `\u7530\u4e2d`")]
    monkeypatch.setitem(harvest.FETCHERS, "github", lambda config: rows)
    for command in ("harvest", "anchor", "records", "fit"):
        assert cli.main(["--repo", str(repo.root), command]) == cli.OK, command
    argv = [sys.executable, "-c", "from wiki_kit.cli import run; run()", "--repo", str(repo.root)]
    for command in ("retrieve", "render"):
        done = subprocess.run([*argv, command, "5"], capture_output=True, check=False)
        assert done.returncode == cli.OK, done.stderr
        assert TITLE in done.stdout.decode("utf-8"), command
