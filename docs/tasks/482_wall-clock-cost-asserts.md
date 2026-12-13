---
id: 482
slug: wall-clock-cost-asserts
title: "Wall-clock cost asserts keep main's container gate red"
phase: 2
milestone: "Maintenance"
status: done
depends_on: []
---

## Goal

`scripts/gate.sh --docker` on `main` reads `GATE GREEN` again, without loosening what each test
protects: the added cost of the feature it guards stays small.

## Finding

478's container gate at `b1589ada` (2026-12-06) failed its `pytest` job on four wall-clock asserts
alone; everything else, `pip-audit` included, passed. 478 recorded them as a coverage-gap exclusion
that expires when `main`'s container gate passes its `pytest` job.

| Test | Assert |
|---|---|
| `test_install_skew.py::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout` | `seconds < HOOK_TIMEOUT` |
| `test_config_provenance.py::test_the_added_cost_is_one_small_read` | `per_call_ms < 1.0` over 500 calls |
| `test_search_exactness_band.py::test_banding_adds_no_query_and_no_measurable_cost` | `per_call_ms < 5.0` over 200 calls |
| `test_status_during_a_build.py::test_the_probe_costs_one_lock_test_per_call` | `per_call < 0.05` s |
| `test_edge_health_per_language.py::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by` | `per_call_ms < 50.0` over 50 calls |

- The set moves between runs: this ticket's own gate at `7b536dd3` failed the last four rows, and
  `test_install_skew` passed. Fix the family (every `perf_counter` budget in `tests/`), not a list.
- Three were already red in 478's baseline at `2b2241c2`, before its change.
- `test_install_skew` passed in the gate at `da0c0372` and 4 of 4 reruns in the same image: load, not
  code.
- The gate runs `pytest -n auto --dist loadfile` (481), so these asserts share the cores with the
  rest of the suite.

## Scope

Decide per test, and record why: keep the claim but measure it without load (a serial marker, a
retry on a slow sample, a budget relative to a baseline call), or turn a time budget into a count
(calls, reads, lock tests) where the count is the real claim.

## Acceptance criteria

- `scripts/gate.sh --docker` on this ticket's head prints `GATE GREEN`.
- Each listed test still fails when its guarded cost is made large (a sleep or an extra read
  injected in the code under test), shown once per test.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-13
- **Current phase:** finalise
- **Next action:** review — AC1 gate on `08a45a06` (F1–F4 counted, W3/W4), AC2 three reruns, Phase 4
- **Blocked on:** 
- Gate 0: j = 0 — W1, W2 answered by the maintainer
- **KEY:** 482 · **work_doc_mode:** embed · Run mode: `/mango:autorun 482 --no-reviewer` — `REVIEWER: OFF` · `CHALLENGER: ON` ·
  `cost_tier: standard`. Handover: the AGENTS.md standing approval (push `fix/482-wall-clock-cost-asserts`, open its PR); nothing else.
- Branch `fix/482-wall-clock-cost-asserts` from `main@7397e130`. Contract `.mango/run-contract-482.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far: refine exposure-checker (`challenger`) 52,921 subagent tokens as the host reports them; main loop unmeasured.
  Budget: call-ceiling unknown (ledger rows record the fresh split unmeasured; no token budget supplied).

## Phase 0 — refine

`PREMISE: 6 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 3 claim(s) surfaced | 0 by symbol | 2 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 10 unresolved surfaced | 2 want-decision asked | 8 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: the five `tests/…::test_…` functions in the Finding table and `scripts/gate.sh`.

By handle: `the-baseline-runs-what-the-ac-names` (478-C1) — the baseline runs `scripts/gate.sh --docker`, not `pytest`
alone; `per-call-hook-reads-the-cheapest-signal` (454-C1) — a fixture timing proves nothing about the anchor, so a cost
test proves a shape (calls, reads), and its time bound is a backstop. By area: 477-C1 — build the test image from a clone
when the checkout is a worktree (this run is not in a worktree).

The exposure-checker (1 ticket-blind dispatch) raised five items and one tightening; each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | the family's boundary | how | every wall-clock assert in `tests/`, not only the five listed (ticket "Fix the family (every `perf_counter` budget in `tests/`), not a list") |
| H2 | the method per test | how | chosen per test with its reason recorded: serial, a retry on a slow sample, a budget relative to a baseline call, or a count (ticket Scope) |
| H3 | where the mutation proof is owed | how | the five listed tests (ticket AC "Each listed test"), and any family member whose assert changes, because the AC's reason applies to it equally ⟵X tightening |
| H4 | the AC's gate | how | `scripts/gate.sh --docker` on the ticket's head (ticket AC) |
| H5 | liveness deadlines vs added-cost budgets | how | both are in the family; a deadline (a hook timeout, a wedge bound) cannot become a count, so it stays time-based under H2 (ticket Scope; `tests/test_install_skew.py:29` `HOOK_TIMEOUT`) |
| H6 | new test infrastructure | how | prefer in-test mechanisms (relative budget, count, in-test retry) over a new dependency; a serial pass changes `ci.yml` and `gate.sh` together (`pyproject.toml` dev deps; `tests/test_ci_and_gate_agree.py`; AGENTS.md "The gate mirrors `ci.yml`") ⟵X3 |
| H7 | CI as well as the gate | how | every change applies to both, through the same test files (`tests/test_ci_and_gate_agree.py`) ⟵X4 |
| H8 | docs and ledger | how | the task file, BACKLOG row and `docs/TOKEN_LEDGER.md` row (R7.2, R7.6) ⟵X5 |
| W1 | **what counts as done, given a set that moves** | want — resolved by human (2026-12-12): **Green + 3 family reruns** | acceptance bar: `GATE GREEN` once on the head, then the family's test files run 3 more times under the gate's `-n auto --dist loadfile` load in the container, all passing ⟵X1 |
| W2 | **a guard against new raw wall-clock asserts** | want — resolved by human (2026-12-12): **Add a guard test** | one shared timing helper in `tests/` plus a test that fails on a raw elapsed-time assert outside it ⟵X2 |

