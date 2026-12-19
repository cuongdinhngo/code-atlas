---
id: 488
slug: review-change-design
title: "Design spike: where review_change gets RESOLVED facts for base and head, measured on the anchor"
phase: 2
milestone: "Factory sensor 2027"
status: done
depends_on: [485]
---

## Goal

A measured design for `review_change(base, head)` that answers at RESOLVED without building two
databases. The 0.15 children of 484 are numbered from it.

## Why

A removed symbol's callers live only in the base graph, and the changed callers live only in head.
Today a worktree either builds its own DB (~83 s on the anchor) or uses the 389 overlay, which is
HEURISTIC-only and capped at 25 files, and a HEURISTIC fact is never a finding. The RESOLVED overlay
is planned for 0.17, which is too late for 0.15.

## Scope / Deliverables

Design doc only; no product code.

Proposed direction, to test:
- **Base = a snapshot.** Extend `code-atlas-symbols/1` (`symbol_changes.py`, 384) to `/2` by
  adding each symbol's RESOLVED callers. Export it from the main index, which 451's hooks keep fresh.
- **Head = the live index** after an incremental build. In CI, that is the cached base DB plus an
  incremental build. The 389 overlay is a fallback, and anything from it is reported as `not_seen`.
- **A removed symbol:** each base caller that still exists in head, outside the diff, is a RESOLVED
  finding.

Measure on the anchor and on one pinned sample:
- snapshot export time and size;
- `compare` time for a 10-file diff;
- the incremental time for diffs of 10, 50 and 100 files (the reviewer's head cost);
- the `graph.db` size, raw and compressed, and its cache-restore time on a hosted runner. These
  feed the CI feasibility gate in 484.

Decide 🧑: does the JSON schema take its own version, or ride `contract_version`?

## Acceptance criteria

- The design names the base and head source for each of the 0.15 children listed in 484, with the
  measured numbers and the host that took them.
- The rejected alternatives (two DBs, overlay-only, waiting for 0.17) each have a measured or cited
  reason.
- The maintainer sets the 10-file time bar, and the CI per-PR p90 bar, from these numbers (484, Q5).
- The design says how the result's stamp (merge-base SHA, head SHA, `contract_version`) lets a
  second reviewer reproduce the author's run, and where `--verify-claims` is reused.

## Constraint

- R1.1: the design has no language branch. R1.4: only `store.py` touches SQLite.
- A snapshot format change is not a contract change. If the design needs one anyway, it says so,
  and R3 applies.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-19
- **Current phase:** finalise
- **Next action:** X1 ran on both anchors (2026-12-19, design table). X3 deferred by the maintainer until 496 lands and X1 re-runs on the PHP anchor. X2 (restore) open
- **Blocked on:** —
- Gate 0: cleared — j = 0 (W1–W3 answered by the human, 2026-12-17); AC3's two bars are asked once the numbers exist
- **KEY:** 488 · **work_doc_mode:** embed · Run mode: `/mango:autorun 488 --no-reviewer` (attended; handed off by
  `/mango:orchestrate 488 484`, 484 dropped by the maintainer) — `REVIEWER: OFF` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `docs/488-review-change-design` from `main@cf907db1`. Contract `.mango/run-contract-488.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far: refine exposure-checker (`challenger`) 55,994 subagent tokens as the host reports them; main loop unmeasured.
  Budget: call-ceiling unknown (no call-count history; no token budget supplied at handover).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)`
`RECALL: 3 claim(s) surfaced | 1 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 7 unresolved surfaced | 3 want-decision asked | 4 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `code_atlas/symbol_changes.py` (`SNAPSHOT_FORMAT = "code-atlas-symbols/1"`, line 19),
`code_atlas/overlay.py` (389), `code_atlas/candidate_tests.py`, `--verify-claims` (`code_atlas/query.py:399`),
`contract_version` (`code_atlas/contract.py:52`, value 21), 484's list of 0.15 children, 485's Q5 (PLAN §19,
"The factory's structural sensor"). Ambiguous: "the anchor" — the PHP anchor repo is not on this machine (as 489 found).

By symbol (advisory): `symbol:code_atlas.symbol_changes.snapshot` (472-C1) — a snapshot's file set is not the repo's
file set; a `/2` caller list inherits that. By handle: `the-baseline-runs-what-the-ac-names` (478-C1) — the AC's
numbers are the anchor's, not a fixture's; `a-baseline-needs-a-frozen-tree` (411-C1) — take each pair of timings back
to back on one tree.

The exposure-checker (1 ticket-blind dispatch) found nothing beyond W1–W3 and AC3: `EXPOSURE: 0 additional decision(s)`.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | which pinned sample | how | `laravel_app` (PHP, the anchor's language), pinned in `scripts/cross_repo_samples.json` and already cached under `artifacts/cross-repo-cache/` |
| H2 | how the numbers are taken | how | a script under `scripts/` beside `scripts/profile_incremental.py` (052), which already times incremental builds for N touched files; outside `code_atlas/`, so not product code (ticket Scope: "no product code") |
| H3 | naming the anchor in recorded numbers | how | anonymous label "anchor 1 — PHP", counts only (R2.4; `tests/test_no_client_identifiers.py`; 489 H2) |
| H4 | docs and ledger | how | the task file, BACKLOG row, `docs/TOKEN_LEDGER.md` row (R7.2, R7.6) |
| W1 | **the result JSON's version** | resolved by human — own schema version (e.g. `code-atlas-review/1`); the stamp names it and `contract_version` both | AskUserQuestion, 2026-12-17 |
| W2 | **who takes the anchor numbers** | resolved by human — the agent writes a repeatable script and measures this repo + `laravel_app`; the maintainer runs it on the anchor host; anchor rows read *pending* until then | AskUserQuestion, 2026-12-17 |
| W3 | **hosted-runner cache-restore time** | resolved by human — the maintainer runs it later (a throwaway `workflow_dispatch`); the design carries the steps and marks the number pending | AskUserQuestion, 2026-12-17 |

Carried to a later gate (acceptance bar, the maintainer's — 484 Constraint "an agent never picks one"): AC3's
10-file time bar and CI per-PR p90 bar, asked once the numbers exist.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-17 | 484 dropped from the fleet; 488 runs alone under autorun | by human (orchestrate question) |
| 2026-12-17 | W1 own schema version · W2 agent script + maintainer on the anchor · W3 maintainer runs the runner restore later | by human (AskUserQuestion) |

## Phase 1 — analysis

`PREMISE: 7 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 3 claim(s) surfaced | 1 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)

