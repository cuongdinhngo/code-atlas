"""The warm query the wiki tests ask answers as the cold one does (545)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from code_atlas import query
from tests.test_claim_signing import SOURCE, SUBJECT, indexed_repo

pytestmark = pytest.mark.skipif(not hasattr(os, "fork"), reason="the warm query forks")
COLD = [sys.executable, "-m", "code_atlas.query"]
ASKED = {"query": "save"}


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    made = tmp_path / "repo"
    monkeypatch.setenv("CA_DB_PATH", str(indexed_repo(made, edges=[])))
    return made


@pytest.mark.parametrize(
    ("args", "text", "code"),
    [
        (["search_symbol", "--args", json.dumps(ASKED)], "", query.OK),
        (["--batch", "-"], json.dumps({"tool": "search_symbol", "args": ASKED}), query.OK),
        ([f"--linked-files={SOURCE}"], "", query.OK),
        (["no_such_tool"], "", query.USAGE),
        (["--no-such-flag"], "", query.USAGE),
        (["--help"], "", query.OK),
    ],
    ids=["tool", "batch", "no server", "unknown tool", "unknown flag", "help"],
)
def test_a_warm_answer_is_the_cold_one(
    root: Path, warm_query: list[str], args: list[str], text: str, code: int
) -> None:
    cold, warm = (
        subprocess.run([*argv, *args], input=text, cwd=root, capture_output=True, text=True)
        for argv in (COLD, warm_query)
    )
    assert (warm.returncode, warm.stdout, warm.stderr) == (code, cold.stdout, cold.stderr)
    assert cold.returncode == code and cold.stdout + cold.stderr


def test_a_question_reads_its_own_environment_and_folder(
    root: Path, tmp_path: Path, warm_query: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = [*warm_query, "search_symbol", "--args", json.dumps(ASKED)]
    found = subprocess.run(asked, cwd=root, capture_output=True, text=True)
    assert json.loads(found.stdout)["results"][0]["qname"] == SUBJECT
    monkeypatch.delenv("CA_DB_PATH")
    other = subprocess.run(asked, cwd=tmp_path, capture_output=True, text=True)
    assert other.returncode == query.FAILED
