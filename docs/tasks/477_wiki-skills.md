---
id: 477
slug: wiki-skills
title: "Wiki plugin skills"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [473, 475, 476]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K10** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K10 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Plugin skills `/wiki`, `/wiki-init`, `/wiki-extract`, `/wiki-compile`, `/wiki-lint` in `contrib/claude-code/plugin/skills/`.

## Acceptance criteria

R2.4 green on the skills; `/wiki-init` writes a config and runs `fit`.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-05
- **Current phase:** finalise
- **Next action:** maintainer reviews and merges the PR with a merge commit after #223, then runs the post-merge RECONCILE (DISCLOSURE 3b); revert: `git revert -m 1` the merge commit
- **Blocked on:** 
- Gate 0: cleared (j = 0) · Gate 1: cleared · Gate 2 status: cleared — `check_lines.py --phase design` exit 0
  (8 pass, 0 FAIL, 0 MISSING, 0 BROKEN); contract bound at gate2 (`TEST_CMD`, 15 `CHANGED_PATHS`), parses.
  For the build stage: Docker cannot read a worktree's `.git` file, so git-reading tests need a real clone in the image.
- **KEY:** 477 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 477 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  The handover grants the branch push, the PR and PR comments only; it hands no want-decision back, so each one parks.
- Branch `feat/477-wiki-skills` from `feat/469-wiki-jira-adapter@cc24e48f` (stacked on #223); the plan stage ran at `main@0279ea73`. Contract `.mango/run-contract-477.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
  Doctor: 0 fail, 2 warn (`gotchas_path`, `drift_path` files absent).
- Spend so far (for the Phase 5 ledger): refine exposure-checker (`challenger`) 61,931 subagent tokens as the host
  reports them; main loop unmeasured. Budget: call-ceiling unknown (no ledger history for this tier).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 1 retired skipped — advisory (blocks nothing)`
`REFINE: 17 unresolved surfaced | 1 want-decision asked | 16 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K10, D1–D7, out of scope),
`contrib/claude-code/plugin/skills/`, the `fit` command (`wiki_kit/cli.py` `BUILT`), R2.4 and R4.1
(`docs/ENGINEERING_RULES.md`), `code_atlas/`, `wiki_kit/`. To be created: the five skills, the proving test.

By handle: `a-named-value-in-the-ticket-is-the-bar` (457-C2) — the five skill names (D5) and "writes a config and
runs `fit`" are shipped literally; `a-shape-guard-pins-the-wiring` (433-C1) — a guard on skill text must check the
command sequence exactly, not that a word appears somewhere (bears on W1).

