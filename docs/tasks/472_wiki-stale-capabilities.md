---
id: 472
slug: wiki-stale-capabilities
title: "Wiki stale flags and capabilities.toml"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [470]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K7a** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K7a of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Strong/weak stale flags from fingerprints (384); the `capabilities.toml` writer.

## Acceptance criteria

A fixture edit flips the strong/weak flag as the spec states; `capabilities.toml` is written deterministically.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-11-30
- **Current phase:** finalise (Phase 5) — review clean, GATE GREEN at `ab705d60`, finalise check exit 0
- **Next action:** maintainer reviews the PR; after merge run RECONCILE post-merge (DISCLOSURE 3b)
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 472 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 472 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/472-wiki-stale-capabilities` from `main@be0e980b` (rebuilt after 470 and 471 merged), in a worktree. Contract
  `.mango/run-contract-472.txt`; RECONCILE t0 (re-run on `main`): `4 declared | 4 re-run | 0 holding | 4 BROKEN | 0 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).

## Phase 0 — refine

`PREMISE: 8 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 19 unresolved surfaced | 0 want-decision asked | 19 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K7a, D1–D7), `docs/wiki-standard/pages.md`
("Stale pages"), `docs/wiki-standard/README.md` (layout: `snapshots/<sha>.json`, `capabilities.toml`),
`docs/wiki-standard/schemas.md` (Fragment), `code-atlas query --snapshot-symbols` / `--changed-since` (384,
`code_atlas/symbol_changes.py`), `wiki_kit/graph.py` (470, the one graph spawn), `wiki_kit/cli.py` (`stale` listed,
not built), `code_atlas/containment.py` (the safe writer). To be created: `wiki_kit/stale.py`, the proving test.

`RECALL: 3 claim(s) surfaced | 0 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle: `a-subset-reader-must-fail-closed` (R6.5) — the verdict reader and the page parser refuse a shape they
do not expect (H7, H16); `a-closed-vocabulary-is-checked-by-membership` (421) — every 384 verdict status is checked
by membership (H9, H10); `area:body_hash` (437-C1) — a fingerprint is tested through a real adapter's spans, never a
hand-typed hash (H18).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | which pages | how | every `pages/*.md` under `paths.knowledge_dir`, in name order (README layout) |
| H2 | the page's base | how | front matter between `---` lines; `module:` and `revision:` (a full object id) are required, else the run fails naming the page (pages.md "One page per module") |
| H3 | what a section is | how | an ATX heading line outside a fence, up to the next heading; text before the first heading is section zero, flagged after the front matter (pages.md "flags its section") |
| H4 | cited files | how | every `path:line` / `path:start-end` in a section, outside fenced bodies and link URLs (pages.md rules 1 and 3) |
| H5 | cited tickets | how | a link whose text matches `tracker.key_pattern` (group 1, else the whole match — the `id` rule); no ticket shard is read (pages.md rule 1; README Config) |
| H6 | cited symbols | how | the `anchors` of every fragment whose `ticket` the section cites and whose `module` is the page's; an anchor that is a file in the base snapshot is a cited file, any other a cited qname (schemas.md Fragment; pages.md "whose fragment backs it") |
| H7 | the base fingerprints | how | `snapshots/<revision>.json`; absent → the run fails naming the page (README layout "one per page revision"; R6.5) |
| H8 | how a change is judged | how | `code-atlas query --changed-since=<snapshot> --qname=… --path=…`, one spawn per page revision, through `graph.py`'s one `subprocess.run` (README "fingerprints through `--changed-since` (384)"; 470 H10; SEC-IN-02) |
| H9 | strong | how | a cited qname answers `body_changed`, `signature_changed` or `removed` (pages.md "a cited symbol whose body changed"; 384's vocabulary) |
| H10 | weak | how | no strong, and a cited path answers anything but `unchanged`, or a cited qname answers `moved`, `unknown` or `unknown_at_base` — an unknown is never read as unchanged (pages.md weak; R5.6) |
| H11 | the flag on the page | how | one line `> **Stale (strong)** since `<rev12>`: …` (or weak) naming what changed, after the section's heading and a blank line; every earlier flag line is removed first, no flag writes no line, other text untouched (pages.md "the text is not rewritten") |
| H12 | where snapshots come from | how | `stale` writes `snapshots/<graph revision>.json` when absent, read from `--snapshot-symbols -` and written through `containment.safe_write`; a snapshot whose `drifted` is not empty is not written, and the run says so (README layout; 384 `drifted`; `test_only_the_safe_writer_writes_files`) |
| H13 | which graph | how | refused unless `get_index_status` says `current`, as `anchor` does (470 H1, `anchor._revision`) |
| H14 | `capabilities.toml` | how | `schema_version = 1`, the graph `revision`, then one `[[capability]]` per page by name: `name`, `page`, `revision`, `stale` (`none`/`weak`/`strong`), `paths`, `symbols`, `strong`, `weak` — the `[[capability]]` `name`/`paths` shape `code_atlas/onboarding/capabilities.py` already reads (README "what the wiki covers") |
| H15 | writing TOML | how | by hand: strings JSON-escaped (valid TOML basic strings), arrays sorted; the test reads it back with `tomllib` (R4.2; stdlib has no TOML writer) |
| H16 | failure | how | exit 6 `STALE_FAILED` naming the cause; every page is judged before any write, so a failure writes nothing (R6.5; 470 H14) |
| H17 | exclusion | how | `stale` writes no ticket id or count; an excluded ticket's fragment is 471's drop and 473's lint (exclusion.md "Where it is checked") |
| H18 | fixtures | how | a synthetic git repo built through the real Python adapter, snapshot taken at the page revision, then edited, committed and rebuilt (`tests/test_symbol_changed_since.py` pattern; D7, R2.4; recalled `area:body_hash`) |
| H19 | no pages | how | `capabilities.toml` holds the header alone; the run exits 0 (R4.2) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=2 G=1 AC=2`
`CLARIFICATION: 19 raised | 19 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/9 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K7a of the domain wiki kit, as the epic's step table states it" | K7a's row in 465 | ✅ |
| R1 | Scope | "Strong/weak stale flags from fingerprints (384)" | `stale` reads pages, fragments and snapshots and writes the flags (H1–H13) | ✅ |
| R2 | Scope | "the `capabilities.toml` writer" | H14, H15, H19 | ✅ |
| AC1 | AC | "A fixture edit flips the strong/weak flag as the spec states" | a cited body edit → strong; an uncited symbol edited in a cited file → weak; a comment-only edit → none | ✅ |
| AC2 | AC | "`capabilities.toml` is written deterministically" | a rerun gives the same bytes, and `tomllib` reads it | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new module | ✅ |
| C2 | Constraint | "no tracker write" | `stale` reads local files and the graph only | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic repo, pages and fragments (D7) | ✅ |

**Gap.** `stale` exits 3 ("not built yet"); `graph.py` spawns only `--batch`; no kit code reads a page or writes a
snapshot or `capabilities.toml`.

`BASELINE: green — 699 passed (tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_symbol_changed_since.py tests/test_index_artifact_trust.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py)`

Re-captured on the rebuilt base (first taken at `2f55ee3f`, 654 passed, before 471 merged; `test_wiki_records.py` added).

Ran at be0e980b13063bd13b89e51668d06074d4433c35 (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_symbol_changed_since.py tests/test_index_artifact_trust.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py
699 passed in 141.34s (0:02:21)
```

`RULE SECTIONS: 6 applicable — 5 by change-type | 1 by recalled handle — §1 (change-type) ✅ R1.8 one graph spawn shared by batch and fingerprint reads, §2 (change-type) ✅ R2.4 synthetic repo, pages and fragments only, §3 (change-type) ✅ R3.5 capabilities.toml carries schema_version 1 and no record kind changes, §4 (change-type) ✅ R4.1 no model in the kit and R4.2 a rerun gives the same bytes, §6 (recalled handle) ✅ R6.5 the page parser and verdict reader fail closed, each guard seen red, §9 (change-type) ✅ SEC-IN-02 argv lists with `--flag=value`, no shell, and every write through the safe writer`

## Phase 2 — design

`HANDLES: 3 recalled | 3 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-subset-reader-must-fail-closed` — traced: `grep -c "raise AnchorError" wiki_kit/graph.py` → 6 sites; the verdict
  reader follows them, and the proving test plants a page with no front matter, a missing snapshot and a bad reply.
- `a-closed-vocabulary-is-checked-by-membership` — traced: `grep -n "^[A-Z_]* = \"" code_atlas/symbol_changes.py` → 8
  lines, the snapshot format and 7 statuses; `stale.py` holds that set and refuses any other status (`test_an_unknown_verdict_status_fails_closed`).
- `area:body_hash` — traced: `grep -n "full_build" tests/test_symbol_changed_since.py` → the real-adapter build; the
  proving test builds the same way, so `body_hash` comes from the Python adapter's own spans.

**Approach.** `stale.py` checks the graph is `current` (H13), writes the current revision's snapshot when absent
(H12), reads every page (H1–H3), its citations (H4, H5) and the fragments behind them (H6), asks `--changed-since`
once per page revision (H7, H8), sets each section's flag (H9, H10), then writes every page's flag lines (H11) and
`capabilities.toml` (H14, H15). `graph.py` moves its one `subprocess.run` into a shared `_spawn` that `ask`,
`snapshot_symbols` and `changed_since` call; exit 3 from `--changed-since` is an answer, not a failure. `cli.py`
runs `stale`, exit 6. **Rejected:** (1) `git diff --name-only` for a changed file: a comment-only edit would flag weak,
and the scope says fingerprints; a path's 384 verdicts answer it; (2) a page's `path:line` read as the symbol whose
span holds it: a snapshot holds no spans, and today's spans are not the page revision's; (3) a stale key in the page
front matter: pages.md fixes the front matter's keys, and `capabilities.toml` carries the page's state.
**Assumptions:** a page's cited names fit one argv (no chunking); a fragment shard read is `shards.read_shard`.

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| stale flags + capabilities writer | `wiki_kit/stale.py` | 474, 475 read the flags | R1, R2, AC1, AC2 | 1/3 |
| one spawn, two new reads | `wiki_kit/graph.py` | `anchor.py`; `test_wiki_github.py` pins one `subprocess.run` here | R1 | 2/3 |
| CLI | `wiki_kit/cli.py` | `tests/test_wiki_kit.py` (`COMMANDS - BUILT`) | R1, R2 | 3/3 |
| proving test | `tests/test_wiki_stale.py` | — | AC1, AC2, R1, R2 | — |
| the stale reading | `docs/wiki-standard/pages.md`, `docs/wiki-standard/README.md` | 474, 475, 477 | R1, R2 | — |
| bookkeeping | `docs/tasks/472_wiki-stale-capabilities.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

**Rule compliance.** R1.4: the kit reads the graph through the query CLI, never SQLite. R1.8: one graph spawn. R2.4:
synthetic fixtures. R4.1: no model, gate-checked. R4.2: sorted lists, rerun byte-equal. R6.5: every reader fails
closed; each guard's red run goes in Phase 3. R7.5: comments ≤ 3 lines. §9: argv lists with `--flag=value`, no shell,
a timeout; pages, snapshots and `capabilities.toml` through `containment.safe_write`.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic + process boundary (the query spawn) | integration: `test_a_cited_body_edit_flags_strong`, `test_an_uncited_edit_in_a_cited_file_flags_weak`, `test_a_comment_only_edit_flags_nothing`, `test_a_flag_clears_when_the_body_returns` | synthetic (git repo in `tmp_path`, built through the Python adapter) | ✅ |
| AC2 | logic | unit + integration: `test_a_rerun_gives_the_same_bytes`, `test_capabilities_toml_reads_back` | synthetic | ✅ |
| R1 | process boundary (subprocess) | integration: `test_an_unknown_verdict_status_fails_closed`, `test_a_page_without_its_snapshot_fails`, `test_a_stale_graph_is_refused` | synthetic | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_stale.py` — `.venv/bin/python -m pytest -q tests/test_wiki_stale.py`.
**Regression guards:** `tests/test_wiki_kit.py`, `tests/test_wiki_anchor.py`, `tests/test_wiki_github.py`,
`tests/test_wiki_standard.py`, `tests/test_index_artifact_trust.py`, `tests/test_security_standard.py`,
`tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`.
Rollback: revert the branch. `SCOPE: M` holds.

## Phase 3 — execute

`implementer` not dispatched; main loop implemented. Commits: `0b61cadd` `stale.py`, `graph.py`, `cli.py` and the
proving test; `d23e297b` the standard; `d0eac344` the anchors-directory guard (deviation 4); `ab705d60` review fixes.

**Sweep.** Axis 1: `git diff --name-only be0e980b HEAD` names the change-table files plus `tests/test_wiki_anchor.py`
(deviation 4). `ruff check` and `ruff format --check` clean on the touched files; `mypy` 136 source files clean.
Axis 2: every approach bullet implemented as approved, with these deviations, surfaced to review:

1. **Drift from 471 (merged after Gate 2).** Exit 6 is now 471's `EXCLUSION_FAILED` and 7 `RECORDS_FAILED`, so
   `stale` fails with exit **8** `STALE_FAILED`; `stale` runs 471's purge first and drops a hidden ticket's
   fragments on read, as every writing command does. Branch rebuilt on `main@be0e980b`; contract re-written there.
2. A page at the graph's own revision is judged with no spawn: nothing changed since, so every section is `none`.
   This lets the current snapshot be written after the pages, keeping "a failure writes nothing" (H16).
3. A cited path for which 384 answers no verdict (no symbol in it, then or now: a doc file) flags nothing; a path
   whose symbols were removed answers `removed` and flags weak.
4. `tests/test_wiki_anchor.py::test_only_anchor_writes_anchors` read every `"anchors"` constant as the directory;
   a fragment's `anchors` field read with `row.get(...)` is now skipped. Seen red with `Path("w") / "anchors"`
   planted in `stale.py`.
5. `capabilities.toml` `strong` / `weak` list the qnames behind each flag; the page's flag line names each with
   its 384 status.

Fails-without: the proving test against the base `wiki_kit/` (no `stale.py`).

Ran at be0e980b13063bd13b89e51668d06074d4433c35 (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_stale.py
ERROR tests/test_wiki_stale.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.13s
```

Red runs of each guard (R6.5), each mutation in `wiki_kit/stale.py` reverted after: status and subject membership
removed → `test_an_unknown_verdict_status_fails_closed`; strong set emptied → `test_a_cited_body_edit_flags_strong`.
The page-shape, snapshot, fragment and stale-graph guards each have their parametrized red case in the proving test.

## Phase 4 — review

- reviewer verdict: **REVIEWER: OFF** — waived by `--no-reviewer` (the run's args); no rule-book review ran.
- **CHALLENGER: ON** — ticket-blind; given the raw ticket, epic 465, the standard and the diff with this file excluded.

| # | Requirement it rebuilt | Verdict |
|---|---|---|
| 1 | flags from 384 fingerprints against the snapshot at the page's revision | met — `wiki_kit/stale.py` `stale`, `graph.changed_since` |
| 2 | strong when a cited symbol's body changed | met — `_STRONG`, `_judge` |
| 3 | weak when a cited file changed with no strong, or a symbol moved or is unknown | met — `_WEAK`, `_judge`; exit 3 read as an answer |
| 4 | a fixture edit flips the flag as the spec states | met — `tests/test_wiki_stale.py` |
| 5 | the flag is written on the page, the text is not rewritten; a rerun replaces it | met — `_strip_flags`, `_flagged` |
| 6 | `capabilities.toml` deterministic | met — `capabilities_toml`, sorted arrays |
| 7 | fail closed | met on re-judgment at `ab705d60` (round 1: can't tell, write phase not atomic) |
| 8 | hidden tickets excluded | met — `read_fragments` drops hidden rows; `cli._purged` |
| 9 | no LLM, no tracker write, no anchor-project data, argv with no shell | met — `graph._spawn` |
| 10 | `stale` in the CLI with its own exit code | met — `cli.STALE_FAILED = 8` |

CHALLENGER VERDICT: 10 requirement(s) rebuilt | 10 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

- Findings, each taken or answered (fixes in `ab705d60`):
  - **F1 taken in part:** every page's text and `capabilities.toml` are computed before the first write, and the
    page text is no longer re-read at write time. An I/O failure between two file writes can still leave a partial
    set; no multi-file write in the kit is atomic, and a rerun converges. Resumed on row 7: met, residual accepted (DISCLOSURE).
  - **F2 taken:** a fragment anchor that git holds as a file at the page's revision is a cited file even with no
    symbol in it; `test_an_anchor_on_a_file_without_symbols_is_a_cited_file`, seen red without the git check.
  - **F8 taken:** two pages for one module fail the run (`test_two_pages_for_one_module_fail`); README says page-file order.
  - **F4, F7 taken:** a fragment with no id fails as `StaleError`; a NUL byte in an argument fails as `AnchorError`.
  - F3 answered: `stale` refuses a graph that is not `current`, so an unindexed edit cannot reach a page at the
    graph's revision. F5: only `YYYY-MM` shards are fragments, as the standard lays out. F6: a cleared flag leaves the
    heading's blank line, stable on rerun. F7 (argv size): the design's recorded assumption, no chunking.
  - F9 answered: strong includes signature change and removal, weak includes moved and unknown — Gate 2's H9/H10,
    cited to 384's vocabulary and R5.6; pages.md now states it. A human may still want it narrower (DISCLOSURE).
- Scope reconciliation: the change table plus `tests/test_wiki_anchor.py` (Phase 3 deviation 4). Deviations 1–5
  implement the approved bullets on the drifted base; accepted.
- Measured proof: no `PROTOCOL: v0.2` line, so `proof.py` was not run; fails-without is the Phase 3 red runs.
- `Ph3/4 proven by`: G1, R1–R2, AC1–AC2, C1–C3 — `tests/test_wiki_stale.py`, the kit's R4.1 sweep, challenger
  rows 1–10 — 8/8.
- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.

Ran at ab705d60447eb1858d089e81b27a39f1da4dff42
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_stale.py tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_github.py tests/test_wiki_records.py tests/test_wiki_standard.py tests/test_index_artifact_trust.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py
376 passed in 251.94s (0:04:11)
$ scripts/gate.sh
26 passed · 0 failed · 0 skipped
GATE GREEN — all 26 checks passed
```

- Reviewed at ab705d60447eb1858d089e81b27a39f1da4dff42 · reviewed files: wiki_kit/{stale.py,graph.py,cli.py}, tests/{test_wiki_stale.py,test_wiki_anchor.py}, docs/wiki-standard/{pages.md,README.md} · working doc: docs/tasks/472_wiki-stale-capabilities.md (exempt)

## Phase 5 — finalise

### DISCLOSURE

1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review ran; nobody sought a rule-book finding.
1b. CHALLENGER: ON — ran: round 1 (10 rebuilt, 9 met, 1 can't tell), resumed on row 7 after `ab705d60` → met.
2. UNCHECKED AGENT CLAIMS: 1 — `PR-EXISTS` (no PR at t0); RECONCILE at close runs its check.
3. BUDGET: call-count ceiling unknown (no ledger history for this tier). No degradation taken.
3b. POST-MERGE: `TREE-COMPARISON` is not verified by this run. After merging: `git fetch origin`, then
    `reconcile.py run .mango/run-contract-472.txt --phase post-merge --repo .`.
4. This list is the one artifact nothing can check; every line below is the agent's own.
5. The branch was rebuilt on `main@be0e980b` after Gate 2; the contract was re-written and re-bound there, the
   baseline re-captured (699 passed). The Gate-2 design was written against 470's tip: exit 6 became 8 (deviation 1).
6. Strong includes signature change and removal, weak includes moved and unknown (H9/H10, 384's vocabulary);
   pages.md now says so. The challenger flagged it as spec drift for a human to confirm (F9).
7. An I/O failure between two file writes can leave a partial set of pages; a rerun converges. Accepted by the
   challenger, not a human.
8. A page at the graph's own revision is judged without a spawn (deviation 2); a cited path 384 answers nothing
   for flags nothing (deviation 3). A large page set is one argv, no chunking (design assumption; F7).
9. `tests/test_wiki_anchor.py` was edited outside the change table (deviation 4), its guard seen red after.
10. Execute ran in the main loop, not through an implementer: no second agent wrote it.
11. Plan-stage spend (refine, analysis, design, run by an earlier runner) is not in this ledger: unmeasured here.
12. `proof.py` not run: the doc carries no `PROTOCOL: v0.2`. Docker was not run; the host gate runs every adapter.
13. The bookkeeping commit (BACKLOG row out, ledger row in, frontmatter `done`, the PR link) lands after the PR
    opens; the gate ran at `ab705d60`, before it.
14. Outward actions: push + PR only; no tracker transition, no merge.
15. `docs/LESSONS.md` is deferred (`--defer`): the lesson below is a deferred block, not written.

### Durable lesson

Yes: a 384 snapshot lists files that hold symbols, so "is this anchor a file?" read from the snapshot calls a doc
or config file a symbol, which then answers `unknown_at_base` and flags weak forever (challenger F2).

```deferred docs/LESSONS.md
### 472-C1 — a symbol snapshot's file set is not the repo's file set

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.symbol_changes.snapshot`
- status: proposed · seen: 472
- evidence: a fragment anchored on `docs/guide.md` was read as a qname (no symbol in it, so not in the snapshot)
  and flagged weak on every run; `wiki_kit/stale._a_file_at` now asks git at the page revision.
  `tests/test_wiki_stale.py::test_an_anchor_on_a_file_without_symbols_is_a_cited_file`.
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
| review, ticket-blind (round 1 + resumed on row 7) | mango:challenger | 98,655 |
| plan stage (refine, analysis, design) | — | unmeasured (an earlier runner's dispatches, not reported to this run) |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 98,655 · top cost driver: review/challenger

### Outward actions

1. push `feat/472-wiki-stale-capabilities` — authorised by the handover.
2. open the PR against `main` — authorised by the handover.
3. push the bookkeeping commit on the same branch (PR link in the ledger) — rides action 1's authorisation.
4. tracker comment / transition — not authorised; none taken.

Revert: close the PR, or revert its squash commit; the branch holds nothing else.

### RECONCILE at close

`RECONCILE close: 4 declared | 3 re-run | 2 holding | 1 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge`
— PR-EXISTS holding (#209 open); LOCAL-HEAD-PUSHED holding; TREE-COMPARISON pending merge;
PROVING-TEST-GREEN BROKEN: the harness's 120 s cap killed the run (the proving test takes ~100 s on a loaded host).
Re-run by hand at `fc54da9f`, outside the harness: `21 passed in 98.13s`. That is the agent's run, not the harness's.
