---
id: 545
slug: suite-wall-clock
title: Cut the time of the suite, the gate and CI
phase: 2
milestone: "Maintenance"
status: done
depends_on: [543]
---

## Goal

The local Linux gate and CI's longest job take clearly less time, with every test still run and no check loosened.

## Finding

Measured 2026-12-31 in the Linux test image, 11 workers of a 16-thread laptop.

- `pytest` is 677 to 748 s of a 12 to 20 minute gate. CI answers in 3 min 21 s to 4 min 10 s; its longest job is shard 2/4 (up
  to 231 s).
- `tests/shard_weights.json` is from 481: 276 of 454 test files have no weight. Four files hold 31% of the weighted time.
- `tests/test_wiki_stale.py` runs 184 s alone, 152 s of it CPU. Three of its tests spend 40 of 45 s inside 21 starts of
  `python -m code_atlas.query`, about 1.9 s each. The adapters and git take under 1 s together.
- `python -m code_atlas.query --help` takes 1.9 s and imports 1,511 modules; `import code_atlas.indexer` takes 0.2 s. The
  difference is `fastmcp`, imported at the top of `query.py`, `ref_check.py`, `tools/prompts.py` and `main.py`.
- Users pay the same 1.9 s: the wiki kit starts this command for each question.

## Scope / Deliverables

- A mode of `code-atlas query` that asks no MCP tool does not import `fastmcp`.
- The slowest test files stop repeating the same expensive set-up where the tests do not need their own copy.
- `tests/shard_weights.json` is rebuilt from a fresh whole-suite report, and CI's shards are balanced by it.
- The gate prints where its time went (seconds per step), so the next slow step is seen without a profile.

## Acceptance criteria

- `code-atlas query --snapshot-symbols`, `--changed-since`, `--linked-files`, `--table-uses`, `--verify-refs`,
  `--undocumented`, `--adoption` and `--curated-code` import no `fastmcp`: a test proves it for each.
- Payloads and exit codes of `code-atlas query` are unchanged.
- The whole suite, same image, same 11 workers, before and after, with the same tests collected (new ones added): the
  measured seconds are recorded here, and the time falls by at least 25%.
- `scripts/gate.sh` prints `GATE GREEN` on the head, and prints seconds per step.

## Constraint

