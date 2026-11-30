---
id: 471
slug: wiki-records-exclusion
title: "Wiki records export and exclusion gate"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [470]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K6** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K6 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Records export (407) and the exclusion gate: a gitignored hidden-keys file.

## Acceptance criteria

An excluded key reaches no record, page, answer, log or count; a missing exclusion file fails loud.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-11-30
- **Current phase:** finalise (Phase 5) — PR #207 open against `feat/470-wiki-anchor-trust`
- **Next action:** maintainer reviews and merges #207 after #206; then run RECONCILE post-merge
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 471 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 471 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/471-wiki-records-exclusion` from `feat/470-wiki-anchor-trust@2f55ee3f` (stacked on 470), in a worktree.
  Contract `.mango/run-contract-471.txt`; RECONCILE t0:
  `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).

## Phase 0 — refine

`PREMISE: 8 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 16 unresolved surfaced | 0 want-decision asked | 16 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K6, D1–D7), `docs/wiki-standard/exclusion.md`,
`docs/wiki-standard/schemas.md` (Record table and the 407 block), 407's records loader and `exclude` reader
(`code_atlas/records.py` `read_blocks`, `_excluded`), the anchor shards and `anchor_problems` (470, `wiki_kit/anchor.py`),
`paths.exclude_file` (`wiki_kit/wiki.config.schema.json`: "must be gitignored"), `code_atlas/gitutil.py` (`tracked`,
the one git spawner), the month-shard writer (`wiki_kit/shards.py`). To be created: `wiki_kit/exclusion.py`,
`wiki_kit/records.py`, the proving test.

`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle (a new reader of an outside file — the hidden-keys file and git's answers about it — and a closed record
shape): `a-subset-reader-must-fail-closed` (R6.5) — a missing, tracked, unignored or unreadable hidden-keys file, or
git unable to answer, stops the run (H2, H3); `a-closed-vocabulary-is-checked-by-membership` (421) — every record is
checked against the Record table's exact field set and `tier in {A, B, C}` before the write (H11).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | which commands the gate stops | how | every command, `config` included, after the config check: exclusion.md 1 "A missing file stops every command" |
| H2 | what "gitignored" is checked as | how | the file must be present, not tracked (`gitutil.tracked`) and ignored by git's standard sources (`git ls-files -o -i --exclude-standard` over the one literal path). Git unable to answer (no repo, git failed) refuses too: fail closed (exclusion.md "refuses to run while git tracks the file"; schema `exclude_file` "must be gitignored"; R6.5) |
| H3 | the file's format | how | 407's own parser, lifted to a public `code_atlas.records.exclude_ids(data)` and called by both the index and the kit, so the same file can never mean two things (exclusion.md "407's `exclude` format, so the same file feeds both"; R1.8) |
| H4 | patterns and label-derived keys | how | exact keys only. 407's `exclude` matches ids exactly, so a pattern or a label rule in the kit would hide a ticket the index still serves (exclusion.md "Patterns … are 471's to decide"; item 5) |
| H5 | "dropped when it is read" | how | every reader of `tickets/` or `anchors/` (harvest after the fetch and before the schema check, anchor, records) drops a row whose `id`, `ticket`, or `id` before its first `/` is a hidden key, so no error message can name it either (exclusion.md 2) |
| H6 | an excluded merged PR | how | dropped before linking, so its URL never lands in another ticket's `prs` and its commits join no ticket through it (exclusion.md 2 "reaches no … anchor") |
| H7 | purge | how | the writing commands (`harvest`, `anchor`, `records`) first rewrite every `*.jsonl` under `paths.knowledge_dir` without the hidden rows (H5's rule); a file with nothing hidden keeps its bytes. Read commands never write, so lint fails until the next writing run (exclusion.md 3 "Until then lint fails"; README lint "writes nothing") |
| H8 | pages (`pages/*.md`) | how | not purged: prose cannot be cut mechanically without corrupting it; lint (473) fails on the key and the compile skill rewrites the page (exclusion.md 4; "Where it is checked") |
| H9 | logs and counts | how | no message, count or summary names or counts a hidden ticket: the purge is silent, harvest/anchor/records count only kept tickets (exclusion.md 2 "log line or count") |
| H10 | `records/tickets.jsonl` | how | one line per ticket of tier A, B or C, fields `schema_version, id, title, url, targets, tier, state` from the ticket and its anchor line; tier D writes none; no line → no file (schemas.md Record; README Shards) |
| H11 | the record shape | how | `record_problems` checks every row against schemas.md's Record table before any write; the test reads that table, never a copy (R6.7) |
| H12 | `targets` order | how | the anchor line's `symbols`, then `files`, then `tables`, then `named`, each already sorted, a repeat dropped where it first recurs (a text-named table is in both `tables` and `named`) — the field's own definition wins over the general "lists are sorted" (schemas.md Record `targets`) |
| H13 | anchors out of step with tickets | how | `records` refuses unless every kept ticket has exactly one anchor line and every anchor line a ticket: "run `code-atlas-wiki anchor`" (R6.5; README "fails loud") |
| H14 | exit codes | how | 6 for the exclusion gate, 7 for records; nothing written on either (cli epilog convention, 470's 5) |
| H15 | the 407 round trip | how | a test reads the written file with `code_atlas.records.read_blocks` and schemas.md's own block, `exclude` pointing at the same hidden-keys file (schemas.md "the shape 407's `records` block reads") |
| H16 | fixtures | how | synthetic tickets and anchors in a `git init` repo under `tmp_path`, the hidden-keys file ignored through `.git/info/exclude` so the working tree is unchanged (D7, R2.4) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=2 G=1 AC=2`
`CLARIFICATION: 16 raised | 16 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/14 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K6 of the domain wiki kit, as the epic's step table states it" | K6's row in 465 | ✅ |
| R1 | Scope | "Records export (407)" | `code-atlas-wiki records` writes `records/tickets.jsonl` (H10–H13, H15) | ✅ |
| R2 | Scope | "the exclusion gate: a gitignored hidden-keys file" | load + gate + drop on read + purge (H1–H9, H14) | ✅ |
| AC1 | AC | "An excluded key reaches no record, page, answer, log or count" | dropped on read in every reader, purged from every JSONL, never printed or counted (H5–H9); pages and answers have no writer yet — lint (473) and `check-answer` (475) gate them | ✅ |
| AC2 | AC | "a missing exclusion file fails loud" | every command exits 6 naming the path, writing nothing (H1, H14) | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new modules | ✅ |
| C2 | Constraint | "no tracker write" | `records` reads shards only; the gate reads git and a file | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic tickets, anchors and keys only (D7) | ✅ |

**Gap.** `records` exits 3 ("not built yet"); nothing reads `paths.exclude_file`; harvest and anchor write every
ticket they read; 407's exclude parser is private to `code_atlas/records.py`.

`BASELINE: green — 663 passed (tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_wiki_anchor.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_external_records.py tests/test_record_attributes.py tests/test_records_direct_first.py)`

Ran at 2f55ee3f (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_wiki_anchor.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_external_records.py tests/test_record_attributes.py tests/test_records_direct_first.py
663 passed in 62.95s (0:01:02)
```

`RULE SECTIONS: 6 applicable — 5 by change-type | 1 by recalled handle — §1 (change-type) ✅ R1.8 one exclude parser for the index and the kit, one git spawner, §2 (change-type) ✅ R2.4 synthetic tickets and keys only, §3 (change-type) ✅ R3.5 the record document stays at schema_version 1 (no field added), §4 (change-type) ✅ R4.1 no model in the kit and R4.2 the same inputs give the same bytes, §6 (recalled handle) ✅ R6.5 the gate fails closed on every bad state, each guard seen red, §9 (change-type) ✅ SEC-IN-02/14 for the new git read, and the hidden list never committed`

## Phase 2 — design

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-subset-reader-must-fail-closed` — traced: `grep -c "raise AnchorError" wiki_kit/anchor.py wiki_kit/graph.py`
  → the 470 precedent; `exclusion.load` raises `ExclusionError` for a missing, tracked, unignored or unreadable file
  and for git unable to answer, and `test_the_gate_refuses_each_bad_state` plants each one.
- `a-closed-vocabulary-is-checked-by-membership` — traced: `grep -n "v in TIERS" wiki_kit/anchor.py` → the 470
  checker; `record_problems` checks the exact field set and `tier in ("A", "B", "C")`, and
  `test_the_checker_refuses_each_broken_record` plants each shape.

**Approach.** `exclusion.py` holds the gate: `load(config)` reads `paths.exclude_file` only when it is present,
untracked and ignored (H2) and parses it with 407's parser (H3); `hidden(row, keys)` is H5's rule; `purge(config,
keys)` rewrites each JSONL under the knowledge dir that holds a hidden row (H7). `cli.main` runs `load` after the
config check for every command (exit 6), then `purge` before `harvest`, `anchor` and `records`, and passes the keys
to each. `harvest` drops hidden tickets right after the fetch; `anchor` drops them as it reads `tickets/`.
`records.py` reads tickets and anchors (dropping hidden rows), refuses anchors out of step (H13), builds a record per
A/B/C ticket (H10, H12), checks each (H11) and writes `records/tickets.jsonl` through `shards.write_shard`.
`code_atlas/records.py` gains the public `exclude_ids(data)` that `_excluded` now calls; `gitutil` gains
`ignored(root, paths)` on the existing `ls-files` verb. **Rejected:** (1) a second parser in the kit: two readers of
one file drift (R1.8); (2) gating only the writing commands: exclusion.md 1 says every command; (3) patterns or label
rules: the index matches exactly, so the kit would hide what the index serves (H4); (4) purging pages: prose cannot be
cut safely, lint is the gate there (H8); (5) a default-empty `hidden` parameter: a caller that forgot it would leak, so
the keys are a required argument. **Assumptions:** the consumer repo is a git repo (anchor already requires one).

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| exclusion gate, drop rule, purge | `wiki_kit/exclusion.py` | 472, 473, 475, 476 read through it | R2, AC1, AC2 | 1/7 |
| records export | `wiki_kit/records.py` | 473, 474, 475 read `records/` | R1, AC1 | 2/7 |
| gate wired, `records` built, exits 6/7 | `wiki_kit/cli.py` | `tests/test_wiki_kit.py` | R1, R2, AC2 | 3/7 |
| drop hidden after the fetch | `wiki_kit/harvest.py` | harvest's tests | AC1 | 4/7 |
| drop hidden on read | `wiki_kit/anchor.py` | anchor's tests | AC1 | 5/7 |
| public 407 exclude parser | `code_atlas/records.py` | `tests/test_external_records.py` | R2 | 6/7 |
| ignored-path reader | `code_atlas/gitutil.py` | `tests/test_git_revision_arguments.py` | R2 | 7/7 |
| proving test | `tests/test_wiki_records.py` | — | AC1, AC2, R1, R2 | — |
| fixtures carry a hidden-keys file | `tests/test_wiki_kit.py`, `tests/wiki_trackers.py`, `tests/test_wiki_github.py`, `tests/test_wiki_anchor.py` | — | AC2 | — |
| git command listed | `SECURITY.md` | `test_security_standard.py` | R2 | — |
| the gate and record as built | `docs/wiki-standard/exclusion.md`, `docs/wiki-standard/schemas.md` | 473, 475 | R1, R2 | — |
| bookkeeping | `docs/tasks/471_wiki-records-exclusion.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

**Rule compliance.** R1.4: the kit never opens SQLite. R1.8: one exclude parser, one git spawner, one shard writer.
R2.4: synthetic data. R3.5: record `schema_version` 1, no field added. R4.1: no model, gate-checked. R4.2: canonical
bytes, purge leaves an unaffected file byte-equal, rerun byte-equal. R6.5: every gate branch fails closed and is
seen red in Phase 3. R6.7: the Record field set read from schemas.md. R7.5: comments ≤ 3 lines. §9: argv lists, no
shell, `:(literal)` pathspec, the hidden list never tracked.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic + file system + CLI | integration: `test_an_excluded_key_reaches_no_file_log_or_count`, `test_a_key_added_later_is_purged_on_the_next_writing_run`, `test_harvest_drops_a_hidden_ticket_before_its_schema_check`, `test_a_hidden_pr_links_no_ticket` (anchor) | synthetic (`git init` repo in `tmp_path`) | ✅ |
| AC2 | process boundary (git) + CLI | integration: `test_a_missing_hidden_keys_file_stops_every_command`, `test_the_gate_refuses_each_bad_state` | synthetic | ✅ |
| R1 | logic + 407 reader | integration: `test_records_writes_tiers_a_to_c_in_the_407_shape`, `test_the_index_reads_the_records_and_the_same_exclusion`, `test_the_checker_refuses_each_broken_record`, `test_records_refuses_anchors_out_of_step` | synthetic | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_records.py` — `.venv/bin/python -m pytest -q tests/test_wiki_records.py`.
**Regression guards:** `tests/test_wiki_kit.py`, `tests/test_wiki_github.py`, `tests/test_wiki_anchor.py`,
`tests/test_external_records.py`, `tests/test_security_standard.py`, `tests/test_git_revision_arguments.py`,
`tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`.
Rollback: revert the branch. `SCOPE: M` holds.

## Phase 3 — execute

`implementer` not dispatched (high-stakes: the change is an access-control gate over which tickets the wiki may
hold); main loop implemented. Three commits: `1696c26a` the public 407 exclude parser and `gitutil.ignored`,
`3cafbcfd` gate + drop + purge + records + CLI + proving test + fixtures, `54c43832` SECURITY.md and the standard.

**Sweep.** Axis 1: `git diff --name-only 2f55ee3f HEAD` names 16 files, every one in the change table; no file
outside it. Hunks map to R1 (records), R2/AC1/AC2 (gate, drop, purge) and the fixtures row. `ruff check` clean on
the touched files, `ruff format --check` clean on the files this change authored (the touched `code_atlas/` files
carry pre-existing format drift outside the change, left alone), `mypy` 135 source files clean. Axis 2: every
approach bullet implemented as approved, with these deviations, surfaced to review:

1. `records.py` reads tickets and anchors through `anchor.read_tickets` / `anchor.read_anchors` (the former private
   `_read_tickets`, made public, plus a new anchor-line reader checked by `anchor_problems`), so no other kit module
   names `anchors/` and `test_only_anchor_writes_anchors` keeps holding.
2. The purge fails closed: a JSONL file under the knowledge dir it cannot read or rewrite stops the writing command
   with exit 6 (`test_a_shard_the_purge_cannot_read_stops_the_run`).
3. The purge runs only when a writing command actually runs: `harvest` on a tracker kind not built yet exits 3 and
   writes nothing.
4. The drop rule reads an integer `id` as its string, as 407 does; a boolean is never a key.
5. Fixtures: `tests/wiki_trackers.py` gained `hide(root, *keys)`, which `git init`s the root when needed and ignores
   the file through `.git/info/exclude`; `test_harvest_writes_nothing_when_a_ticket_breaks_the_schema` now asserts
   that no `tickets/` shard exists, since `wiki/` holds the hidden-keys file.

Fails-without: the proving test against the base code with only the tests added (`code_atlas/`, `wiki_kit/` stashed).

Ran at 2f55ee3f (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_records.py
ERROR tests/test_wiki_records.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.08s
```

Red runs of each guard (R6.5), each mutation in `wiki_kit/exclusion.py` reverted after: ignored check removed →
`test_the_gate_refuses_each_bad_state[not-ignored]`; tracked check → `[tracked]`; missing-file check →
`test_a_missing_hidden_keys_file_stops_every_command[*]`; drop rule never hides → 7 tests incl.
`test_an_excluded_key_reaches_no_file_log_or_count`, `test_a_hidden_pr_links_no_ticket`,
`test_harvest_drops_a_hidden_ticket_before_its_schema_check`; purge writes nothing →
`test_a_key_added_later_is_purged_on_the_next_writing_run` and the end-to-end test.

Regression set at `54c43832`: 707 passed; mypy clean on 135 files. Superseded by the run at the reviewed
tree in Phase 4 (708 passed after F3's test).

## Phase 4 — review

- reviewer verdict: **REVIEWER: OFF** — waived by `--no-reviewer` (the run's args); no rule-book review ran.
- **CHALLENGER: ON** — ticket-blind; given the raw ticket, epic 465, the standard and the diff with this file excluded.

| # | Requirement it rebuilt | Verdict |
|---|---|---|
| 1 | `records/tickets.jsonl` for 407's block, tiers A–C, tier D no line | met — `wiki_kit/records.py` `build`, `records` |
| 2 | lines match the Record table and what 407 reads; targets ordered, deduplicated | met — `record_problems`; `code_atlas/records.py` reader |
| 3 | gitignored, untracked hidden-keys file in 407's `exclude` format | met — `exclusion.load`, shared `exclude_ids`, `gitutil.ignored`; symlink refused at `b508643d` |
| 4 | a missing file fails every command, `config` included, nothing written | met — `wiki_kit/cli.py` exit 6 |
| 5 | fail closed when tracked, not ignored, or git cannot say | met — `exclusion.py`; symlink to a tracked list refused at `b508643d` |
| 6 | a hidden ticket is dropped on read: no shard, anchor, record, message or count | met — `harvest.py`, `anchor._read_months`, `records.py` count-only messages |
| 7 | a key added later is purged by the next writing command; untouched files keep their bytes | met — `exclusion.purge`, `cli._purged` |
| 8 | no LLM/model id (R4.1), no tracker write, no anchor-project data (R2.4) | met on re-judgment (round 1: can't tell) — guards run at `b508643d`, 25 passed |

CHALLENGER VERDICT: 8 requirement(s) rebuilt | 8 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

- Findings, each taken or answered:
  - **F3 taken** (`b508643d`): a hidden-keys file that is a symlink to a tracked file passed the gate (git judges
    the link's path). `load` now refuses any symlink; `test_the_gate_refuses_each_bad_state[linked-to-a-tracked-file]`.
  - **F1/F2 answered with a standard line** (`b508643d`): a hidden key *mentioned* inside a kept ticket's title,
    text or anchor tokens can reach that ticket's record or anchor. The writers drop by ticket identity; exclusion.md
    item 4 already gave every mention in a written file to lint (473), and now says so. A substring refusal in
    `records` was rejected: GitHub keys are bare numbers, so it would refuse on any `6` in a title or path. The
    challenger accepted it as residual risk, not a blocker (DISCLOSURE).
  - F4 (an emptied shard is removed) is the standard's "an empty shard is no file"; no change.
- Scope reconciliation: `git diff --name-only 2f55ee3f` lists only files in the approved table. Behaviour axis:
  Phase 3 deviations 1–5 implement the approved bullets without changing one; accepted.
- Measured proof: no `PROTOCOL: v0.2` line, so `proof.py` was not run; fails-without is the Phase 3 red runs.
- Proving test and regression guards green at the reviewed tree (block below); `BASELINE` green, so the bar is all
  green. Layer-match: AC1/AC2/R1 at the CLI and real-git boundary, 407 read through its own reader. No ❌.
- `Ph3/4 proven by`: G1, R1–R2, AC1–AC2, C1–C3 — `tests/test_wiki_records.py`, the kit's R4.1 sweep, challenger
  rows 1–8 — 8/8.
- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.

Ran at b508643dd65fbe13b583f26ccf48688177303074
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_records.py tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_wiki_anchor.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_external_records.py tests/test_record_attributes.py tests/test_records_direct_first.py tests/test_backlog_bookkeeping.py
708 passed in 59.82s
$ .venv/bin/mypy
Success: no issues found in 135 source files
$ .venv/bin/ruff check .
All checks passed!
```

- Reviewed at b508643dd65fbe13b583f26ccf48688177303074 · reviewed files: code_atlas/{gitutil.py,records.py}, wiki_kit/{exclusion.py,records.py,cli.py,harvest.py,anchor.py}, tests/{test_wiki_records.py,wiki_trackers.py,test_wiki_kit.py,test_wiki_github.py,test_wiki_anchor.py}, SECURITY.md, docs/wiki-standard/{exclusion.md,schemas.md} · working doc: docs/tasks/471_wiki-records-exclusion.md (exempt)

## Phase 5 — finalise

### DISCLOSURE

1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review ran; nobody sought a rule-book finding.
1b. CHALLENGER: ON — ran: round 1 (8 rebuilt, 7 met, 1 can't tell), resumed on row 8 only after `b508643d` → met.
2. UNCHECKED AGENT CLAIMS: 2 — `PR-EXISTS` (no PR at t0) and `PROVING-TEST` (the command); RECONCILE at close
   runs their checks.
3. BUDGET: call-count ceiling unknown (no ledger history for this tier). No degradation taken.
3b. POST-MERGE: `TREE-COMPARISON` is not verified by this run. After merging: `git fetch origin`, then
    `reconcile.py run .mango/run-contract-471.txt --phase post-merge --repo .`.
4. This list is the one artifact nothing can check; every line below is the agent's own.
5. A hidden key *mentioned* in a kept ticket's title, text or anchor tokens can reach that ticket's record. The
   writers drop by ticket identity only; exclusion.md item 4 gives every mention to lint (473). Residual risk the
   challenger accepted (F1/F2), not a human.
6. Execute ran in the main loop, not through an implementer, on a security-tagged change: no second agent wrote it.
7. Plan-stage spend (refine, analysis, design, run by an earlier runner) is not in this ledger: unmeasured here.
8. The full gate runs at the reviewed tree before the bookkeeping commit; that commit (BACKLOG row out, ledger row
   in, frontmatter `done`, the PR link) lands after the PR opens and is tested at its head before its push.
9. `proof.py` not run: the doc carries no `PROTOCOL: v0.2`. Docker was not run; the host gate runs every adapter.
10. Phase 3 deviations 1–5 accepted at review, not by a human.
11. Outward actions: push + PR only; no tracker transition, no merge.
12. `docs/LESSONS.md` is deferred (`--defer`): the lesson below is a deferred block, not written.

### Durable lesson

Yes: `git ls-files` judges a symlink's own path, so a "tracked / ignored" check passes a gitignored link that points
at a tracked file (challenger F3).

```deferred docs/LESSONS.md
### 471-C1 — git's tracked/ignored answer is about a symlink's path, never its target

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.gitutil.ignored`
- status: proposed · seen: 471
- evidence: a gitignored `wiki/.hidden-keys` linked to a tracked file passed `gitutil.tracked` and `gitutil.ignored`;
  `wiki_kit/exclusion.load` now refuses any symlink. `test_the_gate_refuses_each_bad_state[linked-to-a-tracked-file]`.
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
| execute | — (main loop; no implementer dispatched) | unmeasured (main loop) |
| review, ticket-blind (round 1 + resumed on row 8) | mango:challenger | 85,292 |
| plan stage (refine, analysis, design) | — | unmeasured (an earlier runner's dispatches, not reported to this run) |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 85,292 · top cost driver: review/challenger

### Outward actions

1. push `feat/471-wiki-records-exclusion` — authorised by the handover.
2. open the PR against `feat/470-wiki-anchor-trust` — authorised by the handover.
3. push the bookkeeping commit on the same branch (PR link in the ledger) — rides action 1's authorisation.
4. tracker comment / transition — not authorised; none taken.

Revert: close the PR, or revert its squash commit; the branch holds nothing else.

RECONCILE at close (after the bookkeeping push, head `dd738e26`; full suite there: 6462 passed, 4 skipped):
`conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge`
