#!/usr/bin/env python3
"""Emit the offered `contrib/` artifacts from the surface the server actually serves (task 200).

The recognition map, the tool roster and every adapter suffix are READ from where they already
live and never re-typed beside them (R6.7) — a hand-kept copy is exactly how 036's PHP-only hook
filter rotted. `--write` regenerates; the guards in `tests/` compare the committed bytes to this.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from code_atlas.adapter import ADAPTERS_DIR, shipped_adapters  # noqa: E402
from code_atlas.contract import CONTRACT_VERSION  # noqa: E402
from code_atlas.main import TOOL_NAMES  # noqa: E402
from code_atlas.tools import prompts  # noqa: E402
from release_check import EXPECT_FLAG, FETCH_FLAG  # noqa: E402

SKILL_PATH = REPO / "contrib" / "skill" / "SKILL.md"
CLAUDE_CODE_SNIPPET_PATH = REPO / "contrib" / "claude-code" / "settings.snippet.json"
AGENT_BRIEF_PATH = REPO / "contrib" / "agent-brief.md"
# The name 240 found drifted: the file carries every Claude Code hook, not only the poke.
POKE_SNIPPET_PATH = CLAUDE_CODE_SNIPPET_PATH
# 344: the same hooks, the server and the skill as one Claude Code plugin, plus its marketplace.
PLUGIN_DIR = REPO / "contrib" / "claude-code" / "plugin"
PLUGIN_MANIFEST_PATH = PLUGIN_DIR / ".claude-plugin" / "plugin.json"
PLUGIN_HOOKS_PATH = PLUGIN_DIR / "hooks" / "hooks.json"
# 453: the snippet's hooks as package data, so `code-atlas-setup` can write them from an install.
PACKAGED_HOOKS_PATH = REPO / "code_atlas_hooks" / "table.py"
PLUGIN_SKILL_PATH = PLUGIN_DIR / "skills" / "code-atlas" / "SKILL.md"
MARKETPLACE_PATH = REPO / ".claude-plugin" / "marketplace.json"
REPOSITORY_URL = "https://github.com/cuongdinhngo/code-atlas"
RELEASE_CHECK = "code-atlas-release-check"
# A user-scope plugin fires in every project: the shell test spares a repo with no index the
# Python spawn. It wakes on the database, which the hook then checks git does not track (427).
PLUGIN_GATE = '[ -f "${CLAUDE_PROJECT_DIR:-.}/.code-atlas/graph.db" ] || exit 0; '
# 550: the ask hooks wake on the wiki's settings instead; the script then wants local state.
# A session may start in a folder of the repo; a record means that another branch of it asks.
# Git Bash on Windows halves a doubled backslash in an argument: this one stands in quotes.
_WANTS_ASK = "grep -q '\"ask\"' \"$d/wiki/domains.json\" 2>/dev/null"
ASK_GATE = (
    'd="${CLAUDE_PROJECT_DIR:-.}"; until [ -e "$d/.git" ]; '
    "do p=${d%[/'\\']*}; [ \"$p\" = \"$d\" ] && "
    'd="${CLAUDE_PROJECT_DIR:-.}" && break; d=$p; done; '
    f"{_WANTS_ASK} || [ -f \"$d/.code-atlas/asks.db\" ] || exit 0; "
)
ASK_GUARD = "code-atlas-ask-guard"
# A command with a variable opens every `if` filter: this spares it the Python start.
_ASK_SHELL = (
    'in=$(cat); c=${in#*\\"command\\"}; case "${c%%\\"description\\"*}" in '
    "*git*commit*|*gh*pr*create*) ;; *) exit 0;; esac; "
    "printf '%s' \"$in\" | "
)

# An adapter announces its suffixes in its entry file; the handshake sends this same literal.
# Reading it statically is what lets a guard check coverage without starting a subprocess.
_EXT_DECL = re.compile(r"""extensions['"]?\s*(?::|=>)\s*[\[(]([^\])]*)[\])]""")
_EXT_ITEM = re.compile(r"""['"](\.[A-Za-z0-9_]+)['"]""")


class _PromptRecorder:
    """Stands in for the FastMCP server so `prompts.register` can be read, not imported.

    `which_tool` is a closure inside `register`, and `register` only ever calls
    `server.prompt(name=…)(fn)` — so one method is the whole surface it needs.
    """

    def __init__(self) -> None:
        self.prompts: dict[str, Callable[..., str]] = {}

    def prompt(self, name: str) -> Callable[[Callable[..., str]], Callable[..., str]]:
        def keep(fn: Callable[..., str]) -> Callable[..., str]:
            self.prompts[name] = fn
            return fn

        return keep


def recognition_map() -> list[str]:
    """The `which_tool` map, as its `- question -> tool.` lines, in the order the prompt emits."""
    recorder = _PromptRecorder()
    prompts.register(recorder)  # type: ignore[arg-type]
    body = recorder.prompts[prompts.WHICH_TOOL]()
    return [line for line in body.splitlines() if line.startswith("- ")]


def declared_extensions(adapters_dir: Path | None = None) -> dict[str, tuple[str, ...]]:
    """Each shipped adapter's declared suffixes, read from its own entry file.

    An adapter whose declaration does not parse maps to `()` — so it reads as uncovered and turns
    the coverage guard red, rather than passing quietly.
    """
    root = ADAPTERS_DIR if adapters_dir is None else adapters_dir
    found: dict[str, tuple[str, ...]] = {}
    for name in shipped_adapters(root):
        found[name] = ()
        for path in sorted(p for p in (root / name).iterdir() if p.is_file()):
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            match = _EXT_DECL.search(text)
            if match:
                found[name] = tuple(_EXT_ITEM.findall(match.group(1)))
                break
    return found


# 464: a stale `CA_TOOLS` list hides every tool added since; the agent says so, not grep silently.
HIDDEN_TOOL_LINE = (
    "A tool named here that is not in your tool list is hidden by `CA_TOOLS`: say so in the "
    "answer instead of silently falling back to grep."
)


def render_skill() -> str:
    """`SKILL.md` — the map plus the roster, and nothing that could disagree with the server."""
    lines = [
        "---",
        "name: code-atlas",
        "description: >-",
        "  Route a question about an unfamiliar codebase to the right code-atlas MCP tool —",
        "  search, read, callers, references, impact, architecture, onboarding. Use when the",
        "  code-atlas server is connected and you are deciding which of its tools answers the",
        "  question in front of you.",
        "---",
        "",
        "# code-atlas — which tool answers which question",
        "",
        f"Generated by `scripts/gen_skill.py` from the {len(TOOL_NAMES)} tools the server",
        "registers and from the `which_tool` recognition map. Do not edit by hand: a drift guard",
        "compares this file to its source, so a hand edit is a red test, not a quiet",
        "disagreement.",
        "",
        "## Recognition map",
        "",
    ]
    lines.extend(recognition_map())
    lines.extend(
        [
            "",
            "Call `get_index_status` first whenever you are unsure the index is current.",
            HIDDEN_TOOL_LINE,
            "",
            "## The served surface",
            "",
        ]
    )
    lines.extend(f"{n}. `{name}`" for n, name in enumerate(TOOL_NAMES, start=1))
    lines.extend(
        [
            "",
            "## From a worktree",
            "",
            *WORKTREE_ROUTE,
            "",
            "## From a shell",
            "",
            *SHELL_ROUTE,
            "",
            "## Acting on a `verify_refs` row",
            "",
            *VERIFY_REFS_ROWS,
            "",
            "## What this skill is not",
            "",
            "It carries the map, never a second set of tool descriptions — the descriptions the",
            "client shows you are the ones that route, and a copy here could disagree with them.",
            "It holds no live state either: index freshness, symbol counts and open work are what",
            "the tools are for, and a number frozen into this file would be a wrong answer rather",
            "than a stale one.",
            "",
        ]
    )
    return "\n".join(lines)


def _per_suffix(tools: tuple[str, ...], hook: dict[str, Any]) -> list[dict[str, Any]]:
    """One hook entry per (tool, shipped suffix), each gated by a single-rule `if` filter.

    Claude Code 2.1.284 never matches an `if` that joins rules with `|` — measured in 344 — so
    each rule gets its own entry. Suffixes come from each adapter's own declaration (R6.7).
    """
    suffixes = [suffix for _, group in sorted(declared_extensions().items()) for suffix in group]
    return [
        {"matcher": tool, "hooks": [{**hook, "if": f"{tool}(*{s})"}]}
        for s in suffixes
        for tool in tools
    ]


def render_claude_code_snippet() -> str:
    """Every Claude Code hook code-atlas offers: the edit poke (036), the signal (099) and the
    session-boundary state line (322) — `SessionStart` covers the post-compaction delivery.

    099 shipped the signal wired for Codex only; 240 is the guard-less drift that let that stand.
    `Read` belongs at PostToolUse (the line rides the result); `Write` at PreToolUse, because the
    create-vs-edit test is whether the path exists yet — see `docs/TOOLS.md`.

    Gated like the plugin's but never speaking: a project's committed settings reach teammates
    who have no index and no console scripts, and they must hear nothing (381).
    """
    hooks = _claude_code_hooks(lambda line, _speak: plugin_command(line))
    return json.dumps({"hooks": hooks}, indent=2) + "\n"


def render_packaged_hooks() -> str:
    """The snippet's hook table as a module `code-atlas-setup` imports (453)."""
    table = json.dumps(_claude_code_hooks(lambda line, _speak: plugin_command(line)), indent=1)
    return (
        '"""Generated by scripts/gen_skill.py from the snippet\'s table (453) — do not edit."""\n'
        "# ruff: noqa: E501\n\n"
        "import json\n\n"
        f"HOOKS = json.loads(\n    r\"\"\"{table}\"\"\"\n)\n"
        f"GATE = {PLUGIN_GATE!r}\n"
        f"ASK_GATE = {ASK_GATE!r}\n"
    )


def plugin_command(command: str, speak: bool = False) -> str:
    """``command`` behind the index gate, then a probe for its script: absent, exit 0 (344, 376).

    Only the SessionStart state hook ``speak``s, so the install line is said once a session.
    """
    missing = f"{{ echo '{MISSING_SCRIPTS_LINE}'; exit 0; }}" if speak else "exit 0"
    probe = f"command -v {command.split()[0]} >/dev/null 2>&1 || {missing}"
    return f"{PLUGIN_GATE}{probe}; exec {command}"


def ungate(command: str) -> str:
    """The console-script command line a plugin hook runs — ``plugin_command``'s inverse."""
    return re.split(r"(?:; |\| )exec ", command)[-1]


def ask_command(*, shell: bool = False, speak: bool = False) -> str:
    """The ask guard behind its gate (550). ``speak`` names a missing script where there is a state
    folder; ``shell`` looks for a commit or a pull request in the payload first."""
    missing = "exit 0"
    if speak:
        state = f'{_WANTS_ASK} && [ -d "$d/.code-atlas" ]'
        missing = f"{{ {state} && echo '{NO_ASK_GUARD_LINE}'; exit 0; }}"
    probe = f"command -v {ASK_GUARD} >/dev/null 2>&1 || {missing}; "
    return f"{ASK_GATE}{probe}{_ASK_SHELL if shell else ''}exec {ASK_GUARD}"


def _ask_hooks(speak: bool) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Before an edit, a commit and a pull request; and the line at session start (550)."""

    def entry(command: str, **more: str) -> dict[str, Any]:
        return {"type": "command", "command": command, "timeout": 10, **more}

    before = [{"matcher": "Edit|Write|NotebookEdit", "hooks": [entry(ask_command())]}] + [
        {"matcher": tool, "hooks": [entry(ask_command(shell=True), **{"if": f"{tool}({form})"})]}
        for tool in ("Bash", "PowerShell")
        for form in ("git commit *", "git * commit *", "gh pr create *")
    ]
    return before, {"hooks": [entry(ask_command(speak=speak))]}


def _claude_code_hooks(command: Callable[[str, bool], str]) -> dict[str, Any]:
    """The one hook table: the snippet names each console script, the plugin gates it (344)."""
    poke = {
        "type": "command",
        "command": command("code-atlas-poke", False),
        "async": True,
        "timeout": 60,
    }
    signal = {"type": "command", "command": command("code-atlas-signal", False), "timeout": 10}
    guard = {"type": "command", "command": command("code-atlas-guard", False), "timeout": 10}
    # 348/374: the release and contract this table came from, so the hook can order every half.
    expect = (
        f"code-atlas-state --expect-contract {CONTRACT_VERSION}"
        f" --expect-version {_package()['version']}"
    )
    state = {"type": "command", "command": command(expect, False), "timeout": 10}
    start = {**state, "command": command(expect, True)}
    # 454: the grep-time guard (345's nudge, or a refusal) — before the search answers.
    searches = [{"matcher": "Grep", "hooks": [guard]}] + [
        {"matcher": "Bash", "hooks": [{**guard, "if": f"Bash({cmd} *)"}]}
        for cmd in ("grep", "rg", "git grep")
    ]
    asks, asks_start = _ask_hooks(speak=command is plugin_command)
    return {
        "PostToolUse": _per_suffix(("Edit", "Write"), poke) + _per_suffix(("Read",), signal),
        "PreToolUse": _per_suffix(("Write",), signal) + searches + asks,
        "SessionStart": [{"hooks": [start]}, asks_start],
        "PreCompact": [{"hooks": [state]}],
    }


def render_plugin_hooks() -> str:
    """The snippet's hooks, each gated on the index, plus
    the release check (405): a background tag fetch, and a cache read that speaks when one is newer.
    """
    hooks = _claude_code_hooks(plugin_command)
    check = plugin_command(f"{RELEASE_CHECK} {EXPECT_FLAG} {_package()['version']}")
    fetch = plugin_command(f"{RELEASE_CHECK} {FETCH_FLAG} {REPOSITORY_URL}")
    hooks["SessionStart"].append({"hooks": [{"type": "command", "command": check, "timeout": 10}]})
    hooks["SessionStart"].append(
        {"hooks": [{"type": "command", "command": fetch, "async": True, "timeout": 60}]}
    )
    return json.dumps({"hooks": hooks}, indent=2) + "\n"


def _package() -> dict[str, Any]:
    project: dict[str, Any] = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    return dict(project["project"])


# 427: every install line names this release's tag, derived here and never typed elsewhere.
RELEASE_TAG = "v" + _package()["version"]
# 376: a plugin can be installed before its console scripts; README step 1 is the fix.
INSTALL_SCRIPTS = f"uv tool install --force git+{REPOSITORY_URL}.git@{RELEASE_TAG}"
MISSING_SCRIPTS_LINE = (
    "code-atlas: the plugin hooks need the code-atlas console scripts on PATH - run: "
    + INSTALL_SCRIPTS
)

NO_ASK_GUARD_LINE = (
    "code-atlas: this repo wants the curated wiki asked before a change, but code-atlas-ask-guard "
    "is not on PATH - run: " + INSTALL_SCRIPTS
)


def render_plugin_manifest() -> str:
    """Name, version and description from the package (R6.7); the server by script name (427: and
    the release it must be)."""
    package = _package()
    manifest = {
        "name": package["name"],
        "version": package["version"],
        "description": package["description"],
        "author": {"name": "cuongdinhngo"},
        "homepage": REPOSITORY_URL,
        "repository": REPOSITORY_URL,
        "license": package["license"]["text"],
        # Inline, not a plugin `.mcp.json`: this repo's .gitignore drops every `.mcp.json` (344).
        "mcpServers": {
            "code-atlas": {
                "command": "code-atlas",
                "args": [EXPECT_FLAG, package["version"]],
            }
        },
    }
    return json.dumps(manifest, indent=2) + "\n"


def render_marketplace() -> str:
    """This repo as a one-plugin marketplace: `/plugin marketplace add cuongdinhngo/code-atlas`."""
    package = _package()
    plugin = {
        "name": package["name"],
        "source": "./" + PLUGIN_DIR.relative_to(REPO).as_posix(),
        "description": package["description"],
        "version": package["version"],
    }
    market = {
        "name": package["name"],
        "owner": {"name": "cuongdinhngo"},
        "metadata": {"description": "code-atlas as a Claude Code plugin: server, hooks and skill."},
        "plugins": [plugin],
    }
    return json.dumps(market, indent=2) + "\n"


GENERATED: dict[Path, Callable[[], str]] = {
    SKILL_PATH: render_skill,
    CLAUDE_CODE_SNIPPET_PATH: render_claude_code_snippet,
    PLUGIN_MANIFEST_PATH: render_plugin_manifest,
    PLUGIN_HOOKS_PATH: render_plugin_hooks,
    PLUGIN_SKILL_PATH: render_skill,
    MARKETPLACE_PATH: render_marketplace,
    PACKAGED_HOOKS_PATH: render_packaged_hooks,
}

# Occasions that earn their keep in the field (266 + 300) — tools must appear in which_tool.
# Titles are the occasions; tool names select lines from recognition_map() (R6.7).
OCCASIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Before renaming a symbol", ("find_references", "find_callers", "impact")),
    ("After editing indexed code", ("get_index_status", "find_callers", "impact")),
    ("First session on this repo", ("get_index_status", "architecture_overview", "guided_tour")),
    (
        "A name that exists in two languages",
        ("search_symbol", "get_index_status"),
    ),
    ("Writing the PR claim", ("find_callers", "impact", "get_index_status")),
    (
        "Explaining how a request moves through the system",
        ("get_index_status", "trace_capability", "architecture_overview"),
    ),
    ("A bug report or test doc names a URL", ("search_symbol", "trace_capability", "impact")),
    ("Editing CLAUDE.md, a skill, memory or a doc that names code", ("verify_refs",)),
)

BRIEF_BEGIN = "<!-- code-atlas:agent-brief -->"
BRIEF_END = "<!-- /code-atlas:agent-brief -->"
BRIEF_HEADING = "## code-atlas — when to ask the graph"
# Claude Code's project-memory list is CLAUDE.md / CLAUDE.local.md only (270) — never write those.
AGENTS_IMPORT_LINE = "@AGENTS.md"
CLAUDE_MEMORY_FILES = ("CLAUDE.md", "CLAUDE.local.md")
CLAUDE_IMPORT_OFFER = (
    "Claude Code loads CLAUDE.md / CLAUDE.local.md only — add this one line to CLAUDE.md "
    f"(or CLAUDE.local.md): {AGENTS_IMPORT_LINE}"
)


def recognition_lines_by_tool() -> dict[str, str]:
    """First ``which_tool`` line naming each tool — the one parse of that map (R6.7)."""
    lines_by_tool: dict[str, str] = {}
    for line in recognition_map():
        # "- question -> tool." or "- question -> tool (note)."
        if "->" not in line:
            continue
        rhs = line.split("->", 1)[1].strip()
        lines_by_tool.setdefault(rhs.split()[0].rstrip("."), line)
    return lines_by_tool


# The shell route (382-384) is no MCP tool, so no tool description carries it; brief and skill
# both splice this one copy (R1.8).
SHELL_ROUTE: tuple[str, ...] = (
    "- **Many answers, no agent turn each:** `code-atlas query <tool> --args '<json>'` prints the"
    " payload the MCP tool returns; `--batch <file.jsonl>` answers one"
    " `{\"tool\": …, \"args\": {…}}` per line over one opened index."
    " Use it for a script, a CI check or a lint; `code-atlas --help` lists every shell command,"
    " `code-atlas query --help` the exit codes.",
    "- **A pasted signed claim (`code-atlas/2 … call=…`) is a check, not prose:**"
    " `--verify-claim '<line>'` / `--verify-claims <file>` re-run it at the current index and"
    " answer `holds`, `changed` or `unverifiable`.",
    "- **\"Has this method changed since revision X?\"** `--snapshot-symbols <out>` at X, then"
    " `--changed-since <snapshot> --qname Q --path P` answers per symbol (`unchanged`,"
    " `body_changed`, `signature_changed`, `moved`, `removed`, …) — finer than a file diff."
    " With no subject it lists every changed file's symbols; `--with-callers` on the snapshot"
    " adds each changed or removed symbol's RESOLVED callers at that revision.",
    "- **\"Is what `CLAUDE.md` and the docs say still true?\"** `--verify-refs [globs]` states each"
    " path and symbol they name `ok`, `moved` (with its successor), `gone`, `never_existed`,"
    " `ambiguous`, `unknown` or `runtime` (held as a string); by default only the actionable"
    " ones (moved or gone, strong);"
    " `--class instruction`, `--state moved`, `--strength weak`, `--format md`, `--limit N`,"
    " and `--fail-on actionable` to fail a pre-commit hook. `--format patch | git apply` corrects"
    " each one-successor move in place; `--format jsonl` exports every row (`--history-budget S`)"
    " and `--refs-diff OLD NEW` counts what two exports fixed; `--fail-on planned_but_exists`"
    " fails on a planned marker whose target now exists.",
    "- **\"Which shared helpers does no doc name?\"** `--undocumented <path globs>`"
    " `--docs <doc globs>` lists the top-level exports there that no doc names (`!glob` leaves"
    " files out; an allowlist file in `refs_undocumented_allow`); `--fail-on any` makes it a CI"
    " gate. The `verify_refs` tool's `undocumented` answers the same.",
    "- **\"Which files sit beside these?\"** `--linked-files <path>`, repeatable, prints one line"
    " per path: every file one resolved link away, either way.",
    "- **\"What does this trigger or procedure touch, and who writes this table?\"**"
    " `--table-uses <qname>`, repeatable: an object's tables, or each writer of a table once, with"
    " the file that runs.",
    "- **\"Where does a curated line's code stand now?\"** `--curated-code`: one"
    " `{\"at\": ANCHOR}` per line on stdin; `code-atlas-wiki rules-check` asks it for you;"
    " `--curated-base <commit>` adds how it stood then."
    " A `curated` field in an answer holds rules people wrote on that code: read them first;"
    " for an id under `changed`, `gone`, `not_found` or `not_compared`, check the code first.",
    "- **\"Do agents call code-atlas here?\"** `--adoption` prints the local adoption meter: use"
    " per tool and session, and the share of sessions that called `impact` or `find_callers`.",
)

# How to act on a verify_refs row (456-461): no tool description has room for it, and an agent
# that reads `unknown` as absent edits a true doc. Brief and skill splice this one copy (R1.8).
VERIFY_REFS_ROWS: tuple[str, ...] = (
    "- **Fix only what is `actionable`** — `moved` or `gone`, `strong`. A `moved` row with one"
    " `successor` is `patch_ready`: take `format: patch`'s `edits`, never retype the name."
    " Pass `doc_class: [\"instruction\"]` first — CLAUDE.md and skills steer every session.",
    "- **`unknown`, `ambiguous` and `never_existed` are `unchecked`, never `ok` and never proof"
    " of absence.** The `reason` says why the graph could not decide — `untyped_container`,"
    " `several_container_types`, `not_declared_on_container`, or `container_is_callable` (the"
    " dotted word names an event or key, not a member). Read the code before you edit the doc.",
    "- **`weak` rows are prose, not references** — e.g. a lowercase word matched only by a"
    " member's name (`matched_by: member_name`). They are never actionable; leave them.",
    "- `ok` with `via_declared_type`, `inherited` or `table_column` resolved through a field's"
    " type, an ancestor or a schema column. A name ending in a file suffix (`atoms.json`) is"
    " checked as a path, not as a member.",
    "- **Memory links** resolve in the memory folder first: `missing_from_memory` is a broken"
    " link in a memory file — edit that file; it is outside git, so no patch reaches it.",
    "- **A doc naming code not written yet:** put a `refs_planned_markers` string (set in"
    " `.code-atlas.toml`, e.g. `⏳`) on that line instead of deleting the name — it reads"
    " `planned`, not `gone`. Once the code lands it reads `planned_but_exists` and is counted in"
    " `markers_to_drop`: remove the marker.",
    "- **`undocumented` rows:** `documented_by_file` counts exports a doc covers only by naming"
    " their file; `coverage.visibility_not_emitted` means that language's privates were read as"
    " public. Leave test files out with a `!`-prefixed glob and list deliberate internals in"
    " the `refs_undocumented_allow` file — do not write docs for them.",
)

# A subagent's worktree shares its parent's server and roots (408); only the call can name it.
WORKTREE_ROUTE: tuple[str, ...] = (
    "- **Working in a git worktree of the indexed repo?** Pass `caller_root` = your"
    " `git rev-parse --show-toplevel` to `read_symbol`, `file_outline`, `search_symbol`,"
    " `find_callers` and `find_references`: they then answer from your worktree's files"
    " (`overlay: worktree`), not the main checkout's. `impact` takes it too, for the"
    " `curated` lines only. Other tools answer about the built index.",
)

# Usage rules, not a second copy of the recognition map (R6.7): the map says WHICH tool, these say
# how to spend the calls. Each line is charged to every session in the consuming repo — 300's H4
# (one index call, then 29 greps) and the field retros are what earn them a place.
USAGE_RULES: tuple[str, ...] = (
    "### How to spend the calls",
    "",
    "- **Ask the index first, then follow through.** Structural questions take more than one"
    " call: `search_symbol` → `read_symbol`, `find_callers` → `impact`. One lookup followed by"
    " a grep sweep is the failure mode this brief exists to stop.",
    "- **Call `get_index_status` when you are unsure the index is current** — and read"
    " `staleness`. On a `behind` index `find_callers` / `find_references` answer labelled"
    " `index_behind` with `last_commit`, and `search_symbol` flags drifted rows `source_stale`;"
    " `behind_because` lists the changed paths. A subject whose changed file cannot be re-read"
    " still refuses `index_stale` (`read_symbol` too); a caller's hint names the"
    " `serve_behind: true` call to copy.",
    "- **Prefer one call over a sweep of ten.** `search_symbol` takes a list of `queries`.",
    *WORKTREE_ROUTE,
    "",
    "### Read what the answer says about itself",
    "",
    "- `total_count` is the population, `truncated` describes the page alone — page 1 of"
    " `find_callers` is tier-ordered (RESOLVED first), not a ranking of importance.",
    "- `production_count` / `test_count` split inbound answers by the caller's role."
    " *Three callers* and *three callers, all in one test* are different answers;"
    " `exclude_tests=true` filters before paging on `find_callers` (any depth — test nodes"
    " are pruned from the walk) and on `search_symbol` / `impact`, so page 1 is production.",
    "- *Which screens, jobs or scripts end up here?* `find_callers` with `end_points=true` walks up"
    " and returns only the ends, each with its path; `end_points` in the config names them.",
    "- `confidence_tier` is per edge: `RESOLVED` is a linked definition, `HEURISTIC` and"
    " `DYNAMIC` are candidates. Never quote a candidate as a fact.",
    "- **`unconfigured_adapters`, `unindexed_languages` and `unindexed_same_basename` mean the"
    " index never looked** — not that nothing is there. They are omitted when empty, so seeing"
    " one is the signal, and `detail_level: \"minimal\"` hides all three.",
    "",
    "### What it cannot answer — use grep instead",
    "",
    "The index holds what the adapters parsed, so a question whose answer is an **absence**"
    " cannot be settled here: *is there a call site that forgets the check*, *does anything still"
    " use the old constant*, *which of these has no test*. Ask the positive form"
    " (`find_callers`, `find_references`), then subtract — and keep grep for literal text in"
    " strings, comments and config.",
    "",
    "### Two traps that cost real time",
    "",
    "- **A name defined in more than one tree** (`src/` beside a `legacy/` copy) makes `impact`"
    " and `read_symbol` answer `reason: subject_ambiguous` with no rows — and the payload"
    " carries `ambiguous_definitions`. Re-ask `read_symbol` with `path_prefix` naming one"
    " site from that list (327); do not read the empty result as no impact.",
    "- **Mirrored trees inflate a result set.** A hit carries `mirror_counterpart` when an"
    " indexed twin exists; read it before concluding a symbol has many call sites.",
    "",
    "### Filters, writers, and what the index will not name (313)",
    "",
    "- **Narrow a large `search_symbol` page with `kind:` or `namespace`.** A common token"
    " across File/Class/Method rows is not a reason to eyeball hundreds of hits — pass"
    " `kind` (a contract node kind) or `namespace` and re-ask.",
    "- **Scope a `search_symbol` / `find_references` / `read_symbol` page to a subtree with"
    " `path_prefix`.** An index-root-relative plain prefix (`src/`); a hit outside it answers"
    " `path_excluded` (search/refs) or `no_such_symbol` naming the filter (read) — not a silent"
    " wrong body (315/327).",
    "- **`find_references` on a Table or Column returns its writers** — linked `WRITES`, plus"
    " `DELETES` on the Table (278/328). Prefer that over asking who calls a nearby method"
    " when the question is *what writes this column*. Pass `kinds: [\"READS\"]` for who"
    " reads it instead — on a Column, the statements naming it; `column_reads_unknown_files`"
    " lists the files whose reads of the table named no column, such as `select *`: check"
    " those by eye (390/410/520).",
    "- **A dynamic-SQL / `EXEC`-created object is not a symbol.** Grep the SQL text; the"
    " index reads as absence. `find_orphans` then says `status=resolution_unmodelled` when"
    " a language stamped `dynamic_sql` (296).",
    "- **A runtime-loaded module is not an edge either.** A computed `import()` / `require()`"
    " / `importlib` load stamps `dynamic_import` (one built from `__dirname`/`__file__` and"
    " literals, or a literal `import_module`, is linked — 370/373), a registered class"
    " autoloader stamps `autoload`: the target is never linked, so a missing importer is not"
    " proof of none — Grep the loader call. `find_orphans` answers"
    " `status=resolution_unmodelled` for either (279/294/295).",
    "- **`find_orphans` has no path scope** — it walks the whole index from"
    " `CA_ENTRY_POINTS`. Do not expect a directory filter.",
    "- **A URL or route someone reports** is a subject once a `routes` block is"
    " declared in a `CA_INDIRECTION_RULES` file: `trace_capability(route=…)` traces from its"
    " handler, `impact(routes=[…])` lists the routes a change reaches, `search_symbol` finds a"
    " route by key. An unmatched URL answers `no_such_symbol` with `nearest_routes` (385).",
    "",
    "### Acting on a `verify_refs` row (456–461)",
    "",
    *VERIFY_REFS_ROWS,
    "",
    "### From a shell — no agent turn per answer",
    "",
    *SHELL_ROUTE,
    "",
    "Hooks (edit poke, read/write signal, session state, grep nudge) are opt-in: the Claude Code",
    "plugin or the snippet under `contrib/claude-code/` — the server never writes editor settings.",
    "",
)

def render_agent_brief() -> str:
    """Agent brief selected from the live ``which_tool`` map (tasks 266 / 300)."""
    lines_by_tool = recognition_lines_by_tool()
    missing = [
        tool
        for _title, tools in OCCASIONS
        for tool in tools
        if tool not in lines_by_tool
    ]
    if missing:
        raise RuntimeError(f"which_tool map missing tools named by OCCASIONS: {missing}")
    out = [
        BRIEF_HEADING,
        "",
        "Generated by `scripts/gen_skill.py` from the `which_tool` recognition map.",
        "Do not edit by hand — regenerate with",
        "`python scripts/gen_skill.py --write-agent-brief <repo>`.",
        "",
    ]
    for title, tools in OCCASIONS:
        out.append(f"### {title}")
        out.append("")
        for tool in tools:
            out.append(lines_by_tool[tool])
        out.append("")
    out.extend(USAGE_RULES)
    return "\n".join(out)


GENERATED[AGENT_BRIEF_PATH] = render_agent_brief


def claude_md_lacks_agents_import(repo_root: Path) -> bool:
    """True when CLAUDE.md exists and neither memory file already imports AGENTS.md (270)."""
    root = repo_root.resolve()
    if not (root / "CLAUDE.md").is_file():
        return False
    # The offer names either file, so either one satisfying it must silence the offer.
    return not any(
        (root / name).is_file()
        and AGENTS_IMPORT_LINE in (root / name).read_text(encoding="utf-8")
        for name in CLAUDE_MEMORY_FILES
    )


def write_agent_brief(repo_root: Path) -> Path:
    """Install the brief into repo_root/AGENTS.md idempotently (266); offer Claude import (270)."""
    root = repo_root.resolve()
    path = root / "AGENTS.md"
    body = render_agent_brief().rstrip() + "\n"
    block = f"{BRIEF_BEGIN}\n{body}{BRIEF_END}\n"
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        if BRIEF_BEGIN in text and BRIEF_END in text:
            before, rest = text.split(BRIEF_BEGIN, 1)
            _old, after = rest.split(BRIEF_END, 1)
            text = before + block + after.lstrip("\n")
        else:
            sep = "" if text.endswith("\n") or not text else "\n"
            text = text + sep + "\n" + block
    else:
        text = block
    path.write_text(text, encoding="utf-8")
    # Print, never write CLAUDE.md (PLAN §19 / 270).
    if claude_md_lacks_agents_import(root):
        print(CLAUDE_IMPORT_OFFER)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rewrite the generated files in place")
    parser.add_argument(
        "--write-agent-brief",
        metavar="REPO",
        help="write/replace the AGENTS.md brief section in REPO (task 266)",
    )
    args = parser.parse_args(argv)
    if args.write_agent_brief:
        dest = write_agent_brief(Path(args.write_agent_brief))
        print(f"wrote {dest}")
        return 0
    stale = []
    for path, render in GENERATED.items():
        wanted = render()
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(wanted, encoding="utf-8")
            print(f"wrote {path.relative_to(REPO)}")
        elif not path.is_file() or path.read_text(encoding="utf-8") != wanted:
            stale.append(path.relative_to(REPO).as_posix())
    for name in stale:
        print(f"stale: {name} — run `python scripts/gen_skill.py --write`", file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
