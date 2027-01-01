---
id: 551
slug: wiki-feedback
title: Write the pull request section about the curated wiki
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [550]
---

# 551 — Write the pull request section about the curated wiki

**Problem.** The hooks of 550 ask for a "Wiki feedback" section in a pull request. Today its author has
to look up by hand whether the wiki was asked and what it showed, though the record (549) holds both.

**Wanted.** `code-atlas-wiki feedback` prints a Markdown section for the pull request, from the record of
this branch:

```
## Wiki feedback & improve

- **Asked:** yes (id, wiki version) · could not ask (why) · stopped, not asked (why) · no (why)
- **Question before:** 0 to 5
- **Shown:** ids, or how many and from which domain · nothing
- **Used:** id → what I did differently → where I checked it · none
- **Not used:** does not fit n · already known n · wrong or out of date n · not read n
- **Wrong or misleading:** id → what is true, and whether it led to a step · none
- **Missing:** what I had to find myself, and where · none
```

- It fills in Asked, Question and Shown. The other four stay marked for the author.
- Nothing shown: only Asked, Question and Missing.
- No file in the folders changed, or a skipped branch: "Asked: no, no application code" or "no, skipped
  branch", without an `ask`.
- It never prints the text of `--before`, and never says by itself that a line was used or helped.
- The hook that stops a pull request without the section names this command, ready to run.

## Acceptance criteria
- AC1 — After an `ask` with lines: Asked names its id and the wiki version, Question and Shown are filled,
  the other four are there and marked for the author.
- AC2 — After an `ask` without a line: Asked, Question and Missing only.
- AC3 — Nobody asked, the tool could not ask, or the work went on after two stops: each is said as such.
- AC4 — Only documents changed, or a skipped branch: the short section, without an `ask`.
- AC5 — The text of `--before` is never in the output.
- AC6 — A section printed by the command passes the pull request hook of 550.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2027-01-01
- **Current phase:** finalise
- **Next action:** the merge, by the maintainer
- **Blocked on:** none
- **Revert:** revert the merge commit; the command only reads.
- **KEY:** 551 · **work_doc_mode:** embed · Run mode: `/mango:autorun 551 --base feat/550-ask-hooks` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/551-wiki-feedback` cut from `feat/550-ask-hooks@f361b127`.
- Budget: call-ceiling unknown (the ledger holds no call counts); token budget unknown.

## Phase 0 — refine

`PREMISE: 5 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 3 claim(s) surfaced | 0 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 13 unresolved surfaced | 0 want-decision asked | 13 how-decision resolved+cited | 0 ASSUMED | skip: no`

The exposure-checker raised thirteen items:

| # | Item | Resolved | Source |
|---|---|---|---|
| 1 | several asks in one work | all of them: each id with its wiki version, a question for each, the lines of all together | "from the record of this branch" |
| 2 | more than one state | an ask that answered wins; then "stopped, not asked"; then the latest of "could not ask" and a stop | 550, "The way out": a stop after a failed check means the author could ask |
| 3 | an ask, and no application code | the ask is reported: "without an `ask`" says the short form needs none | "Wanted", third point |
| 4 | which asks are this branch's | `asks.work`, as the hooks count them | 549, 550 "Which `ask` counts" |
| 5 | what Shown covers | lines in full, or opened later; those given by id only are marked. Up to ten ids, then counts by domain | 549, ten lines in full |
| 6 | reasons in a public text | only the tool's own words: no path, no message of an error, no target | SEC-IN-08; AC5 |
| 7 | `--not-clean`, hidden lines | "not a first look", without its text; a line hidden since is counted, not named | 549, hidden lines |
| 8 | the why of "no" | the record has none: marked for the author | "fills in Asked" only from the record |
| 9 | "stopped" in `nudge` | the same record row, said as "after two reminders"; rows about the pull request text do not count | 550, `asks.NOT_ASKED` |
| 10 | unfilled fields and the hook | pass | AC6 |
| 11 | lines of the short form | Asked only; nobody asked with application code: Asked, Question ("none"), Missing | "Wanted", second and third point |
| 12 | no wiki; an unreadable record | the sentence of `ask`; the section with "could not tell". Exit 0 | 549; R1 of 550 |
| 13 | a wiki changed since | the version that answered, no more | AC1 |

Recalled: `a-claim-lives-in-every-copy` · `a-new-parameter-meets-the-surface-guards` · `a-closed-vocabulary-is-checked-by-membership`.

## Phase 1 — analysis

`SECTIONS: 3 found (Problem · Wanted · Acceptance criteria) | 3 decomposed | ROWS: C=2 R=5 G=1 AC=6`

`CLARIFICATION: 0 raised | 0 self-resolved (cited) | 0 for human decision`

`STRUCTURE: native`

| ID | Verbatim | Interpretation | Status |
|---|---|---|---|
| G1 | "its author has to look up by hand" | one command prints it | in scope |
| R1 | "fills in Asked, Question and Shown" | from the record | in scope |
| R2 | "Nothing shown: only Asked, Question and Missing" | form by what was shown | in scope |
| R3 | "No file in the folders changed, or a skipped branch" | the short form | in scope |
| R4 | "never prints the text of `--before`" | nor any other free text of the record | in scope |
| R5 | "names this command, ready to run" | full path and `--repo` | in scope |
| AC1–AC6 | as in the ticket | as written | in scope |
| C1 | SEC-IN-08 | wiki text on one printable line, in backticks | in scope |
| C2 | each criterion is a test that fails first, made-up data only | the proving test | in scope |

| AC | Falsifiable form | Verdict |
|---|---|---|
| AC1–AC6 | each names a state of the record and the lines printed | falsifiable |

code graph: not available — the index is contract v21, the server v22. Callers were found with grep.

`BASELINE: green — 8,019 passed / 9 skipped, 0 failed (gate of 549); 550's own tests 139 passed`

