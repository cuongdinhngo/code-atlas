---
id: 553
slug: rules-changed-by-name
title: rules-changed also looks for the names lines cite
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [552]
---

# 553 — `rules-changed` also looks for the names lines cite

**Problem.** `rules-changed` names a curated line when the code it stands on changed. A change can make a line wrong without
touching that code: a new file overrides the method, or a query elsewhere reads the table. Such a line is not named.

**Wanted.** `rules-changed` also looks in the changed lines for the names that lines cite: methods, fields, tables and SQL objects.

- Everyday names, such as `save` or `update`, are left out.
- It works before and after the commit.
- It lists the new files of the change.
- It prints what it searched for.

## Acceptance criteria
- AC1 — A line whose code did not change is named when a line added or removed in another file holds a name it cites, with that
  name and the file; the same before and after the commit.
- AC2 — An everyday name leads to no line, and the output says that it was left out.
- AC3 — A line named because its code changed is not named a second time.
- AC4 — The new files are listed; a file under a new name with the same text is not new.
- AC5 — The output says how many names it looked for, in how many files, and what it found; every name can be printed.
- AC6 — A hidden line adds to the count only: neither its id nor its names are printed.
- AC7 — It still always exits 0, and `--quiet` still prints nothing when there is no line to read.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2027-01-01
- **Current phase:** finalise
- **Next action:** the merge, by the maintainer
- **Blocked on:** none
- **Revert:** revert the merge commit; nothing is stored.
- **KEY:** 553 · **work_doc_mode:** embed · Run mode: `/mango:autorun 553 --base feat/552-impact-caller-root` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/553-rules-changed-by-name`, on `feat/552-impact-caller-root`.
- Budget: call-ceiling unknown (the ledger holds no call counts); token budget unknown.

## Phase 0 — refine

`PREMISE: 1 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 1 claim(s) surfaced | 0 by symbol | 1 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 2 unresolved surfaced | 0 want-decision asked | 2 how-decision resolved+cited | 0 ASSUMED | skip: no`

- What an everyday name is → a name of one word; the ticket's own two examples are such names. A table or SQL object of one word
  counts with its schema before it. The output lists what was left out, so a wrong guess can be seen.
- Which files are searched → those that `ask` counts as application code (549), so that one setting rules both.

Recalled: `a-claim-lives-in-every-copy`.

The exposure-checker of this phase was not run: the code came first. The ticket-blind challenger of phase 4 is asked its question too.

## Phase 1 — analysis

`SECTIONS: 3 found (Problem · Wanted · Acceptance criteria) | 3 decomposed | ROWS: C=1 R=4 G=1 AC=7`

`CLARIFICATION: 2 raised | 2 self-resolved (cited) | 0 for human decision`

`STRUCTURE: native`

| ID | Verbatim | Interpretation | Status |
|---|---|---|---|
| G1 | "Such a line is not named" | name it, with the reason | in scope |
| R1 | "Everyday names … are left out" | as in Phase 0 | in scope |
| R2 | "before and after the commit" | the comparison is with the start of the branch | in scope |
| R3 | "lists the new files" | as written | in scope |
| R4 | "prints what it searched for" | the count and the finds always, every name with an option | in scope |
| AC1–AC7 | as in the ticket | as written | in scope |
| C1 | each criterion is a test that fails first, made-up data only | the proving tests | in scope |

| AC | Falsifiable form | Verdict |
|---|---|---|
| AC1–AC7 | each names a change and what the command prints | falsifiable |

code graph: not available — the index is contract v21, the server v22. Callers were found with grep.

`BASELINE: green — 8,240 passed / 10 skipped, 0 failed (gate of 550)`

`TRACK: backend — 0/10 touched files under UI paths`

`RULE SECTIONS: 5 applicable — 5 by change-type | 0 by recalled handle — §R1.1 (core code) ✅ the core is not touched, §R2.4 (test data) ✅ made-up names, §R5.3 (bad input) ✅ a binary file is not read, §R7.2 (docs) ✅ ledger and CHANGELOG, §R7.5 (comments) ✅ at most 3 lines`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. A new module takes the names out of every line: the last part of a member anchor, a SQL object, a table, a text anchor that is one identifier.
2. Per changed file it takes the lines only the old or only the new text has, white space aside. A renamed file is compared with the one it was:
   the same text, or nine lines in ten, or half of them under the same file name.
3. A name is found as a whole word: members with their case, SQL objects and tables without.
4. `rules-changed` prints the lines found by name below those found by code, with no advice to stamp, then the new files and what was looked for.
5. Hidden lines add to "not shown" only.

### Rejected alternatives

- (a) Search the whole changed file: a big file holds many names the change does not touch.
- (b) Ask the index for overrides and references: the index is of another commit, and new files are not in it.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| the texts at the start of the branch are all at hand | verified | `gitutil.texts_at`, already read by the command |

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | the search | `wiki_kit/changed_names.py` | new module, one caller: row 2 | AC1, AC2, AC4, AC5 | 1/1 |
| 2 | the output | `wiki_kit/rules_changed.py` | the command and the push hook | AC1, AC3, AC6, AC7 | 1/1 |
| 3 | the option | `wiki_kit/cli.py` | none identified | AC5 | 1/1 |
| 4 | proving tests | `tests/test_wiki_changed_names.py` | none identified | C1 | 1/1 |
| 5 | the command's page | `docs/wiki-standard/curated.md` | none identified | R4 | 1/1 |
| 6 | release line | `CHANGELOG.md` | none identified | G1 | 1/1 |
| 7 | spend | `docs/TOKEN_LEDGER.md` | none identified | G1 | 1/1 |
| 8 | a recalled lesson seen again | `docs/LESSONS.md` | none identified | G1 | 1/1 |
| 9 | the count | `AGENTS.md` | none identified | C1 | 1/1 |
| 10 | ticket and this doc | `docs/tasks/553_rules-changed-by-name.md` | none identified | G1 | 1/1 |

`HANDLES: 1 recalled | 1 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-claim-lives-in-every-copy` — traced: `grep -rn "rules-changed" docs README.md contrib CHANGELOG.md`; the short mentions stay true.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1–AC7 | integration | the command on a made-up repo with a branch | authored | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test**

`pytest -q tests/test_wiki_changed_names.py`

**Regression guards:** `tests/test_wiki_rules_changed.py` and the kit's other tests.

**Rollback:** revert the merge commit. One repo.

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

- Branch `feat/553-rules-changed-by-name`. `implementer — not dispatched`; the main loop implemented.
- **Order, stated:** tests and code were written in one sitting, before phases 1–2 were recorded here.
- **Verification sweep.** *File axis:* rows 1–10; row 8 was not needed. *Behaviour axis:* approach 1–5 as written.

**Fails without the change** — the base's code with this branch's tests. The 7 that pass assert that no line is named:

Ran at dd1a01a8ad7f947087c04aaac9de5f66d8b46b35 (pre-change)

```
$ pytest -q -n 9 --dist loadfile tests/test_wiki_changed_names.py
17 failed, 7 passed in 9.02s
```

**After**, with every test file of the kit, the curated lines, the hooks and the repo's guards:

Ran at cc350b839006e5cf9b35a34cf7c119caff6a81e4

```
$ pytest -q -n 9 --dist loadfile $(ls tests/*.py | grep -i "wiki\|curated\|client_ident\|doc_size\|sql_conf\|language_agn\|wall_clock\|hook\|ask")
1850 passed, 2 skipped in 135.77s (0:02:15)
```

**On a real curated wiki** (231 lines, 256 names, read only), over its last 245 commits: 57 touch a file of a line, 112 touch one or
name what a line cites. Where names add lines, the median is 3; 2 commits add more than 20.

## Phase 4 — review

- **reviewer** (`REVIEWER: ON`, `reviewer`) at `53be48e2`: "LGTM once findings 1-3 land", and four minor ones. Fixed: a line that
  also stood in a removed file was dropped, so an override could be missed; split files were not listed as new and renamed binary
  ones were; hidden lines found by name were counted as changed code; one name printed twice; a file that cannot be read as text
  taken for a removed one; quoted names of the database. The seventh asked for no change.
- **challenger** (`CHALLENGER: ON`, ticket-blind) at `53be48e2`: 7 met of 9. The two not met are the first two faults above, fixed and
  tested. It also found the sentence over the list too sure and the new files limited to application code; both fixed. The line
  below counts the result; the main loop judged it, not a second challenger.

`CHALLENGER VERDICT: 9 requirement(s) rebuilt | 9 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

- The fixes stayed inside the named findings and the approved files, so they were checked in the main loop. One differs from the
  reviewer's snippet: half of the lines make a rename only under the same file name, as a small override shares most of its lines.
- **Scope:** diff ⊆ rows 1–10.
- **Measured proof:** the script has no reader for pytest, `could-not-run`; the by-hand proof is in Phase 3.
- **Ph3/4 proven by:** AC1–AC7 by the 29 cases of `tests/test_wiki_changed_names.py`. `7/7`.
- **Verdict:** clean. Reviewed at cc350b839006e5cf9b35a34cf7c119caff6a81e4 · reviewed files: the 10 of the change list · working doc `docs/tasks/553_rules-changed-by-name.md`.

## Phase 5 — finalise

`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

### Cost ledger

| Phase | Dispatch | Tokens |
|---|---|---|
| review | `reviewer` | 110,570 |
| review | `challenger` | 99,721 |
| all | main loop | unmeasured (the host does not surface it) |

`LEDGER TOTAL: 210,291 · top cost driver: review/reviewer`

### Not verified, or done differently

- A method is looked for with its case, also in a language that ignores it.
- A name of one word is not looked for, whatever the word; `--names` lists those left out.
- With more than 10,000 pairs of removed and new files only those with the same text are taken for renamed.
