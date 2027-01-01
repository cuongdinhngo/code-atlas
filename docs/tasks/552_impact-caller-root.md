---
id: 552
slug: impact-caller-root
title: impact takes a caller_root
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [551]
---

# 552 — `impact` takes a `caller_root`

**Problem.** `impact` puts the curated lines on the code beside its answer. It reads them in the main
checkout unless the client reports the linked worktree as its root. An agent whose session started in the
main checkout and who works in a linked worktree gets the lines of the wrong branch, or none.
`read_symbol` and `find_references` take a `caller_root` for this (408); `impact` has none.

**Wanted.** `impact(caller_root=<top of the worktree>)` for one call.

- The curated lines and their states come from that checkout.
- The radius itself stays that of the index, and the answer says that it is about another commit when it
  is, as an answer with roots does (366).
- A value that is no checkout of this repository is refused, with the same words as in the other tools.
- Without it nothing changes.

## Acceptance criteria
- AC1 — With `caller_root`, `curated` holds the lines of the linked worktree and the state of its code,
  while the session's root is the main checkout.
- AC2 — The answer about a worktree on another commit is labelled as it is with roots.
- AC3 — A relative path, a folder that is not there and a checkout of another repository are refused.
- AC4 — Without `caller_root` the answer is byte for byte what it was.
- AC5 — The tool's text and the agent guides say what it changes and what it does not.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2027-01-01
- **Current phase:** finalise
- **Next action:** the merge, by the maintainer
- **Blocked on:** none
- **Revert:** revert the merge commit; nothing is stored.
- **KEY:** 552 · **work_doc_mode:** embed · Run mode: `/mango:autorun 552 --base feat/551-wiki-feedback` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/552-impact-caller-root`, on `feat/551-wiki-feedback`.
- Budget: call-ceiling unknown (the ledger holds no call counts); token budget unknown.

## Phase 0 — refine

`PREMISE: 4 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 0 unresolved surfaced | 0 want-decision asked | 0 how-decision resolved+cited | 0 ASSUMED | skip: yes`

refine skipped: 0 unresolved product-decisions. The parameter, its words and its refusals are those of 408.
Recalled: `a-new-parameter-meets-the-surface-guards` · `a-claim-lives-in-every-copy`.

## Phase 1 — analysis

`SECTIONS: 3 found (Problem · Wanted · Acceptance criteria) | 3 decomposed | ROWS: C=1 R=4 G=1 AC=5`

`CLARIFICATION: 0 raised | 0 self-resolved (cited) | 0 for human decision`

`STRUCTURE: native`

| ID | Verbatim | Interpretation | Status |
|---|---|---|---|
| G1 | "gets the lines of the wrong branch, or none" | the lines of the worktree the call names | in scope |
| R1 | "The curated lines and their states come from that checkout" | as written | in scope |
| R2 | "The radius itself stays that of the index" | no overlay of the graph | in scope |
| R3 | "refused, with the same words as in the other tools" | `require_caller_root` | in scope |
| R4 | "Without it nothing changes" | as written | in scope |
| AC1–AC5 | as in the ticket | as written | in scope |
| C1 | each criterion is a test that fails first, made-up data only | the proving tests | in scope |

| AC | Falsifiable form | Verdict |
|---|---|---|
| AC1–AC5 | each names a call and what its answer holds | falsifiable |

code graph: not available — the index is contract v21, the server v22. Callers were found with grep.

`BASELINE: green — 8,240 passed / 10 skipped, 0 failed (gate of 550)`

`TRACK: backend — 0/12 touched files under UI paths`

`RULE SECTIONS: 5 applicable — 5 by change-type | 0 by recalled handle — §R1.1 (core code) ✅ no language is named, §R5.3 (bad input) ✅ refused loud, §R7.2 (docs) ✅ ledger and CHANGELOG, §R7.5 (comments) ✅ at most 3 lines, §R9.3 (containment) ✅ only a checkout of this repository`

`SCOPE: S` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `impact` takes `caller_root`, checks it with `require_caller_root` and hands it to `curated_beside.beside`, as `read_symbol` does.
2. The graph walk is not touched. The label of an answer about another commit comes from the query guard, which reads the argument.
3. *(added after review round 1)* A miss of `impact` for a named worktree answers `caller_checkout_unknown`, as the tool never
   read that worktree's graph: the guard is told so with `reads_worktree=False`.

### Rejected alternatives

- (a) Overlay the radius with the worktree's files: callers of callers in changed files would be half old, half new.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| the guard reads `caller_root` of any tool | verified | `test_impact_takes_the_lines_of_the_worktree_a_call_names`, last assert |

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | the parameter | `code_atlas/tools/impact.py` | none identified | R1–R4 | 1/1 |
| 2 | the guide text | `scripts/gen_skill.py` | rows 3–5 | AC5 | 1/1 |
| 3 | generated | `contrib/agent-brief.md` | none identified | AC5 | 1/1 |
| 4 | generated | `contrib/claude-code/plugin/skills/code-atlas/SKILL.md` | none identified | AC5 | 1/1 |
| 5 | generated | `contrib/skill/SKILL.md` | none identified | AC5 | 1/1 |
| 6 | generated | `tests/fixtures/tool_manifest.json` | none identified | AC5 | 1/1 |
| 7 | the tool's page | `docs/TOOLS.md` | none identified | AC5 | 1/1 |
| 8 | proving tests | `tests/test_wiki_rules_on.py` | none identified | C1 | 1/1 |
| 9 | which tools take it | `tests/test_per_call_caller_root.py` | none identified | C1 | 1/1 |
| 10 | the size of the tool list | `tests/test_tool_surface_budget.py` | none identified | C1 | 1/1 |
| 11 | release line | `CHANGELOG.md` | none identified | G1 | 1/1 |
| 12 | spend | `docs/TOKEN_LEDGER.md` | none identified | G1 | 1/1 |
| 13 | a recalled lesson seen again | `docs/LESSONS.md` | none identified | G1 | 1/1 |
| 14 | the count | `AGENTS.md` | none identified | C1 | 1/1 |
| 15 | ticket and this doc | `docs/tasks/552_impact-caller-root.md` | none identified | G1 | 1/1 |
| 16 | a miss is no absence | `code_atlas/ref_check.py` | `attach_ref_check`, one caller: row 17 | R2 | 1/1 |
| 17 | the guard is told | `code_atlas/tools/schema_guard.py` | default unchanged for the other tools | R2 | 1/1 |
| 18 | `impact` says so | `code_atlas/main.py` | none identified | R2 | 1/1 |
| 19 | the comment of the reason | `code_atlas/tools/nav_result.py` | none identified | R2 | 1/1 |
| 20 | proving test of row 16 | `tests/test_caller_checkout_unknown.py` | none identified | C1 | 1/1 |
| 21 | the reason's other copy | `docs/CONVENTION.md` | none identified | AC5 | 1/1 |
| 22 | the reason's other copy | `docs/design/payload.md` | none identified | AC5 | 1/1 |

Rows 16–20 answer finding 1 of review round 1; the list grew, so both reviews ran again on the whole change.
Rows 21 and 22 answer finding 3 of round 2, whose text named both files; docs only, so no third round.

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-new-parameter-meets-the-surface-guards` — traced: `grep -rln "caller_root\|SURFACE_CAP" tests` names rows 9 and 10.
- `a-claim-lives-in-every-copy` — traced: `grep -rn "caller_root" docs contrib` names rows 2–5 and 7.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1, AC2, AC4 | integration | the guarded tool on a made-up repo with a linked worktree | authored | ✅ |
| AC3 | integration | four values the tool refuses | authored | ✅ |
| AC5 | contract | the published schema and the generated guides | authored | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test**

