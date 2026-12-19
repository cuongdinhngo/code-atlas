---
id: 491
slug: guard-refusal-next-step
title: "After a grep-guard refusal, the next call is a code-atlas query, not a shell workaround (483 A4)"
phase: 2
milestone: Verification
status: done
depends_on: [483]
---

## Goal

When the grep guard (`code-atlas-guard`, 454) refuses a search, the agent's next call is the
code-atlas query that lifts the refusal. It should not be a reworded grep or another shell command.

## Why

**Round 6 (483 M0, window 2026-11-29..12-12):**

| Anchor | Refusals | Immediate next call: shell | Immediate next call: code-atlas | Any later code-atlas call in the session |
|---|---|---|---|---|
| PHP | 280 | 202 (72%) | 29 (10%) | 250 (89%) |
| Python/TS | 417 | 366 (88%) | 40 (10%) | 415 (99.5%) |

- The agent does reach the index in the end, but only after one or more shell detours. Each detour
  is a wasted call and a chance to act on a grep answer instead.
- **Round 3/5's 52% / 82% is not this measure.** It counted a code-atlas call within the next 3 / 2
  calls, so it is not a baseline for the immediate-next figure.

## Scope / Deliverables

1. **Re-verify at kick-off.** 483's original A4 is partly shipped already:
   - the product guard allows names the index does not hold (`code_atlas/hooks/guard.py:158`);
   - so for each anchor, check whether it runs the product guard or its own older copy.
2. Classify the refused calls from the Round 6 window by shape, as counts only:
   - plain grep;
   - compound command (`&&`, `|`, `;`);
   - grep for a literal or a path;
   - the call that follows each refusal.

   A `PreToolUse` deny applies to the whole Bash call, so "refuse only the grep segment" is not
   available as such. Decide from the counts.
3. Make the refusal actionable:
   - the deny text names the exact call to make (`search_symbol` with the refused name);
   - it says that a reworded grep stays refused.
4. Collector: also count "code-atlas within the next 2 / 3 calls" after a refusal, so later
   rounds can be read against Round 3/5.

## Measurement (pre-registered, 483 rules)

| Layer | Check | Baseline | Target |
|---|---|---|---|
| Mechanism | replay the refused commands from the window against the new guard | — | each one refused with the named call, or allowed for a stated reason |
| Behaviour | immediate next call after a refusal is shell | 72% · 88% | < 5% shell workaround |

**Stop rule:** if the immediate shell share does not fall below 50% on both anchors in the first
build after release, the deny text is not the lever. Re-read the shapes from step 2 before changing
anything else.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-19
- **Current phase:** finalise
- **Next action:** maintainer review and merge of the PR
- **Blocked on:** —
- **KEY:** 491 · **work_doc_mode:** embed · Run mode: `/mango:autorun 491 --no-reviewer` in the main session, after 490
  (the maintainer chose one autorun at a time over orchestrate) — `REVIEWER: OFF` (waived by `--no-reviewer`) ·
  `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/491-guard-refusal-next-step` from `main@280177d7`. Contract `.mango/run-contract-491.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 4 reference(s) checked | 0 missing | 2 ambiguous (surfaced, not blocking)`