### Questions put to the maintainer (verbatim; answered 2026-12-12)

1. **W1 — what counts as done?** **(a) Green + 3 family reruns — Recommended, 8/10**: `gate.sh --docker` prints
   GATE GREEN once on the head, then the timing-family files run 3 more times under the gate's parallel load in the
   container, all passing; **(b) One GATE GREEN — 6/10**: the ticket's AC as written, cheap, but it cannot tell a real
   fix from one lucky run; **(c) Three full gates green — 5/10**: strongest, about an hour of container time per check.
2. **W2 — a guard against new raw wall-clock asserts?** **(a) Add a guard test — Recommended, 8/10**: one shared helper
   and a small test that fails on a raw elapsed-time assert outside it; **(b) No guard, fix only — 5/10**: smaller,
   but nothing stops the next ticket from bringing the flake back.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-12 | W1 → Green + 3 family reruns | by human |
| 2026-12-12 | W2 → Add a guard test | by human |

## Phase 1 — analysis

`PREMISE: 6 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 3 claim(s) surfaced | 0 by symbol | 2 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)
`SECTIONS: 4 found (Goal · Finding · Scope · Acceptance criteria) | 4 decomposed | ROWS: C=3 R=3 G=2 AC=5`
`CLARIFICATION: 10 raised | 8 self-resolved (cited) | 2 for human decision`
`TRACK: backend — 0/29 touched files under UI paths`
`SCOPE: L`
`TIER: full`
`STRUCTURE: native`

The two for human decision are W1–W2, answered by the maintainer on 2026-12-12 (Decision log) — Gate 0 cleared.
`Finding` and `Scope` are not in `ticket_header_schema`; `Finding` is decomposed as C (facts that constrain the fix),
`Scope` as R (it is the deliverable).

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "`scripts/gate.sh --docker` on `main` reads `GATE GREEN` again" | the container gate's `pytest` job passes on the branch head, so it does on `main` after the merge | gate.sh:174 | ✅ |
| G2 | Goal | "without loosening what each test protects: the added cost of the feature it guards stays small" | each assert still fails when its guarded cost grows (AC3, AC4); no budget is raised to make it pass | — | ✅ |
| C1 | Finding | "The gate runs `pytest -n auto --dist loadfile` (481), so these asserts share the cores" | the fix holds under that load; it does not drop `-n` for the whole suite | gate.sh:174; ci.yml:228 | ✅ |
| C2 | Finding | "The set moves between runs … Fix the family (every `perf_counter` budget in `tests/`), not a list" | every wall-clock assert in `tests/`, inventory below (N = 38) (H1) | grep + read, below | ✅ |
| C3 | Finding | "`test_install_skew` passed … 4 of 4 reruns in the same image: load, not code" | product code is not the cause; the change is test-side, `code_atlas/` untouched | 478 Phase 3 | ✅ |
| R1 | Scope | "Decide per test, and record why" | the design's per-item table names each test's method and reason (H2) | — | ✅ |
| R2 | Scope | "keep the claim but measure it without load … or turn a time budget into a count" | four methods, chosen per item; in-test, no new dependency (H6); a count where one exists already | test_server_identity_is_live.py:245 (relative-margin precedent) | ✅ |
| R3 | W2 | "one shared timing helper in `tests/` plus a test that fails on a raw elapsed-time assert outside it" | the helper owns every elapsed measurement; the guard reads test sources with `ast` (R6.7), is seen red on a raw assert (R6.5), and asserts its sweep is non-empty | R6.5, R6.7 | ✅ |
| AC1 | AC | "`scripts/gate.sh --docker` on this ticket's head prints `GATE GREEN`" | one full container gate on the head | gate.sh | ✅ |
| AC2 | W1 | "the family's test files run 3 more times under the gate's `-n auto --dist loadfile` load in the container, all passing" | 3 reruns of the family files in the gate image, each green | W1 | ✅ |
| AC3 | AC | "Each listed test still fails when its guarded cost is made large … shown once per test" | per item, 5 rows: F1–F4, F24 each red once with a sleep or extra read injected in the code under test (R6.8) | inventory | ✅ |
| AC4 | H3 | "any family member whose assert changes" | the same red run for each other changed item | H3 | ✅ |
| AC5 | W2 + R6.5 | "a test that fails on a raw elapsed-time assert" | the guard's red run on a planted raw assert, and its non-empty-sweep assert | R6.5 | ✅ |

AC values are falsifiable (a gate verdict line, pass/fail of named tests, red runs recorded); no manual-check exclusion.

**Universal inventory — C2, every wall-clock assert in `tests/` (N = 38), one row each.** ⟵ listed in the ticket.

*Added cost, per call, absolute budget:*
F1 `test_config_provenance.py:252` <1 ms ×500 ⟵ · F2 `test_search_exactness_band.py:185` <5 ms ×200 ⟵ ·
F3 `test_status_during_a_build.py:84` <50 ms ×200 ⟵ · F4 `test_edge_health_per_language.py:227` <50 ms ×50 ⟵ ·
F5 `test_coverage_keys_on_indexed.py:149` <50 ms ×200 · F6 `test_find_orphans_refuses_what_it_cannot_answer.py:230` <250 ms ×20 ·
F7 `test_impact_modules_seed_refusal.py:204` <250 ms ×20 · F8 `test_impact_path_seed.py:160` <250 ms ×20 ·
F9 `test_relation_unmodelled_for_language.py:254` <25 ms ×100 · F10 `test_skipped_suffix_names_the_cost.py:226` <25 ms ×50 ·
F11 `test_build_progress.py:186` <10 ms ×500 · F12 `test_scope_change_escalates.py:114` <5 s ×3 · F13 `test_grep_guard.py:142` median of 5 <50 ms.

*One call, absolute budget:*
F14 `test_edge_health_per_language.py:261` <4 s over 200k edges · F15 `test_external_records.py:366` <5 s ·
F16 `test_onboarding_quality_gate.py:189` <2 s · F17 `test_write_time_signal.py:48` <1 s · F18 `test_contract_rebuild_refusal.py:105` <1 s ·
F19 `test_status_during_a_build.py:72` <1 s · F20 `test_store.py:956` <1 s · F21 `test_wiki_before_change.py:421` <2 s per MiB.

*Liveness — returns well inside a deadline, or does not wait:*
F22–F24 `test_install_skew.py:81,92,122` <`HOOK_TIMEOUT` 10 s (F24 ⟵) · F25 `test_gitutil_git_subprocess_wedge.py:155` <10 s ·
F26–F27 `test_indexer.py:425,453` <30 s · F28–F32 `test_reads_during_a_refresh.py:171,188,242,252,261` <1 s ·
F33–F34 `test_incremental_publishes_once.py:103,133` <1 s.

*Already relative to a same-run baseline (in the family; the guard must accept them):*
F35–F36 `test_server_identity_is_live.py:245,251` ×4 margin · F37 `test_sibling_ranking.py:193` ×3 · F38 `test_teammate_without_code_atlas.py:122` median minus `true`.

*Out of the family, with reason:* lower bounds `test_store.py:696` (≥0.5 s) and `test_reads_during_a_refresh.py:302` (≥0.3 s)
— load can only make them pass; polling deadlines in 13 files (`while time.monotonic() < deadline`) — they bound a wait
and assert the waited-for state, not a cost; `test_query_cli.py:172` — printed, never asserted.

**Cause (concurrency).** Every F1–F34 takes one sample, or one mean over a loop, and compares it with an absolute
bound. Under `-n auto --dist loadfile` (481) the worker shares the cores with the rest of the suite, so the time
measures the neighbours as much as the code. Load only ever adds time: the minimum over repeated rounds is the
honest estimate of the unloaded cost, and a ratio to a baseline call measured in the same round cancels the
machine. Several items already prove the shape by count beside the time (F2, F4, F9, F10 trace exactly one
statement), so their time is a backstop for what the count cannot see.

**Blast radius.** `tests/` only: 25 test files carrying F1–F34, one new helper module, one new guard test. No
`code_atlas/`, adapter, schema, contract, workflow or `gate.sh` change (H6 keeps the fix in-test, so `ci.yml` and
`gate.sh` stay in step untouched). Docs: this task file, `docs/BACKLOG.md` row, `docs/TOKEN_LEDGER.md` row,
and AGENTS.md's expected test count (R7.2, H8). One repo (`app`).

`RULE SECTIONS: 3 applicable — 3 by change-type | 0 by recalled handle — §6 (change-type) ✅ R6.5 the new guard is run red on a planted raw assert and asserts its sweep is non-empty and each changed assert is run red under an injected cost and R6.7 the guard reads test sources with ast and derives the test files by walking tests/ and R6.8 the AC3 red runs reach the cost the test names, §7 (change-type) ✅ R7.2 R7.6 the task file and BACKLOG row and TOKEN_LEDGER row and the AGENTS.md expected count move in this change and R7.5 every comment stays at most 3 lines, §8 (change-type) ✅ R8.2 no dependency is added because the retry and the ratio live in the helper (H6)`

Not applicable: §1 because no file under `code_atlas/` changes, §2 because no adapter changes, §3 because no contract
or vocabulary changes, §4 because no core code changes, §5 because no error path changes, §9 because no subprocess,
path, tool or workflow changes. The two recalled handles (478-C1, 454-C1) are `proposed` claims, not rulebook sections.

`BASELINE: red — 5 failed, all in the family: F1 test_config_provenance::test_the_added_cost_is_one_small_read, F2 test_search_exactness_band::test_banding_adds_no_query_and_no_measurable_cost (6.35 ms against 5.0), F3 test_status_during_a_build::test_the_probe_costs_one_lock_test_per_call (71.2 ms against 50), F4 test_edge_health_per_language::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by, F38 test_teammate_without_code_atlas::test_the_gate_adds_no_measurable_start_up`

Ran at 7397e1305dce66b47afc4e2f8aecf59d56a6dc6e (pre-change) — image built by `gate.sh --docker` from the clean checkout at that commit (not a worktree, so 477-C1 does not apply).
```
$ sh scripts/gate.sh --docker
      5 failed, 6692 passed, 9 skipped in 401.90s (0:06:41)
  FAIL pytest -q (whole files per worker, 481)
  25 passed · 1 failed · 0 skipped
