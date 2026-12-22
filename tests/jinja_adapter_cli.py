"""Jinja binding for the shared adapter spawn (``tests/adapter_cli.py``).

Mirrors ``sql_adapter_cli.py``: zero runtime deps, so the availability gate is only that a Python
interpreter can launch ``adapters/jinja/index.py``.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from tests.adapter_cli import AdapterCli

ROOT = Path(__file__).resolve().parent.parent
ADAPTER = ROOT / "adapters" / "jinja"
ENTRY = ADAPTER / "index.py"
FIXTURES = ROOT / "tests" / "fixtures" / "jinja"

needs_jinja = pytest.mark.skipif(
    not ENTRY.is_file(),
    reason=f"needs the Jinja adapter entry at {ENTRY}",
)

CLI = AdapterCli(
    name="jinja",
    adapter_dir=ADAPTER,
    entry_argv=(sys.executable, str(ENTRY)),
    fixtures_dir=FIXTURES,
    availability=needs_jinja,
    root=ROOT,
)


def parse_file(repo_relative: str | Path) -> dict[str, Any]:
    """Run ``adapters/jinja/index.py --file <repo-relative>`` from the repo root."""
    return CLI.parse_file(repo_relative)