The exposure-checker (1 ticket-blind dispatch) raised eight items; each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | what `/wiki-init` puts in the config | how | asks the user only for what the schema requires and no default supplies (`tracker.kind`, `tracker.project`, `tracker.key_pattern`); every other key takes the schema default (`wiki_kit/wiki.config.schema.json` `required`; README "Config" example) ⟵X1 |
| H2 | an existing `wiki.config.json` | how | refused, never overwritten; the skill runs `config` on it instead (README: a bad key fails loud, `config` prints the resolved file) ⟵X1 |
| H3 | the hidden-keys file at init | how | the skill asks the person which tickets must stay hidden and writes the file from that answer (empty only on an explicit "none"), and gitignores it; it never adds a key on its own (exclusion.md "A person fills it", guarantee 1, "It is gitignored") |
| H4 | what "runs `fit`" needs | how | `config` → `harvest` → `anchor` → `fit`, then stop and show the quote: `fit` reads only `tickets/` and `anchors/`, harvest is read-only so no tracker write, and no token is spent before the maintainer's go (README "Who writes what" and fit paragraph; D3; epic Budget) ⟵X2 |
| H5 | "R2.4 green on the skills" | how | `tests/test_no_client_identifiers.py` sweeps every tracked file (`git ls-files`, lines 74-76), so the skills are covered once tracked; fixtures and examples synthetic (D7) ⟵X3 |
| H6 | plugin version and manifest | how | untouched: the version bump and release are 478 (epic breakdown row 478); skills need no manifest entry ⟵X3 |
| H7 | graph-list caption and its lint (pages.md rule 4) | how | in 477: the maintainer moved rule 4 here (473 W3, inbox answer: "rule 4 (graph lists) moves to 477, where compile defines the caption"; pages.md:30). This adds kit code to lint, superseding the breakdown's "S: skills only" by a later human decision ⟵X5 |
| H8 | a skill meeting a refusal | how | `check-answer` exit 12 → `/wiki` retries or says what it could not support (answers.md "A refused answer is not shown"); lint exit 11 after extract/compile → the skill fixes its own fragments/pages and reruns, or stops and reports ⟵X6 |
| H9 | `/wiki-lint` | how | runs `lint` (and `--retest A..B` when asked) and explains each finding; writes nothing, since lint writes nothing (README "Who writes what") ⟵X6 |
| H10 | token spend in extract/compile | how | each shows `fit`'s quote for the tickets it will read and waits for the user's go before spending (D3; epic Budget "each token-costing step waits for the maintainer's go") ⟵X6 |
| H11 | `/wiki` modes | how | Question and Ticket are `/wiki`'s; Browse costs no tokens and is `show`/`retrieve`/`render`, which `/wiki` points to or runs (answers.md "Three modes") ⟵X7 |
| H12 | `stale` | how | built (472 merged; `cli.py` `BUILT`); compile runs `stale` then `lint` after writing pages (README "Who writes what") ⟵X8 |
| H13 | skills hand-written or generated | how | hand-written prose (epic "N: prompt wording"); every `code-atlas-wiki <command>` a skill names is checked against the CLI's commands (R6.7 derive or check) |
| H14 | code on a page | how | printed from the file at `revision` by a command, never typed; lint rule 3 already checks it (pages.md rule 3; 473) |
| H15 | fragment rows | how | written to the shard format and checked by `lint` before compile reads them (README "Shards"; schemas.md Fragment) |
| H16 | no model in the kit | how | the skills live in `contrib/claude-code/plugin/skills/`, outside `wiki_kit/` and `code_atlas/`; any kit code (H7) is deterministic (R4.1, D1) |
| W1 | **what proves "`/wiki-init` writes a config and runs `fit`"** | want — resolved by human (inbox answer, 2026-12-05): **(a)** | a test checks the command block's `config` → `harvest` → `anchor` → `fit` sequence, then runs it on a synthetic repo with a faked tracker: valid `wiki.config.json` written, `fit` prints its quote ⟵X4 |

### Open question for the maintainer (verbatim, needs one pick)

1. **W1 — the evidence for the AC "`/wiki-init` writes a config and runs `fit`".** A skill is prose a model follows,
   so CI cannot run it. What should count as proof? Options:
   - **(a) Recommended — 8/10.** A test reads `/wiki-init`'s command block and checks the exact sequence
     (`config` → `harvest` → `anchor` → `fit`), then runs that same sequence on a synthetic repo with a faked
     tracker and checks a valid `wiki.config.json` is written and `fit` prints its quote. Why: it proves both that
     the skill says the right steps and that those steps work, on synthetic data only (D7); 433-C1 shows a
     word-appears check stays green on broken wiring.
   - **(b) 5/10.** A text-only test: the skill names `wiki.config.json` and `fit` in order. Cheap, but it proves
     wording, not that the steps run.
   - **(c) 6/10.** (b) plus one recorded manual run of `/wiki-init` on a synthetic repo, pasted into the PR. Shows
     a model really following it, but nothing re-checks it after this PR.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-05 | W1 → (a): sequence check + synthetic run proves the `/wiki-init` AC | by human (inbox answer) |


