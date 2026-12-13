---
id: 489
slug: impact-scorecard-baseline
title: "483 M0: freeze the north-star baseline and add scripts/impact_scorecard.py"
phase: 2
milestone: "Factory sensor 2027"
status: done
depends_on: [482]
touches: [code_atlas/main.py, scripts/impact_scorecard.py, tests/test_impact_scorecard.py, tests/test_server_build_on_payloads.py, docs/tasks/483_verification-and-field-gaps.md, docs/tasks/489_impact-scorecard-baseline.md]
---

## Goal

Measure the north star (the share of PRs where code-atlas could not answer, and the false-empty
rate) as a frozen baseline, so that every later 📊 bar in 483 and 484 has a "before".

## Why

This is 483's step **M0**, which blocks every 483 track. 484 needs it before 0.14 can close. The
plan, the metric table and the method are in 483 (*M0* and *Measurement*); they are not repeated here.

## Scope / Deliverables

- As 483 M0 states: re-run both anchors' collectors over a fixed window and freeze it as the
  "Round 6 baseline" (window, counts, collector version), kept outside the repo.
- `scripts/impact_scorecard.py`: takes the collectors' JSON path as an argument and splits the
  results **by server build, not by date**.
- Re-verify whether every answer carries the server build. If it does not, stamping it is part of
  this ticket.

## Acceptance criteria

- The scorecard prints 483's metric table from the frozen window. The numbers are recorded in 483
  with the host and the date.
- No anchor data is committed (R2.4; `tests/test_no_client_identifiers.py` passes).

## Constraint

- Counts and shapes only. A test drives the script on a synthetic fixture.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-13
- **Current phase:** finalise
- **Next action:** maintainer: hand over the Round-6 JSON (X1); merge after #238
- **Blocked on:** —
- Gate 0: cleared — j = 0 (W1–W5 answered by the human, inbox, 2026-12-13)
- Gate 1: cleared — check_lines `--phase analysis` exit 0 · **TRACK:** backend · **TIER:** full · SCOPE M
- Gate 2 status: cleared — check_lines `--phase design` exit 0 (HANDLES 2/2 traced, EXCLUSIONS e = n = 1);
  `mango_sched.py changelist` reports the change list readable, 11 paths; contract bound at gate2 (TEST_CMD,
  CHANGED_PATHS) and re-validated. Plan stage stops here (`--until g2`); nothing pushed, no branch cut.
- **KEY:** 489 · **work_doc_mode:** embed · Run mode: `/mango:autorun 489 --until g2 --base main --defer docs/LESSONS.md --no-reviewer`
  (orchestrate, plan stage) — `REVIEWER: OFF` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/489-impact-scorecard-baseline` (not yet created) from `main@2bf647bb`. Contract `.mango/run-contract-489.txt`
  (parses at t0); RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far: refine exposure-checker (`challenger`) 61,245 subagent tokens as the host reports them; main loop unmeasured.
  Budget: call-ceiling unknown (no token budget supplied at handover).

## Phase 0 — refine

`PREMISE: 5 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)`
`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 9 unresolved surfaced | 5 want-decision asked | 4 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `tests/test_no_client_identifiers.py`, `tests/test_provenance_stamp.py`,
483's *M0* and *Measurement* sections, R2.4. To be created (never missing): `scripts/impact_scorecard.py`,
`tests/test_impact_scorecard.py`. Ambiguous: "both anchors' collectors" — they live in the two anchor repos,
outside this repo; nothing here names or holds them (no `collector` in `scripts/`, `code_atlas/` or `docs/runbooks/`).

By handle (advisory): `the-baseline-runs-what-the-ac-names` (478-C1) — the AC's "before" is the anchor run, not a
fixture; `a-baseline-needs-a-frozen-tree` (411-C1) — freeze the window and the collector version together.

