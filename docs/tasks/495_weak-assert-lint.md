---
id: 495
slug: weak-assert-lint
title: "A lint refuses a lower-bound or truthiness assert on a count in a fixture test (483 E1)"
phase: 2
milestone: Verification
status: done
depends_on: [483]
---

> Track E1 of epic [483](483_verification-and-field-gaps.md). Needs no anchor: the evidence is this
> repo's own test suite.

## Goal

A test over a fixed fixture asserts the exact count it expects. A bare `> 0` / `>= 1` / truthiness
check on `total_count` or `len(...)` is refused by a lint, unless an allowlist entry gives the reason.

## Why

- **483 (AST scan of 10,213 asserts, 2026-12-06):** 52% are exact equality, about 18% are weak, and
  88 are bare `> 0` / `>= 1` checks on fixed fixtures (e.g. `tests/test_ambiguous_qname.py:85`).
- A lower bound on a fixture passes when a change silently drops rows: the class of regression B's
  shadow diff exists to catch, caught here at the test instead.

## Scope / Deliverables

1. **Re-verify at kick-off:** re-run the scan; the 88 is from 2026-12-06 and the suite has grown.
2. The lint: an AST check over `tests/` flagging a lower-bound (`> 0`, `>= 1`, `!= 0`) or truthiness
   assert on `total_count` or `len(...)`. Analysis decides how "fixture test" is told apart from a
   test over a real or sampled repo, where a floor is correct.
3. Run it from `scripts/gate.sh` and `ci.yml` together (`tests/test_ci_and_gate_agree.py`).
4. Burn down: each hit becomes an exact assert, or an allowlist entry with a one-line reason.

## Acceptance criteria

- The lint is seen failing first on a planted weak assert, then passing (R6.5).
- After the burn-down the lint reports 0 un-allowlisted hits; the allowlist count and the number
  converted are both stated in the PR.
- A converted assert still passes on the fixture (the exact value is read from a run, never guessed).

## Constraint

- No product code changes; a hit that is a real bug becomes its own ticket, not a fix here.
- Comments ≤ 3 lines (R7.5). If the burn-down passes ~40 files, split: lint + allowlist here, the
  conversions in a follow-up.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-18
- **Current phase:** finalise
- **Next action:** maintainer review and merge of the PR
- **Blocked on:** —
- **KEY:** 495 · **work_doc_mode:** embed · Run mode: `/mango:autorun 495 --no-reviewer` in the main session, after 494
  (the maintainer chose one autorun at a time) — `REVIEWER: OFF` (waived by `--no-reviewer`) · `CHALLENGER: ON` ·
  `cost_tier: standard`.
- Branch `chore/495-weak-assert-lint` from `main@b470b854`. Contract `.mango/run-contract-495.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 5 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 1 claim(s) surfaced | 0 by symbol | 0 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 7 unresolved surfaced | 1 want-decision asked | 6 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `tests/test_ambiguous_qname.py:85`, `scripts/gate.sh`, `.github/workflows/ci.yml`,
`tests/test_ci_and_gate_agree.py`, epic `483_verification-and-field-gaps.md` (E1, :198).

By area: 477-C1 (`docker/Dockerfile` test image) — exact values are read in the test image, built from this checkout,
never from a worktree.

Scan at kick-off (*Scope* 1), AST over `tests/`:

| Reading | Hits | Files |
|---|---|---|
| A — `> 0` / `>= 1` / `!= 0` / truthiness on `total_count` or `len(...)` (the ticket's *Scope* 2) | 20 | 18 |
| B — A plus any `> N` / `>= N` on those subjects | 73 | ~58 |
| C — a bare bound on any count-like subject (483's "88" basis) | 82 | 56 |

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | which asserts the lint refuses | want (acceptance bar) | **maintainer: A**, the literal set (asked 2026-12-18) |
| H1 | a fixture test vs a real/sampled-repo test | how | delegated ("Analysis decides", *Scope* 2): no marker names a real-repo test (`grep` of `tests/` for a samples path or marker: 0 files), so every module is a fixture test and a real-repo floor goes in the allowlist with its reason |
| H2 | split past ~40 files | how | *Constraint* 2: under A the burn-down is 18 files, so no split |
| H3 | allowlist location and format | how | beside the lint, one reason per entry (*Scope* 4 "an allowlist entry with a one-line reason"); `tests/contract/framework_denylist.txt` is the precedent of a flat list read by a gate |
| H4 | a hit that is a real bug | how | *Constraint* 1: its own ticket, never fixed here |
| U1 | which test trees | how | *Scope* 2 "an AST check over `tests/`" (495:29); fixture trees under `tests/` are code under index, not tests |
| U2 | the done bar for the allowlist | how | AC2: 0 un-allowlisted hits, the allowlist count and the converted count stated in the PR (495:37-38) |

**Exposure-checker:** 1 ticket-blind dispatch, 2 found — U1 → how (cited), U2 → how (cited); it noted H2 depends on W1, answered by W1 = A.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-18 | autorun 494 then 495, `--no-reviewer`, each its own PR | maintainer |
| 2026-12-18 | W1 = A (literal set) | maintainer |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=4 G=1 AC=3`

