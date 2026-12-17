---
id: 492
slug: changed-symbols-base-head
title: "0.15 child 1: the symbols a change touched, base..head, from a /2 snapshot and the live index"
phase: 2
milestone: "Factory sensor 2027"
status: done
depends_on: [488]
---

> Child 1 of epic [484](484_factory-structural-sensor.md)'s 0.15 step. Where base and head are read
> is decided in [`design/review-change.md`](../design/review-change.md) (488); this ticket builds it.

## Goal

Given a merge-base snapshot and an index at head, list every symbol the change added, removed,
moved, or changed in signature or body. Each removed or changed symbol carries the RESOLVED callers it
had at base, so child 2 can judge them without a second index.

## Why

- No tool takes a change today (484 *Why*). `compare` (384) judges symbols the caller names, by
  qname or path; nothing derives the subject from `base..head`.
- Child 2 (callers outside the diff) needs the base's callers. The base index is gone once the
  head is built, so they must ride in the snapshot. That is format `code-atlas-symbols/2` (488).

## Scope / Deliverables

1. Snapshot format `code-atlas-symbols/2`: `/1` plus, per symbol, its RESOLVED callers at base.
   Read with one batched `edges_by_targets(…, RESOLVED)` call per 500 symbols, through `GraphStore`.
   No store change (R1.4).
2. `/1` snapshots still read; a `/1` base gives no callers, and says so. It never answers
   "no callers".
3. The changed-symbol set for `base..head`: the files git reports changed between the snapshot's
   `rev` and the index's `last_commit`, judged by `compare`. A file edited since the build stays
   `unknown` (384's `drifted` rule).
4. Expose it where `compare` already is (`code-atlas query`), without a new MCP tool. The tool is
   child 5.

## Acceptance criteria

- A fixture repo with two commits gives the expected added / removed / moved / signature / body
  rows, and the same rows on a second run (R4.2).
- A removed symbol with a RESOLVED caller at base lists that caller. A HEURISTIC-only caller is not
  listed as resolved.
- `/1` round-trips unchanged. The `/2` callers pass costs one batched `edges_by_targets` read per
  500 symbols, counted in a test, not timed (maintainer, 2026-12-17; LESSONS `count-the-cost-not-the-clock`).

## Constraint

- `contract_version` stays 21: a snapshot format is not the adapter contract (488 *The stamp*).
- No language branch (R1.1); comments ≤ 3 lines (R7.5).
- Anchor timings are 488 X1's, not this ticket's.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-17
- **Current phase:** finalise
- **Next action:** maintainer reviews and merges the PR; then post-merge RECONCILE
- **Blocked on:** —
- Gate 0: cleared — j = 0 (W1 answered by the human, 2026-12-17)
- **KEY:** 492 · **work_doc_mode:** embed · Run mode: `/mango:autorun 492` (attended) — `REVIEWER: ON` ·
  `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/492-changed-symbols-base-head` from `main@1471fdb5`. Contract `.mango/run-contract-492.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 8 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 4 claim(s) surfaced | 1 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 7 unresolved surfaced | 1 want-decision asked | 6 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `compare` (`code_atlas/symbol_changes.py:113`), `symbol_changes.snapshot` (`:79`),
`GraphStore.edges_by_targets` (`code_atlas/store.py:2482`), `last_commit` (`store.py:41`), `code-atlas query`
(`code_atlas/query.py`), 384's `drifted` rule (`symbol_changes.py:121-124`), `design/review-change.md`, epic 484.

By symbol: `symbol:code_atlas.symbol_changes.snapshot` (472-C1) — a snapshot's file set is not the repo's file set.
By handle: `count-the-cost-not-the-clock` (482-C1) — the `/2` cost is counted, not timed (W1);
`a-closed-vocabulary-is-checked-by-membership` (421-C1) — the snapshot format is read by membership of a named set;
`a-new-parameter-meets-the-surface-guards` (412-C1, seen 5) — a new `query` flag meets the surface tests.

The exposure-checker (1 ticket-blind dispatch) raised 6 decisions; each resolves by citation (H2–H7 below).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | **the `/2` performance bar** | resolved by human — counted: one batched `edges_by_targets` read per 500 symbols, asserted in a test, never timed | AskUserQuestion, 2026-12-17; 482-C1 |
| H1 | `/1` or `/2` by default | how | `/1` stays the default; `/2` is opt-in. `wiki_kit/graph.py:21` exports the default on every run and `wiki_kit/stale.py:218` accepts only `SNAPSHOT_FORMAT` |
| H2 | which statuses the whole-diff mode lists | how | every verdict `compare(paths=…)` returns for the changed files, `unchanged` included, exit `NOT_HELD` when any is not unchanged — today's `--changed-since --path` contract (`query.py:340-366`) |
| H3 | how a `/1` base says "no callers" | how | each line carries `callers_base: null` and `callers_base_reason`; never `[]` (R5.6: an empty answer never passes as ok) |
| H4 | base and head cannot be compared (no `last_commit`, no git, unknown `rev`) | how | a usage failure naming the cause, never an empty list: `gitutil.changed_between` returns `None` for "git cannot answer, never a partial list" (`gitutil.py:331-333`); R5.6 |
| H5 | is `rev` checked to be the merge-base | how | no: the stamp and merge-base pinning are child 4 (design table row 4); each line keeps `rev_base` / `rev_now` (`query.py:363`) |
| H6 | renamed files | how | both ends are listed (`changed_between` uses `--no-renames`, `gitutil.py:338`), so `compare` judges the old path's symbols `moved` (`symbol_changes.py:176-190`) |
| H7 | does child 1 emit the stamp | how | no: child 4 (design table row 4, *The stamp*) |

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-17 | 492 opened as 484's 0.15 child 1; anchor work listed in BACKLOG *Waiting on the anchors* | agent, on the maintainer's "proceed with what code-atlas can do" |
| 2026-12-17 | W1: the `/2` cost is counted, not timed | by human (AskUserQuestion) |

## Phase 1 — analysis

`PREMISE: 8 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 4 claim(s) surfaced | 1 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)

