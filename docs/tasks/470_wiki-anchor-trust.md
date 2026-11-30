---
id: 470
slug: wiki-anchor-trust
title: "Wiki anchor and trust tiers"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [468]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K5** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K5 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Anchor tickets to commits/PRs by key pattern and to files/symbols/tables through the batch query (382); tiers A–D from config signals.

## Acceptance criteria

Fixtures cover every tier; the LLM writes none of these fields.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-11-30
- **Current phase:** finalise (Phase 5) — review clean (challenger only)
- **Next action:** maintainer reviews and merges the PR, then runs the post-merge RECONCILE (DISCLOSURE 3b)
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 470 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 470 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/470-wiki-anchor-trust` from `main@bc5f8e25`, in a worktree. Contract `.mango/run-contract-470.txt`;
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 19 unresolved surfaced | 0 want-decision asked | 19 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K5, D1–D7), `docs/wiki-standard/tiers.md`,
`docs/wiki-standard/schemas.md` (Anchor table), `code-atlas query --batch` (382, `code_atlas/query.py`), the ticket
shards and checker (468, `wiki_kit/ticket.py`), `trust.a_resolved_share` (`wiki_kit/wiki.config.schema.json`),
`code_atlas/gitutil.py` (the one git spawner). To be created: `wiki_kit/anchor.py`, `wiki_kit/graph.py`, the proving test.

`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle (a new reader of two outside formats — git output and batch replies — and a closed tier vocabulary):
`a-subset-reader-must-fail-closed` (R6.5) — the batch reader and the git parsers refuse a shape they do not expect
(H10, H11); `a-closed-vocabulary-is-checked-by-membership` (421) — `tier` and every anchor field are checked by
membership before a write (H13).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | which history, which graph | how | commits reachable from the graph's `last_commit` (read by `get_index_status`), which is the anchor's `revision`; the run refuses unless `staleness` is `current` (tiers.md "looked up in the graph at its current build"; schemas.md `revision`; R5.6) |
| H2 | what links a ticket to a commit | how | (a) a commit message naming the ticket by `key_pattern` (group 1, else the whole match); (b) a ticket `links` entry `rel: commit` whose SHA is in that history; (c) a merged `pull_request` ticket whose title or body names the ticket: its URL goes in `prs`, its commits join the ticket's. A PR's branch name is not in the ticket schema, so it is not read (tiers.md "Commit link"; schemas.md Ticket) |
| H3 | how history is read | how | one `git log --diff-merges=first-parent --no-renames --name-only -z` over the revision: every reachable commit once, a merge diffed against its first parent (tiers.md "A commit on no default-branch history does not count") |
| H4 | `files` | how | paths the linked commits changed that the graph indexes: `file_outline` answers `found: true` (schemas.md `files`) |
| H5 | `symbols` | how | `git blame` of each such file at the revision; a line blamed to a linked commit names the innermost non-`File` symbol whose span holds it (`file_outline` spans). Only what is still in the code counts, which is what A means (tiers.md Tier A) |
| H6 | `tables` | how | the `Table`-kind qnames among H5's symbols and among H9's named identifiers (schemas.md `tables` "those commits or the ticket text name") |
| H7 | the resolved share | how | anchors are `files` ∪ `symbols` ∪ commit-derived `tables` (each resolves) plus every changed path absent from the tree at the revision (each does not); share = resolved / all. A path present but not indexed (a README) is not code and not an anchor (tiers.md Tier A/B) |
| H8 | which text "looks like code" | how | title, body and comment bodies with URLs removed; backtick spans, paths (`a/b.ext`), `::` `\` `->` qualified names and `snake_case`; a bare `CamelCase` word only when it resolves, so prose words never fill `unresolved` (schemas.md `named`, `unresolved`) |
| H9 | how a name resolves | how | a path by `file_outline` (`found`); any other token by `search_symbol`: a hit whose qname equals it or ends in a separator plus it. One qname → `named` holds that qname; several → ambiguous, in neither list; none → `unresolved` holds the token (schemas.md; 407 targets are graph names) |
| H10 | how the graph is read | how | one spawn `[sys.executable, "-m", "code_atlas.query", "--batch", "-"]`, argv list, no shell, a timeout, `CLAUDE_PROJECT_DIR` set to the repo; one JSON object per request or the run fails (README "read through `code-atlas query --batch`"; SEC-IN-02, SEC-IN-09; R6.5) |
| H11 | how git is run | how | only through `code_atlas/gitutil.py` (`test_only_gitutil_runs_git`, R1.8): new `commit_log` and `blame_commits`; `blame` takes no `--end-of-options`, so the revision is checked as a full object id first, as `files_naming` does (SEC-IN-02, SEC-IN-14) |
| H12 | writing `anchors/` | how | month shards by the ticket's `created`, each rewritten whole, a stale month removed — the harvest logic lifted into `shards.replace_months` and shared (README Shards; R1.8) |
| H13 | the anchor shape | how | `anchor_problems` checks every row against schemas.md's Anchor table before any write; the test reads that table, never a copy (R6.7) |
| H14 | failure | how | `anchor` exits 5 naming the cause (no index, index not current, git or the batch failed); nothing is written (R6.5; README "fails loud") |
| H15 | exclusion | how | not here: exclusion.md "Where it is checked" gives drop-on-read to 471 |
| H16 | fixtures | how | a synthetic git repo built in `tmp_path`, its index stamped by hand at HEAD (the `indexed_repo` pattern in `tests/test_claim_signing.py`), read through the real `code_atlas.query` spawn (D7, R2.4) |
| H17 | "the LLM writes none of these fields" | how | `anchor.py` is the only writer of `anchors/` (an AST test), every field comes from git or the graph, and a rerun gives the same bytes; the R4.1 gate already covers `wiki_kit/` (AC; R4.2) |
| H18 | paging | how | `file_outline` is re-asked with `offset` until not `truncated`; `search_symbol` asks within `page_limit` (382 answers a page) |
| H19 | the tier rule | how | tiers.md in order, first match wins: A = linked, share ≥ `a_resolved_share`, a commit-derived symbol or table; B = linked, ≥ 1 resolving anchor; C = ≥ 1 named; D = otherwise |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=3 G=1 AC=2`
`CLARIFICATION: 19 raised | 19 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/14 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K5 of the domain wiki kit, as the epic's step table states it" | K5's row in 465 | ✅ |
| R1 | Scope | "Anchor tickets to commits/PRs by key pattern" | `commits`, `prs` (H1–H3) | ✅ |
| R2 | Scope | "to files/symbols/tables through the batch query (382)" | `files`, `symbols`, `tables`, `named`, `unresolved` (H4–H6, H8–H10, H18) | ✅ |
| R3 | Scope | "tiers A–D from config signals" | `tier` from `trust.a_resolved_share` (H7, H19) | ✅ |
| AC1 | AC | "Fixtures cover every tier" | one synthetic ticket per tier, plus the PR route and the share boundary | ✅ |
| AC2 | AC | "the LLM writes none of these fields" | H17 | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new modules | ✅ |
| C2 | Constraint | "no tracker write" | `anchor` reads shards, git and the graph only | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic repo and tickets only (D7) | ✅ |

**Gap.** `anchor` exits 3 ("not built yet"); no reader of the graph from `wiki_kit/`; `gitutil` has no history-with-paths
or blame reader.

`BASELINE: green — 596 passed (tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_query_cli.py)`

Ran at bc5f8e25 (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_query_cli.py
596 passed in 32.73s
```

