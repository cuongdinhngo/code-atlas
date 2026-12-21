"""Task 505 — a checked task line is history, a name the code holds as a string is runtime.

One repo, two commits: a method removed, and a module that holds `"step.end"` only as a string.
A `- [x]` line and a `- [ ]` line name the same gone symbol; only the open one counts.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any, get_args

import pytest

from code_atlas import doc_refs
from code_atlas.config import Config
from code_atlas.store import GraphStore
from code_atlas.tools import verify_refs
from tests.test_verify_refs import build, git, write

GONE_REF = "lib.a.Repo.vanished"
FIRST = {
    "lib/a.py": "class Repo:\n    def save(self):\n        return 1\n\n    def vanished(self):\n"
    "        return 0\n",
    "step.py": "class step:\n    def begin(self):\n"
    '        return {"event": "step.end", "long": "the step.ender", "name": "vanished"}\n',
    "CLAUDE.md": f"- [x] dropped `{GONE_REF}`\n- [ ] drop `{GONE_REF}`\n"
    "- Emits `step.end` and `step.ender.x`\n",
    "docs/tail.md": "- Calls `Repo.vanished()`\n",
}
DOCS = "".join(f"- [ ] open `{GONE_REF}` {n}\n" for n in range(3))


@pytest.fixture(scope="module")
def repo(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Config]:
    root = tmp_path_factory.mktemp("history-runtime")
    write(root, FIRST)
    (root / ".gitignore").write_text(".code-atlas/\n", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "first")
    write(root, {"lib/a.py": "class Repo:\n    def save(self):\n        return 1\n"})
    write(root, {"docs/paging.md": DOCS})
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "second")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path_factory.mktemp("home")))
        yield build(root)


def scan(repo: Config) -> doc_refs.Scan:
    with GraphStore(repo.db_path) as store:
        return doc_refs.scan(repo, store)


def rows(found: doc_refs.Scan, ref: str, file: str = "CLAUDE.md") -> list[dict[str, Any]]:
    return sorted(
        (r for r in found.rows if r["ref"] == ref and r["file"] == file), key=lambda r: r["line"]
    )


def test_a_checked_line_is_history_and_only_the_open_line_counts(repo: Config) -> None:
    found = scan(repo)
    done, open_ = rows(found, GONE_REF)
    assert (done["line"], done["class"], done["actionable"]) == (1, "history", False), done
    assert (open_["line"], open_["class"], open_["actionable"]) == (2, "instruction", True), open_
    assert (done["state"], open_["state"]) == ("gone", "gone")
    summary = doc_refs.summarize(found)
    assert summary["actionable"]["instruction"]["gone"] == 1  # type: ignore[index]
    assert "history" not in summary["actionable"] and "history" not in summary["unchecked"]  # type: ignore[operator]


def test_a_dotted_name_held_as_a_string_is_runtime(repo: Config) -> None:
    found = scan(repo)
    (got,) = rows(found, "step.end")
    assert (got["state"], got["strength"], got["actionable"]) == ("runtime", "weak", False), got
    assert (got["matched_by"], got["files_holding_it"]) == ("string_literal", 1)
    # Only a whole quoted name counts: `step.ender.x` is no literal anywhere.
    (longer,) = rows(found, "step.ender.x")
    assert longer["state"] != "runtime", longer
    # The tail alone in quotes (`"vanished"`) is not the name: the method is still gone.
    (tail,) = rows(found, "Repo.vanished", "docs/tail.md")
    assert (tail["state"], tail["reason"]) == ("gone", "missing_on_live_container"), tail


def test_the_same_input_gives_the_same_export(repo: Config) -> None:
    first = [json.dumps(r, sort_keys=True) for r in doc_refs.export_rows(scan(repo))]
    second = [json.dumps(r, sort_keys=True) for r in doc_refs.export_rows(scan(repo))]
    assert first == second and first


def test_runtime_is_named_by_every_surface() -> None:
    assert "runtime" in get_args(verify_refs.State)
    assert set(get_args(verify_refs.State)) == set(doc_refs.ALL_STATES)
    assert "runtime" in doc_refs.STATES
    root = Path(__file__).resolve().parent.parent
    for name in ("docs/TOOLS.md", "README.md", "scripts/gen_skill.py", "contrib/agent-brief.md"):
        assert "runtime" in (root / name).read_text(encoding="utf-8"), name


def test_offset_pages_past_the_first_page(repo: Config) -> None:
    found = scan(repo)
    everything = doc_refs.summarize(found, states=["gone"], limit=100)
    total = everything["total_count"]
    assert isinstance(total, int) and total >= 4
    page1 = doc_refs.summarize(found, states=["gone"], limit=2)
    page2 = doc_refs.summarize(found, states=["gone"], limit=2, offset=2)
    assert page1["truncated"] is True and page2["total_count"] == total
    assert page1["rows"] + page2["rows"] == everything["rows"][:4]  # type: ignore[operator, index]
    last = doc_refs.summarize(found, states=["gone"], limit=2, offset=total - 1)
    assert (last["returned"], last["truncated"]) == (1, False)
    assert doc_refs.summarize(found, states=["gone"], limit=2, offset=total)["rows"] == []


def test_a_negative_offset_is_refused(repo: Config) -> None:
    with GraphStore(repo.db_path) as store, pytest.raises(ValueError, match="offset"):
        doc_refs.verify_refs(repo, store, offset=-1)
    with pytest.raises(ValueError, match="offset must be >= 0"):
        verify_refs.create(repo)(offset=-1)
    with pytest.raises(ValueError, match="offset must be >= 0"):
        verify_refs.create(repo)(offset=-1, undocumented=["x"])
    with pytest.raises(ValueError, match="offset must be >= 0"):
        doc_refs.summarize(scan(repo), offset=-1)
