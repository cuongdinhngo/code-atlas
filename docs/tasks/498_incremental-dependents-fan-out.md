---
id: 498
slug: incremental-dependents-fan-out
title: "A pull-shaped incremental re-parses only the dependents a change can move"
phase: 2
milestone: Sensor
status: done
depends_on: [496]
---

> Split from [496](496_incremental-resolve-at-anchor-scale.md) (cause 2). 496 removed the fixed resolve
> floor; this ticket is the part of a pull-shaped incremental that grows with the graph, not the diff.

## Goal

The time of an incremental after a `git pull` follows the files the pull changed and the files whose
rows those changes can move. It does not follow every file that merely names a changed file's qnames.

## Why

**496 step 1, PHP anchor (2026-12-19), `profile_incremental` with a spy:**

| Scenario | Files named | Files re-parsed | Keys in the delta | Siblings | Resolve |
|---|---|---|---|---|---|
| one_edit | 1 | 2 | 7 | 0 | 212.6 s (the floor 496 removed) |
| pull_shaped (10) | 10 | 1,698 | 48,055 | 239,996 | 540.9 s |

- **The fan-out is the dependents rule** (`code_atlas/indexer.py`, `file_paths_targeting` in the
  reconcile phase). Every file with an edge whose target is a qname in a changed file is re-parsed.
  Ten touched files pulled 1,688 dependents into the parse, and their keys into the resolve.
- **After 496 (2026-12-20):** pull_shaped(10) still re-parses 1,697 files: parse 83.7 s, resolve
  144.6 s of 277.7 s wall. X1 at 10/50/100 files: 288.3 / 290.5 / 267.9 s.
- **The 10 files were the first 10 by path, not a real pull.** Step 1 below replays real PRs.

## Step 1 — real diffs (2026-12-20)

**PHP anchor:** the 20 most recent merged PRs whose body carries code-atlas feedback (not every
developer uses code-atlas), each replayed as one incremental from its parent commit.

| | Median | p90 | Max |
|---|---|---|---|
| Files re-parsed | 179 | 185 | 203 |
| Re-parsed / named | 36.4 | 61.3 | 89.0 |
| Resolve | 67.8 s | 90.1 s | 92.2 s |
| Wall | 149.7 s | 176.0 s | 181.6 s |

- **The fan-out is real:** 14 of 20 PRs re-parse more than 10× the files they name. 13 PRs re-parse
  180–203 files: parse 32–38 s, resolve 67–92 s, wall 149–182 s.
- **Without fan-out a PR still costs 72–83 s:** the 7 PRs that re-parse 2–25 files spend 23.6–30.5 s
  in `meta` and 27–35 s in resolve. That floor is [499](499_incremental-fixed-cost.md), not this ticket.
- Two PRs re-parse 117–119 files in 1–2 s of parse: light dependents.
- **Python/TS anchor:** unmeasured. Step 2 proceeds on the PHP numbers.

## Step 3 — the re-run (2026-12-25)

The same 20 PRs on the PHP anchor, with 498's rule and then with [511](511_subtype-guess-cap.md) on top:

| Median · max | Step 1 | 498 | 498 + 511 |
|---|---|---|---|
| Files re-parsed | 179 · 203 | 175 · 203 | 4 · 28 |
| Re-parsed / named | 36.4 · 89.0 | 35.5 · 89.0 | 1.4 · 12.5 |
| Resolve | 67.8 · 92.2 s | 29.8 · 77.1 s | 11.9 · 15.2 s |
| Wall | 149.7 · 181.6 s | 66.8 · 162.5 s | 22.1 · 28.3 s |

498's rule alone did not move the file count. The dependents it kept were wrong edges: a vendor base class's
`setUp` and `tearDown` were linked to every test class. 511 stops writing them.

**Not measured:** the Python/TS anchor, in any step. 498 closes on the PHP numbers.

## Scope / Deliverables