`RECALL: 1 claim(s) surfaced | 0 by symbol | 0 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 9 unresolved surfaced | 3 want-decision asked | 6 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `code-atlas-guard` (`pyproject.toml` console script), `code_atlas/hooks/guard.py:158`
(the indexed-names-only comment), `search_symbol` (`code_atlas/tools/search_symbol.py:121`), Round 6 in epic 483 (M0,
frozen 2026-12-14). Ambiguous: "the collector" — `anchor-impact-export` lives outside the repo; only its reader,
`scripts/impact_scorecard.py`, is here. "Each anchor's guard" — its install sits on the anchor host.

By area: 454-C1 (`per-call-hook-reads-the-cheapest-signal`) — the guard runs on every Bash call; this change adds no read,
only text.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | steps 1–2 need anchor data outside the repo | want (scope) | **maintainer: ship the product side** — the deny text and the scorecard; steps 1–2 and the compound/literal policy stay in BACKLOG for kick-off; no guard logic changes |
| W2 | what counts as done for the PR | want (acceptance bar) | **maintainer: keep the pre-registered target** — the mechanism replay closes the PR; < 5% and the < 50% stop rule are read from the first scorecard after release |
| W3 | step 4 when the collector is outside the repo | want | **maintainer: the scorecard reads it** — an optional per-refusal count, schema stays `impact-scorecard/1`; the collector side is an external follow-up |
| H1 | which call the text names | how | 491:44 "`search_symbol` with the refused name"; the first name sorted, since `asked()` lifts on any one of them (`guard.py:64`) |
| H2 | how many names the text lists | how | 3, as today (`guard.py:164` at the base) |
| H3 | compound commands | how | unchanged, whole-call deny (491:41 "not available as such"; W1) |
| H4 | the field's name and meaning | how | a count, not text: 483 R2.4 counts-only input (`impact_scorecard.py:3`) |
| H5 | old input without the field | how | still reads, rows print "not from the collectors" (W2a's marker, `impact_scorecard.py:40`) |
| H6 | a count that contradicts `next` | how | refused before anything prints (R5.11, `impact_scorecard.py:98`) |

**Exposure-checker:** 1 ticket-blind dispatch, 6 found — anchors' own guard (→ W1), target vs stop rule (→ W2), compound
policy (→ H3, W1), wording vs logic (→ W1), which call to name (→ H1, H2), collector ownership (→ W3).

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-19 | autorun 490 then 491, `--no-reviewer`, each its own PR | maintainer |
| 2026-12-19 | W1 product side only · W2 keep target, read after release · W3 the scorecard reads the count | maintainer |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Why · Scope / Deliverables · Measurement) | 4 decomposed | ROWS: C=3 R=4 G=1 AC=2`

`CLARIFICATION: 9 raised | 9 self-resolved (cited: 6 by source, 3 by the human's W1–W3 answers) | 0 for human decision`

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "the agent's next call is the code-atlas query that lifts the refusal" | the refusal names that query | in scope |
| R1 | Scope 1 | "check whether it runs the product guard or its own older copy" | anchor host only (W1) | deferred to kick-off |
| R2 | Scope 2 | "Classify the refused calls from the Round 6 window by shape" | anchor data only (W1) | deferred to kick-off |
| R3 | Scope 3 | "the deny text names the exact call to make (`search_symbol` with the refused name)" | `search_symbol(query="<name>")` | in scope |
| R4 | Scope 3 | "it says that a reworded grep stays refused" | true only of a symbol-shaped grep (gap analysis), so it says that | in scope |
| AC1 | Measurement | "each one refused with the named call, or allowed for a stated reason" | W2: the refused shapes, each lifted by the call it names | in scope |
| AC2 | Measurement | "< 5% shell workaround" | W2: the first scorecard after release | in scope (post-release) |
| C1 | Scope 4 | "also count 'code-atlas within the next 2 / 3 calls'" | W3: the scorecard reads an optional count | in scope |
| C2 | Stop rule | "Re-read the shapes from step 2 before changing anything else" | no guard logic change here | in scope |
| C3 | Rulebook (R7.2) | "record the task's token spend" | frontmatter, BACKLOG row removed, TOKEN_LEDGER row | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | each refused command names the call | 6 refused shapes: deny, parse the named call, make it, the same command passes | falsifiable |
| AC2 | < 5% shell | the next scorecard's A4 rows per anchor | falsifiable, after release |

### Gap analysis

- The guard reads only a command that **starts** with `grep`, `rg` or `git grep`, up to its first separator
  (`nudge.py:107`), and refuses only a pattern matching an adapter's symbol shape (`nudge.py:169`). So `cd x && grep …`
  is not refused today, and a reworded bare-word grep (`grep -rnw foo`) passes as literal text. A regex escape before
  the keyword (`\bclass Foo`) also slips the Python shape. These are 491 step 2's questions, left to the counts (W1).
- The text therefore promises "a reworded **symbol** grep is refused too", which the guard keeps; "any reworded grep"
  would be false.
- The scorecard refuses any key it does not know (`_keys`, exact set); an optional key needs its own allowance.

`BASELINE: green — 47 passed across the 3 touched-area test files (Docker)`

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_grep_guard.py tests/test_impact_scorecard.py tests/test_grep_nudge.py
47 passed in 6.86s
Ran at 280177d77eeb4244305ded1b3740afaaf9450945 (pre-change)
```

On the host, `test_ac3_the_guard_decides_in_under_50_ms` and `test_start_refresh_spawns_the_script_detached` fail
(Windows timing; a `#!/bin/sh` stand-in) — the platform limitation 494 and 495 recorded. Values are read in Docker.