The exposure-checker (1 ticket-blind dispatch) agreed with W1–W3 and H1 and raised two wants (W4, W5) and two hows
(H2, H3); each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | does every answer carry the server build? | how | **No, not every one.** `server_version`/`server_build`/`server_stale_process` ride the nav, read, outline, path, reach and status payloads (`code_atlas/build_info.py:237` `maybe_server_provenance`, task 162, `tests/test_server_build_on_payloads.py`), but `detail_level="minimal"` drops them by design (223) and `architecture_overview`, `compute`, `verify_refs`, `check_architecture_rules` and similar carry none (grep: 0 hits). Per the ticket ("If it does not, stamping it is part of this ticket"), stamping is in scope; *which* answers need it depends on W1 (what the collectors read). |
| H2 | naming the anchors in numbers recorded in 483 | how | anonymous labels ("anchor 1 — PHP/T-SQL", "anchor 2 — Python/TS"), counts only (R2.4; `tests/test_no_client_identifiers.py`; 483 already writes them this way) ⟵X |
| H3 | the script's CLI and output | how | follow `scripts/*_report.py`: `argparse`, JSON path as a positional argument, a markdown table on stdout, exit 2 on malformed input; a synthetic fixture under `tests/` drives it (ticket Constraint) ⟵X |
| H4 | docs and ledger | how | the task file, BACKLOG row and `docs/TOKEN_LEDGER.md` row (R7.2, R7.6) |
| W1 | **what the scorecard reads** | resolved by human (inbox answer — accepted the recommendation) — option 1(a): a counts-only schema fixed here — per answer `tool`, `server_build`, `outcome`; per PR the themes A–F | see question 1 |
| W2 | **which rows of 483's table it prints, and what counts as "could not answer"** | resolved by human (inbox answer — accepted the recommendation) — option 2(a): north star + A1–A4 + coverage C/D/E; B/C/E/F rows marked "not from the collectors"; a PR could not answer when its feedback names any theme A–F | see question 2 |
| W3 | **who runs the Round-6 collection, over which window** | resolved by human (inbox answer — accepted the recommendation) — option 3(a): the maintainer runs both collectors on the anchor hosts (suggested window: the 14 days before the run), JSON kept outside the repo, path handed over | see question 3 |
| W4 | **per anchor or pooled** | resolved by human (inbox answer — accepted the recommendation) — option 4(a): one column per anchor, anonymous labels, no pooled column | see question 4 |
| W5 | **small samples and answers with no build stamp** | resolved by human (inbox answer — accepted the recommendation) — option 5(a): print every row, n < 30 marked "trend only", unstamped answers in an `unknown` build bucket | see question 5 |

### Questions for the maintainer (unattended run; none adopted)

1. **W1 — what does the scorecard read?** The collectors live in the anchors, so their JSON shape cannot be seen here.
   **(a) A small counts-only schema fixed in this ticket — Recommended, 8/10**: per answer `tool`, `server_build`,
   `outcome` (answered / stale / limit / error / empty); per PR the themes A–F it names. The collectors emit it; the
   scorecard and its fixture are written against it, so a test can prove the split. **(b) Read the collectors' current
   output as-is — 6/10**: no collector change, but you share one redacted sample's field names first, and the script
   follows whatever drifts there. **(c) The agent guesses a schema without seeing the collectors — 3/10**: fast, and
   likely wrong on the first real run.
2. **W2 — which rows, and what counts as "could not answer"?** **(a) The north star plus the rows the collectors feed
   — Recommended, 8/10**: north star, A1 (schema errors / calls), A2 (stale answers, theme A share), A3 (theme B
   share), A4 (next action after a refusal), coverage C/D/E shares; rows B, C, E and F keep their place in the table
   marked "not from the collectors". A PR "could not answer" when its feedback block names any theme A–F. **(b) All
   rows, with B/C/E/F's baselines copied from 483 — 5/10**: a full table, but half of it is typed, not measured.
   **(c) The north star only — 4/10**: smallest, and later 📊 bars have no "before".
3. **W3 — who runs the Round-6 collection?** **(a) You run both collectors on the anchor hosts over a window you pick
   (suggested: the 14 days before the run), save the JSON outside the repo and give the path; the agent then runs
   the scorecard and records counts in 483 with host and date — Recommended, 9/10**: the data never leaves your
   hosts, and R2.4 holds. **(b) The agent looks for the anchors on this machine — 2/10**: it would read a client's
   repo unattended.
4. **W4 — one column per anchor, or pooled?** **(a) One column per anchor, anonymous labels, no pooled column —
   Recommended, 8/10**: the anchors differ in language mix, and 483's "done" is read "on both anchors". **(b) Per
   anchor plus a pooled column — 6/10**: one headline number, but it blends two different populations.
5. **W5 — small samples and unstamped answers?** **(a) Print every row; mark n < 30 "trend only"; count answers with
   no `server_build` in an `unknown` build bucket, never dropped — Recommended, 8/10**: nothing hidden, noise
   labelled (483 Measurement rule 2, 442). **(b) Hide rows under a minimum n and drop unstamped answers — 5/10**: a
   cleaner table that can hide exactly the pre-stamp builds the baseline needs.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-13 | W1–W5 opened; run parked before analysis (Gate 0, j = 5) | autorun (plan stage) |