GATE RED — 1 check(s) failed (container gate)
```
Every other gate check passed, `pip-audit` included. F38 is already relative (median spawn minus `true`'s) and still
red: a 5 ms difference of two subprocess medians is inside the load's noise, so "already relative" does not exempt
an item. This red set is the change's target, not a baseline exclusion; done is W1's bar on the head.

## Phase 2 — design

`HANDLES: 2 recalled | 1 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

Ran at 7397e1305dce66b47afc4e2f8aecf59d56a6dc6e (pre-change)

- `the-baseline-runs-what-the-ac-names` — traced: `sh scripts/gate.sh --docker` → `5 failed, 6692 passed, 9 skipped`,
  `GATE RED — 1 check(s) failed (container gate)` (Phase 1 BASELINE). The AC's command is the baseline, and the same
  command closes AC1.
- `per-call-hook-reads-the-cheapest-signal` — does not apply because the change adds no hook and no product read path;
  it changes only how tests measure the paths that exist.

**Design-time trace — every elapsed-time measurement in `tests/`, read with `ast`** (the guard's own rule, so the
change list and the guard see the same set):

Ran at 7397e1305dce66b47afc4e2f8aecf59d56a6dc6e (pre-change)
```
$ python clock_scan.py   # BinOp Sub whose left side calls perf_counter/monotonic/time; tests/fixtures/ skipped
tests/test_build_progress.py [183]            tests/test_install_skew.py [67, 299]
tests/test_config_provenance.py [251]         tests/test_onboarding_quality_gate.py [189]
tests/test_contract_rebuild_refusal.py [95]   tests/test_query_cli.py [172]
tests/test_coverage_keys_on_indexed.py [148]  tests/test_reads_during_a_refresh.py [145]
tests/test_edge_health_per_language.py [226, 257]  tests/test_relation_unmodelled_for_language.py [253]
tests/test_external_records.py [363]          tests/test_scope_change_escalates.py [113]
tests/test_find_orphans_refuses_what_it_cannot_answer.py [229]  tests/test_search_exactness_band.py [184]
tests/test_gitutil_git_subprocess_wedge.py [149]  tests/test_server_identity_is_live.py [234, 239, 250]
tests/test_grep_guard.py [141]                tests/test_sibling_ranking.py [166]
tests/test_impact_modules_seed_refusal.py [203]  tests/test_skipped_suffix_names_the_cost.py [225]
tests/test_impact_path_seed.py [159]          tests/test_status_during_a_build.py [67, 83]
tests/test_incremental_publishes_once.py [99, 129]  tests/test_store.py [685, 956]
tests/test_indexer.py [423, 451, 472]         tests/test_teammate_without_code_atlas.py [116]
tests/test_wiki_before_change.py [421]        tests/test_write_time_signal.py [44]
28 files 37 sites
```
It finds two asserts analysis's regex missed: **F39** `test_indexer.py:472` <30 s and **F40** `test_install_skew.py:299`
<`HOOK_TIMEOUT` (both liveness). The inventory is **N = 40**; the 28 files are the change list. The out-of-family
measurements (lower bounds, the print-only `test_query_cli.py:172`) move to the helper too, because the guard forbids
a raw elapsed anywhere in `tests/`; their asserts do not change.

