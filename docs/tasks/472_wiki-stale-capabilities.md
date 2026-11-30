---
id: 472
slug: wiki-stale-capabilities
title: "Wiki stale flags and capabilities.toml"
phase: 2
milestone: "Domain wiki kit"
status: todo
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
- **Current phase:** design (Phase 2) — Gate 2 closed, contract bound; plan stage ends here
- **Next action:** `autorun 472 --resume` runs execute → review → finalise
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 472 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 472 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/472-wiki-stale-capabilities` from `feat/470-wiki-anchor-trust@2f55ee3f`, in a worktree. Contract
  `.mango/run-contract-472.txt`; RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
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

`BASELINE: green — 654 passed (tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_wiki_anchor.py tests/test_symbol_changed_since.py tests/test_index_artifact_trust.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py)`

Ran at 2f55ee3f2e71b2d937e9eaf32504317d972cb26e (pre-change)
```
$ .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_wiki_anchor.py tests/test_symbol_changed_since.py tests/test_index_artifact_trust.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py
654 passed in 80.13s (0:01:20)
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