## Phase 1 — analysis

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 1 retired skipped — advisory (blocks nothing)` (carried from refine)
`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=6 G=1 AC=6`
`CLARIFICATION: 17 raised | 17 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/15 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "Step K10 of the domain wiki kit, as the epic's step table states it" | K10's row in 465, D5's five names | 465:57, 465:101 | ✅ |
| R1 | Scope | "`/wiki`" | Question and Ticket modes: `retrieve` → answer → `check-answer`, retry on exit 12 (H8, H11) | answers.md "Three modes" | ✅ |
| R2 | Scope | "`/wiki-init`" | asks the three required tracker keys, writes `wiki.config.json` and the gitignored hidden-keys file, runs `config` → `harvest` → `anchor` → `fit`, stops at the quote (H1–H4) | schema `required`; exclusion.md guarantee 1 | ✅ |
| R3 | Scope | "`/wiki-extract`" | shows `fit`'s quote, waits for a go, writes fragments to the shard format, runs `lint` (H10, H15) | schemas.md Fragment; README "Shards" | ✅ |
| R4 | Scope | "`/wiki-compile`" | writes `pages/<module>.md` from fragments, code printed by command, graph lists under a command caption, then `stale` and `lint` (H12, H14, H7) | pages.md rules 1–4 | ✅ |
| R5 | Scope | "`/wiki-lint`" | runs `lint` / `lint --retest A..B`, explains each finding, writes nothing (H9) | cli.py `_lint` | ✅ |
| R6 | Scope (H7, 473 W3) | "rule 4 (graph lists) moves to 477, where compile defines the caption" | pages.md rule 4 gets its caption and lint re-runs the list | pages.md:30; lint.py `_code_matches` | ✅ |
| AC1 | AC | "R2.4 green on the skills" | the five skill files are tracked, inside `git ls-files`, and the R2.4 sweep passes over them (H5) | test_no_client_identifiers.py:74-76 | ✅ |
| AC2a | AC (W1 clause 1) | "a test checks the command block's `config` → `harvest` → `anchor` → `fit` sequence" | the `/wiki-init` command block lists exactly those four commands, in order | W1 (a) | ✅ |
| AC2b | AC (W1 clause 2) | "valid `wiki.config.json` written" | the skill's config template, filled with synthetic answers, passes `load_config` | W1 (a) | ✅ |
| AC2c | AC (W1 clause 3) | "`fit` prints its quote" | running the block on a synthetic indexed repo with a faked tracker exits 0 at every step and `fit` prints the quote | W1 (a); report.py `fit` | ✅ |
| AC3 | AC (H13, R6.7) | every `code-atlas-wiki <command>` a skill names exists | derived from `cli.build_parser()`'s choices | cli.py:100-116 | ✅ |
| AC4 | AC (R6) | a graph list whose re-run differs fails lint | lint finding `graph-list` | pages.md rule 4 | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | skills live under `contrib/`; the lint change is deterministic; 467's gate covers `wiki_kit/` | test_wiki_kit.py:332 | ✅ |
| C2 | Constraint | "no tracker write" | the skills run only `harvest` (read-only adapter) and never call `gh`/a tracker themselves | github.py `require_read_only` | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic fixtures and examples only (D7) | 465 D7 | ✅ |

Inventory: **N = 5** skills (D5) — one row each in the change list and one assertion each in the proving test
(tracked, commands exist). AC values are all falsifiable (an exit code, a parsed config, an exact command list, a
lint finding); no manual-check exclusion.

**Gap.** No `contrib/claude-code/plugin/skills/wiki*/` exists. `lint` reads a fenced block whose caption is not
`path:start-end` as a `code` finding (`wiki_kit/lint.py` `_code_matches`), so a compiled page has no legal place for
a graph list today. `tests/test_distribution_pinning.py` `SKILL_TEXT` lists the two generated skills by hand, so the
permission-widening guard would not read a new plugin skill (R6.7, "a guard in a shared helper covers only its callers").

**Blast radius.** `wiki_kit/lint.py` (callers: `cli._lint`; tests `tests/test_wiki_lint.py`), `browse.before_lines`
(read, not changed in behaviour), `before.before_change` (called by lint for a list), the plugin dir (manifest needs no
entry: Claude Code discovers `skills/*/SKILL.md`), `tests/test_distribution_pinning.py`. One repo (`app`).

`BASELINE: red — 4 failed, all outside the change: the timing-cost tests `test_search_exactness_band`, `test_status_during_a_build`, `test_config_provenance`, `test_edge_health_per_language` (re-captured at the build stage's stacked base; the plan stage's run at `main@0279ea73` from the worktree also lost 26 git-reading tests to the worktree's `.git` file, which a real clone avoids)`

Ran at cc24e48f98488af710bb22a0f8ec1c0a3ef36949 (pre-change) — image built from a real clone checked out at that commit.
```
$ docker build -f docker/Dockerfile -t code-atlas-test-477-base . && docker run --rm code-atlas-test-477-base pytest -q -n auto --dist loadfile -p no:cacheprovider
FAILED tests/test_status_during_a_build.py::test_the_probe_costs_one_lock_test_per_call
FAILED tests/test_search_exactness_band.py::test_banding_adds_no_query_and_no_measurable_cost
FAILED tests/test_edge_health_per_language.py::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by
FAILED tests/test_config_provenance.py::test_the_added_cost_is_one_small_read
4 failed, 6654 passed, 9 skipped in 440.18s (0:07:20)
```
Definition of done becomes **delta-green**: each listed failure is a baseline exclusion; the build stage proves the
change adds none.

