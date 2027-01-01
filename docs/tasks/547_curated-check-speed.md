---
id: 547
slug: curated-check-speed
title: rules-check answers in under a minute on a large Windows checkout
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [541, 543, 545]
---

## Goal

On a checkout of about 14,000 files, `rules-check` and one lookup of an SQL object answer in under 60 s on Windows, with the
same answers as today.

## Finding

Reported by the maintainer with 0.16.0, on a busy Windows machine, about 14,000 files and 176 curated lines:

- the first `rules-check` took 163 s, repeats 11 to 55 s;
- it took 144 s again after one method changed;
- `rules --on` for one SQL object took 158 s.

Measured 2026-12-31 on a made-up checkout of 14,507 files with 518 anchors, on Windows:

- **An index some commits behind is the slow state.** Each changed file was opened once for each name asked. With 3,500
  changed files the base runs over 180 s, and 188 s even with every text kept in memory.
- Each read reserved 64 MiB, whatever the size of the file: 16.8 s of a 35.8 s run on a fresh index.
- The search for a second definition used a slow pattern on every file: 8.1 s of the same run.
- Each SQL object the index lacks asked git three times of its own: 7.0 s for 16 objects.
- Windows takes up to about 0.1 s to open a file for the first time after it was written.

The real command, seconds, on the final code with the machine idle (2027-01-01), one run each unless a range is given:

| Situation | Before | After |
|---|---|---|
| first `rules-check` | 35.5 | 7.4 |
| the same again | 0.9 | 0.7 |
| after one method changed | 11.5 | 3.0 |
| `rules --on` for one SQL object, nothing kept | 0.5 | 0.3 |
| first `rules-check`, index 3,500 files behind | over 180, stopped | 11.1 |
| the same again | over 180, stopped | 0.6 |
| `rules --on` for one SQL object there | 0.7 | 0.3 |
| first `rules-check` just after those 3,500 files came in, none of them opened yet | not run: over 180 above | 17.5 to 33.1 (3 runs) |

The last row is the state after a pull, and the hardest: Windows scans a file at its first open, about 0.1 s each. Reading every
changed file from disk there took over 280 s (3 of 3 runs), reading committed text from git 47 to 72 s (6 runs), and
opening the anchored files four at a time as well gave the row above.

The report's 163 s and 158 s were not reproduced as such; the slow state found here is the index that is behind. Every answer
printed is the same before and after.

## Scope / Deliverables

- Find where the time goes, on Windows, and remove the work that is repeated or not needed for the answer.
- What was asked before is not worked out in a dearer way after an edit: a full ask is cheap enough to repeat.

## Acceptance criteria

- On Windows, on a made-up checkout of at least 14,000 files with at least 176 lines: a first `rules-check`, a repeat, a run
  after one method changed, and `rules --on` for one SQL object each take under 60 s, also with an index 3,500 files
  behind. The seconds before and after are recorded here.
- Every state, fingerprint and table answer is the same before and after, on that checkout: compared, not assumed.
- A test counts the work (files read, git commands), not the clock, and fails on the base.

## Constraint

