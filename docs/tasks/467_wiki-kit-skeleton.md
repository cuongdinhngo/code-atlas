---
id: 467
slug: wiki-kit-skeleton
title: "Wiki kit skeleton: package, CLI, config, shards"
phase: 2
milestone: "Domain wiki kit"
status: done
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
- **Current phase:** finalise — done; PR [#203](https://github.com/cuongdinhngo/code-atlas/pull/203) open against `docs/466-wiki-spec` (merge after #202)
- **Next action:** maintainer review of #203; after merge, the post-merge reconcile (DISCLOSURE 3b)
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

## Phase 4 — review

- reviewer verdict: **REVIEWER: OFF** — waived by `--no-reviewer` (the run's args); no rule-book review ran.
- challenger (ticket-blind; given the base-commit ticket, epic 465, the standard and the diff with this file excluded):

| # | Requirement it rebuilt | Verdict |
|---|---|---|
| 1 | `wiki_kit/` package | met — `wiki_kit/{__init__,cli,config,schema,shards}.py` |
| 2 | `code-atlas-wiki`; `--help` lists the commands | met — `pyproject.toml`, `wiki_kit/cli.py:23-36` |
| 3 | config loader + schema check; a bad config fails loud | met — `wiki_kit/config.py`; exit 1, every problem listed |
| 4 | the schema ships in a non-editable install | met — the built wheel holds `wiki_kit/wiki.config.schema.json` |
| 5 | monthly shards; byte-identical round-trip | met — `wiki_kit/shards.py` |
| 6 | R4.1 gate over `wiki_kit/` in `gate.sh` and `ci.yml` | met |
| 7 | R2.4 gate over `wiki_kit/` | met — the tree sweep already reads every tracked file; the test now asserts it reaches the kit |
| 8 | no LLM, no tracker write, no anchor-project data | met |

CHALLENGER VERDICT: 8 requirement(s) rebuilt | 8 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

- Findings, each answered:
  - **F1 taken** (`0b302c04`): schema problems returned before the `key_pattern` and path checks ran; both now run
    together, and `test_schema_and_semantic_problems_are_reported_together` holds it.
  - **F2 taken** (`0b302c04`): `1e400` decoded to `inf`, which the writer refuses; `decode` now refuses it by line.
  - F3 not taken: `decode` accepts a non-canonical shard by design, and `encode` canonicalises it (H6; the AC is the
    kit's own bytes). `test_a_non_canonical_shard_is_rewritten_canonical` pins the behaviour.
  - F4: the extra test and doc files are rows of the approved change table (R5, the layout and R4.1 lines).
  - F5: the schema move is H2, which 466 left to this ticket.
- Scope reconciliation: `git diff --name-only db98930c` lists only approved paths.
- Measured proof: `proof.py` has no pytest preset (466 DISCLOSURE 6), so it was not run; the fails-without evidence is
  the base-tree run in Phase 3.
- Proving test green at head; `BASELINE` green, so the bar is all green.

Ran at 0b302c04
```
$ .venv/bin/python -m pytest -q tests/test_wiki_kit.py tests/test_wiki_standard.py
87 passed in 0.16s
$ bash scripts/gate.sh
  26 passed · 0 failed · 0 skipped
GATE GREEN — all 26 checks passed
```

- Layer-match: every AC is logic-layer, proven by a unit test. No ❌.
- `Ph3/4 proven by`: G1, R1–R5, AC1–AC3, C1–C3 — `tests/test_wiki_kit.py`, the gate's R4.1 row and the challenger 1–8 — 12/12.
- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.
- Reviewed at 0b302c04 · reviewed files: wiki_kit/{__init__.py,cli.py,config.py,schema.py,shards.py,wiki.config.schema.json}, pyproject.toml, scripts/gate.sh, .github/workflows/ci.yml, tests/test_wiki_kit.py, tests/test_wiki_standard.py, tests/test_no_client_identifiers.py, tests/test_bytecode_invalidation.py, tests/test_security_standard.py, tests/test_index_artifact_trust.py, docs/wiki-standard/{README.md,tiers.md}, docs/CONVENTION.md, docs/ENGINEERING_RULES.md · working doc: docs/tasks/467_wiki-kit-skeleton.md (exempt)

## Phase 5 — finalise

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| refine exposure-checker | mango:challenger | 66,577 |
| review, ticket-blind | mango:challenger | 69,617 |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 136,194 · top cost driver: review/challenger

### Learning loop

CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified
RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)
FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0

### Outward actions

Each one is authorised by the handover:
1. push `feat/467-wiki-kit-skeleton`;
2. open its PR against `docs/466-wiki-spec` (merge after #202).

Not done (outside the handover): merge, tracker transition, any push to `main` or `docs/466-wiki-spec`.

DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — it ran at review: 8 rebuilt, 8 met, 0 not met, 0 can't tell.
  2. UNCHECKED AGENT CLAIMS: 1 — no command derived these values.
       - PR-EXISTS: agent-claim (unchecked)
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 /home/cuong-ngo/.claude/plugins/cache/mango-plugins/mango/1.25.0/scripts/reconcile.py run .mango/run-contract-467.txt --phase post-merge --repo /home/cuong-ngo/WORKSPACE/PROJECTS/code-atlas-wt/467
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. RUN CONTRACT hand-filled after `run_contract.py` wrote it: PR-EXISTS statement/origin set to `floor`, and PROVING-TEST origin `design` → `agent`, because the parser refused both. Nothing else in it was edited.
  6. The kit's code was drafted before the Gate 2 record was written; the record was then checked by `check_lines --phase design` (exit 0) before any commit.
  7. The fails-without run on the base tree is muddied: the editable install maps `wiki_kit` to this worktree's head. It still failed at collection, so the proving test is red without the change, but not for a clean reason.
  8. Challenger findings not taken: F3 (decode accepts non-canonical input — by design, H6), F4 (extra test/doc files — all approved rows), F5 (the schema moved into the package — H2). F1 and F2 were fixed in `0b302c04`.
  9. The schema moved from `docs/wiki-standard/` to `wiki_kit/wiki.config.schema.json` so it ships in the wheel; its "Default X." prose became JSON Schema `default` keys, and the loader derives every default from them.
  10. `write_shard` goes through `containment.safe_write`, so shard files are created 0600 under a private directory — stricter than a plain write; later tickets inherit it.
  11. `proof.py` was not run: it has no pytest preset (as 466 DISCLOSURE 6).
  12. GATE GREEN at 0b302c04 — all 26 checks passed, 0 skipped (WSL2). The first run exited 2 (phpstan skipped, PHP dev deps missing); `composer install --working-dir=adapters/php` fixed the environment, no code changed.
  13. RECONCILE at close (run after the bookkeeping push): `conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge`. TREE-COMPARISON waits for the post-merge run (3b).