`RULE SECTIONS: 7 applicable — 7 by change-type | 0 by recalled handle — §1 (change-type) ✅ R1.8 lint re-runs a list through the one before-change computation and renderer (before.before_change, browse.before_lines), §2 (change-type) ✅ R2.4 the skills and their tests use synthetic names only, §4 (change-type) ✅ R4.1 no model in wiki_kit and R4.2 lint findings stay sorted, §5 (change-type) ✅ R5.6 a list lint cannot re-run at the page's revision is counted as not re-run and never as holding, §6 (change-type) ✅ R6.5 each new guard seen red and R6.7 the command set and the shipped-skill set derived not listed, §7 (change-type) ✅ R7.2 ledger rows and R7.5 comments of 3 lines or fewer and R7.6 pages.md rule 4 replaced not appended, §9 (change-type) ✅ R9.2 a page's list subjects reach the graph only as JSON on the existing batch spawn with no shell`

## Phase 2 — design

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

Ran at 0279ea730288982071bb720fd0434d29368ae2b6 (pre-change)

- `a-named-value-in-the-ticket-is-the-bar` — traced: `grep -n "wiki-init" docs/tasks/465_domain-wiki-kit.md` →
  `57:| K10 | **Plugin skills** (the five in D5) | R2.4 green on the skills; \`/wiki-init\` writes a config and runs \`fit\` |`
  and `40:| D5 | … skills \`/wiki\`, \`/wiki-init\`, \`/wiki-extract\`, \`/wiki-compile\`, \`/wiki-lint\``. The five
  directory names are D5's literally, and the proving test asserts a written config and `fit`'s quote, the two
  named values.
- `a-shape-guard-pins-the-wiring` — traced: `grep -n "_code_matches(config.root" wiki_kit/lint.py` →
  `320:        if not _code_matches(config.root, read.page.revision, caption, content):` (the one consumer a list
  block reaches today). The `/wiki-init` guard parses the skill's fenced command block and compares the command list
  for **equality** with `["config", "harvest", "anchor", "fit"]`, then runs those parsed commands — never a check that
  a word appears somewhere.

