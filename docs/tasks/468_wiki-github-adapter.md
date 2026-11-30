---
id: 468
slug: wiki-github-adapter
title: "Wiki tracker adapter: GitHub (read-only)"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [467]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K3** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K3 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

GitHub Issues + PRs through `gh`, read-only, into the ticket schema; owns the shared schema test 469 reuses.

## Acceptance criteria

Synthetic raw pages map to the ticket schema; the adapter has no write verb.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-11-29
- **Current phase:** finalise
- **Next action:** maintainer reviews the PR; merge after #203, then the post-merge reconcile (DISCLOSURE 3b)
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- Gate 4 status: clean — challenger only (REVIEWER: OFF); `check_lines.py --phase review` exit 0
- **KEY:** 468 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 468` under `/mango:orchestrate` —
  `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard`. HOW-decisions are the run's under the
  handover; a genuine want-decision parks.
- Branch `feat/468-wiki-github-adapter` from `feat/467-wiki-kit-skeleton@7aea1241` (stacked on #203, itself on #202), in a
  worktree. Contract `.mango/run-contract-468.txt`; RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.

## Phase 0 — refine

`PREMISE: 6 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 19 unresolved surfaced | 0 want-decision asked | 19 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (D1–D7), the ticket schema
(`docs/wiki-standard/schemas.md`), 469 (the Jira stub), R4.1, R2.4, `gh`. To be created: the adapter and the shared schema test.

Exposure-checker (`challenger`, 1 dispatch): 4 un-exposed, filed as H16–H19. It called H16 and H17 want; both are
re-classified how on the standard's own text (cited), since neither sets an acceptance bar: H16 follows the schema's
`comments` field and its no-person rule, H17 follows "Verbatim means this text". Both are in DISCLOSURE for the maintainer.

