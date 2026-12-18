---
id: 494
slug: candidate-tests-and-refs-on-the-diff
title: "0.15 child 3: candidate tests and verify_refs, scoped to the diff"
phase: 2
milestone: "Factory sensor 2027"
status: done
depends_on: [493]
---

> Child 3 of epic [484](484_factory-structural-sensor.md)'s 0.15 step. Base and head come from
> [`design/review-change.md`](../design/review-change.md) row 3 (488): no base needed, both read the
> live index at head.

## Goal

For a change `base..head`, name the tests that exercise what it touched, and the references in
docs and instruction files that the change left pointing at a moved or gone symbol or path. Both
are scoped to the diff, never to the whole repo.

## Why

- 492 lists the changed symbols and 493 the callers left outside the diff. A reviewer still has to
  ask "which tests should run?" and "which doc now lies?". Both answers exist today, but only
  repo-wide or from a path list the caller assembles by hand.
- `candidate_tests.build_candidate_test_report` already seeds from `changed_indexed` paths, and
  `verify_refs` already reports moved/gone references. Neither takes a `base..head` change.

## Scope / Deliverables

1. Feed 492's changed paths (the same changed and drifted set 493 uses) into the candidate-test
   report; the evidence rows and `unmeasured` reasons stay as the report defines them.
2. `verify_refs` scoped to the diff: only references whose target is a symbol or path the change
   removed, moved or re-signed. Analysis decides whether this is a filter on the existing rows or a
   seed from 492's verdicts.
3. Expose both beside 492/493's whole-diff form in `code-atlas query`, without a new MCP tool. The
   tool is child 5.

## Acceptance criteria

- On a fixture repo with two commits, a changed function with a test that calls it lists that test;
  a test that reaches no changed symbol is not listed. Two runs give the same rows (R4.2).
- A doc that names a symbol the change removed is reported; a doc that names an untouched symbol
  is not, even if `verify_refs` repo-wide would report it for another reason.
- A change touching only unindexed files answers with the report's `unmeasured` reason, never an
  empty pass (R5.6).

## Constraint