`pytest -q tests/test_per_call_caller_root.py tests/test_wiki_rules_on.py`

**Regression guards:** the tests of `impact`, `tests/test_tool_manifest.py`, `tests/test_skill_drift.py`.

**Rollback:** revert the merge commit. One repo.

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

- Branch `feat/552-impact-caller-root`. `implementer — not dispatched`: the change is one argument in one tool.
- **Order, stated:** the code and its tests were written before phases 1–2 were recorded here; the ticket text came first.
- **Verification sweep.** *File axis:* rows 1–22. *Behaviour axis:* approach 1–3 as written.

**Fails without the change** — 551's code with this branch's tests:

Ran at 62c5973ff81cf722cd7297d5dba14f901ba36b8c (pre-change)

```
$ pytest -q -n 4 --dist loadfile tests/test_wiki_rules_on.py tests/test_per_call_caller_root.py
6 failed, 99 passed in 114.61s (0:01:54)
```

The test of row 20 on the code of round 1 (`dd1a01a8`) gave 2 failed, 6 passed: the miss read `no_such_symbol`.

**After**, with every test file about impact, tools, guides, checkouts and curated lines:

Ran at ecd0d08e93d3e59567d5a31e02c7f9b24721e781

```
$ pytest -q -n 9 --dist loadfile $(ls tests/*.py | grep -i "impact\|curated\|agent\|skill\|tool\|manifest\|caller\|worktree\|nav_\|…")
925 passed in 73.44s (0:01:13)
```