`TRACK: backend — 0/4 touched files under UI paths`

`RULE SECTIONS: 4 applicable — 4 by change-type | 0 by recalled handle — R2.4 (change-type: scorecard input) ✅ the new field is a count, no free text, R5.11 (change-type: input validation) ✅ a bad count is refused before anything prints, R6.5 (change-type: new behaviour) ✅ the new tests fail on the base code (9 failed), R7.5 (change-type: new code) ✅ comments ≤ 3 lines`

`SCOPE: S` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `code_atlas/hooks/guard.py`: `refusal(names)` builds the deny text — the names (3 at most), the exact next call
   `search_symbol(query="<first>")`, and that a reworded symbol grep is refused too until a query names it.
2. `scripts/impact_scorecard.py`: refusals may carry `first_code_atlas` (a count from 1, or null), checked against
   `next`; two A4 rows read within 2 and within 3 over the refusals carrying it, else "not from the collectors".

code graph: find_callers code_atlas.hooks.guard.guard exclude_tests — 1 production caller (`code_atlas.hooks.guard.main`), reason `ok`; the text reaches the agent only through the hook's stdout.

### Rejected alternatives

- (a) Refuse any grep naming an indexed name, so "any reworded grep" is true: a logic change that refuses literal
  searches too, the policy 491 step 2 leaves to the counts (W1).
- (b) Name one call per refused name: `asked()` lifts on any one of them, so one call is the exact next step.
- (c) Bump the scorecard schema to `/2` with the count required: refuses today's collector output (W3).

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| the named call, once made, lifts the same command | verified | `test_the_refusal_names_the_one_call_that_lifts_it`, 6 shapes |
| today's collector output still reads | verified | `test_input_without_the_count_still_reads` |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | deny text | `code_atlas/hooks/guard.py` | `guard.main` (the hook) | G1 R3 R4 | 1/1 |
| 2 | guard proving tests | `tests/test_grep_guard.py` | none | AC1 R4 | 1/1 |
| 3 | optional count, two rows | `scripts/impact_scorecard.py` | the scorecard's readers | C1 | 1/1 |
| 4 | scorecard tests | `tests/test_impact_scorecard.py` | none | C1 | 1/1 |
| 5 | working doc, frontmatter | `docs/tasks/491_guard-refusal-next-step.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |
| 6 | BACKLOG row removed; kick-off line names what stays | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C3 R1 R2 | 1/1 |
| 7 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |

### Recalled handles

| # | Handle | Answer |
|---|---|---|
| 1 | 454-C1 (`per-call-hook-reads-the-cheapest-signal`) | does not apply — the change adds no read to the hook, only the text it returns |

`HANDLES: 1 recalled | 0 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 replay | the hook's decision over a session transcript | `test_the_refusal_names_the_one_call_that_lifts_it` | the Python adapter's own stamped shapes; 6 commands, one per shape | ✅ |
| R4 promise | the hook's decision | `test_a_reworded_symbol_grep_stays_refused_and_a_bare_word_is_not_one` | same | ✅ |
| C1 rows | the scorecard as a subprocess | `test_within_two_and_three_read_the_optional_count`, `test_input_without_the_count_still_reads` | synthetic counts (R2.4) | ✅ |
| AC2 behaviour | field (scorecard) | the next scorecard's A4 rows, after release | the two anchors | ✅ (post-release by the ticket's own definition) |

| Excluded row | Class | Why | Approved | expiry: |
|---|---|---|---|---|
| R1 each anchor's guard | anchor-host data | the install sits on the anchor host, outside the repo | maintainer, W1 (2026-12-19) | the BACKLOG "Waiting on the anchors" line naming 491 is gone (`grep -c "491 shipped the deny text" docs/BACKLOG.md` prints 0) |
| R2 Round 6 refusals by shape | anchor-host data | the window's commands are private, counts kept outside the repo | maintainer, W1 (2026-12-19) | same |

`EXCLUSIONS: 2 recorded | 2 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_grep_guard.py tests/test_impact_scorecard.py
```

### Rollback

Revert the squash commit: no stored data, no contract or schema change. One repo (`app`).