- `contract_version` stays 21; no store change (R1.4); no language branch (R1.1); comments ≤ 3 lines (R7.5).
- The stamp, the JSON schema and the exit codes are child 4's. This ticket adds no schema version.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-18
- **Current phase:** finalise
- **Next action:** maintainer merges the PR
- **Blocked on:** —
- **KEY:** 494 · **work_doc_mode:** embed · Run mode: `/mango:autorun 494 --no-reviewer`, run in the main session (the
  fleet `494 495` was refused: PR #249 matched both keys by branch name) — `REVIEWER: OFF` (waived by `--no-reviewer`) ·
  `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/494-candidate-tests-and-refs-on-the-diff` from `main@b470b854`. Contract `.mango/run-contract-494.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 6 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 6 claim(s) surfaced | 1 by symbol | 5 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 8 unresolved surfaced | 0 want-decision asked | 8 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `candidate_tests.build_candidate_test_report(config, *, changed_indexed,
dirty_unindexed, …)` (`code_atlas/candidate_tests.py:92-99`), its `unmeasured` reasons (`:49-54`), `verify_refs`
(`code_atlas/doc_refs.py:1060` `scan`, `query.py:248` `_verify_refs`), 492/493's whole-diff form and its changed and
drifted set (`query.py:348-402`), `code-atlas query` (`query.py`), `design/review-change.md` row 3.

By symbol: `symbol:code_atlas.symbol_changes.snapshot` (472-C1) — a snapshot's file set is not the repo's file set.
By handle: `an-unprobed-row-is-an-unknown-not-a-pass` (489-C1) — AC3's unindexed-only change; `a-closed-vocabulary-is-checked-by-membership`
(421-C1) — the `unmeasured` reasons; `an-absent-reason-is-ok` (396-C1) — an empty refs list must say what was scanned;
`area:verify_refs` (438) — time the corpus, fixtures never show the cost; `area:doc-refs` (439) — rows are read as the scan wrote them.

The exposure-checker (1 ticket-blind dispatch) raised 8 decisions, 2 it called settled and 6 the owner's. Each
re-entered classification; all 8 resolve by citation (tie-breaker (b)). None moves an acceptance bar: the ACs name
the fixture, the cases and the reason, and every open point is either delegated by the ticket ("Analysis decides",
*Scope* 2) or settled by 493's merged precedent and the ticket's *Constraint*.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | (X1) flags or always on | how | always on in the whole-diff form, no flag: *Scope* 3 "beside 492/493's whole-diff form … without a new MCP tool"; 493 settled the same question the same way (493 H1, rejected (a): a flag pulls the brief and both skills in, `test_agent_surface_names_shell_route.py`), and teaching is child 5 |
| H2 | (X2) where the answer goes | how | one change-wide line after the verdict lines: the candidate report is defined per change set (`CandidateTestReport`, `candidate_tests.py:83-90`), a deleted path has no verdict line to ride on, and AC3's unindexed-only change has no verdict line at all. Its JSON schema is child 4's (*Constraint* 2) |
| H3 | (X3) which statuses seed the refs scope | how | `removed`, `moved`, `signature_changed`: *Scope* 2 "removed, moved or re-signed" maps one to one onto `symbol_changes.py:31-33`; `body_changed` is not named |
| H4 | (X4) paths vs symbols, filter vs seed | how | delegated by the ticket ("Analysis decides", *Scope* 2): analysis picks a filter over `doc_refs.scan`'s rows, by target (Phase 1) |
| H5 | (X5) which ref states count | how | every state of a row whose target is in scope: *Scope* 2 scopes "by target", not by state; a re-signed symbol's ref resolves `ok` and is still the doc the change left describing an old signature |
| H6 | (X6) "unindexed", and a mixed change | how | a changed path the index holds no file row for; the report already appends `unindexed_change` beside its candidates on a mixed change (`candidate_tests.py:105-106`) — *Scope* 1 "the `unmeasured` reasons stay as the report defines them" |
| H7 | (X7) exit code | how | unchanged: exit codes are child 4's (*Constraint* 2); the whole-diff form keeps `NOT_HELD` on any changed symbol (`query.py:400-401`) |
| H8 | (X8) cost | how | measured, not decided: the refs scan keeps its default history budget (`HISTORY_BUDGET_S = 12.0`, `doc_refs.py:101`), and analysis times it on this repo (438's lesson) |

**Exposure-checker:** 8 found — X1 → H1, X2 → H2, X3 → H3, X4 → H4, X5 → H5, X6 → H6, X7 → H7, X8 → H8; all how-decisions with a citation.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-18 | the fleet `494 495` refused (PR #249 matched by key); the maintainer chose autorun one at a time | maintainer |
| 2026-12-18 | Gate 0: 0 want-decisions; X1–X8 resolved by citation | agent (cited) |

## Phase 1 — analysis

`PREMISE: 6 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 6 claim(s) surfaced | 1 by symbol | 5 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)

