---
id: 467
slug: wiki-kit-skeleton
title: "Wiki kit skeleton: package, CLI, config, shards"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [466]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K2** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K2 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

`wiki_kit/` package, `code-atlas-wiki` console script, config loader + schema check, monthly JSONL shards; R4.1 and R2.4 gates extended to `wiki_kit/`.

## Acceptance criteria

`--help` lists the commands; a bad config fails loud; a shard round-trips byte-identical.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-11-29
- **Current phase:** refine
- **Next action:** analysis
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 467 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 467` under `/mango:orchestrate` —
  `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard`. HOW-decisions are the run's under the
  handover; a genuine want-decision parks.
- Branch `feat/467-wiki-kit-skeleton` from `docs/466-wiki-spec@db98930c` (stacked on #202), in a worktree. Contract
  `.mango/run-contract-467.txt`; RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 10 unresolved surfaced | 0 want-decision asked | 10 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md`, `docs/wiki-standard/` and its schema (466, stacked
PR #202), R4.1 (the `ci.yml` / `gate.sh` grep), R2.4 (`tests/test_no_client_identifiers.py`), `onboarding_llm/` (the
pattern), `[project.scripts]`. To be created: `wiki_kit/`, `code-atlas-wiki`.

Exposure-checker (`challenger`, 1 dispatch): 10 unresolved, 10 how, 0 want.

`RECALL: 1 claim(s) surfaced | 0 by symbol | 1 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

Recalled by handle (the change adds a reader of a format): `a-subset-reader-must-fail-closed` (424-C1, R6.5) — the
schema validator implements a subset, so it refuses every keyword outside it (H3).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | commands `--help` lists | how | the 12 steps of wiki-standard README "Who writes what", each with its ticket, plus `config`; an unbuilt one exits 3 naming its ticket (465 breakdown "CLI stub"; R6.5 a stub never passes silently) |
| H2 | where the schema lives at run time | how | moved into the package, `wiki_kit/wiki.config.schema.json`, shipped as package data; the standard links to it (466 H2 "K2's loader decides packaging"; R6.7 one copy) |
| H3 | validator | how | stdlib subset in `wiki_kit/schema.py`, failing closed on any keyword it does not implement (R8.2; 466 rejected a `jsonschema` dep; R6.5 a partial reader refuses) |
| H4 | defaults | how | the schema's own `default` annotation replaces the "Default X." prose, and the loader reads it (R6.7: one source) |
| H5 | shard bytes | how | sorted keys, compact separators, UTF-8 unescaped, `\n` after every line, natural `id` order, duplicate `id` refused, empty shard = no file; README updated (README "467 may refine this layout"; R4.2) |
| H6 | round-trip meaning | how | read → write gives the same bytes; the shard layer stays kind-agnostic, schema checks are 468/473's (README "Shards"; R7.4) |
| H7 | "fails loud" | how | exit 1, every problem listed with its JSON path, before any command runs (README "Config"; exclusion.md "non-zero exit") |
| H8 | checks beyond the schema | how | duplicate JSON keys, a `key_pattern` that does not compile, a path that is absolute or leaves the repo, a config linked from outside (schema "Repo-relative"; R9.1) |
| H9 | the exclusion gate | how | not here: exclusion.md assigns it to 471 |
| H10 | which gates, how | how | R4.1 grep in `gate.sh` and `ci.yml` over `wiki_kit/` (+ an AST test); R2.4 sweep asserted to reach `wiki_kit/`; the package joins compileall, mypy, the git/network/writes sweeps (R6.4, R6.5, R6.7) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=5 G=1 AC=3`
`CLARIFICATION: 10 raised | 10 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/20 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K2 of the domain wiki kit, as the epic's step table states it" | K2's row in 465 | ✅ |
| R1 | Scope | "`wiki_kit/` package" | new top-level package beside `onboarding_llm/` (D1) | ✅ |
| R2 | Scope | "`code-atlas-wiki` console script" | `[project.scripts]` → `wiki_kit.cli:run` (D5) | ✅ |
| R3 | Scope | "config loader + schema check" | H2–H4, H7, H8 | ✅ |
| R4 | Scope | "monthly JSONL shards" | H5, H6 | ✅ |
| R5 | Scope | "R4.1 and R2.4 gates extended to `wiki_kit/`" | H10 | ✅ |
| AC1 | AC | "`--help` lists the commands" | H1 | ✅ |
| AC2 | AC | "a bad config fails loud" | H7, H8 | ✅ |
| AC3 | AC | "a shard round-trips byte-identical" | H5, H6 | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | R5's gate holds it | ✅ |
| C2 | Constraint | "no tracker write" | no adapter yet; `harvest` is a stub | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic configs and records only (D7) | ✅ |

**Gap.** No `wiki_kit/`; the schema sits under `docs/`, which no wheel ships; R4.1's grep reads `code_atlas/` only.
Tier 1 sits at 21,749 of 21,800 tokens, CONVENTION at 7,231 of 7,230 after one layout word, so the layout line is
shortened to pay for it.

`BASELINE: green — the suites this change touches: 542 passed`

Ran at db98930c (pre-change)
```
$ .venv/bin/python -m pytest -q tests/test_wiki_standard.py tests/test_no_client_identifiers.py tests/test_ci_and_gate_agree.py tests/test_bytecode_invalidation.py tests/test_security_standard.py tests/test_index_artifact_trust.py tests/test_doc_size_budget.py tests/test_agent_chain_budget.py tests/test_backlog_bookkeeping.py tests/test_contrib_snippets.py tests/test_claude_code_plugin.py
542 passed in 15.16s
```

`RULE SECTIONS: 5 applicable — 5 by change-type | 0 by recalled handle — §2 (change-type) ✅ R2.4 synthetic fixtures and the sweep asserted to reach wiki_kit/, §3 (change-type) ✅ R3.5 the config document's shape is unchanged (a default annotation is not a key), so no version moves, §4 (change-type) ✅ R4.1 gate extended and R4.2 canonical shard bytes, §6 (change-type) ✅ R6.5 each new guard seen failing and R6.7 defaults and commands derived, §7 (change-type) ✅ R7.2 bookkeeping and R7.5 comments ≤ 3 lines and R7.6 the CONVENTION addition paid by a shortening`