`RULE SECTIONS: 6 applicable — 5 by change-type | 1 by recalled handle — §1 (change-type) ✅ R1.8 one git spawner and one month-shard writer, §2 (change-type) ✅ R2.4 synthetic repo and tickets only, §3 (change-type) ✅ R3.5 the anchor document stays at schema_version 1 (no field added), §4 (change-type) ✅ R4.1 no model in the kit and R4.2 the same inputs give the same bytes, §6 (recalled handle) ✅ R6.5 the batch reader and git parsers fail closed, each guard seen red, §9 (change-type) ✅ SEC-IN-02/09/14 for the new spawn and git reads`

## Phase 2 — design

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-subset-reader-must-fail-closed` — traced: `grep -c "raise HarvestError" wiki_kit/github.py` → 11 sites; the
  batch reader and the git parsers follow that precedent with `AnchorError`, and `test_a_bad_batch_reply_fails_closed`
  plants a short reply, a non-object line and a non-zero exit.
- `a-closed-vocabulary-is-checked-by-membership` — traced: `grep -n "SOURCES" wiki_kit/ticket.py` → `source in
  SOURCES`; `anchor_problems` checks `tier in TIERS` and the exact field set, and `test_the_checker_refuses_each_broken_anchor`
  plants each shape.

**Approach.** `anchor.py` reads every ticket shard, asks the graph for its revision (refusing a graph that is not
`current`), reads history once through `gitutil.commit_log`, links tickets to commits and PRs (H2), asks the graph
in batch for each changed path's outline and each named token, blames each indexed file through
`gitutil.blame_commits`, computes the anchor line and its tier (H19), checks every row, then writes month shards
through `shards.replace_months`. `graph.py` is the only spawn of the batch query. `cli.py` runs `anchor`, exit 5 on a
failure. **Rejected:** (1) symbols by line overlap of each commit's hunks with today's spans: lines drift, so the
answer would be wrong after any later edit; blame maps each surviving line to its commit; (2) importing
`code_atlas.query` in-process: the standard names the shell batch query as the seam, and a spawn keeps the kit a
consumer of Pillar 1; (3) a `git` spawn in `wiki_kit/`: the hardening lives in `gitutil` alone (SEC-IN-14).
**Assumptions:** `--diff-merges` needs git ≥ 2.31 (an older git fails loud through `gitutil`, like `--end-of-options`).

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| history and blame readers | `code_atlas/gitutil.py` | `test_git_revision_arguments.py` | R1, R2 | 1/5 |
| anchor + tiers | `wiki_kit/anchor.py` | 471, 472, 476 read `anchors/` | R1, R2, R3, AC2 | 2/5 |
| batch-query reader | `wiki_kit/graph.py` | 472, 475 reuse it | R2 | 3/5 |
| month writer shared | `wiki_kit/shards.py`, `wiki_kit/harvest.py` | harvest's tests | R1 | 4/5 |
| CLI | `wiki_kit/cli.py` | `tests/test_wiki_kit.py` | R1 | 5/5 |
| proving test | `tests/test_wiki_anchor.py` | — | AC1, AC2, R1–R3 | — |
| built command skipped | `tests/test_wiki_kit.py` | — | R1 | — |
| git command listed | `SECURITY.md` | `test_security_standard.py` | C2 | — |
| the anchor reading | `docs/wiki-standard/tiers.md`, `docs/wiki-standard/schemas.md` | 471, 472, 476 | R2, R3 | — |
| bookkeeping | `docs/tasks/470_wiki-anchor-trust.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