`STRUCTURE: native` · working doc embedded below the separator (`work_doc_mode: embed`).

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=9 G=1 AC=4`

`CLARIFICATION: 10 raised | 10 self-resolved (cited: 7 by source, 3 by the human's W1–W3 answers) | 0 for human decision`

The three raised here: **H5** the design's home is a new `docs/design/review-change.md` (tier 2, beside
`docs/design/impact-and-claims.md`, which already documents `--snapshot-symbols`, line 128), so the 0.15 children cite
one file and tier 1 pays nothing (R7.6); **H6** W1's own version follows R3.5 ("one version constant per document")
— a new published shape takes its own constant, and the stamp names `contract_version` beside it; **H7** AC3's two
bars are the maintainer's (484 Constraint: "an agent never picks one") — asked at design once the numbers exist;
if not set then, a recorded exclusion with 484's 14-day expiry, never a `✅`.

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "A measured design for `review_change(base, head)` that answers at RESOLVED without building two databases" | one design doc, its numbers measured, base and head each from one existing store | `symbol_changes.py`, `overlay.py`, `query.py:220-236` | in scope |
| R1 | Scope | "Design doc only; no product code" | nothing under `code_atlas/`, `adapters/`, `onboarding_llm/` changes; the measuring script lives in `scripts/` (H2) | — | in scope |
| R2 | Scope | "Base = a snapshot … `/2` … each symbol's RESOLVED callers … from the main index" | the design specifies `/2` and measures its export; it is not built here (R1) | `symbol_changes.py:19,79-98` | in scope |
| R3 | Scope | "Head = the live index after an incremental build … 389 overlay is a fallback … reported as `not_seen`" | the design names head's source per child and the overlay's `not_seen` rule | `overlay.py:38` (`OVERLAY_PARSE_CAP = 25`) | in scope |
| R4 | Scope | "A removed symbol: each base caller that still exists in head, outside the diff, is a RESOLVED finding" | the finding rule, written as a predicate over `/2` and head | `symbol_changes.py:25` (`REMOVED`) | in scope |
| R5 | Scope | "snapshot export time and size" | timed `/1` export plus the RESOLVED-caller query `/2` adds, size raw and gzip; this repo + `laravel_app` (H1); anchor per W2 | `query.py:220` | in scope (anchor → X1) |
| R6 | Scope | "`compare` time for a 10-file diff" | `symbol_changes.compare(paths=<10 files>)` timed against the live index | `symbol_changes.py:113` | in scope (anchor → X1) |
| R7 | Scope | "the incremental time for diffs of 10, 50 and 100 files" | three timed incremental builds, each restored, back to back on one tree (411-C1) | `scripts/profile_incremental.py` (`--pull-files`) | in scope (anchor → X1) |
| R8 | Scope | "the `graph.db` size, raw and compressed, and its cache-restore time on a hosted runner" | size raw + compressed measured here; restore time per W3 | W3 | size in scope; restore → X2 |
| R9 | Scope (🧑) | "does the JSON schema take its own version, or ride `contract_version`?" | own version (W1), named in the stamp beside `contract_version` | W1; R3.5 | in scope |
| AC1 | AC | "names the base and head source for each of the 0.15 children listed in 484, with the measured numbers and the host" | inventory N = 7 below; one row per child, each with base, head, number, host | `484:65-77` | in scope (per-item) |
| AC2 | AC | "rejected alternatives (two DBs, overlay-only, waiting for 0.17) each have a measured or cited reason" | inventory N = 3, each with a number or a citation | — | in scope (per-item) |
| AC3 | AC | "The maintainer sets the 10-file time bar, and the CI per-PR p90 bar, from these numbers" | two values recorded as set by the maintainer, with the date | 484 Constraint | in scope — asked at design (H7) |
| AC4 | AC | "how the result's stamp … lets a second reviewer reproduce the author's run, and where `--verify-claims` is reused" | a stamp section naming the three fields and the `--verify-claims` reuse point | `query.py:399,529-533` | in scope |
| C1 | Constraint | "R1.1 … no language branch. R1.4: only `store.py` touches SQLite" | the design and the script add no language branch; the script reads through `GraphStore` | R1.1, R1.4 | in scope |
| C2 | Constraint | "A snapshot format change is not a contract change … If the design needs one anyway … R3 applies" | `/2` bumps `SNAPSHOT_FORMAT` only (R3.5); the design states whether any contract change is needed | R3.5 | in scope |
| C3 | Rulebook (R7.2, R7.6; AGENTS.md *Docs before PR*) | "update every doc the change affects, and record the task's token spend" | task frontmatter, BACKLOG row, TOKEN_LEDGER row; 484 pointer | R7.2 | in scope |

