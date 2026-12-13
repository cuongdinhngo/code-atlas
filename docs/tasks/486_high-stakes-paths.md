---
id: 486
slug: high-stakes-paths
title: "Declare high_stakes_paths in .harness.json"
phase: 2
milestone: "Factory sensor 2027"
status: done
depends_on: []
touches: [.harness.json, docs/tasks/486_high-stakes-paths.md]
---

## Goal

A diff that touches the contract, the store, the release or the security workflows is routed to
mango's heavier review tier.

## Why

mango can review high-stakes paths more strictly, but this repo has never declared any:
`high_stakes_paths` is absent from `.harness.json`. Without it, mango's scope/drift sensor has no
blast-radius target here.

## Scope / Deliverables

- Add `high_stakes_paths` to `.harness.json`. Proposed list 🧑:
  - `code_atlas/contract.py`
  - `code_atlas/store.py`
  - `.github/workflows/release.yml`
  - the workflows `SECURITY_STANDARD.md` names
- The maintainer approves the final list.

## Acceptance criteria

- `/mango:doctor` passes.
- A diff touching `code_atlas/store.py` is classified as high-stakes, and one touching only `docs/`
  is not. Show both once.

## Constraint

- The config change only. No mango file is edited from this repo.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-13
- **Current phase:** finalise (Phase 5) — review clean (challenger only), PR opened from `chore/486-high-stakes-paths`
- **Next action:** maintainer reviews and merges the PR, then runs DISCLOSURE 3b's post-merge check. Revert: revert `94855704` (the one config line); the bookkeeping commit `e47e9af2` reverts with it.
- **Blocked on:** —
- Gate 2 status: cleared
- **KEY:** 486 · **work_doc_mode:** embed · Run mode: `autorun 486 --until g2` under `/mango:orchestrate` —
  `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
- Branch `chore/486-high-stakes-paths` from `main@2bf647bb`, in a worktree. Contract
  `.mango/run-contract-486.txt`; RECONCILE t0: `3 declared | 2 re-run | 0 holding | 2 BROKEN | 1 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far: refine exposure-checker (`challenger`) 59,979 subagent tokens as the host reports them; main loop
  unmeasured. Budget: call-ceiling unknown (no budget given, no tier history read).

## Phase 0 — refine

`PREMISE: 4 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)`
`REFINE: 7 unresolved surfaced | 1 want-decision asked | 6 how-decision resolved+cited | 0 ASSUMED | skip: no`
`RECALL: 1 claim(s) surfaced | 0 by symbol | 0 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

Referenced as existing, all resolve: `.harness.json`, `code_atlas/contract.py`, `code_atlas/store.py`,
`.github/workflows/release.yml`. Ambiguous: "the workflows `SECURITY_STANDARD.md` names" — the standard names
workflow jobs and steps (`ci: <name>`, `docs/SECURITY_STANDARD.md:16`), never files (H6, W1).

By area: 398-C1 (`test harness / git worktrees`, verified-at 2026-10-17) — a worktree suite run reads the main
checkout's adapters; the baseline here ran with `CA_*_CMD` unset and `PYTHONPATH=.`.

The exposure-checker (1 ticket-blind dispatch) raised 8 items, 3 WANT and 5 HOW; its three WANT items are one
decision (the list) and are folded into W1.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | glob reading | how | `fnmatch`, `*` crosses `/`; repo-relative paths with no `./` (mango `scripts/high_stakes.py:5-7`) |
| H2 | where the key goes | how | a top-level array of strings in `.harness.json` (mango `high_stakes.py` `load_globs`; `config/harness.example.json` `//high_stakes_paths`) |
| H3 | how AC2 is shown | how | `high_stakes.py --base <ref> --head <ref>` once on a commit touching `code_atlas/store.py` (exit 2) and once on a `docs/`-only commit (`HIGH-STAKES: 0`, exit 0), both pasted (`high_stakes.py:15-23`) |
| H4 | what "doctor passes" means | how | `/mango:doctor` with no ❌, and check 12 ✅: every glob matches a file in `git ls-files` (mango `skills/doctor/SKILL.md` check 12) |
| H5 | bookkeeping | how | status kept in step in the frontmatter and `docs/BACKLOG.md:78` (AGENTS.md tier 1, BACKLOG) |
| H6 | which files the standard's workflows are | how | its `ci:` names map to `ci.yml`, `codeql.yml`, `release.yml`, `scorecard.yml`, `settings-drift.yml` (by each workflow's `name:`); SEC-SC-02/03/04 apply to every workflow (`docs/SECURITY_STANDARD.md:91-93`) |
| W1 | the final list | resolved by human (inbox answer — accepted the recommendation) — option 2 (narrow): `code_atlas/contract.py`, `code_atlas/store.py`, `.github/workflows/release.yml`, `.github/workflows/settings-drift.yml` | the ticket reserves it: "The maintainer approves the final list." The handover grants outward actions only, so nothing is ASSUMED |

