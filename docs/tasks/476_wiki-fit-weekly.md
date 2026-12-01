---
id: 476
slug: wiki-fit-weekly
title: "Wiki fit and weekly"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [470]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K9** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K9 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

`fit` and `weekly` commands.

## Acceptance criteria

`fit` prints ticket count, % linked to a commit, tier mix and a token quote with +20 %.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-11-30
- **Current phase:** finalise (Phase 5) — PR [#210](https://github.com/cuongdinhngo/code-atlas/pull/210) open against `main`; merge after #209
- **Next action:** human merge (after #209, with main merged in); then the post-merge RECONCILE
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 476 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 476 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/476-wiki-fit-weekly`, rebuilt onto `main@be0e980b` (first cut from `feat/470-wiki-anchor-trust@2f55ee3f`), in a worktree. Contract `.mango/run-contract-476.txt`;
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far (for the Phase 5 ledger): refine exposure-checker (`challenger`) 59,052 subagent tokens as the host
  reports them; main loop unmeasured. Budget: call-ceiling unknown (no ledger history for this tier).

## Phase 0 — refine

`PREMISE: 8 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 19 unresolved surfaced | 1 want-decision asked | 18 how-decision resolved+cited | 1 ASSUMED | skip: no`

The one want-decision (A1) was answered in advance by the handover grant, which hands decisions back; so it is
`ASSUMED (awaiting ratification)`, never settled prose. (First emitted as `0 want-decision asked`; the checker refused
`U != a + b`, and the count was wrong, not the grammar.)

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K9, D1–D7, the K12 stop rule),
`docs/wiki-standard/README.md` ("quote + report" row), `docs/wiki-standard/tiers.md`, `docs/wiki-standard/exclusion.md`,
`budget.tokens_per_ticket` / `budget.margin` / `pages.min_tier` (`wiki_kit/wiki.config.schema.json`), the anchor
shards and checker (470, `wiki_kit/anchor.py`), the CLI stubs `fit` / `weekly` (`wiki_kit/cli.py`), `code_atlas/gitutil.py`.
To be created: `wiki_kit/report.py`, the proving test.

`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle: `a-named-value-in-the-ticket-is-the-bar` (457-C2) — the AC names "% linked to a commit" and "+20 %": fit
prints both literally (H3, H6); `a-closed-vocabulary-is-checked-by-membership` (421-C1) — tiers come from `anchor.TIERS`,
and every row read is checked by `anchor_problems` (H2).

The exposure-checker (1 ticket-blind dispatch) raised seven items; each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | which tickets `fit` counts | how | every ticket in `tickets/`; `tracker.since` already bounds harvest, so fit applies no second window (README Config; schema `tracker.since`) ⟵X7 |
| H2 | what `fit` reads | how | `tickets/` and `anchors/` shards only — no graph, no git history, no token. Every row checked (`ticket_problems`, `anchor_problems`); a ticket without an anchor, or an anchor without a ticket, fails "rerun anchor"; no ticket fails "harvest first" (anchor.py `_read_tickets` precedent; R6.5) |
| H3 | "% linked to a commit" | how | tickets whose anchor holds ≥ 1 commit over all tickets, printed as `n of N (p %)` to one decimal: the counts sit beside every percentage so K12's exact thresholds are read from counts (AC verbatim; R5.6) ⟵X5 |
| H4 | the tier mix | how | every tier over all tickets, D included, each `count (p %)`, then the A+B share — the share K12 reads (tiers.md "How the tiers are used"; epic K12) ⟵X3 |
| H5 | which tickets the quote prices | how | tiers at or above `pages.min_tier`; D is never extracted. One predicate, `extractable(tier, min_tier)`, for every later caller (tiers.md Tier C/D; R1.8) |
| H6 | the quote's arithmetic | how | n × `budget.tokens_per_ticket`, then × (1 + `budget.margin`) rounded up, in exact fractions; the margin prints as `+20 %` at the default (schema `budget`; AC "+20 %") |
| H7 | full or remaining quote | how | full: fit runs before a token is spent and `fragments/` does not exist before 477 (README "quotes … before a token is spent"; D3) ⟵X4 |
| H8 | a fit/no-fit verdict | how | none: fit prints the numbers; the K12 rule stays in the epic (tiers.md "it is written there and not repeated here") |
| H9 | a stale anchor set | how | every anchor row must carry one `revision` (anchor writes all months in one run) or fit fails; fit prints it, and when HEAD differs prints `rerun anchor for a current mix` (tiers.md "recomputed on every anchor run"; R5.6) ⟵X6 |
| H10 | exclusion | how | not here: drop-on-read is 471's (exclusion.md "Where it is checked"; 470 H15). fit and weekly read only shards, and weekly names only ids present now, so a key 471 purged is never named ⟵X2 |
| H11 | weekly's earlier state | how | `anchors/` as committed at the newest first-parent commit on or before `--since` 00:00Z; "new" means newly anchored, not newly created (README Layout: the wiki is committed in the consumer repo) ⟵X7 |
| H12 | no earlier state | how | printed as `no earlier state (<reason>)`, never as zero gains; every ticket then counts as new (R5.6) ⟵X1 |
| H13 | `--since` | how | `YYYY-MM-DD`, default 7 days before today (UTC); a malformed or future date is a usage error, exit 2 (R5.3; argparse) ⟵X5 |
| H14 | tickets gone since | how | not reported and not counted: a purged excluded key must reach no count (exclusion.md guarantee 2) |
| H15 | output form | how | plain text, ids in natural order, same bytes for the same inputs and `--since` (R4.2) |
| H16 | failure | how | exit 6 naming the cause; both commands write nothing (README "Who writes what": `fit`, `weekly` → nothing; R6.5) |
| H17 | how git is read | how | only through `code_atlas/gitutil.py` (R1.8, SEC-IN-14): new `commit_before` (`git log -1 --first-parent --before`) and `paths_at` (`git ls-tree -r --full-name`), so an absent `anchors/` and a git failure stay apart (R5.6); `blob_at` reads each shard |
| H18 | fixtures | how | synthetic shards, and a synthetic git repo with dated commits in `tmp_path` (D7, R2.4) |
| A1 | weekly's report shape | want → ASSUMED (awaiting ratification) | handed back by the maintainer's grant ("choose the best approach, make the necessary decisions"); epic INVEST "N: weekly report shape". Adopted: tickets now and new; new by tier; tier raised and tier lowered, each by id with `old→new`; a quote for the new extractable tickets (H5, H6). Confirm on the PR |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=2 G=1 AC=4`
`CLARIFICATION: 19 raised | 19 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/9 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K9 of the domain wiki kit, as the epic's step table states it" | K9's row in 465 | ✅ |
| R1 | Scope | "`fit` … commands" | `code-atlas-wiki fit` (H1–H9) | ✅ |
| R2 | Scope | "`weekly` commands" | `code-atlas-wiki weekly [--since]` (H10–H14, A1 ASSUMED) | ✅ |
| AC1 | AC | "`fit` prints ticket count" | H1, H2 | ✅ |
| AC2 | AC | "% linked to a commit" | H3 | ✅ |
| AC3 | AC | "tier mix" | H4 | ✅ |
| AC4 | AC | "a token quote with +20 %" | H5–H7 | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new module | ✅ |
| C2 | Constraint | "no tracker write" | both commands read shards and git only | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic shards and repo only (D7) | ✅ |

**Gap.** `fit` and `weekly` exit 3 ("not built yet"); `gitutil` has no "commit on or before a date" or "paths under a
directory at a revision" reader.

`BASELINE: green — 623 passed (tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py)`

Re-captured on the rebuilt base (the plan stage's run, 622 passed at 470's tip `2f55ee3f`, no longer binds):

Ran at be0e980b13063bd13b89e51668d06074d4433c35 (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py
623 passed in 65.83s
```

`RULE SECTIONS: 6 applicable — 5 by change-type | 1 by recalled handle — §1 (change-type) ✅ R1.8 one git spawner and one extractable-tier predicate, §2 (change-type) ✅ R2.4 synthetic shards and repo only, §4 (change-type) ✅ R4.1 no model in the kit and R4.2 the same inputs give the same bytes, §5 (change-type) ✅ R5.6 no earlier state is never printed as zero gains, §6 (recalled handle) ✅ R6.5 every shard row checked before a count, each guard seen red, §9 (change-type) ✅ SEC-IN-02/14 for the two new git reads`

## Phase 2 — design

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-named-value-in-the-ticket-is-the-bar` — traced: `grep -n '"margin"' -A3 wiki_kit/wiki.config.schema.json` →
  `"default": 0.2`; fit prints the margin as `+20 %` and the linked share as `% linked to a commit`, and
  `test_fit_prints_every_number_the_ac_names` asserts each named phrase.
- `a-closed-vocabulary-is-checked-by-membership` — traced: `grep -n "TIERS" wiki_kit/anchor.py` → `TIERS` read from the
  schema's `$defs.tier`; report reads tiers only through `anchor_problems` (`tier in TIERS`) and orders the mix by
  `TIERS`, and `test_a_broken_shard_fails_closed` plants an unknown tier.

**Approach.** `report.py` reads `tickets/` and `anchors/` through a new `shards.read_months`, checks every row, pairs
each ticket with its anchor (H2) and computes the counts in exact fractions. `fit` prints count, link share, tier mix
with the A+B share, and the quote (H3–H9). `weekly` finds the earlier state with `gitutil.commit_before`, lists
`anchors/` there with `gitutil.paths_at`, reads each month through `gitutil.blob_at` and `shards.decode`, checks it, and
compares only the ids present now (H10–H14). `cli.py` runs both, `weekly --since`, exit 6 on a failure.
**Rejected:** (1) weekly from ticket `created`/`updated` times alone: it sees new tickets but never a tier that fell,
which is the "lost" half; (2) a snapshot file the kit writes each week: a second store of what git already keeps, and
`weekly` would stop writing nothing; (3) re-reading the graph in `fit`: the anchors already hold the tiers, and fit
must cost nothing before a go.

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| fit + weekly | `wiki_kit/report.py` | 477 (`/wiki-init` runs fit) | R1, R2, AC1–AC4 | 1/4 |
| month reader | `wiki_kit/shards.py` | `tests/test_wiki_kit.py` | R1, R2 | 2/4 |
| two git readers | `code_atlas/gitutil.py` | `test_git_revision_arguments.py` | R2 | 3/4 |
| CLI | `wiki_kit/cli.py` | `tests/test_wiki_kit.py` | R1, R2 | 4/4 |
| proving test | `tests/test_wiki_report.py` | — | AC1–AC4, R2 | — |
| git commands listed | `SECURITY.md` | `test_security_standard.py` | C2 | — |
| fit and weekly read | `docs/wiki-standard/README.md` | 477 | R1, R2 | — |
| bookkeeping | `docs/tasks/476_wiki-fit-weekly.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

**Rule compliance.** R1.4: no SQLite. R1.8: git through `gitutil`, one `extractable` predicate, one month reader.
R2.4: synthetic data. R4.1: no model, gate-checked. R4.2: natural order, exact fractions. R5.3: a bad `--since` is a
usage error. R5.6: "no earlier state" is its own line. R6.5: every row checked; each guard's red run goes in Phase 3.
R7.5: comments ≤ 3 lines. §9: argv lists, no shell, revisions checked as object ids, the date built from a parsed value.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1–AC4 | logic | unit: `test_fit_prints_every_number_the_ac_names`, `test_the_quote_prices_tiers_down_to_min_tier`, `test_a_ticket_without_an_anchor_fails` | synthetic shards | ✅ |
| R2 | logic + process boundary (git) | integration: `test_weekly_reports_new_and_moved_tiers`, `test_weekly_without_an_earlier_state_says_so` | synthetic git repo with dated commits in `tmp_path` | ✅ |
| R1, R2 | process boundary (CLI) | integration: `test_cli_runs_fit_and_weekly`, `test_a_future_since_is_a_usage_error` | synthetic | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_report.py` — `.venv/bin/python -m pytest -q tests/test_wiki_report.py`.
**Regression guards:** `tests/test_wiki_kit.py`, `tests/test_wiki_anchor.py`, `tests/test_security_standard.py`,
`tests/test_git_revision_arguments.py`, `tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`,
`tests/test_backlog_bookkeeping.py`. Rollback: revert the branch. `SCOPE: M` holds.

## Phase 3 — execute

`implementer` not dispatched; main loop implemented, one code commit `fa67e000` (report, CLI, two git readers,
proving test, SECURITY.md, the standard). The branch was rebuilt onto `main@be0e980b` after 471 landed; the
Gate-2 design was written against 470's tip, so the touched files were re-read on main first. The contract was
rewritten for base `main` (Steps 0–1 again under `--resume`) and re-bound to the same change list.

**Sweep.** Axis 1: `git diff --name-only be0e980b HEAD` names 8 files, every one in the change table; no file
outside it. `ruff check` clean, `ruff format --check` clean on the files this change authored (`gitutil.py` carries
pre-existing format drift outside the change, left alone), `mypy` clean on `wiki_kit` and `gitutil.py`. Axis 2:
every approach bullet implemented as approved, with these deviations (drift since the design), surfaced to review:

1. No `shards.read_months`: 471 made `anchor.read_tickets` / `anchor.read_anchors` public, each row checked and a
   hidden ticket dropped on read, so `report.py` reuses them (R1.8). `shards.py` only makes its natural-order key
   public (`natural_key`), so weekly lists ids in the same order the shards hold them.
2. Exit code **8** (`REPORT_FAILED`), not 6: 471 took 6 (exclusion) and 7 (records). Ticket 472 (PR #209) also
   edits `cli.py`; its exit code and `BUILT` line may need a renumber when main is merged in.
3. `paths_at` lists paths relative to `root` (no `--full-name`) and `weekly` reads each blob as `<rev>:./<path>`:
   a bare `--` after the revision lists nothing from a sub-directory checkout, so the path goes after `--`, the
   revision is checked as an object id first and fenced by `--end-of-options`.
4. Exclusion is now enforced here too (471 landed): both commands need the hidden-keys file (exit 6 without it),
   drop hidden rows from the current and the earlier anchors before any check or count, and purge nothing.
5. `fit` with anchors at a revision other than `HEAD` prints `HEAD is <sha>: rerun anchor for a current mix`;
   anchors holding more than one revision fail (exit 9).

Fails-without: the proving test against the base code (a local clone checked out at `be0e980b`, test file added).

Ran at be0e980b13063bd13b89e51668d06074d4433c35 (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_report.py
ERROR tests/test_wiki_report.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.15s
```

Red runs of each guard (R6.5), each mutation reverted after: earlier rows unchecked →
`test_weekly_refuses_a_broken_earlier_shard`; ticket/anchor pairing unchecked → `test_a_ticket_without_an_anchor_fails`;
mixed revisions unchecked → `test_fit_names_a_stale_or_mixed_anchor_set`; quote rounded down →
`test_the_quote_prices_tiers_down_to_min_tier`; no earlier state printed empty →
`test_weekly_without_an_earlier_state_says_so`; earlier rows not filtered for hidden →
`test_weekly_refuses_a_broken_earlier_shard`; `paths_at` revision unchecked →
`test_the_git_readers_tell_absent_from_unanswerable`; `commit_before` ignores the date → 5 tests. A redundant
"D is never extractable" clause survived its mutation (the schema already keeps `min_tier` above D) and was removed.

## Phase 4 — review

- reviewer verdict: **REVIEWER: OFF** — waived by `--no-reviewer` (the run's args); no rule-book review ran.
- **CHALLENGER: ON** — ticket-blind; given the raw ticket, epic 465, the standard and the diff with this file excluded.

| # | Requirement it rebuilt | Verdict |
|---|---|---|
| 1 | a `fit` command exists and runs | met — `wiki_kit/cli.py` `BUILT`, `_report`; `wiki_kit/report.py` `fit` |
| 2 | `fit` prints the ticket count | met — `tickets: N`, after hidden tickets drop |
| 3 | `fit` prints "% linked to a commit" literally | met — `% linked to a commit: n of N (p %)` |
| 4 | `fit` prints the tier mix | met — `_mix`, A–D with counts and shares, then A+B |
| 5 | `fit` prints a token quote with +20 % | met — `_quote_line`; margin from config, exact fractions, rounded up |
| 6 | a `weekly` command exists | met — `--since`, default 7 days back, future refused |
| 7 | `weekly` reports new tickets and tier moves, no verdict | met — `weekly` via `commit_before`, `paths_at`, `blob_at` |
| 8 | no LLM, prompt or model id (R4.1) | met |
| 9 | no tracker write | met — read and print only |
| 10 | no anchor-project data (R2.4) | met — synthetic fixtures |
| 11 | a hidden ticket reaches no count or output | met — `anchor._read_months`, `report._earlier` |
| 12 | no git read takes an option-shaped value | met — `paths_at` object-id check and `--end-of-options`; `commit_before` builds its stamp |
| 13 | deterministic output | met — natural order, exact fractions, `test_fit_is_byte_identical_on_a_rerun` |
| 14 | no failure reported as success or zero | met — exit 9 on every read failure; "no earlier state" printed with its reason |
| 15 | docs and security notes updated | met — `SECURITY.md`, `docs/wiki-standard/README.md` |

CHALLENGER VERDICT: 15 requirement(s) rebuilt | 15 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

- Findings: none. Two observations, answered: (a) `--since` before every commit prints `earlier state: none (…)`
  and counts every ticket new, exit 0 — that is H12, by design; (b) `weekly` does not require one anchor revision
  as `fit` does — weekly compares tiers, not freshness, so a mixed set changes no count it prints; left as is.
- Scope reconciliation: `git diff --name-only be0e980b HEAD` lists only files in the approved table. Behaviour axis:
  Phase 3 deviations 1–5 implement the approved bullets on the drifted base without changing one; accepted.
- Measured proof: no `PROTOCOL: v0.2` line, so `proof.py` was not run; fails-without is the Phase 3 red runs.
- Proving test and regression guards green at the reviewed tree (block below); `BASELINE` green, so the bar is all
  green. Layer-match: AC1–AC4 and R2 at the CLI and real-git boundary. No ❌.
- `Ph3/4 proven by`: G1, R1–R2, AC1–AC4, C1–C3 — `tests/test_wiki_report.py`, the kit's R4.1 sweep, challenger
  rows 1–15 — 10/10.
- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.

Ran at fa67e000de53d809fb9ff67d71f6a51c60bbd6f1
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_report.py tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py
682 passed in 62.80s
$ scripts/gate.sh
26 passed · 0 failed · 0 skipped
GATE GREEN — all 26 checks passed
```

- Reviewed at fa67e000de53d809fb9ff67d71f6a51c60bbd6f1 · reviewed files: code_atlas/gitutil.py, wiki_kit/{report.py,cli.py,shards.py}, tests/test_wiki_report.py, SECURITY.md, docs/wiki-standard/README.md · working doc: docs/tasks/476_wiki-fit-weekly.md (exempt)

## Phase 5 — finalise

### DISCLOSURE

1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review ran; nobody sought a rule-book finding.
1b. CHALLENGER: ON — ran: round 1, 15 rebuilt, 15 met, no finding.
2. UNCHECKED AGENT CLAIMS: 1 — `PROVING-TEST` (the command); RECONCILE at close runs its check.
3. BUDGET: call-count ceiling unknown (no ledger history for this tier). No degradation taken.
3b. POST-MERGE: `TREE-COMPARISON` is not verified by this run. After merging: `git fetch origin`, then
    `reconcile.py run .mango/run-contract-476.txt --phase post-merge --repo .`.
4. This list is the one artifact nothing can check; every line below is the agent's own.
5. Built in parallel with 472 (PR #209) at the maintainer's request, over the scheduler's WAIT. Both edit
   `wiki_kit/cli.py`, `docs/wiki-standard/README.md`, `docs/BACKLOG.md` and `docs/TOKEN_LEDGER.md`: merge after #209,
   with main merged into this branch first. Exit code 8 and the `BUILT` line are the likely collision points.
6. The Gate-2 design predates 471; Phase 3 deviations 1–5 adapt it to main and were accepted at review, not by a human.
7. A1 (weekly's report shape) is `ASSUMED (awaiting ratification)`: confirm it on the PR.
8. Execute ran in the main loop, not through an implementer: no second agent wrote it.
9. The baseline was re-captured on `be0e980b` after the rebase; the plan stage's 622-pass run binds to 470's tip.
10. `proof.py` not run: the doc carries no `PROTOCOL: v0.2`. Docker was not run; the host gate ran every adapter.
11. Outward actions: push + PR only; no tracker transition, no merge.
12. `docs/LESSONS.md` is deferred (`--defer`): the lesson below is a deferred block, not written.

### Durable lesson

Yes: `git ls-tree <rev> --` with no path after `--` lists nothing when git runs from a sub-directory of the work
tree, while `git ls-tree <rev>` lists that sub-directory. A reader that fences its revision with `-- ` must put
the path after it.

```deferred docs/LESSONS.md
### 476-C1 — `git ls-tree <rev> --` with no path lists nothing from a sub-directory

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.gitutil.paths_at`
- status: proposed · seen: 476
- evidence: git 2.43, run inside `wiki_kit/`: `git ls-tree -r --name-only --end-of-options HEAD --` printed nothing;
  `git ls-tree -r --name-only HEAD` and `… HEAD -- ./` listed the files. `paths_at` passes its directory after `--`.
- destination: stays in lessons_path (type 1).
```

CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=1 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified
RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)
FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| refine exposure-checker (plan stage) | mango:challenger | 59,052 |
| execute | — (main loop; no implementer dispatched) | unmeasured (main loop) |
| review, ticket-blind (round 1) | mango:challenger | 68,910 |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 127,962 · top cost driver: review/challenger

### Outward actions

1. push `feat/476-wiki-fit-weekly` — authorised by the handover.
2. open the PR against `main` — authorised by the handover.
3. push the bookkeeping commit on the same branch (PR link in the ledger) — rides action 1's authorisation.
4. tracker comment / transition — not authorised; none taken.

Revert: close the PR, or revert its squash commit; the branch holds nothing else.

RECONCILE at close (after the bookkeeping push, head `ec58693b`):
`conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge`