- No answer becomes less exact to be faster. An edit that is not committed still counts.
- Every read of a file still goes through the containment rule (342, 430).
- Made-up data only in the repository.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2027-01-01
- **Current phase:** finalise
- **Next action:** the maintainer reviews and merges the PR
- **Blocked on:** none
- **KEY:** 547 · **work_doc_mode:** embed · Run mode: `/mango:autorun 547 --base fix/545-suite-wall-clock` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `fix/547-curated-check-speed` stacked on `fix/545-suite-wall-clock@8a743575` (PR #315).
- RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- **Order, stated:** the code and its tests were written before phases 0–2 were recorded here. The state "index behind" was
  added to the first AC while measuring; it makes the bar harder.
- Budget: call-ceiling unknown (the ledger holds no call counts); token budget unknown.

## Phase 0 — refine

`PREMISE: 5 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 3 claim(s) surfaced | 0 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 0 unresolved surfaced | 0 want-decision asked | 0 how-decision resolved+cited | 0 ASSUMED | skip: yes`

Checked: tickets 541, 543, 342, 430 and the command `rules-check`. The maintainer gave the numbers and the goal (60 s), so there
was nothing left to decide. Recalled: `count-the-cost-not-the-clock` · `ask-the-cheap-answer-before-the-costly-one` ·
`a-baseline-needs-a-frozen-tree`.

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Finding · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=3 R=2 G=1 AC=3`

`CLARIFICATION: 0 raised | 0 self-resolved (cited) | 0 for human decision`

`STRUCTURE: native`

| ID | Verbatim | Interpretation | Status |
|---|---|---|---|
| G1 | "answer in under 60 s on Windows, with the same answers as today" | AC1 and AC2 | in scope |
| R1 | "remove the work that is repeated or not needed" | the five causes above | in scope |
| R2 | "not worked out in a dearer way after an edit" | the run after one method changed | in scope |
| AC1 | "each take under 60 s, also with an index 3,500 files behind" | the real command, on Windows | in scope |
| AC2 | "Every state, fingerprint and table answer is the same" | one digest over all answers, base and head | in scope |
| AC3 | "counts the work … not the clock, and fails on the base" | opens, git commands, bytes reserved | in scope |
| C1 | "No answer becomes less exact to be faster" | git's text only when nothing is edited and the size agrees | in scope |
| C2 | "Every read of a file still goes through the containment rule" | `read_bytes` stays the one door to the disk | in scope |
| C3 | "Made-up data only" | fixtures and the checkout are generated | in scope |

| AC | Falsifiable form | Verdict |
|---|---|---|
| AC1 | seconds of each command ≤ 60 | falsifiable |
| AC2 | digest(base) = digest(head) in both index states | falsifiable |
| AC3 | the named tests fail with the base's code | falsifiable |

code graph: not available — the index is contract v21, the server v22. Callers were found with grep.

`BASELINE: green — 7,803 passed, 5 skipped, no failure`

Ran at 8a743575587a96ef63126bd964cc5f574e3e7094 (pre-change)

```
$ gh run view 52989802501 --log   # CI on this commit, py3.12, shards 1-4
2271 passed, 1 skipped · 1704 passed, 3 skipped · 1940 passed · 1888 passed, 1 skipped
```

`TRACK: backend — 0/15 touched files under UI paths`

`RULE SECTIONS: 6 applicable — 6 by change-type | 0 by recalled handle — §R1.1 (core code) ✅ no language is named in the core, §R1.4 (store) ✅ no SQL added, §R4.2 (determinism) ✅ same digest, §R7.2 (docs) ✅ ledger and CHANGELOG, §R7.5 (comments) ✅ at most 3 lines, §R9.3 (containment) ✅ no write path changed`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `containment.read_bytes` reads by the size the file states, then up to the limit if it grew. The path is resolved once.
2. `_Look._mentioning` reads each file once for all names.
3. A file that is committed and not edited is searched in git's own store, one git process for all of them, up to 256 MiB. Its
   text counts only when the file on disk has its size (LF or CRLF); a link and any other file are read from disk. A file that
   git was told not to look at (skip-worktree, assume-unchanged) or that git converts (`filter`, `ident`,
   `working-tree-encoding`) is read from disk too (added after review). Only the search uses git's text: fingerprints and
   parses still read the disk.
4. `_again` looks for the plain word before it runs the pattern.
5. `written.object_prints` asks git once for up to 200 names, a Windows command line being limited. A file meets the slow
   pattern only for the names its text holds (added after review).
6. `written.texts_of` opens files four at a time; `prints.of` has it open the anchored files first (added after review).

### Rejected alternatives

- (a) Keep more answers in the cache: an edit would still ask them all, and a stale answer is worse than a slow one.
- (b) `git grep -i` for the search: its case folding and its view of UTF-16 are not the ones used here (C1).
- (c) Threads to open files: rejected at first, then taken with four threads, once the state after a pull was measured. More
  than four gave nothing: 200 files took 28.8 s with 1, 9.2 with 4, 8.1 with 8, 7.7 with 16.
- (d) No text from git at all, which would close the limit below: over 280 s after a pull.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| git's text and the disk's text name the same things when nothing is edited and sizes agree | **false as first written** | both reviewers broke it with files git does not look at or converts; those are read from disk now, eight cases tested. A limit stays, see below |

**Known limit.** Git's text stands in for a file that `git status` calls unedited. Three states git does not see were found by the
challenger, and there a new name in the file can be missed: an edit that keeps the size and the time of the file; a filter
removed from `.gitattributes` without the file being written again; `git replace` on a file. The kept answers of
`curated.json` already went by time and size before this change.

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | read by size, resolve once | `code_atlas/containment.py` | every contained read | R1 C2 | 1/1 |
| 2 | one read, git's store, plain search | `code_atlas/curated_code.py` | curated checks | R1 C1 | 1/1 |
| 3 | several words in one search | `code_atlas/gitutil.py` | its three callers | R1 | 1/1 |
| 4 | caller | `code_atlas/doc_refs.py` | `verify_refs` | R1 | 1/1 |
| 5 | caller | `wiki_kit/briefing/page.py` | the briefing | R1 | 1/1 |
| 6 | many prints at once | `wiki_kit/prints.py` | rules commands | R1 R2 | 1/1 |
| 7 | caller | `wiki_kit/rules_changed.py` | `rules-changed` | R1 | 1/1 |
| 8 | many objects at once | `wiki_kit/written.py` | rules commands | R1 | 1/1 |
| 9 | proving tests | `tests/test_wiki_rules_check.py` | none identified | AC3 C1 | 1/1 |
| 10 | proving tests | `tests/test_limits_and_containment.py` | none identified | AC3 C2 | 1/1 |
| 11 | release line | `CHANGELOG.md` | none identified | G1 | 1/1 |
| 12 | bookkeeping | `docs/TOKEN_LEDGER.md` | none identified | G1 | 1/1 |
| 13 | the count | `AGENTS.md` | none identified | AC3 | 1/1 |
| 14 | the lesson | `docs/LESSONS.md` | none identified | G1 | 1/1 |
| 15 | ticket and this doc | `docs/tasks/547_curated-check-speed.md` | none identified | AC1 AC2 | 1/1 |
| 16 | the two git commands this adds (after review) | `SECURITY.md` | none identified | C2 | 1/1 |

`HANDLES: 3 recalled | 2 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

- `count-the-cost-not-the-clock` — traced: `git grep -n "time.perf_counter" -- tests/test_wiki_rules_check.py` prints nothing; the tests
  count opens, git commands and bytes.
- `ask-the-cheap-answer-before-the-costly-one` — traced: `_again` returns on the plain search; six cases compare it with the pattern.
- `a-baseline-needs-a-frozen-tree` — does not apply because the baseline is CI's run of a pushed commit.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 | runtime (Windows) | the real command, seven situations, base and head | synthetic | ✅ |
| AC2 | runtime (Windows) | the digest of all answers, base and head | synthetic | ✅ |
| AC3 | integration | the counting tests, run on the base's code | authored | ✅ |

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

- **Exclusion, approved by the maintainer on 2027-01-01:** the three states under *Known limit*, against "No answer becomes less exact"
  and "An edit that is not committed still counts". `class: git-text-for-an-unedited-file` · `expiry:` when reading every changed
  file from disk just after a pull of 3,500 files takes under 60 s (over 280 s today).

**Proving test**

`pytest -q tests/test_wiki_rules_check.py tests/test_limits_and_containment.py -k "many_objects_ask or read_as_often or not_opened or taken_from_git or command_line or small_read"`

**Regression guards:** `test_the_plain_search_first_answers_as_the_pattern_does`,
`test_a_file_longer_than_its_stated_size_is_read_whole_or_refused`.

**Rollback:** revert the merge commit; no stored data, contract or schema change. One repo.

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

- Branch `fix/547-curated-check-speed`, cut from `8a743575`. Implementer: main loop (not dispatched). Two commits: the change with its
  tests, and the docs; squashed before the push, so rounds 1 and 2 saw commits that are no longer on the branch.
- **Verification sweep.** *File axis:* `git diff --name-only 8a743575..HEAD` ⊆ rows 1–16 ✅. *Behaviour axis:* approach 1, 2 and 4
  as approved; 3 and 5 changed and 6 was added after review.

| Approved bullet | What was implemented | `path:line` | Surfaced to review |
|---|---|---|---|
| Approach 3: git's text for unedited files | not for a file git does not look at or converts | `code_atlas/gitutil.py` `unlike_head` | round 2 |
| Approach 5: one question to git | a file meets the pattern only for names it holds | `wiki_kit/written.py` `object_prints` | round 2 |
| Approach 6 (added) | four files opened at a time | `wiki_kit/written.py` `texts_of` | round 3 |

**Fails without the change** — the base's code with this branch's tests:

Ran at 8a743575587a96ef63126bd964cc5f574e3e7094 (pre-change)

```
$ pytest -q tests/test_wiki_rules_check.py tests/test_limits_and_containment.py -k "many_objects_ask or read_as_often or not_opened or taken_from_git or command_line or small_read"
6 failed in 2.83s
```

**After:** `6 passed in 2.62s`. The two tests of round 2's fixes that need new behaviour (`side_by_side`, `git_cannot_say`) fail on the code
of round 2: `2 failed, 114 passed`.

**Same answers:** one digest (`8bd0392d98`) over all answers of `rules-check` in every timed run, base and head, both index states.

- **Design-invalidation / re-gate:** none.

## Phase 4 — review

- **reviewer** (`REVIEWER: ON`, `reviewer`): round 1, a conditional LGTM with three findings, all fixed. Round 2, changes requested:
  a git failure read as "nothing edited"; fixed with four minors. Round 3 on the threads: LGTM with four minors, all taken: a named
  pipe is not opened, two missing tests, the limit in full in `CHANGELOG.md`.
- **challenger** (`CHALLENGER: ON`, ticket-blind): round 1 found 6 met, 2 not met, 1 can't tell: a filter that keeps the size, and
  `skip-worktree`. Both read from disk now. Round 2: 7 met, 2 not met, the *Known limit*. Round 3: the same two, and the same named
  pipe, which the base answered and the branch hung on; fixed in the commit below.

`CHALLENGER VERDICT: 9 requirement(s) rebuilt | 7 met | 2 not met | 0 can't tell | 2 not-met covered by a recorded exclusion`

- **After round 3** the fixes stayed inside the named findings, so they were checked in the main loop: 306 related tests pass, and
  each of the three new tests fails or hangs without its fix.
- **Scope:** diff ⊆ rows 1–16.
- **Measured proof:** `PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not
  green@head | 0 flaky | 1 could-not-run` — the script has no reader for pytest; the by-hand proof is in Phase 3.
- **Gate** — in the Linux test image, from a bundle of this branch:

Ran at c5ea56f818a586cb7c3b1e4c3262da3d09f19eeb

```
$ sh scripts/gate.sh
      1 failed, 7832 passed, 9 skipped in 270.43s (0:04:30)
  28 passed · 1 failed · 0 skipped · 308 s
GATE RED — 1 check(s) failed
```

  The one failure is `test_a_finished_task_records_what_it_cost[547]`: the ledger row had no PR link yet. The gate on the pushed head,
  with the link, is in the PR.

- **Ph3/4 proven by:** G1, AC1 — the table of seconds above · AC2 — one digest in every run · R1, R2, AC3 — the six proving tests, red on
  the base · C1 — the eight cases of files git does not hold, with the exclusion above · C2 —
  `tests/test_limits_and_containment.py` · C3 — every fixture is generated. `9/9`.
- **Verdict:** LGTM. Reviewed at c5ea56f818a586cb7c3b1e4c3262da3d09f19eeb · reviewed files: the 16 of the change list · working doc
  `docs/tasks/547_curated-check-speed.md`.

## Phase 5 — finalise

`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

Lesson: 547-C1.

### Cost ledger

| Phase | Dispatch | Tokens |
|---|---|---|
| review | `reviewer` round 1 | 134,552 |
| review | `challenger` round 1 | 139,182 |
| review | `reviewer` round 2 | 163,658 |
| review | `challenger` round 2 | 194,671 |
| review | `reviewer` round 3 | 189,960 |
| review | `challenger` round 3 | 95,780 |
| all | main loop | unmeasured (the host does not surface it) |

`LEDGER TOTAL: 917,803 · top cost driver: review/challenger round 2`

### Not verified, or done differently

- Timed on a made-up checkout on one Windows laptop, never on the reporter's repo. The reporter's machine was busy; this one was idle.
- The code and its tests were written before phases 0–2 were recorded here.
- The run contract's path list was bound before row 16 was added.
- Windows device names as an anchor were not tried.