### AC validation

| AC | Stated value | Computed / falsifiable form | Verdict |
|---|---|---|---|
| AC1 | each of the 0.15 children, numbers + host | 484 lists 7 children (`484:66-77`); the design has 7 rows, each naming base, head, a measured number or `pending (X1/X2)`, and a host | falsifiable (grep the 7 rows) |
| AC2 | three alternatives | the design has 3 rejected rows, each carrying a number or a `path:line`/§ citation | falsifiable |
| AC3 | two maintainer-set bars | both values in the design with "set by the maintainer, <date>" | falsifiable once set; else **manual-check exclusion X3** |
| AC4 | stamp + `--verify-claims` | a section naming merge-base SHA, head SHA, `contract_version`, the schema version (W1) and the reuse point | falsifiable |

The ticket's "10-file" figure is a diff size, not a bar; no stated value mismatches a computed one.

### Universal inventory — "each of the 0.15 children" (AC1), N = 7 (`484:66-77`)

I1 changed symbols · I2 callers outside the diff · I3 candidate tests + `verify_refs` on the diff · I4 stamp, schema,
exit codes, shared fixture · I5 `code-atlas review` + MCP `review_change` · I6 ratchet baseline · I7 retrospective
validation. Review confirms **every** item, not a total.

Rejected alternatives (AC2), N = 3: A1 two databases · A2 overlay-only · A3 wait for the 0.17 RESOLVED overlay.

### Gap analysis (enhancement)

- Base: `snapshot()` (`symbol_changes.py:79-98`) records signature and `body_hash` per symbol, **no callers**; export
  is `query --snapshot-symbols` (`query.py:220-236`), one pass over `store.iter_nodes()`. `/2` needs one more pass
  over RESOLVED call edges — unmeasured.
- Head: incremental builds are timed today only by `scripts/profile_incremental.py` (052) for 1 and N files; the
  anchor's last recorded figures (`docs/runbooks/onboarding-a-repo.md:104`, 2026-09-01) predate 258 and 451.
- Overlay: `OVERLAY_PARSE_CAP = 25` (`overlay.py:38`); its answers are HEURISTIC-only (389), so a 50- or 100-file
  diff overflows it.
- Compare: `compare()` runs one `nodes_by_qualified_names` lookup per base symbol it judges
  (`symbol_changes.py:156-158`) — its cost at 10 files is unmeasured.

code graph: `find_callers code_atlas.symbol_changes.snapshot` — `no_matches`, `authoritative: false`; Grep finds
the real caller `code_atlas/query.py:226` (`symbol_changes.snapshot(`), a module-attribute call the graph did not link.
code graph: `find_callers code_atlas.symbol_changes.compare` — `relation_unmodelled_for_language`; Grep: `code_atlas/query.py:353`.

