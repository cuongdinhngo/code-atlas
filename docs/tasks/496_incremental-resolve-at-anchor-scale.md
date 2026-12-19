---
id: 496
slug: incremental-resolve-at-anchor-scale
title: "An incremental build on the PHP anchor spends ~540 s in resolve whatever the diff size"
phase: 2
milestone: "Factory sensor 2027"
status: in-progress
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

- **Last updated:** 2026-12-19
- **Current phase:** execute
- **Next action:** review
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
| a fixed File set means no outside path edge can newly link | verified | `test_incremental_links_a_path_edge_a_new_file_satisfies`, `…_a_removed_twin_makes_unique` |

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
| AC2 equality | incremental vs full build | `test_incremental_links_a_path_edge_a_new_file_satisfies`, `…_a_removed_twin_makes_unique` | fake-adapter `inc/` files through the real indexer | ✅ |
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

`SCOPE: M` (confirmed: 3 code files, 1 fixture, 1 test file, 3 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

Main session, commit `2fa00944`. Deviation from the first draft: the `kinds` placeholder string first reused the
name `kinds`, so the parameter tuple carried its characters; Docker caught it (a binding-count error) and it is `scoped`.

Proving test and the touched-area files, post-change:

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_delta_resolve.py tests/test_resolver.py tests/test_incremental.py tests/test_scale_and_include_graph.py
48 passed in 7.49s
Ran at 2fa009447ee08a31a18f83c125f5135c91158510
```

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