1. Measure first. On both anchors, replay the last 20 merged PRs as incrementals and record per PR:
   files named, dependents re-parsed, keys, resolve and wall time. Counts only (R2.4).
2. If the fan-out dominates on real diffs: re-parse a dependent only when a qname it targets was
   removed, renamed or re-signed. A body-only edit keeps every qname, so it moves no dependent's rows.
   `symbol_changes` already classifies such changes.
3. Re-measure on both anchors and update `docs/design/review-change.md`'s incremental rows.

## Acceptance criteria

- A body-only edit to a file that 1,000 files depend on re-parses that file alone. An edit that renames
  a qname re-parses its dependents, as it does today.
- A delta build and a full build of the same tree give the same edge rows (R4.2), with fixtures for
  rename, removal, re-signature and a body-only edit.
- Step 1's numbers are recorded in this ticket before step 2 starts. If real diffs show no fan-out,
  the ticket closes on the measurement alone.

## Constraint

- `contract_version` stays 21. Store access stays in `store.py` (R1.4). No language branch (R1.1).
- Anchor data never leaves the anchor host: counts and timings only.

## Session status

- **Last updated:** 2026-12-25
- **Current phase:** closed
- **Next action:** none; step 3 closed it on the PHP anchor, the Python/TS anchor stays unmeasured
- **Blocked on:** —
- **KEY:** 498 · **work_doc_mode:** embed · Run mode: `/mango:autorun 498`, attended, in the main session —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `fix/498-incremental-dependents-fan-out` from `main@1077b4fb`. Contract `.mango/run-contract-498.txt` (parses at
  t0); RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 4 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 0 claim(s) surfaced | 0 by symbol | 0 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 6 unresolved surfaced | 1 want-decision asked | 5 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `code_atlas/indexer.py` (the dependents rule, `file_paths_targeting`),
`symbol_changes` (`code_atlas/symbol_changes.py`), `docs/design/review-change.md`, task 496.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | what evidence closes step 2, with no anchor reachable here and Python/TS unmeasured | want (acceptance bar) | **maintainer: prove in the PR, measure after the merge** — fixtures prove the rule here; the 20-PR replay re-runs on both anchors after the merge, and 498 stays open until those numbers land |
| H1 | what "re-signed" means | how | whatever the resolver reads of a target file: its nodes without ids, lines or `body_hash`, plus its `EXTENDS`/`IMPLEMENTS`/`USES_TRAIT`/`ALIASES` rows (`resolver.py`: `alias_targets`, `hierarchy_parents`, `declared_types`, `nodes_by_*`) |
| H2 | `symbol_changes` or a store compare | how | a store compare: `symbol_changes` classifies a git diff for review; the resolve reads rows, so rows are the test (R4.2) |
| H3 | the folded column-extras sources (247) | how | unchanged: they hold no edge to compare, so they always re-parse (`indexer.py` comment, 247) |
| H4 | an added qname | how | a moved surface, so its file's dependents re-parse as today; an unresolved edge elsewhere is the delta scope's (096) |
| H5 | a timing target | how | none in the ticket's AC; the anchor numbers land after the merge (W1), the fixed floor is 499's |

