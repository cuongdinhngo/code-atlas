---
id: 505
slug: verify-refs-checked-items-and-runtime-names
title: "verify_refs: a checked task line is history, and a dotted name the code holds as a string is runtime"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

> From Round 5 (Tiny Studio, PRs #317–#645, 2026-12-06..12-20).

## Goal

A milestone pass with `verify_refs` shows only rows someone can fix. Names on a checked
Markdown task line (`- [x] …`) are reported as history and not counted. Dotted names that the code
holds only as string literals (event names, JSON keys) are reported as runtime names, not as gone
symbols.

## Why

- **Round 5:** 13 phase-1 and 30 phase-2 PRs report `verify_refs` noise.
  - **#416:** most of the 50 rows were history in DONE items.
  - **#643:** `step.end`, `params.account_id` and `channels.list` were listed as gone symbols.
  - `step.end` alone is named in 28 PRs. Also #150, #170, #475, #616.
- **Today:** the doc classes are `instruction`, `memory`, `reference` and `archive`
  (`code_atlas/tools/verify_refs.py:21`). `archive` is reported but never counted
  (`code_atlas/doc_refs.py:54`). A checked task line has no class of its own.

## Scope / Deliverables

1. Re-verify at kick-off:
   - how a path becomes `archive`, and whether Tiny Studio's archive folder already lands there;
   - for #643's rows, whether they are `strong`.
2. A Markdown task-list item marked done (GFM `- [x]`) puts its refs in a history bucket that is
   reported and not counted, like `archive`.
3. A dotted code span whose head is not an indexed symbol, but that appears as a string literal in
   indexed code, gets state `runtime` (weak) instead of `gone`. Decide where the literal lookup
   comes from (the index, or a bounded read).
4. `offset` for paging past the first page of rows.

## Acceptance criteria

- Fixture doc: a `- [x]` line and a `- [ ]` line naming the same gone symbol. Only the open line
  counts.
- Fixture code holding `"step.end"` as a string: the doc's `step.end` is `runtime`, not `gone`.
- The same input gives the same export (R4.2). A new state is added to the `State` literal and the
  docs in one change.

## Constraint

- Markdown task-list syntax is a standard (GFM). No repo path is hard-coded (R2). Comments ≤ 3 lines.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-21
- **Current phase:** review
- **Next action:** review → finalise (`autorun 505 --resume --base feat/503-structural-protocol-implementers`)
- **Blocked on:** none
- **KEY:** 505 · **work_doc_mode:** embed · Run mode: `/mango:orchestrate` → plan `autorun 505 --until g2 --base main`,
  build `autorun 505 --resume --base feat/503-structural-protocol-implementers --defer docs/LESSONS.md` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/505-verify-refs-checked-items-and-runtime-names` stacked on
  `feat/503-structural-protocol-implementers@5fd9b3cc` (local, not pushed). The base moved, so Steps 0–1 ran again:
  contract `.mango/run-contract-505.txt` re-written (parses at t0, re-bound at gate2); RECONCILE t0:
  `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 4 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)`
`RECALL: 4 claim(s) surfaced | 0 by symbol | 2 by handle | 2 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 11 unresolved surfaced | 1 want-decision asked | 10 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `code_atlas/tools/verify_refs.py:21` (`DocClass`), `code_atlas/doc_refs.py:54`
(`archive` is reported, never counted), the `State` literal (`verify_refs.py:22`), the `archive` class
(`doc_refs.py:55`). Ambiguous: #416 / #643's rows and the archive folder live in Tiny Studio, which this host cannot
reach. `offset` is to be created.