| 2026-12-13 | W1–W5 answered: 1(a) 2(a) 3(a) 4(a) 5(a) | by human (inbox answer — accepted the recommendation) |

## Phase 1 — analysis

`PREMISE: 5 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)

`STRUCTURE: native` · working doc embedded below the separator (`work_doc_mode: embed`).

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=10 G=1 AC=3`

`CLARIFICATION: 12 raised | 12 self-resolved (cited: 7 by source, 5 by the human's W1–W5 answers) | 0 for human decision`

The three raised here: **H5** `detail_level="minimal"` stays unstamped — 223 keeps minimal lean on purpose
(`code_atlas/build_info.py:237-241`), and W5(a) already buckets an unstamped answer as `unknown`;
**H6** a refused call (`ToolError`, `code_atlas/main.py:112-127`) returns no payload, so it is not an
answer to stamp; **H7** AC1's "numbers recorded in 483" needs the Round-6 JSON W3(a) puts in the
maintainer's hands — a recorded exclusion with a checkable expiry (below), never a `✅` here.

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "Measure the north star … as a frozen baseline" | the scorecard exists and runs on the frozen window | 483 M0 + *Measurement* (`483:114-122`, `483:223-224`) | in scope |
| R1 | Scope | "re-run both anchors' collectors … freeze it as the Round 6 baseline … outside the repo" | the maintainer's step (W3a), never this agent's | W3(a); anchors not on this machine | excluded → X1 |
| R2 | Scope | "takes the collectors' JSON path as an argument" | positional path argument, `scripts/*_report.py` style (H3) | `scripts/dataset_report.py` | in scope |
| R3 | Scope | "splits the results by server build, not by date" | one bucket per `server_build`; no date field read | 483 Measurement rule 3 | in scope |
| R4 | Scope | "Re-verify whether every answer carries the server build" | inventory N = 26 below, probed | probe (below) | done: **no** |
| R5 | Scope | "If it does not, stamping it is part of this ticket" | every tool's standard/verbose answer carries `server_build` | inventory I1–I26 | in scope |
| R6 | W1(a) clause 1 | per answer `tool`, `server_build`, `outcome` | the input schema, counts-only | W1(a) | in scope |
| R7 | W1(a) clause 2 | per PR the themes A–F | per-PR theme list in the same schema | W1(a) | in scope |
| R8 | W2(a) clause 1 | north star + A1–A4 + coverage C/D/E rows | the rows the collectors feed | 483 table `483:210-224` | in scope |
| R9 | W2(a) clause 2 | B/C/E/F rows marked "not from the collectors" | rows printed with that marker, no number | W2(a) | in scope |
| R10 | W2(a) clause 3 + W4(a) + W5(a) | a PR could not answer when it names a theme A–F; one column per anchor; n < 30 "trend only"; unstamped → `unknown` | four output rules, each its own proof row | W2/W4/W5(a) | in scope |
| AC1 | AC | "The scorecard prints 483's metric table from the frozen window" | on the synthetic fixture: the rows of R8/R9 print | falsifiable: a test asserts every row label | in scope |
| AC2 | AC | "The numbers are recorded in 483 with the host and the date" | needs the Round-6 JSON (W3a) | not available now | excluded → X1 |
| AC3 | AC | "No anchor data is committed (R2.4; test_no_client_identifiers passes)" | only synthetic fixtures; the R2.4 test passes | `tests/test_no_client_identifiers.py` | in scope |
| C1 | Constraint | "Counts and shapes only" | the schema and output carry no names, paths or text | — | in scope |
| C2 | Constraint | "A test drives the script on a synthetic fixture" | `tests/test_impact_scorecard.py` + an authored fixture | — | in scope |
| C3 | Rulebook (R7.2, R9.4; AGENTS.md *Docs before PR*) | "update every doc the change affects, and record the task's token spend" | BACKLOG, TOKEN_LEDGER, task frontmatter, CHANGELOG line, 483 note | `docs/ENGINEERING_RULES.md` R7.2, R9.4 | in scope |

### AC validation