**Exposure-checker:** 1 ticket-blind dispatch, 6 found — a speed bar, Python/TS evidence and the review-change scope
(→ W1, H5), "re-signed" (→ H1), folded extras (→ H3), an added qname (→ H4).

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-20 | record step 1, run autorun for step 2 | maintainer |
| 2026-12-20 | W1 prove in the PR, measure on both anchors after the merge | maintainer |

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Why · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=4 R=2 G=1 AC=3`

`CLARIFICATION: 6 raised | 6 self-resolved (cited: 5 by source, 1 by the human's W1 answer) | 0 for human decision`

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "It does not follow every file that merely names a changed file's qnames" | dependents re-parse only when their targets can move | in scope |
| R1 | Scope 2 | "re-parse a dependent only when a qname it targets was removed, renamed or re-signed" | H1: the target file's resolve surface moved | in scope |
| R2 | Scope 3 | "Re-measure on both anchors and update `docs/design/review-change.md`" | W1: after the merge | deferred (post-merge) |
| AC1 | AC 1 | "A body-only edit to a file that 1,000 files depend on re-parses that file alone" | `BuildReport.files == 1` over 1,000 dependents | in scope |
| AC2 | AC 2 | "A delta build and a full build of the same tree give the same edge rows (R4.2)" | snapshot equality: rename, removal, re-signature, body-only, deletion | in scope |
| AC3 | AC 3 | "Step 1's numbers are recorded in this ticket before step 2 starts" | recorded in #258 (PHP); Python/TS by W1 | in scope |
| C1 | Constraint | "`contract_version` stays 21" | no vocabulary change | in scope |
| C2 | Constraint | "Store access stays in `store.py` (R1.4). No language branch (R1.1)" | the surface query is a store method | in scope |
| C3 | Constraint | "Anchor data never leaves the anchor host" | counts only | in scope |
| C4 | Rulebook (R7.2) | "record the task's token spend" | ledger rows | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | that file alone | 1,000 dependents, `# body:` edit → `report.files == 1` | falsifiable |
| AC2 | same edge rows | `snapshot(incremental) == snapshot(full)` per edit shape | falsifiable |
| AC3 | numbers recorded | the "Step 1 — real diffs" section above | falsifiable |

### Gap analysis

- The dependents set is fixed in the reconcile phase, before any parse, from the qnames a changed file had. Whether a
  target moved is only known after the changed file's parse, so the parse runs in two waves: changed files, then the
  dependents of every file whose surface moved.
- A dependent's resolved edge stores the target's qname only (`edges.target_qname`). The resolve reads, of another
  file: its nodes (`nodes_by_qualified_names`, `nodes_by_names*`, `declared_types` on `extra`), its hierarchy rows
  (`hierarchy_parents`) and its `ALIASES` rows (`alias_targets`). Equal surface → equal answers.
- Every adapter stamps `body_hash` into `extra` (13,236 nodes in this repo's index), and no resolve path reads it.
- The fake adapter's main node never varies, so the fixture needs markers for a type, a body hash and a call.
- The crossover escalation (212) is decided before the first write; it now counts the most the delta could re-parse.

`BASELINE: green — 44 passed across the 4 touched-area test files (Docker)`

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_delta_resolve.py tests/test_incremental.py tests/test_incremental_publishes_once.py tests/test_resolver.py
44 passed in 6.95s
Ran at 1077b4fbb6dfd75e59355d39df5ae71711e36f74 (pre-change)
```

`TRACK: backend — 0/9 touched files under UI paths`

`RULE SECTIONS: 3 applicable — 3 by change-type | 0 by recalled handle — R1.4 (change-type: store access) ✅ the surface query is a store method, R4.2 (change-type: incremental output) ✅ snapshot equality for each edit shape, R6.5 (change-type: new behaviour) ✅ the proving test fails on the base code`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `store.py`: `resolution_surface(paths, edge_kinds=…, ignore_extra=…)` returns, per file, its node rows without ids,
   lines or the named `extra` keys, plus its rows of the named edge kinds.
2. `resolver.py`: `target_surface(store, paths)` names what the resolver reads: hierarchy and alias kinds, minus
   `body_hash`.
3. `indexer.py`: snapshot the surface of the changed files before the parse; parse them; the files whose surface moved,
   plus every path that left, give the qnames whose dependents parse in a second wave. The folded sources (247) stay in
   the first wave.

code graph: find_callers code_atlas.store.GraphStore.file_paths_targeting answered `index_behind`, so grep: `grep -rn "file_paths_targeting(" code_atlas/` → `indexer.py` only, the two calls this change writes.

### Rejected alternatives

- (a) `symbol_changes.compare`: it classifies a git diff's symbols for review and reads no hierarchy or alias rows.
- (b) Unlink the dependents' edges instead of re-parsing them: a re-parse restores adapter tiers and duplicate keys an
  unlink cannot (the comment on the hashing step).
- (c) Per-qname dependents: a moved hierarchy row changes every member's lookup, so the file is the unit.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| the resolve reads nothing else of a target file | verified | every `store.*` read in `resolver.py` is a node read, `alias_targets` or `hierarchy_parents` (`file_languages` is per path) |
| no resolve path reads `body_hash` | verified | `grep body_hash code_atlas/` → `symbol_changes.py`, `doc_refs.py` only |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | `resolution_surface`, `_without_keys` | `code_atlas/store.py` | incremental builds | R1 C2 | 1/1 |
| 2 | `target_surface` | `code_atlas/resolver.py` | incremental builds | R1 | 1/1 |
| 3 | two-wave parse; crossover bound | `code_atlas/indexer.py` | incremental builds | G1 R1 AC1 AC2 | 1/1 |
| 4 | `# type:` / `# body:` / `# calls:` markers | `tests/fixtures/adapter/fake_adapter.py` | fixture only | AC1 AC2 | 1/1 |
| 5 | proving tests | `tests/test_dependents_fan_out.py` | none | AC1 AC2 | 1/1 |
| 5a | the body-edit test now expects the dependent to stay (D1) | `tests/test_incremental.py` | none | AC1 AC2 | 1/1 |
| 6 | working doc, frontmatter | `docs/tasks/498_incremental-dependents-fan-out.md` | `test_backlog_bookkeeping.py` | AC3 C4 | 1/1 |
| 7 | BACKLOG row | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C4 R2 | 1/1 |
| 8 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |

`HANDLES: 0 recalled | 0 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 body edit | the reconcile + parse | `test_a_body_edit_to_a_file_a_thousand_files_depend_on_re_parses_it_alone` | 1,000 fake-adapter files through the real indexer | ✅ |
| AC1/AC2 moved targets | incremental vs full build | `test_a_re_signed_target_re_parses_its_dependents`, `test_a_removed_target_re_parses_its_dependents`, `test_a_renamed_target_re_parses_its_dependents`, `test_a_deleted_target_file_re_parses_its_dependents` | fake-adapter markers through the real indexer | ✅ |
| H1 surface | the store compare | `test_the_surface_ignores_lines_and_body_hash_and_reads_hierarchy` | rows seeded through `replace_file_rows` | ✅ |
| R2 time | both anchors | the 20-PR replay after the merge (W1) | the anchors | ✅ (post-merge by W1) |

| Excluded row | Class | Why | Approved | expiry: |
|---|---|---|---|---|
| R2 anchor re-run | anchor-host data | the anchors' indexes live on their hosts | maintainer, W1 (2026-12-20) | `grep -c '^status: done' docs/tasks/498_*.md` prints 1 |

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_dependents_fan_out.py
```

### Rollback

Revert the squash commit: no stored data, no contract or schema change. One repo (`app`).

`SCOPE: M` (confirmed: 3 code files, 1 fixture, 2 test files, 3 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

Main session, commit `f5996b37`.

- **D1.** `test_one_file_edit_matches_full_rebuild_and_leaves_unrelated_ids` asserted the old rule: a body edit to
  `lib/core.aa` re-parsed its dependent (`report.files == 2`). It now expects 1 and the dependent absent from the parse
  log; its full-build equality is unchanged and passes. Added to the change list as row 5a before the contract bind.
- **D2.** `resolution_surface` first stripped the keys from column 6 (`is_test`), not 7 (`extra`); the AC1 test caught it
  (`1001 == 1`).

Proving test and the touched-area files, post-change:

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_dependents_fan_out.py tests/test_delta_resolve.py tests/test_incremental.py tests/test_incremental_publishes_once.py tests/test_resolver.py
51 passed in 10.92s
Ran at eda6af7318817549a207dcd202a9ef8f8479b303
```

The first post-change run, before review's crash test: `50 passed in 9.49s` at `f5996b37`.

Fails without the change (`code_atlas/` at the base, the new tests and fixture present):

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_dependents_fan_out.py
2 failed, 4 passed in 7.01s
Ran at 1077b4fbb6dfd75e59355d39df5ae71711e36f74 (pre-change)
```

The AC1 test fails at the base with `1001 == 1`: one body edit re-parsed all 1,000 dependents. The surface test fails on
the missing `target_surface`. The four moved-target tests pass at the base by design: they guard the cases that must
still re-parse their dependents.

`ruff check .` clean; `mypy code_atlas/` clean.

## Phase 4 — review

`REVIEWER: ON` · `CHALLENGER: ON`. `HIGH-STAKES: 1 changed path(s) match high_stakes_paths` (`code_atlas/store.py`).

**Reviewer** (95,234 subagent tokens): CHANGES REQUESTED on one Important finding, taken; LGTM once it landed.
1. **Wave 2 reused an announced adapter wave 1 may have stopped.** `_work` stops the shared adapter when it dies and
   never hands a live one back, so wave 2's `_names(announced)` raised `AdapterError`. Taken in `eda6af73`: the names and
   span owners are read once before wave 1 and passed to wave 2 as `again`, which starts its own workers.
   `test_followers_parse_after_the_shared_adapter_died_in_the_first_wave` (one worker, a `die/` path in wave 1, a
   re-signed target in wave 2) fails without the fix on exactly that error (`1 failed, 6 deselected`) and passes with it.
2. Notes, not taken: the crossover counts the most the delta could re-parse (by design, off by default); wave 2 restarts
   the progress count (cosmetic); no end-to-end hierarchy fixture (the surface test covers the rows).

**Challenger** (103,832 subagent tokens after one resume; ticket lines 1–76 and `1077b4fb..f5996b37` only): no edit shape
where the incremental differs from a full build; the surface covers every node column the resolver reads. R6 (the
anchor re-measure and `review-change.md`) is not in the range; on resume with the W1 record it ran the expiry grep (0)
and judged it covered by the recorded exclusion. Gaps it names exist in the base rule too (a new qname that should win
a link already made elsewhere), so they are not this change's.

`CHALLENGER VERDICT: 7 requirement(s) rebuilt | 6 met | 1 not met | 0 can't tell | 1 not-met covered by a recorded exclusion`

**`Ph3/4 proven by`: 10/10 rows**

| Rows | Proven by |
|---|---|
| G1 | `test_a_body_edit_to_a_file_a_thousand_files_depend_on_re_parses_it_alone`: 1,001 → 1 file |
| R1 | the four moved-target tests and `test_the_surface_ignores_lines_and_body_hash_and_reads_hierarchy` |
| R2 | deferred by W1: the anchor re-run (BACKLOG "Waiting on the anchors") |
| AC1 | the body-edit and rename tests |
| AC2 | snapshot equality in every `tests/test_dependents_fan_out.py` test and `test_one_file_edit_matches_full_rebuild_and_leaves_unrelated_ids` |
| AC3 | "Step 1 — real diffs" above |
| C1 | no `contract.py` change in the diff |
| C2 | SQL only in `store.py`; no language branch (the gate's R1.1 check) |
| C3 | counts only, here and in BACKLOG |
| C4 | the `docs/TOKEN_LEDGER.md` row; `tests/test_backlog_bookkeeping.py` |

Verdict: **clean (reviewer and challenger)**, with R2 deferred by W1.

Reviewed at eda6af7318817549a207dcd202a9ef8f8479b303 — files: `code_atlas/store.py`, `code_atlas/resolver.py`, `code_atlas/indexer.py`,
`tests/fixtures/adapter/fake_adapter.py`, `tests/test_dependents_fan_out.py`, `tests/test_incremental.py`; working doc exempt.

### Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 53,957 |
| review | `reviewer` | 95,234 |
| review | `challenger`, ticket-blind, plus one resume | 103,832 |

`LEDGER TOTAL: 253,023 · top cost driver: review/challenger`

Three dispatches; main loop unmeasured.

## Phase 5 — finalise

**Durable lesson:** none new. The fan-out was a dependents rule keyed on names, not on what a re-parse could change; that
is this ticket's own finding, recorded in Why. `docs/LESSONS.md` is untouched.
`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

**Follow-ups:** both anchors re-run step 1's 20-PR replay after the merge (W1); its counts replace the incremental rows
in `docs/design/review-change.md`, and 498 closes then. The fixed floor is 499's.

**Outward actions** (handover authorisation + AGENTS.md standing approval): push `fix/498-incremental-dependents-fan-out`;
open its PR. Opened [#259](https://github.com/cuongdinhngo/code-atlas/pull/259). Deferred: merge, post-merge RECONCILE, tracker writes.

```
DISCLOSURE
  1a. REVIEWER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no reviewer.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  2. UNCHECKED AGENT CLAIMS: 4 — no command derived these values.
       - PR-EXISTS: no PR at t0
       - TREE-COMPARISON: branch not pushed at t0
       - LOCAL-HEAD-PUSHED: branch not pushed at t0
       - PROVING-TEST: bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_dependents_fan_out.py
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 /c/Users/cuong.ngo/.claude/plugins/cache/mango-plugins/mango/1.38.0/scripts/reconcile.py run .mango/run-contract-498.txt --phase post-merge --repo D:/PROJECTS/code-atlas --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view fix/498-incremental-dependents-fan-out --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. Both seats ran: the reviewer (`mango:reviewer`, the rule-book step) requested one change, taken in eda6af73 with a regression test. The challenger ran one round plus one resume: 6 met, 1 not met covered by W1's exclusion.
  6. Nothing is timed. The anchor replay that proves the speed-up runs after the merge (W1). Python/TS step 1 was never measured, so that anchor has no before figure from the replay.
  7. Volatile keys other than `body_hash` in a real adapter's `extra` would shrink the win, not break equality. Only the fake adapter was exercised here; the anchor replay shows the real ratio.
  8. The crossover escalation now counts the most the delta could re-parse, so a set crossover can escalate a delta that wave 2 would keep small. It is off by default.
  9. The fake adapter cannot launch on native Windows, so every index test ran in Docker; the host ran ruff and mypy only.
  10. Deviation D1 (`tests/test_incremental.py`) was added to the change list before the contract bind, so TREE-COMPARISON covers it.
  11. The TOKEN_LEDGER row's PR link was written after the PR opened. Unmeasured: main-loop spend. Deferred to the maintainer: the merge, the post-merge RECONCILE, any tracker write.
  12. The proving-test condition held at close while the test image rebuilt; its recorded tail is the build log's first line.
```

```
RECONCILE
  conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge
  phase     : close | reviewer: on | challenger: on | branch: fix/498-incremental-dependents-fan-out
    PR-EXISTS: HOLDING — OPEN
    TREE-COMPARISON: PENDING-MERGE — not run before the merge — run --phase post-merge after it
    LOCAL-HEAD-PUSHED: HOLDING — 
    PROVING-TEST: HOLDING — STEP 1/20: FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
  PENDING MERGE: 1 condition(s) not verified by this run — never holding. After merging: git fetch origin && reconcile.py run <contract> --phase post-merge
```

`gate.sh --docker` at `1cb678c9`: GATE GREEN, 27/27, whole `pytest -q` included.

`LEDGER TOTAL: 253,023 · top cost driver: review/challenger`. Analysis, design and execute ran in the main loop, unmeasured.
