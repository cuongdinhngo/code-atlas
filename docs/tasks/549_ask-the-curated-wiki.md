---
id: 549
slug: ask-the-curated-wiki
title: Ask the curated wiki before a change, and record what was shown
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [546, 548]
---

## Goal

In a repository with a curated wiki (`wiki/domains.json`) a person or agent asks the wiki once for a piece of work, after the
cause is found and before the fix is written. The machine records what was asked and what was shown. This ticket is the command,
the record and one switch; the hooks and the report are later tickets.

## Scope / Deliverables

**Two rules above all others.** Any doubt or error lets the work go on. Without `wiki/domains.json` nothing changes: no record.

**1. `code-atlas-wiki ask --question N [--before TEXT] [--not-clean TEXT] [--repo CHECKOUT] <file | path::method | table | SQL object> ...`**

- At least one target that is a file, method, table or SQL object. A plain word may be added but is not enough alone. A target that
  does not exist yet (a new file) is accepted and recorded as new.
- `--question` is 0 to 5. For 1 to 5 `--before` is required: what the author would do without the wiki. It names at least one place
  in the code, as `path::method`, `path:line`, a table or an SQL object, and the command checks that the place exists.
- Nothing about the wiki is shown before the input is complete, not even how many lines there are. A wrong call gets only the usage.
- At most ten lines in full; the others as id and topic, marked "id only". For each line whether its code changed since it was
  checked, or "not compared" with the reason.
- "No line found" is a valid answer and counts as asked. A second `ask` adds to the record and never changes the first.
- One sentence reminds the author to put nothing private into `--before`.
- `--repo` names the checkout; without it, the current folder. It works without an index.
- The session id follows one rule, also for the later hooks, which see only the host's own id while a command sees `CA_SESSION` first.

**2. The record.** A local store beside the index, in the main checkout, also for work in a linked worktree. Never committed, never
sent. One entry per `ask`: id · time · hashed session · branch or "detached" · checkout · ticket key found in the branch name by a
pattern the repository may set · role, if given · targets · question · `before` and its time · ids shown in full · ids shown as
"id only", and when one was opened later · for each id the first time it was shown in this work · ids with changed code, or "not
compared" · application files already changed, compared with the point where the branch left the main branch, not with HEAD ·
`--not-clean` text · state of the switch · hash of the wiki files · tool version · characters shown · error.

- It never says "used" or "helped".
- Two processes may write at the same time without losing or damaging an entry.
- `ask --export` prints the entries as JSON lines.

**3. The switch.** A setting per machine, default as today. Switched on, `read_symbol`, `find_references`, `impact`,
`before-change` and `brief` show nothing about the curated wiki: no lines, ids, number or note. `ask`, `rules` and `rules-check`
still do.

## Acceptance criteria

- AC1. Without `wiki/domains.json`, `ask` writes no record.
- AC2. With the switch at its default, the answers of the five tools are byte for byte what they were.
- AC3. Extra keys in `wiki/domains.json` change nothing in `rules-check`.
- AC4. Question 2 without `--before`, or with a place that does not exist: usage only, nothing about the wiki, no entry.
- AC5. Only a plain word: no entry.
- AC6. No line found: an entry is written.
- AC7. Twelve lines found: ten in full, two as "id only".
- AC8. A later `ask` leaves the first entry unchanged; a line keeps its first showing time.
- AC9. An `ask` after a committed edit lists that file as already changed.
- AC10. Two processes ask at the same time: two whole entries.
- AC11. An `ask` in a linked worktree is in the record of the main checkout.
- AC12. The switch is on: none of the five tools shows a number, id or line, on any path, errors included.
- AC13. `CA_SESSION` is set: the record also holds the host's own id, so a hook can find the session.
- AC14. `--before` with a table or an SQL object as its place is accepted.

## Constraint

- No language branch in the core (R1.1); `store.py` alone touches SQLite (R1.4); no network, no model.
- Each criterion is a test that fails first. Made-up data only.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2027-01-01
- **Current phase:** finalise
- **Next action:** the maintainer reviews the PR
- **Blocked on:** none
- **Revert:** revert the merge commit; a left-over `.code-atlas/asks.db` is read by nothing then.
- **KEY:** 549 · **work_doc_mode:** embed · Run mode: `/mango:autorun 549 --base fix/548-no-index-no-question` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/549-ask-the-curated-wiki` cut from `fix/548-no-index-no-question@c5452be2` (PR #318, open).
- RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- **Order, stated:** the code and its tests were written before phases 1–2 were recorded here.
- Budget: call-ceiling unknown (the ledger holds no call counts); token budget unknown.

## Phase 0 — refine

`PREMISE: 9 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 14 unresolved surfaced | 0 want-decision asked | 14 how-decision resolved+cited | 0 ASSUMED | skip: no`

The exposure-checker raised twelve items and two contradictions. The ticket's two first rules (a doubt lets the work go on; no wiki,
no change) decide most of them; `docs/wiki-standard/curated.md`, "Asking before a change", states each result. Recalled:
`measure-the-state-the-user-is-in` · `a-claim-lives-in-every-copy`.

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=2 R=5 G=1 AC=14`