**Approach.** One module, `tests/timing.py`, owns every elapsed measurement in `tests/`:
- `fastest(call, *, under=None, rounds=5, calls=1) -> (result, seconds)`: runs `calls` calls per round and returns the
  best round's mean seconds per call, stopping at the first round under `under`. Load only adds time, so the best
  round is the honest estimate of the unloaded cost; a real regression is slow in every round and still fails. On
  an unloaded host it costs one round, as today.
- `timed(call) -> (result, seconds)`: one call, one sample, for an assert that keeps a single sample on purpose.
Each test keeps its own `assert seconds < BUDGET, msg` with the budget unchanged, so the claim reads where it did.
`tests/test_wall_clock_asserts.py` is W2's guard: it walks `tests/` (minus `tests/fixtures/` and `tests/timing.py`),
parses each file with `ast`, and fails naming `file:line` for any subtraction whose left side calls a clock; it asserts
its sweep is non-empty and that the same detector finds the shape inside `tests/timing.py` (positive control); a
planted raw assert is flagged (red arm, R6.5). The helper's own tests: best-of stops early, and an injected sleep in
every round still fails the budget.

**Per item — method and why (R1).** B*n* = `fastest(under=budget, rounds=n)`; R*n* = `fastest(rounds=n)` with no
`under`, for a ratio measured in the same run; T = `timed`, one sample kept.