Blast radius: no product code (R1). New files: `docs/design/review-change.md`, a measuring script under `scripts/`
and its test; edits to this task file, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md`, 484's 0.15 note. Repos touched:
`app` (the only one).

`BASELINE: red — 8 failures in tests/test_incremental.py (Windows host: the fake adapter subprocess cannot launch, WinError 2); the other 355 targeted tests pass`

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_symbol_changed_since.py \
    tests/test_no_client_identifiers.py tests/test_backlog_bookkeeping.py tests/test_doc_size_budget.py \
    tests/test_agent_chain_budget.py tests/test_incremental.py
8 failed, 355 passed in 83.24s (0:01:23)
Ran at cf907db1b2d16595f6979255cab930f7cbfb5efa (pre-change)
```
Host: native Windows 11, Python 3.13.14 (taken with the working doc stashed, so the tree is `cf907db1`).
Targeted, not the full suite: the full suite needs a POSIX host (AGENTS.md); Docker runs once before the PR.
The 8 are baseline exclusions (platform), not this change's; 489 recorded the same class.

`TRACK: backend — 0/6 touched files under UI paths`

`RULE SECTIONS: 7 applicable — 7 by change-type | 0 by recalled handle — R1.1 (change-type: design of a core feature) ✅ the design routes every per-language difference through edge confidence and edge_health_by_language, no language name in the design's rules or the script, R1.4 (change-type: a script reading the index) ✅ the script opens the DB only through GraphStore and adds no SQL, R2.3 (change-type: sample used for numbers) ✅ laravel_app drives performance numbers only, R2.4 (change-type: anchor numbers) ✅ the anchor is "anchor 1 — PHP", counts only; tests/test_no_client_identifiers.py runs, R3.5 (change-type: a new published JSON shape) ✅ the review JSON gets its own version constant (W1) and /2 bumps SNAPSHOT_FORMAT only, R7.2 (change-type: task bookkeeping) ✅ BACKLOG row, task frontmatter and TOKEN_LEDGER row, R7.6 (change-type: a standing doc grows) ✅ the design lives in tier 2 (docs/design/), tier 1 gains no line`

The three recalled claims name no rulebook section (grep over `docs/ENGINEERING_RULES.md` for each handle: 0 hits), so
they add 0 sections; 411-C1 and 478-C1 shape R7 and X1, 472-C1 is noted in the `/2` caller-list spec.

`SCOPE: M` · `TIER: full` (N = 7 > 1).

## Phase 2 — design

Gate 1: cleared — `check_lines.py --phase analysis` exit 0 (`7 required through analysis | 0 MISSING`). No `Spec:` line.

**H1 corrected — the pinned sample is `pydantic`, not `laravel_app`.** `laravel_app` holds 21 files
(`scripts/cross_repo_samples.json`, `min_files: 21`) — it cannot carry R7's 50- and 100-file diffs, and its cache
dir `artifacts/cross-repo-cache/laravel_app` does not exist on this host. `pydantic` (`min_files: 353`) is the
largest pinned sample. Spike, 2026-12-17, this host: fetched at its pinned SHA `2261ae19e2e0` and full-built —
`full: 447 file(s), 17444 node(s), 79577 edge(s)`, 36 s wall, `graph.db` 48,549,888 B. W2's choice (agent measures
here, maintainer runs the anchor) stands; only the sample's name changes. **Ratified by human at Gate 2
(2026-12-17): "Use pydantic".**

### Approach

One measuring script, `scripts/measure_review_change.py --root <checkout> --diffs 10,50,100`, reads an index
through `GraphStore` only and prints one JSON report: `/1` export time + bytes (raw, gzip); the extra pass `/2`
adds — RESOLVED inbound `CALLER_KINDS` edges per symbol via `edges_by_targets(…, confidence_tier="RESOLVED")`,
batched — time + bytes; `compare()` time over a 10-file path set; incremental time per diff size by calling
`profile_incremental.profile(pull_files=N)` (052, touch → time → restore → resync, so the tree ends as it began);
`graph.db` bytes raw and gzip; the stamp (HEAD SHA, `contract_version`, host, Python). The design doc,
`docs/design/review-change.md`, names base and head per 0.15 child with these numbers; the anchor rows read
`pending (X1)` until the maintainer pastes the script's output.