**Rule compliance.** R1.4: no SQLite outside `store.py` — the kit reads the graph through the batch query. R1.8: git
through `gitutil`, month shards through one writer. R2.4: synthetic repo. R4.1: no model, gate-checked. R4.2: sorted
lists, canonical shards, rerun byte-equal. R6.5: every reader fails closed; each guard's red run goes in Phase 3.
R6.7: the field set read from schemas.md. R7.5: comments ≤ 3 lines. §9: argv lists, no shell, timeouts, git hardened.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic + process boundary (git, batch spawn) | integration: `test_every_tier_from_a_synthetic_repo`, `test_a_merged_pr_links_its_issue`, `test_the_share_boundary_splits_a_from_b` | synthetic (git repo in `tmp_path`, index stamped at HEAD) | ✅ |
| AC2 | logic | unit + AST: `test_only_anchor_writes_anchors`, `test_a_rerun_gives_the_same_bytes` | synthetic | ✅ |
| R2 | process boundary (subprocess) | integration: `test_a_bad_batch_reply_fails_closed`, `test_a_stale_graph_is_refused` | synthetic | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_anchor.py` — `.venv/bin/python -m pytest -q tests/test_wiki_anchor.py`.
**Regression guards:** `tests/test_wiki_kit.py`, `tests/test_wiki_github.py`, `tests/test_security_standard.py`,
`tests/test_git_revision_arguments.py`, `tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`,
`tests/test_backlog_bookkeeping.py`. Rollback: revert the branch. `SCOPE: M` holds.

## Phase 3 — execute

`implementer` dispatched with the change list; four commits (`adcbc050` gitutil readers, `2b908026` shared month
writer, `495ced6a` graph + anchor + CLI + proving test, `78330fc1` the standard). Main loop added `d0b04331`.
**Sweep.** Axis 1: `git diff --name-only bc5f8e25` names the change table plus one file outside it (deviation 1).
`tests/test_wiki_kit.py` needed no edit: its unbuilt-command test runs over `COMMANDS - BUILT`. Axis 2: every
approach bullet implemented as approved, with the deviations below. `ruff check`, `ruff format --check` on the
touched files and `mypy` (133 source files) clean.

**Deviations, surfaced to review:**
1. `tests/test_wiki_github.py` (not in the table): its AST guard asserted the kit holds one `subprocess` site; the
   approved `graph.py` is a second. The assert names both; the guard still sees any third (`d0b04331`).
2. H11 hardened: `git blame` runs a repo's textconv driver, so `blame_commits` overrides each configured driver with
   `cat` through `-c` (`_run` gained `extra_config`); a control test shows plain blame runs the driver.
3. H5–H7: `Table` kinds stay out of `symbols`; `tables` = commit-derived ∪ text-named; only commit-derived tables count
   toward the share (stated in schemas.md).
4. H18: a token whose search exceeds 10 pages, or matches two qnames, is ambiguous — in neither list.
5. H8: tokens kept to a safe charset and length; `.`/`..` segments and absolute paths dropped, so a ticket body cannot
   make the batch reject a request.
6. H7: a changed path is "absent" when `gitutil.blob_at` finds no blob at the revision. H19: share compared as a
   `Fraction`, so 4/5 against 0.8 is exact. No ticket shards → `AnchorError` ("run harvest first").

Fails-without: the proving test against the base with only the new test file added.

Ran at bc5f8e25 (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_anchor.py
E   ImportError: cannot import name 'replace_months' from 'wiki_kit.shards'
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
```