`STRUCTURE: native` · working doc embedded below the separator (`work_doc_mode: embed`).

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=3 G=1 AC=3`

`CLARIFICATION: 8 raised | 8 self-resolved (cited) | 0 for human decision`

Self-resolved: H1–H8 in Phase 0, each with its citation. For human decision: none.

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "name the tests that exercise what it touched, and the references in docs and instruction files that the change left pointing at a moved or gone symbol or path. Both are scoped to the diff" | one change-wide answer per whole-diff run: candidate tests seeded from the diff, doc references filtered to the change's targets | `query.py:348-402` | in scope |
| R1 | Scope 1 | "Feed 492's changed paths (the same changed and drifted set 493 uses) into the candidate-test report; the evidence rows and `unmeasured` reasons stay as the report defines them" | `diff` split by the index's file rows: held → `changed_indexed`, not held → `dirty_unindexed`; the report is called unchanged | `candidate_tests.py:92-106`; `store.file_paths` (`store.py:1613`) | in scope |
| R2 | Scope 2 | "`verify_refs` scoped to the diff: only references whose target is a symbol or path the change removed, moved or re-signed" | targets = qnames of `removed` / `moved` / `signature_changed` verdicts (H3) + diff paths absent at head; a row is kept when its target is one of them, any state (H5) | spike below | in scope |
| R3 | Scope 3 | "Expose both beside 492/493's whole-diff form in `code-atlas query`, without a new MCP tool" | one trailing line after the verdict lines in the whole-diff form only; no flag, no tool (H1, H2) | `query.py:396-402` | in scope |
| AC1 | AC | "a changed function with a test that calls it lists that test; a test that reaches no changed symbol is not listed. Two runs give the same rows (R4.2)" | integration: real git + Python adapter; `candidate_tests.candidates[].test_path` holds the caller's test, not the other; two runs' trailing lines equal | spike below: `tests/test_lib.py` → `src.lib.kept_fn`, CALLS RESOLVED | in scope |
| AC2 | AC | "A doc that names a symbol the change removed is reported; a doc that names an untouched symbol is not, even if `verify_refs` repo-wide would report it for another reason" | a doc naming the removed `src.lib.gone_fn` is a row; a doc naming an untouched symbol, and one naming a symbol that never existed (repo-wide `never_existed`), are not | spike below | in scope |
| AC3 | AC | "A change touching only unindexed files answers with the report's `unmeasured` reason, never an empty pass (R5.6)" | a diff of one unindexed file → no verdict line, and the trailing line still prints, `unmeasured` holding `unindexed_change` | `candidate_tests.py:105-106` | in scope |
| C1 | Constraint | "`contract_version` stays 21; no store change (R1.4); no language branch (R1.1); comments ≤ 3 lines (R7.5)" | no `contract.py` / `store.py` edit; target matching by qname, container join and identifier tail only | R1.1, R1.4, R7.5 | in scope |
| C2 | Constraint | "The stamp, the JSON schema and the exit codes are child 4's. This ticket adds no schema version" | no version key, exit codes unchanged (H7) | `query.py:400-401` | in scope |
| C3 | Rulebook (R7.2, R7.6) | "record the task's token spend" | task frontmatter, BACKLOG row, TOKEN_LEDGER row; `impact-and-claims.md` documents the line | R7.2 | in scope |

### AC validation

| AC | Stated value | Computed / falsifiable form | Verdict |
|---|---|---|---|
| AC1 | the caller's test listed, the other not; two runs equal | `"tests/test_hit.py" in paths and "tests/test_miss.py" not in paths`; `line1 == line2` | falsifiable |
| AC2 | removed-symbol doc reported; untouched and never-existed not | the row for `src.lib.gone_fn` present; no row whose `ref` is the untouched or never-existed name | falsifiable |
| AC3 | `unmeasured` reason, never an empty pass | no verdict line; trailing line present; `"unindexed_change" in unmeasured` | falsifiable |

No stated value mismatches a computed one. No uncodified standard was applied.

### Inventory

"only references whose target is a symbol or path the change removed, moved or re-signed" — **N = 4** target kinds
(*Scope* 2): 1. removed symbol · 2. moved symbol · 3. re-signed symbol · 4. removed path. Review confirms each by a
row of the proving test, not by a total.

| # | Item | Ph3/4 proven by | Status |
|---|---|---|---|
| 1 | removed symbol | `test_refs_name_only_the_changes_targets` | ⏳ |
| 2 | moved symbol | same test | ⏳ |
| 3 | re-signed symbol | same test | ⏳ |
| 4 | removed path | same test | ⏳ |

### Gap analysis (enhancement)

- The whole-diff form holds the diff set (`query.py:375-380`) and the verdicts; nothing feeds either to the candidate report
  or to the refs scan.
- `doc_refs.scan` resolves every reference of the whole corpus. Timed on this repo: **32 s** with the default 12 s history
  budget (`code-atlas query --verify-refs`, native Windows), 81 s with the export budget — against a whole-diff run of
  seconds. Filtering the rows afterwards would pay that on every run, so the scope is applied **before** a reference is
  resolved: a mention whose text cannot name a target (its identifier tail or path basename is no target's) is skipped.
  This answers H4: a seed of the scan, then a filter by target on what it resolved.
- A row says what it resolved to in one of four places: `site.qname` (ok), `candidates[].qname` (ambiguous), `container`
  + the ref's last member (gone member), or the `ref` itself (a whole qname, a path, or a bare name the resolver found gone).

Spike (scratch file outside the repo, real Python adapter, real build; base defines `gone_fn`, `kept_fn`, `K.m`, `src/old.py`;
head removes `gone_fn`, `K.m` and `src/old.py`):

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider -s --rootdir=. <scratch>/spike_494.py
VERDICT {"qname": "src.lib.K::m", "status": "removed"}
VERDICT {"qname": "src.lib.gone_fn", "status": "removed"}
VERDICT {"qname": "src.old.old_fn", "status": "removed"}
ROW {"ref": "src.lib.gone_fn", "ref_kind": "symbol", "state": "gone", "reason": "removed"}
ROW {"ref": "gone_fn()", "ref_kind": "name", "state": "gone", "reason": "removed"}
ROW {"ref": "K.m", "ref_kind": "symbol", "state": "gone", "reason": "missing_on_live_container", "container": "src.lib.K"}
ROW {"ref": "src/old.py", "ref_kind": "path", "state": "gone", "reason": "deleted"}
ROW {"ref": "kept_fn", "ref_kind": "name", "state": "ok", "site": {"qname": "src.lib.kept_fn"}}
CAND {"test_path": "tests/test_lib.py", "edge_kind": "CALLS", "confidence_tier": "RESOLVED", "target_qname": "src.lib.kept_fn"}
1 passed in 8.21s
Ran at b470b85403416a11fc6fa8bf5f61f4ec546fdd30 (pre-change)
```

