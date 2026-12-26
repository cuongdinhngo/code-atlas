"""The five wiki plugin skills (477, wiki kit K10; 515 their scope and redaction steps).

A skill is prose a model follows, so CI cannot run it. These tests pin what can be pinned: the five
files are tracked, every command they name exists in the CLI, ``/wiki-init``'s command block is
exactly ``config`` -> ``harvest`` -> ``anchor`` -> ``fit``, and that block, with the skill's config
template filled in, runs on a synthetic repo. Every name here is invented (R2.4, epic 465 D7).
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
from pathlib import Path

import pytest

from tests.python_adapter_cli import CLI
from tests.test_wiki_anchor import _ticket
from tests.test_wiki_stale import Repo
from tests.wiki_trackers import recorded_gh
from wiki_kit import cli, github, harvest
from wiki_kit.config import CONFIG_NAME, load_config

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "contrib" / "claude-code" / "plugin" / "skills"
FILES = sorted(SKILLS.glob("wiki*/SKILL.md"))
D5_NAMES = {"wiki", "wiki-init", "wiki-extract", "wiki-compile", "wiki-lint"}
COMMAND = re.compile(r"code-atlas-wiki\s+(?:--repo\s+\S+\s+)?([a-z][a-z-]*)")
FENCE = r"```{lang}\n(.*?)```"
INIT = SKILLS / "wiki-init" / "SKILL.md"


def _commands() -> set[str]:
    parser = cli.build_parser()
    action = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    return set(action.choices)


def _blocks(path: Path, lang: str) -> list[str]:
    text = path.read_text(encoding="utf-8")
    return re.findall(FENCE.format(lang=lang), text, flags=re.DOTALL)


def _block_commands(block: str) -> list[list[str]]:
    """Each line of a command block as argv, with the leading ``code-atlas-wiki`` dropped."""
    out = []
    for line in block.splitlines():
        if line.strip():
            argv = shlex.split(line)
            assert argv[0] == "code-atlas-wiki", line
            out.append(argv[1:])
    return out


def _subcommand(argv: list[str]) -> str:
    rest = argv[2:] if argv[:1] == ["--repo"] else argv
    return rest[0]


def test_every_wiki_skill_is_tracked_and_swept() -> None:
    """The five D5 names exist and are in the git index, so the R2.4 sweep reads them."""
    assert {p.parent.name for p in FILES} == D5_NAMES
    done = subprocess.run(
        ["git", "ls-files", "--", "contrib/claude-code/plugin/skills"],
        cwd=REPO,
        check=True,
        capture_output=True,
        text=True,
    )
    tracked = set(done.stdout.split())
    assert {f"contrib/claude-code/plugin/skills/{n}/SKILL.md" for n in D5_NAMES} <= tracked


def test_every_command_a_skill_names_exists() -> None:
    """Derived from the parser, never listed: a renamed command turns a skill red (R6.7)."""
    known = _commands()
    assert {"config", "harvest", "fit", "lint", "check-answer"} <= known  # positive control
    assert len(FILES) == len(D5_NAMES)
    for path in FILES:
        named = set(COMMAND.findall(path.read_text(encoding="utf-8")))
        assert named, f"{path.parent.name} names no code-atlas-wiki command"
        assert named <= known, (path.parent.name, sorted(named - known))


def test_wiki_init_runs_exactly_config_harvest_anchor_fit() -> None:
    blocks = _blocks(INIT, "sh")
    assert len(blocks) == 1
    assert [_subcommand(c) for c in _block_commands(blocks[0])] == [
        "config",
        "harvest",
        "anchor",
        "fit",
    ]


@CLI.availability
def test_wiki_init_writes_a_config_and_fit_prints_its_quote(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The filled template loads; the skill's four commands then run and ``fit`` quotes."""
    templates = _blocks(INIT, "json")
    assert len(templates) == 1
    placeholders = set(re.findall(r"<([a-z_.]+)>", templates[0]))
    assert placeholders == {"tracker.kind", "tracker.project", "tracker.key_pattern"}
    answers = {
        "tracker.kind": "github",
        "tracker.project": "example-org/example-repo",
        "tracker.key_pattern": "#([0-9]+)",
    }
    filled = re.sub(r"<([a-z_.]+)>", lambda m: json.dumps(answers[m.group(1)])[1:-1], templates[0])
    repo = Repo(tmp_path / "repo", monkeypatch)
    repo.commit("X = 1\n")
    (repo.root / CONFIG_NAME).write_text(filled, encoding="utf-8")  # what the skill writes
    config = load_config(repo.root)
    assert config.tracker_kind == "github" and config.min_tier == "C"
    hidden = repo.root / config.exclude_file  # what the skill writes from the person's answer
    hidden.write_text("999\n", encoding="utf-8")
    monkeypatch.setitem(
        harvest.FETCHERS, "github", lambda c: github.fetch_tickets(c, recorded_gh())
    )
    commands = _block_commands(_blocks(INIT, "sh")[0])
    for argv in commands:
        capsys.readouterr()
        assert cli.main(["--repo", str(repo.root), *argv]) == cli.OK, argv
    quote = capsys.readouterr().out
    assert re.search(r"^quote: \d+ ticket\(s\) at tier C or above x \d+ tokens", quote, re.M)


@CLI.availability
def test_wiki_init_section_8_puts_the_tickets_on_the_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The skill's own rules block and toml line, under ``code-only``: both readers list it."""
    text = INIT.read_text(encoding="utf-8")
    [rules] = [b for b in _blocks(INIT, "text") if '"records"' in b]
    [line] = re.findall(r"`(indirection_rules = \[[^`]+\])`", text)
    [redaction] = re.findall(r'`"redaction": (\{"mode": "code-only"\})`', text)
    repo = Repo(tmp_path / "repo", monkeypatch)
    toml = repo.root / ".code-atlas.toml"
    toml.write_text(f"{line}\n{toml.read_text(encoding='utf-8')}", encoding="utf-8")
    (repo.root / json.loads(line.partition(" = ")[2])[0]).write_text(rules, encoding="utf-8")
    repo.commit("X = 1\n")
    raw = json.loads((repo.root / CONFIG_NAME).read_text(encoding="utf-8"))
    raw |= {"schema_version": 2, "redaction": json.loads(redaction)}
    (repo.root / CONFIG_NAME).write_text(json.dumps(raw), encoding="utf-8")
    ticket = _ticket("5", "Slow for Zebulon", "Zebulon saw src/orders.py fail")
    monkeypatch.setitem(harvest.FETCHERS, "github", lambda config: [ticket])
    for command in ("harvest", "anchor", "records"):
        assert cli.main(["--repo", str(repo.root), command]) == cli.OK, command
    repo.commit("X = 2\n")
    for command, shown in (("retrieve", ticket["url"]), ("before-change", "5, tier C")):
        capsys.readouterr()
        assert cli.main(["--repo", str(repo.root), command, "src/orders.py"]) == cli.OK, command
        out = capsys.readouterr().out
        assert shown in out and "Zebulon" not in out, command