**Approach.** Five hand-written `SKILL.md` files (H13) under `contrib/claude-code/plugin/skills/<name>/`, each
naming only `code-atlas-wiki` commands, each stopping for the user's go before a token-costing step (H10).
`/wiki-init` carries its config as a fenced `json` template with `<…>` placeholders for the three required tracker
keys and one fenced `sh` block holding exactly the four commands; the proving test fills the template with synthetic
answers, writes the gitignored hidden-keys file the skill tells the model to write, and runs the parsed commands
through `cli.main` on a synthetic indexed repo with `harvest.FETCHERS["github"]` faked by the recorded `gh` pages
(`tests/wiki_trackers.py`). **Rule 4:** a graph list is a fenced block whose caption line is
`` `code-atlas-wiki before-change SUBJECT...` `` in `browse.before_command`'s exact form; lint re-runs
`before.before_change` and requires the block to equal `browse.before_lines` of the result, stale-flag lines aside
(`stale` owns those, and they move when `stale` runs after compile). A list whose graph answer is at another revision
than the page's, or that the graph cannot answer, is not re-run and is counted on its own line
`graph lists: <n> re-run | <m> not re-run (…)`, printed only when a page holds a list — never a pass (R5.6).
**Rejected:** (1) a `code-atlas-wiki init` command writing the config: kit code the breakdown kept out ("S: skills
only"), and the question-asking belongs to the model; (2) failing lint on every list whose graph moved on: every
page would go red at the next commit, and `stale` already flags moved code; (3) comparing stale lines too: they change
when `stale` runs after compile, so a correct page would fail; (4) a text-only skill test (W1 option b, rejected by
the human).

Assumptions: Claude Code finds a plugin skill at `skills/<name>/SKILL.md` — **verified** (the shipped
`skills/code-atlas/SKILL.md` loads from that layout, no manifest entry); `cli.main` reads the module-level
`FETCHERS` dict, so `monkeypatch.setitem` reaches it — **verified** (`cli.py:21`, `:184`); `before_change`'s
`revision` is the graph's `last_commit` — **verified** (`before.py` `revision = str(impact.get("last_commit"…))`).
No `novel-untested` assumption.

**Smallest change-list**

| File/area | Change | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| `contrib/claude-code/plugin/skills/wiki/SKILL.md` | `/wiki`: Question + Ticket modes, `check-answer` before showing | plugin load; R2.4 sweep; pinning guard | R1, AC1, AC3, C2 | 1/5 |
| `contrib/claude-code/plugin/skills/wiki-init/SKILL.md` | `/wiki-init`: template, hidden-keys, four-command block | proving test parses it | R2, AC1, AC2a–c, AC3 | 2/5 |
| `contrib/claude-code/plugin/skills/wiki-extract/SKILL.md` | `/wiki-extract`: quote, go, fragments, lint | R2.4 sweep; pinning guard | R3, AC1, AC3 | 3/5 |
| `contrib/claude-code/plugin/skills/wiki-compile/SKILL.md` | `/wiki-compile`: pages, printed code, list captions, stale + lint | R2.4 sweep; pinning guard | R4, AC1, AC3 | 4/5 |
| `contrib/claude-code/plugin/skills/wiki-lint/SKILL.md` | `/wiki-lint`: lint, `--retest`, explain | R2.4 sweep; pinning guard | R5, AC1, AC3 | 5/5 |
| `wiki_kit/lint.py` | rule 4: list caption, re-run, `graph-list` finding, not-re-run count | `cli._lint` output; `tests/test_wiki_lint.py` (no assertion changes: a non-command caption still fails `code`) | R6, AC4 | — |
| `wiki_kit/browse.py` | `stale_line()` predicate beside `_graph_lines`, one owner of the stale-line shapes (R1.8) | `render`, `before-change` output unchanged | R6, AC4 | — |
| `wiki_kit/cli.py` | print the graph-lists line after coverage when present | `tests/test_wiki_lint.py` stdout checks (unchanged when no list) | R6 | — |
| `docs/wiki-standard/pages.md` | rule 4 text: caption, re-run, stale lines aside, not-re-run line | `tests/test_wiki_standard.py` link check | R6 | — |
| `tests/test_wiki_skills.py` | proving test: five skills tracked, commands exist, `/wiki-init` sequence + synthetic run | — | AC1, AC2a–c, AC3 | — |
| `tests/test_wiki_graph_lists.py` | proving test: rule 4 pass / `graph-list` / not re-run | reuses `tests/test_wiki_before_change.py` `repo` fixture | AC4, R6 | — |
| `tests/test_distribution_pinning.py` | `SKILL_TEXT` derives every `skills/*/SKILL.md` (R6.7) | its count assertion | C2, R1–R5 | — |
| `docs/tasks/477_wiki-skills.md` | working doc | `tests/test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/BACKLOG.md` | 477 status | `tests/test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/TOKEN_LEDGER.md` | 477 spend row | `tests/test_backlog_bookkeeping.py` | R7.2 | — |

`docs/LESSONS.md` matches `--defer`: a lesson goes in a ```` ```deferred docs/LESSONS.md ```` block under Phase 5.

**Rule compliance.** R1.4: no SQLite. R1.8: one list computation and renderer, one stale-line predicate. R2.4:
synthetic only. R4.1: no model in `wiki_kit/` (gate-checked); skills are outside it. R4.2: findings sorted.
R5.6: not-re-run is its own count. R6.5: each guard's red run recorded in Phase 3. R6.7: commands and skills derived.
R7.5: comments ≤ 3 lines. §9: subjects go as JSON on the existing `graph.ask` spawn; `shlex.split` of the caption,
re-rendered through `before_command` and compared, so only the canonical form is accepted.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | integration (git index) | integration: `test_every_wiki_skill_is_tracked_and_swept` + regression `tests/test_no_client_identifiers.py` | n/a | ✅ |
| AC2a | logic | unit: `test_wiki_init_runs_exactly_config_harvest_anchor_fit` | n/a | ✅ |
| AC2b | integration (config loader) | integration: `test_wiki_init_writes_a_config_and_fit_prints_its_quote` | authored (synthetic answers) | ✅ |
| AC2c | integration (CLI + git + graph spawn) | integration: `test_wiki_init_writes_a_config_and_fit_prints_its_quote` | authored (synthetic repo, recorded `gh` pages) | ✅ |
| AC3 | logic | unit: `test_every_command_a_skill_names_exists` | n/a | ✅ |
| AC4 | integration (graph spawn) | integration: `test_a_list_equal_to_its_rerun_passes`, `test_a_changed_list_fails_graph_list`, `test_a_list_at_another_revision_is_not_rerun` | authored (synthetic indexed repo) | ✅ |

No AC is input-shape-dependent: each expected output (an exit code, a command list, a finding) is written before running.

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_skills.py`, `tests/test_wiki_graph_lists.py` —
`python -m pytest -q tests/test_wiki_skills.py tests/test_wiki_graph_lists.py` (POSIX / Docker).
**Regression guards:** `tests/test_wiki_lint.py`, `tests/test_wiki_before_change.py`, `tests/test_wiki_kit.py`,
`tests/test_wiki_standard.py`, `tests/test_distribution_pinning.py`, `tests/test_no_client_identifiers.py`,
`tests/test_backlog_bookkeeping.py`, `tests/test_doc_size_budget.py`.
Rollback: revert the branch. One repo, no porting. `SCOPE: M` holds (15 files; skills are prose, lint gains one rule).

## Phase 3 — execute

Build stage under `autorun 477 --resume --base feat/469-wiki-jira-adapter`: the base moved from `main@0279ea73` to
the stacked branch (PR #223), so Steps 0–1 re-ran — contract rewritten (`base: feat/469-wiki-jira-adapter@cc24e48f`),
RECONCILE t0 `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`, rebound
at gate2 with the same `TEST_CMD` and 15 `CHANGED_PATHS`. Branch `feat/477-wiki-skills` cut from `cc24e48f`.
Implemented by the `implementer` agent (3 commits: `b73b3a81` lint rule 4, `4f685806` the five skills, `64fe3d2c` the
pinning guard); the main loop verified the commits and ran the sweep.

**Fails-without (R6.5).** Ran at cc24e48f98488af710bb22a0f8ec1c0a3ef36949 (pre-change) — base code plus only the new tests.
```
$ docker run --rm -v <test file>:/app/tests/test_wiki_graph_lists.py code-atlas-test-477-pre pytest -q tests/test_wiki_graph_lists.py
E  AssertionError: ['wiki/pages/payments.md:12 uncited', 'wiki/pages/payments.md:13 code']      <- test_a_list_equal_to_its_rerun_passes
E  assert ['wiki/pages/...s.md:13 code'] == ['wiki/pages/...3 graph-list']                      <- test_a_changed_list_fails_graph_list
E  AssertionError: ['wiki/pages/payments.md:12 uncited', 'wiki/pages/payments.md:13 code']      <- test_a_list_at_another_revision_is_not_rerun
3 failed in 7.26s
$ python -m pytest -q tests/test_wiki_skills.py   # native, no skill files yet
FAILED test_every_wiki_skill_is_tracked_and_swept            (assert set() == {'wiki', 'wiki-init', 'wiki-extract', 'wiki-compile', 'wiki-lint'})
FAILED test_wiki_init_runs_exactly_config_harvest_anchor_fit (FileNotFoundError: .../skills/wiki-init/SKILL.md)
FAILED test_wiki_init_writes_a_config_and_fit_prints_its_quote (FileNotFoundError)
3 failed, 1 passed
```
The one pass (`test_every_command_a_skill_names_exists`) looped over no files; it now asserts five files first, so
it cannot pass empty. The pinning guard before/after: old `SKILL_TEXT` read `['code-atlas', 'skill']`, derived reads
`['code-atlas', 'skill', 'wiki', 'wiki-compile', 'wiki-extract', 'wiki-init', 'wiki-lint']`.

**Proving test + regression guards.** Green at `64fe3d2c` in a container (177 passed, 1 skipped, the eight wiki,
pinning and identifier suites) and ruff/mypy clean there; that record is superseded by the full gate run at `81650f6f`
in Phase 4, which carries both.

**Sweep, axis 1 (file set).** `git diff --name-only cc24e48f..HEAD` lists 12 files, all in the approved list; the three
remaining rows (this doc, BACKLOG, TOKEN_LEDGER) land in finalise. No stray reference: ruff and mypy clean. Hunks map:
skills → R1–R5/AC1–AC3; lint/browse/cli/pages.md → R6/AC4; pinning → C2.

**Sweep, axis 2 (design conformance).**
- five hand-written skills naming only `code-atlas-wiki` commands, each waiting for a go before spending — implemented-as-approved.
- `/wiki-init` json template with three placeholders and one four-command `sh` block — implemented-as-approved; the
  skill also says a `jira` tracker needs `base_url`, asked only when `config` names it missing (schema requires it for
  jira; no fourth placeholder). Recorded as a deviation for review: **D-1**, traced to H1.
- rule 4 caption in `before_command`'s exact form, re-run through `before_change`, stale lines aside — implemented-as-approved.
- not-re-run counted on its own `graph lists:` line, printed only when a page holds a list — implemented-as-approved
  (`(none)` when nothing was skipped).
- proving test runs the parsed commands through `cli.main` with `FETCHERS["github"]` faked — implemented-as-approved.

Ph3/4 proven by: Phase 3 complete — proving test green at `64fe3d2c`; review next.

## Phase 4 — review

- reviewer verdict: **REVIEWER: OFF** — waived by `--no-reviewer` (the run's args); no rule-book review ran.
- challenger: **CHALLENGER: ON** — ticket-blind, given the raw ticket above the separator and the branch, this file's
  working-doc portion excluded (84,496 subagent tokens, round 1 and one resume to run row 7 in a container):

| # | Requirement it rebuilt | Verdict |
|---|---|---|
| 1 | the five D5 skills exist under `contrib/claude-code/plugin/skills/` | met — `tests/test_wiki_skills.py:63-74` |
| 2 | each skill has front matter and a coherent flow (D4 modes) | met |
| 3 | every command a skill names exists in the CLI | met — `tests/test_wiki_skills.py:77-84` |
| 4 | R2.4 green on the skills | met — `SKILL_TEXT` globs every plugin skill (`test_distribution_pinning.py:45-47`, `:462-463`) |
| 5 | `/wiki-init` writes a config | met — template + `load_config` (`tests/test_wiki_skills.py:98-119`) |
| 6 | `/wiki-init` runs `fit` | met — one `sh` block, exact order (`tests/test_wiki_skills.py:87-95`) |
| 7 | the four-command run passes | can't tell natively (Windows spawn), then met — container run at `64fe3d2c`, 45 passed |
| 8 | no LLM, prompt or model id in `code_atlas/` or `wiki_kit/` | met |
| 9 | no tracker write | met |
| 10 | no anchor-project data | met |
| 11 | ticket text is data; the hidden-keys file stays out of reach | met |
| 12 | token-costing steps quote and wait for a go (D3) | met |

CHALLENGER VERDICT: 12 requirement(s) rebuilt | 12 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

- Findings, each answered (none taken):
  - Scope flag — kit code (`lint.py`, `browse.py`, `cli.py`, pages.md rule 4) beyond the breakdown's "skills only":
    answered by H7, the maintainer's 473 W3 decision moving rule 4 to 477; the PR body names it.
  - The `graph-list` comparison is exact on order and whitespace: by design — compile pastes `before-change`'s output
    verbatim, and any edit to a generated list is what rule 4 refuses (pages.md "A skill does not edit the list").
  - `_list_verdict` catching only `BeforeChangeError`: withdrawn by the challenger (`before.py:100-101`, `:115-116`
    wrap `AnchorError`/`BrowseError`).
- Deviation D-1 (Phase 3, `/wiki-init` names jira's `base_url` without a fourth placeholder): accepted at review, not by
  a human — the schema requires it for jira only, and `config` names it when missing.
- Scope reconciliation: `git diff --name-only cc24e48f..64fe3d2c` lists 12 approved paths; nothing reformatted outside them.
- Regression on Phase-1 callers (`cli._lint`, `browse` render/before-change, `tests/test_wiki_lint.py`): green in the
  container runs below.
- Measured proof: the doc declares no `PROTOCOL: v0.2`, so `proof.py` does not apply; fails-without is Phase 3's run.
- Layer-match: every row in the design's plan is ✅ at its layer; no ❌.

The challenger's container run at `64fe3d2c` (45 passed: skills, graph-lists, pinning) is superseded by the gate run below.

Ran at 81650f6f38b880bf528c843c9876d77565edb089 — `scripts/gate.sh --docker` from a real clone at that commit.
```
$ sh scripts/gate.sh --docker
      FAILED tests/test_config_provenance.py::test_the_added_cost_is_one_small_read
      FAILED tests/test_edge_health_per_language.py::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by
      FAILED tests/test_search_exactness_band.py::test_banding_adds_no_query_and_no_measurable_cost
      FAILED tests/test_status_during_a_build.py::test_the_probe_costs_one_lock_test_per_call
      4 failed, 6661 passed, 9 skipped in 369.13s (0:06:09)
  FAIL pytest -q (whole files per worker, 481)
  25 passed · 1 failed · 0 skipped
GATE RED — 1 check(s) failed (container gate)
```
Delta-green against `BASELINE`: the same four timing-cost tests fail at the base (6654 passed there, 6661 here — the
seven new tests); no new failure. Every other gate check passed (ruff, mypy, audits, R1.1/R2.2/R4.1/R7.3/R9.4/R2.4).
The gate reads RED on those four alone; the PR says so rather than claiming `GATE GREEN`.

- `Ph3/4 proven by`: G1, R1–R6, AC1–AC4, C1–C3 — `tests/test_wiki_skills.py`, `tests/test_wiki_graph_lists.py`,
  `tests/test_distribution_pinning.py`, `tests/test_no_client_identifiers.py`, the gate's R4.1 row and challenger rows
  1–12 — 16/16; the five skills item by item (challenger row 1, `test_every_wiki_skill_is_tracked_and_swept`) — 5/5.
- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.
- Reviewed at 81650f6f38b880bf528c843c9876d77565edb089 · reviewed files: contrib/claude-code/plugin/skills/{wiki,wiki-init,wiki-extract,wiki-compile,wiki-lint}/SKILL.md, wiki_kit/{lint.py,browse.py,cli.py}, docs/wiki-standard/pages.md, tests/{test_wiki_skills.py,test_wiki_graph_lists.py,test_distribution_pinning.py}, docs/BACKLOG.md, docs/TOKEN_LEDGER.md · working doc: docs/tasks/477_wiki-skills.md

## Phase 5 — finalise

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| refine exposure-checker (plan stage) | mango:challenger | 61,931 |
| execute | mango:implementer | 190,859 |
| review, ticket-blind (round 1 + resume on row 7) | mango:challenger | 84,496 |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 337,286 · top cost driver: execute/implementer

### Durable lesson

Yes: the plan stage captured `BASELINE` in an image built from the worktree, whose `.git` is a file naming a Windows
path the container cannot open, so 26 git-reading tests were red for that reason alone; the build stage's image from a
real clone read 4 failures at the base.

```deferred docs/LESSONS.md
### 477-C1 — an image built from a git worktree cannot read its repository

- type: 5 (environment) · area: `docker/Dockerfile` test image · verified-at: cc24e48f
- status: proposed · seen: 477
- evidence: `docker build` from `.worktrees/477` copies a `.git` file pointing at `D:/PROJECTS/code-atlas/.git/worktrees/477`;
  in the container git answers `fatal: not a git repository`, and 26 git-reading tests failed (plan-stage BASELINE,
  29 failed). The same commit built from `git clone` of the worktree failed 4 (timing-cost tests only). Build the test
  image from a clone when the checkout is a worktree.
- destination: first sighting.
```

CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=1 T6=0 | 0 unclassified
RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)
FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0

### Outward actions

Each one is authorised by the handover:
1. push `feat/477-wiki-skills`;
2. open its PR against `feat/469-wiki-jira-adapter` (stacked on #223; merge with a merge commit after #223);
3. comment the close-phase RECONCILE block on that PR.

Not done (outside the handover): merge, tracker transition, any push to `main` or another ticket's branch.

DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — it ran at review: 12 rebuilt, 12 met, 0 not met, 0 can't tell (row 7 settled on a container run after a can't-tell natively).
  2. UNCHECKED AGENT CLAIMS: 1 — no command derived these values.
       - PROVING-TEST: python -m pytest -q tests/test_wiki_skills.py tests/test_wiki_graph_lists.py
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 <mango>/scripts/reconcile.py run .mango/run-contract-477.txt --phase post-merge --repo <the 477 worktree>
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. Stacked PR: the base is `feat/469-wiki-jira-adapter` (#223), not `main`. The build stage rewrote the contract for that
     base and re-captured `BASELINE` there; it must merge with a merge commit after #223.
  6. `scripts/gate.sh --docker` reads GATE RED on four timing-cost tests that fail identically at the base (delta-green,
     not `GATE GREEN`). No one has triaged why those four fail in this container.
  7. Kit code beyond the breakdown's "skills only": pages.md rule 4 and its lint (`lint.py`, `browse.py`, `cli.py`), on
     the maintainer's 473 W3 decision (H7). The challenger flagged it; it was answered, not reverted.
  8. Design deviation D-1, accepted at review, not by a human: `/wiki-init` asks jira's `base_url` only when `config`
     names it missing; the template holds the three required keys.
  9. A skill is prose a model follows: CI proves `/wiki-init`'s command block and runs it on a synthetic repo (W1 (a)),
     but no test shows a model following any of the five skills; no manual run was recorded.
  10. Graph-spawning tests cannot run natively on this Windows host (UnicodeDecodeError in the spawn reader); every
      graph proof here ran in a container built from a clone.
  11. `proof.py` not run: the doc carries no `PROTOCOL: v0.2`.
  12. The ledger row names PR #224, the next free number when written; corrected after opening if it differs.
  13. `docs/LESSONS.md` is deferred (`--defer`): the lesson above is a deferred block, not written.
  14. Outward actions deferred to the morning: none beyond push, PR and its RECONCILE comment; no tracker transition, no merge.
