---
id: 501
slug: miss-amid-drift-reads-drifted-files
title: "A miss while the index is behind searches the drifted files before it answers index_behind"
phase: 2
milestone: Verification
status: in-progress
depends_on: [483]
---

> From Round 5 (the Python/TS anchor, 2026-12-06..12-20).

## Goal

When a name is not in the built graph and indexed files have drifted, the tool parses the drifted
files on demand and answers from them. It labels those rows as read from the working tree.
`index_behind` with no rows remains only for a drift the tool cannot read.

## Why

- **Round 5 phase 2:** 49 `index_behind` answers out of 1,158 code-atlas calls: `search_symbol` 43,
  `find_callers` 5, `find_references` 1. Phase 1 had 26. That is about one call in 24.
- 68 phase-2 PRs (theme A) name the index being behind. In one, a `search_symbol` with a
  `path_prefix` came back empty, so the agent grepped. In another, a helper in a small file came
  back `index_behind`.
- **Today (to re-verify at kick-off):**
  - a miss with drift and no checkable subject becomes `index_behind` + `last_commit`
    (`code_atlas/tools/freshness.py:202`, `search_symbol.py:641`);
  - drifted rows that did match are already answered and flagged (`search_symbol.py:595`);
  - the worktree overlay already parses changed files per call without storing them
    (`code_atlas/overlay.py:45`).

## Scope / Deliverables

1. Measure, from the step-3 fixtures and the PHP anchor: how many files drift in a typical
   `index_behind` miss, and what parsing them costs.
2. On a miss amid drift, parse the drifted indexed files (git diff since `last_commit`, plus
   untracked files) within a stated budget and search their nodes. Reuse the overlay's parse path;
   do not build a second one.
3. Rows from those files carry the overlay's label and the HEURISTIC tier. Over budget, the answer
   stays `index_behind` and says how many files it did not read.

## Acceptance criteria

- Fixture: build, then add a function to an indexed file and leave more files drifted than the
  subject check repairs. `search_symbol` for the new name returns it, labelled.
- Over budget: `index_behind` with the unread-file count, as today plus one field.
- Same input, same rows (R4.2). Nothing is written to `graph.db`.
- Phase-2-style transcripts show `index_behind` below 1% of calls (measured in Round 7).

## Constraint

- Store access stays in `store.py` (R1.4). No language branch (R1.1). Comments ≤ 3 lines (R7.5).

MANGO WORKING DOC (below this line is NOT part of the raw ticket)

## Session status