**Rejected alternatives (of this ticket's approach):**
- *Extend `profile_incremental.py` with the snapshot/compare timings* — it answers "which incremental phase is
  slow" (052); folding a second question into it mixes two reports. Reusing its `profile()` costs no copy.
- *Time the steps by hand on the CLI* — not repeatable on the anchor host, so W2 (maintainer re-runs) fails.
- *Add a store method for "all RESOLVED callers"* — product code, outside R1; `edges_by_targets` already serves
  a batched read, and if `/2` needs a dedicated query the design says so for 484's child 1.

### Assumptions

| # | Assumption | Tag | Resolution |
|---|---|---|---|
| A1 | a full build of a pinned sample runs on this Windows host | verified | spike above (pydantic, 36 s) |
| A2 | `profile_incremental.profile()` restores the tree and the index after each run | verified | `scripts/profile_incremental.py:144-157` (`_touch_restore`, `_resync`); the proving test asserts the tree is unchanged |
| A3 | `edges_by_targets` accepts a RESOLVED tier filter and a batch of qnames | verified | `code_atlas/store.py:2482-2517`, `_tier_predicate` at `:832` |
| A4 | hosted-runner cache restore time for a ~50 MB DB | novel-untested (3p runtime) | not assumed: measured by the maintainer's workflow_dispatch (W3) → X2; the design states no number for it |
| A5 | `core.autocrlf=true` makes a DB built elsewhere reparse every file on this host | verified | the build's own warning on the spike; the CI design restores a DB built on the same OS as the runner |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | measuring script (new) | `scripts/measure_review_change.py` | reads `GraphStore` and `profile_incremental.profile`; touches and restores N files of the `--root` checkout; `tests/test_no_client_identifiers.py` scans it | R1, R5, R6, R7, R8, C1 | 6/17 |
| 2 | proving test (new) | `tests/test_review_change_measure.py` | the shared python-adapter fixture (`tests/adapter_cli.py`, `tests/contract/adapter_registry.py`); no golden | R5–R8, AC1, AC2, AC4 | 7/17 |
| 3 | design doc (new) | `docs/design/review-change.md` | `tests/test_doc_size_budget.py` (`design/*.md` class); links from 484 | G1, R2, R3, R4, R9, AC1, AC2, AC4, C2 | 9/17 |
| 4 | point 484's 0.15 section at the design | `docs/tasks/484_factory-structural-sensor.md` | none identified beyond the link | AC1 | 1/17 |
| 5 | bookkeeping | `docs/BACKLOG.md` | `tests/test_backlog_bookkeeping.py` (row ↔ frontmatter ↔ ledger) | C3 | 1/17 |
| 6 | spend row | `docs/TOKEN_LEDGER.md` | `tests/test_backlog_bookkeeping.py` | C3 | 1/17 |
| 7 | working doc + frontmatter | `docs/tasks/488_review-change-design.md` | `tests/test_backlog_bookkeeping.py` | C3, AC3 | 2/17 |

Every matrix row is covered by ≥ 1 change (AC3 by the recorded maintainer answer or X3). No existing assertion
breaks: the change adds files and edits no product symbol.

```
$ git grep -n "profile_incremental" -- tests scripts | cut -c1-110
scripts/profile_incremental.py:15:  python scripts/profile_incremental.py --root /abs/path/to/checkout
tests/shard_weights.json:109: "tests/test_profile_incremental.py": 3,
tests/test_profile_incremental.py:16:_SCRIPT = REPO / "scripts" / "profile_incremental.py"
tests/test_profile_incremental.py:20:    spec = importlib.util.spec_from_file_location("profile_incremental",
Ran at cf907db1b2d16595f6979255cab930f7cbfb5efa (pre-change)
```

`HANDLES: 2 recalled | 0 traced (command + result) | 2 does not apply (reason) | 0 unanswered`

- `the-baseline-runs-what-the-ac-names` (478-C1) — does not apply because this change adds no baseline gate: the
  numbers are measurements the maintainer sets bars from (AC3), and the script runs exactly the diff sizes R7 names.
- `a-baseline-needs-a-frozen-tree` (411-C1) — does not apply because no measurement here is compared against an
  earlier one: every row is taken in one run on one pinned tree (sample SHA + HEAD in the stamp).

### Rule compliance

R1.1 no language name in the script or the design's rules (per-language gaps surface as `not_seen` via edge tier);
R1.4 the script opens the index only through `GraphStore`, no SQL; R2.3 pydantic drives numbers only; R2.4 the
anchor is "anchor 1 — PHP", counts only, and no path or name from it enters a tracked file; R3.5 `/2` bumps
`SNAPSHOT_FORMAT` and the review JSON takes `code-atlas-review/1` (W1) — no `contract_version` bump; R4.2 the
report is sorted JSON; R7.5 comments ≤ 3 lines; R7.6 the design is tier 2, tier 1 gains no line.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| R5–R8 (script measures every number) | integration (real build, real index, real tree touch/restore) | integration: `tests/test_review_change_measure.py::test_measure_reports_every_number` over a python-adapter fixture build | n/a | ✅ |
| R5–R8 numbers on this repo + pydantic | runtime | manual-recorded: the script's JSON pasted with `Ran at <sha>` and host | n/a | ✅ |
| R5–R8 anchor numbers | runtime | manual-recorded by the maintainer | n/a | ✅ via X1 |
| R8 hosted-runner restore time | runtime/3p | manual-recorded: workflow_dispatch run | n/a | ✅ via X2 |
| AC1 (7 children, base/head/number/host) | logic (document content) | unit: `::test_design_names_each_child` parses the 7 rows | n/a | ✅ |
| AC2 (3 alternatives, each a number or citation) | logic | unit: `::test_design_rejects_each_alternative` | n/a | ✅ |
| AC3 (two maintainer bars) | manual (human decision) | manual-recorded maintainer answer | n/a | ✅ via X3 unless set before PR |
| AC4 (stamp + `--verify-claims` reuse) | logic | unit: `::test_design_names_the_stamp` + the report carries the stamp keys | n/a | ✅ |

No AC is input-shape-dependent: each expected output (a key present, a row per child) is written down before running.

**Coverage-gap exclusions**

| # | Item | Risk tier | Why deferred | Follow-up | expiry | seen |
|---|---|---|---|---|---|---|
| X1 | R5–R7 + R8 size on anchor 1 — PHP | medium | client data never leaves its host (W2, human-approved; R2.4) | maintainer runs `python scripts/measure_review_change.py --root <anchor> --diffs 10,50,100` and pastes the JSON's counts into the design's anchor rows | `expiry: the maintainer hands over the script's anchor output` | `seen: 489, 488` |
| X2 | R8 hosted-runner cache-restore time | medium | needs a hosted runner (W3, human-approved) | run the throwaway workflow_dispatch the design specifies; record p50/p90 | `expiry: the maintainer runs the workflow_dispatch in docs/design/review-change.md §CI` | `seen: 488` |
| X3 | AC3 bars, if not set before the PR | low | the bars are the maintainer's (484 Constraint) | maintainer sets both from the measured rows | `expiry: grep -c '^status: done' docs/tasks/496_*.md prints 1 and X1 is re-run on the PHP anchor (re-dated from 2026-12-31 by the maintainer, 2026-12-19: the 665 s incremental is 496's bug, not a baseline)` | `seen: 488` |

`EXCLUSIONS: 3 recorded | 3 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