| AC | Stated value | Computed / falsifiable form | Verdict |
|---|---|---|---|
| AC1 | 483's metric table | row labels = R8 ∪ R9 (north star, A1–A4, Coverage C/D/E, B, C, D, E, F); a test asserts each | falsifiable |
| AC2 | numbers in 483 with host and date | a grep for the Round-6 block in 483 — only once the JSON exists | **manual-check exclusion X1** |
| AC3 | R2.4 test passes; no anchor data | `pytest tests/test_no_client_identifiers.py` exit 0; the diff adds no file outside the change list | falsifiable |

**X1 (coverage-gap exclusion).** R1 and AC2: the Round-6 collection and the 483 numbers wait for the
maintainer's JSON (W3a). `expiry: the maintainer hands over the Round-6 JSON path — then run the scorecard
and add the counts to 483 with host and date`. `seen: 489`.

### Universal inventory — "every answer carries the server build" (R4/R5), N = 26 (`TOOL_NAMES`, `code_atlas/main.py:61-88`)

Probe: `build_server` on `tests/test_claim_signing.indexed_repo`, one MCP call per tool at its default level and
again at `detail_level="standard"` (scratch script, not committed), checking `"server_build" in payload`.
**Stamped at standard (15):** I1 get_index_status, I3 search_symbol, I4 file_outline, I5 read_symbol,
I6 find_callers, I7 find_references, I8 find_implementations, I9 find_view_data, I10 include_graph, I11 impact,
I12 impact_modules, I13 subtree_dependencies, I14 reachable_from, I15 find_orphans, I18 explain_path
(I14, I15 default to `minimal`, so their default answer is unstamped by 223's design).
**Unstamped at standard (9):** I16 compute, I17 verify_refs, I19 architecture_overview (default `minimal`),
I20 guided_tour, I21 trace_capability, I23 check_architecture_rules, I24 check_column_defaults,
I25 diff_architecture, I26 class_diagram. **Not probed (2, writers):** I2 build_or_update_index (no
provenance import, `grep -c` 0), I22 generate_onboarding. Review confirms **every** item, not a total.

### Gap analysis (enhancement)

- Stamp: 15/26 answers carry `server_build` through per-builder calls (`nav_result.py:426,467,493,538,554`,
  `read_symbol.py:1243,1285`, …); no single seam stamps every tool. The one place every tool passes is
  `serve()` in `code_atlas/main.py:241-255`.
- Scorecard: no `scripts/impact_scorecard.py`; nearest shape `scripts/dataset_report.py`.

Blast radius: `code_atlas/main.py` (or the 11 tool modules), every tool's default payload (+3 keys,
`server_version`/`server_build`/`server_stale_process`), `fit.record_cost`'s per-answer token estimate
(`code_atlas/tools/fit.py:92-110`), token/payload budget tests. Repos touched: `app` (the only one).
code graph: not available — the code-atlas MCP index for this worktree reports 0 files.

`BASELINE: red — 14 failures in tests/test_mcp_server.py (Windows host: build_or_update_index answers no_usable_adapter / adapter subprocess launch); the other 451 targeted tests pass`

Re-captured on the stacked base (487) at build `--resume`; the first capture on `main@2bf647bb` read 14 failed, 442 passed.

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_server_build_on_payloads.py \
    tests/test_no_client_identifiers.py tests/test_mcp_server.py tests/test_backlog_bookkeeping.py \
    tests/test_doc_size_budget.py tests/test_claim_signing.py tests/test_batched_subject_sweep.py \
    tests/test_adoption_meter.py -n auto
14 failed, 451 passed, 1 skipped in 26.70s
Ran at d16e48ff65988d02e30f88aca8298db3b7b4a0c6 (pre-change)
```
Host: native Windows 11, Python 3.13.14.
Targeted, not the full suite: the full suite needs a POSIX host (AGENTS.md); Docker runs once before the PR.
The 14 are baseline exclusions (platform), not this change's.

`TRACK: backend — 0/6 touched files under UI paths`

`RULE SECTIONS: 8 applicable — 8 by change-type | 0 by recalled handle — R1.2 (change-type: new seam behaviour in serve) ✅ the stamp joins the existing serve() wrapper chain, no registry or new abstraction, R2.4 (change-type: anchor data) ✅ the fixture is synthetic and anonymous; tests/test_no_client_identifiers.py gates it, R4.2 (change-type: payload) ✅ the stamp is the lru-cached identity, identical per process, R5.5 (change-type: reported field) ✅ server_build sourced from build_info.server_provenance, the one owner, R6.5 (change-type: new guard) ✅ the every-tool stamp test is seen failing on the base first, R6.7 (change-type: every-X guard) ✅ the inventory is derived from TOOL_NAMES never listed, R7.2 (change-type: task bookkeeping) ✅ BACKLOG row, task frontmatter and TOKEN_LEDGER row, R9.4 (change-type: tool-surface change) ✅ a CHANGELOG line under Unreleased`

