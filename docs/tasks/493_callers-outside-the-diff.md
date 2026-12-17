---
id: 493
slug: callers-outside-the-diff
title: "0.15 child 2: callers outside the diff — RESOLVED becomes a finding, anything else not_seen"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: [492]
---

> Child 2 of epic [484](484_factory-structural-sensor.md)'s 0.15 step. Base and head come from
> [`design/review-change.md`](../design/review-change.md) row 2 (488). The input is 492's changed-symbol set.

## Goal

For each symbol a change removed or changed, judge the RESOLVED callers it had at base. A caller
that still exists at head and sits outside the diff is a finding: the change reached code the author
did not touch. Every symbol that cannot be judged that way answers `not_seen`, with a reason. It never
answers "ok".

## Why

- 492 lists what changed, each row with the callers it had at base (`callers_base`). Nothing yet
  says which of those callers the change left behind. A caller outside the diff is where a removed or
  re-signed symbol breaks code nobody re-read.
- 484 blocks only on RESOLVED (R5.6). An empty or HEURISTIC-only answer must read as "not seen",
  never as "no impact". pydantic carries 5,168 RESOLVED call sites of 79,577 edges (488), so on many
  repos `not_seen` will be the common answer, and it has to be honest.

## Scope / Deliverables

1. From 492's verdicts (statuses `removed`, `moved`, `signature_changed`, `body_changed`): each base
   caller is checked against head.
   - The caller's qname must still resolve in the live index.
   - Its file must be outside the diff (the changed and drifted paths 492 used).
   - Both true → a finding row carrying the symbol, its status, and the caller's qname, file and line.
2. `not_seen` rows, each with a reason from a closed set:
   - the base is a `/1` snapshot, so it carries no callers;
   - the symbol had no RESOLVED caller at base;
   - every caller is gone at head, or sits inside the diff.
   One row per symbol; never silent.
3. Expose it beside 492's whole-diff form in `code-atlas query`, without a new MCP tool. The tool is
   child 5.

## Acceptance criteria

- On a fixture repo with two commits, a removed function with a RESOLVED caller in an untouched file
  gives one finding naming that caller. The same caller edited in the same change gives no finding,
  and the symbol reads `not_seen` with its reason. Two runs give the same rows (R4.2).
- A symbol whose only base caller was HEURISTIC, and a `/1` base, each read `not_seen` with a
  distinct reason. Neither is a finding, and neither is an empty pass.
- A caller deleted at head is not reported as a finding.

## Constraint