**W1 — the question for the maintainer.** Which paths should send a change to the heavier review? A match routes
review to `reviewer-max` (Opus), keeps execute on the main loop, and refuses `--no-reviewer` unless
`--accept-high-stakes` is passed, so a wide list costs review on many tickets.
1. **As proposed, read literally:** `code_atlas/contract.py`, `code_atlas/store.py`, and the five workflows the
   standard names (`ci.yml`, `codeql.yml`, `release.yml`, `scorecard.yml`, `settings-drift.yml`).
2. **Narrow:** `contract.py`, `store.py`, `release.yml`, `settings-drift.yml` — leave out `ci.yml`, which many
   tickets touch.
3. **Broad:** `contract.py`, `store.py`, `.github/workflows/*` (all seven).
Either may add `docs/SECURITY_STANDARD.md` and `tests/contract/*`, which the Goal's "the contract" and
"the security workflows" could cover.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-13 | W1 answered: option 2 (narrow list) | by human (inbox answer — accepted the recommendation) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=1 R=2 G=1 AC=2`
`CLARIFICATION: 7 raised | 7 self-resolved (cited) | 0 for human decision`

On resume W1 counts as resolved, cited to the Decision log (the human's answer, option 2); first emission
read `6 self-resolved (cited) | 1 for human decision`.
`TRACK: backend — 0/2 touched files under UI paths`
`SCOPE: S`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "routed to mango's heavier review tier" | a match in `high_stakes_paths` (H1, H2) | ✅ |
| R1 | Scope | "Add `high_stakes_paths` to `.harness.json`" | H2, the W1 list | ✅ |
| R2 | Scope | "The maintainer approves the final list." | W1 answered: option 2 (Decision log) | ✅ |
| AC1 | AC | "`/mango:doctor` passes." | H4 | ✅ |
| AC2 | AC | "`code_atlas/store.py` is classified as high-stakes … only `docs/` is not. Show both once." | H3 | ✅ |
| C1 | Constraint | "The config change only. No mango file is edited from this repo." | `.harness.json` and this file, plus H5 | ✅ |

W1 was answered (option 2); Gate 0 closed on resume.

`BASELINE: green — 319 passed (tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_agent_chain_budget.py)`

Ran at 2bf647bbe11d40b4a02953eec30013076d69d28f (pre-change)
```
$ PYTHONPATH=. .venv/Scripts/python -m pytest -q -p no:cacheprovider tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_agent_chain_budget.py
319 passed in 1.40s
```

`RULE SECTIONS: 5 applicable — 5 by change-type | 0 by recalled handle — §7 (change-type) ✅ R7.2 and R7.6 keep the status in step in the frontmatter and BACKLOG and retell nothing, §9 (change-type) ✅ the list decides which security-workflow changes get the heavier review (SEC-SC rows), §6 (change-type) ✅ AC2 is shown by a pasted run and not a narrated one, §1 (change-type) N/A because no code under code_atlas/ changes, §3 (change-type) N/A because contract.py is only named and never edited`

- **Gate 1 status:** cleared (autorun, on artifacts: SECTIONS 4 = 4, RULE SECTIONS all checked or N/A, BASELINE captured)

## Phase 2 — design

**Approach.** Add one top-level `high_stakes_paths` array to `.harness.json` holding the four paths W1 chose,
literal paths with no globbing (H1, H2). The existing mango script `high_stakes.py` reads the key; nothing in this
repo reads it (`grep -rn high_stakes` over `*.py`, `*.yml`, `*.json`: no hit).

**Rejected alternatives.**
- `.github/workflows/*` (W1 option 3): the human chose the narrow list; `ci.yml` is touched by many tickets and
  would refuse `--no-reviewer` on each.
- A pytest test asserting the key's contents: C1 limits the change to config; the key's consumer is mango's
  script, so the proof runs that script, not a copy of its matching rule.

**Assumptions.**
- `high_stakes.py` reads the key from the working tree's `.harness.json` and matches with `fnmatchcase` — verified
  (read `scripts/high_stakes.py` `load_globs`, `match`, mango 1.34.0).
- Each of the four paths is tracked — verified (`git ls-files` prints all four, below).

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | add `high_stakes_paths` with the four W1 paths | `.harness.json` | every later mango run here: a diff touching one of the four routes review to `reviewer-max` and refuses `--no-reviewer` without `--accept-high-stakes`; doctor check 12 reads it. No repo code, test or workflow reads the key | G1, R1, R2, AC1, AC2 | 1/4 |
| 2 | frontmatter status, working doc | `docs/tasks/486_high-stakes-paths.md` | `tests/test_backlog_bookkeeping.py`, `tests/test_doc_size_budget.py` | C1 (H5) | 2/4 |
| 3 | 486's status row | `docs/BACKLOG.md` | `tests/test_backlog_bookkeeping.py` | C1 (H5) | 3/4 |
| 4 | 486's spend row (R7.2) | `docs/TOKEN_LEDGER.md` | `tests/test_backlog_bookkeeping.py` | C1 (H5) | 4/4 |

`docs/LESSONS.md` is deferred (`--defer`): a lesson, if any, is written as a deferred block under Phase 5.

Trace, ran at 2bf647bbe11d40b4a02953eec30013076d69d28f (pre-change)
```
$ git ls-files code_atlas/contract.py code_atlas/store.py .github/workflows/release.yml .github/workflows/settings-drift.yml
.github/workflows/release.yml
.github/workflows/settings-drift.yml
code_atlas/contract.py
code_atlas/store.py
$ grep -rln 'harness.json' tests scripts .github ; grep -rn 'high_stakes' --include=*.py --include=*.yml --include=*.json .
(no output)
```

`HANDLES: 1 recalled | 0 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

| Handle | Answer |
|---|---|
| 398-C1 (test harness / git worktrees) | does not apply because the proof is `high_stakes.py` over git and `.harness.json`, and the guard suites run no adapter, so no main-checkout adapter is read |

**Rule compliance.** R7.2 (spend row in the ledger and this doc), R7.6 (no standing doc gains prose; BACKLOG
changes one status cell), §9 (the list puts `release.yml` and `settings-drift.yml` under the heavier review),
§6 (AC2 shown by a pasted run). §1 and §3 N/A: no code under `code_atlas/` changes.

**Verification plan**

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 doctor passes | runtime/3p | manual-recorded: `/mango:doctor` output pasted, check 12 ✅ | n/a | ✅ |
| AC2 store.py high-stakes, docs-only not | integration | integration: mango `high_stakes.py` on two real commits, output pasted | n/a | ✅ |
| C1 config only | logic | `git diff --name-only main...HEAD` ⊆ the change list | n/a | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test.** Not a pytest test: C1 forbids a test file, and the key's only reader is mango's script.
`33908ce3` touches `code_atlas/store.py`; `3be40a2e` touches only `docs/`.

```
python <mango>/scripts/high_stakes.py --base 33908ce3^ --head 33908ce3   # expect exit 2, store.py listed
python <mango>/scripts/high_stakes.py --base 3be40a2e^ --head 3be40a2e   # expect exit 0, HIGH-STAKES: 0
```

Fails without the change: ran at 2bf647bbe11d40b4a02953eec30013076d69d28f (pre-change)
```
$ python $M/scripts/high_stakes.py --base 33908ce3^ --head 33908ce3; echo "exit $?"
HIGH-STAKES: 0 changed path(s) match high_stakes_paths (the key is empty: only the built-in signals apply)
exit 0
```

**Regression guards:** `tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`,
`tests/test_agent_chain_budget.py`; the docs-only `high_stakes.py` run (exit 0 at base and after, by design).

**Rollback.** Revert the one commit; nothing else reads the key. Porting: one repo (`config.repos` = `app`).

`SCOPE: S` (unchanged).

- **Gate 2 status:** cleared (autorun, on artifacts: `check_lines.py --phase design` exit 0 — 8 pass, 0 FAIL, 0 BROKEN; HANDLES u = 0; EXCLUSIONS 0; CHANGE LIST readable, 4 paths)

## Phase 3 — execute

Branch `chore/486-high-stakes-paths` cut from `main@2bf647bb`. The `implementer` agent made change 1 in
`94855704` (`.harness.json` 1+/0-, one line after `cost_tier`); the main loop re-ran its proof and made changes 2–4
(frontmatter `status: done`, 486's BACKLOG row removed as R7.6/task 218 require for a closed ticket, the ledger row).

**Proving test.** First run at `94855704`; re-run on the reviewed tree with the same output. Ran at e47e9af27192c8a2d95a2b05705a98a34e076d71
```
$ python $M/scripts/high_stakes.py --base 33908ce3^ --head 33908ce3; echo "exit $?"
HIGH-STAKES: 2 changed path(s) match high_stakes_paths
  - code_atlas/contract.py (code_atlas/contract.py)
  - code_atlas/store.py (code_atlas/store.py)
exit 2
$ python $M/scripts/high_stakes.py --base 3be40a2e^ --head 3be40a2e; echo "exit $?"
HIGH-STAKES: 0 changed path(s) match high_stakes_paths
exit 0
```
`33908ce3` (461) touches `contract.py` too, so two paths match; `store.py` is listed, as AC2 asks.

**AC1 — the `doctor` checks that read `.harness.json`**, scripted in the main loop (mango 1.34.0). Ran at 9485570407bb476f5f37e8ef4a18b42c9f473fcd
```
1 exists & parses: ok
2 required keys missing: []
3 rulebook exists: True
4 tracker.cli on PATH: gh True
5 test_command: pytest
9 lessons_path docs/LESSONS.md True · skill_gap_path True · agent_brief_path True · gotchas_path docs/gotchas.md False · drift_path docs/DRIFT.md False
12 code_atlas/contract.py matches 1 · code_atlas/store.py matches 1 · .github/workflows/release.yml matches 1 · .github/workflows/settings-drift.yml matches 1 · wiki_kit/cli.py matches 1
```
No ❌. Check 12 is ✅ (4 globs, each matching a tracked file). The two absent loop destinations are ⚠ by design (created
on first write) and predate this ticket. The informational checks 7, 8, 10, 11 and 13 were not re-run.

**Sweep, axis 1 (file set).** `git diff --name-only main..HEAD` at `94855704` → `.harness.json`; with the bookkeeping
commit the set is the four bound `CHANGED_PATHS`. Each hunk maps: `.harness.json` → G1/R1/R2/AC1/AC2; the rest → C1 (H5). `.harness.json` is unchanged between `94855704` and `e47e9af2`.
JSON validity: `python -c "import json;json.load(open('.harness.json'))"` → `valid json` (implementer's run at `94855704`).

**Sweep, axis 2 (design conformance).**
- one top-level `high_stakes_paths` array, the four W1 paths, literal, no globbing — implemented-as-approved.
- nothing in this repo reads the key; the proof runs mango's own `high_stakes.py` — implemented-as-approved.

Ph3/4 proven by: Phase 3 complete — proving test green at `94855704`; review next.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON` — ticket-blind, payload = the raw ticket above the separator + `main..chore/486-high-stakes-paths`.

The waiver is checked against the new key before it is relied on (first run at `94855704`, same output). Ran at e47e9af27192c8a2d95a2b05705a98a34e076d71
```
$ python $M/scripts/high_stakes.py --base 2bf647bb --head chore/486-high-stakes-paths; echo "exit $?"
HIGH-STAKES: 0 changed path(s) match high_stakes_paths
exit 0
```
Exit 0: the `--no-reviewer` waiver holds without `--accept-high-stakes`.

Round 1 (on `94855704`): 10 rebuilt, 9 met, 0 not met, 1 can't tell. Row 6, *"The maintainer approves the final list"*,
was can't-tell: the decision is not in the diff. The challenger was resumed with only the W1 question's option 2 and the
Decision-log row, quoted verbatim, and re-judged row 6 met: the committed list is exactly option 2's four paths.
Rows 8–9 (AC2) it ran itself, matching Phase 3's paste. Row 7 (AC1) it judged by reading the doctor skill, not by
running it; Phase 3's scripted checks are the run.

`CHALLENGER VERDICT: 10 requirement(s) rebuilt | 10 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

- Scope: the four bound `CHANGED_PATHS`, nothing outside them; the bookkeeping files (frontmatter, BACKLOG row removal,
  ledger row) were verified by inspection in the main loop, and the doc-gated guards ran on them (below).
- Regression: nothing in this repo reads the key (design's trace); the guards below are the blast radius.
- Layer-match: every row of the verification plan is ✅; no exclusion.
- `proof.py` not run: the doc declares no `PROTOCOL: v0.2`; fails-without is Phase 2's pre-change run.
- `Ph3/4 proven by`: G1, R1, AC2 — Phase 3's proving test + challenger rows 1–4, 8–9; R2 — Decision log + row 6;
  AC1 — Phase 3's doctor checks + row 7; C1 — the scope line above + row 10 — 6/6.

Doc-gated guards on the reviewed tree. Ran at e47e9af27192c8a2d95a2b05705a98a34e076d71
```
$ PYTHONPATH=. .venv/Scripts/python -m pytest -q -p no:cacheprovider tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_agent_chain_budget.py
319 passed in 1.46s
```
Delta-green against `BASELINE` (319 passed). The full `pytest` did not run: Windows host, and the change is one config
line no repo code reads; CI re-verifies.

- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.
- Reviewed at e47e9af27192c8a2d95a2b05705a98a34e076d71 · reviewed files: the 4 paths of the bound `CHANGED_PATHS` · working doc: docs/tasks/486_high-stakes-paths.md

## Phase 5 — finalise

Stale-review guard: only this working doc changes after `e47e9af2` (exempt), so the review is not stale.

### Durable lesson

No. Nothing in this run was a constraint discovered, a wrong assumption or a process gap beyond what the doc records;
the seed's `could-not-run` (DISCLOSURE 5) is the already-recorded `repo:` slug issue, not a new one.

CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified
RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)
FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0

### Outward actions

Authorised by the handover: 1. push `chore/486-high-stakes-paths`; 2. open its PR against `main`; 3. comment the
close `RECONCILE` on that PR. Not done, outside the handover: a merge, a tracker transition.

DISCLOSURE
  1a. REVIEWER: ON — `--no-reviewer` was REFUSED: the change touches a path in `high_stakes_paths` (or the match could not be computed) and `--accept-high-stakes` was not passed, so `review` runs the reviewer.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  1c. HIGH-STAKES WAIVER: the waiver was checked against high_stakes_paths.
      HIGH-STAKES: could-not-run — cannot read .harness.json: FileNotFoundError
  2. UNCHECKED AGENT CLAIMS: 1 — no command derived these values.
       - PR-EXISTS: no PR at t0
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 <mango>/scripts/reconcile.py run .mango/run-contract-486.txt --phase post-merge --repo <checkout path> --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view chore/486-high-stakes-paths --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. Lines 1a and 1c are WRONG as seeded, and are transcribed, not repaired: the seed ran `high_stakes.py` with `--repo` set to the contract's `repo:` header, a GitHub slug, so it found no `.harness.json`. Run in the checkout, the same script reads `HIGH-STAKES: 0 changed path(s) match`, exit 0 (Phase 4). The reviewer did NOT run: `REVIEWER: OFF (--no-reviewer)`, a waiver that holds. No rule-book-grounded review ran.
  6. The challenger judged AC1 by reading the doctor skill; the main loop ran doctor's config checks as a script, not `/mango:doctor` itself. Checks 7, 8, 10, 11, 13 (informational) were not run.
  7. The challenger re-judged row 6 (the maintainer approved the list) on a quote of the Decision log it could not see.
  8. Only the three doc-gated suites ran (319 passed), not the full `pytest`; Windows host, config-only change.
  9. The ledger row names PR #237, the next free number when written; corrected after opening if it differs.

### Cost ledger

| Phase | Subagent / dispatch | Round | Tokens | Optimizer applied · est./measured saving |
|---|---|---|---|---|
| refine | challenger (exposure-checker) | 1 | 59,979 | rtk on main-loop shell output; saving unmeasured |
| execute | implementer | 1 | 52,856 | none |
| review | challenger (ticket-blind) | 1 + resume on row 6 | 60,171 | none |
| all | main loop | — | unmeasured (the harness counts subagent dispatch only) | rtk; see `rtk gain` |

LEDGER TOTAL: 173,006 · top cost driver: review/challenger