`CLARIFICATION: 0 raised | 0 self-resolved (cited) | 0 for human decision`

`STRUCTURE: native`

| ID | Verbatim | Interpretation | Status |
|---|---|---|---|
| G1 | "The machine records what was asked and what was shown" | the command, the record, the switch | in scope |
| R1 | "Any doubt or error lets the work go on" | an unwritable record or a failed look-up is named, exit 0 | in scope |
| R2 | "Nothing about the wiki is shown before the input is complete" | one usage text for every wrong call | in scope |
| R3 | "One entry per `ask`" | every field listed | in scope |
| R4 | "A local store beside the index, in the main checkout" | `.code-atlas/asks.db`, which ignores itself | in scope |
| R5 | "A setting per machine, default as today" | `curated_lines` in `.code-atlas/setup.json` | in scope |
| AC1–AC14 | as in the ticket | as written | in scope |
| C1 | "No language branch in the core … `store.py` alone touches SQLite" | the SQL is in `store.py` | in scope |
| C2 | "Each criterion is a test that fails first. Made-up data only" | the proving test | in scope |

| AC | Falsifiable form | Verdict |
|---|---|---|
| AC1–AC14 | each names an input and what the record or the output then holds | falsifiable |

code graph: not available — the index is contract v21, the server v22. Callers were found with grep.

`BASELINE: green — 7,884 passed, 9 skipped, no failure`

Ran at c5452be2e0a2e17a4a63db30c30e68ee7dd5dd67 (pre-change)

```
$ sh scripts/gate.sh   # Linux test image
  29 passed · 0 failed · 0 skipped · 379 s
GATE GREEN — all 29 checks passed
```

`TRACK: backend — 0/26 touched files under UI paths`

`RULE SECTIONS: 7 applicable — 7 by change-type | 0 by recalled handle — §R1.1 (core code) ✅ no language is named, §R1.4 (store) ✅ the SQL is in store.py, §R4.1 (no network) ✅ none, §R4.2 (determinism) ✅ graph rows untouched, §R7.2 (docs) ✅ ledger and CHANGELOG, §R7.5 (comments) ✅ at most 3 lines, §R9.3 (containment) ✅ every write goes through the containment module`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `wiki_kit/ask.py` checks the call first. Every wrong call gets the same usage text and leaves no row.
2. The lines come from the look-up behind `rules --on`, decisions first, ten whole.
3. `code_atlas/asks.py` holds what the later hooks need too: settings, sessions, which `ask` belongs to which work, the switch. It
   starts no git process for the checkout: `code_atlas/gitfiles.py` reads git's own files.
4. The record is only added to. Reading `rules` later adds a row that says an id was opened; the first row stays.
5. Each row holds every session id it can see, hashed: the host's first. Two rows are of one session if they share one.
6. The switch is read from the main checkout, and the five tools and commands stop before they look at the wiki.

### Rejected alternatives