## Phase 2 — design

`HANDLES: 1 recalled | 1 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-subset-reader-must-fail-closed` — traced: `check_schema` raises `SchemaError` on an unknown keyword, a type it
  does not map, or an open `additionalProperties`; `test_the_validator_refuses_a_schema_it_cannot_read` plants each.

**Approach.** Four modules and the moved schema. `schema.py` validates the JSON Schema subset the config uses and
refuses any other keyword. `config.py` reads `wiki.config.json` through `code_atlas.containment` and returns a frozen
`WikiConfig`, defaults read from the schema, or raises `ConfigError` with every problem. `shards.py` holds the
canonical byte form and writes through `containment.safe_write`. `cli.py` checks the config before any command, so
`config` prints the result and each step not yet built exits 3 naming its ticket. `tests/test_wiki_standard.py`
drops its private validator for the kit's.
**Rejected:** (1) a copy of the schema in the package beside the docs one: two copies drift (R6.7); (2) `jsonschema`:
a dependency for one closed document (R8.2); (3) only `config` in `--help`, adding each command with its ticket: the AC
asks `--help` to list the commands, and a stub that names its ticket is a pointer, not a dead abstraction.
**Assumptions:** `importlib.resources` reads package data from an editable and a wheel install alike (stdlib, 3.12).

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| package docstring | `wiki_kit/__init__.py` | — | R1 | 1/5 |
| CLI | `wiki_kit/cli.py` | 468–476 fill each command | R2, AC1 | 2/5 |
| loader | `wiki_kit/config.py` | every later command | R3, AC2 | 3/5 |
| validator | `wiki_kit/schema.py` | `tests/test_wiki_standard.py` | R3 | 4/5 |
| shards | `wiki_kit/shards.py` | 468 harvest, 470 anchor, 477 extract | R4, AC3 | 5/5 |
| schema, moved, `default`s | `wiki_kit/wiki.config.schema.json` (from `docs/wiki-standard/`) | the standard's links | R3 | — |
| script, package, data, mypy | `pyproject.toml` | gate's entry-point check | R1, R2 | — |
| R4.1 + compileall | `scripts/gate.sh`, `.github/workflows/ci.yml` | `test_ci_and_gate_agree.py`, SEC-PI-05 | R5 | — |
| sweeps reach the kit | `tests/test_no_client_identifiers.py`, `tests/test_bytecode_invalidation.py`, `tests/test_security_standard.py`, `tests/test_index_artifact_trust.py` | — | R5 | — |
| proving test | `tests/test_wiki_kit.py` | — | AC1–AC3, R5, C1 | — |
| kit validator, new path | `tests/test_wiki_standard.py` | — | R3 | — |
| standard | `docs/wiki-standard/README.md`, `docs/wiki-standard/tiers.md` | 468–477 | R3, R4 | — |
| layout, R4.1 scope | `docs/CONVENTION.md`, `docs/ENGINEERING_RULES.md` | the two budget tests | R5 | — |
| bookkeeping | this file, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