The two recalled handles (`the-baseline-runs-what-the-ac-names`, `a-baseline-needs-a-frozen-tree`) name no
rulebook section (grep over `docs/ENGINEERING_RULES.md`: 0 hits), so they add 0 sections; both are honoured by X1.

`SCOPE: M` · `TIER: full` (N = 26 > 1).

## Phase 2 — design

- **Approach.** (1) **Stamp at the one seam every tool passes**: a `stamped()` wrapper in `code_atlas/main.py`,
  applied inside `serve()` before `framed()`. When an answer lacks `server_build` it adds
  `build_info.maybe_server_provenance(level)` — the one owner of the three keys (R5.5) — where `level` is the
  call's `detail_level` bound against the tool's own signature default (`inspect.signature` +
  `apply_defaults`; no parameter → `standard`). `minimal` stays unstamped (223, H5). The 15 builders that stamp
  today keep doing it for direct callers; the seam only fills the gap. (2) **`scripts/impact_scorecard.py`**,
  `scripts/*_report.py` style (H3): `argparse`, the JSON path positional, a markdown report on stdout, exit 2
  on malformed input. It reads the counts-only schema fixed here (W1a), documented in its module docstring:

  ```
  {"schema": "impact-scorecard/1", "collector_version": str, "window": {"start": date, "end": date},
   "anchors": [{"label": str,
     "answers":  [{"tool": str, "server_build": str|null, "outcome": "answered|stale|limit|error|empty"}],
     "refusals": [{"server_build": str|null, "next": "code-atlas|shell|other"}],
     "prs":      [{"server_build": str|null, "themes": ["A".."F"]}]}]}
  ```

  Any other key is refused (counts and shapes only, C1). The report heads with window, collector version
  and counts, then **one table per `server_build` bucket** (sorted, `unknown` last, W5a), one column per
  anchor and no pooled column (W4a). Rows (W2a): north star — PRs naming any theme A–F / PRs, and the
  false-empty rate marked "not from the collectors"; A1 `error` answers / answers; A2 `stale` answers and
  theme A share; A3 theme B share; A4 refusals followed by code-atlas / refusals; Coverage theme C, D and E
  shares; B, C, D, E and F marked "not from the collectors" (D added beside W2a's four so the printed table
  is 483's whole table, AC1). A cell is `k/n (p%)`; n < 30 appends "trend only" (W5a).
- **Rejected alternatives.** (a) Stamp each of the 11 unstamped tools in its own module — 11 edits that
  the next new tool forgets; the seam covers tool 27 for free (R1.8). (b) Stamp `minimal` too — reverses
  223's lean minimal answer for a field W5a already buckets as `unknown`. (c) Read the collectors' output
  as-is — refused by W1(a). (d) A committed fixture file — the test builds its synthetic JSON in
  `tmp_path`, so no data file can drift toward an anchor's shape (R2.4).

**Assumptions**

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| `inspect.signature` on the served callable sees the tool's real `detail_level` default through `guard`'s `functools.wraps` | verified | spike below: `architecture_overview`, `reachable_from`, `find_orphans` (default `minimal`) stay unstamped by default and stamp at `standard` |
| FastMCP still derives each tool's input schema through one more `functools.wraps` layer | verified | spike: `tests/test_tool_surface.py`, `tests/test_untrusted_output.py` show no new failure |
| the anchors' collectors can emit the W1a schema | novel-untested (not 3p/runtime here; the anchors' code) | X1 — the first real run is the maintainer's |

Spike (throwaway, reverted; run on `main@2bf647bb`, before the stack moved the base to 487): the wrapper
above applied, the probe re-run, then 25 test files that build a server or call a tool through it run with
and without it on this host — 79 failed, 295 passed, 11 skipped, 61 errors both ways; failure-set diff
NEW: [] · GONE: []. Execute repeats the with/without comparison on the stacked base.
The 79/61 are this Windows host's adapter-launch failures (BASELINE); they mask the build tool's served path
here, so `tests/test_mcp_server.py`'s build tests are re-read by grep: they assert named keys only (no key-set
equality — `grep -nE "set\((answer|payload|result)\) ==" …` hits only `TOOL_NAMES` set checks), and the
contract-refusal tests call the tool directly, not through `serve()`. Docker re-runs them before the PR.