- **Last updated:** 2026-12-22
- **Current phase:** finalise
- **Next action:** [#267](https://github.com/cuongdinhngo/code-atlas/pull/267) merged 2026-12-22; Round 7 (W1); the PHP anchor re-run is recorded under R1
- **Blocked on:** none
- **Gate 2 status:** cleared — 2026-12-21, autorun (`check_lines.py --phase design` exit 0; `HANDLES` u = 0; `EXCLUSIONS` e == n; contract bound at gate2)
- **KEY:** 501 · **work_doc_mode:** embed · Run mode: `/mango:orchestrate` ticket-runner, `/mango:autorun 501 --until g2 --base main --defer docs/LESSONS.md` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Base `main@a2c9d1ad` (planned on `dca136a4`); branch `feat/501-miss-amid-drift-reads-drifted-files`. Contract `.mango/run-contract-501.txt` (parses at
  t0); RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`; `TEST_CMD` and `CHANGED_PATHS` bound at Gate 2 (`validate --phase gate2` parses).
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 5 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)`
`RECALL: 4 claim(s) surfaced | 0 by symbol | 2 by handle | 2 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 8 unresolved surfaced | 2 want-decision asked | 6 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `code_atlas/tools/freshness.py` (`finalize_subject_checked_miss`, the
`index_behind` + `last_commit` miss), `code_atlas/tools/search_symbol.py` (`_mark_source_stale`, the empty
`index_behind` payload in `_single_payload`), `code_atlas/overlay.py` (`Overlay`, `OVERLAY_PARSE_CAP`), task 483.
Ambiguous: "the step-3 fixtures" (Scope 1) names no path; no fixture set by that name exists in 483 or this ticket.

| # | Claim (id) | Type | Matched by | Relevant here? |
|---|---|---|---|---|
| 1 | 389-C1 | 5 | area: freshness / shared index across checkouts | the overlay's per-file hash compare (`Overlay.changes`) is the drift test to reuse |
| 2 | 398 (test harness / git worktrees) | 5 | area: test harness / git worktrees (verified-at 2026-10-17) | this run is in a worktree: tests that spawn an adapter need `CA_*_CMD` unset |
| 3 | 459-C1 | 2 | handle: `ask-the-cheap-answer-before-the-costly-one` | the on-demand parse runs only after the graph and the subject check missed |
| 4 | 457-C2 | 2 | handle: `a-named-value-in-the-ticket-is-the-bar` | Scope 3 names "the overlay's label" and "the HEURISTIC tier": ship those, not equivalents |

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | what evidence closes 501: Scope 1 measures "from the step-3 fixtures and the PHP anchor", the anchor's index lives on its host, and AC 4 is "measured in Round 7" | want (acceptance bar) | resolved by human (inbox answer — accepted the recommendation): (a) prove it in the PR on fixtures; re-run on the PHP anchor after merge; 501 stays open until those numbers and Round 7 land |
| W2 | the parse budget: how many drifted files (or how long) one miss may read before it answers `index_behind` with the unread count | want (threshold) | resolved by human (inbox answer — accepted the recommendation): (a) reuse the overlay's cap, 25 files per call (`OVERLAY_PARSE_CAP`, `overlay.py:38`) |
| H1 | which files are "drifted" | how | the overlay's set: `git diff` since the built commit plus untracked, filtered by `indexable` to indexed suffixes (`overlay.py:3-6`, `overlay.py:165`); a deleted file parses to no rows and costs no parse (`overlay.py` `Overlay.parsed`) |
| H2 | which tools get the fallback | how | `search_symbol` only: Scope 2 "search their nodes", AC 1 names `search_symbol`; it is 43 of the 49 `index_behind` answers (Why), so 6/1,158 = 0.5% remain, under AC 4's 1% |
| H3 | the row label and tier | how | Scope 3: the overlay's label (`OVERLAY_FIELD` = `"overlay"`, `OVERLAY_WORKTREE` = `"worktree"`, `ref_check.py:36-37`) and `HEURISTIC` (`contract.py` `CONFIDENCE_TIERS`) |
| H4 | rows found while some drifted files stay unread | how | answer the rows, labelled, plus the unread count: Goal "`index_behind` with no rows remains only for a drift the tool cannot read"; the overlay's `overlay_truncated` precedent (`overlay.py:34`) |
| H5 | a name present in the graph whose rows drifted (`index_behind_subject_changed` / `_removed`) | how | out of scope: Goal "When a name is not in the built graph" |
| H6 | writes and determinism | how | nothing stored: the overlay parses "on demand and never written (R1.4)" (`overlay.py:1-6`); rows sorted (R4.2) |

**Open questions for the maintainer (verbatim, want-language):**

- **W1 — what proves 501 is done?** The PHP anchor is not on this host, and the 1% target is read in Round 7.
  (a) *Recommended:* prove it in the PR on fixtures (Scope 1's drift count and parse cost measured on fixtures), re-run
  the measurement on the PHP anchor after the merge, and keep 501 open until those numbers and Round 7 land — the
  same bar 498 took (498 W1, 2026-12-20). (b) Measure on the PHP anchor before any code is written: Scope 1 then
  waits for the anchor host. (c) Fixtures only; the anchor and Round 7 are not part of 501.
- **W2 — how much may one miss read?** (a) *Recommended:* the overlay's existing cap, 25 files per call
  (`OVERLAY_PARSE_CAP`, `overlay.py:38`) — Scope 2 says reuse the overlay's parse path, and one number keeps both
  paths alike. (b) A separate, smaller cap for a miss (for example 10 files). (c) A time budget instead of a file count.

**Exposure-checker:** 1 ticket-blind dispatch, 5 found — the budget value (→ W2), the drifted-file set (→ H1), which
tools (→ H2, H5), the result shape on a partial read (→ H3, H4), the closing evidence (→ W1).

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-21 | W1, W2 raised; run parked before Gate 1 | autorun (ticket-runner) |
| 2026-12-21 | W1: (a) prove it in the PR on fixtures; re-run on the PHP anchor after merge; 501 stays open until those numbers and Round 7 land | by human (inbox answer — accepted the recommendation) |
| 2026-12-21 | W2: (a) reuse the overlay's cap, 25 files per call (`OVERLAY_PARSE_CAP`, `overlay.py:38`) | by human (inbox answer — accepted the recommendation) |

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Why · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=3 R=3 G=1 AC=4`

`PREMISE: 5 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 4 claim(s) surfaced | 0 by symbol | 2 by handle | 2 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)

`CLARIFICATION: 8 raised | 8 self-resolved (cited) | 0 for human decision`

(H1–H6 cite code; W1 and W2 cite the human's inbox answer in the decision log — the run parked on them at `j = 2`.)

`STRUCTURE: native`

`TRACK: backend — 0/4 touched files under UI paths`

`SCOPE: M` · `TIER: full`

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "parses the drifted files on demand and answers from them … `index_behind` with no rows remains only for a drift the tool cannot read" | a fully-read miss answers `no_matches`; only an unread drifted file keeps `index_behind` | today a miss amid >1 drift returns `index_behind` without reading (`search_symbol.py:442-444`, `freshness.py:171-175`) | open |
| R1 | Scope 1 | "Measure … how many files drift in a typical `index_behind` miss, and what parsing them costs" | per W1 (a): on fixtures in the PR; the PHP anchor after merge | no measurement exists | open |
| R2 | Scope 2 | "parse the drifted indexed files (git diff since `last_commit`, plus untracked files) within a stated budget … Reuse the overlay's parse path" | `dirty_indexed_paths` set, read through `Overlay.parsed` under `OVERLAY_PARSE_CAP` = 25 (W2 a) | `overlay.py:58-80`, `freshness.py:220-240` | open |
| R3 | Scope 3 | "carry the overlay's label and the HEURISTIC tier. Over budget, the answer stays `index_behind` and says how many files it did not read" | `overlay: worktree` via `Overlay.label`, rows `confidence_tier: HEURISTIC`, one new count field | `overlay.py:126-139`, `overlay.py:157` | open |
| AC1 | AC | "`search_symbol` for the new name returns it, labelled" | fixture with ≥ 2 drifted files (> `READ_THROUGH_CAP` = 1) | `freshness.py` `READ_THROUGH_CAP` | open |
| AC2 | AC | "`index_behind` with the unread-file count, as today plus one field" | payload keys = today's ∪ {one unread-count field} | `search_symbol.py:613-617` | open |
| AC3 | AC | "Same input, same rows (R4.2). Nothing is written to `graph.db`." | two calls give equal payloads; `files`/`nodes` rows unchanged | `overlay.py:1-6` | open |
| AC4 | AC | "`index_behind` below 1% of calls (measured in Round 7)" | manual-check exclusion (below) | — | excluded (manual) |
| C1 | Constraint | "Store access stays in `store.py` (R1.4)" | no SQL outside `store.py` | — | open |
| C2 | Constraint | "No language branch (R1.1)" | no language test in the new path | — | open |
| C3 | Constraint | "Comments ≤ 3 lines (R7.5)" | every new comment ≤ 3 lines | — | open |

**AC validation.** AC1 falsifiable (row present, labelled). AC2 falsifiable (key-set diff = 1). AC3 falsifiable
(payload equality; DB rows snapshot). AC4: recomputed from Why — `search_symbol` is 43/49, so the residue is
6/1,158 = 0.52% (< 1%) if every `search_symbol` miss is read; the value is only observable in Round 7 transcripts,
so it is a **manual-check exclusion**: `expiry: the Round 7 tally of index_behind/total calls is recorded in this
task file` · `seen: 1`.

**Inventory.** "Nothing is written to `graph.db`" — N = 1 (the one new read path). No "for each of N" requirement.

**Gap analysis (enhancement).** Current: `_search_one` returns `REASON_INDEX_BEHIND`, empty, when the guard
reports `stale` on a miss (`search_symbol.py:442-444`); the guard refuses to spend its 1-file budget when > 1
file drifted (`freshness.py:171-175`). Target: on that miss in the index checkout, read the drifted set through
an `Overlay` and search its nodes — the same reading `_overlay_hits` (`search_symbol.py:516-560`) does for
another checkout.

code graph: find_callers code_atlas.tools.search_symbol._overlay_hits — `code_atlas/tools/search_symbol.py:201` (`create::search_symbol`)
code graph: find_callers code_atlas.tools.freshness.dirty_indexed_paths — `code_atlas/query.py:373`, `code_atlas/query.py:241`, `code_atlas/tools/freshness.py:160`, `code_atlas/tools/freshness.py:298`, `code_atlas/tools/get_index_status.py:513`, 2 tests
code graph: find_callers code_atlas.tools.freshness.finalize_subject_checked_miss — 5 callers (`find_callers`, `find_implementations`, `find_references`, `find_view_data`, `read_symbol`); untouched (H2, H5)

**Blast radius.** `search_symbol` only (single and sweep). Tests pinning today's empty `index_behind` on a
fully-readable miss (behaviour the Goal changes): `tests/test_behind_index_serves.py:153`,
`tests/test_ensure_miss_subject_not_count.py:85`, `tests/test_freshness_cannot_find_what_is_not_indexed.py:171`,
`tests/test_batched_subject_sweep.py:337` (that one drifts an unparseable file, so it should hold). Doc:
`docs/TOOLS.md:219-223`, `:1070-1073`. Repos: `app` only.

`RULE SECTIONS: 9 applicable — 9 by change-type | 0 by recalled handle — §1 (change-type: core tool) ✅ the parse goes through Overlay and parse_files with no SQL added (rule 1.4) and reuses _overlay_hits rather than a second reader (rule 1.8) with no language test (rule 1.1), §2 (change-type: adapter) N/A because no adapter changes, §3 (change-type: contract) N/A because no node or edge vocabulary or qname changes and HEURISTIC is already a CONFIDENCE_TIERS value, §4 (change-type: core tool) ✅ the drifted set and parse batches are sorted (rule 4.2) and nothing calls the network (rule 4.1), §5 (change-type: tool payload) ✅ a fully-read miss says no_matches only when every drifted file under path_prefix was read (rule 5.6) and the unread count is an integer field (rule 5.4), §6 (change-type: behaviour) ✅ a proving test observed failing on the base (rules 6.1 and 6.5) whose child env strips CA_* (rule 6.10), §7 (change-type: any) ✅ ledger rows (rule 7.2) and comments of 3 lines or fewer (rule 7.5) and TOOLS.md lines replaced not appended (rule 7.6), §8 (change-type: deps) N/A because no dependency is added, §9 (change-type: subprocess) ✅ paths come from git and pass indexable before the existing parse_files launch (rules 9.1 and 9.2)`

`BASELINE: green — the 7 existing test files on the change's path, re-captured on the build base; the full suite was not re-run there (it passed in 505's PR, whose merge is this base)`

Ran at a2c9d1adac4f3f880d15f6ff6a481fced0a369ef (pre-change) — image built from a clean clone:

```
$ docker run --rm code-atlas-test-501-pre pytest -q -p no:cacheprovider tests/test_behind_index_serves.py tests/test_ensure_miss_subject_not_count.py tests/test_freshness_cannot_find_what_is_not_indexed.py tests/test_batched_subject_sweep.py tests/test_worktree_overlay.py tests/test_serve_behind_labelled_reads.py tests/test_nav_reason_codes.py
71 passed in 16.16s
```

## Phase 2 — design

### Approach

When `search_symbol` (single or sweep) ends a subject as an empty `index_behind` on the first page, and the
caller is in the index checkout (no worktree overlay), build one `Overlay` per call over the index checkout's
drifted set — the same set `active_overlay` computes for a worktree: `git diff --no-renames <last_commit>` plus
untracked, filtered by `indexable` — and run that subject through the existing `_overlay_hits`. Then:

- rows found → `reason: ok`, each row `confidence_tier: HEURISTIC`, the answer labelled by `Overlay.label`
  (`overlay: worktree`, `overlay_root`, `answered_about_ref: null`); any drifted file left unread adds
  `drifted_files_unread: <n>` (H4);
- no rows, every drifted file under `path_prefix` read → `reason: no_matches`, labelled (G1);
- no rows, some unread (over the 25-file cap, or the adapter failed) → today's `index_behind` payload plus
  `drifted_files_unread: <n>` and nothing else — no label, since the worktree did not decide it (AC2).

`active_overlay`'s set computation moves into one helper both callers use (R1.8). Nothing is stored (H6).

**Rejected alternatives.**

- *Raise `READ_THROUGH_CAP` so the guard repairs more files* — the repair writes `graph.db` (`reparse_file`),
  which AC3 forbids, and 246 measured why the cap is 1.
- *A second parse path in `freshness.py`* — Scope 2 says reuse the overlay's; two readers drift (R1.8).
- *Apply it to `find_callers`/`find_references` too* — H2: out of scope; their miss names no file to read.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| `Overlay.parsed` reads at most `OVERLAY_PARSE_CAP` files per instance and returns `None` past it | verified | `overlay.py:62-66` (`room <= 0` → `truncated`, `None`) |
| `parse_files` returns `None` for a path no adapter owns, never raises | verified | `indexer.py:859-881` |
| `_overlay_hits` with an empty `hits.results` reads no `GraphStore` | verified | `overlay.changes` runs only per kept row (`search_symbol.py:525-531`) |
| `ls_untracked` honours `.gitignore`, so `.code-atlas/graph.db` never enters | verified | `indexable` drops it on suffix regardless (`overlay.py:165`) |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | extract the drifted-set helper; `index_overlay(config, store)` for the index checkout | `code_atlas/overlay.py` | `active_overlay` callers: every overlay-aware tool (`test_worktree_overlay.py`) | R2 C1 C2 | 1/1 |
| 2 | read the drift on an empty `index_behind` miss; tier, label, `drifted_files_unread` | `code_atlas/tools/search_symbol.py` | single + sweep payloads; `tool_manifest.json` only if the docstring moves (it does not) | G1 R3 AC1 AC2 AC3 | 1/1 |
| 3 | proving tests | `tests/test_miss_amid_drift_reads_drifted_files.py` | none | G1 AC1 AC2 AC3 | 1/1 |
| 3a | a fully-readable miss now says `no_matches` (G1) | `tests/test_behind_index_serves.py` | none | G1 | 1/1 |
| 3b | same | `tests/test_ensure_miss_subject_not_count.py` | none | G1 | 1/1 |
| 3c | same | `tests/test_freshness_cannot_find_what_is_not_indexed.py` | none | G1 | 1/1 |
| 4 | the miss sentence replaced, not appended (R7.6) | `docs/TOOLS.md` | `test_doc_size_budget.py` | G1 R3 | 1/1 |
| 5 | working doc, frontmatter, R1 measurement | `docs/tasks/501_miss-amid-drift-reads-drifted-files.md` | `test_backlog_bookkeeping.py` | R1 | 1/1 |
| 6 | BACKLOG row | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | R1 | 1/1 |
| 7 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R1 | 1/1 |

Test blast-radius trace, `Ran at a2c9d1adac4f3f880d15f6ff6a481fced0a369ef (pre-change)`:

```
$ grep -rln "index_behind\|REASON_INDEX_BEHIND" tests
tests/fixtures/tool_manifest.json
tests/test_actionable_stale_warnings.py
tests/test_batched_subject_sweep.py
tests/test_behind_index_serves.py
tests/test_ensure_miss_subject_not_count.py
tests/test_freshness_cannot_find_what_is_not_indexed.py
tests/test_index_status_summary.py
tests/test_nav_reason_codes.py
tests/test_reads_during_a_refresh.py
tests/test_serve_behind_labelled_reads.py
```

Of these, only `search_symbol` misses amid drift change: `test_behind_index_serves.py:153`,
`test_ensure_miss_subject_not_count.py:85`, `test_freshness_cannot_find_what_is_not_indexed.py:171` (3a–3c).
`test_batched_subject_sweep.py:337` seeds a store with no `last_commit`, so `index_overlay` is `None` and it
holds; the rest assert `find_callers`/`read_symbol`/`get_index_status` reasons, untouched (H2).

`HANDLES: 2 recalled | 0 traced (command + result) | 2 does not apply (reason) | 0 unanswered`

- `ask-the-cheap-answer-before-the-costly-one` — does not apply because the change adds no shared symbol, module
  or threaded value: the read runs after the graph and the guard already missed (its order is the handle's point,
  kept by construction).
- `a-named-value-in-the-ticket-is-the-bar` — does not apply because the change adds no shared vocabulary, core
  module or threaded value; the named values ("the overlay's label", "the HEURISTIC tier") are shipped verbatim
  and proven by AC1's test.

### Rule compliance

R1.4: no SQL added; the parse is `parse_files` via `Overlay`. R1.8: one drifted-set helper, one `_overlay_hits`.
R1.1: no language test. R4.2: drifted set and batches sorted; AC3 test calls twice. R5.6: `no_matches` only
when every drifted file under `path_prefix` was read. R7.5: comments ≤ 3 lines. R6.10: tests strip `CA_*`.
R9.1/R9.2: paths come from git, pass `indexable`, launch through the existing `parse_files`.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 new name in a drifted file | integration (git + adapter + tool) | `test_a_miss_amid_drift_finds_a_new_name_in_a_drifted_file` | n/a | ✅ |
| G1 fully-read miss | integration | `test_a_miss_that_read_every_drifted_file_says_no_matches` | n/a | ✅ |
| AC2 over budget | integration | `test_over_the_cap_the_miss_stays_index_behind_and_counts_the_unread` | n/a | ✅ |
| AC3 same rows, nothing written | integration | `test_the_drift_read_is_repeatable_and_writes_nothing` | n/a | ✅ |
| H4 rows plus unread | integration | `test_rows_found_while_some_files_stay_unread_carry_the_count` | n/a | ✅ |
| R1 drift count + parse cost | runtime | fixture measurement pasted in Phase 3 | n/a | ✅ |
| R1 on the PHP anchor | runtime | excluded (W1) | — | ❌ excluded |
| AC4 below 1% | runtime (transcripts) | excluded (manual check) | — | ❌ excluded |

| Excluded row | Class | Why | Approved | expiry: | seen: |
|---|---|---|---|---|---|
| R1 anchor re-run | anchor-host data | the anchor's index lives on its host | maintainer, W1 (2026-12-21) | `grep -c '^status: done' docs/tasks/501_*.md` prints 1 | 491, 496, 498, 501 |
| AC4 Round 7 tally | next-round transcript tally | Round 7 has not run | maintainer, W1 (2026-12-21) | `grep -c '^status: done' docs/tasks/501_*.md` prints 1 | 501 |

The anchor-host class is at its fourth sighting: it was escalated as W1, a named open item, and the maintainer
answered it (decision log, 2026-12-21) — recorded, not silently re-recorded.

`EXCLUSIONS: 2 recorded | 2 with a checkable expiry | 1 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
docker run --rm code-atlas-test-501 pytest -q -p no:cacheprovider tests/test_miss_amid_drift_reads_drifted_files.py
```

(the image built from a clean clone of the branch; `scripts/docker-test.sh` tags a shared `code-atlas-test`, which parallel
fleet worktrees would overwrite.)

**Regression guards:** none

### Gate 2

Closed on artifacts (autorun): `HANDLES: 2 recalled | 0 traced | 2 does not apply | 0 unanswered`; verification plan
has no `❌` outside the two recorded exclusions, each with a checkable `expiry:`; proving test named. Decision log:
2026-12-21 Gate 2 cleared — by autorun on artifacts (orchestrate plan stage).

### Rollback and porting

Revert the PR's commits; nothing is stored, so no index needs rebuilding. One repo (`app`); no port.

SCOPE: M (re-affirmed: 2 code files, 4 test files, 4 docs).

### Cost ledger

| Phase | Dispatch | Tokens | Note |
|---|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 60,503 (subagent tokens as the host reports them; fresh split unmeasured) | 5 decisions → W1, W2, H1–H5 |
| analysis, design | none (no subagent dispatched) | 0 | explorer fan-out skipped: the blast radius came from the code graph and two greps |
| execute | `implementer` | 142,153 (host figure) | code, tests, TOOLS.md |
| review | `reviewer`, round 1 plus one resume | 76,360 (host figure after the resume) | round 1 changes requested, round 2 LGTM |
| review | `challenger`, ticket-blind, round 1 plus two resumes | 86,187 (host figure after the last) | 13 met, 2 covered by W1 |
| all | main loop | unmeasured (the host surfaces no usage to the harness) | |

## Phase 3 — Execute

- Branch cut from `main@a2c9d1ad`. Commits: `bbe80e9b` working doc through Gate 2 · `7bfdc08b` feat · `18f69792`
  existing tests · `5322a983` TOOLS.md · `fb8cffae` review fixes (paging, D4's test, wording).
- Implementer: dispatched (not high-stakes: no auth, data access or schema path).
- **Verification sweep — BOTH axes.** *File axis:* zero stray references ✅ (`ruff check .` and `mypy code_atlas`
  clean in the image; no `_HEURISTIC` user left in `overlay.py`) · diff ⊆ approved list ✅ (rows 1–7). *Behaviour
  axis:* one `Overlay` per call, `_overlay_hits` reused, label, tier and count implemented-as-approved, with:

  | Approved Gate-2 bullet | What was implemented instead | `path:line` | Surfaced to review |
  |---|---|---|---|
  | fully read, no rows → `no_matches` | D1: the ordinary miss ladder runs (`separator_normalised`, `kind_excluded`, `path_excluded`, `token_candidates`, else `no_matches`): a bare `no_matches` would deny a name the built graph holds under a filter. Built rows it returns are not labelled | `code_atlas/tools/search_symbol.py` `_drift_hits` | yes |
  | rows found → `ok` | D2: only near-misses → `substring_match` (167) | same, `_overlay_hits` | yes |
  | the drifted set | D3: narrowed to `path_prefix` before the cap is spent | `code_atlas/overlay.py` `index_overlay` | yes |
  | `_overlay_hits` as is | D4: it now honours `exclude_tests`, so a caller in another checkout no longer gets test symbols it excluded | `search_symbol.py` `_overlay_hits` | yes |
  | the answer labelled | D5: in a sweep the label and count sit on the subject, not the envelope | `search_symbol.py` `_attach_drift` | yes |
  | first page only | D6 (review): a later page of drift rows pages too; without it page 2 read `no_matches` | `search_symbol.py` `create` | yes |

- **Empirical output.** Fails without the change — the base image with only the new test file:

  Ran at a2c9d1adac4f3f880d15f6ff6a481fced0a369ef (pre-change)

  ```
  $ docker run -i --rm code-atlas-test-501-pre ... pytest -q -p no:cacheprovider tests/test_miss_amid_drift_reads_drifted_files.py
  FAILED ...::test_a_miss_amid_drift_finds_a_new_name_in_a_drifted_file
  FAILED ...::test_over_the_cap_the_miss_stays_index_behind_and_counts_the_unread
  17 failed in 4.11s
  ```

  After, with the edited tests, the overlay, sweep, manifest and `test_search_symbol*` files:

  Ran at fb8cffae739976f6e1e32ad26f20c0116ffa95bf

  ```
  125 passed in 21.17s
  ```

- **R1 on the PHP anchor (2026-12-25).** One miss, index behind by the last N merged PRs, three calls each:

  | PRs behind | PHP files changed | Seconds | Files left unread |
  |---|---|---|---|
  | 1 | 8 | 1.0–1.6 | 0 |
  | 3 | 20 | 1.4–1.8 | 0 |
  | 5 | 38 | 1.6–2.1 | 10 |
  | 10 | 56 | 1.6–2.1 | 25 |
  | 19 | 99 | 2.5–3.5 | 63 |

  So a miss is answered in full up to about three merged PRs behind; past that it still says `index_behind`.
- **R1 — how many files drift, and what reading them costs (fixtures; W1 a).** The fixtures drift 2–3 files. As a
  stand-in for real work, this repo's last 60 merged PRs change a median of 2 indexable files (p90 14, max 40;
  5 of 60 exceed the cap of 25). One `search_symbol` miss, five calls each, in the container on a busy host. The
  Python rows (drifted = 3 left out) drift this repo's **largest** core files first (worst case); the PHP rows drift 2 KB classes:

  Ran at fb8cffae739976f6e1e32ad26f20c0116ffa95bf

  ```
  python drifted= 0 (   0 KB) reason=no_matches     unread=0 median=      3 ms max=      3 ms
  python drifted= 2 ( 325 KB) reason=no_matches     unread=0 median=   1880 ms max=   2791 ms
  python drifted=14 ( 878 KB) reason=no_matches     unread=0 median=   2718 ms max=   2757 ms
  python drifted=25 (1162 KB) reason=no_matches     unread=0 median=   7904 ms max=   8530 ms
  python drifted=28 (1224 KB) reason=index_behind   unread=3 median=   4501 ms max=   7875 ms
  php    drifted= 0 (   0 KB) reason=no_matches     unread=0 median=      7 ms max=      8 ms
  php    drifted= 2 (   3 KB) reason=no_matches     unread=0 median=    448 ms max=    480 ms
  php    drifted=14 (  26 KB) reason=no_matches     unread=0 median=    684 ms max=   1052 ms
  php    drifted=25 (  48 KB) reason=no_matches     unread=0 median=    741 ms max=    791 ms
  php    drifted=28 (  53 KB) reason=index_behind   unread=3 median=    587 ms max=    748 ms
  ```

  Read these as ranges: the times are noisy (28 files read faster than 25, both parse 25) and include the adapter's
  start. The cost is paid on every such miss, since nothing is stored: up to ~8 s for 25 large Python files.

- **Golden/snapshot change:** none. **Design-invalidation / re-gate:** none.

## Phase 4 — Review

- **reviewer** (`REVIEWER: ON`, Sonnet): round 1 **changes requested** on `5322a983` — (1, Important) drift rows cut
  by `limit` could not be paged, page 2 read `no_matches`; (2, Minor) formatting; D1–D5 accepted, with a doc line
  for D1 and a test for D4. All taken in `fb8cffae`. Round 2 **LGTM** on `fb8cffae`.
- **challenger** (`CHALLENGER: ON`, ticket-blind, the raw ticket above the separator only): round 1 on `5322a983` left two rows
  "can't tell": whether `find_callers`/`find_references` are in scope, and the measurement, which is not in the
  code diff. Round 2 took `fb8cffae` and W1's text. Round 3 settled both: from the ticket's own words (Scope 2, the
  first AC) name search is the scope; the measurement, read from its script and raw output, delivers the fixture part.

`CHALLENGER VERDICT: 15 requirement(s) rebuilt | 13 met | 2 not met | 0 can't tell | 2 not-met covered by a recorded exclusion`