## Phase 4 — review

- **reviewer** (`REVIEWER: ON`, `reviewer`), round 1: CHANGES REQUESTED, three findings; the one in the code: a miss for a named
  worktree read as a plain absence. Round 2 on `532e0e2f..9051ba76`: LGTM, four minor findings, all fixed.
- **challenger** (`CHALLENGER: ON`, ticket-blind): 7 of 7 met in both rounds. Round 2 found one sentence of `docs/TOOLS.md` too
  broad: at another commit, beside a subject that resolved, and for a route, the miss has another label. The sentence is narrowed.

`CHALLENGER VERDICT: 7 requirement(s) rebuilt | 7 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

- The fixes after round 2 are texts, one comment and one argument of a test; they were checked in the main loop.
- **Scope:** diff ⊆ rows 1–22.
- **Measured proof:** the script has no reader for pytest, `could-not-run`; the by-hand proof is in Phase 3.
- **Ph3/4 proven by:** AC1–AC5 by the tests of rows 8, 9 and 20. `5/5`.
- **Verdict:** clean. Reviewed at ecd0d08e93d3e59567d5a31e02c7f9b24721e781 · reviewed files: the 22 of the change list · working doc `docs/tasks/552_impact-caller-root.md`.

## Phase 5 — finalise

`CLAIMS: 2 claim(s) from 2 lesson entr(ies) | T1=0 T2=2 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 2 recurring | 0 superseded (0 retired) | 2 promotion candidate(s)`
`FALSIFY: 2 candidate(s) checked | 2 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 2 type-2 claim(s) with seen ≥ 2 | 2 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 2 proposed | 0 human-ratified | destinations: docs/AGENT_BRIEF.md, docs/ENGINEERING_RULES.md | mango files written: 0`

Both wait for the maintainer: `/mango:promote`.

### Cost ledger

| Phase | Dispatch | Tokens |
|---|---|---|
| review 1 | `reviewer` | 123,509 |
| review 1 | `challenger` | 120,507 |
| review 2 | `reviewer` | 131,837 |
| review 2 | `challenger` | 116,120 |
| all | main loop | unmeasured (the host does not surface it) |

`LEDGER TOTAL: 491,973 · top cost driver: review/reviewer`

### Not verified, or done differently

- In a call with several subjects, one that only the worktree holds is counted in `seeds_dropped` and not named.
- Which lines stand beside the answer follows from where the index has the code: a line on a file that only the worktree holds is
  found by its path, not by a symbol in it.
- A signed answer carries the worktree's path in its `call=`.