`TRACK: backend — 0/14 touched files under UI paths`

`RULE SECTIONS: 5 applicable — 5 by change-type | 0 by recalled handle — §R1.1 (core code) ✅ no language is named, §R4.1 (no network) ✅ none, §R7.2 (docs) ✅ ledger and CHANGELOG, §R7.5 (comments) ✅ at most 3 lines, §R9.3 (containment) ✅ it writes nothing`

`SCOPE: S` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `wiki_kit/feedback.py` reads the rows of this work through `asks.work` and prints the section; it writes nothing.
2. Without an ask it looks at the branch: skipped, or no application file changed since it began, is the short form.
3. An id is printed only when the wiki, as it is now, does not hide it.
4. The hook's message about the text of a pull request gives the command with its full path and `--repo`.

### Rejected alternatives

- (a) Let the hook write the section into the body: it would change what the author typed.
- (b) Stop a section whose author fields are still open: AC6 says a printed one passes.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| the rows of 549 and 550 hold all that is printed | verified | `wiki_kit/ask.py` `_answer`, `hooks/ask.py` `_stop`, `_could_not`, `_taken` |

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | the section | `wiki_kit/feedback.py` | none identified | R1–R4 C1 | 1/1 |
| 2 | two helpers made public | `wiki_kit/ask.py` | row 1 | R3 | 1/1 |
| 3 | the command | `wiki_kit/cli.py` | none identified | G1 | 1/1 |
| 4 | the message | `code_atlas/hooks/ask.py` | none identified | R5 | 1/1 |
| 5 | proving tests | `tests/test_wiki_feedback.py` | none identified | C2 | 1/1 |
| 6 | the commands that need no config | `tests/test_wiki_records.py` | none identified | C2 | 1/1 |
| 7 | the same | `tests/test_wiki_code_only.py` | none identified | C2 | 1/1 |
| 8 | the standard | `docs/wiki-standard/curated.md` | none identified | G1 | 1/1 |
| 9 | the option table | `README.md` | none identified | G1 | 1/1 |
| 10 | release line | `CHANGELOG.md` | none identified | G1 | 1/1 |
| 11 | spend | `docs/TOKEN_LEDGER.md` | none identified | G1 | 1/1 |
| 12 | a lesson, if there is one | `docs/LESSONS.md` | none identified | G1 | 1/1 |
| 13 | the count | `AGENTS.md` | none identified | C2 | 1/1 |
| 15 | the list of commands | `tests/test_wiki_kit.py` | none identified | C2 | 1/1 |
| 16 | the command table | `docs/wiki-standard/README.md` | none identified | G1 | 1/1 |
| 14 | ticket and this doc | `docs/tasks/551_wiki-feedback.md` | none identified | G1 | 1/1 |