(Rows trimmed to the keys the design reads.) The fixture needs `.code-atlas/` in a committed `.gitignore`: without it the
second commit tracks the index and the query refuses (`IndexTrustError`).

code graph: find_callers code_atlas.query._changed_since — 1 result, `code_atlas.query._run` (`query.py:634`), RESOLVED, reason ok.
Grep: `build_candidate_test_report` is called only by `scripts/test_impact_recall.py:243` (unchanged here).

Blast radius: `code_atlas/doc_refs.py` (a scan seed and a target filter), `code_atlas/query.py` (whole-diff branch), tests;
`docs/design/impact-and-claims.md:150-158` documents the whole-diff output. Subject modes, `--verify-refs` and `/1` export unchanged.
Repos touched: `app` only.

`BASELINE: green — 402 passed across the seven host-runnable targeted files`

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_symbol_changed_since.py tests/test_callers_outside_diff.py \
    tests/test_candidate_tests.py tests/test_core_is_language_agnostic.py tests/test_sql_confinement.py \
    tests/test_agent_surface_names_shell_route.py tests/test_review_change_measure.py
402 passed in 88.60s (0:01:28)
Ran at b470b85403416a11fc6fa8bf5f61f4ec546fdd30 (pre-change)
```

Host: native Windows 11. `tests/test_verify_refs.py`, `test_verify_refs_actionable.py` and `test_verify_refs_surfaces.py`
do not run here (5 failed, 53 errors at the same base: their fixture launches the Python adapter through a quoted path,
`AdapterError: cannot run ("'…python.exe'", …)`) — a platform limitation, run in Docker before the PR with the full suite.

`TRACK: backend — 0/8 touched files under UI paths`

`RULE SECTIONS: 7 applicable — 7 by change-type | 0 by recalled handle — R1.1 (change-type: core module edit) ✅ targets match by qname, container join and identifier tail, no language name; test_core_is_language_agnostic.py runs, R1.4 (change-type: a new store read) ✅ the indexed-file split reads GraphStore.file_paths, no SQL outside store.py; test_sql_confinement.py runs, R3.5 (change-type: new output keys) N/A because the review JSON's version constant is child 4's (ticket Constraint) and no persisted document's shape moves, R4.2 (change-type: new output) ✅ rows keep the scan's sort and candidates the report's, the test asserts two equal runs, R5.6 (change-type: an empty answer) ✅ the trailing line always prints in the whole-diff form with the report's unmeasured reasons and docs_scanned, so an empty list says what was looked at, R7.5 (change-type: new code) ✅ comments stay ≤ 3 lines, R7.6 (change-type: a doc grows) ✅ impact-and-claims.md gains the line it documents; tier 1 untouched`

`SCOPE: M` · `TIER: full`

- Self-audit: recall injected and blocked nothing; 4/4 sections decomposed; every AC falsifiable; `BASELINE` captured;
  `j = 0`; inventory N = 4; no uncodified standard applied; backend track, so no surface inventory.
- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

The whole-diff form of `--changed-since` keeps its verdict lines and prints **one more line**, the change line,
after them. The line is always printed, even when no verdict line is.

```json
{"report": "change", "rev_base": "…", "rev_now": "…",
 "candidate_tests": {…report_as_dict…},
 "doc_refs": {"targets": ["src.lib.gone_fn", "src/old.py"], "docs_scanned": 12, "rows": [{…scan row…}]}}