`RECALL: 3 claim(s) surfaced | 0 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle (a new reader of an outside format, a closed vocabulary): `a-subset-reader-must-fail-closed` (R6.5) — the
`gh` output parser refuses any shape it does not expect (H19); `accept-by-kind-not-reject-by-kind` (457-C1) — the
changelog and the argv guard name what they accept (H4, H9); `a-closed-vocabulary-is-checked-by-membership` (421) —
`source` and every list key are checked by membership (H11).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | which `gh` calls | how | `gh api` GET on `issues` (PRs included), `issues/comments`, `issues/events`, all `--paginate`; three calls, not one per ticket (scope "Issues + PRs through `gh`"; SEC-IN-09 bounded work) |
| H2 | `state` | how | the API's `open`/`closed`, and `merged` when `pull_request.merged_at` is set — GitHub prints "Merged" (schemas.md "the tracker's state name, as it prints it") |
| H3 | body text | how | kept as GitHub returns it, CRLF included; a null body is `""` (schemas.md "Verbatim means this text", "may be empty") |
| H4 | changelog | how | an allow-list of eight field-changing events; `assigned` and the rest skipped (schemas.md "field changes"; no person; 457-C1) |
| H5 | `links` | how | `{rel: commit}` for the `commit_id` of `referenced`/`closed`/`merged` events (schemas.md "links the tracker itself records: … a commit"); issue→PR text links are 470's to read |
| H6 | `since` | how | sent as the API's `since` (an updated-time superset) and filtered to created ≥ since (schema "created on or after") |
| H7 | `harvest` | how | wired for `github`; checks every ticket, rewrites each month shard whole, removes a shard no ticket falls in; `jira` exits 3 naming 469 (README "Who writes what"; R4.2) |
| H8 | exclusion gate | how | not here: exclusion.md "Where it is checked" assigns drop-on-read to 471 |
| H9 | "no write verb" | how | one spawn, `run_gh`, whose first act is `require_read_only`: exactly `gh api --method GET --paginate <allow-listed endpoint>`; AST test spells no write word (AC; SEC-IN-02) |
| H10 | tests | how | recorded synthetic pages through an injected runner, plus a faked `gh` on PATH for the spawn; never the network (D7, R2.4) |
| H11 | the shared schema test | how | `wiki_kit/ticket.py` `ticket_problems` (harvest refuses on it) + `tests/test_wiki_ticket_schema.py` parametrised over `tests/wiki_trackers.ADAPTERS`, which 469 extends; the checker's fields are read against schemas.md's table (scope; R6.7) |
| H12 | `gh` env, cwd, timeout | how | argv list, no shell, 600 s timeout, `GH_PROMPT_DISABLED=1`, cwd the temp dir, never the consumer repo (SEC-IN-02, SEC-IN-09, SEC-IN-14) |
| H13 | threat model | how | SECURITY.md "Network calls" names `wiki_kit/`; the network sweep learns to see a `gh` argv (SEC-GV-03) |
| H14 | harvest failure | how | exit 4 with the reason; nothing written (R6.5; README "fails loud") |
| H15 | `project` | how | must be `owner/name` before it reaches an endpoint (SEC-IN-01, R9.1) |
| H16 | which comments | how | the issue thread (`issues/comments`, PR conversation included); review comments on diff lines are not ticket comments; bot comments stay, since telling them apart needs an author field the schema refuses (schemas.md "No field holds a person") |
| H17 | `@mentions` in text | how | kept verbatim: they are tracker text, not a person field, and stripping would break byte-exact quotes (schemas.md "Verbatim means this text"); hiding a ticket is the exclusion gate's (471) |
| H18 | time format | how | GitHub's ISO 8601 UTC string as returned, checked by `shards.month_of` (schemas.md "Times are ISO 8601 in UTC") |
| H19 | a bad page | how | any reply that is not JSON arrays of objects, or a field of the wrong type, fails the harvest before a write (R6.5) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=3 G=1 AC=2`
`CLARIFICATION: 19 raised | 19 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/18 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K3 of the domain wiki kit, as the epic's step table states it" | K3's row in 465 | ✅ |
| R1 | Scope | "GitHub Issues + PRs through `gh`, read-only" | `wiki_kit/github.py`; H1–H6, H12, H15–H19 | ✅ |
| R2 | Scope | "into the ticket schema" | `ticket_problems`; `harvest` writes shards (H7, H11) | ✅ |
| R3 | Scope | "owns the shared schema test 469 reuses" | `tests/test_wiki_ticket_schema.py` + `ADAPTERS` (H11) | ✅ |
| AC1 | AC | "Synthetic raw pages map to the ticket schema" | recorded synthetic pages → exact tickets, all passing the checker | ✅ |
| AC2 | AC | "the adapter has no write verb" | H9 | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new modules | ✅ |
| C2 | Constraint | "no tracker write" | H9 | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | `example-org/example-repo` pages only (D7) | ✅ |

**Gap.** `harvest` is a stub; no adapter, no ticket checker. The network sweep reads Python imports and `git ls-remote`
only, so a `gh` spawn would pass unseen.

`BASELINE: red — tests/test_no_client_identifiers.py::test_no_structural_identity_marker_appears_in_any_tracked_file[a real account's home directory] (467's DISCLOSURE 3b carries a home path; fixed on this branch)`

Ran at 7aea1241 (pre-change)
```
$ .venv/bin/python -m pytest -q tests/test_wiki_kit.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_index_artifact_trust.py tests/test_doc_size_budget.py tests/test_agent_chain_budget.py tests/test_backlog_bookkeeping.py tests/test_ci_and_gate_agree.py tests/test_bytecode_invalidation.py
1 failed, 549 passed in 17.92s
```

`RULE SECTIONS: 5 applicable — 4 by change-type | 1 by recalled handle — §2 (change-type) ✅ R2.4 synthetic pages only, §3 (change-type) ✅ R3.5 the ticket document stays at schema_version 1 (no field added), §4 (change-type) ✅ R4.1 no model in the kit and R4.2 the same pages give the same bytes, §6 (recalled handle) ✅ R6.5 the reader and the argv guard fail closed, each guard seen red, §9 (change-type) ✅ SEC-IN-02/09/14 and SEC-GV-03 for the new subprocess`

## Phase 2 — design

`HANDLES: 3 recalled | 3 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-subset-reader-must-fail-closed` — traced: `github.pages` and `_text`/`_number` raise `HarvestError`;
  `test_a_reply_of_the_wrong_shape_fails_closed` plants six shapes.
- `accept-by-kind-not-reject-by-kind` — traced: `_CHANGES` and `_COMMIT_EVENTS` list what is accepted;
  `test_every_page_is_read_and_events_name_no_person` shows `assigned` and `mentioned` skipped.
- `a-closed-vocabulary-is-checked-by-membership` — traced: `ticket_problems` checks `source in SOURCES` and each list's
  exact key set; `test_the_checker_refuses_each_broken_shape` plants 17 shapes.

**Approach.** `github.py` builds three paginated GET calls, parses `--paginate`'s concatenated arrays, and maps each
issue with its comments and events to a ticket. `run_gh` is the only spawn, and its first statement is
`require_read_only`. `ticket.py` holds the one checker of the Ticket table. `harvest.py` checks every ticket, then
writes month shards through 467's `write_shard`. `cli.py` runs `harvest` for `github` and exits 4 on a tracker error.
**Rejected:** (1) one `gh` call per ticket for comments and events: N+1 calls against the rate limit; (2) GraphQL for
issue→PR links: a second query language, and 470 reads those links from PR text by `key_pattern` anyway; (3) the
ticket checker as a JSON Schema file: the 467 validator has no `array`/`items`, and widening it is not this ticket's.
**Assumptions:** `gh api --paginate` prints one JSON array per page with nothing between them (stated in `gh help api`).

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| adapter | `wiki_kit/github.py` | 469 mirrors it | R1, AC1, AC2 | 1/4 |
| ticket checker | `wiki_kit/ticket.py` | 469, 470 read tickets | R2, R3 | 2/4 |
| harvest | `wiki_kit/harvest.py` | 470 reads `tickets/` | R2 | 3/4 |
| CLI | `wiki_kit/cli.py` | `tests/test_wiki_kit.py` | R2 | 4/4 |
| proving tests | `tests/test_wiki_github.py`, `tests/test_wiki_ticket_schema.py` | — | AC1, AC2, R3 | — |
| synthetic pages | `tests/wiki_trackers.py`, `tests/fixtures/wiki/github_pages.json` | 469 adds to `ADAPTERS` | AC1, C3 | — |
| built command skipped | `tests/test_wiki_kit.py` | — | R2 | — |
| network sweep sees `gh` | `tests/test_security_standard.py` | — | C2 | — |
| threat model | `SECURITY.md`, `docs/SECURITY_STANDARD.md` | `test_security_standard.py` | C2 | — |
| GitHub mapping | `docs/wiki-standard/schemas.md` | 469, 470 | R1 | — |
| baseline fix (home path) | `docs/tasks/467_wiki-kit-skeleton.md` | R2.4 sweep | C3 | — |
| bookkeeping | `docs/tasks/468_wiki-github-adapter.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