| Items | Method | Why |
|---|---|---|
| F1–F11 (per-call loops) | B5, same `calls` and budget | side-effect-free reads; the best of up to 5 rounds removes the neighbours, a slow path stays slow |
| F12 no-op build ×3 | B3, `calls=1` | a no-op build changes nothing; the mean of 3 becomes the best of up to 3 |
| F13 grep guard, median of 5 | B5, `calls=1` | the median of 5 already tolerated 2 slow runs; best-of tolerates 4 |
| F14–F21 (one call) | B3, `calls=1` | each call is repeatable without side effects (a read, a refusal that builds nothing, a lock probe, a parse) |
| F22–F24, F40 install-skew hook / start | B2 | the listed red (478); a silent adapter is slow every run, so a second run cannot rescue a hang |
| F28–F32 reads while held | B3 | a read under a held lock; the wait it guards against is 5 s in every round |
| F25 git wedge, F26–F27 + F39 builds, F33–F34 probes inside one build | T | a retry would re-run a thread kill or a whole build; their bounds are ≥ 5× the expected time and none has been red |
| F35–F37 ratios | R5 (`calls` as today) | both sides measured with best-of in the same run; the margins (×4, ×3) stay |
| F38 hook spawn minus `true` | R25, `calls=1` | the median of 25 becomes the fastest of 25 on both sides; red at base, the median carries the load |