```

1. **Candidate tests (R1).**
   - The diff set 493 already holds (changed + drifted) is split by the index's file rows (`GraphStore.file_paths`):
     - paths it holds → `changed_indexed`;
     - the rest → `dirty_unindexed`.
   - `build_candidate_test_report` runs unchanged, after the store is closed (it opens its own store).
   - An unheld path counts as `dirty_unindexed` only under a suffix the last build indexed (deviation, see (d)):
     a deleted source file counts, a doc does not.
2. **Doc references (R2).**
   - Targets:
     - the qnames of `removed` / `moved` / `signature_changed` verdicts (H3);
     - the diff paths absent from the working tree (a deletion, or a rename's old end).
   - No target means no scan: `targets: []`, `docs_scanned: 0`, `rows: []`, which says what was looked at.
   - `doc_refs.scan` gains a keyword `names`. A mention is resolved only when its **tail** is one of the targets' tails:
     - a path's tail is its basename;
     - a symbol's tail is the last word run of its last member.
   - Everything else is skipped before `_resolve`, so the git budget is spent only on candidate mentions (H8, the
     32 s measured in Phase 1).
   - `doc_refs.in_scope(row, qnames, paths)` then keeps a row whose resolution names a target:
     - `site.qname` when the row carries a site (that decides alone);
     - else `container` joined with the ref's last member;
     - else any `candidates[].qname`;
     - else the ref itself — the ref equal to the qname or a separator-boundary suffix (`_ends_on_boundary`, `()` trimmed);
     - for a path, `ref`, `path` or `successor` equal to a target path.
   - Every state passes through (H5).
3. **Output (R3).**
   - Only the whole-diff branch of `query._changed_since` prints the line. Subject modes, `--verify-refs` and the
     exit code are unchanged (H7).
   - Test helpers that parse every stdout line as a verdict skip the change line.

### Rejected alternatives

- **(a) Run `doc_refs.scan` whole and filter after.** Rejected: 32 s on this repo on every whole-diff run (Phase 1);
  the seed makes the cost follow the mentions of changed names.
- **(b) Ride the answer on each verdict line.** Rejected: a deleted path and an unindexed-only change have no verdict
  line (AC3), and the report is defined per change set (H2).
- **(c) A new flag (`--with-tests`, `--with-refs`).** Rejected by H1: a flag pulls in the brief and both skills
  (`test_agent_surface_names_shell_route.py`), and teaching is child 5's.
- **(d) Every diff path the index does not hold as `dirty_unindexed`.** Rejected in execute (recorded deviation):
  a doc edit would raise `unindexed_change` on nearly every real change. The split reads the stored
  `indexed_suffixes` meta (`store.py:53`), as `hooks/signal.py:131` does; with none on record every path counts.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| A removed member's row carries `container` + the ref's last member, and `join_qname` gives the verdict's qname | verified | spike (Phase 1): `K.m` → `container src.lib.K`; verdict `src.lib.K::m` |
| A bare name the resolver found gone is a suffix of the removed qname | verified | spike: `gone_fn()` → gone/removed; `src.lib.gone_fn` ends on a boundary with `gone_fn` |
| Skipping a mention before `_resolve` changes no other row's verdict | verified | `_rows` caches per key (`doc_refs.py:978-1006`); a skipped mention touches neither the cache nor `lines_seen` |
| The pre-filter keeps every row `in_scope` would keep | novel-untested | the proving test asserts the seeded scan's in-scope rows equal the unseeded scan's in-scope rows on the fixture |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | `scan(…, names=None)` seed, `target_names`, `in_scope` | `code_atlas/doc_refs.py` | `query.py:257` and `tools/verify_refs.py:69` call `scan` without `names` (default keeps every mention); tests call it the same way | R2 C1 | 1/1 |
| 2 | whole-diff change line; docstring | `code_atlas/query.py` | `tests/test_symbol_changed_since.py` `Repo.changed`, imported by `test_callers_outside_diff.py:18` and `test_review_change_measure.py:13` | G1 R1 R2 R3 C2 | 1/1 |
| 3 | `Repo.changed` skips the change line; `Repo.change_line` returns it | `tests/test_symbol_changed_since.py` | the two importers above | R3 | 1/1 |
| 4 | proving tests (AC1–AC3, inventory N = 4) | `tests/test_change_tests_and_refs.py` | none identified | AC1 AC2 AC3 | 1/1 |
| 5 | the change line and its keys | `docs/design/impact-and-claims.md` | tier 2, no budget | C3 | 1/1 |
| 6 | working doc | `docs/tasks/494_candidate-tests-and-refs-on-the-diff.md` | `test_backlog_bookkeeping.py`, `test_doc_size_budget.py` | C3 | 1/1 |
| 7 | BACKLOG row status | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |
| 8 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |

Test blast radius (pre-change):

```
$ grep -rn "from tests.test_symbol_changed_since import" tests
tests/test_callers_outside_diff.py:18:from tests.test_symbol_changed_since import Repo
tests/test_review_change_measure.py:13:from tests.test_symbol_changed_since import Repo
$ grep -n "UNMEASURED_" code_atlas/candidate_tests.py | head -6
50:UNMEASURED_TRUNCATED = "truncated_page"
51:UNMEASURED_STALE = "stale_index"
52:UNMEASURED_UNINDEXED = "unindexed_change"
53:UNMEASURED_UNLINKED = "unlinked_same_name_site"
54:UNMEASURED_NO_RUNNER = "no_runner_mapping"
55:UNMEASURED_DEPTH_BOUND = "depth_bound"
Ran at b470b85403416a11fc6fa8bf5f61f4ec546fdd30 (pre-change)
```

`wiki_kit/graph.py` runs only subject modes (493's trace), so its lines do not change. No flag is added, so no
generated surface changes.

### Recalled handles

| # | Handle | Answer |
|---|---|---|
| 1 | `symbol:code_atlas.symbol_changes.snapshot` (472-C1) | traced — the indexed/unindexed split reads the live index's file rows (`store.py:1613`), never the snapshot's file set |
| 2 | `an-unprobed-row-is-an-unknown-not-a-pass` (489-C1) | traced — an unindexed-only diff prints no verdict line; the change line still prints and carries `unindexed_change` (AC3 test) |
| 3 | `a-closed-vocabulary-is-checked-by-membership` (421-C1) | traced — the reasons are the six `UNMEASURED_*` constants above; the proving test asserts membership, not a string list |
| 4 | `an-absent-reason-is-ok` (396-C1) | traced — the change line always carries `candidate_tests` and `doc_refs` with `targets` and `docs_scanned`, so an empty `rows` never stands alone |
| 5 | `area:verify_refs` (438) | traced — the corpus was timed (32 s, Phase 1) and the design seeds the scan; execute times the change line on this repo |
| 6 | `area:doc-refs` (439) | traced — `in_scope` reads only the keys the scan wrote (`site`, `container`, `candidates`, `ref`, `path`, `successor`), as the spike printed them |

`HANDLES: 6 recalled | 6 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