`CLARIFICATION: 7 raised | 7 self-resolved (cited: 6 by source, 1 by the human's W1 answer) | 0 for human decision`

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "A bare `> 0` / `>= 1` / truthiness check on `total_count` or `len(...)` is refused by a lint, unless an allowlist entry gives the reason" | reading A (W1) | in scope |
| R1 | Scope 1 | "Re-verify at kick-off: re-run the scan" | the table in Phase 0: 20 hits today, not 88 | in scope |
| R2 | Scope 2 | "an AST check over `tests/` flagging a lower-bound (`> 0`, `>= 1`, `!= 0`) or truthiness assert on `total_count` or `len(...)`" | `scripts/weak_asserts.py`; mirrors (`0 < len(x)`) count too | in scope |
| R3 | Scope 3 | "Run it from `scripts/gate.sh` and `ci.yml` together" | one guardrail step each; a row in `SHARED_CHECKS` | in scope |
| R4 | Scope 4 | "each hit becomes an exact assert, or an allowlist entry with a one-line reason" | 20 hits burned down | in scope |
| AC1 | AC | "seen failing first on a planted weak assert, then passing (R6.5)" | planted floor → exit 1; its exact form → exit 0 | in scope |
| AC2 | AC | "0 un-allowlisted hits; the allowlist count and the number converted are both stated in the PR" | `WEAK-ASSERTS: … 0 refused`; counts in the PR body | in scope |
| AC3 | AC | "A converted assert still passes on the fixture (the exact value is read from a run, never guessed)" | each value read from a probe run in the test image | in scope |
| C1 | Constraint | "No product code changes" | nothing under `code_atlas/` | in scope |
| C2 | Constraint | "Comments ≤ 3 lines (R7.5) … split past ~40 files" | 18 files, no split | in scope |
| C3 | Rulebook (R7.2) | "record the task's token spend" | frontmatter, BACKLOG row removed, TOKEN_LEDGER row | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | fails on a planted floor, then passes | `main(root) == 1` then `== 0` on the exact form | falsifiable |
| AC2 | 0 un-allowlisted | `main(REPO, ALLOWLIST) == 0` | falsifiable |
| AC3 | exact value from a run | probe `== -999` prints the real value | falsifiable |

### Inventory

"each hit becomes an exact assert, or an allowlist entry" — **N = 20** hits (Phase 0, reading A). Ph3/4 proven by:
the lint's summary after the burn-down (1 hit, 1 allowlisted, 0 refused, 0 stale), and the Docker run of the 18 files.

### Gap analysis

- No lint reads asserts; `gate.sh`'s guardrails are greps (`scripts/gate.sh:296-345`), and a grep cannot tell
  `len(x) > 0` from `len(x) > 0 and y`, so the lint parses (AST).
- Every hit is in a test over a `tmp_path` fixture except `tests/test_ci_hardening.py:245`, which counts `uses:` lines in
  this repo's live `ci.yml`.
- Three hits are pagination progress guards (`len(page["results"]) > 0` inside a `limit=2` walk over 5 rows): the guard
  runs only on a truncated page, which is always full, so the exact value is 2.