Red runs of each guard (R6.5), each mutation reverted after: staleness check removed → `test_a_stale_graph_is_refused`;
reply-count check → `test_a_bad_batch_reply_fails_closed[short]`, `[long]`; object check → `[non-object]`; exit check
→ `[exit]`; tier membership → `test_the_checker_names_each_planted_break[tier]`; `>=` → `>` →
`test_the_share_boundary_splits_a_from_b[0.8-A]`; textconv override → `test_blame_never_runs_a_textconv_driver`;
`"error" in answer` → `test_an_unexpected_tool_answer_fails_closed[error]`.

Re-run after the F1 doc commit, on the reviewed tree.

Ran at ce8913e86eba5f7bd9989ed6e25192008dfe03bb
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_git_revision_arguments.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_query_cli.py tests/test_wiki_anchor.py
645 passed in 74.74s (0:01:14)
```

## Phase 4 — review

- reviewer verdict: **REVIEWER: OFF** — waived by `--no-reviewer` (the run's args); no rule-book review ran.
- **CHALLENGER: ON** — ticket-blind; given the raw ticket, epic 465, the standard and the diff with this file excluded.

| # | Requirement it rebuilt | Verdict |
|---|---|---|
| 1 | `anchor` wired into the CLI, writes `anchors/YYYY-MM.jsonl` | met — `wiki_kit/cli.py` `BUILT`, exit 5; `wiki_kit/anchor.py` `replace_months` |
| 2 | rows match the Anchor table, checked before the write | met — `anchor_problems`; tier enum against schemas.md |
| 3 | commits linked by `key_pattern` (group 1, else whole match) | met — `wiki_kit/anchor.py` |
| 4 | a ticket's `commit` link; merged PRs by title or body, URL in `prs` | met — `wiki_kit/anchor.py` |
| 5 | files, symbols, tables through the batch query (382) | met — `wiki_kit/graph.py`, fail-closed replies |
| 6 | a symbol counts while a line is blamed to a linked commit; deleted path unresolved; unindexed path not an anchor | met — `gitutil.blame_commits`, `anchor.py` |
| 7 | tiers A–D per tiers.md; share boundary exact | met — `Fraction`; 0.8 → A, 0.81 → B |
| 8 | named identifiers resolve; ambiguous in neither list; bare CamelCase never unresolved | met |
| 9 | fixtures cover every tier | met — `tests/test_wiki_anchor.py` |
| 10 | the LLM writes no field (R4.1) | met |
| 11 | no tracker write | met — AST guard now names the `graph.py` spawn |
| 12 | no anchor-project data (R2.4) | met — synthetic fixtures |
| 13 | deterministic; a failure writes nothing (R4.2) | met — rerun byte-equal test |
| 14 | a graph not current is refused | met |
| 15 | new git reads hardened and documented | met — `_run`, revision checked before `blame`, textconv overridden; SECURITY.md |
| 16 | shared month writer (R1.8) | met — `shards.replace_months` |
| 17 | tiers.md and schemas.md say how `anchor` reads the signals | met |
| 18 | only default-branch commits count | met on re-judgment (round 1: can't tell, F1) — tiers.md:19-20 at `ce8913e8` |

CHALLENGER VERDICT: 18 requirement(s) rebuilt | 18 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

- Findings, each taken or answered:
  - **F1 taken as a doc fix** (`ce8913e8`): history is what the graph's revision reaches (H1); the kit has no
    default-branch name to check against, so tiers.md now says the default branch is the one the graph is built
    on, and a feature-branch graph counts its commits. The challenger, resumed on row 18 only, re-judged it met: no
    contradiction with schemas.md:54; the code does not verify the branch (DISCLOSURE). Its optional reword of
    tiers.md:12 is left: the two lines already read together.
  - F2 answered: paging is bounded (`MAX_SEARCH_PAGES = 10`), tokens deduplicated across tickets; cost is a pilot
    question (K12).
  - F3 answered: the code-like token rules are a precision trade-off H8 chose; bare `CamelCase` must resolve.
  - F4 answered: the `replace_months` lift is in the approved table (R1.8).
- Scope reconciliation: `git diff --name-only bc5f8e25` lists the approved table plus `tests/test_wiki_github.py`
  (Phase 3 deviation 1, accepted: the guard keeps its purpose and names the approved second spawn). Behaviour axis:
  deviations 2–6 tighten H5–H19 without changing an approved bullet; accepted.
- Measured proof: no `PROTOCOL: v0.2` line, so `proof.py` was not run; fails-without is the Phase 3 red runs.
- Proving test and regression guards green at the reviewed tree (Phase 3 block, `ce8913e8`); `BASELINE` green, so the
  bar is all green.
- Layer-match: AC1/R2 at the process boundary through the real spawn and real git; AC2 unit + AST. No ❌.
- `Ph3/4 proven by`: G1, R1–R3, AC1–AC2, C1–C3 — `tests/test_wiki_anchor.py`, `tests/test_wiki_github.py`, the gate's
  R4.1 row and challenger rows 1–18 — 9/9.
- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.
- Reviewed at ce8913e86eba5f7bd9989ed6e25192008dfe03bb · reviewed files: code_atlas/gitutil.py, wiki_kit/{anchor.py,graph.py,shards.py,harvest.py,cli.py}, tests/{test_wiki_anchor.py,test_wiki_github.py}, SECURITY.md, docs/wiki-standard/{tiers.md,schemas.md} · working doc: docs/tasks/470_wiki-anchor-trust.md (exempt)

## Phase 5 — finalise

### DISCLOSURE

1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review ran; nobody sought a rule-book finding.
1b. CHALLENGER: ON — ran: round 1 (18 rebuilt, 17 met, 1 can't tell), resumed on row 18 only after `ce8913e8` → met.
2. UNCHECKED AGENT CLAIMS: 1 — `PR-EXISTS` was an agent claim at t0; RECONCILE at close runs its check.
3. BUDGET: call-count ceiling unknown (no ledger history for this tier). No degradation taken.
3b. POST-MERGE: `TREE-COMPARISON` is not verified by this run. After merging: `git fetch origin`, then
    `reconcile.py run .mango/run-contract-470.txt --phase post-merge`.
4. This list is the one artifact nothing can check; every line below is the agent's own.
5. The code does not check that the graph was built on the default branch: the kit config names none. tiers.md says
   to build it there (challenger F1).
6. Plan-stage spend (refine, analysis, design, run by an earlier runner) is not in this ledger: unmeasured here.
7. The full gate ran at the reviewed tree before the bookkeeping commit; that commit (BACKLOG row out, ledger row in,
   frontmatter `done`, the PR link) lands after the PR opens and is tested at its head before its push.
8. `proof.py` not run: the doc carries no `PROTOCOL: v0.2`. Docker was not run; the host gate ran every adapter.
9. Deviation 1 (`tests/test_wiki_github.py`, outside the table) accepted at review, not by a human.
10. Outward actions deferred to the morning: none beyond push + PR; no tracker transition, no merge.
11. `docs/LESSONS.md` is deferred (`--defer`): the lesson below is a deferred block, not written.

### Durable lesson

Yes: `git blame` ran a repo's textconv driver in a test; a new spawn tripped the kit's spawn-count guard the change
list never named.

```deferred docs/LESSONS.md
### 470-C1 — `git blame` runs the repo's configured textconv drivers

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.gitutil.blame_commits`
- status: proposed · seen: 470
- evidence: a `diff.<name>.textconv` driver with a `.gitattributes` match ran during plain `git blame`; `blame_commits`
  overrides each configured driver with `cat` through `-c`. `test_blame_never_runs_a_textconv_driver` holds a control.
- destination: stays in lessons_path (type 1).

(and in 412-C1: `seen: 412, 449, 470`, plus the evidence line)
  470: the new `wiki_kit/graph.py` spawn failed `test_wiki_github.py::test_the_adapter_holds_no_write_verb`, which pins
  `spawns == [("github.py", "run")]`; the change list did not name it. Widened in `d0b04331`.
```