### Rule compliance

- **R1.1:** tails are word runs, joined with `contract.join_qname`; no language name.
- **R1.4:** the file split reads `GraphStore.file_paths`; no SQL is added.
- **R3:** `contract_version` 21 untouched; no version key, which is child 4's.
- **R4.2:** rows keep the scan's sort and candidates keep the report's order; two runs are asserted equal.
- **R5.6:** the change line is always present, and its empties carry what was looked at.
- **R7.5:** comments ≤ 3 lines.
- **R7.6:** the design doc grows by the line it documents; tier 1 is untouched.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 the caller's test listed, the other not; two runs equal | integration (git + adapter + build + query) | integration: `test_candidate_tests_follow_the_diff` | n/a | ✅ |
| AC2 removed-symbol doc reported; untouched and never-existed not | integration (git + build + doc scan) | integration: `test_refs_name_only_the_changes_targets` | n/a | ✅ |
| AC3 unindexed-only change → `unindexed_change`, the line present | integration (git + query) | integration: `test_an_unindexed_only_change_is_unmeasured` | n/a | ✅ |
| Inventory N = 4 (removed, moved, re-signed, removed path) | integration | `test_refs_name_only_the_changes_targets`, one row per kind | n/a | ✅ |
| Seed keeps every in-scope row | logic | `test_the_seed_drops_no_in_scope_row` | n/a | ✅ |