**Rule compliance.** R1.4: the kit reads and writes files only through `code_atlas.containment`. R4.1: no import of an
LLM package, no model text, gate-checked. R4.2: one byte form. R6.5: the validator fails closed; each guard's red run is
recorded in Phase 3. R6.7: defaults from the schema, commands cross-checked against the standard. R7.5: comments ≤ 3 lines.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic (argparse) | unit: `tests/test_wiki_kit.py` `test_help_lists_every_command` | n/a | ✅ |
| AC2 | logic (file read, validation) | unit: 13 bad configs × loader, every command × a bad config | n/a | ✅ |
| AC3 | logic (bytes on disk) | unit: write → read → write, byte compare on disk | n/a | ✅ |
| R5 | build gate | `scripts/gate.sh` R4.1 row + `tests/test_wiki_kit.py` AST sweep | n/a | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_kit.py` — `.venv/bin/python -m pytest -q tests/test_wiki_kit.py tests/test_wiki_standard.py`.
**Regression guards:** `tests/test_no_client_identifiers.py`, `tests/test_ci_and_gate_agree.py`, `tests/test_security_standard.py`, `tests/test_index_artifact_trust.py`, `tests/test_bytecode_invalidation.py`, `tests/test_doc_size_budget.py`, `tests/test_agent_chain_budget.py`.
Rollback: revert the branch. `SCOPE: M` holds.

## Phase 3 — execute

Main loop, in the worktree. **Order, disclosed:** the modules were drafted while the design table was written; Gate 2
was closed from the checker (exit 0) before the first commit, and nothing outside the table was added after it.
**Sweep.** Axis 1: `git diff --name-only db98930c` names only rows of the change table. Axis 2: every row implemented as
approved. `ruff check .`, `ruff format --check` on the new files and `mypy` (128 files, `wiki_kit` included) clean. One
finding folded in as a how-decision: SEC-PI-05 in `SECURITY_STANDARD.md` names the `ci.yml` R4.1 step by its title, so the
title stays as it was and only the step's body reads `wiki_kit/`.

Red runs of each new guard (R6.5):
- the proving test against the base tree (copied out with `git archive db98930c`): collection error — `the sweep
  reaches the kit (R6.5)`; there is no `wiki_kit/` to sweep.
- the R4.1 grep arms with a planted `wiki_kit/_planted.py`: `import anthropic` → the import arm matched (exit 0 = gate
  FAIL); `"claude-sonnet-5"` → the model arm matched; the AST test failed on the same file. The file was removed.
- the validator's fail-closed arm: three planted schemas, each refused (`test_the_validator_refuses_a_schema_it_cannot_read`).
