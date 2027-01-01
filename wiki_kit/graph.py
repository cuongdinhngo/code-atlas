"""The kit's one reader of the code graph: ``code-atlas query``, spawned (470, 472).

The kit is a consumer of the read tools, so it asks the shell seam (382) and never opens the
index itself. One spawn per call: an argv list, no shell, a timeout, the repo named by
``CLAUDE_PROJECT_DIR``. ``--batch`` answers one JSON object per request; ``--snapshot-symbols``
and ``--changed-since`` are the symbol fingerprints of 384. Any other outcome fails the call.
Without an index ``curated_code`` runs the query's own function here and spawns nothing (548).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Collection, Sequence
from pathlib import Path
from typing import Any

from code_atlas.config import Config, load_config
from code_atlas.curated import index_of

QUERY_ARGV = [sys.executable, "-m", "code_atlas.query"]
BATCH_ARGV = [*QUERY_ARGV, "--batch", "-"]
SNAPSHOT_ARGV = [*QUERY_ARGV, "--snapshot-symbols=-"]
GRAPH_TIMEOUT_S = 600
# `--changed-since` exits 3 when a symbol is not unchanged: an answer, not a failure (384).
NOT_HELD = 3

Request = tuple[str, dict[str, Any]]


class AnchorError(RuntimeError):
    """The anchor step could not read what it needs, or what it read is not what it expects."""


def _spawn(
    root: Path,
    argv: list[str],
    text: str = "",
    answers: Collection[int] = (0,),
    private: bool = False,
) -> str:
    """The query's stdout; an exit outside ``answers``, a timeout or no start raises.

    ``private`` input came out of a ticket, so the child's own message is not repeated (513).
    """
    try:
        done = subprocess.run(
            argv,
            input=text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=GRAPH_TIMEOUT_S,
            # Both ends speak UTF-8: a Windows child would write the ANSI code page (516).
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(root), "PYTHONIOENCODING": "utf-8"},
            cwd=root,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise AnchorError(f"the graph gave no answer within {GRAPH_TIMEOUT_S}s") from error
    except (OSError, ValueError) as error:  # ValueError: a NUL byte in an argument
        raise AnchorError(f"the graph query could not start: {error}") from error
    if done.returncode not in answers:
        last = (done.stderr.strip().splitlines() or ["no message"])[-1][:200]
        last = "its message may hold ticket text" if private else last
        raise AnchorError(f"the graph query exited {done.returncode}: {last}")
    return done.stdout


def _objects(stdout: str) -> list[dict[str, Any]]:
    """One JSON object per non-blank line of ``stdout``."""
    answers = []
    lines = [line for line in stdout.split("\n") if line.strip()]
    for number, line in enumerate(lines, start=1):
        try:
            answer = json.loads(line)
        except json.JSONDecodeError as error:
            raise AnchorError(f"graph answer {number} is not JSON: {error}") from error
        if not isinstance(answer, dict):
            raise AnchorError(f"graph answer {number} is not a JSON object")
        answers.append(answer)
    return answers


def ask(root: Path, requests: Sequence[Request], private: bool = False) -> list[dict[str, Any]]:
    """One answer per ``(tool, args)`` in order; any other outcome raises ``AnchorError``."""
    if not requests:
        return []
    text = "".join(json.dumps({"tool": tool, "args": args}) + "\n" for tool, args in requests)
    stdout = _spawn(root, BATCH_ARGV, text, private=private)
    lines = [line for line in stdout.split("\n") if line.strip()]
    if len(lines) != len(requests):
        raise AnchorError(f"the graph answered {len(lines)} line(s) to {len(requests)} request(s)")
    return _objects(stdout)


def snapshot_symbols(root: Path) -> tuple[str, dict[str, Any]]:
    """The index's 384 snapshot: its exact text, and that text read as one JSON object."""
    stdout = _spawn(root, SNAPSHOT_ARGV)
    found = _objects(stdout)
    if len(found) != 1:
        raise AnchorError(f"--snapshot-symbols answered {len(found)} object(s), not 1")
    return stdout, found[0]


def linked_files(root: Path, paths: Sequence[str]) -> dict[str, list[str]]:
    """Per path, the files one link away in the graph; none asked, none run."""
    if not paths:
        return {}
    argv = [*QUERY_ARGV, *(f"--linked-files={path}" for path in paths)]
    return {answer["path"]: answer["linked"] for answer in _objects(_spawn(root, argv))}


def table_uses(root: Path, names: Sequence[str]) -> dict[str, dict[str, Any]]:
    """Per name, what a table is written by or what an object uses; none asked, none run."""
    if not names:
        return {}
    argv = [*QUERY_ARGV, *(f"--table-uses={name}" for name in names)]
    return {answer["name"]: answer for answer in _objects(_spawn(root, argv))}


def _without_index(root: Path) -> Config | None:
    """The settings of a checkout with no index; None when there is one, or they do not read."""
    try:
        config = load_config(root, os.environ)
        if index_of(root, config.db_path):
            return None
        if config.tools is not None:
            from code_atlas.served_tools import allowed_tools  # loaded only here: every tool

            allowed_tools(config.tools)
    except Exception:  # noqa: BLE001 — the query meets the same error and names it
        return None
    return config


def curated_code(
    root: Path, asks: Sequence[dict[str, str]], base: str = ""
) -> list[dict[str, Any]]:
    """Where each anchor's code stands, and whether each table is known; none asked, none run.

    With ``base``, a commit, each anchor's answer also holds the one for it, under ``then``.
    Without an index nothing is started: the query's own code says so here (548).
    """
    if not asks:
        return []
    if (config := _without_index(root)) is not None:
        from code_atlas import curated_code as here  # loaded only here: it brings the indexer

        return here.places(config, asks, base)
    text = "".join(json.dumps(ask) + "\n" for ask in asks)
    argv = [*QUERY_ARGV, "--curated-code", *([f"--curated-base={base}"] if base else [])]
    answers = _objects(_spawn(root, argv, text))
    if len(answers) != len(asks):
        raise AnchorError(f"the graph answered {len(answers)} line(s) to {len(asks)} request(s)")
    return answers


def changed_since(
    root: Path, snapshot: Path, qnames: Sequence[str], paths: Sequence[str]
) -> list[dict[str, Any]]:
    """The 384 verdicts for ``qnames`` and ``paths`` against ``snapshot``; none asked, none run."""
    if not qnames and not paths:
        return []
    argv = [
        *QUERY_ARGV,
        f"--changed-since={snapshot}",
        *(f"--qname={qname}" for qname in qnames),
        *(f"--path={path}" for path in paths),
    ]
    return _objects(_spawn(root, argv, answers=(0, NOT_HELD)))
