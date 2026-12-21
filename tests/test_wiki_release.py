"""Task 478 — the wiki kit ships: the README names it and the top release entry announces it."""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PILOT = "Proven on synthetic fixtures; a real-repo pilot follows."
FLOOR = {"wiki", "wiki-init", "wiki-extract", "wiki-compile", "wiki-lint"}


def _skills() -> list[str]:
    root = REPO / "contrib" / "claude-code" / "plugin" / "skills"
    return sorted(p.name for p in root.glob("wiki*") if p.is_dir())


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    end = text.find("\n## ", start + len(heading))
    return text[start:] if end == -1 else text[start:end]


def _names_the_kit(body: str) -> None:
    assert "code-atlas-wiki" in body
    for skill in _skills():
        assert f"/{skill}" in body, f"/{skill} not named"
    assert PILOT in body


def test_the_shipped_skills_include_the_five_named_ones() -> None:
    assert FLOOR <= set(_skills())


def test_the_readme_has_a_domain_wiki_section() -> None:
    body = _section((REPO / "README.md").read_text(encoding="utf-8"), "## Domain wiki")
    _names_the_kit(body)
    assert "docs/wiki-standard/README.md" in body


def test_the_top_changelog_entry_announces_the_wiki_kit() -> None:
    text = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    # The top RELEASE: an *Unreleased* section may sit above it (381), and never counts as one.
    top = re.search(r"^## (?!Unreleased).*$", text, re.M)
    assert top is not None, "the wiki kit is not in a release yet"
    _names_the_kit(_section(text, top.group(0)))