**Smallest change-list**

| Change | File/area | Blast radius (side-effect surface) | Ph2 covered by | k/N |
|---|---|---|---|---|
| `stamped()` wrapper, applied in `serve()` | `code_atlas/main.py` | every served answer (+3 keys at standard/verbose); `fit.record_cost` token estimates; tool input schemas (wraps) | R4, R5 | 26/26 |
| every-tool stamp test + minimal regression guard | `tests/test_server_build_on_payloads.py` | none identified (new tests; reuses `tests/test_untrusted_output.CALLS` arguments) | R5, I1–I26 | 26/26 |
| the scorecard script | `scripts/impact_scorecard.py` | none identified (new, standalone; no core import) | G1, R2, R3, R6–R10, AC1, C1 | 1/1 |
| its test on a synthetic tmp_path fixture | `tests/test_impact_scorecard.py` | shard balance (no weight entry: falls back to its test count) | AC1, C1, C2, R3, R10 | 1/1 |
| one Unreleased line (R9.4) | `CHANGELOG.md` | release notes | R5, C3 | 1/1 |
| "which code answered": every served tool now | `docs/design/payload.md` | doc size budget | R5 | 1/1 |
| M0: re-verify result, schema pointer, Round-6 numbers pending X1 | `docs/tasks/483_verification-and-field-gaps.md` | doc size budget | R4, AC2 (X1) | 1/1 |
| status row | `docs/BACKLOG.md` | `tests/test_backlog_bookkeeping.py` | C3 | 1/1 |
| spend row | `docs/TOKEN_LEDGER.md` | `tests/test_backlog_bookkeeping.py` | C3 | 1/1 |
| frontmatter + working doc | `docs/tasks/489_impact-scorecard-baseline.md` | `tests/test_doc_size_budget.py` | C3 | 1/1 |
| a lesson, if one is earned (DEFER: written as a ```` ```deferred ```` block under Phase 5) | `docs/LESSONS.md` | none identified (deferred, not edited here) | C3 | 0/1 |

**Recalled type-2 handles**

| # | Handle | Answer |
|---|---|---|
| 1 | `the-baseline-runs-what-the-ac-names` | traced — `Grep "the-baseline-runs-what-the-ac-names" docs/LESSONS.md` → `63:- type: 2 (process) · handle: \`the-baseline-runs-what-the-ac-names\`` under `### 478-C1 — when the AC is the gate's verdict, the baseline runs the gate, not only the test command`. Folded: AC2's "before" is the anchor run, so no fixture number is ever written into 483 — X1 holds AC2 until the Round-6 JSON exists. |
| 2 | `a-baseline-needs-a-frozen-tree` | traced — `Grep "a-baseline-needs-a-frozen-tree" docs/LESSONS.md` → `409:- type: 2 (process) · handle: \`a-baseline-needs-a-frozen-tree\`` under `### 411-C1 — a baseline run in the checkout being edited measures no tree`. Folded: the report heads with the window and `collector_version`, and splits by `server_build`, so a baseline names the tree that answered. |

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- **Rule compliance.** R1.2/R1.8 one seam, no registry; R2.4 synthetic `tmp_path` fixture, anonymous labels,
  `tests/test_no_client_identifiers.py` runs; R4.2 the stamp is the cached process identity; R5.5 one owner of
  the keys; R5.11 the script validates its whole input before printing; R6.5 the new tests fail at base (no
  script; 9 tools unstamped); R6.7 the sweep derives from `TOOL_NAMES`; R7.5 comments ≤ 3 lines; R9.4 CHANGELOG.
- **Proving test.** `pytest -q tests/test_impact_scorecard.py tests/test_server_build_on_payloads.py::test_every_served_tool_names_its_build`
  — fails at base (the script does not exist; 9 tools answer without `server_build`), passes after.
- **Regression guards:** `tests/test_server_build_on_payloads.py::test_a_minimal_answer_names_no_build`

**Verification plan**

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| R5 every served answer names its build (I1–I26, one assertion per tool) | integration (the serve seam) | integration — MCP `Client` over `build_server` | n/a | ✅ |
| H5 minimal stays unstamped (223) | integration | integration — same client, `detail_level="minimal"` | n/a | ✅ |
| AC1 the table prints 483's rows | integration (CLI) | integration — the script run as a subprocess | n/a | ✅ |
| R3 split by server build, not by date | integration (CLI) on real collector output | integration on a synthetic fixture | authored | ❌ → X1 |
| R10a a PR could not answer when it names any theme A–F | logic | integration — subprocess, exact `k/n` | n/a | ✅ |
| R10b one column per anchor, no pooled column | logic | integration — header asserted | n/a | ✅ |
| R10c n < 30 → "trend only" | logic | integration — a 29 and a 30 cell | n/a | ✅ |
| R10d unstamped → `unknown` bucket, never dropped | logic | integration — `null` build counted under `unknown` | n/a | ✅ |
| C1 counts and shapes only | logic | integration — an extra key (e.g. a query text) exits 2 | n/a | ✅ |
| AC2 numbers in 483 with host and date | e2e (the anchors' data) | manual-recorded | n/a | ❌ → X1 |
| AC3 no anchor data; R2.4 test passes | logic | unit — `tests/test_no_client_identifiers.py` | n/a | ✅ |

R3 is the one input-shape-dependent row: whether the real collectors' output buckets sensibly cannot be
written down before it exists. No real corpus is configured (`real_corpus_path: null`); it rides X1.

**Coverage-gap exclusions**

| # | Item | Risk tier | Why deferred | Follow-up | expiry | seen |
|---|---|---|---|---|---|---|
| X1 | R1 + AC2 + R3 on real data: the Round-6 collection, the scorecard's first real run, its counts in 483 | medium | the anchors' JSON stays on the maintainer's hosts (W3a, human-approved) | run `python scripts/impact_scorecard.py <path>` and record the counts in 483 with host and date | `expiry: the maintainer hands over the Round-6 JSON path` | `seen: 489` |

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 1 input-shape-dependent AC(s) | 0 proven on a real corpus`

- **Rollback.** Revert the PR's commits: the stamp adds keys only (no contract, schema or index change, no
  rebuild); the script and tests are new files. **Porting:** one repo (`app`).
- `SCOPE: M` (re-affirmed: 4 code/test files + 6 doc files; no tier crossed).

## Phase 3 — execute

Build stage resumed on the stacked base `feat/487-local-adoption-meter@d16e48ff` (Steps 0–1 re-run: contract
re-written against that base, RECONCILE t0 `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`,
re-bound at gate2; BASELINE re-captured above). 487's `adoption.wrap` sits outside `fit.wrap`; the stamp sits
inside `framed`, so the two do not meet. Implemented in the main loop (no `implementer` dispatch).

- `b2dec3e6` `stamped()` in `serve()`; `test_every_served_tool_names_its_build` (26) and
  `test_a_minimal_answer_names_no_build` (25: every tool but `get_index_status`, whose builder stamps
  minimal too — the identity's home) plus a table-covers-`TOOL_NAMES` guard.
- `c2956089` `scripts/impact_scorecard.py` and `tests/test_impact_scorecard.py` (15).
- Docs: `docs/design/payload.md`, 483 M0 note (and the "unverified" line it settles
  dropped), BACKLOG row removed, frontmatter `status: done`.

**Design deviation (recorded).** The sweep's arguments are its own 16-entry table on `indexed_repo`, not
`tests/test_untrusted_output.CALLS`: that module imports `fcntl`, so reusing it would stop the whole stamp
file importing on Windows. The table is checked to cover `TOOL_NAMES` exactly (R6.7).

**Second deviation (gate).** The planned CHANGELOG *Unreleased* line is dropped: the Docker gate failed
`test_wiki_release` (the top heading may not be *Unreleased*; entries are written at release), and R9.4
does not fire, since `tests/fixtures/tool_manifest.json` is unchanged. The change list shrinks by one path.

Fails-without, on the stacked base: with `code_atlas/main.py` at `d16e48ff`, the same 30 files read
83 failed, 535 passed, 60 errors; the failure-set diff against the run below is NEW: [] · GONE: the 11
`test_every_served_tool_names_its_build` cases (architecture_overview, build_or_update_index,
check_architecture_rules, check_column_defaults, class_diagram, compute, diff_architecture,
generate_onboarding, guided_tour, trace_capability, verify_refs). 11, not 9: the two writers (I2, I22)
were the inventory's "not probed" items.

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider -n auto <every tests/ file calling build_server, 30> -rfE
72 failed, 546 passed, 1 skipped, 2 warnings, 60 errors in 248.49s (0:04:08)
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_impact_scorecard.py \
    tests/test_server_build_on_payloads.py tests/test_backlog_bookkeeping.py tests/test_doc_size_budget.py \
    tests/test_no_client_identifiers.py tests/test_release_discipline.py tests/test_agent_chain_budget.py -n auto
3 failed, 450 passed in 41.15s
Ran at 2cb09443b0fb9099a4593fda2886884d87839c93
```
The 72 + 60 are this host's adapter-launch failures (BASELINE). The 3: the 489 ledger row (written at
finalise) and its companion guard; the plugin-hook skew test, red at the base too on this host. ruff
check clean; `ruff format --check` flags only lines that predate this change; mypy clean.

Verification sweep: `git diff --name-only d16e48ff` + working tree = 9 paths, all in the approved list;
`docs/TOKEN_LEDGER.md` lands at finalise; `docs/LESSONS.md` is DEFERred (block under Phase 5).
Design conformance: approach (1) and (2) as written; one deviation above.

## Phase 4 — review

`REVIEWER: OFF` (`--no-reviewer`). Challenger: 1 dispatch, ticket-blind (raw ticket + `git diff d16e48ff
2cb09443`), then one resume carrying W2(a), W3(a) and X1 verbatim. Round 1 read 5 met, 1 not met, 2 can't
tell (the Round-6 freeze and 483 numbers — X1; the six "not from the collectors" rows — W2a); the resume
re-judged them against those decisions.

`CHALLENGER VERDICT: 8 requirement(s) rebuilt | 6 met | 2 not met | 0 can't tell | 2 not-met covered by a recorded exclusion`

Both not-met are X1 (R1 freeze, AC2 numbers in 483). Scope: none beyond the change list. Its note — the
stamp could break a test asserting an exact key set — is covered by the 30-file run above (NEW: []);
Docker re-runs the suite before the PR. Proving test green at head, red at base (Phase 3).

Reviewed at 2cb09443b0fb9099a4593fda2886884d87839c93

## Phase 5 — finalise

DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean
      result carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — ran: round 1 plus one resume with the human's W2(a)/W3(a) answers and X1.
  2. UNCHECKED AGENT CLAIMS: 0 in the contract. Not human-confirmed: H5 (minimal stays unstamped), row D
     printed as "not from the collectors", the sweep's own argument table (design deviation, Phase 3).
  3. BUDGET: call-count ceiling unknown — no token budget given at handover. Main loop unmeasured.
  4. X1 open: no Round-6 collection, no real-data run, no numbers in 483 — the maintainer's step.
  5. Host: native Windows; 72 failures + 60 errors in served-path tests are platform (BASELINE) and mask
     the build tool's served answer here. Docker gate at `b45f4a79`: **GATE RED** — 26 failed · 6,735
     passed · 9 skipped · 16 errors. One was this change (`test_wiki_release`, the *Unreleased* heading;
     fixed, Phase 3). The rest are git-dependent sweeps that cannot read a worktree's `.git` file inside
     the container; on the host they pass (339 of 340, the one a Windows-only wiki test). No green gate.
  6. Stacked on 487 (PR #238): contract, baseline and evidence re-bound to `d16e48ff`; the plan-stage
     spike ran on `main@2bf647bb` and is superseded by the Phase 3 run.
  7. Post-merge: `git fetch origin`, save `gh pr view <PR> --json state,headRefOid,mergeCommit` to a file,
     then `reconcile.py run .mango/run-contract-489.txt --phase post-merge --pr <file>` — the human's step.
  8. Deferred to the human: the lesson below (DEFER `docs/LESSONS.md`); any tracker transition.
  9. This list is the one artifact nothing can check.

```deferred docs/LESSONS.md
### 489-C1 — an inventory's "not probed" rows are where its count is wrong

- type: 2 (process) · handle: `an-unprobed-row-is-an-unknown-not-a-pass`
- status: proposed · seen: 489
- evidence: the R4 inventory probed 24 of 26 tools and called 9 unstamped, leaving the two writers
  "not probed". The fails-without run through the real seam found 11 — both writers too. Count an
  unprobed row as unknown in the total, and let the seam's test settle it.
- destination: first sighting.
```

`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

### Cost ledger

| Phase | Dispatch | Fresh tokens |
|---|---|---|
| refine | exposure-checker (`challenger`) | 61,245 (host-reported total) |
| analysis + design + execute | none (main loop) | 0 |
| review | `challenger` round 1 + one resume | 74,242 (host-reported total after the resume; round 1 alone 72,442) |
| all | main loop | unmeasured |

`LEDGER TOTAL: 135,487 subagent tokens (main loop unmeasured) · top cost driver: review/challenger`