- No test is removed, skipped or loosened. No new dependency.
- `fastmcp` stays the only way a tool is asked: `--batch`, `--tool` and the claim modes still go through the server.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-31
- **Current phase:** finalise
- **Next action:** the maintainer reviews the PR and merges it after #314, with a merge commit
- **Blocked on:** none
- **KEY:** 545 · **work_doc_mode:** embed · Run mode: `/mango:autorun 545 --base feat/543-curated-wiki-changed` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `fix/545-suite-wall-clock` stacked on `feat/543-curated-wiki-changed@403d7e5e` (PR #314).
- RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- **Order, stated:** the product change and two test files (`528874f1`) were written before phases 0–2 were recorded here.
- Budget: call-ceiling unknown (the ledger holds no call counts); token budget unknown.

## Phase 0 — refine

`PREMISE: 13 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 6 claim(s) surfaced | 1 by symbol | 5 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 10 unresolved surfaced | 0 want-decision asked | 10 how-decision resolved+cited | 0 ASSUMED | skip: no`

Checked: 3 paths (`tests/shard_weights.json`, `tests/test_wiki_stale.py`, `scripts/gate.sh`), 2 modules that import `fastmcp`
(`ref_check.py`, `tools/prompts.py`), 8 flags of `code-atlas query`; all resolve at the base.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | how much CI's longest job must fall | how | the bar is the 25% of the third AC; CI has none in the ticket, so its times are reported, not promised |
| H2 | more shards or runners | how | no: Scope 3 names the weights only; the shard count stays 4 |
| H3 | which run is the baseline | how | one `pytest -q -n 11 --dist loadfile` on the base in the test image, nothing else running (AC 3 "same image, same 11 workers") |
| H4 | if 25% is out of reach | how | say so with the number; the bar is not renegotiated here (AC 3) |
| H5 | may a test ask in process instead of starting the command | how | no: Constraint 1 "loosened"; `test_wiki_stale.py` names the real start as its proving path |
| H6 | which files are "slowest" | how | the top of the baseline report by summed seconds, where a set-up repeats per test (Scope 2) |
| H7 | `--refs-diff`, not in the AC's list | how | covered: Scope 1 says every mode that asks no tool |
| H8 | `--batch` stays slow | how | yes: Constraint 2 |
| H9 | a guard for old weights | how | not asked; Scope 3 is a rebuild |
| H10 | the form of the gate's seconds | how | seconds on each step's own line, the total on the summary line (Scope 4) |

**Exposure-checker:** 1 ticket-blind dispatch, 10 found (→ H1–H10), and one false statement in the ticket: no hook starts
`code-atlas query`. The Finding is corrected.

Recalled (advisory): `count-the-cost-not-the-clock` · `the-baseline-runs-what-the-ac-names` · `a-baseline-needs-a-frozen-tree` ·
`a-named-value-in-the-ticket-is-the-bar` · `a-rewrite-after-the-last-run-is-untested` · `symbol:code_atlas.tools.get_index_status.create`.

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Finding · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=2 R=4 G=1 AC=4`

`CLARIFICATION: 10 raised | 10 self-resolved (cited) | 0 for human decision`

`STRUCTURE: native`

| ID | Verbatim | Interpretation | Status |
|---|---|---|---|
| G1 | "clearly less time, with every test still run and no check loosened" | AC3 is the measure; CI times reported | in scope |
| R1 | "A mode … that asks no MCP tool does not import `fastmcp`" | nine modes, `--refs-diff` included (H7) | in scope |
| R2 | "stop repeating the same expensive set-up" | module-scoped builds, one copy per test | in scope |
| R3 | "`tests/shard_weights.json` is rebuilt from a fresh whole-suite report" | from the after run | in scope |
| R4 | "The gate prints where its time went" | H10 | in scope |
| AC1 | "import no `fastmcp`: a test proves it for each" | one parametrised case per mode | in scope |
| AC2 | "Payloads and exit codes … unchanged" | the existing query tests stay as they are | in scope |
| AC3 | "the time falls by at least 25%" | ≤ 520 s against 694 s | in scope |
| AC4 | "`GATE GREEN` on the head, and prints seconds per step" | the gate's own output | in scope |
| C1 | "No test is removed, skipped or loosened. No new dependency." | same test ids, new ones added | in scope |
| C2 | "`--batch`, `--tool` and the claim modes still go through the server" | H8 | in scope |

| AC | Falsifiable form | Verdict |
|---|---|---|
| AC1 | `"fastmcp" in sys.modules` after the mode ran is false, and true after a tool mode | falsifiable |
| AC2 | `tests/test_query_cli.py` and the kit's tests pass with their assertions unedited | falsifiable |
| AC3 | seconds after ÷ 693.97 ≤ 0.75, and every base test id is in the after report | falsifiable |
| AC4 | the gate's last line; a number of seconds on each step line | falsifiable |

**Cause.** `code_atlas/query.py` imported `fastmcp` (and, through `ref_check.py`, `tools/prompts.py` and `main.py`, the whole
server) at the top, so each start paid about 1.5 s for modes that read SQLite only. The wiki tests start it per question.
In the image: `python -c pass` 41–44 ms, `import fastmcp` 862–956 ms, `import code_atlas.main` ~1,810 ms.

code graph: not available — the index is contract v21, the server v22; a rebuild was not run. Callers were found with grep.

`BASELINE: green — 7,760 passed, 9 skipped, no failure`

Ran at 403d7e5eac6312c1a121a3cbf3ae977e24e2bbd8 (pre-change)

```
$ pytest -q -n 11 --dist loadfile --junitxml=/root/before.xml
7760 passed, 9 skipped in 693.97s (0:11:33)
```

`TRACK: backend — 0/32 touched files under UI paths`

`RULE SECTIONS: 7 applicable — 7 by change-type | 0 by recalled handle — §R1.1 (core code) ✅ the two new modules branch on no language, §R1.2 (new module) ✅ no new seam: names and one middleware moved, §R6.4 (gate script) ✅ no grep-gate is edited, §R6.5 (new guard) ✅ a tool mode is the positive control, §R7.2 (docs) ✅ BACKLOG and the ledger, §R7.5 (comments) ✅ at most 3 lines, §R7.6 (standing docs) ✅ CONVENTION's sentence is corrected in place`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `served_tools.py` holds the tool names and `CA_TOOLS` reading, `caller_roots.py` the one middleware `ref_check.py` held.
   Neither the names nor `ref_check.py` needs `fastmcp` any more; `main.py` re-exports the names.
2. `query.py` imports the client and the server where a tool is asked, and `entry.py` sends `code-atlas query` there before
   `main.py`, which needs the server library, is loaded.
3. `test_wiki_stale.py` and `test_killed_build_is_honest.py` build once per module and give each test its own copy.
4. `test_test_shards.py` keeps its five real collections and runs them at the same time.
5. `gate.sh` prints seconds on each step's line and the total.
6. The weights are rebuilt from the after report.
7. **Added after review round 2**, when a second pair of runs showed 17% and not the ticket's 25%: the wiki tests ask a query
   server that each test worker keeps loaded (`tests/warm_query.py`). Each question is still its own process, a fork, with the
   caller's arguments, environment, folder and streams. The two tests about the start itself keep the cold command.

### Rejected alternatives

- (a) Ask the graph in process in the wiki tests: faster, but it removes the start the tests exist to prove (H5).
- (b) A long-lived query daemon in the kit: a new moving part for users. Item 7 is a test helper only, and shares no state
  because it answers nothing itself.
- (c) More shards in CI: cost moves to runners, and the local gate stays slow (H2).

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| nothing else in the light path pulls `fastmcp` in | verified | AC1's probe reads `sys.modules` after the mode ran |

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | tool names, `CA_TOOLS` | `code_atlas/served_tools.py` | importers of `main.TOOL_NAMES` | R1 AC1 | 1/1 |
| 2 | the middleware | `code_atlas/caller_roots.py` | `test_ref_mismatch.py` | R1 AC1 | 1/1 |
| 3 | import both | `code_atlas/main.py` | names stay importable from it | R1 C2 | 1/1 |
| 4 | late imports | `code_atlas/query.py` | every mode | R1 AC1 AC2 | 1/1 |
| 5 | middleware out | `code_atlas/ref_check.py` | `main.py`, `query.py` | R1 | 1/1 |
| 6 | names from the light module | `code_atlas/tools/get_index_status.py` | none identified | R1 | 1/1 |
| 7 | type-only import | `code_atlas/tools/prompts.py` | none identified | R1 | 1/1 |
| 8 | proving tests | `tests/test_query_cli.py` | none identified | AC1 | 1/1 |
| 9 | proof collateral: new import path | `tests/test_ref_mismatch.py` | none identified | AC2 | 1/1 |
| 10 | build once | `tests/test_wiki_stale.py` | none identified | R2 C1 | 1/1 |
| 11 | build once | `tests/test_killed_build_is_honest.py` | none identified | R2 C1 | 1/1 |
| 12 | collect in parallel | `tests/test_test_shards.py` | none identified | R2 C1 | 1/1 |
| 13 | seconds per step | `scripts/gate.sh` | readers of its output | R4 AC4 | 1/1 |
| 14 | its test | `tests/test_ci_and_gate_agree.py` | none identified | R4 AC4 | 1/1 |
| 15 | rebuilt weights | `tests/shard_weights.json` | CI's shards | R3 | 1/1 |
| 16 | who knows the names | `docs/CONVENTION.md` | none identified | R1 | 1/1 |
| 17 | release line | `CHANGELOG.md` | none identified | R1 | 1/1 |
| 18 | bookkeeping | `docs/BACKLOG.md` | none identified | G1 | 1/1 |
| 19 | bookkeeping | `docs/TOKEN_LEDGER.md` | none identified | G1 | 1/1 |
| 20 | the count | `AGENTS.md` | none identified | AC3 | 1/1 |
| 21 | the lesson | `docs/LESSONS.md` | none identified | G1 | 1/1 |
| 22 | ticket and this doc | `docs/tasks/545_suite-wall-clock.md` | none identified | AC3 | 1/1 |
| 23 | proof collateral: the count of core modules, +2 | `tests/test_core_is_language_agnostic.py` | none identified | R1 | 1/1 |
| 24 | proof collateral: the same count | `tests/test_sql_confinement.py` | none identified | R1 | 1/1 |
| 25 | the command's thin entry (review round 1) | `code_atlas/entry.py` | the installed `code-atlas` command | R1 AC1 | 1/1 |
| 26 | names that entry | `pyproject.toml` | the installed `code-atlas` command | R1 AC1 | 1/1 |
| 27 | the warm query (approach 7) | `tests/warm_query.py` | wiki tests | AC3 C1 | 1/1 |
| 28 | the wiki tests ask it | `tests/conftest.py` | wiki tests | AC3 C1 | 1/1 |
| 29 | warm equals cold, 10 cases; ends with its caller | `tests/test_warm_query.py` | none identified | AC2 C1 | 1/1 |
| 30 | the `cold_query` marker is under `[tool.pytest.ini_options]`, row 26's file; one test marked, docstring | `tests/test_wiki_anchor.py` | none identified | C1 | 1/1 |
| 31 | docstring | `tests/test_wiki_before_change.py` | none identified | C1 | 1/1 |
| 32 | docstring | `tests/test_wiki_records.py` | none identified | C1 | 1/1 |

`HANDLES: 5 recalled | 3 traced (command + result) | 2 does not apply (reason) | 0 unanswered`

- `count-the-cost-not-the-clock` — traced: AC1 counts an import, never a time. `git grep -n "fastmcp' in sys.modules" 403d7e5e
  -- tests`
  prints only `tests/test_wiki_rules_on.py:325` at the base; `tests/test_query_cli.py` adds the probe.
- `the-baseline-runs-what-the-ac-names` — traced: before and after are the same command, above and in Phase 3.
- `a-baseline-needs-a-frozen-tree` — traced: both runs are in a container on a clean clone; `git log --oneline -1` there
  printed the SHA stamped.
- `a-named-value-in-the-ticket-is-the-bar` — does not apply because the ticket's value (25%) is used as it stands.
- `a-rewrite-after-the-last-run-is-untested` — does not apply because the gate runs on the head after the last code edit.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 | runtime (a real process) | `test_a_mode_that_asks_no_tool_does_not_import_fastmcp` | authored | ✅ |
| AC2 | integration | the existing `tests/test_query_cli.py` and wiki tests | authored | ✅ |
| AC3 | runtime | the two whole-suite runs | n/a | ✅ |
| AC4 | runtime | `test_the_gate_prints_the_seconds_each_step_took`, the gate's output | n/a | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test**

`pytest -q tests/test_query_cli.py tests/test_ci_and_gate_agree.py -k "fastmcp or seconds"`

**Regression guards:** `test_a_mode_that_asks_a_tool_does_import_fastmcp` (the positive control holds at base by design).

**Rollback:** revert the merge commit; no stored data, contract or schema change. One repo.

- **Gate 2 status:** cleared — closed on artifacts under autorun


## Phase 3 — execute

- Branch `fix/545-suite-wall-clock`, cut from `403d7e5e`. Implementer: main loop (not dispatched).
- Commits: `528874f1` and `19fd3f92` the change and its tests · `29053e37` this doc through design · `6d188314` the count of core
  modules · `5fc3897d` the weights · `a621d980` lesson, ledger, CONVENTION, CHANGELOG · `c501cad4` the shard test keeps its
  five real collections · `bdd91479` the `code-atlas` command itself (review round 1) ·
  `ebc4ff94` two minors of round 2 · `f81c1092`, `265d792e` the warm query · `b2f38944` the weights · `b987c175`, `db808eb6`
  round 3's findings.
- **Verification sweep.** *File axis:* `git diff --name-only 403d7e5e..db808eb6` ⊆ rows 1–32 ✅. *Behaviour axis:* approach
  1, 3, 5, 6 implemented as approved; approach 2 and 4 changed after review, and 7 was
  added; all recorded above.

| Approved bullet | What was implemented | `path:line` | Surfaced to review |
|---|---|---|---|
| Approach 2: late imports in `query.py` | also `entry.py`: the installed command imported `main.py` first | `code_atlas/entry.py:6` | round 2 |
| Approach 7 (added) | the warm query for the wiki tests | `tests/warm_query.py:1` | round 3 |

**Fails without the change** — the base's code with this branch's two test files:

Ran at 403d7e5eac6312c1a121a3cbf3ae977e24e2bbd8 (pre-change)

```
$ pytest -q tests/test_query_cli.py tests/test_ci_and_gate_agree.py -k "fastmcp or seconds"
10 failed, 1 passed
```

The one pass is the positive control. With `bdd91479`'s code but the old entry point in `pyproject.toml`, the nine modes
fail again: `9 failed, 1 passed in 14.45s`.

**After:** the gate below ran these on the final code. The warm query's own tests, broken on purpose: without `os.chdir` 4 fail;
without the caller-gone check `test_a_question_ends_with_its_caller` fails; without the worker-gone check
`test_the_server_ends_with_its_worker` fails.

**The whole suite, before and after** — the same container, `pytest -q -n 11 --dist loadfile`, never two at once:

| Code | Seconds | Tests |
|---|---|---|
| base `403d7e5e`, run 1 | 693.97 | 7,760 passed, 9 skipped |
| base `403d7e5e`, run 2 | 607.69 | 7,760 passed, 9 skipped |
| `bdd91479`: light modes, shared set-up | 502.54 | 7,785 passed, 9 skipped |
| `265d792e`: and the warm query | 300.23 | 7,793 passed, 9 skipped |

Against the **faster** base run that is 17% for the product change with the shared set-up, and **51%** with the warm query. So most
of the gain is a faster test harness, not a faster product. Runs of one commit differ by up to 13% on this laptop. All 7,769
base test ids are
in the after report, one of them under a new name (`test_the_module_form_routes_query`).

CI's shards, in seconds of test time by the after report's own numbers: 733, 744, 722, 740 with the new weights.

- **Design-invalidation / re-gate:** none.

## Phase 4 — review

- **reviewer** (`REVIEWER: ON`, `reviewer`): round 1 on `a621d980`, changes requested, a conditional LGTM: this doc's phases, the
  count in `AGENTS.md`, and `test_test_shards.py` weaker than the ticket allows (fixed in `c501cad4`). Round 2 on
  `bdd91479`: LGTM, two minors, taken. Round 3 on `b2f38944`: changes requested, a conditional LGTM: a hung question outlived its
  caller, and one test could not fail for its folder half; both fixed, with the two minors. LGTM on both fixes and on the last
  test (`db808eb6`).
- **challenger** (`CHALLENGER: ON`, ticket-blind): round 1 on `a621d980` found 6 met, 2 not met, 4 can't tell. Not met: the
  `code-atlas` command still imported the server, and the test did not go through that command. Fixed in `bdd91479`. Round 2
  on `bdd91479`: 9 met, 0 not met, 3
  can't tell. Round 3 on `b2f38944`: 10 met, 2 can't tell: CI had not run, and the gate was still running. It asked for four more
  warm-equals-cold cases and four docstrings; both done.

`CHALLENGER VERDICT: 12 requirement(s) rebuilt | 10 met | 0 not met | 2 can't tell | 0 not-met covered by a recorded exclusion`

- **Scope:** diff ⊆ rows 1–32.
- **Measured proof:** `PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not
  green@head | 0 flaky | 1 could-not-run`
  — the script has no reader for pytest; the by-hand proof is in Phase 3.
- **Gate** — in the Linux test image, from a bundle of this branch:

Ran at db808eb6fe0c2e1c25488abf33ab8fd72543130c

```
$ sh scripts/gate.sh
  PASS   399s  pytest -q (whole files per worker, 481)
  29 passed · 0 failed · 0 skipped · 455 s
GATE GREEN — all 29 checks passed
```

7,799 passed, 9 skipped. At `bdd91479`, before the warm query, the same gate took 701 s.

- **Ph3/4 proven by:** R1, AC1 — `test_a_mode_that_asks_no_tool_does_not_import_fastmcp` (9 cases, through the installed command's
  target) · C2 — `test_a_mode_that_asks_a_tool_does_import_fastmcp` · AC2 — `tests/test_query_cli.py` and the kit's tests,
  assertions unedited · G1, R2, AC3 — the runs above · R3 — the shard sums above · R4, AC4 —
  `test_the_gate_prints_the_seconds_each_step_took` and the gate's output · C1 — test ids compared: 0 of the base's gone, one
  renamed. `12/12`.
- **Verdict:** LGTM after round 3's findings landed. Reviewed at db808eb6fe0c2e1c25488abf33ab8fd72543130c · reviewed files:
  the 32 of
  the change list · working doc `docs/tasks/545_suite-wall-clock.md`.

## Phase 5 — finalise

`CLAIMS: 2 claim(s) from 2 lesson entr(ies) | T1=0 T2=2 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 1 recurring | 0 superseded (0 retired) | 1 promotion candidate(s)`
`FALSIFY: 2 candidate(s) checked | 2 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 1 type-2 claim(s) with seen ≥ 2 | 1 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 1 proposed | 0 human-ratified | destinations: docs/AGENT_BRIEF.md | mango files written: 0`

Lessons: 545-C1 (new) and 412-C1 (`a-new-parameter-meets-the-surface-guards`, sixth sighting: two new core modules met the same two
count pins). Its proposal to widen AGENT_BRIEF P5 waits for the maintainer: `/mango:promote`.

### Cost ledger

| Phase | Dispatch | Tokens |
|---|---|---|
| refine | exposure-checker | 90,699 |
| review | `reviewer` round 1 | 135,544 |
| review | `challenger` round 1 | 121,439 |
| review | `reviewer` round 2 | 93,964 |
| review | `challenger` round 2 | 138,462 |
| review | `reviewer` round 3 | 134,024 |
| review | `challenger` round 3 | 163,632 |
| review | `reviewer` round 3, the fixes | 142,256 |
| review | `reviewer` round 3, the last test | 143,958 |
| all | main loop | unmeasured (the host does not surface it) |

`LEDGER TOTAL: 1,163,978 · top cost driver: review/challenger round 3`

### Not verified, or done differently

- The product change was written before phases 0–2 were recorded here. Approach 7 was added after Gate 2, to reach the ticket's 25%.
- CI's times come from the PR's own run, so the PR opened as a draft with two requirements at "can't tell" (the gate, CI).
- The run contract's path list was bound before rows 23–32 were added.
- Other work ran on the laptop during the gate, so its seconds are an upper bound.
- `--batch` and a tool question still pay the server's start, by constraint. An editable install keeps the old launcher until it is
  reinstalled.
