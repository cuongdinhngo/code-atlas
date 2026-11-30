"""The kit's one reader of the code graph: ``code-atlas query --batch``, spawned (470).

The kit is a consumer of the read tools, so it asks the shell seam (382) and never opens the
index itself. One spawn per call: an argv list, no shell, a timeout, the repo named by
``CLAUDE_PROJECT_DIR``. The reply must be exactly one JSON object per request, or the call fails.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

BATCH_ARGV = [sys.executable, "-m", "code_atlas.query", "--batch", "-"]
GRAPH_TIMEOUT_S = 600

Request = tuple[str, dict[str, Any]]


class AnchorError(RuntimeError):
    """The anchor step could not read what it needs, or what it read is not what it expects."""


def ask(root: Path, requests: Sequence[Request]) -> list[dict[str, Any]]:
    """One answer per ``(tool, args)`` in order; any other outcome raises ``AnchorError``."""
    if not requests:
        return []
    text = "".join(json.dumps({"tool": tool, "args": args}) + "\n" for tool, args in requests)
    try:
        done = subprocess.run(
            BATCH_ARGV,
            input=text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=GRAPH_TIMEOUT_S,
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(root)},
            cwd=root,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise AnchorError(f"the graph gave no answer within {GRAPH_TIMEOUT_S}s") from error
    except OSError as error:
        raise AnchorError(f"the graph query could not start: {error}") from error
    if done.returncode != 0:
        last = (done.stderr.strip().splitlines() or ["no message"])[-1][:200]
        raise AnchorError(f"the graph query exited {done.returncode}: {last}")
    lines = [line for line in done.stdout.split("\n") if line.strip()]
    if len(lines) != len(requests):
        raise AnchorError(f"the graph answered {len(lines)} line(s) to {len(requests)} request(s)")
    answers = []
    for number, line in enumerate(lines, start=1):
        try:
            answer = json.loads(line)
        except json.JSONDecodeError as error:
            raise AnchorError(f"graph answer {number} is not JSON: {error}") from error
        if not isinstance(answer, dict):
            raise AnchorError(f"graph answer {number} is not a JSON object")
        answers.append(answer)
    return answers