- (a) Keep the record in `graph.db`: a full rebuild replaces that file.
- (b) A JSON lines file: two writers on Windows can mix their lines.
- (c) Say why a call is wrong: each reason would tell something of the wiki or the index.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| a command and a hook see the host's session id | verified | measured with a probe hook in the host |
| two first writers on Windows | verified | 25 rounds of 8 processes, no row lost |

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | the command | `wiki_kit/ask.py` | none identified | R1 R2 R3 | 1/1 |
| 2 | record, settings, switch | `code_atlas/asks.py` | rows 1, 5 | R3 R4 R5 | 1/1 |
| 3 | the checkout without git | `code_atlas/gitfiles.py` | row 2 | R4 | 1/1 |
| 4 | the SQL | `code_atlas/store.py` | row 2 | C1 | 1/1 |
| 5 | the tools follow the switch | `code_atlas/curated_beside.py` | three tools | R5 | 1/1 |
| 6 | set the switch | `code_atlas/setup_hooks.py` | `code-atlas-setup` | R5 | 1/1 |
| 7 | every session id | `code_atlas/adoption.py` | the meter | R3 | 1/1 |
| 8 | wiring | `wiki_kit/cli.py` | the kit's commands | G1 | 1/1 |
| 9 | the block for one line, shareable | `wiki_kit/rules.py` | `rules` | R2 | 1/1 |
| 10 | look-up, shareable; the switch | `wiki_kit/rules_on.py` | `before-change`, `brief --on` | R5 | 1/1 |
| 11 | which names SQL files create | `wiki_kit/written.py` | none identified | R2 | 1/1 |
| 12 | proving tests | `tests/test_wiki_ask.py` | none identified | C2 | 1/1 |
| 13 | the switch, five places | `tests/test_wiki_rules_on.py` | none identified | C2 | 1/1 |
| 14 | lists of commands | `tests/test_wiki_kit.py` | none identified | C2 | 1/1 |
| 15 | the same | `tests/test_wiki_code_only.py` | none identified | C2 | 1/1 |
| 16 | the same | `tests/test_wiki_records.py` | none identified | C2 | 1/1 |
| 17 | the standard | `docs/wiki-standard/curated.md` | none identified | G1 | 1/1 |
| 18 | its index | `docs/wiki-standard/README.md` | none identified | G1 | 1/1 |
| 19 | the command list | `README.md` | none identified | G1 | 1/1 |
| 20 | the plugin's skill | `contrib/claude-code/plugin/skills/wiki/SKILL.md` | none identified | G1 | 1/1 |
| 21 | release line | `CHANGELOG.md` | none identified | G1 | 1/1 |
| 22 | bookkeeping | `docs/BACKLOG.md` | none identified | G1 | 1/1 |
| 23 | spend | `docs/TOKEN_LEDGER.md` | none identified | G1 | 1/1 |
| 24 | the count | `AGENTS.md` | none identified | C2 | 1/1 |
| 25 | the lesson | `docs/LESSONS.md` | none identified | G1 | 1/1 |
| 26 | ticket and this doc | `docs/tasks/549_ask-the-curated-wiki.md` | none identified | G1 | 1/1 |
| 27 | the count of core modules, +2 | `tests/test_core_is_language_agnostic.py` | none identified | C2 | 1/1 |
| 28 | the same count | `tests/test_sql_confinement.py` | none identified | C2 | 1/1 |

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `measure-the-state-the-user-is-in` — traced: the race was run on native Windows, each round without a `.code-atlas` folder.
- `a-claim-lives-in-every-copy` — traced: `grep -rn "curated-lines"` finds the help text, `curated.md` and the CHANGELOG; they agree.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1, AC3–AC9, AC14 | integration | the command on a made-up repo in git | authored | ✅ |
| AC2, AC12 | integration | the three tools and two commands, each setting | authored | ✅ |
| AC10 | integration | processes, and 12 rounds of 8 threads with no folder | authored | ✅ |
| AC11 | integration | a real linked worktree | authored | ✅ |
| AC13 | integration | both ids set | authored | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test**

`pytest -q tests/test_wiki_ask.py tests/test_wiki_rules_on.py -k "ask or switched"`

**Regression guards:** the other wiki tests, `tests/test_setup_hooks*.py`, `tests/test_adoption*.py`.

**Rollback:** revert the merge commit; no contract or graph schema change. One repo.

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

- Branch `feat/549-ask-the-curated-wiki`, cut from `c5452be2`. Implementer: main loop (not dispatched).
- **Verification sweep.** *File axis:* `git diff --name-only c5452be2..HEAD` ⊆ rows 1–28 ✅. *Behaviour axis:* approach 1–6 as
  written.

**Fails without the change** — the base's code with this branch's tests:

Ran at c5452be2e0a2e17a4a63db30c30e68ee7dd5dd67 (pre-change)

```
$ pytest -q tests/test_wiki_ask.py tests/test_wiki_rules_on.py -k "ask or switched" --continue-on-collection-errors
FAILED tests/test_wiki_rules_on.py::test_switched_on_the_five_tools_show_nothing_of_the_wiki[False]
ERROR tests/test_wiki_ask.py
1 failed, 3 passed, 87 deselected, 1 error in 2.51s
```

The error is the missing module `code_atlas.asks`, so on the base every test of that file fails for one reason. The 22 cases added or
changed after the first review were also run on the code before its fixes: `22 failed, 72 passed`; those after the second: `14 failed,
101 passed`.