- **Scope:** diff ⊆ approved list on the file axis; behaviour as approved plus D1–D6, all accepted.
- **Not taken:** the challenger's test gap (paging with unread files, paging in a sweep) — both go through the
  same code as the tested cases. A later page of an absent name costs one more first-page search.
- **Regression check:** the 125 tests above and the container gate below.
- **Measured proof:** `proof.py run` printed
  `PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not green@head | 0 flaky | 1 could-not-run`
  (no `PROTOCOL: v0.2` command in this doc); the fails-without run in Phase 3 and the gate carry the proof.
- **Container gate** — image from a clean clone of the branch:

  Ran at 3ce9634c3ec79ff6d87c03e0bb35be2c012729b4

  ```
  $ docker run --rm code-atlas-test-501 sh scripts/gate.sh --in-container
  27 passed · 0 failed · 0 skipped
  GATE GREEN — all 27 checks passed (container gate)
  ```

  Commits after it touch docs only (this block and the PR link).
- **Ph3/4 proven by:** G1 — `test_a_miss_that_read_every_drifted_file_says_no_matches`,
  `test_a_fully_read_miss_with_tokens_answers_the_token_ladder` · R1 — the measurement above · R2, R3, AC1 —
  `test_a_miss_amid_drift_finds_a_new_name_in_a_drifted_file`, `test_an_untracked_new_file_is_found` · AC2 —
  `test_over_the_cap_the_miss_stays_index_behind_and_counts_the_unread` · AC3 —
  `test_the_drift_read_is_repeatable_and_writes_nothing` · C1, C2, C3 — review and the gate's guards. AC4 and R1 on
  the anchor — deferred by W1. `10/10` in scope.