X1's class ("anchor data stays on the maintainer's host") is its second sighting (489, 488): recorded, not escalated.

### Proving test

```
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_review_change_measure.py
```
Fails at base (the script and the design doc do not exist → import error / file missing); passes after.
**Regression guards:** `tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`,
`tests/test_backlog_bookkeeping.py`, `tests/test_agent_chain_budget.py`, `tests/test_profile_incremental.py`

- **Rollback.** Revert the PR: two new files under `scripts/`/`tests/`, one new design doc, doc edits; no product
  code, no index or contract change. **Porting:** one repo (`app`).
- `SCOPE: M` (re-affirmed: 2 code/test files + 5 doc files; no tier crossed).

Gate 2: cleared — `check_lines.py --phase design` exit 0; contract bound (`run_contract.py bind … --phase gate2`, exit 0); H1 sample switch ratified by the human.

## Phase 3 — execute

Branch `docs/488-review-change-design` (cut from `cf907db1`). Commits: `208164d8` (script + test),
`db6f487e` (design doc + 484 pointer). Implementer: **not dispatched** — main loop implemented (the
measurements are this host's runs and feed the design doc directly); ledger row below.

**Fails without the change** — base code plus only the new test file (script moved aside, no design doc):
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_review_change_measure.py
E   FileNotFoundError: [Errno 2] No such file or directory: 'D:\\PROJECTS\\code-atlas\\scripts\\measure_review_change.py'
E       FileNotFoundError: [Errno 2] No such file or directory: 'D:\\PROJECTS\\code-atlas\\docs\\design\\review-change.md'
Ran at cf907db1b2d16595f6979255cab930f7cbfb5efa (pre-change)
```

**Passes after:**
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_review_change_measure.py
4 passed in 21.33s
Ran at 34fec88094d639873a710f041576326fe6c4bf63 (re-run at the reviewed tree)
```
The design-doc test failed once before passing: child 6's row had no number (`'no extra index work'`); the
row now carries one. A real catch, fixed in the doc, not the test.

**Sweep** (proving test + regression guards + the two neighbours the script imports from):
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_review_change_measure.py \
    tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py \
    tests/test_agent_chain_budget.py tests/test_test_shards.py tests/test_profile_incremental.py \
    tests/test_symbol_changed_since.py
FAILED tests/test_profile_incremental.py::test_phase_times_cover_named_phases_and_sum_near_wall
FAILED tests/test_profile_incremental.py::test_two_noops_leave_identical_counts
FAILED tests/test_profile_incremental.py::test_bind_index_fails_loud_without_adapters
3 failed, 362 passed in 146.40s (0:02:26)
Ran at 34fec88094d639873a710f041576326fe6c4bf63 (re-run at the reviewed tree)
```
The 3 are the baseline's class — the same file fails identically on the base:
```
$ (worktree at cf907db1) pytest -q tests/test_profile_incremental.py
      3 E           code_atlas.adapter.AdapterError: adapter 'fake': cannot run (… fake_adapter.py', 'ok') ([WinError 2] …)
      1 3 failed in 20.01s
Ran at cf907db1b2d16595f6979255cab930f7cbfb5efa (pre-change)
```
Baseline exclusions (platform: the fake adapter cannot launch on native Windows); Docker runs the full suite once
before the PR. `ruff check`, `ruff format` (new files only) and `mypy` on both new files: clean.

**Measurements** (the design's table): two runs of `scripts/measure_review_change.py --root <checkout> --diffs
10,50,100`, each on a fresh full build (`code-atlas-build --full`: pydantic 51 s, this repo 65 s, `4 failed`
files on this host), JSON kept in the session scratchpad; the tree of both checkouts was unchanged afterwards
(`git status --porcelain` before = after). Index commits in the stamps: `cf907db1` (this repo), `2261ae19` (pydantic).

**Axis 1 — file set.**
```
$ git diff --name-only cf907db1..HEAD
docs/design/review-change.md
docs/tasks/484_factory-structural-sensor.md
scripts/measure_review_change.py
tests/test_review_change_measure.py
Ran at 34fec88094d639873a710f041576326fe6c4bf63 (re-run at the reviewed tree)
```
4 of the 7 approved paths; the other 3 (`docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md`, this file) land at finalise.
diff ⊆ approved list ✅; each hunk maps to a matrix row (change-list table above); no stray reference.

**Axis 2 — design conformance.**
| Approach bullet | Verdict |
|---|---|
| one script, `GraphStore` only, one JSON report | implemented-as-approved |
| `/1` export + `/2` callers pass via `edges_by_targets(…, RESOLVED)`, batched | implemented-as-approved (batch 500) |
| `compare()` over a 10-file path set | implemented-as-approved — the 10 files holding the most symbols |
| incremental per size via `profile_incremental.profile` | implemented-as-approved |
| `graph.db` raw + gzip | **deviated (additive)** — D1 |
| stamp: HEAD SHA, `contract_version`, host, Python | implemented-as-approved (+ `snapshot_format`) |

**D1.** The first run read `graph.db` after the incremental runs, which had grown it 14–43%; the script now
reports `as_built` and `after_incremental`. Traces to R8 (a cache stores the DB as built); surfaced to review.

`Ph3/4 proven by`: R5–R8 → `test_measure_reports_every_number` + the measurement JSON; AC1 →
`test_design_names_each_child`; AC2 → `test_design_rejects_each_alternative`; AC4 → `test_design_names_the_stamp`;
AC3 → X3 unless the maintainer sets the bars before the PR.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON`
```
$ py -3 <mango>/scripts/high_stakes.py --base cf907db1 --head HEAD
HIGH-STAKES: 0 changed path(s) match high_stakes_paths
Ran at 34fec88094d639873a710f041576326fe6c4bf63
```
The waiver holds (exit 0). Challenger: one ticket-blind dispatch (raw ticket above the separator + the
`cf907db1..branch` range), 62,735 subagent tokens.

| # | Requirement (challenger's words) | Verdict |
|---|---|---|
| 1 | design doc only, no product code | met |
| 2 | test the proposed base/head/overlay/removed-symbol direction | met |
| 3 | measure on the anchor and one pinned sample | not met — anchor pending → **X1** |
| 4 | hosted-runner cache-restore time | not met — pending → **X2** |
| 5 | own schema version or `contract_version` | met |
| 6 | AC1 base/head per 0.15 child, numbers, host | met |
| 7 | AC2 three rejected alternatives | met |
| 8 | AC3 maintainer sets the bars | met (room left) |
| 9 | AC4 stamp + `--verify-claims` reuse | met |
| 10 | R1.1 | met |
| 11 | R1.4 | met |
| 12 | snapshot format ≠ contract change | met |

`CHALLENGER VERDICT: 12 requirement(s) rebuilt | 10 met | 2 not met | 0 can't tell | 2 not-met covered by a recorded exclusion`

(Its prose summary said "9 met"; the table holds 10 — the counted line follows the table.)
Defects it raised: **D1** (medium) the anchor run had no stated procedure → fixed in `34fec880` (three steps
under the measured table); **D2** (low) whether the 100-file diff reached 100 files, and the 29.5 s / 43.9 s
spread → fixed in `34fec880` (`diff_files` is counted; bars from several runs); **D3** (low) A1's 2 × 1,008 s is
cited, not measured — accepted, AC2 allows "cited". The fixes stay inside the named findings and the approved
file, so the re-check is verify-only in the main loop:
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_review_change_measure.py \
    tests/test_no_client_identifiers.py tests/test_doc_size_budget.py
24 passed in 33.45s
Ran at 34fec88094d639873a710f041576326fe6c4bf63
```

Scope: file axis ⊆ approved list; behaviour axis — D1 of Phase 3 (DB size reported as built and after) is
**accepted**: additive, traces to R8, and the design uses it (a cache stores the DB as built). Regression: no
product symbol changed; `profile_incremental` is imported, not edited; its 3 failures are the baseline class.
Proving test green at head; it failed at base (Phase 3). Layer-match: no ❌ stands (X1–X3 recorded).
Not a `PROTOCOL: v0.2` doc, so `proof.py` does not apply. `Ph3/4 proven by`: 17/17 rows — R5–R8 by the
measurement test + JSON (anchor via X1, restore via X2), AC1 7/7 children (rows 1–7 in the design, each with a
number), AC2 3/3, AC3 via X3, AC4 by its test, C1–C3 by the sweep and bookkeeping.

Verdict: **clean (challenger only — REVIEWER: OFF)**.

Reviewed at 34fec88094d639873a710f041576326fe6c4bf63 — files: `docs/design/review-change.md`,
`docs/tasks/484_factory-structural-sensor.md`, `scripts/measure_review_change.py`,
`tests/test_review_change_measure.py`; working doc: `docs/tasks/488_review-change-design.md` (exempt).

## Phase 5 — finalise

Stale-review guard: `git diff --name-only 34fec880..HEAD` is empty; uncommitted: this doc, `docs/LESSONS.md`,
`docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` — bookkeeping only, so not stale. No `pr_checklist_path`.

**Durable lesson:** yes — [`488-C1`](../LESSONS.md) (graph.db size read after the runs that write it).
`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`
Classification is a proposal for the maintainer (status: proposed); it rides this branch's push.

Cost ledger: 2 dispatches, 2 rows — refine exposure-checker 55,994; `challenger` 62,735; `implementer` not dispatched
(main loop implemented, `unmeasured (main-loop spend, not a dispatch)`).
`LEDGER TOTAL: 118,729 · top cost driver: challenger (review)` — subagent dispatch only; main loop unmeasured.

Outward actions (handover grant): push `docs/488-review-change-design`; open its PR against `main`. Deferred: merge,
post-merge RECONCILE, any tracker write. Revert: close the PR, or `git revert` its merge commit; nothing else moved.

```
DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  1c. HIGH-STAKES WAIVER: the waiver was checked against high_stakes_paths.
      HIGH-STAKES: 0 changed path(s) match high_stakes_paths
  2. UNCHECKED AGENT CLAIMS: 4 — no command derived these values.
       - PR-EXISTS: no PR at t0
       - TREE-COMPARISON: pending until merge
       - LOCAL-HEAD-PUSHED: branch absent at t0
       - PROVING-TEST: .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_review_change_measure.py
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 <mango>/scripts/reconcile.py run .mango/run-contract-488.txt --phase post-merge --repo . --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view docs/488-review-change-design --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. Review step that ran: the ticket-blind `challenger` only (round 1, 62,735 tokens); no rule-book review.
  6. Exclusions recorded at Gate 2: X1 anchor numbers (the maintainer runs the script on the anchor — steps in
     the design), X2 hosted-runner restore p50/p90 (the maintainer runs the workflow_dispatch in §CI),
     X3 AC3's two bars (the maintainer sets them, expiry 2026-12-31). The challenger's 2 not-met rows are X1 and X2.
  7. Baseline exclusions: on this Windows host the fake-adapter tests fail with WinError 2 —
     `tests/test_incremental.py` (8) and `tests/test_profile_incremental.py` (3); proven pre-existing at `cf907db1`.
  8. Measurements are one host (Windows 11, 16 CPU) and one run each but the 100-file row (two runs: 29.5 s,
     43.9 s); the design says a bar is set from several anchor runs, never one.
  9. Design deviation D1 (graph.db size reported as built and after the runs) — accepted at review.
  10. Unmeasured: main-loop spend for every phase; the refine and challenger rows are the host's reported totals.
  11. Deferred to the maintainer: merge, the post-merge RECONCILE, any tracker write (not in the handover grant),
     the X1/X2 runs and the AC3 bars.
  12. GATE RED, pushed by the maintainer's decision (2026-12-17): `scripts/gate.sh --docker` at `02f994cb` ran twice
     with 25 of 26 checks passing. Both runs failed 1 test of 6,795:
     `tests/test_install_skew.py::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout`, at 12.2 s against a
     10 s limit, under host contention. Run alone in the same image it passed 3 out of 3 times. The comparison run at
     base was stopped by low memory, so the failure is not proven pre-existing. GitHub CI re-verifies.
```