`BASELINE: green — 654 passed across the 19 touched test files (Docker)`

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider <the 18 hit files> tests/test_ci_and_gate_agree.py
654 passed in 12.51s
Ran at b470b85403416a11fc6fa8bf5f61f4ec546fdd30 (pre-change)
```

The host run of the same set is 24 failed / 630 passed: the PHP adapter cannot launch through a quoted path on native
Windows (`AdapterError … WinError 2`), the platform limitation 494 recorded. Every value here is read in Docker.

`TRACK: backend — 0/22 touched files under UI paths`

`RULE SECTIONS: 4 applicable — 4 by change-type | 0 by recalled handle — R6.5 (change-type: a new gate) ✅ the lint is seen failing on a planted floor and on the pre-burn-down tree, and an empty tree exits 2, R6.6 (change-type: new Python) ✅ ruff clean and mypy --strict clean on the script, R7.5 (change-type: new code) ✅ comments ≤ 3 lines, R7.6 (change-type: a doc grows) ✅ no standing doc grows; the allowlist carries its own header`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `scripts/weak_asserts.py`: AST walk of `tests/**/test_*.py` (a `fixtures` tree excluded). A hit is an `assert` whose
   test is `len(...)` / `x["total_count"]` / `x.total_count` alone, or compared `> 0` / `>= 1` / `!= 0` (either side). An
   allowlist entry is `<path>::<ast.unparse of the test> | <reason>`: keyed on the expression, so a line shift keeps it,
   and an entry that matches nothing is stale and fails. Exit 0 clean, 1 refused or stale, 2 nothing scanned (R6.5).
2. Wire: a guardrail step in `ci.yml` and in `gate.sh`, both `python3 scripts/weak_asserts.py`; one `SHARED_CHECKS` row.
3. Burn-down: each converted value read from a probe run (`== -999`) in the test image; the live-workflow count allowlisted.

code graph: find_references tests.test_ci_and_gate_agree.SHARED_CHECKS — 0 results, reason `no_matches` (the index is at a90de62 and holds no module-level constant of a test); Grep is the source for the table's readers: its own two parametrized tests, nothing outside the file.

### Rejected alternatives

- (a) A grep gate like R1.1: cannot see the assert's shape (a compound `and`, a mirrored compare).
- (b) A pytest plugin failing at collection: every test run would pay it, and gate/CI parity is held by
  `test_ci_and_gate_agree.py` only for a command.
- (c) Allowlist by `path:line`: any edit above the line makes the entry stale.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| `python3` runs in the CI guardrails job and in the gate | verified | `ci.yml` R7.3 step runs `python3 scripts/attribution_markers.py`; `gate.sh` R7.3 the same |
| no test module under `tests/` fails to parse outside a fixture tree | verified | the scan parses 423 modules; the only unparsable file is `tests/fixtures/python/syntax_error.py` |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | the lint | `scripts/weak_asserts.py` | none (new) | R2 | 1/1 |
| 2 | the allowlist | `scripts/weak_asserts_allowlist.txt` | read by row 1 | R4 | 1/1 |
| 3 | proving test | `tests/test_weak_asserts.py` | none (new) | AC1 AC2 | 1/1 |
| 4 | guardrail step | `.github/workflows/ci.yml` | `test_ci_hardening.py` (step shape) | R3 | 1/1 |
| 5 | guardrail check | `scripts/gate.sh` | `test_ci_and_gate_agree.py` | R3 | 1/1 |
| 6 | `SHARED_CHECKS` row | `tests/test_ci_and_gate_agree.py` | itself | R3 | 1/1 |
| 7 | 20 hits → 19 exact, 1 allowlisted | the 17 converted hit files under `tests/` | each file's own tests | R4 AC3 | 17/17 |
| 8 | working doc, frontmatter | `docs/tasks/495_weak-assert-lint.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |
| 9 | BACKLOG row removed | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |
| 10 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |

### Recalled handles

| # | Handle | Answer |
|---|---|---|
| 1 | 477-C1 (`docker/Dockerfile` test image) | traced — `scripts/docker-test.sh` builds from this checkout (`docker build -f docker/Dockerfile … $root`), not a worktree; the baseline ran there, 654 passed |

`HANDLES: 1 recalled | 1 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 planted floor fails, exact passes | logic (AST) | `test_a_planted_weak_assert_fails_then_its_exact_form_passes` | n/a | ✅ |
| AC2 0 un-allowlisted | integration (the repo's own tests/) | `test_this_repo_has_no_refused_weak_assert` | n/a | ✅ |
| AC3 converted asserts pass | integration (each hit's own test) | the 18 files in the test image | n/a | ✅ |
| R3 gate and CI agree | config | `test_every_shared_check_is_spent_in_both_files[weak count asserts (495)]` | n/a | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_weak_asserts.py
```