`STRUCTURE: native` · working doc embedded below the separator (`work_doc_mode: embed`).

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=4 R=4 G=1 AC=3`

`CLARIFICATION: 7 raised | 7 self-resolved (cited: 6 by source, 1 by the human's W1 answer) | 0 for human decision`

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "list every symbol the change added, removed, moved, or changed … Each removed or changed symbol carries the RESOLVED callers it had at base" | a whole-diff verdict list; removed/changed rows carry the base's RESOLVED callers | `symbol_changes.py:113-153` | in scope |
| R1 | Scope 1 | "Snapshot format `code-atlas-symbols/2`: `/1` plus, per symbol, its RESOLVED callers at base … one batched `edges_by_targets` … per 500 symbols … No store change" | a `/2` export behind an opt-in flag (H1); callers read through `GraphStore`, no SQL added | `store.py:2482`; prototype `scripts/measure_review_change.py:55-68` | in scope |
| R2 | Scope 2 | "`/1` snapshots still read; a `/1` base gives no callers, and says so" | `read_snapshot` accepts both formats; `/1` rows answer `callers_base: null` + a reason (H3) | `symbol_changes.py:101-110` | in scope |
| R3 | Scope 3 | "the files git reports changed between the snapshot's `rev` and the index's `last_commit`, judged by `compare`. A file edited since the build stays `unknown`" | paths = `changed_between(rev, last_commit)` ∪ drifted; judged by `compare` | `gitutil.py:331-341`; `symbol_changes.py:121-124` | in scope |
| R4 | Scope 4 | "Expose it where `compare` already is (`code-atlas query`), without a new MCP tool" | `--changed-since SNAPSHOT` with no `--qname`/`--path` (today `query.py:498` refuses that) | `query.py:494-498` | in scope |
| AC1 | AC | "A fixture repo with two commits gives the expected added / removed / moved / signature / body rows, and the same rows on a second run (R4.2)" | an integration test: real git repo, two commits, full build at each, the five statuses asserted, two runs equal | — | in scope |
| AC2 | AC | "A removed symbol with a RESOLVED caller at base lists that caller. A HEURISTIC-only caller is not listed as resolved" | `/2` carries RESOLVED sites only; a HEURISTIC edge is absent from `callers` | `store.py:2490` (`confidence_tier`) | in scope |
| AC3 | AC | "`/1` round-trips unchanged. The `/2` callers pass costs one batched `edges_by_targets` read per 500 symbols, counted in a test" | `/1` output byte-identical to before; a spy counts `edges_by_targets` calls = ceil(symbols / 500) | W1 | in scope |
| C1 | Constraint | "`contract_version` stays 21" | no `contract.py` change | `contract.py` | in scope |
| C2 | Constraint | "No language branch (R1.1); comments ≤ 3 lines (R7.5)" | gated by `test_core_is_language_agnostic.py`; review reads comments | R1.1, R7.5 | in scope |
| C3 | Constraint | "Anchor timings are 488 X1's, not this ticket's" | no anchor number here | — | in scope |
| C4 | Rulebook (R7.2, R7.6) | "record the task's token spend" | task frontmatter, BACKLOG row, TOKEN_LEDGER row; `query.py` docstring names the new mode | R7.2 | in scope |

### AC validation

| AC | Stated value | Computed / falsifiable form | Verdict |
|---|---|---|---|
| AC1 | five statuses, two runs equal | assert each status on a named qname; `run1 == run2` | falsifiable |
| AC2 | RESOLVED listed, HEURISTIC not | assert the caller qname in `callers`; a HEURISTIC-only target has `[]` | falsifiable |
| AC3 | 1 read per 500 symbols | spy on `edges_by_targets`: calls == ceil(n / 500); `/1` text equal to the pre-change export | falsifiable |

No stated value mismatches a computed one.

### Gap analysis (enhancement)

- Base: `snapshot()` (`symbol_changes.py:79-98`) has no callers; the callers pass exists only in the measuring
  script (`scripts/measure_review_change.py:55-68`), so a second copy would drift — the product function replaces it.
- Head: `compare` judges only named subjects (`query.py:494-498` refuses none); nothing derives paths from `rev..last_commit`.
- `wiki_kit/stale.py:218` and `wiki_kit/lint.py:394` read snapshots: `/1` must stay the default and keep its constant.

code graph: `find_callers code_atlas.symbol_changes.read_snapshot` — `relation_unmodelled_for_language`, 0 results;
Grep: `code_atlas/query.py:517`, `wiki_kit/lint.py:394`, `scripts/measure_review_change.py:87`.
code graph: `find_callers code_atlas.symbol_changes.Symbol` — `code_atlas/symbol_changes.py:106` (`read_snapshot`), `:69` (`symbol_of`), RESOLVED.

Blast radius: `code_atlas/symbol_changes.py`, `code_atlas/query.py`, `scripts/measure_review_change.py` (reuses the
product pass), tests; `wiki_kit/*` read-only consumers stay on `/1`. Repos touched: `app` only.

`BASELINE: red — 2 failures in tests/test_query_cli.py (a closed pipe on Windows) and 20 errors in tests/test_wiki_stale.py (UnicodeDecodeError reading a subprocess in cp1252); the other 399 targeted tests pass`

```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_symbol_changed_since.py tests/test_query_cli.py \
    tests/test_wiki_stale.py tests/test_agent_surface_names_shell_route.py tests/test_core_is_language_agnostic.py \
    tests/test_sql_confinement.py tests/test_review_change_measure.py
2 failed, 399 passed, 22 warnings, 20 errors in 768.60s (0:12:48)
FAILED tests/test_query_cli.py::test_a_reader_that_closes_the_pipe_is_not_an_unreadable_index[a tool answer]
FAILED tests/test_query_cli.py::test_a_reader_that_closes_the_pipe_is_not_an_unreadable_index[a small snapshot written unflushed]
E   AttributeError: 'NoneType' object has no attribute 'split'
  UnicodeDecodeError: 'utf-8' codec can't decode byte 0xb7 in position 31: invalid start byte
Ran at 1471fdb5c0013d7c1367fb6260ec5d918baa25c9 (pre-change)
```
Host: native Windows 11, Python 3.13. The code under test equals base (`git diff --stat 1471fdb5 HEAD -- code_atlas
tests scripts wiki_kit` is empty). All 22 are platform baseline exclusions, not this change's; Docker runs once before the PR.

`TRACK: backend — 0/9 touched files under UI paths`

`RULE SECTIONS: 6 applicable — 5 by change-type | 1 by recalled handle — R1.1 (change-type: core module edit) ✅ statuses and callers are language-free; test_core_is_language_agnostic.py runs, R1.4 (change-type: a new store read) ✅ callers read through GraphStore.edges_by_targets, no SQL outside store.py; test_sql_confinement.py runs, R3.5 (change-type: a new published JSON shape) ✅ /2 takes its own constant beside /1, contract_version stays 21, R4.2 (change-type: new output) ✅ callers sorted per symbol and paths sorted, AC1 asserts two equal runs, R5.6 (change-type: an empty answer) ✅ a /1 base answers callers_base null with a reason, an undiffable base is a refusal, R7.2 (recalled handle: a-new-parameter-meets-the-surface-guards) ✅ the new flag lands in the brief and both skills via scripts/gen_skill.py`

`SCOPE: M` · `TIER: full`

## Phase 2 — design

### Approach

1. `symbol_changes.py` owns the callers pass: `resolved_callers(store, qnames)` reads RESOLVED `CALLER_KINDS` edges
   through `edges_by_targets`, one call per 500 qnames (moved from `scripts/measure_review_change.py:55-68`, which
   then imports it). `snapshot(..., callers=None)` writes `/1`; with a callers map it writes
   `code-atlas-symbols/2`, each entry carrying `callers: [[source_qname, file, line], …]`.
2. `read_snapshot` accepts either format by membership of `SNAPSHOT_FORMATS` (421-C1), strips each entry's
   `callers`, and returns them in the revision dict as `callers` — a map for `/2`, `None` for `/1`.
3. `attach_callers(verdicts, callers)` adds `callers_base` to every `removed` / `moved` / `signature_changed` /
   `body_changed` verdict; with a `/1` base it is `null` plus `callers_base_reason: "snapshot_has_no_callers"`.
4. `code-atlas query`: `--with-callers` (only beside `--snapshot-symbols`) writes `/2`. `--changed-since SNAPSHOT`
   with no `--qname`/`--path` judges the whole diff: paths = `gitutil.changed_between(snapshot rev, last_commit)`
   ∪ drifted, through the existing `compare`. No snapshot `rev` or no `last_commit` → `USAGE`; git cannot answer →
   `FAILED`; both name the cause on stderr. Every mode passes its verdicts through `attach_callers`.
5. `/1` stays the default export, so `wiki_kit` (`graph.py:21`, `stale.py:218`, `lint.py:394`) is untouched.

Statuses are `compare`'s closed vocabulary: an added symbol reads `unknown_at_base`, as `--path` already answers.

**Rejected alternatives.** (a) `/2` as the default export — `wiki_kit/stale.py:218` refuses any format but `/1`,
so every wiki run would break. (b) Callers attached at compare time from the live index — head's callers are not
base's; a removed symbol has none left to read (design `review-change.md`, base row). (c) A new `--diff` flag
instead of subject-less `--changed-since` — a second flag for one mode; today's subject-less form is a usage error
nobody relies on (`query.py:498`).

### Assumptions

- `changed_between` lists both ends of a rename and returns `None`, never a partial list, when git cannot answer — verified (`gitutil.py:331-341`).
- `edges_by_targets(confidence_tier="RESOLVED")` excludes HEURISTIC edges — verified (`store.py:2507`, `_tier_predicate`); AC2's test proves it end to end.
- The Python adapter links a same-module call RESOLVED and an attribute call on an untyped receiver HEURISTIC — novel-untested here; the AC2 test is integration-shaped (real adapter, real build) and fails if it is false.

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | `/2` format, `resolved_callers`, `read_snapshot` by membership, `attach_callers` | `code_atlas/symbol_changes.py` | `query.py:517`, `wiki_kit/lint.py:394`, `scripts/measure_review_change.py:87` read snapshots | R1 R2 AC2 AC3 | 1/1 |
| 2 | `--with-callers`, subject-less `--changed-since`, callers on every verdict line | `code_atlas/query.py` | `wiki_kit/graph.py:21` (default export unchanged); `tests/test_agent_surface_names_shell_route.py:50` (every flag taught) | R3 R4 G1 | 1/1 |
| 3 | import `resolved_callers` instead of a local copy | `scripts/measure_review_change.py` | `tests/test_review_change_measure.py` | R1 | 1/1 |
| 4 | teach `--with-callers` and the whole-diff form (source of the generated line, `gen_skill.py:392`) | `scripts/gen_skill.py` | the three generated files below | C4 | 1/1 |
| 5 | regenerated | `contrib/agent-brief.md` | brief size guards | C4 | 1/1 |
| 6 | regenerated | `contrib/skill/SKILL.md` | skill byte guard | C4 | 1/1 |
| 7 | regenerated | `contrib/claude-code/plugin/skills/code-atlas/SKILL.md` | skill byte guard | C4 | 1/1 |
| 8 | new tests (AC1–AC3) + proof collateral: the bare `--changed-since` `SystemExit` assertion becomes `USAGE` | `tests/test_symbol_changed_since.py` | none identified | AC1 AC2 AC3 | 1/1 |
| 9 | the whole-diff mode and `/2` | `docs/design/impact-and-claims.md` | tier 2, no budget | C4 | 1/1 |
| 10 | bookkeeping: working doc, BACKLOG row, ledger | `docs/tasks/492_changed-symbols-base-head.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py`, `test_doc_size_budget.py` | C4 | 1/1 |

Test blast radius (pre-change, by symbol and by flag):

```
$ grep -rn -E "read_snapshot|SNAPSHOT_FORMAT|code-atlas-symbols" code_atlas wiki_kit scripts tests
code_atlas/query.py:517:  base = symbol_changes.read_snapshot(json.load(handle))
scripts/measure_review_change.py:87:  _, base = symbol_changes.read_snapshot(json.loads(v1_text))
scripts/measure_review_change.py:152: "snapshot_format": symbol_changes.SNAPSHOT_FORMAT,
tests/test_wiki_lint.py:307:  data = {"format": "code-atlas-symbols/1", "rev": world.revision, "ref": None}
wiki_kit/lint.py:394:  _, symbols = symbol_changes.read_snapshot(data)
wiki_kit/stale.py:218:  if not isinstance(data, dict) or data.get("format") != symbol_changes.SNAPSHOT_FORMAT:
$ grep -rn -e "needs at least one" -e "changed.since" tests | grep -v test_symbol_changed_since
tests/test_agent_surface_names_shell_route.py:50:    assert "--batch" in flags and "--changed-since" in flags, flags
tests/test_review_change_measure.py:13:from tests.test_symbol_changed_since import Repo
tests/test_wiki_stale.py:278:  if not any(part.startswith("--changed-since=") for part in argv):
tests/test_wiki_stale.py:361:  assert tails[1] == ["--snapshot-symbols=-"]
Ran at 1471fdb5c0013d7c1367fb6260ec5d918baa25c9 (pre-change)
```

`SNAPSHOT_FORMAT` keeps its `/1` value, so `stale.py:218` and `test_wiki_lint.py:307` are unaffected; the
`measure` script's `snapshot_format` field keeps naming the `/1` export it times. `tests/test_symbol_changed_since.py:376`
(`pytest.raises(SystemExit)` for a bare `--changed-since`) is the one assertion the change breaks — row 8.

### Recalled handles

| Handle | Answer |
|---|---|
| `a-new-parameter-meets-the-surface-guards` (412-C1) | traced — `tests/test_agent_surface_names_shell_route.py:47-55` requires every parser flag in the brief and both skills; `--with-callers` therefore rides rows 4–7 |
| `a-closed-vocabulary-is-checked-by-membership` (421-C1) | traced — the grep above: one reader (`read_snapshot`) gains `/2` by membership of `SNAPSHOT_FORMATS`; `stale.py:218` keeps its `/1` equality on purpose (it reads only the default export) |
| `count-the-cost-not-the-clock` (482-C1) | traced — the one `edges_by_targets` caller for snapshots, `scripts/measure_review_change.py:59`, moves into `resolved_callers`; AC3 counts its calls |

```
$ grep -rn "edges_by_targets(" code_atlas scripts wiki_kit | grep -v "def edges_by_targets"
code_atlas/tools/find_references.py:269:    inbound = store.edges_by_targets(
code_atlas/tools/find_references.py:538:                    edges = store.edges_by_targets(
scripts/measure_review_change.py:59:        rows = store.edges_by_targets(
$ grep -n "changed-since" tests/test_agent_surface_names_shell_route.py
50:    assert "--batch" in flags and "--changed-since" in flags, flags
Ran at 1471fdb5c0013d7c1367fb6260ec5d918baa25c9 (pre-change)
```

`HANDLES: 3 recalled | 3 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

### Rule compliance

R1.1 no language name in either module; R1.4 no SQL added (the read is `GraphStore.edges_by_targets`); R3.5 `/2`
is a new constant, `contract_version` 21 untouched; R4.2 sorted callers and paths; R5.6 `null` + reason, never `[]`,
for a `/1` base, and a refusal for an undiffable base; R7.5 comments ≤ 3 lines; R7.6 the design doc grows by the
mode it documents, tier 1 by one generated sentence.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 five statuses, two equal runs | integration (git + adapter + build) | integration: `test_the_whole_diff_lists_every_changed_symbol` | n/a | ✅ |
| AC2 RESOLVED caller listed, HEURISTIC not | integration (adapter tiers) | integration: `test_a_removed_symbol_lists_its_resolved_callers_only` | n/a | ✅ |
| AC3a `/1` round-trips | logic | integration: `test_the_snapshot_is_the_same_bytes_for_the_same_tree` (existing) + `test_a_v1_base_says_it_has_no_callers` | n/a | ✅ |
| AC3b one read per 500 | logic | unit: `test_the_callers_pass_reads_once_per_500_symbols` (spy on `edges_by_targets`) | n/a | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_symbol_changed_since.py \
  -k "whole_diff or resolved_callers_only or v1_base_says or once_per_500"
```
Each fails at base: the whole-diff form is a usage error, `--with-callers` is an unknown flag, and
`symbol_changes.resolved_callers` does not exist.

**Regression guards:** `test_the_snapshot_is_the_same_bytes_for_the_same_tree`, `test_changed_since_refuses_a_file_that_is_not_a_snapshot`

### Rollback

Revert the squash commit; no schema, no contract, no stored data change. One repo (`app`).

## Phase 3 — execute

`implementer` dispatched once (109,549 subagent tokens): commits `7154de72` (code + tests), `c5522650`
(regenerated brief and skills). The main loop added the design paragraph in `44d9bc0f` and the review fixes in `e8dd5b4f`.

**Fails-without:** the final test file was copied onto a detached worktree at base, and the base code was
imported (`PYTHONPATH` set to the worktree).
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_symbol_changed_since.py \
    -k "whole_diff or resolved_callers_only or v1_base_says or once_per_500 or twins or cannot_diff"
FAILED tests/test_symbol_changed_since.py::test_the_whole_diff_lists_every_changed_symbol
FAILED tests/test_symbol_changed_since.py::test_a_removed_symbol_lists_its_resolved_callers_only
FAILED tests/test_symbol_changed_since.py::test_a_v1_base_says_it_has_no_callers
FAILED tests/test_symbol_changed_since.py::test_the_callers_pass_reads_once_per_500_symbols
FAILED tests/test_symbol_changed_since.py::test_a_v2_snapshot_lists_each_site_once_for_twins
FAILED tests/test_symbol_changed_since.py::test_the_whole_diff_refuses_a_base_it_cannot_diff
6 failed, 19 deselected in 12.88s
$ ... -k "same_bytes or refuses_a_file_that_is_not"
FAILED tests/test_symbol_changed_since.py::test_changed_since_refuses_a_file_that_is_not_a_snapshot
1 failed, 1 passed, 23 deselected in 5.46s
Ran at 1471fdb5c0013d7c1367fb6260ec5d918baa25c9 (pre-change)
```
The second guard fails at base by design. Row 8 of the change list re-asserts it: a non-snapshot file now
returns exit 2 (USAGE) and no longer raises `SystemExit`. `same_bytes` (the `/1` export) holds at base and at head.

**Verification sweep at head:**
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_symbol_changed_since.py \
    -k "whole_diff or resolved_callers_only or v1_base_says or once_per_500 or twins or cannot_diff"
6 passed, 19 deselected in 14.99s
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_symbol_changed_since.py \
    tests/test_review_change_measure.py tests/test_agent_surface_names_shell_route.py \
    tests/test_core_is_language_agnostic.py tests/test_sql_confinement.py \
    tests/test_agent_brief_usage_completeness.py tests/test_agent_chain_budget.py tests/test_skill_drift.py \
    tests/test_wiki_lint.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py
744 passed in 118.09s (0:01:58)
$ .venv/Scripts/python.exe -m ruff check code_atlas/query.py code_atlas/symbol_changes.py tests/test_symbol_changed_since.py
All checks passed!
$ .venv/Scripts/python.exe -m mypy code_atlas/symbol_changes.py code_atlas/query.py
Success: no issues found in 2 source files
Ran at e8dd5b4fc4255f3b774aa80e233f68c7723a2a23
```

**Diff ⊆ approved list:** `git diff --name-only 1471fdb5..HEAD` lists 11 files. All 11 are rows 1–10 of the change list. `docs/TOKEN_LEDGER.md` (row 10) comes at finalise.

**Design conformance:**
- Every Approach bullet is implemented as approved.
- One note on `_snapshot_symbols`: it first ran `snapshot()` twice to collect qnames. Review finding 3 changed it to collect them through `symbol_of`.
- One addition: an empty whole diff prints a stderr line. This is review finding 4, an R5.6 reading, and is additive.

## Phase 4 — review

`REVIEWER: ON` · `CHALLENGER: ON`

**Challenger.** One ticket-blind dispatch (69,773 subagent tokens), given the raw ticket above the separator and the `1471fdb5..44d9bc0f` range.
- It rebuilt 13 requirements: G1, R1–R4, AC1–AC3, C1–C4 and R7.5. All 13 are met.
- Its notes:
  - BACKLOG carries the anchor queue, which the maintainer asked for in this session.
  - No test asserts the whole diff against a drifted file.
  - The bogus-snapshot test changed behaviour.
- All three notes are inside the approved list.

`CHALLENGER VERDICT: 13 requirement(s) rebuilt | 13 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

**Reviewer.** `mango:reviewer` (Sonnet), round 1 (71,207 subagent tokens), on `1471fdb5..44d9bc0f`. Verdict: **CHANGES REQUESTED, conditional LGTM once findings 1–2 land**.

| # | Severity | Finding | Taken in `e8dd5b4f` |
|---|---|---|---|
| 1 | Important | `read_snapshot` repeated a caller site once per qname twin | dedupe on read, with a new twins test |
| 2 | Important | No test for: the subject-less refusals; `--with-callers` used alone; a moved symbol's `callers_base` | `test_the_whole_diff_refuses_a_base_it_cannot_diff`; a moved caller added to AC1 |
| 3 | Minor | A second `snapshot()` pass only to collect qnames | collect them through `symbol_of` |
| 4 | Minor | An empty whole diff was silent; twins share one caller list | stderr line; one sentence in the design doc |

The re-review is verify-only, in the main loop: every fix stays inside the named findings and inside rows 1, 2, 8 and 9.
- Each fix was inspected in `git show e8dd5b4f`.
- The affected proof was re-run (Phase 3 sweep, `Ran at` head).
- Regression scan:
  - `measure_review_change.py` imports `resolved_callers` unchanged.
  - `attach_callers` is unchanged.
  - The `/1` byte test holds.

**Baseline:** red at base. Two pipe-close tests in `test_query_cli` failed, and 20 tests in `test_wiki_stale` errored with cp1252.
- Neither file is in the change list, and this run touched neither.
- They are recorded baseline exclusions for this Windows host, not new failures.

Not a `PROTOCOL: v0.2` doc, so `proof.py` does not apply.

Layer-match: no ❌ (verification plan all ✅, 0 exclusions).

**`Ph3/4 proven by`: 12/12 rows**

| Rows | Proven by |
|---|---|
| G1, R3, R4, AC1 | `test_the_whole_diff_lists_every_changed_symbol` + `…refuses_a_base_it_cannot_diff` |
| R1, AC2 | `test_a_removed_symbol_lists_its_resolved_callers_only` + the twins test |
| R2, AC3a | `test_a_v1_base_says_it_has_no_callers` + `same_bytes` |
| AC3b | `test_the_callers_pass_reads_once_per_500_symbols` |
| C1 | no `contract.py` in the diff |
| C2 | `test_core_is_language_agnostic` green; comments ≤ 3 lines |
| C3 | no anchor number in the diff |
| C4 | Phase 5 |

Verdict: **clean (reviewer conditional LGTM, findings 1–4 landed; challenger 13/13)**.

Reviewed at e8dd5b4fc4255f3b774aa80e233f68c7723a2a23 — files: `code_atlas/query.py`, `code_atlas/symbol_changes.py`, `contrib/agent-brief.md`,
`contrib/claude-code/plugin/skills/code-atlas/SKILL.md`, `contrib/skill/SKILL.md`, `docs/BACKLOG.md`,
`docs/design/impact-and-claims.md`, `scripts/gen_skill.py`, `scripts/measure_review_change.py`,
`tests/test_symbol_changed_since.py`; working doc: `docs/tasks/492_changed-symbols-base-head.md` (exempt).

## Phase 5 — finalise

**Stale-review guard:** `git diff --name-only e8dd5b4f..HEAD` is empty. Uncommitted: this doc, `docs/LESSONS.md`,
`docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md`. All four are bookkeeping, so the review is not stale. No `pr_checklist_path` is set.

**Durable lesson:** yes, [`492-C1`](../LESSONS.md): a caller list keyed by qname was written on every twin row and repeated on read.
`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`
The classification is a proposal for the maintainer (status: proposed). It is pushed with this branch.

**Cost ledger:** 4 dispatches, 4 rows.

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker | 57,195 |
| execute | `implementer` | 109,549 |
| review | `challenger` | 69,773 |
| review | `reviewer` round 1 | 71,207 |

`LEDGER TOTAL: 307,724 · top cost driver: implementer (execute)`. This counts subagent dispatch only; the main loop is unmeasured.

**Outward actions** (AGENTS.md standing approval plus the autorun handover):
- Taken: push `feat/492-changed-symbols-base-head`; open its PR against `main`.
- Deferred to the maintainer: merge, post-merge RECONCILE, tracker writes.
- Revert: close the PR, or `git revert` its squash commit. No stored data or contract moved.