Every expected value (a named test file, a named ref, a named reason) is written before the run, so no AC is
input-shape-dependent.

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_change_tests_and_refs.py
```
Each test fails at base: no whole-diff run prints a change line, and `doc_refs.in_scope` / `scan(names=…)` do not exist.

**Regression guards:** `tests/test_symbol_changed_since.py`, `tests/test_callers_outside_diff.py` (whole-diff verdict lines unchanged).

### Rollback

Revert the squash commit; no schema, no contract, no stored data change. One repo (`app`).

`SCOPE: M` (confirmed; 4 code/test files and 4 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

Implemented in the main session (no implementer dispatch; the design context was already loaded): commit `8f0e5268`
(code, tests, design doc).

Recorded design deviations:

1. **The unindexed split reads `indexed_suffixes`** (rejected alternative (d), rewritten). A doc edit no longer
   raises `unindexed_change`.
2. **An `ok` row's site decides alone; any other state falls through to the ref.** A `moved` row's `site` is the
   successor (`lib2.m.mover_fn`), so the design's "site alone" dropped the moved case. The first proving run
   failed on exactly that.
3. **Two substring pre-checks** run before `kind_of`, per doc and per mention. On this repo a seeded scan took
   15.8 s, nearly all of it in `kind_of` over ~479k mentions; with the pre-checks it takes 5.2 s, about the cost
   of reading the 212 docs. Both are necessary conditions: the cleaned ref's tail is a substring of the raw text.

Proving test, post-change (after the review fixes):

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_change_tests_and_refs.py
4 passed in 15.65s
Ran at 66a53da60424450b7bf15cec180034ded36f6d27
```

Fails without the change (code stashed, test file kept):

```
$ git stash push code_atlas/doc_refs.py code_atlas/query.py tests/test_symbol_changed_since.py
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_change_tests_and_refs.py
4 failed in 10.77s
Ran at b470b85403416a11fc6fa8bf5f61f4ec546fdd30 (pre-change)
```

Regression set, the baseline's seven files plus the proving test: `406 passed in 110.51s` (402 + 4). `ruff check`
is clean. mypy is clean on both modules; `tests/test_symbol_changed_since.py:446-448` has 2 errors that are
identical at base.

Sweep: `git diff --name-only main...HEAD` ⊆ change-list rows 1–5; rows 6–8 are bookkeeping in finalise.
`HIGH-STAKES: 0 changed path(s) match high_stakes_paths`.

After the challenge (`66a53da6`): an emptied folder is a path target (`_holds_a_file`), and the bare-name fallback
counts only on a `gone` / `moved` row. Proving test `4 passed in 17.59s`; ruff and mypy clean on both modules.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON`. `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`, so the waiver holds.

**Challenger.** One ticket-blind dispatch (79,847 subagent tokens). It got only the text above the separator and the
`main...8f0e5268` diff. It ran the proving file and `test_symbol_changed_since.py` in place: 29 passed. It found no
counterexample to the seed question (a seeded scan drops no in-scope row) and reasoned through all three filters.

Findings, adjudicated:
1. **F1 — a removed folder is never a target. Taken** (`66a53da6`): folders the change emptied are targets, and the
   proving test asserts `pkg/`.
2. **F2 — the bare-name fallback could over-include. Taken:** it now applies only to a `gone` / `moved` row. The
   fixture's `ext.gone_fn` yields no row at all, so that assertion does not exercise the guard (DISCLOSURE 6).
3. **F3 — a deleted source file reads as `unindexed_change`.** Not taken: the report cannot see a deleted file's tests,
   and saying so is the conservative answer (R5.6).
4. **F4 — candidate tests read the head index only.** Not taken: the ticket says both sides "read the live index at
   head"; 493's `callers_outside_diff` is the base view.
5. **F5 — `docs_scanned` counts docs read, and the cost claim covered reading.** The design-doc wording was corrected:
   every doc is still read, only the resolving is seeded.
6. **F6 — the history budget is wall-clock.** Pre-existing in `doc_refs`; disclosed.

`CHALLENGER VERDICT: 7 requirement(s) rebuilt | 7 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