**After:**

Ran at bbaadab3ecda2eab15740e62d7d63de203a13698

```
$ pytest -q tests/test_wiki_ask.py tests/test_doc_size_budget.py tests/test_wiki_rules_on.py tests/test_wiki_rules.py \
    tests/test_no_client_identifiers.py tests/test_sql_confinement.py tests/test_core_is_language_agnostic.py -n 9 --dist loadfile
661 passed in 27.88s
```

- **Design-invalidation / re-gate:** the gate on `6e153bfb` was red, 3 of 8,003: two tests pin the number of core modules (127, now 129)
  and the made-up ticket key in row 12 had a foreign prefix. Rows 27 and 28 were added, so both reviews ran again.

## Phase 4 — review

- **reviewer** (`REVIEWER: ON`, `reviewer`): one round at `2b527377`, "LGTM once findings 1–6 land"; five minor ones besides. All are
  done: places given from a folder below the top, a path with a leading dot, a file name that is not UTF-8, lines credited to another
  session, `--no-hooks` dropping the switch, a new file in the top folder.
- **challenger** (`CHALLENGER: ON`, ticket-blind): one round at the same commit, 20 met of 28, 6 not met, 2 it could not tell. The worst:
  on Windows about one in ten first `ask`s was lost when several ran at once. All six are fixed, the two are shown by tests, and the
  line below counts the result.

`CHALLENGER VERDICT: 28 requirement(s) rebuilt | 28 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

- **Round 2** at `4cf1c2de`, both seats, because rows 27 and 28 were new. `reviewer`: "LGTM once finding 1 lands", and one minor one: a
  path given from a folder below the top, and one place written in two spellings. `challenger`: 25 met of 28, 2 not met, 1 it could not
  tell (that tests failed first; Phase 3 shows it). Not met: a word in the file counted as its method, and a new file without a folder
  or ending was a plain word. All are done: a method must be defined, a path is read from the current folder first, `./NAME` is a new
  file there, and what cannot be told to be new is recorded as not known. The fixes stayed inside the named findings and the files of
  the change list, so they were checked in the main loop.
- **Kept as it is:** with the switch on and no `wiki.config.json`, `before-change` names the missing config, as it does for code without
  a line (542). Saying more would tell that a line exists.
- **Scope:** diff ⊆ rows 1–28.
- **Measured proof:** `PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not
  green@head | 0 flaky | 1 could-not-run` — the script has no reader for pytest; the by-hand proof is in Phase 3.
- **Gate:** the run on the pushed head is in the PR.
- **Ph3/4 proven by:** AC1 `…gets_one_sentence_and_no_record` · AC2 `test_by_default_every_answer…` · AC3 `test_settings_for_ask…` · AC4,
  AC5 `test_an_incomplete_call…` · AC6 `test_no_line_found…` · AC7 `test_ten_lines_are_whole…` · AC8 `test_a_second_ask…` · AC9
  `test_changed_files…` · AC10 `test_first_asks_at_the_same_moment…` · AC11 `test_a_linked_worktree…` · AC12 `test_switched_on…` · AC13
  `test_the_hosts_session…` · AC14 `test_before_names_a_place…` · G1, R1–R5, C1, C2 — the same file, and R1.1/R1.4 by their own
  guards. `22/22`.
- **Verdict:** LGTM. Reviewed at bbaadab3ecda2eab15740e62d7d63de203a13698 · reviewed files: the 28 of the change list · working doc
  `docs/tasks/549_ask-the-curated-wiki.md`.

## Phase 5 — finalise

`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

Lesson: 549-C1.

### Cost ledger

| Phase | Dispatch | Tokens |
|---|---|---|
| refine | exposure-checker (`challenger`) | 92,359 |
| review | `reviewer` round 1 | 143,791 |
| review | `challenger` round 1 | 130,466 |
| review | `reviewer` round 2 | 144,277 |
| review | `challenger` round 2 | 112,940 |
| all | main loop | unmeasured (the host does not surface it) |

`LEDGER TOTAL: 623,833 · top cost driver: review/reviewer round 2`

### Not verified, or done differently

- The code and its tests were written before phases 1–2 were recorded here.
- The fixes of round 2 came after both reviews; tests checked them, not a third round.
- Without an index, a method declared in a form no pattern knows is refused in `--before`; `path:line` is always accepted.
- The switch is kept per repository on each machine, not once for the machine.
- Not tried: a wiki that stands below the top of the checkout; `ask` says that it finds none.