Recalled (advisory): `area:verify_refs` 438-C1 (a per-reference git lookup needs a bounded, once-per-run cost) ·
`area:doc-refs` 439-C1 (the extractor counts lines as git does) · `a-new-parameter-meets-the-surface-guards` 412-C1
(`offset` meets `test_tool_surface_budget.py`) · `a-closed-vocabulary-is-checked-by-membership` 421-C1 (`runtime` joins
a closed state set).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | what evidence closes 505 while Tiny Studio is unreachable here: Scope 1's re-check (its archive folder, whether #643's rows are strong) and the milestone pass the Goal names | want (acceptance bar) | resolved by human (inbox answer — asked to weigh pros/cons and take the best; accepted the recommendation): (1) prove the three ACs on fixtures in the PR; after the merge re-run `verify_refs` on Tiny Studio for Scope 1, 505 open until those counts are recorded |
| H1 | where the literal lookup comes from | how | a bounded read: one `git grep -F` at `HEAD` for the quoted name over the files the index reads as code, on the run's history budget — the way `Resolver.symbol` already asks `gitutil.files_naming` (`doc_refs.py`). The index keeps only call-argument strings (`arg_strings`, contract v16), not assignments or keys |
| H2 | a contract bump for literals | how | none: H1 reads files, so no vocabulary changes (R3.1) |
| H3 | the history bucket's shape | how | a report-only row class `history` beside `archive` ("like `archive`", Scope 2; `doc_refs.py:54`); a file's class filter (`DocClass`) is unchanged |
| H4 | which lines are history | how | a list item line whose content opens with `[x]` or `[X]` (GFM task list item), in every doc class; the line only ("a checked task line", Goal) — a nested item carries its own box |
| H5 | where `runtime` applies | how | a symbol written as code whose verdict would be `gone` (Why: #643's rows were "listed as gone symbols"; Scope 3 "instead of `gone`") |
| H6 | what counts as a literal | how | the whole name in `"…"`, `'…'` or `` `…` `` (AC 2's `"step.end"`); never a substring of a longer string |
| H7 | how a `runtime` row reads | how | weak, never actionable or unchecked (Scope 3 "(weak)"; `ACTIONABLE_STATES`, `doc_refs.py:89`) |
| H8 | `offset` | how | rows only: `rows[offset:offset+limit]`, `truncated` = more rows past the page, a negative offset refused at entry — as `check_architecture_rules` and `check_column_defaults` page (R5.11) |
| H9 | an archive folder Tiny Studio has not configured | how | no default path in code: the Constraint forbids a hard-coded repo path (R2); `refs_archive` is the repo's setting (`doc_refs.py` `class_globs`) |
| H10 | a literal check git cannot answer in budget | how | the verdict stays as it was; the run's `history_budget_spent` already counts it (`doc_refs.py` `_git_budget`) |

**W1 — options for the maintainer** (the third anchor-evidence exclusion: 496 and 498 recorded the same class)

1. **(Recommended, 8/10)** Prove the three ACs on fixtures in the PR; after the merge, re-run `verify_refs` on Tiny
   Studio for Scope 1 (is its archive folder in `refs_archive`, are #643's rows strong, how many rows the milestone
   pass still shows) and keep 505 open until those counts are recorded here. Same answer 496 and 498 got; the code
   reasoning in the gap analysis below already says what the re-check should find.
2. **(5/10)** Fixtures alone close 505; Scope 1 is answered from the code (gap analysis) and the Tiny Studio re-check is
   dropped. Cheapest, but the Goal's "milestone pass" is never measured.
3. **(3/10)** Hold the PR until someone runs Scope 1 on Tiny Studio first. Most evidence, but blocks a fixture-proven
   change on a host this run cannot reach.

**Exposure-checker:** 1 ticket-blind dispatch, 10 found — the literal source (→ H1), a contract bump (→ H2), the bucket
shape (→ H3), every class (→ H4), continuation lines (→ H4), exact match (→ H6), presentation (→ H7), `offset`
(→ H8), the evidence bar (→ W1), an unconfigured archive folder (→ H9).

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-21 | run 505 in the 501–505 fleet, plan stage | maintainer (handover) |
| 2026-12-21 | W1: (1) prove the three ACs on fixtures in the PR; after the merge re-run `verify_refs` on Tiny Studio for Scope 1, 505 open until those counts are recorded | by human (inbox answer — asked to weigh pros/cons and take the best; accepted the recommendation) |

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Why · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=4 R=4 G=3 AC=4`

`CLARIFICATION: 11 raised | 11 self-resolved (cited: 10 by source, 1 by the human's W1 answer) | 0 for human decision`

`STRUCTURE: native`

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal + Why | "A milestone pass with `verify_refs` shows only rows someone can fix" | fewer actionable rows from history and runtime names | deferred (post-merge) by W1b |
| G2 | Goal | "Names on a checked Markdown task line (`- [x] …`) are reported as history and not counted" | H3, H4 | in scope |
| G3 | Goal | "Dotted names that the code holds only as string literals … are reported as runtime names" | H1, H5, H6 | in scope |
| R1 | Scope 1 | "Re-verify at kick-off: how a path becomes `archive` … whether they are `strong`" | from the code here (gap analysis); on Tiny Studio after the merge (W1b) | deferred (post-merge) by W1b |
| R2 | Scope 2 | "A Markdown task-list item marked done (GFM `- [x]`) puts its refs in a history bucket" | H3, H4 | in scope |
| R3 | Scope 3 | "A dotted code span … gets state `runtime` (weak) instead of `gone`" | H1, H5–H7, H10 | in scope |
| R4 | Scope 4 | "`offset` for paging past the first page of rows" | H8 | in scope |
| W1a | W1 clause 1 | "prove the three ACs on fixtures in the PR" | AC1, AC2, AC3a/b proven by authored fixtures | in scope |
| W1b | W1 clause 2 | "after the merge re-run `verify_refs` on Tiny Studio for Scope 1, 505 open until those counts are recorded" | the PR leaves 505 `in progress`; the counts land after the merge | deferred (post-merge) |
| AC1 | AC 1 | "a `- [x]` line and a `- [ ]` line naming the same gone symbol. Only the open line counts" | the open row is actionable, the checked one is `history` and not | in scope |
| AC2 | AC 2 | "Fixture code holding `\"step.end\"` as a string: the doc's `step.end` is `runtime`, not `gone`" | state `runtime`, strength weak | in scope |
| AC3a | AC 3 | "The same input gives the same export (R4.2)" | two scans of one tree export equal rows | in scope |
| AC3b | AC 3 | "A new state is added to the `State` literal and the docs in one change" | `runtime` in `State`, `ALL_STATES`, TOOLS.md, README and the generated skills | in scope |
| C1 | Constraint | "Markdown task-list syntax is a standard (GFM)" | H4 | in scope |
| C2 | Constraint | "No repo path is hard-coded (R2)" | H9 | in scope |
| C3 | Constraint | "Comments ≤ 3 lines" | R7.5 | in scope |
| C4 | Rulebook (R7.2) | "record the task's token spend" | ledger rows | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | only the open line counts | `actionable_total == 1`; the `- [x]` row has class `history`, `actionable` False | falsifiable |
| AC2 | `runtime`, not `gone` | the `step.end` row: state `runtime`, strength `weak`; `gone` on the base code | falsifiable |
| AC3a | same export | two scans' export rows are equal | falsifiable |
| AC3b | one change | `set(get_args(State)) == set(ALL_STATES)` holds with `runtime`; the docs name it | falsifiable |

### Gap analysis

- **History.** `extract` (`doc_refs.py`) keeps a line's `context` (`list_item`) but not its task box, and a row's class
  is its file's (`_rows`). Nothing marks a checked item, so its refs count as their file's class.
- **Archive (Scope 1).** A file is `archive` only when `refs_archive` names it: the default archive globs are empty
  (`DEFAULT_GLOBS`, `class_globs`), and `classify` tries `archive` first. A Tiny Studio archive folder lands there only
  if its `.code-atlas.toml` names it — not checkable here (W1).
- **Strength of #643's rows (Scope 1).** `strength()` makes a symbol in a code span strong unless `matched_by` is
  `member_name` (a lowercase head that only values or callables match). A `gone` dotted name reaches the page through
  `_member` → `missing_on_live_container`: the head matched a live module or class, and git saw the tail in its file.
  A literal `"step.end"` in that file is enough for `git log -S end` to see it — so a name held only as a string reads
  `gone`, strong. Whether Tiny Studio's rows took this path is W1's re-check.
- **Runtime.** No state says "the code holds it as data". 457 made a callable head `unknown`
  (`container_is_callable`); a module or class head still yields `gone`.
- **Paging.** `summarize` cuts `kept[:limit]`; past the first page a caller has no way in.

code graph: find_callers code_atlas.doc_refs.summarize — `code_atlas/doc_refs.py:1187` (1 RESOLVED; `authoritative: false`, 31 unlinked same-name sites) · grep adds `code_atlas/query.py:274`, `code_atlas/tools/verify_refs.py:70`.
code graph: find_callers code_atlas.doc_refs.extract — `code_atlas/doc_refs.py:992` (`_rows`), the only caller.

`BASELINE: green — 107 passed across the 8 verify_refs test files (Docker)`

Re-captured on the stack base the build is cut from (plan stage: the same 107 at `main@dca136a4`):

```
$ docker run --rm code-atlas-test-505-pre pytest -q -p no:cacheprovider tests/test_verify_refs.py tests/test_verify_refs_actionable.py tests/test_verify_refs_callable_container.py tests/test_verify_refs_declared_type.py tests/test_verify_refs_file_suffix.py tests/test_verify_refs_memory_links.py tests/test_verify_refs_planned.py tests/test_verify_refs_surfaces.py
107 passed in 8.39s
Ran at 5fd9b3cc8daac74bc87db5dec6504ef21ee44f2e (pre-change)
```

`TRACK: backend — 0/15 touched files under UI paths`

`RULE SECTIONS: 9 applicable — 7 by change-type | 2 by recalled handle — R1.1 (change-type: core code) ✅ the task box and the quoted name are read the same for every language, R2.2 (change-type: doc corpus rules) ✅ no repo path or name in code (H9), R4.2 (change-type: new output) ✅ AC3a export equality, R5.6 (change-type: new state) ✅ runtime is never ok and a budget miss keeps the verdict (H10), R5.11 (change-type: new parameter) ✅ a negative offset refused at entry, R9.2 (change-type: subprocess argument from a doc) ✅ the name reaches git grep through gitutil after -e, R9.4 (change-type: tool surface) ✅ a CHANGELOG line, R6.5 (recalled handle: a-new-parameter-meets-the-surface-guards) ✅ the proving test fails on the base code, R3.1 (recalled handle: a-closed-vocabulary-is-checked-by-membership) N/A because runtime is a verify_refs row state, not contract vocabulary`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `doc_refs.extract`: a list item line whose content opens with `[x]`/`[X]` marks its mentions `done`.
2. `doc_refs._rows`: a `done` mention's row takes class `history` — reported, never counted, never actionable or
   unchecked, like `archive`; `REPORT_ONLY = (archive, history)` replaces the two `!= ARCHIVE` tests.
3. `Resolver.symbol`: a symbol verdict `gone` asks `gitutil.files_holding` for the quoted name at `HEAD`; a code file
   holding it turns the verdict into `runtime` (`string_literal`, the file count), weak.
4. `summarize(offset=…)` and the tool's `offset` page the rows; `truncated` says rows remain past the page.
5. `runtime` joins `STATES`, the `State` literal, TOOLS.md, README and `gen_skill.py` (its three outputs regenerated).

### Rejected alternatives

- (a) Literals in the index: only call arguments are stored (`arg_strings`); keys and assignments would need a contract
  bump (R3.1) and every adapter.
- (b) `history` as a doc class filter value: a file is not history, a line is; the file filter keeps its meaning.
- (c) A planned-style marker string for done items: GFM already marks them, and a marker needs per-repo config.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| `git grep -F` with several `-e` matches any of them | verified | git-grep(1): `-e` patterns are OR-ed |
| a module or class head with a literal in its file reads `gone` on the base code | novel-untested | the proving test's base run must show `gone` (R6.5) |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | done mentions, `history` class, `runtime` state, `offset` in `summarize`, markdown table | `code_atlas/doc_refs.py` | `query.py --verify-refs`, the tool, `store_summary` (counted classes only) | G2 G3 R2 R3 R4 AC1 AC2 AC3a | 1/1 |
| 2 | `files_holding` | `code_atlas/gitutil.py` | git spawns (R9.2) | R3 AC2 | 1/1 |
| 3 | `State` literal, `offset` parameter | `code_atlas/tools/verify_refs.py` | tool schema | R4 AC3b | 1/1 |
| 4 | proving tests | `tests/test_verify_refs_history_runtime.py` | none | AC1 AC2 AC3a AC3b R4 | 1/1 |
| 5 | snapshot gains the `runtime` column | `tests/fixtures/verify_refs/planned_unconfigured.json` | `test_verify_refs_planned.py` | AC3b | 1/1 |
| 6 | regenerated schema | `tests/fixtures/tool_manifest.json` | `test_tool_manifest.py` | R4 AC3b | 1/1 |
| 7 | surface cap + the measured delta (at 26,190 of 26,190 today) | `tests/test_tool_surface_budget.py` | none | R4 AC3b | 1/1 |
| 8 | states, history, `offset` | `docs/TOOLS.md` | `test_doc_size_budget.py` | AC3b | 1/1 |
| 9 | states | `README.md` | none | AC3b | 1/1 |
| 10 | states in the brief source | `scripts/gen_skill.py` | its three outputs | AC3b | 1/1 |
| 11 | regenerated brief | `contrib/agent-brief.md` | `test_claude_code_plugin.py` | AC3b | 1/1 |
| 12 | regenerated skill | `contrib/skill/SKILL.md` | same | AC3b | 1/1 |
| 13 | regenerated plugin skill | `contrib/claude-code/plugin/skills/code-atlas/SKILL.md` | same | AC3b | 1/1 |
| 14 | tool-surface line (R9.4) | `CHANGELOG.md` | none | R4 AC3b | 1/1 |
| 15 | working doc, frontmatter | `docs/tasks/505_verify-refs-checked-items-and-runtime-names.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |
| 16 | BACKLOG row | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |
| 17 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-new-parameter-meets-the-surface-guards`: `grep -n '"offset"' tests/test_agent_brief_usage_completeness.py` →
  `23: "offset": "paging; same as limit",` (waived); the surface measured with `json.dumps` over `list_tools()` →
  `26190 26190` (total, cap) → item 7; `tests/fixtures/tool_manifest.json` holds the schema → item 6.
- `a-closed-vocabulary-is-checked-by-membership`: `grep -n "ALL_STATES\|verify_refs.State" tests/` →
  `test_verify_refs_planned.py:121: assert set(get_args(verify_refs.State)) == set(doc_refs.ALL_STATES)` — the
  membership guard `runtime` must pass; `planned_unconfigured.json` pins the state columns → item 5.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 checked line | extract → rows → summary | `test_a_checked_line_is_history_and_only_the_open_line_counts` | authored (Python adapter, real indexer) | ✅ |
| AC2 runtime | resolver + git at HEAD | `test_a_dotted_name_held_as_a_string_is_runtime` | authored (Python adapter, two commits) | ✅ |
| AC3a export | scan → export | `test_the_same_input_gives_the_same_export` | authored | ✅ |
| AC3b states | literal + docs | `test_runtime_is_named_by_every_surface` | n/a | ✅ |
| R4 offset | tool entry | `test_offset_pages_past_the_first_page`, `test_a_negative_offset_is_refused` | authored | ✅ |
| R1 / G1 on Tiny Studio | a real repo | the `verify_refs` re-run after the merge (W1b) | Tiny Studio | ✅ (post-merge by W1) |

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 1 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

| Excluded row | Class | Why | Approved | expiry: | seen: |
|---|---|---|---|---|---|
| R1 / G1 on Tiny Studio | anchor-host data | Tiny Studio is not on this host | maintainer, W1 (2026-12-21) — third occurrence escalated, discharged by the answer | `grep -c '^status: done' docs/tasks/505_*.md` prints 1 | 496, 498 |

### Proving test

```
bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_verify_refs_history_runtime.py
```

**Regression guards:** `test_the_same_input_gives_the_same_export` (determinism holds at base by design).

### Rollback

Revert the squash commit: no stored data, no contract or schema change. One repo (`app`).

`SCOPE: M` (3 code files, 4 test files, 9 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun (`check_lines.py --phase design` exit 0; contract bound at gate2)

## Phase 3 — Execute

- Branch: `feat/505-verify-refs-checked-items-and-runtime-names`, cut from `main@dca136a4` for the plan, re-cut on
  `feat/503-structural-protocol-implementers@5fd9b3cc` for the build (stacked; 503's PR #262 merges first).
- Commits (logical units; no AI co-author trailer): `b2fd6477` working doc through design · `35d685bb` feat (code,
  proving tests, golden, manifest, surface cap) · `d87228f9` docs (TOOLS, README, generated skills, CHANGELOG) ·
  `c72a02e0` style (the fence line back as it was; the code-span call wrapped like the link call).
- Implementer: dispatched (not high-stakes: no path in `high_stakes_paths`, no auth / data access / schema).
- Proving test added: `tests/test_verify_refs_history_runtime.py` (6 tests, the Verification plan's names).
- **Verification sweep — BOTH axes.** *File axis:* zero stray references ✅ (`ruff check code_atlas tests scripts`
  clean; mypy on the touched files clean — its 2 errors are in the untouched `tests/test_verify_refs.py:202`) ·
  diff ⊆ approved list ✅ (14 code/doc files = rows 1–14; rows 15–17 are this doc, BACKLOG and the ledger) · each hunk
  maps to a row ✅. *Behaviour axis:* Approach 1 (done mentions) implemented-as-approved · Approach 2 (`history`,
  `REPORT_ONLY`) implemented-as-approved, plus `ROW_CLASSES` (D1) · Approach 3 (`runtime` in `Resolver.symbol`)
  implemented-as-approved, as a wrapper over the old body (`_symbol`) · Approach 4 (`offset`) implemented-as-approved
  in `summarize`, `doc_refs.verify_refs` and the tool; not on the `query.py --verify-refs` CLI (not in the list) ·
  Approach 5 (`runtime` on every surface) implemented-as-approved.
- **Design-conformance deviations:**

  | Approved Gate-2 bullet | What was implemented instead | `path:line` | Surfaced to review |
  |------------------------|------------------------------|-------------|--------------------|
  | Approach 2: `REPORT_ONLY` replaces the two `!= ARCHIVE` tests | D1: also `ROW_CLASSES = (*CLASSES, HISTORY)` for the row sort, `by_class`, `diff_exports` and the markdown table, and `store_summary` skips a class it does not count (a `history` row would raise `KeyError`); `CLASSES` and the `--class` filter unchanged | `code_atlas/doc_refs.py:59`, `code_atlas/doc_refs.py:1727` | yes |
  | Approach 4: `offset` on the tool | D2: `query.py --verify-refs` gains no `--offset` (its file is not in the change list) | `code_atlas/doc_refs.py:1217` | yes |
  | AC2 fixture | D3: `step` is a class in `step.py` — the base reads `gone` only when the head is a live class or module that git saw the tail in; a plain module read `unknown` there | `tests/test_verify_refs_history_runtime.py:25` | yes |

- **Empirical output.**

  Fails without the change — `git archive 5fd9b3cc` plus only the new test file, built as its own image:

  Ran at 5fd9b3cc8daac74bc87db5dec6504ef21ee44f2e (pre-change)

  ```
  $ docker run --rm code-atlas-test-505-pre pytest -q -p no:cacheprovider tests/test_verify_refs_history_runtime.py
  FAILED ...::test_a_checked_line_is_history_and_only_the_open_line_counts
  FAILED ...::test_a_dotted_name_held_as_a_string_is_runtime
  FAILED ...::test_runtime_is_named_by_every_surface
  FAILED ...::test_offset_pages_past_the_first_page
  FAILED ...::test_a_negative_offset_is_refused
  5 failed, 1 passed
  ```

  On the base the `step.end` row is `('gone', 'strong', True)` and the `- [x]` row is class `instruction`,
  actionable. The one pass is the regression guard `test_the_same_input_gives_the_same_export`.

  After — the image built from the clean worktree at HEAD:

  Ran at c72a02e00c00430afcfc254ec6191243a51a88f3

  ```
  $ docker build -q -f docker/Dockerfile -t code-atlas-test-505 . && docker run --rm code-atlas-test-505 pytest -q -p no:cacheprovider tests/test_verify_refs_history_runtime.py tests/test_verify_refs.py tests/test_verify_refs_actionable.py tests/test_verify_refs_callable_container.py tests/test_verify_refs_declared_type.py tests/test_verify_refs_file_suffix.py tests/test_verify_refs_memory_links.py tests/test_verify_refs_planned.py tests/test_verify_refs_surfaces.py tests/test_tool_manifest.py tests/test_tool_surface_budget.py
  129 passed in 12.04s
  ```

  Surface (`test_tool_surface_budget.py`'s formula): 26,190 → 26,246 (+56); the cap moves by the same 56.

- **Golden/snapshot change:** intentional — `tests/fixtures/verify_refs/planned_unconfigured.json` gains only the
  `runtime` column (header, count row, `"runtime": 0`, the states list); traces to change-list row 5 (AC3b); for
  ratification at Gate 4.
- **Design-invalidation / re-gate:** none.