**`Ph3/4 proven by`: 10/10 rows**

| Rows | Proven by |
|---|---|
| G1, R1, AC1 | `test_candidate_tests_follow_the_diff` |
| R2, AC2 | `test_refs_name_only_the_changes_targets`, `test_the_seed_drops_no_in_scope_row` |
| AC3 | `test_an_unindexed_only_change_is_unmeasured` |
| R3, C2 | whole-diff branch only; `test_symbol_changed_since.py` and `test_callers_outside_diff.py` green |
| C1 | no `contract.py` / `store.py` in the diff; `test_core_is_language_agnostic` + `test_sql_confinement` green |
| C3 | Phase 5 |

Inventory N = 4: 4/4 confirmed (removed `src.lib.gone_fn`, moved `src.lib.mover_fn`, re-signed `src.lib.sig_fn`, removed
path `src/old.py`), each asserted by name.

Verdict: **clean (challenger only — REVIEWER: OFF)**.

Reviewed at 66a53da60424450b7bf15cec180034ded36f6d27 — files: `code_atlas/doc_refs.py`, `code_atlas/query.py`, `tests/test_change_tests_and_refs.py`,
`tests/test_symbol_changed_since.py`, `docs/design/impact-and-claims.md`; working doc exempt.

## Phase 5 — finalise

**Durable lesson:** none. Both corrections, the moved row's site and the folder target, are recorded in this doc.
`docs/LESSONS.md` is untouched.
`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

**Outward actions** (AGENTS.md standing approval): pushed `feat/494-candidate-tests-and-refs-on-the-diff`; opened [#250](https://github.com/cuongdinhngo/code-atlas/pull/250). Deferred: merge, post-merge RECONCILE, tracker writes.

```
DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  1c. HIGH-STAKES WAIVER: the waiver was checked against high_stakes_paths.
      HIGH-STAKES: 0 changed path(s) match high_stakes_paths
  2. UNCHECKED AGENT CLAIMS: 1 — no command derived these values.
       - PROVING-TEST: .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_change_tests_and_refs.py
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 /c/Users/cuong.ngo/.claude/plugins/cache/mango-plugins/mango/1.38.0/scripts/reconcile.py run .mango/run-contract-494.txt --phase post-merge --repo D:/PROJECTS/code-atlas --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view feat/494-candidate-tests-and-refs-on-the-diff --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. The 1b line names the seat only: the challenger did run — one ticket-blind round, 7 met; F1 and F2 taken in 66a53da6 (working doc, Phase 4).
  6. The `ext.gone_fn` assertion is vacuous: the fixture yields no row for it, so the bare-name guard is argued, not driven.
  7. Candidate tests read the head index only; a deleted source file with an indexed suffix reads as `unindexed_change` (F3, F4 — conservative, by the ticket's "live index at head").
  8. Host gate: `scripts/gate.sh` is red on this Windows host (it calls `.venv/bin/python`); `gate.sh --docker` is GATE GREEN, 26/26. Docker suite before the bookkeeping fix: 6814 passed / 9 skipped / 2 failed, both in test_backlog_bookkeeping (fixed in 2d1b6ac8 and 7c382a8e, then covered by the container gate).
  9. Unmeasured: main-loop spend. Deferred to the maintainer: the merge, the post-merge RECONCILE, any tracker write.
```

```
RECONCILE
  conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge
  phase     : close | reviewer: off | challenger: on | branch: feat/494-candidate-tests-and-refs-on-the-diff
    PR-EXISTS: HOLDING — 
    TREE-COMPARISON: PENDING-MERGE — not run before the merge — run --phase post-merge after it
    LOCAL-HEAD-PUSHED: HOLDING — 
    PROVING-TEST: HOLDING — ....                                                                     [100%]
  PENDING MERGE: 1 condition(s) not verified by this run — never holding. After merging: git fetch origin && reconcile.py run <contract> --phase post-merge
```

## Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 57,098 |
| review | `challenger` round 1 | 79,847 |

`LEDGER TOTAL: 136,945 · top cost driver: challenger (review)`. Execute ran in the main loop. This counts subagent
dispatch only; the main loop is unmeasured.