- `contract_version` stays 21; no store change (R1.4); no language branch (R1.1); comments ≤ 3 lines (R7.5).
- Block only on RESOLVED; an empty answer never passes as "ok" (R5.6).
- The stamp, the JSON schema and the exit codes are child 4's. This ticket adds no schema version.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-17
- **Current phase:** analysis
- **Next action:** record the baseline, then fill Phase 1
- **Blocked on:** —
- Gate 0: cleared — j = 0
- **KEY:** 493 · **work_doc_mode:** embed · Run mode: `/mango:orchestrate` → `/mango:autorun 493 --until g2 --no-reviewer` (attended) —
  `REVIEWER: OFF` (waived by `--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · DEFER `docs/LESSONS.md`.
- Branch `feat/493-callers-outside-the-diff` from `main@c1ec9a90`. Contract `.mango/run-contract-493.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 5 claim(s) surfaced | 1 by symbol | 4 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 9 unresolved surfaced | 0 want-decision asked | 9 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: 492's verdict statuses (`code_atlas/symbol_changes.py:28-35`), `callers_base`
(`attach_callers`, `symbol_changes.py:161-181`), the `/1` / `/2` formats (`:21-23`), the whole-diff form and its
paths (`code_atlas/query.py:364-376`), `code-atlas query` (`query.py`), `design/review-change.md` row 2, epic 484.

By symbol: `symbol:code_atlas.symbol_changes.snapshot` (472-C1) — a snapshot's file set is not the repo's file set.
By handle: `a-closed-vocabulary-is-checked-by-membership` (421-C1) — the `not_seen` reasons are a closed set;
`an-unprobed-row-is-an-unknown-not-a-pass` (489-C1) — `not_seen` is an unknown, never a pass;
`a-coarse-key-written-per-row-repeats-on-merge` (492-C1) — callers are keyed by qname and twins share them;
`an-absent-reason-is-ok` (396-C1) — a judged symbol with no finding must still carry its reason.

The exposure-checker (1 ticket-blind dispatch) raised 4 decisions: X1 and X2 it called the user's, X3 and X4
settled. Each re-entered classification: all four resolve by citation from the ticket text (tie-breaker (b)) —
H6, H7, H3, H8 below. None is an acceptance bar the ACs leave open: the ACs name the fixture, the reasons and
the cases; X1 and X2 ask about modes and statuses the ticket's own scope lines exclude.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | where a finding is reported | how | on the whole-diff verdict line of the changed symbol, as `callers_outside_diff: [[qname, file, line], …]` — the line already carries the symbol and its status, and a site keeps 492's `[source_qname, file, line]` shape (`symbol_changes.py:145-158`); the JSON schema is child 4's (ticket *Constraint*, line 3) |
| H2 | the `not_seen` reason names | how | `snapshot_has_no_callers` (reused, `symbol_changes.py:175`), `no_resolved_caller_at_base`, `every_caller_gone_or_in_diff` — one per bullet of *Scope* 2, a closed set checked by membership (421-C1) |
| H3 | a HEURISTIC-only caller vs no caller at all | how | one reason, `no_resolved_caller_at_base`: *Scope* 2 bullet 2 names it so, and the `/2` snapshot carries RESOLVED sites only (`symbol_changes.py:153`). AC2's "distinct reason" is HEURISTIC-only vs a `/1` base, and those differ |
| H4 | which line a finding names | how | the base line from the snapshot: a caller whose file is outside the diff has the same bytes at head (`gitutil.changed_between` lists every differing path, `gitutil.py:331-341`), so base and head lines agree |
| H5 | "still resolves in the live index" | how | the caller's qname has a node in the live index, read in one batched `nodes_by_qualified_names` call through `GraphStore` (*Scope* 1 bullet 1; R1.4, no store change) |
| H6 | (X1) runs with `--qname` / `--path` | how | out of scope: the diff is "the changed and drifted paths 492 used" (*Scope* 1 bullet 2), which exist only in the whole-diff form (`query.py:364-376`), and *Scope* 3 places it "beside 492's whole-diff form" |
| H7 | (X2) `unknown`, `unchanged`, `unknown_at_base` verdicts | how | not judged: *Scope* 1 lists exactly `removed`, `moved`, `signature_changed`, `body_changed`, and *Scope* 2's closed set has no reason for another status. An `unknown` line already answers `unknown` with its own reason (`symbol_changes.py:230-297`), never "ok" (R5.6) |
| H8 | (X4) does a finding move the exit code | how | no: exit codes are child 4's (ticket *Constraint*, line 3); the whole-diff form already exits `NOT_HELD` on any changed symbol (`query.py:393-394`) |
| H9 | the agent brief and skills | how | untouched: no new flag (H1), and the MCP tool and its teaching are child 5 (*Scope* 3); `docs/design/impact-and-claims.md` (tier 2) documents the keys beside `callers_base` (R7.6) |

**Exposure-checker:** 4 found — X1 → H6, X2 → H7, X3 → H3, X4 → H8; all how-decisions with a citation.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-17 | 493 opened as 484's 0.15 child 2; ticket file and BACKLOG row committed first on the branch | agent, on the maintainer's handover |
| 2026-12-17 | Gate 0: 0 want-decisions; X1/X2 resolved from *Scope* 1–3 | agent (cited) |

## Phase 1 — analysis

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 5 claim(s) surfaced | 1 by symbol | 4 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)