**Rule compliance.** R1.4: files are written only through `shards.write_shard` (containment). R2.4: synthetic pages.
R4.1: no model import or id, gate-checked. R4.2: sorted lists, canonical shards. R6.5: reader and argv guard fail
closed; each guard's red run goes in Phase 3. R6.7: the checker's fields are read against schemas.md. R7.5: comments
≤ 3 lines. §9: argv list, no shell, a timeout, cwd outside the repo, the network call listed.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic (JSON mapping) | unit: `test_an_issue_maps_to_a_ticket`, `test_a_merged_pull_request_maps_to_a_ticket`, the shared schema test | synthetic (`tests/fixtures/wiki/github_pages.json`) | ✅ |
| AC2 | process boundary (subprocess argv) | unit + spawn: `test_require_read_only_refuses_every_other_argv`, `test_the_adapter_holds_no_write_verb`, `test_the_real_spawn_reads_through_a_faked_gh` | synthetic (a faked `gh` on PATH) | ✅ |
| R3 | logic | unit: `tests/test_wiki_ticket_schema.py` over `ADAPTERS` | synthetic | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_github.py` + `tests/test_wiki_ticket_schema.py` — `.venv/bin/python -m pytest -q tests/test_wiki_github.py tests/test_wiki_ticket_schema.py`.
**Regression guards:** `tests/test_wiki_kit.py`, `tests/test_security_standard.py`, `tests/test_no_client_identifiers.py`, `tests/test_index_artifact_trust.py`, `tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`.
Rollback: revert the branch. `SCOPE: M` holds.

## Phase 3 — execute

Main loop, in the worktree. **Order, disclosed:** the modules were drafted while the design table was written; Gate 2
was closed from the checker (exit 0) and the contract bound before the first commit, and nothing outside the table was
added after it.
**Sweep.** Axis 1: `git diff --name-only 7aea1241` names only rows of the change table. Axis 2: every row implemented as
approved. `ruff check .`, `ruff format --check` on the changed Python files and `mypy` on `wiki_kit` and the new tests
clean. One finding folded in as a how-decision: `test_security_standard.py` counts a test as a guard only when no
decorator skips it, so the Windows skip of the faked-`gh` tests lives in the fixture body (the suite is POSIX, AGENTS.md).

Red runs of each new guard (R6.5), each reverted after:
- the proving tests with `wiki_kit/github.py` moved aside: `2 errors` (collection; there is no adapter to import).
- SECURITY.md's `wiki_kit/` bullet removed: `test_security_md_names_every_package_that_reaches_the_network` failed.
- a planted `wiki_kit/_planted.py` holding `"POST"`: `test_the_adapter_holds_no_write_verb` failed.
- `require_read_only` removed from `run_gh`: `test_the_adapter_holds_no_write_verb` and
  `test_the_spawn_refuses_a_write_before_running_anything` failed.

## Phase 4 — review

- reviewer verdict: **REVIEWER: OFF** — waived by `--no-reviewer` (the run's args); no rule-book review ran.
- challenger (ticket-blind; given the ticket, epic 465, the standard and the diff with this file excluded):

| # | Requirement it rebuilt | Verdict |
|---|---|---|
| 1 | Issues and PRs read through `gh` | met — `wiki_kit/github.py` `READ_ONLY`, `run_gh`, `fetch_tickets` |
| 2 | read-only; no write verb | met — `require_read_only` first in `run_gh`; 8 write shapes refused; AST sweep |
| 3 | synthetic pages map to the schema | met — exact mapping of #9 and #10 against `github_pages.json` |
| 4 | the shared schema test 469 reuses | met — `tests/test_wiki_ticket_schema.py` over `ADAPTERS` |
| 5 | consistent with the Ticket table | met — the table is parsed with a floor (F4 below) |
| 6 | no person in a ticket | met — `example-user` absent from every output |
| 7 | deterministic, sorted (R4.2) | met — sorted sets; rerun byte-equal |
| 8 | no LLM or model id (R4.1) | met |
| 9 | no anchor-project data (R2.4) | met — synthetic `example-org` pages |
| 10 | harvest wiring is safe | met — every ticket checked before any write; exit 4 |
| 11 | security docs follow the new spawn | met — SECURITY.md, SEC-IN-02/09 cite real tests |

CHALLENGER VERDICT: 11 requirement(s) rebuilt | 11 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

- Findings, each taken or answered:
  - **F1 taken** (`46d8171a`): a label that is not an object was dropped silently; it now fails closed, and the
    wrong-shape test carries string labels.
  - **F2 taken in part** (`46d8171a`): only a `YYYY-MM.jsonl` shard is ever removed; another file in `tickets/` is kept
    (the stale-shard test plants one). Raising `since` still removes older months: each run is the whole truth (the
    module docstring, H7).
  - F3 answered: the 600 s timeout is the bound SEC-IN-09 asks for; an output-size cap is a pilot question (K12).
  - **F4 taken** (`46d8171a`): the Ticket table's `state` row names GitHub's `merged`.
  - F5 answered: a `referenced` event can name a commit from a fork; K5 (470) resolves each target against the repo.
  - **F6 taken** (`46d8171a`): `require_read_only` itself refuses a `.` or `..` path segment.
  - F7 answered: `require_read_only` is the guard; the AST sweep is a backstop and its red run is in Phase 3.
  - F8 answered: whether `issues/events` is windowed for old tickets is not checkable offline; DISCLOSURE names it.
- Scope reconciliation: `git diff --name-only 7aea1241` lists only approved paths.
- Measured proof: `proof.py` has no pytest preset (466 DISCLOSURE 6), so it was not run; the fails-without evidence is
  the Phase 3 red runs.
- Proving test green at head; `BASELINE` red on 467's home path, fixed on this branch, so the bar is all green.

Ran at 46d8171a
```
$ .venv/bin/python -m pytest -q tests/test_wiki_github.py tests/test_wiki_ticket_schema.py
77 passed in 0.79s
```

- Layer-match: every AC is logic-layer, proven by a unit test. No ❌.
- `Ph3/4 proven by`: G1, R1–R3, AC1–AC2, C1–C3 — `tests/test_wiki_github.py`, `tests/test_wiki_ticket_schema.py`, the gate's R4.1 row and the challenger 1–11 — 9/9.
- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.
- Reviewed at 46d8171a · reviewed files: wiki_kit/{github.py,ticket.py,harvest.py,cli.py}, tests/{test_wiki_github.py,test_wiki_ticket_schema.py,wiki_trackers.py,test_wiki_kit.py,test_security_standard.py}, tests/fixtures/wiki/github_pages.json, SECURITY.md, docs/SECURITY_STANDARD.md, docs/wiki-standard/schemas.md, docs/tasks/467_wiki-kit-skeleton.md · working doc: docs/tasks/468_wiki-github-adapter.md (exempt)

## Phase 5 — finalise

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| refine exposure-checker | mango:challenger | 56,888 |
| review, ticket-blind | mango:challenger | 91,991 |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 148,879 · top cost driver: review/challenger

### Learning loop

CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified
RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)
FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0

### Outward actions

Each one is authorised by the handover:
1. push `feat/468-wiki-github-adapter`;
2. open its PR against `feat/467-wiki-kit-skeleton` (merge after #203).

Not done (outside the handover): merge, tracker transition, any push to `main` or another ticket's branch.

DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — it ran at review: 11 rebuilt, 11 met, 0 not met, 0 can't tell.
  2. UNCHECKED AGENT CLAIMS: 1 — no command derived these values.
       - PR-EXISTS: agent-claim (unchecked)
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 <mango>/scripts/reconcile.py run .mango/run-contract-468.txt --phase post-merge --repo <the 468 worktree>
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. H16 (comments come from the issue-comments endpoint; bot comments kept) and H17 (@mentions kept verbatim in a body) were filed as want by the exposure-checker and reclassified as how on schemas.md's citations ("No field holds a person", "Verbatim means this text").
  6. Harvest does not drop hidden keys yet: the exclusion gate (drop on read) is 471's. Nothing is released before 478.
  7. The live `gh` output was never exercised: every test reads recorded synthetic pages or a faked `gh`. Whether the repo-wide `issues/events` endpoint is windowed for old tickets (challenger F8) is a K12 pilot check.
  8. The adapter's code was drafted before the Gate 2 record was written; the record was then checked by `check_lines --phase design` (exit 0) and the contract bound before any commit.
  9. The red baseline was 467's working doc carrying a home path (R2.4); this branch replaced it with `<mango>` and `<the 467 worktree>`.
  10. The Windows skip of the faked-`gh` tests sits in the fixture body, so `test_security_standard.py` counts them as guards; the suite is POSIX (AGENTS.md).
  11. Challenger findings answered, not taken: F3 (no output-size cap beyond the 600 s timeout), F5 (a `referenced` commit may come from a fork; 470 resolves targets), F7 (test-strength notes), F8 (above). F2 was taken in part: raising `since` still removes older months, by H7.
  12. `proof.py` was not run: it has no pytest preset (as 466 DISCLOSURE 6).
  13. The ledger row names PR #204, the next free number when it was written; checked after the PR opened.
  14. GATE GREEN at e4f0e53f — all 26 checks passed, 0 skipped (WSL2). The first run was red on mypy over `onboarding_llm/` only: the env had been synced with `--all-extras`, which installs `anthropic`, while CI syncs `--extra dev`. Re-synced to match CI; no code changed.
  15. PR #204 opened against `feat/467-wiki-kit-skeleton`; the ledger's #204 checked. RECONCILE at close (run after the push): `conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge`. TREE-COMPARISON waits for the post-merge run (3b).