CLAIMS: 2 claim(s) from 1 lesson entr(ies) | T1=1 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified
RECURRENCE: 1 recurring | 0 superseded (0 retired) | 1 promotion candidate(s)
FALSIFY: 1 candidate(s) checked | 1 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 1 type-2 claim(s) with seen ≥ 2 | 1 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 1 proposed | 0 human-ratified | destinations: docs/AGENT_BRIEF.md | mango files written: 0

- 412-C1 falsify check: `git show d0b04331 -- tests/test_wiki_github.py` — the pinned list, red before the change.
  Proposed destination unchanged: widen AGENT_BRIEF P5 (a pinned count of spawns is a pin like `len(...) == N`);
  awaiting the maintainer. Seen in 3 tickets: run `/mango:promote` between tickets.

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| execute | mango:implementer | 188,245 |
| review, ticket-blind (round 1 + resumed on row 18) | mango:challenger | 84,644 |
| plan stage (refine, analysis, design) | — | unmeasured (an earlier runner's dispatches, not reported to this run) |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 272,889 · top cost driver: execute/implementer

### Outward actions

1. push `feat/470-wiki-anchor-trust` — authorised by the handover.
2. open the PR against `main` — authorised by the handover.
3. push the bookkeeping commit on the same branch (PR link in the ledger) — rides action 1's authorisation.
4. tracker comment / transition — not authorised; none taken.

Revert: close the PR, or revert its squash commit on `main`; the branch holds nothing else.