`STRUCTURE: native` · working doc embedded below the separator (`work_doc_mode: embed`).

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=4 R=3 G=1 AC=3`

`CLARIFICATION: 9 raised | 9 self-resolved (cited) | 0 for human decision`

Self-resolved: H1–H9 in Phase 0, each with its citation. For human decision: none.

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "A caller that still exists at head and sits outside the diff is a finding … Every symbol that cannot be judged that way answers `not_seen`, with a reason. It never answers 'ok'" | each changed symbol's line carries either findings or a `not_seen` reason, never neither | `symbol_changes.py:161-181` (today only `callers_base`) | in scope |
| R1 | Scope 1 | "each base caller is checked against head … qname must still resolve in the live index … file must be outside the diff (the changed and drifted paths 492 used) … Both true → a finding row" | for `removed` / `moved` / `signature_changed` / `body_changed`: site kept iff its qname has a live node and its base file ∉ changed ∪ drifted | `query.py:364-376` (the paths); `store.py:2302` (`nodes_by_qualified_names`) | in scope |
| R2 | Scope 2 | "`not_seen` rows, each with a reason from a closed set … One row per symbol; never silent" | `snapshot_has_no_callers` · `no_resolved_caller_at_base` · `every_caller_gone_or_in_diff` (H2), one per judged symbol with no finding | `symbol_changes.py:175` | in scope |
| R3 | Scope 3 | "Expose it beside 492's whole-diff form in `code-atlas query`, without a new MCP tool" | the whole-diff verdict lines gain the keys; no flag, no tool, subject modes unchanged (H1, H6, H9) | `query.py:348-396` | in scope |
| AC1 | AC | "a removed function with a RESOLVED caller in an untouched file gives one finding naming that caller. The same caller edited in the same change gives no finding, and the symbol reads `not_seen` with its reason. Two runs give the same rows" | integration: real git repo + Python adapter; case A untouched caller → 1 finding; case B caller's file edited → `every_caller_gone_or_in_diff`; two runs equal | spike below: a cross-module import call is RESOLVED in `/2` | in scope |
| AC2 | AC | "A symbol whose only base caller was HEURISTIC, and a `/1` base, each read `not_seen` with a distinct reason. Neither is a finding, and neither is an empty pass" | HEURISTIC-only → `no_resolved_caller_at_base`; `/1` → `snapshot_has_no_callers`; no `callers_outside_diff` on either | spike below: `x.lone()` is not carried | in scope |
| AC3 | AC | "A caller deleted at head is not reported as a finding" | caller's file deleted at head → no finding, `every_caller_gone_or_in_diff`; a unit case with a site whose qname has no live node and a file outside the diff proves the resolve check on its own | `store.py:2302` | in scope |
| C1 | Constraint | "`contract_version` stays 21; no store change (R1.4); no language branch (R1.1); comments ≤ 3 lines (R7.5)" | no `contract.py` / `store.py` edit; `test_core_is_language_agnostic.py` + `test_sql_confinement.py` run | R1.1, R1.4, R7.5 | in scope |
| C2 | Constraint | "Block only on RESOLVED; an empty answer never passes as 'ok' (R5.6)" | findings come only from `/2` RESOLVED sites; every judged symbol carries findings or a reason | R5.6 (`ENGINEERING_RULES.md:161`) | in scope |
| C3 | Constraint | "The stamp, the JSON schema and the exit codes are child 4's. This ticket adds no schema version" | no stamp, no schema constant, exit codes unchanged (H8) | `query.py:393-394` | in scope |
| C4 | Rulebook (R7.2, R7.6) | "record the task's token spend" | task frontmatter, BACKLOG row, TOKEN_LEDGER row; `impact-and-claims.md` documents the keys | R7.2 | in scope |

### AC validation

| AC | Stated value | Computed / falsifiable form | Verdict |
|---|---|---|---|
| AC1 | one finding; no finding + reason when edited; two runs equal | `callers_outside_diff == [[caller_qname, file, line]]`; edited case `not_seen == "every_caller_gone_or_in_diff"` and no key; `run1 == run2` | falsifiable |
| AC2 | distinct reasons, no finding, no empty pass | the two `not_seen` values differ and are members of the closed set; `callers_outside_diff` absent on both | falsifiable |
| AC3 | a deleted caller is no finding | the deleted caller's qname appears in no `callers_outside_diff` | falsifiable |

No stated value mismatches a computed one. No uncodified standard was applied.

### Inventory

"Every symbol that cannot be judged … answers `not_seen`" and "each base caller is checked" run over the four judged
statuses — **N = 4** (*Scope* 1): 1. `removed` · 2. `moved` · 3. `signature_changed` · 4. `body_changed`. Review
confirms each by a row of the proving test, not by a total.

| # | Item | Ph3/4 proven by | Status |
|---|---|---|---|
| 1 | `removed` | — | — |
| 2 | `moved` | — | — |
| 3 | `signature_changed` | — | — |
| 4 | `body_changed` | — | — |

### Gap analysis (enhancement)

- Today a whole-diff line carries `callers_base` (`symbol_changes.py:161-181`) and nothing judges it against head.
- The diff set exists only inside `_changed_since`'s whole-diff branch (`query.py:364-376`); it must reach the judge.
- The live-index check needs a batched qname read; `GraphStore.nodes_by_qualified_names` (`store.py:2302`) already batches,
  so no store change.

Spike (scratch file outside the repo, real Python adapter, real build): a call through `from src.lib import target` is
carried RESOLVED, and `x.lone()` on an untyped receiver is not.

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider -s --rootdir=. <scratch>/spike_493.py
{'src.lib.target': [['src.use.caller', 'src/use.py', 5]]}
.
1 passed in 35.46s
Ran at ded09db54cda82ee1af29ba3829c3903b9e94708 (pre-change)
```