### Rollback

Revert the squash commit: a test-only and gate-only change, no stored data. One repo (`app`).

`SCOPE: M` (confirmed: 4 new/wiring files, 18 test edits, 3 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

Main session, commits `90dab536` (lint, proving test, wiring) and `f46a9344` (burn-down). Deviations: none from the
approach; the pagination guards became `== 2` (Phase 1 gap analysis) instead of allowlist entries, so 19 converted, 1 kept.

Proving test, post-change:

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_weak_asserts.py
24 passed in 0.94s
Ran at a8649a1fd51b3db9f2e273321f6546e778efda43
```

Fails without the burn-down (the 17 converted files stashed and the allowlist moved away):

```
$ python scripts/weak_asserts.py
WEAK-ASSERTS: 423 module(s) | 20 hit(s) | 0 allowlisted | 20 refused | 0 stale
exit=1
$ pytest -q tests/test_weak_asserts.py
1 failed, 20 passed in 0.82s
Ran at b470b85403416a11fc6fa8bf5f61f4ec546fdd30 (pre-change)
```

Exact values, each read from a probe run in the test image (`assert <count> == -999`, then the printed value):
16 `total_count` / `len` values (1, 1, 1, 2, 1, 2, 3, 1, 1, 1, 1, 3, 2, 1, 1, 1 in file order) and the three pagination
guards (2). No converted value pointed at a product bug (*Constraint* 1).

Regression, in the test image: every test file the branch changes (18 converted + `test_weak_asserts.py` +
`test_ci_and_gate_agree.py`) + `test_ci_hardening.py`:

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider <the 20 changed test files> tests/test_ci_hardening.py
688 passed in 15.90s
Ran at a8649a1fd51b3db9f2e273321f6546e778efda43
```

`ruff check .` clean; `mypy --strict scripts/weak_asserts.py` clean. Sweep: `git diff --name-only main...HEAD` ⊆
change-list rows 1–7; rows 8–10 are finalise bookkeeping. `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON`. `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`, so the waiver holds.

**Challenger.** One ticket-blind dispatch (62,187 subagent tokens). It got only the text above the separator and the
`main...f46a9344` diff. It ran the lint in place (`1 hit(s) | 1 allowlisted | 0 refused`); the PHP-dependent tests it
left to the Docker record.

Findings, adjudicated:
1. **F1 — `>= N` for N ≥ 2 is not refused, the ticket's cited `test_ambiguous_qname.py:85` (`>= 3`) among them.** Not
   taken: W1 = A, the maintainer's literal set (`> 0` / `>= 1` / `!= 0` / truthiness), excludes it; 29 such asserts stay.
2. **F2 — `int(page["total_count"]) > 0` slipped through. Taken** (`a8649a1f`): `int(<count>)` is a count; the one hit,
   `tests/test_freshness_cannot_find_what_is_not_indexed.py:222`, is now `== 2`, read in the test image.
3. **F3 — a floor joined by `and` was pinned as not weak. Taken** (`a8649a1f`): every `and` operand must hold, so a weak
   operand makes the assert weak; 0 hits today. An `or` stays out — one operand need not hold.
4. **F4 — a count in a variable, `.get()`, `any(...)`, a bare list, conftest/helpers.** Not taken: outside W1's set.
   `len(x) < 1` asserts emptiness, not a floor.
5. **F5 — the allowlist key carries no line, so one entry covers every identical expression in its file.** Not taken:
   rejected alternative (c), a line-keyed entry goes stale on any edit above it.

Round 1 resumed on `a8649a1f` to settle its 3 can't-tell with its own runs: R1 — it scanned `main`'s `tests/` with
the final lint, 21 hits = the 20 converted + the 1 allowlisted; R7 — the PR's counts (20 converted, 1 allowlisted) are
true against the diff; R8 — it ran the 20 changed test files in the test image itself, `604 passed in 21.15s`. It notes
`f46a9344`'s subject ("19 made exact") predates F2's 20th; the PR body carries the true count.

`CHALLENGER VERDICT: 9 requirement(s) rebuilt | 9 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

**`Ph3/4 proven by`: 11/11 rows**

| Rows | Proven by |
|---|---|
| G1, R2, AC1 | `test_a_planted_weak_assert_fails_then_its_exact_form_passes`, the parametrized weak / not-weak cases |
| R1 | Phase 0 scan table |
| R3 | `test_every_shared_check_is_spent_in_both_files[weak count asserts (495)]` |
| R4, AC2 | `test_this_repo_has_no_refused_weak_assert`; lint: 1 hit(s), 1 allowlisted, 0 refused |
| AC3 | Docker runs of the 18 converted files (Phase 3) and of the freshness file (8 passed + the probe) |
| C1 | no path under `code_atlas/` in the diff |
| C2 | comments ≤ 3 lines; 18 test files, no split |
| C3 | Phase 5 |

Inventory N = 20 + 1 (F2): 21/21 — 20 converted, 1 allowlisted.

Verdict: **clean (challenger only — REVIEWER: OFF)**.

Reviewed at a8649a1fd51b3db9f2e273321f6546e778efda43 — files: `scripts/weak_asserts.py`, `scripts/weak_asserts_allowlist.txt`,
`tests/test_weak_asserts.py`, `scripts/gate.sh`, `.github/workflows/ci.yml`, `tests/test_ci_and_gate_agree.py`, the 18
converted test files; working doc exempt.

## Phase 5 — finalise

**Durable lesson:** none. The correction, F2/F3, is recorded in this doc. `docs/LESSONS.md` is untouched.
`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

**Outward actions** (AGENTS.md standing approval): pushed `chore/495-weak-assert-lint`; opened [#251](https://github.com/cuongdinhngo/code-atlas/pull/251). Deferred: merge, post-merge RECONCILE, tracker writes.

```
DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  1c. HIGH-STAKES WAIVER: the waiver was checked against high_stakes_paths.
      HIGH-STAKES: 0 changed path(s) match high_stakes_paths
  2. UNCHECKED AGENT CLAIMS: 1 — no command derived these values.
       - PROVING-TEST: .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_weak_asserts.py
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 /c/Users/cuong.ngo/.claude/plugins/cache/mango-plugins/mango/1.38.0/scripts/reconcile.py run .mango/run-contract-495.txt --phase post-merge --repo D:/PROJECTS/code-atlas --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view chore/495-weak-assert-lint --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. The 1b line names the seat only: the challenger did run — one ticket-blind round plus one resume, 9 of 9 met; F2 and F3 taken in a8649a1f (working doc, Phase 4).
  6. Not taken by the maintainer's W1 (literal set): 29 `>= N` asserts with N ≥ 2, the ticket's cited `tests/test_ambiguous_qname.py:85` among them; a count in a variable, `.get()`, `any(...)`, conftest/helper modules.
  7. Allowlist keys carry no line: one entry covers every identical expression in its file (rejected alternative (c), by design).
  8. Exact values were read in the test image (Docker), not on this host: here the PHP adapter cannot launch (WinError 2), the 24 host failures recorded in BASELINE.
  9. Host gate: `scripts/gate.sh` is red on this Windows host (it calls `.venv/bin/python`); `gate.sh --docker` is GATE GREEN, 27/27, whole `pytest -q` included.
  10. The TOKEN_LEDGER row's PR link was written as #251 before the PR opened, then checked against the opened PR's number.
  11. Unmeasured: main-loop spend. Deferred to the maintainer: the merge, the post-merge RECONCILE, any tracker write.
```

```
RECONCILE
  conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge
  phase     : close | reviewer: off | challenger: on | branch: chore/495-weak-assert-lint
    PR-EXISTS: HOLDING — 
    TREE-COMPARISON: PENDING-MERGE — not run before the merge — run --phase post-merge after it
    LOCAL-HEAD-PUSHED: HOLDING — 
    PROVING-TEST: HOLDING — ........................                                                 [100%]
  PENDING MERGE: 1 condition(s) not verified by this run — never holding. After merging: git fetch origin && reconcile.py run <contract> --phase post-merge
```

## Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 53,437 |
| review | `challenger` round 1 + one resume settling its 3 can't-tell | 75,983 |

`LEDGER TOTAL: 129,420 · top cost driver: challenger (review)`. Analysis, design and execute ran in the main loop. This
counts subagent dispatch only; the main loop is unmeasured.
