---
id: 546
slug: curated-state-beside
title: A curated line shows its state wherever it is printed
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [542, 547]
---

## Goal

A curated line shows whether its code changed since it was checked, in every place that prints it.

## Finding

Reported by the maintainer with 0.16.0: `before-change` prints curated lines without their state. After the method behind a
line changed, its output is identical to the output before the change.

## Scope / Deliverables

- `before-change` and `brief --on` show the same marks as `rules --on`: "changed" when the code changed, "not compared" when it
  could not be compared.
- The tools `impact`, `read_symbol` and `find_references` show the same state in the field `curated`.

## Acceptance criteria

- After the method behind a line changed, `before-change` and `brief --on` differ from before and carry the mark of `rules --on`.
- A line that could not be compared says so in both commands and in the three tools.
- The three tools name the line whose method or SQL object changed, also from a linked worktree.
- Lines past the first three are not left out of the state.
- A test for each fails on the base.

## Constraint

- The core holds no language branch (R1.1). Where it cannot tell, it says "not compared"; it never says "unchanged" by guess.
- A repo without a curated wiki, or code without a line, gets the answer it always got.
- Made-up data only in the repository.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2027-01-01
- **Current phase:** finalise
- **Next action:** the maintainer reviews the PR
- **Blocked on:** none
- **Revert:** revert the merge commit; nothing stored changes.
- **KEY:** 546 · **work_doc_mode:** embed · Run mode: `/mango:autorun 546 --base fix/547-curated-check-speed` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `fix/546-curated-state-beside` cut from `fix/547-curated-check-speed@ca8f364f` (PR #316, merged 2027-01-01).
- RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- **Order, stated:** the code and its tests were written before phases 0–2 were recorded here.
- Budget: call-ceiling unknown (the ledger holds no call counts); token budget unknown.

## Phase 0 — refine

`PREMISE: 4 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 3 claim(s) surfaced | 0 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 0 unresolved surfaced | 0 want-decision asked | 0 how-decision resolved+cited | 0 ASSUMED | skip: yes`

Checked: tickets 542, 547, R1.1 and the command `rules --on`. The maintainer named the marks, the two commands and the three
tools. Recalled: `a-coverage-walk-tries-every-answer-shape` · `a-claim-lives-in-every-copy` · `measure-the-state-the-user-is-in`.

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Finding · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=3 R=2 G=1 AC=5`

`CLARIFICATION: 0 raised | 0 self-resolved (cited) | 0 for human decision`

`STRUCTURE: native`

| ID | Verbatim | Interpretation | Status |
|---|---|---|---|
| G1 | "shows whether its code changed … in every place that prints it" | two commands, three tools | in scope |
| R1 | "`before-change` and `brief --on` show the same marks as `rules --on`" | AC1 | in scope |
| R2 | "The tools … show the same state in the field `curated`" | AC2, AC3 | in scope |
| AC1 | "differ from before and carry the mark of `rules --on`" | the `Mark:` text, both commands | in scope |
| AC2 | "A line that could not be compared says so in both commands and in the three tools" | "not compared", `not_compared` | in scope |
| AC3 | "The three tools name the line … also from a linked worktree" | `changed`, a method and an SQL object | in scope |
| AC4 | "Lines past the first three are not left out of the state" | the ids by state cover every line | in scope |
| AC5 | "A test for each fails on the base" | the proving test | in scope |
| C1 | "it never says "unchanged" by guess" | what the index cannot tell is `not_compared` | in scope |
| C2 | "A repo without a curated wiki, or code without a line, gets the answer it always got" | no field, no text | in scope |
| C3 | "Made-up data only" | fixtures are generated | in scope |

| AC | Falsifiable form | Verdict |
|---|---|---|
| AC1 | the mark's text is in the output after an edit, not before | falsifiable |
| AC2 | a line without a fingerprint is named as not compared, five places | falsifiable |
| AC3 | the id is under `changed` after an edit, for each tool | falsifiable |
| AC4 | a fourth line's id is under its state though its text is not shown | falsifiable |
| AC5 | the named tests fail with the base's code | falsifiable |

code graph: not available — the index is contract v21, the server v22. Callers were found with grep.

`BASELINE: green — 7,833 passed, 9 skipped, no failure`

Ran at ca8f364f9b700f048d03b5478bf5cfc7f56d72b6 (pre-change)

```
$ sh scripts/gate.sh   # Linux test image
  PASS   345s  pytest -q (whole files per worker, 481)
GATE GREEN — all 29 checks passed
```

`TRACK: backend — 0/17 touched files under UI paths`

`RULE SECTIONS: 6 applicable — 6 by change-type | 0 by recalled handle — §R1.1 (core code) ✅ kinds come from the contract, no language is named, §R1.4 (store) ✅ no SQL added, §R4.2 (determinism) ✅ states in one fixed order, §R7.2 (docs) ✅ ledger and CHANGELOG, §R7.5 (comments) ✅ at most 3 lines, §R9.3 (containment) ✅ the one new read goes through `read_bytes``

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `curated_lines.states` and `by_state` say, from one comparison, which anchors and which lines are in each state but "unchanged".
2. `before-change` and `brief --on` use `prints.of`, the check behind `rules --on`, and print its marks. The first line of the
   block names the ids by state, for every line.
3. The tools cannot import the kit, so they ask the index through `curated_code.places`. What the index does not hold is
   `not_compared`, unless the file holds no text that could define the member: then `not_found`. A failed comparison is
   `not_compared` and never costs the answer.
4. The tools read the caller's worktree.

### Rejected alternatives

- (a) Move the kit's text search into the core: it names languages (R1.1).
- (b) Call the kit from the tools: the core must not import it.
- (c) Only mark the three lines shown: a change on the fourth would be silent (AC4).

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| the state is cheap enough for every tool answer | verified | see the cost below |

**Cost**, on Windows, made-up checkout (14,507 files, 176 lines), seconds added to one tool answer: 0.06–0.09 for a method and
0.21–0.37 for an SQL object. With an index 3,500 files behind: 4.95 the first time, then 0.17–0.20 and 0.85–1.36.

**Known difference.** `rules --on` also looks in the text, so it can say more than the tools. A tool says `not_compared` for a dropped SQL
object and for a removed method whose name still stands in its file, in a comment for example; and `not_found` where `rules --on` says
"gone" for PHP. `docs/wiki-standard/curated.md` says so.
A method given as `Object.name = function` is not in the index, so a tool never says that it changed. A tool that finds no such symbol
shows no line, so no state; a syntax error in the main checkout does this. Nor does one asked for a method that the index names without
its class or object. The last two were so on the base.

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | the states of lines | `code_atlas/curated_lines.py` | rows 2, 5 | R1 R2 | 1/1 |
| 2 | the state in the field `curated` | `code_atlas/curated_beside.py` | the three tools | R2 C1 C2 | 1/1 |
| 3 | the new fields hold repo text | `code_atlas/untrusted.py` | the three tools | R2 | 1/1 |
| 4 | the marks, made shareable | `wiki_kit/rules.py` | `rules` | R1 | 1/1 |
| 5 | marks and ids by state | `wiki_kit/rules_on.py` | `before-change`, `brief --on` | R1 C2 | 1/1 |
| 6 | proving tests | `tests/test_wiki_rules_on.py` | none identified | AC5 | 1/1 |
| 7 | every state reaches the walk | `tests/test_untrusted_output.py` | none identified | R2 | 1/1 |
| 8 | what an agent does with it | `scripts/gen_skill.py` | rows 9–11 | G1 | 1/1 |
| 9 | generated | `contrib/agent-brief.md` | none identified | G1 | 1/1 |
| 10 | generated | `contrib/skill/SKILL.md` | none identified | G1 | 1/1 |
| 11 | generated | `contrib/claude-code/plugin/skills/code-atlas/SKILL.md` | none identified | G1 | 1/1 |
| 12 | the standard | `docs/wiki-standard/curated.md` | none identified | G1 | 1/1 |
| 13 | release line | `CHANGELOG.md` | none identified | G1 | 1/1 |
| 14 | bookkeeping | `docs/TOKEN_LEDGER.md` | none identified | G1 | 1/1 |
| 15 | the count | `AGENTS.md` | none identified | AC5 | 1/1 |
| 16 | the lesson, if any | `docs/LESSONS.md` | none identified | G1 | 1/1 |
| 17 | ticket and this doc | `docs/tasks/546_curated-state-beside.md` | none identified | G1 | 1/1 |
| 18 | can this text define the member? (added after round 1) | `code_atlas/curated_code.py` | rows 2, `--curated-code` | R2 C1 | 1/1 |
| 19 | a refusal keeps the lines (added after round 2) | `code_atlas/tools/read_symbol.py` | its stale answers | AC2 | 1/1 |
| 20 | the same | `code_atlas/tools/find_references.py` | its stale answers | AC2 | 1/1 |

`HANDLES: 3 recalled | 3 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-coverage-walk-tries-every-answer-shape` — traced: `tests/test_untrusted_output.py` now holds an anchor in each of the four states.
- `a-claim-lives-in-every-copy` — traced: `python scripts/gen_skill.py` (the drift check) exits 0, so the three copies agree.
- `measure-the-state-the-user-is-in` — traced: the cost above was also measured with an index 3,500 files behind.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 | integration | both commands, before and after an edit, against `rules --on` | authored | ✅ |
| AC2 | integration | a line without a fingerprint, commands and tools | authored | ✅ |
| AC3 | integration | each tool, a method, an SQL object, a linked worktree | authored | ✅ |
| AC4 | integration | five lines on one method | authored | ✅ |
| AC5 | integration | the tests run on the base's code | authored | ✅ |

`EXCLUSIONS: 6 recorded | 6 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test**

`pytest -q tests/test_wiki_rules_on.py -k "state or callers_worktree or still_said or never_guesses or renamed or may_define or cut_list or without_its_owner or cannot_read or bounded_time"`

**Regression guards:** the other tests of `tests/test_wiki_rules_on.py`, `tests/test_untrusted_output.py`.

**Rollback:** revert the merge commit; no stored data, contract or schema change. One repo.

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

- Branch `fix/546-curated-state-beside`, cut from `ca8f364f`. Implementer: main loop (not dispatched).
- **Verification sweep.** *File axis:* `git diff --name-only ca8f364f..HEAD` ⊆ rows 1–20 ✅. *Behaviour axis:* approach 1–4 as
  approved.

**Fails without the change** — the base's code with this branch's tests:

Ran at ca8f364f9b700f048d03b5478bf5cfc7f56d72b6 (pre-change)

```
$ pytest -q tests/test_wiki_rules_on.py -k "state or callers_worktree or still_said or never_guesses or renamed or may_define or cut_list or without_its_owner or cannot_read or bounded_time"
45 failed, 39 deselected in 12.72s
```

**After:** `45 passed, 39 deselected in 13.65s`.

- **Design-invalidation / re-gate:** twice. After round 2, two tools dropped the lines when they could not read the changed file: rows
  19 and 20. After round 1: a plain search for the name missed a renamed method, and the better
  test needs the parsed file, so row 18 was added and Gate 2 closed again on artifacts. Both seats read the result in round 2.

## Phase 4 — review

- **reviewer** (`REVIEWER: ON`, `reviewer`): round 1, a conditional LGTM, two important findings and four minor. Round 2, the same: a method
  of an object literal read as `not_found`. Round 3, LGTM once two findings land: a method that shares a line with a class read as
  `not_found`, and a search that took 32 s on a 112 KB line. All fixed. One minor not taken: a log line, as the core does no logging.
- **challenger** (`CHALLENGER: ON`, ticket-blind): round 1, 11 met of 12. Round 2, 7 of 10. Round 3, 7 of 11; one of the four not met
  (`not_found` for code that stands) is the reviewer's first finding and is fixed, so it counts as met below.

`CHALLENGER VERDICT: 11 requirement(s) rebuilt | 8 met | 3 not met | 0 can't tell | 3 not-met covered by a recorded exclusion`

- **Exclusions**, put to the maintainer as a table with a recommendation to accept; the maintainer left the choice to this run on
  2027-01-01, and it accepted them. They cover the three requirements not met. None of them says "unchanged" wrongly.

| `rules --on` against the tools | Expiry |
|---|---|
| a dropped SQL object: "not found", against `not_compared` | the index records dropped objects |
| a removed method whose name still stands in its file: "gone" in PHP, against `not_compared` | the core may ask an adapter if a text defines a member |
| a removed PHP method: "gone", against `not_found` | the same |
| `Object.name = function` changed: "changed", against `not_compared` | the index holds such a member |
| a syntax error in the main checkout: `read_symbol` and `find_references` show no line | a miss in a stale file answers with that file's lines |
| a method the index names without its owner: by name, no line | the index names the owner |

- **After round 3** the fixes stayed inside the named findings and rows 6, 12 and 18, so they were checked in the main loop: each new test
  is red on the code of round 3, and the related tests pass.
- **Scope:** diff ⊆ rows 1–20.
- **Measured proof:** `PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not
  green@head | 0 flaky | 1 could-not-run` — the script has no reader for pytest; the by-hand proof is in Phase 3.
- **Gate** — in the Linux test image, from a bundle of this branch:

Ran at fcef370a316300869d3ce2f53bed208830ff2db6

```
$ sh scripts/gate.sh
      2 failed, 7878 passed, 9 skipped in 351.38s (0:05:51)
  28 passed · 1 failed · 0 skipped · 395 s
GATE RED — 1 check(s) failed
```

  Both failures are bookkeeping: this ticket was still open and had no ledger row. The gate on the pushed head is in the PR.

- **Ph3/4 proven by:** G1, R1, AC1 — both commands before and after an edit · R2, AC2, AC3 — each tool, a method, an SQL object, a linked
  worktree, with the exclusions above · AC4 — five lines on one method, and 52 · AC5 — 45 tests red on the base · C1 — the tests on
  `may_define`, a member without its owner and a failed comparison · C2 — the tests that stood before · C3 — every fixture is
  generated. `10/10`.
- **Verdict:** LGTM. Reviewed at fcef370a316300869d3ce2f53bed208830ff2db6 · reviewed files: the 20 of the change list · working doc
  `docs/tasks/546_curated-state-beside.md`.

## Phase 5 — finalise

`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

Lesson: 546-C1.

### Cost ledger

| Phase | Dispatch | Tokens |
|---|---|---|
| review | `reviewer` round 1 | 159,033 |
| review | `challenger` round 1 | 141,153 |
| review | `reviewer` round 2 | 189,270 |
| review | `challenger` round 2 | 151,895 |
| review | `reviewer` round 3 | 77,720 |
| review | `challenger` round 3 | 212,673 |
| all | main loop | unmeasured (the host does not surface it) |

`LEDGER TOTAL: 931,744 · top cost driver: review/challenger round 3`

### Not verified, or done differently

- The code and its tests were written before phases 0–2 were recorded here.
- The last fixes came after both reviews; tests checked them, not a fourth round.
- Not tried: a real MCP client, and the tests on native Windows.
- An ignore file in UTF-16 stops `impact` and `find_references`. It did so before this ticket, and is not fixed here.