code graph: find_callers code_atlas.symbol_changes.attach_callers — `relation_unmodelled_for_language`, 0 results (index at `main`, served 0.13.0);
Grep: `code_atlas/query.py:390` (`_changed_since` → `attach_callers`), `tests/test_symbol_changed_since.py` (its tests).

Blast radius: `code_atlas/symbol_changes.py` (new judge), `code_atlas/query.py` (whole-diff branch), tests;
`docs/design/impact-and-claims.md:150-156` documents the whole-diff keys. Subject modes and `/1` export unchanged.
Repos touched: `app` only.

`BASELINE: green — 383 passed across the five targeted files`

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_symbol_changed_since.py tests/test_core_is_language_agnostic.py \
    tests/test_sql_confinement.py tests/test_agent_surface_names_shell_route.py tests/test_review_change_measure.py
383 passed in 184.39s (0:03:04)
Ran at ded09db54cda82ee1af29ba3829c3903b9e94708 (pre-change)
```

Host: native Windows 11. `ded09db5` is `main@c1ec9a90` plus only the ticket file and its BACKLOG row
(`git diff --stat c1ec9a90 ded09db5`: 2 docs files), so the code under test is the base's. The full suite runs once in
Docker before the PR.

`TRACK: backend — 0/7 touched files under UI paths`

`RULE SECTIONS: 7 applicable — 7 by change-type | 0 by recalled handle — R1.1 (change-type: core module edit) ✅ the judge reads statuses, qnames and paths only, no language name; test_core_is_language_agnostic.py runs, R1.4 (change-type: a new store read) ✅ the live-index check is GraphStore.nodes_by_qualified_names, no SQL outside store.py; test_sql_confinement.py runs, R3.5 (change-type: new output keys) N/A because the review JSON's version constant is child 4's (ticket Constraint) and no persisted document's shape moves — the /2 snapshot is read, not written, R4.2 (change-type: new output) ✅ findings keep the sorted callers_base order and the test asserts two equal runs, R5.6 (change-type: an empty answer) ✅ every judged symbol carries callers_outside_diff or a not_seen reason, never an empty list, R7.5 (change-type: new code) ✅ comments in symbol_changes.py and query.py stay ≤ 3 lines, R7.6 (change-type: a doc grows) ✅ impact-and-claims.md gains the two keys beside callers_base; tier 1 untouched`

`SCOPE: M` · `TIER: full`

- Self-audit: recall injected and blocked nothing; 4/4 sections decomposed; every AC falsifiable; `BASELINE` captured;
  `j = 0`; inventory N = 4; no uncodified standard applied; backend track, so no surface inventory.
- **Gate 1 status:** cleared — closed on artifacts under autorun (attended; the maintainer may interject)
