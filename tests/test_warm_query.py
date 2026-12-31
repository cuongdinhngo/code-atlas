"""The warm query the wiki tests ask answers as the cold one does (545)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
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
        (["--snapshot-symbols=-"], "", query.OK),
        (["--changed-since", "snapshot.json"], "", query.OK),
        (["--curated-code"], json.dumps({"qname": SUBJECT}) + "\n", query.OK),
        (["--table-uses", "users"], "", query.OK),
        (["no_such_tool"], "", query.USAGE),
        (["--no-such-flag"], "", query.USAGE),
        (["--help"], "", query.OK),
    ],
    ids="tool batch links snapshot changed curated table no-tool no-flag help".split(),
)
def test_a_warm_answer_is_the_cold_one(
    root: Path, warm_query: list[str], args: list[str], text: str, code: int
) -> None:
    if args[0] == "--changed-since":
        assert query.main(["--snapshot-symbols", str(root / args[1])]) == query.OK
    cold, warm = (
        subprocess.run([*argv, *args], input=text, cwd=root, capture_output=True, text=True)
        for argv in (COLD, warm_query)
    )
    assert (warm.returncode, warm.stdout, warm.stderr) == (code, cold.stdout, cold.stderr)
    assert cold.returncode == code and cold.stdout + cold.stderr


def test_a_question_reads_its_own_environment_and_folder(
    root: Path, tmp_path: Path, warm_query: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.setenv("CA_DB_PATH", os.path.relpath(os.environ["CA_DB_PATH"], root))
    asked = [*warm_query, "search_symbol", "--args", json.dumps(ASKED)]
    found = subprocess.run(asked, cwd=root, capture_output=True, text=True)
    assert json.loads(found.stdout)["results"][0]["qname"] == SUBJECT
    monkeypatch.delenv("CA_DB_PATH")
    other = subprocess.run(asked, cwd=tmp_path, capture_output=True, text=True)
    assert other.returncode == query.FAILED
    assert other.stderr.startswith("code-atlas query:")


def test_a_question_ends_with_its_caller(warm_query: list[str], tmp_path: Path) -> None:
    """As a cold start does when the kit's time limit kills it."""
    held = tmp_path / "held"
    os.mkfifo(held)
    reader = os.open(held, os.O_RDONLY | os.O_NONBLOCK)
    with held.open("wb") as err:
        asking = subprocess.Popen(
            [*warm_query, "--batch", "-"], stdin=subprocess.PIPE, stdout=err, stderr=err
        )
    os.set_blocking(reader, False)
    with pytest.raises(BlockingIOError):  # the question waits for its stdin, its streams open
        time.sleep(1)
        os.read(reader, 1)
    asking.kill()
    asking.wait()
    until = time.monotonic() + 10
    while time.monotonic() < until:
        try:
            assert os.read(reader, 1) == b""  # nobody holds the other end now
            break
        except BlockingIOError:
            time.sleep(0.05)
    else:
        pytest.fail("the question outlived its caller")
    os.close(reader)


def test_the_server_ends_with_its_worker(tmp_path: Path, warm_query: list[str]) -> None:
    argv = [sys.executable, warm_query[3], "serve", str(tmp_path / "q")]
    with subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as server:
        assert server.stdout is not None and server.stdout.readline() == b"ready\n"
        assert server.stdin is not None
        server.stdin.close()
        try:
            assert server.wait(timeout=10) == 0
        finally:
            server.kill()
