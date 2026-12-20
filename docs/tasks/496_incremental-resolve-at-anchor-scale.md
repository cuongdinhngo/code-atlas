---
id: 496
slug: incremental-resolve-at-anchor-scale
title: "An incremental build on the PHP anchor spends ~540 s in resolve whatever the diff size"
phase: 2
milestone: "Factory sensor 2027"
status: done
depends_on: [488]
---

> Found by 488's X1 run (2026-12-19). [`design/review-change.md`](../design/review-change.md) puts the
> head side of every 0.15 child on the incremental build. On the PHP anchor that build takes over 11
> minutes, so the design's head side does not hold there until this is fixed.

## Goal

An incremental build's resolve time follows the size of the change, not the size of the graph. On
the PHP anchor a 10-file change resolves in seconds, not minutes.

## Why

- **X1, PHP anchor** (14,337 files, 185,901 nodes, 1,710,582 edges): the incremental build takes
  665.3 / 680.2 / 667.1 s for 10 / 50 / 100 files. Resolve accounts for 530.7 / 545.4 / 548.0 s of
  that, flat across the three sizes. Parse takes 66–84 s and meta about 26 s.
- **X1, Python/TS anchor** (1,264 files, 99,122 edges): 1.51 / 1.67 / 1.76 s. This repo: 4.4–43.9 s.
  The cost does not scale with the edge count alone. Something on the PHP path is global.
- **Step 1 ran on the PHP anchor (2026-12-19).** The delta stayed set on every call, so the
  alias-map fallback is ruled out. The cost has two separate parts:
  - **A fixed floor, ~213 s.** `iter_unresolved_edges` scopes only `FQN_EDGE_KINDS`
    (`code_atlas/store.py:3425`). Every other unresolved edge streams on every incremental:
    `CONTAINS` 172,091, `IMPORTS` 31,841, `PROVIDES_VIEW_DATA` 2,440 and `INCLUDES` 864, or
    207,236 of the 208,552 edges a 10-file delta selects. A 1-file change (7 keys) resolves in
    212.6 s and links 0 rows. This repo shows the same shape: 16,783 of 17,973.
  - **A fan-out, ~330 s more.** The 10 touched files pull in their dependents, every file with
    an edge into them (`code_atlas/indexer.py:558`, §8.3). That makes 1,698 files to reparse,
    48,055 delta keys and 239,996 sibling rows rewritten, for 520–541 s of resolve. The files
    were the first 10 by path, so they may be unusually widely used.
- 484's children 1, 3, 5, 6 and 7 all pay this cost per review. The CI per-PR bar (488 X3) is
  deferred until this lands.

## Scope / Deliverables

1. ~~Find out which path ran, on the anchor~~ (done, see Why).
2. **This ticket: remove the fixed floor.** Narrow an incremental's resolve of the non-FQN kinds to
   what the delta could change. Analysis picks how. A delta build and a full build must still
   agree. It never imports a repo's names or framework (R2).
3. **Out of scope:** the dependents fan-out (§8.3 reparses every file with an edge into a changed
   one). Re-linking without a reparse is a design change. It gets its own ticket after a re-measure
   on real diffs, not the first N files by path.
4. Re-run `scripts/measure_review_change.py --root <anchor> --diffs 10,50,100` on the PHP anchor and
   replace its incremental rows in the design.

## Acceptance criteria

- A 1-file incremental's resolve selects only the unresolved edges the delta could change, of every
  kind. On this repo the non-FQN rows selected fall from 16,783 to the delta's own count. On the PHP
  anchor, the 1-file resolve falls from 212.6 s to under 10% of that.
  Bars set by the maintainer at X3 take precedence over this number.