- **Verdict:** review **clean**. Reviewed at fb8cffae739976f6e1e32ad26f20c0116ffa95bf · reviewed files: the 7 in
  `git diff --name-only a2c9d1ad..fb8cffae` other than this doc · working doc
  `docs/tasks/501_miss-amid-drift-reads-drifted-files.md`.

## Phase 5 — finalise

Bookkeeping: frontmatter and BACKLOG `in-progress` (W1 keeps 501 open after the merge); ledger row. **Durable
lesson:** none new. **Outward actions** (handover authorisation): push the branch, open the PR against `main`.
Deferred: merge, post-merge RECONCILE, tracker, the anchor re-run and the Round 7 tally.

`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

`LEDGER TOTAL: 365,203 · top cost driver: execute/implementer`. Main-loop spend unmeasured.

```
DISCLOSURE
  1a. REVIEWER: ON — ran: round 1 changes requested (paging, taken), round 2 LGTM.
  1b. CHALLENGER: ON — ran: 3 rounds: 13 met, 2 not met, both covered by W1's recorded exclusions.
  2. UNCHECKED AGENT CLAIMS: 1 — the contract's PROVING-TEST command is an agent claim; it was run.
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run (pending-merge); after merging run reconcile.py
      --phase post-merge with the PR host's view of the merged PR.
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify.
  5. COST: a miss that reads the drift takes seconds on large files (up to ~8 s for 25 of this repo's largest
     Python files) where it answered in milliseconds before, and pays it again on every miss.
  6. SCOPE: find_callers / find_references still answer index_behind (H2: 6 of 1,158 calls, 0.52%).
  7. NOT PROVEN HERE: the PHP anchor's drift count and the below-1% rate (W1); 501 stays open for them.
  8. PROOF could-not-run: no `PROTOCOL: v0.2` proving-test command; the Docker runs carry the proof.
  9. The base moved (dca136a4 → a2c9d1ad) between plan and build; the baseline there covers 7 test files only.
  10. Native Windows pytest cannot run the adapter tests (`shlex.join` quoting); every test claim is Docker.
```