`HANDLES` closed above. **Assumptions:** load only adds time to a CPU-bound call, so the best round is never faster
than the code allows — **verified** (a wall-clock interval cannot be shortened by contention; it is the premise of
`timeit`'s "use the min" guidance); best-of keeps each guard able to fail — **novel-untested** here, so the proving
plan shapes it as a red run per changed item with the cost injected (AC3, AC4), not as an argument.

**Smallest change-list**

| File/area | Change | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| `tests/timing.py` | new: `fastest`, `timed` | every timing test imports it | R2, R3 | — |
| `tests/test_wall_clock_asserts.py` | new: the guard and the helper's tests (proving test) | none identified | R3, AC5 | — |
| `tests/test_config_provenance.py` | F1 → B5 | none identified | C2, R1, AC3 | 1/40 |
| `tests/test_search_exactness_band.py` | F2 → B5 | none identified | C2, R1, AC3 | 2/40 |
| `tests/test_status_during_a_build.py` | F3 → B5, F19 → B3 | none identified | C2, R1, AC3, AC4 | 4/40 |
| `tests/test_edge_health_per_language.py` | F4 → B5, F14 → B3 | none identified | C2, R1, AC3, AC4 | 6/40 |
| `tests/test_coverage_keys_on_indexed.py` | F5 → B5 | none identified | C2, R1, AC4 | 7/40 |
| `tests/test_find_orphans_refuses_what_it_cannot_answer.py` | F6 → B5 | none identified | C2, R1, AC4 | 8/40 |
| `tests/test_impact_modules_seed_refusal.py` | F7 → B5 | none identified | C2, R1, AC4 | 9/40 |
| `tests/test_impact_path_seed.py` | F8 → B5 | none identified | C2, R1, AC4 | 10/40 |
| `tests/test_relation_unmodelled_for_language.py` | F9 → B5 | none identified | C2, R1, AC4 | 11/40 |
| `tests/test_skipped_suffix_names_the_cost.py` | F10 → B5 | none identified | C2, R1, AC4 | 12/40 |
| `tests/test_build_progress.py` | F11 → B5 | none identified | C2, R1, AC4 | 13/40 |
| `tests/test_scope_change_escalates.py` | F12 → B3 | none identified | C2, R1, AC4 | 14/40 |
| `tests/test_grep_guard.py` | F13 → B5 | none identified | C2, R1, AC4 | 15/40 |
| `tests/test_external_records.py` | F15 → B3 | none identified | C2, R1, AC4 | 16/40 |
| `tests/test_onboarding_quality_gate.py` | F16 → B3 | none identified | C2, R1, AC4 | 17/40 |
| `tests/test_write_time_signal.py` | F17 → B3 | none identified | C2, R1, AC4 | 18/40 |
| `tests/test_contract_rebuild_refusal.py` | F18 → B3 | none identified | C2, R1, AC4 | 19/40 |
| `tests/test_store.py` | F20 → B3; the lower bound at :685 → `timed` | none identified | C2, R1, AC4 | 20/40 |
| `tests/test_wiki_before_change.py` | F21 → B3 | none identified | C2, R1, AC4 | 21/40 |
| `tests/test_install_skew.py` | F22–F24, F40 → B2 (`_run_hook` returns via the helper) | every test in the file calls `_run_hook` | C2, R1, AC3, AC4 | 25/40 |
| `tests/test_gitutil_git_subprocess_wedge.py` | F25 → T | none identified | C2, R1 | 26/40 |
| `tests/test_indexer.py` | F26, F27, F39 → T | none identified | C2, R1 | 29/40 |
| `tests/test_reads_during_a_refresh.py` | F28–F32 → B3 (its `_timed` goes; the lower bound at :302 → `timed`) | every caller of `_timed` in the file | C2, R1, AC4 | 34/40 |
| `tests/test_incremental_publishes_once.py` | F33–F34 → T | none identified | C2, R1 | 36/40 |
| `tests/test_server_identity_is_live.py` | F35–F36 → R5 | none identified | C2, R1, AC4 | 38/40 |
| `tests/test_sibling_ranking.py` | F37 → R5 (its `_per_call` goes) | every caller of `_per_call` in the file | C2, R1, AC4 | 39/40 |
| `tests/test_teammate_without_code_atlas.py` | F38 → R25 | none identified | C2, R1, AC4 | 40/40 |
| `tests/test_query_cli.py` | the print-only elapsed → `timed` | none identified | R3 | — |
| `docs/tasks/482_wall-clock-cost-asserts.md` | working doc, status | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/BACKLOG.md` | 482 row removed (done); 489's dependency on 482 met | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/TOKEN_LEDGER.md` | 482 spend row | `test_backlog_bookkeeping.py` | R7.2 | — |
| `AGENTS.md` | the expected test count, re-measured (replaced, R7.6) | `test_doc_size_budget.py`, `test_agent_chain_budget.py` | R7.2 | — |
| `docs/LESSONS.md` | a durable lesson, if finalise records one | — | R7.2 | — |

**Rule compliance.** R6.5: the guard is run red on the pre-change tree (28 files) and on a planted assert, and asserts
its sweep is non-empty; each changed item is run red with its cost injected. R6.7: the guard parses with `ast` and
derives the files by walking `tests/`, never a list. R6.8: the red runs reach the cost each test names. R8.2: no
dependency. R7.5: comments ≤ 3 lines. R7.6: AGENTS.md's count is replaced, not appended. R4.2 does not bind tests.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | integration (container gate) | integration: `sh scripts/gate.sh --docker` on the head, `GATE GREEN` | n/a | ✅ |
| AC2 | runtime (load) | integration: the gate image's `pytest -q -n auto --dist loadfile` run 3 more times — the whole suite, a superset of W1's family files under the same load | n/a | ✅ |
| AC3 | runtime (the guarded cost) | integration: each listed test run with a sleep injected in its code under test, recorded red | n/a | ✅ |
| AC4 | runtime (the guarded cost) | integration: the same red run for every other B/R item | n/a | ✅ |
| AC5 | logic (source shape) | unit: the guard on the pre-change tree (red), on a planted assert (red), on the head (green) | n/a | ✅ |
| R3 | logic | unit: `tests/test_wall_clock_asserts.py` helper tests | n/a | ✅ |

The T items (F25–F27, F33–F34, F39) keep their single sample by design (table above), so AC4 does not owe them a red
run: their assert does not change. No AC is input-shape-dependent: each expected output is a verdict line or a pass/fail
written down before running.

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

478's recorded exclusion ("expiry: when `scripts/gate.sh --docker` on `main` passes its `pytest` job", seen: 478) is
the one this ticket discharges once AC1 holds on `main`.

**Proving test:** `tests/test_wall_clock_asserts.py` — `python -m pytest -q -p no:cacheprovider tests/test_wall_clock_asserts.py` (any host).
**Regression guards:** `tests/test_config_provenance.py`, `tests/test_search_exactness_band.py`, `tests/test_status_during_a_build.py`, `tests/test_edge_health_per_language.py`, `tests/test_coverage_keys_on_indexed.py`, `tests/test_find_orphans_refuses_what_it_cannot_answer.py`, `tests/test_impact_modules_seed_refusal.py`, `tests/test_impact_path_seed.py`, `tests/test_relation_unmodelled_for_language.py`, `tests/test_skipped_suffix_names_the_cost.py`, `tests/test_build_progress.py`, `tests/test_scope_change_escalates.py`, `tests/test_grep_guard.py`, `tests/test_external_records.py`, `tests/test_onboarding_quality_gate.py`, `tests/test_write_time_signal.py`, `tests/test_contract_rebuild_refusal.py`, `tests/test_store.py`, `tests/test_wiki_before_change.py`, `tests/test_install_skew.py`, `tests/test_gitutil_git_subprocess_wedge.py`, `tests/test_indexer.py`, `tests/test_reads_during_a_refresh.py`, `tests/test_incremental_publishes_once.py`, `tests/test_server_identity_is_live.py`, `tests/test_sibling_ranking.py`, `tests/test_teammate_without_code_atlas.py`, `tests/test_query_cli.py`, `tests/test_backlog_bookkeeping.py`, `tests/test_doc_size_budget.py`, `tests/test_agent_chain_budget.py`.
Rollback: revert the squash commit; tests only, nothing persisted. One repo, no porting.
`SCOPE: L` holds (30 test files, 4 docs; no code path changes). Not an outgrown ticket: L was declared at Gate 1 and
the two added items are the same class.

## Phase 3 — execute

Branch `fix/482-wall-clock-cost-asserts`, cut from 7397e130. Commits: `b86acd95` helper + 28 files, `d57651ce` guard.
`implementer` dispatched for the 28 files (193,099 subagent tokens). The main loop wrote `tests/timing.py` and the guard
and made two corrections after the hand-back (below).

**Proving test, fails without the change** — the guard plus the helper on the base tree, no other file changed:

Ran at 7397e1305dce66b47afc4e2f8aecf59d56a6dc6e (pre-change)
```
$ python -m pytest -q -p no:cacheprovider tests/test_wall_clock_asserts.py
E       AssertionError: measure through tests/timing.py, not a raw clock:
E         tests/test_build_progress.py:183
E         tests/test_config_provenance.py:251
  … 37 sites in 28 files, the design-time trace exactly …
E         tests/test_write_time_signal.py:44
1 failed, 7 passed in 1.02s
```

**Passes with it, and AC3/AC4 red when the measured call is slow.** The current-tree runs are under *Evidence on the
reviewed tree* below. History: at `d57651ce` the guard passed (8 passed, ruff/mypy clean). `probe_slow`, a plugin
outside the repo, slowed every measured call: `1.5 × under` for a B item, +10 ms on the candidate side for an R item.
It turned 32 of the 37 tests that call `fastest` red. The 5 not red were 4 `install_skew` callers that assert no time, and
`sibling_ranking`, whose +10 ms falls inside its ×3 margin under load. Run alone, `sibling_ranking` is red.

**Verification sweep.**
- Axis 1: `git status` lists 31 paths: `tests/timing.py`, the guard, the 28 files and this doc. All of them are in the
  approved list and bound as `CHANGED_PATHS`. The guard is the stray-reference check (0 raw sites). Ruff is clean on
  every touched file. The formatter was not run over the pre-existing files.
- Axis 2: every Approach bullet is `implemented-as-approved`. That covers `fastest`/`timed` as specified, the per-item
  methods in the table, budgets and messages kept, and the guard with its non-empty sweep and positive control.
  Two corrections on the implementer's hand-back keep it so. (1) `test_build_progress` was publishing a fixed
  `done=499` line, and it now publishes a distinct index per call again (`itertools.count`), as the base did.
  (2) Line lengths and a mypy `func-returns-value` were fixed in the guard.
  **Deviation (recorded, for review):** the `install_skew` `_run_hook` helper is shared, so its non-asserting callers
  also run the hook up to twice when a round is over `HOOK_TIMEOUT`. The design named that file's blast radius ("every
  test in the file calls `_run_hook`"). The probe run shows those callers pass with the second run.

  *Superseded by `ce046d92`:* `_run_hook` takes `rounds=1` by default, and only the three callers that assert time pass `rounds=2`. The non-asserting callers now run the hook once.

### Design-invalidation — F1–F3 (re-gated 2026-12-13)

**Finding.** The gate on `d57651ce` was red: `3 failed, 6702 passed, 9 skipped`. The base had 5 failed, and F4 and F38 now pass. The three still failing:
`test_search_exactness_band.py:183` `5.289 ms/call` (base 6.350), `test_status_during_a_build.py:79` `58.263 ms per status call` (base 71.153), and `test_config_provenance::test_the_added_cost_is_one_small_read`.
Best of five rounds cannot help when `-n auto` keeps every core busy for the whole run. The design premise "the minimum of rounds is the
unloaded cost" is false for these three tight absolute budgets.

**Re-gate.** The maintainer was asked (W3) and chose **time → count**: the ticket's allowed per-test decision, and it stays inside the three files.
- F1 `config_provenance`: counts `config.read_bytes`, one project-file read per `config_stale` call, over 3 calls.
- F2 `search_exactness_band`: keeps the existing one-statement trace and drops the ms assert.
- F3 `status_during_a_build`: lock tests per status call, counted at 1 file and at 21 files, must be equal. A status call makes 2 probes, and per row means it grows with the files.
Rejected: a serial pass in the gate and CI (touches `gate.sh`/`ci.yml`, outside the list) and a same-round ratio (there is no natural baseline).
Commits `22f423bd`, `66e645a1`. `probe_count` (scratch) charges one extra unit on each path, and each test goes red. The runs are under *Evidence on the reviewed tree*.

**Second re-gate — F4 and F24 (2026-12-13).** The gate on `66e645a1` was red: `2 failed, 6703 passed, 9 skipped`.
The two failures were `test_edge_health_per_language.py:225` `50.442 ms per verbose answer` and
`test_install_skew::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout`. The gate log cuts off the
latter's detail. A full run in the same image straight after was green: `6705 passed, 9 skipped in 371.85s`.
This is load, not code. The maintainer chose (W4): F4 goes to a count, because its existing trace, one statement
with no `GROUP BY`, is the claim. Silent-boot gets `rounds=3`, since it has no side effect to repeat.
Commit `08a45a06`. `probe_count` gains a `GROUP BY` statement in `stamped_edge_health_by_language`.

### Evidence on the reviewed tree

The guard, the counts going red and green, the slow probe and the sibling run alone:

Ran at c69dc436bc52343e7159645c8b5b83d5bd8ac2fa
```
$ python -m pytest -q -p no:cacheprovider tests/test_wall_clock_asserts.py
8 passed in 1.01s
$ docker run … code-atlas-test pytest -q -p probe_count <search, status, config, edge_health tests>
E       assert 2 == 1
E       assert 23 == 3
E       assert [PosixPath('/...-atlas.toml')] == [PosixPath('/...-atlas.toml')]
E       assert 2 == 1
4 failed in 0.53s
$ docker run … code-atlas-test pytest -q <the 4 converted files> tests/test_install_skew.py tests/test_wall_clock_asserts.py
69 passed in 22.51s
$ docker run … code-atlas-test pytest -q -p probe_slow -n auto --dist loadfile <the files that import tests.timing>
29 failed, 387 passed, 1 skipped in 270.89s (0:04:30)
37 called | 30 red | 7 not red          (per-worker JSON; the 30-vs-29 gap is unexplained)
NOT RED: tests/test_wall_clock_asserts.py::test_fastest_keeps_the_best_round
NOT RED: tests/test_wall_clock_asserts.py::test_a_cost_paid_in_every_round_still_fails_the_budget
NOT RED: tests/test_wall_clock_asserts.py::test_fastest_refuses_no_rounds
NOT RED: tests/test_install_skew.py::test_the_hook_is_silent_about_adapters_when_the_contracts_match[contracts-match]
NOT RED: tests/test_install_skew.py::test_the_hook_is_silent_about_adapters_when_the_contracts_match[no-adapter]
NOT RED: tests/test_install_skew.py::test_the_hook_launches_nothing_and_says_nothing_with_no_index
NOT RED: tests/test_install_skew.py::test_a_refused_build_speaks_for_an_adapter_the_launch_cannot_answer_for
$ docker run … pytest -q -p probe_slow tests/test_sibling_ranking.py -k measurable_cost
1 failed, 7 deselected in 23.41s
```
Not red, by design: 3 tests of the helper itself, and 4 `install_skew` callers that assert no time. Every budget or ratio assert goes red.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON` — ticket-blind, with the raw ticket above the separator plus the branch as the payload.

**Round 1 at `d57651ce`.** 6 rebuilt, 3 met, 0 not met, 3 can't tell. Can't tell: gate green, per-test fail-when-large, and the per-test record, all held in this doc. Its defects, adjudicated:
1. `_run_hook` retry side effects: taken (`ce046d92`).
2. The median-to-best-of change in grep_guard and teammate softens a statistic. Kept: the design ratified best-of for every B/R item, and both still go red under `probe_slow`.
3. and 6. Ratio tests and scope are fine.
4. The repeated reads in reads_during_a_refresh are SELECTs on a published index, so they have no side effect.
5. T items stay one-sample: that is the design.
7. The guard does not detect `x - clock()` or `datetime.now()`. A grep of `tests/` finds no such site; the one hit is the guard's own negative control.

**Round 2: re-dispatched**, because W3/W4 changed behaviour. It covered the delta `d57651ce..08a45a06`, plus one resume carrying the probe output above, which is test output and not design. R4 moved from can't tell to met.

CHALLENGER VERDICT: 5 requirement(s) rebuilt | 5 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

Caveat it raised and I accept: a bare latency injection no longer fails the four counted tests. The ticket allows time-to-count where the count is the claim.

**Scope.**
- File axis: `git diff --name-only main..HEAD` lists 35 paths, all bound in `CHANGED_PATHS`.
- Behaviour axis: two deviations, both re-gated by the maintainer (W3, W4), above.

**AC1 and AC2 at the reviewed tree:**

Ran at c69dc436bc52343e7159645c8b5b83d5bd8ac2fa
```
$ sh scripts/gate.sh --docker
  26 passed · 0 failed · 0 skipped
GATE GREEN — all 26 checks passed (container gate)
$ docker run --rm code-atlas-test pytest -q -n auto --dist loadfile     (×3)
6705 passed, 9 skipped in 365.53s (0:06:05)
6705 passed, 9 skipped in 425.35s (0:07:05)
6705 passed, 9 skipped in 422.73s (0:07:02)
```
Base `7397e130` was red: 5 failed. Delta-green, and 478's exclusion is discharged.

**Clean? yes: clean (challenger only — REVIEWER: OFF).** Reviewed at c69dc436bc52343e7159645c8b5b83d5bd8ac2fa. Reviewed files: the 35 paths above. Working doc: `docs/tasks/482_wall-clock-cost-asserts.md`.

`proof.py run --base 7397e130 --head c69dc436`, verbatim:
```
PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not green@head | 0 flaky | 1 could-not-run
    (the command): could-not-run — no preset for this runner (unittest only)
```
Exit 3, disclosed below. Phase 3 holds the fails-without run (`Ran at 7397e130 (pre-change)`).

## Phase 5 — finalise

Stale-review guard: `git diff --name-only c69dc436..HEAD` holds only this working doc, which is exempt.

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| refine exposure-checker | mango:challenger | 52,921 |
| execute | mango:implementer | 193,099 |
| review round 1, ticket-blind | mango:challenger | 77,669 |
| review round 2 on the delta, plus a resume with the probe output | mango:challenger | 63,338 |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 387,027 · top cost driver: execute/implementer

### Durable lesson

One lesson, **482-C1** (`count-the-cost-not-the-clock`), written to `docs/LESSONS.md` in `c69dc436` as a first sighting.

CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified
RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)
FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0

### Outward actions

The handover authorises two: pushing `fix/482-wall-clock-cost-asserts`, and opening its PR against `main`. Not done, because they fall outside it: a merge, a PR comment, and deleting any branch.

DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON. Round 1 at `d57651ce`: 3 met, 3 can't tell. Round 2 on the delta: 5 met. Its caveat stands: a bare added latency no longer fails the four counted tests.
  2. UNCHECKED AGENT CLAIMS: 0 — no command derived these values.
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run. It has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`. After merging, run: `gh pr view fix/482-wall-clock-cost-asserts --json state,headRefOid,mergeCommit > pr.json`, then `reconcile.py run .mango/run-contract-482.txt --phase post-merge --repo . --pr pr.json`.
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. Behaviour moved beyond the first Gate 2 twice, with the maintainer deciding each time (W3, W4). Four per-call ms budgets are now counts, and silent-boot runs 3 rounds.
  6. `proof.py` could-not-run (no preset for this runner). Fails-without and passes-with are Phase 3's pasted runs.
  7. Of 37 `fastest` callers, 30 go red under `probe_slow`; pytest counted 29 failed. The one-test gap was not chased.
  8. The pushed head differs from the gated `c69dc436` only in this working doc. Only the doc-gated tests ran on it.
  9. The ledger row names PR #234, the next free number when written; it is corrected after opening if that differs.