- A delta build and a full build of the same tree give the same edge rows (R4.2, 096's invariant).
- A fixture shaped like the cause, found in step 1, proves the scoped path in CI without the anchor.

## Constraint

- `contract_version` stays 21. Store access stays in `store.py` (R1.4). No language branch in the
  core (R1.1). Comments are ≤ 3 lines (R7.5).
- Anchor data never leaves the anchor host. The ticket and design hold counts and timings only.

## Session status

- **Last updated:** 2026-12-20
- **Current phase:** done — merged in #256 (`95ecb4dc`); the anchor re-run below closes AC1
- **Next action:** —
- **Blocked on:** —
- **KEY:** 496 · **work_doc_mode:** embed · Run mode: `/mango:autorun 496`, attended, in the main session —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `fix/496-incremental-resolve-floor` from `main@db80dada`. Contract `.mango/run-contract-496.txt` (parses at
  t0); RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 1 claim(s) surfaced | 0 by symbol | 1 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 6 unresolved surfaced | 1 want-decision asked | 5 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `iter_unresolved_edges` (`store.py:3385`), `FQN_EDGE_KINDS` (`contract.py:123`),
the dependents rule (`indexer.py:558`), `delta_scope` (`resolver.py:74`), the resolve call (`indexer.py:782`),
`scripts/measure_review_change.py`, `docs/design/review-change.md`.

By handle: 400-C2 (`an-alias-hides-the-commit`) — the change edits the delta scan beside `_fill_delta_temps`; it adds
no transaction.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | the anchor's timing bar cannot be measured here | want (acceptance bar) | **maintainer: prove after merge** — the PR proves the shape here; an anchor run after the merge measures it, and 496 stays open until those numbers land in the design |
| H1 | which unresolved kinds a resolve reads at all | how | only the kinds it links: `resolve_edges` sorts a batch into PATH and FQN rows and drops the rest (`resolver.py:139-147`) |
| H2 | whether path kinds can be scoped | how | a path edge resolves to a `File` node by a key from its own row (`resolver.py:837`) or a basename tail (`resolver.py:237`); outside the delta's files only a change to the File set can change that answer |
| H3 | delta == full under the deferred fan-out | how | the fan-out is unchanged here, so 096's invariant holds as before (ticket AC 2, R4.2) |
| H4 | "falls to the delta's own count" | how | exact: the rows the delta's files emit plus the key matches (ticket AC 1) |
| H5 | a later X3 bar | how | ticket AC 1: "Bars set by the maintainer at X3 take precedence" |

**Exposure-checker:** 1 ticket-blind dispatch, 3 found — delta vs full under the fan-out (→ H3), exact vs close (→ H4),
X3 later (→ H5).

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-19 | record both causes in 496, run autorun for the floor | maintainer |
| 2026-12-19 | W1 prove the anchor bar after the merge | maintainer |

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Why · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=4 R=2 G=1 AC=3`

`CLARIFICATION: 6 raised | 6 self-resolved (cited: 5 by source, 1 by the human's W1 answer) | 0 for human decision`

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "resolve time follows the size of the change, not the size of the graph" | the fixed floor goes | in scope |
| R1 | Scope 2 | "Narrow an incremental's resolve of the non-FQN kinds to what the delta could change" | H1 + H2 | in scope |
| R2 | Scope 4 | "Re-run `scripts/measure_review_change.py` … on the PHP anchor" | W1: after the merge | deferred (post-merge) |
| AC1 | AC 1 | "selects only the unresolved edges the delta could change, of every kind" | counted here; timed on the anchor (W1) | in scope |
| AC2 | AC 2 | "A delta build and a full build of the same tree give the same edge rows" | snapshot equality, path edges included | in scope |
| AC3 | AC 3 | "A fixture shaped like the cause … proves the scoped path in CI" | fake-adapter path edges | in scope |
| C1 | Constraint | "`contract_version` stays 21" | no vocabulary change | in scope |
| C2 | Constraint | "Store access stays in `store.py` (R1.4). No language branch" | the filter is a parameter | in scope |
| C3 | Constraint | "Anchor data never leaves the anchor host" | counts only | in scope |
| C4 | Rulebook (R7.2) | "record the task's token spend" | ledger rows | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | only rows the delta could change | this repo, 10 files: non-FQN rows selected, before 16,783 | falsifiable |
| AC2 | same edge rows | `snapshot(incremental) == snapshot(full)` with a path edge a new or removed file settles | falsifiable |
| AC3 | the scoped path in CI | a scan over a residue of path edges returns only the delta file's rows | falsifiable |

### Gap analysis

- `CONTAINS` and `PROVIDES_VIEW_DATA` are streamed and then dropped: no branch of `resolve_edges` reads them. A full
  build pays the same read, so the filter speeds a full build too, and it cannot change a row.
- Path kinds (`IMPORTS`, `INCLUDES`) are unscoped since 096 because their key is computed from the row
  (`test_delta_scope_keeps_unscoped_kinds_streaming`). The lookup surface is the set of `File` qnames: while it is
  unchanged, an unresolved path edge outside the delta's files stays unresolved. Adding a file can satisfy one; removing
  a twin can make a tail unique (`resolver.py:262`). So the scope holds only while that set is fixed — the same rule
  096 applies to the alias map (`indexer.py:779`).
- The fake adapter emits no path edges and no `File` nodes, so AC2 and AC3 need a fixture branch.

`BASELINE: green — 43 passed across the 4 touched-area test files (Docker)`

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_delta_resolve.py tests/test_resolver.py tests/test_incremental.py tests/test_scale_and_include_graph.py
43 passed in 6.38s
Ran at db80dada70c4e614209b39faaeb298231867f828 (pre-change)
```

`TRACK: backend — 0/8 touched files under UI paths`

`RULE SECTIONS: 4 applicable — 3 by change-type | 1 by recalled handle — R1.4 (change-type: store access) ✅ the filter is a store parameter; the kinds come from the caller, R4.2 (change-type: incremental output) ✅ snapshot equality with path edges, R6.5 (change-type: new behaviour) ✅ the scope tests fail on the base code, R7.5 (recalled handle: 400-C2 / new code) ✅ comments ≤ 3 lines, no new transaction`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `store.py`: `iter_unresolved_edges(kinds=…)` streams only the named kinds (`AND kind IN (…)`); a new
   `node_qnames_of_kind(kind)` returns the distinct qnames of one node kind.
2. `resolver.py`: `resolve_edges` passes the kinds it links (PATH ∪ FQN). `file_surface(store)` names what a path edge
   resolves to. `delta_scope(…, files_fixed=False)` adds the path kinds to `scoped_kinds` only when `files_fixed`.
3. `indexer.py`: snapshot `file_surface` beside `aliases_before`; at resolve, `files_fixed` is the two sets being equal.

code graph: find_callers code_atlas.resolver.resolve_edges — production callers are the indexer's late-write step and the read-through reparse; both keep their arguments.

### Rejected alternatives

- (a) Key path kinds on `target_raw`: an includer-relative key is joined to the row's own directory, and a tail matches
  by suffix, so no raw text set covers them.
- (b) Mark added and removed paths from the git diff: the `File` nodes are what the lookup reads; a file that stops
  parsing changes them with no rename in the diff.
- (c) Resolve CONTAINS rows somewhere else: no caller reads an unresolved one, and the contract gives them no basis.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| no other reader needs unresolved non-linked rows from this scan | verified | the only production caller is `resolve_edges` (`grep iter_unresolved_edges code_atlas/`); `unresolved_edges()` keeps no filter |
| a fixed File set means no outside path edge can newly link | verified | `test_incremental_links_a_path_edge_a_new_file_satisfies`, `test_incremental_links_a_path_tail_a_removed_twin_makes_unique`, `test_an_edit_scopes_the_path_kinds_and_still_equals_a_full_build` |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | `kinds` filter, `node_qnames_of_kind` | `code_atlas/store.py` | every resolve | R1 C2 | 1/1 |
| 2 | linked kinds, `file_surface`, `files_fixed` | `code_atlas/resolver.py` | every resolve | G1 R1 AC1 | 1/1 |
| 3 | File-set snapshot | `code_atlas/indexer.py` | incremental builds | R1 AC2 | 1/1 |
| 4 | `inc/` path-edge branch | `tests/fixtures/adapter/fake_adapter.py` | fixture only | AC3 | 1/1 |
| 5 | proving tests | `tests/test_delta_resolve.py` | none | AC1 AC2 AC3 | 1/1 |
| 6 | working doc, frontmatter | `docs/tasks/496_incremental-resolve-at-anchor-scale.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |
| 7 | BACKLOG row | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C4 R2 | 1/1 |
| 8 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |
| 9 | 188's healing test moves the File set (added at the gate, D2) | `tests/test_imports_link_the_file_they_name.py` | that test only | AC2 | 1/1 |

### Recalled handles

| # | Handle | Answer |
|---|---|---|
| 1 | 400-C2 (`an-alias-hides-the-commit`) | does not apply — the change adds a `WHERE` term and one read; no `with` block, no commit |

`HANDLES: 1 recalled | 0 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 kinds | the resolve's scan | `test_resolve_streams_only_the_kinds_it_links` | rows seeded through `insert_edges` | ✅ |
| AC3 path scope | the scan under a delta | `test_path_kinds_scope_to_the_delta_while_the_file_set_holds` | fake-adapter `inc/` files, 40-edge residue | ✅ |
| AC2 equality | incremental vs full build | `test_incremental_links_a_path_edge_a_new_file_satisfies`, `test_incremental_links_a_path_tail_a_removed_twin_makes_unique`, `test_an_edit_scopes_the_path_kinds_and_still_equals_a_full_build` | fake-adapter `inc/` files through the real indexer | ✅ |
| AC1 count | this repo's index | the 10-file scan count before and after (Phase 3) | this repo | ✅ |
| AC1 time | the PHP anchor | anchor run after the merge (W1) | the PHP anchor | ✅ (post-merge by W1) |

| Excluded row | Class | Why | Approved | expiry: |
|---|---|---|---|---|
| R2 anchor re-run | anchor-host data | the anchor's index lives on its host | maintainer, W1 (2026-12-19) | `grep -c '^status: done' docs/tasks/496_*.md` prints 1 |

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_delta_resolve.py
```

### Rollback

Revert the squash commit: no stored data, no contract or schema change. One repo (`app`).

`SCOPE: M` (confirmed: 3 code files, 1 fixture, 2 test files, 3 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

Main session, commit `2fa00944`. Deviation from the first draft: the `kinds` placeholder string first reused the
name `kinds`, so the parameter tuple carried its characters; Docker caught it (a binding-count error) and it is `scoped`.

Proving test and the touched-area files, post-change:

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_delta_resolve.py tests/test_resolver.py tests/test_incremental.py tests/test_scale_and_include_graph.py
48 passed in 6.78s
Ran at 43c0b4bb75c11ed18d35c19d36d837316e45e504
```

**Deviation D2 (found by the gate).** `gate.sh --docker` at `62b4ede7` went red on one test: `test_an_incremental_links_imports_from_files_the_delta_never_names` (188). It clears every IMPORTS link and then touches one file. It expected the untouched imports to re-link, because no path kind was ever scoped. Under 496, an edit that adds no file leaves them unread. That state cannot come from a real build: it models an index from before 188, and 188's era is older than contract 21, so `contract_rebuild_required` forces a full build. The test now adds one file, the change that does re-read outside imports. It passes, and it fails with `files_fixed=True` forced (`1 failed, 14 deselected`). The run contract's path list was bound before D2, so `TREE-COMPARISON` does not cover this file (DISCLOSURE 11).

The first post-change run, before review's test was added: `48 passed in 7.49s` at `2fa00944`.

Fails without the change (`code_atlas/` at the base, the new tests and fixture present):

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_delta_resolve.py
3 failed, 10 passed in 3.98s
Ran at db80dada70c4e614209b39faaeb298231867f828 (pre-change)
```

The two equality tests pass at the base by design: they guard the scope. With `files_fixed=True` forced in the
indexer, both fail (`2 failed, 11 deselected`), so they would catch a scope that ignored a moved File set.

AC1 on this repo's index (counts from `iter_unresolved_edges` with the delta the indexer builds):

| Delta | non-FQN rows selected, before → after | FQN rows | scan, before → after |
|---|---|---|---|
| 1 file | 16,783 → 1 | 16 | 0.41 → 0.03 s |
| 10 files | 16,783 → 15 | 1,190 | 0.47 → 0.04 s |

A real incremental here (`profile_incremental.profile`, 10 files): resolve 0.09 s for one edit and 0.13 s for ten,
against 1.4 and 1.8 s at the base; `files_fixed` was true on all 4 calls; the tree was clean after.

`ruff check .` clean; `mypy` (the gate's target) clean. `HIGH-STAKES: 1 changed path(s) match high_stakes_paths` —
`code_atlas/store.py`; the rule-book reviewer is on.

## Phase 4 — review

`REVIEWER: ON` · `CHALLENGER: ON`. `HIGH-STAKES: 1 changed path(s) match high_stakes_paths` (`code_atlas/store.py`).

**Reviewer** (76,515 subagent tokens): conditional LGTM, no correctness defect; two Important findings, both taken.
1. **No 496 row in `docs/TOKEN_LEDGER.md`** (R7.2) — added in this phase.
2. **The indexer's `files_fixed` wiring had no test that fails if it broke**, and the scoped branch was never compared
   with a full build. Taken in `43c0b4bb`: `test_an_edit_scopes_the_path_kinds_and_still_equals_a_full_build` spies on
   the indexer's `delta_scope`, asserts `files_fixed` is true on an edit, and compares the rows with a full build. With
   `files_fixed=False` forced in the indexer it fails (`1 failed, 12 deselected`).

**Challenger** (76,715 subagent tokens after one resume; ticket lines 1–67 and `db80dada..2fa00944` only): no case found where the
incremental differs from a full build. R4 (the anchor timing) and R5 (the design re-measure) are can't-tell from the
diff: both are W1's post-merge anchor run, recorded as the R2 exclusion. Observations, not taken: a qname set loses
multiplicity (a File qname is its path, so one node per path); the File scan runs twice per incremental (O(files),
small against the scan it removes); the `kinds` filter also applies to a full build (no behaviour change: those rows
were never linked).

On resume with the W1 record, it ran the expiry grep (live, prints 0) and judged R4 and R5 "not met, covered by a recorded exclusion".

`CHALLENGER VERDICT: 7 requirement(s) rebuilt | 5 met | 2 not met | 0 can't tell | 2 not-met covered by a recorded exclusion`

**`Ph3/4 proven by`: 10/10 rows**

| Rows | Proven by |
|---|---|
| G1 | the AC1 count (Phase 3): 16,783 → 1 non-FQN rows for a 1-file delta |
| R1 | `test_resolve_streams_only_the_kinds_it_links`, `test_path_kinds_scope_to_the_delta_while_the_file_set_holds` |
| R2 | deferred by W1: the anchor re-run (BACKLOG "Waiting on the anchors") |
| AC1 | `test_resolve_streams_only_the_kinds_it_links`; the count table in Phase 3; time deferred by W1 |
| AC2 | `test_incremental_links_a_path_edge_a_new_file_satisfies`, `test_incremental_links_a_path_tail_a_removed_twin_makes_unique`, `test_an_edit_scopes_the_path_kinds_and_still_equals_a_full_build` |
| AC3 | `test_path_kinds_scope_to_the_delta_while_the_file_set_holds` |
| C1 | no `contract.py` change in the diff |
| C2 | SQL only in `store.py`; no language branch (the gate's R1.1 check) |
| C3 | counts and timings only, here and in BACKLOG |
| C4 | the `docs/TOKEN_LEDGER.md` row; `tests/test_backlog_bookkeeping.py` |

Verdict: **clean (reviewer and challenger)**, with R2 deferred by W1.

Reviewed at 43c0b4bb75c11ed18d35c19d36d837316e45e504 — files: `code_atlas/store.py`, `code_atlas/resolver.py`, `code_atlas/indexer.py`,
`tests/fixtures/adapter/fake_adapter.py`, `tests/test_delta_resolve.py`; working doc exempt.

### Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 54,088 |
| review | `reviewer` | 76,515 |
| review | `challenger`, ticket-blind, plus one resume | 76,715 |
| all | main loop | unmeasured |

Total 207,318 subagent tokens, 3 dispatches.

## Phase 5 — finalise

**Durable lesson:** none new. The cause sat in a `WHERE` clause that kept every row of a kind the delta could not
change; that is this ticket's own finding, recorded in Why, not a class seen twice. `docs/LESSONS.md` is untouched.
`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

**Anchor re-run (2026-12-20, PHP, `95ecb4dc`, W1): AC1 met.** `profile_incremental --pull-files 10`,
wall / resolve: noop 26.6 / 0.0 s · one_edit 46.7 / **5.2 s** (was 212.6 s; bar 21.3 s) · pull_shaped(10)
277.7 / 144.6 s (was 540.9 s), 1,697 files re-parsed, which is 498. X1 is in `docs/design/review-change.md`.
Tree clean before and after. Two things the run shows that this ticket did not change:
- `meta` takes 19.2–26.1 s in every scenario, noop included: now the largest fixed cost of an incremental.
- pull_shaped moved the edge count 1,711,623 → 1,711,747 (+124) with no file added or removed. Whether
  the delta now links rows the earlier build missed, or differs from a full build (R4.2), is not checked.

**Follow-ups:** the PHP anchor re-runs `measure_review_change.py --diffs 10,50,100` after the merge (W1), and its
numbers replace the incremental rows in `docs/design/review-change.md`; 496 closes then. The dependents fan-out (cause 2,
`indexer.py:558`) gets its own ticket once re-measured on real diffs.

**Outward actions** (handover authorisation + AGENTS.md standing approval): push `fix/496-incremental-resolve-floor`;
open its PR. Opened [#256](https://github.com/cuongdinhngo/code-atlas/pull/256). Deferred: merge, post-merge RECONCILE, tracker writes.

```
DISCLOSURE
  1a. REVIEWER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no reviewer.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  2. UNCHECKED AGENT CLAIMS: 4 — no command derived these values.
       - PR-EXISTS: no PR at t0
       - TREE-COMPARISON: branch not pushed at t0
       - LOCAL-HEAD-PUSHED: branch not pushed at t0
       - PROVING-TEST: bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_delta_resolve.py
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 /c/Users/cuong.ngo/.claude/plugins/cache/mango-plugins/mango/1.38.0/scripts/reconcile.py run .mango/run-contract-496.txt --phase post-merge --repo D:/PROJECTS/code-atlas --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view fix/496-incremental-resolve-floor --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. Both seats ran: the reviewer (`mango:reviewer`, the rule-book step) gave a conditional LGTM, and both of its findings were taken. The challenger ran one round plus one resume: 5 met, 2 not met covered by W1's exclusion.
  6. AC1's time bar (the PHP anchor's 1-file resolve under 21.3 s) is NOT measured. W1 defers it to the anchor run after the merge. The design rows in docs/design/review-change.md still show the old 665 s.
  7. Cause 2, the dependents fan-out (1,698 files and 48,055 keys on a 10-file pull), is NOT addressed. A pull-shaped incremental on the anchor stays slow: the fix removes only the fixed ~213 s floor.
  8. The `files_fixed` rule assumes the prior index was fully resolved. An interrupted build escalates to a full build (BUILD_INCOMPLETE), the same assumption 096's alias rule makes. No test covers a hand-corrupted index.
  9. The fake adapter cannot launch on native Windows, so every index test ran in Docker. The host-side run here was ruff and mypy only.
  10. The first touched-area baseline was taken from a tree that already held the edits (18 failed). It was re-run on a clean db80dada worktree: 43 passed. That is the recorded baseline.
  11. Deviation D2: the gate found 188's healing test red, and the test was changed to move the File set (Phase 3). It is the one test whose premise this ticket changes: an incremental no longer re-reads outside path edges on an edit. The run contract's CHANGED_PATHS was bound before D2, so the post-merge TREE-COMPARISON does not cover tests/test_imports_link_the_file_they_name.py.
  12. The TOKEN_LEDGER row's PR link was written before the PR opened, then checked against the opened PR's number. Unmeasured: main-loop spend. Deferred to the maintainer: the merge, the post-merge RECONCILE, any tracker write.
  13. RECONCILE close ran twice. The first run reported PROVING-TEST BROKEN: the check's 120 s limit ran out while the test image rebuilt. The second run, with the image cached, reports it HOLDING (13 passed). The block below is the second run's.
```

```
RECONCILE
  conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge
  phase     : close | reviewer: on | challenger: on | branch: fix/496-incremental-resolve-floor
    PR-EXISTS: HOLDING — OPEN
    TREE-COMPARISON: PENDING-MERGE — not run before the merge — run --phase post-merge after it
    LOCAL-HEAD-PUSHED: HOLDING — 
    PROVING-TEST: HOLDING — (the test image built and the proving test passed)
  PENDING MERGE: 1 condition(s) not verified by this run — never holding. After merging: git fetch origin && reconcile.py run <contract> --phase post-merge
```

`gate.sh --docker` at `03f879d5`: GATE GREEN, 27/27, whole `pytest -q` included (the first run, at `62b4ede7`, was red: D2).

`LEDGER TOTAL: 207,318 · top cost driver: challenger (review)`. Analysis, design and execute ran in the main loop, unmeasured.