`SCOPE: S` (confirmed: 2 code files, 2 tests, 3 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

Main session, commit `5afb3c14`. Deviation from the first draft: the text first said "a reworded grep is refused too";
the replay showed a bare-word grep passes as literal text, so it now says "a reworded symbol grep", and a test pins both
sides.

Proving test and the touched-area files, post-change (re-run on the reviewed tree):

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_grep_guard.py tests/test_impact_scorecard.py tests/test_grep_nudge.py
62 passed in 6.76s
Ran at 7f8c49d55f8037d4f0e42ab68351ebf1d87604e1
```

Fails without the change (`guard.py` and `impact_scorecard.py` at the base, the new tests present):

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_grep_guard.py tests/test_impact_scorecard.py
9 failed, 34 passed in 5.80s
Ran at 280177d77eeb4244305ded1b3740afaaf9450945 (pre-change)
```

`ruff check` clean; `ruff format --check` clean; `mypy` clean on both modules. `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON`. `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`, so the waiver holds.

**Challenger.** One ticket-blind dispatch plus two resumes (61,527 subagent tokens as reported after the last one). It read
ticket lines 1–58 and the diff `280177d7..5afb3c14`, then ran both test files on the host: 41 passed, plus the 2 known
platform failures.

Findings, adjudicated:
1. **F1 — the named call takes the alphabetically first name, not "the" refused one.** Not taken: `asked()` lifts on any
   of the names, so any one of them is the exact next call (H1).
2. **F2 — only a `search_symbol` call is proven to lift.** Not taken: that is the call the text names. Any other
   code-atlas tool naming the name lifts too (`guard.py:64`, 454's tests).
3. **F3 — the 3-name test checks `refusal()` alone.** Info: the replay covers the guard's own call path.
4. **F4 — `Ratio` may return `None`.** Info: needed for C1, not scope creep.
5. **F5 — a `first_code_atlas` that disagrees with `next` fails the whole run.** Kept on purpose (R5.11): a collector
   whose two counts drift should stop the scorecard, not print a wrong row. A note for the collector's owner.

On resume, given the maintainer's W1–W3 record: R5 (the replay) is met under W2, and R6 (the behaviour target) is met as
a PR requirement, read after release. R1 and R2 stay can't-tell: they are deferred to the anchor-host kick-off by W1,
which is the maintainer's own decision and is kept in BACKLOG. Once W1 was recorded as two exclusions with a checkable
expiry (Phase 2), a second resume judged them "not met, covered by a recorded exclusion". It ran the expiry grep: it is live, 1 match.

`CHALLENGER VERDICT: 7 requirement(s) rebuilt | 5 met | 2 not met | 0 can't tell | 2 not-met covered by a recorded exclusion`

**`Ph3/4 proven by`: 10/10 rows**

| Rows | Proven by |
|---|---|
| G1 | `test_the_refusal_names_the_one_call_that_lifts_it` |
| R1 | deferred by W1: the anchor-host kick-off (BACKLOG "Waiting on the anchors") |
| R2 | deferred by W1: same |
| R3 | `test_the_refusal_names_the_one_call_that_lifts_it`, `test_the_refusal_names_the_first_name_and_lists_at_most_three` |
| R4 | `test_a_reworded_symbol_grep_stays_refused_and_a_bare_word_is_not_one` |
| AC1 | `test_the_refusal_names_the_one_call_that_lifts_it`: 6 shapes |
| AC2 | deferred by its own definition: the next scorecard after release (W2) |
| C1 | `test_within_two_and_three_read_the_optional_count`, `test_input_without_the_count_still_reads`, `test_a_count_that_is_not_a_count_or_disagrees_with_next_is_refused` |
| C2 | no guard logic change: the diff touches only the text in `guard.py` |
| C3 | Phase 5 |

Verdict: **clean (challenger only — REVIEWER: OFF)**, with R1 and R2 not met, covered by W1's two exclusions.

Reviewed at 7f8c49d55f8037d4f0e42ab68351ebf1d87604e1 — files: `code_atlas/hooks/guard.py`, `scripts/impact_scorecard.py`, `tests/test_grep_guard.py`,
`tests/test_impact_scorecard.py`; working doc exempt.

`gate.sh --docker` at `c73550c8` (the reviewed code plus docs): GATE GREEN, 27/27, whole `pytest -q` included.

## Phase 5 — finalise

**Durable lesson:** none new. The replay showed that the deny text's promise is bounded by the guard's own reading:
it reads only a command that starts with a search, and only a symbol shape. That is 491 step 2's open question, deferred
by W1, not a lesson yet. `docs/LESSONS.md` is untouched.
`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

**Follow-ups:** the collector (`anchor-impact-export`, outside the repo) emits `first_code_atlas` (W3). The anchor-host
kick-off runs steps 1–2, and the compound, literal and regex-escape policy is decided from the counts (W1).

**Outward actions** (handover authorisation + AGENTS.md standing approval): push `feat/491-guard-refusal-next-step`;
open its PR. Opened [#253](https://github.com/cuongdinhngo/code-atlas/pull/253). Deferred: merge, post-merge RECONCILE, tracker writes.

```
DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  1c. HIGH-STAKES WAIVER: the waiver was checked against high_stakes_paths.
      HIGH-STAKES: 0 changed path(s) match high_stakes_paths
  2. UNCHECKED AGENT CLAIMS: 4 — no command derived these values.
       - PR-EXISTS: no PR at t0
       - TREE-COMPARISON: branch absent at t0
       - LOCAL-HEAD-PUSHED: branch absent at t0
       - PROVING-TEST: not written at t0
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 /c/Users/cuong.ngo/.claude/plugins/cache/mango-plugins/mango/1.38.0/scripts/reconcile.py run .mango/run-contract-491.txt --phase post-merge --repo D:/PROJECTS/code-atlas --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view feat/491-guard-refusal-next-step --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. The 1b line names the seat only. The challenger did run: one ticket-blind round plus two resumes. Final verdict: 5 met, 2 not met covered by a recorded exclusion. F1–F5 were not taken or were info only; reasons are in the working doc's Phase 4.
  6. The resumes settled its can't-tell rows with the maintainer's W1–W3 record, not with new code. R1 (each anchor's installed guard) and R2 (Round 6 refusals by shape) are NOT done. They are deferred by W1 as two exclusions whose expiry is the BACKLOG "Waiting on the anchors" line naming 491.
  7. The mechanism replay covers 6 synthetic shapes the guard refuses (plain, &&, ;, |, rg, git grep). The real Round 6 window commands were not replayed; they are private and outside the repo.
  8. Found in execute: the guard reads only a command that STARTS with grep/rg/git grep, and only a symbol-shaped pattern. So `cd x && grep …`, a bare-word grep (`grep -rnw foo`) and a regex escape before the keyword (`\bclass Foo`) are not refused today. The deny text therefore says "a reworded symbol grep", not "any reworded grep". The guard logic is unchanged (W1).
  9. Behaviour target (W2, unchanged): < 5% shell as the next call after a refusal, plus the < 50% stop rule, read from the first scorecard after a release carrying 491. Not measurable in this PR.
  10. The scorecard rows for "code-atlas within 2/3 calls" read "not from the collectors" until the external collector emits `first_code_atlas` (W3 follow-up).
  11. Index-dependent tests run in the test image (Docker), not on this host. On native Windows, 2 guard tests fail (50 ms timing; a `#!/bin/sh` stand-in). `gate.sh --docker` at c73550c8: GATE GREEN, 27/27.
  12. Merge order: #252 (490) and this PR both edit the BACKLOG "Waiting on the anchors" line and append a TOKEN_LEDGER row after 495's. Whichever merges second needs a rebase on those two lines.
  13. The TOKEN_LEDGER row's PR link was written as #253 before the PR opened, then checked against the opened PR's number. Unmeasured: main-loop spend. Deferred to the maintainer: the merge, the post-merge RECONCILE, any tracker write.
```

```
RECONCILE
  conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge
  phase     : close | reviewer: off | challenger: on | branch: feat/491-guard-refusal-next-step
    PR-EXISTS: HOLDING — OPEN
    TREE-COMPARISON: PENDING-MERGE — not run before the merge — run --phase post-merge after it
    LOCAL-HEAD-PUSHED: HOLDING — 
    PROVING-TEST: HOLDING — (the test image built and the proving test passed)
  PENDING MERGE: 1 condition(s) not verified by this run — never holding. After merging: git fetch origin && reconcile.py run <contract> --phase post-merge
```

## Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 53,053 |
| review | `challenger` round 1 + two resumes (W1–W3 record, then the exclusions) | 61,527 |

`LEDGER TOTAL: 114,580 · top cost driver: challenger (review)`. Analysis, design and execute ran in the main loop, unmeasured.