`HANDLES: 3 recalled | 2 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

- `a-claim-lives-in-every-copy` — traced: `grep -rln "rules-changed" docs README.md contrib` names rows 8–10.
- `a-new-parameter-meets-the-surface-guards` — traced: the command lists in rows 6 and 7.
- `a-closed-vocabulary-is-checked-by-membership` — does not apply: every reason in the record is the tool's own; it is cut at the first colon,
  behind which an error's text with a path may stand.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1–AC5 | integration | the command on a made-up repo in git | authored | ✅ |
| AC6 | integration | the printed section through the hook's own entry | authored | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test**

`pytest -q tests/test_wiki_feedback.py`

**Regression guards:** rows 6 and 7, `tests/test_wiki_ask.py`, `tests/test_ask_hooks.py`.

**Rollback:** revert the merge commit; nothing is stored. One repo.

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

- Branch `feat/551-wiki-feedback`. `implementer — not dispatched`: the main loop implemented, as in 550, whose hook it extends.
- **Verification sweep.** *File axis:* rows 1–16; rows 15 and 16 were added here, before the review, because a guard counts the
  commands and a table lists them. *Behaviour axis:* approach 1–4 as written.
- The command reads 550's record and hook, so 550's fixes were merged in as they came; the change is measured against its head.

**Fails without the change** — 550's code with this branch's test file:

Ran at 0b274481ced58259bd31fc1272a1c1611b462648 (pre-change)

```
$ pytest -q tests/test_wiki_feedback.py
24 failed in 23.21s
```

**After**, at the end of both reviews:

Ran at a491ea2a65741db54a66ac0d289eefd9a8deace1

```
$ pytest -q -n 9 --dist loadfile $(ls tests/*.py | grep -i "ask\|feedback\|wiki_kit\|wiki_records\|wiki_code_only\|client_ident\|wall_clock\|sql_conf\|language_agn\|doc_size")   # Linux
954 passed, 2 skipped in 63.09s (0:01:03)
```

## Phase 4 — review

- **reviewer** (`REVIEWER: ON`, `reviewer`) at `62c5973f`: "LGTM once findings 1-2 land", and three minor ones. All five are fixed:
  the note of a hook that found no record is not "could not ask"; the hook says to change the branch first; an id that seems gone
  stays unnamed while a line cannot be read; two sentences of `curated.md`.
- **challenger** (`CHALLENGER: ON`, ticket-blind) at `62c5973f`: 12 met of 13. The one not met is the first finding above, fixed and
  tested. The line below counts the result; the main loop judged it, not a second challenger.

`CHALLENGER VERDICT: 13 requirement(s) rebuilt | 13 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

- The fixes stayed inside the named findings and the approved files, so they were checked in the main loop.
- **Scope:** diff ⊆ rows 1–16.
- **Measured proof:** the script has no reader for pytest, `could-not-run`; the by-hand proof is in Phase 3.
- **Ph3/4 proven by:** AC1–AC6 by the cases of `tests/test_wiki_feedback.py`. `6/6`.
- **Verdict:** clean. Reviewed at a491ea2a65741db54a66ac0d289eefd9a8deace1 · reviewed files: the 16 of the change list · working doc `docs/tasks/551_wiki-feedback.md`.

## Phase 5 — finalise

`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

### Cost ledger

| Phase | Dispatch | Tokens |
|---|---|---|
| refine | exposure-checker (`challenger`) | 85,631 |
| review | `reviewer` | 136,854 |
| review | `challenger` | 127,317 |
| all | main loop | unmeasured (the host does not surface it) |

`LEDGER TOTAL: 349,802 · top cost driver: review/reviewer`

### Not verified, or done differently

- Without `folders` in the settings, a change of documents only is not seen as one: everything but `wiki/` is then application code.
- Code committed on the main branch itself, with no remote, reads as "no application code".
