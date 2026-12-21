---
id: 502
slug: python-module-attribute-calls
title: "Python: a call through an imported module (`from pkg import mod; mod.f()`) links to `pkg.mod.f`"
phase: 2
milestone: Verification
status: in-progress
depends_on: [483]
---

> From Round 5 (Tiny Studio, PRs #317–#645, 2026-12-06..12-20).

## Goal

`find_callers` on a module-level Python function lists the calls made through a module name the
caller imported (`from pkg import mod` or `import pkg.mod as m`, then `mod.f()`), as resolved
edges.

## Why

- **Round 5:** `find_callers` answered `relation_unmodelled_for_language` 21 of 102 times in
  phase 2 (16% in phase 1). Grep found the callers each time.
  - **#339:** `studio.app.publishing.post_requests`, called as `publishing.post_requests(...)`
    from `studio/api/routers/videos.py:256`.
  - **#441:** `publishing.sync` missed `calendar.view` and `videos.video_rows`.
  - Also #340, #404, #453, #487, #641.
- This is how Tiny Studio calls every app service, and it is ordinary Python: the import
  statement binds the module name (language spec, R2).
- **Mechanism (to re-verify):** the call edge exists but the resolver does not link it, so
  `unlinked_calls > 0` turns the miss into `relation_unmodelled_for_language`
  (`code_atlas/tools/find_callers.py:553`). Today the adapter resolves `obj.m()` only through a
  local type binding (`adapters/python/README.md`, CALLS row).

## Scope / Deliverables

1. Fixture covering `from pkg import mod`, `import pkg.mod`, `import pkg.mod as m`, a relative
   `from . import mod`, and an import inside a function body.
2. The adapter names the callee's full qname when the receiver is a name the file bound to a
   module. The core resolver links it as for any qualified call. Decide whether a contract field
   is needed; if it is, bump `contract_version` (R3).
3. Update the CALLS row of the adapter README.

## Acceptance criteria

- `find_callers(pkg.mod.f)` lists each call site in the fixture, tier RESOLVED, `reason: ok`.
- A local variable that shadows the module name does not link (the type table's existing rule).
- The Python/TS anchor's `relation_unmodelled_for_language` count for `find_callers` falls.
  Run `cross_repo_validate.py` and re-floor (P8).

## Constraint

- The adapter parses only (R1.4). No language branch in the core (R1.1). Comments ≤ 3 lines (R7.5).

MANGO WORKING DOC (below this line is NOT part of the raw ticket)

## Session status

- **Last updated:** 2026-12-21
- **Current phase:** finalise
- **Next action:** the maintainer merges the PR after 503's (merge commit, never squash), runs the post-merge RECONCILE,
  then re-counts the anchor's `relation_unmodelled_for_language` for `find_callers` (W1); 502 closes on that count
- **Blocked on:** none
- **Revert:** branch `feat/502-python-module-attribute-calls`; before the merge close the PR; after it, `git revert -m 1
  <merge commit>` (no schema, contract or tracker state to undo)
- **KEY:** 502 · **work_doc_mode:** embed · Run mode: `/mango:autorun 502 --until g2 --base main --defer docs/LESSONS.md`,
  then `/mango:autorun 502 --resume --base feat/503-structural-protocol-implementers --defer docs/LESSONS.md`
  under `/mango:orchestrate`, attended — `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Stacked: base `feat/503-structural-protocol-implementers@5fd9b3cc` (designed on `main@dca136a4`; 503 edits
  `parse.py` and the README's Protocol row, disjoint from this change). Branch `feat/502-python-module-attribute-calls`.
  Contract `.mango/run-contract-502.txt` re-written for the new base; RECONCILE t0:
  `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Gate 2 cleared 2026-12-21 (`check_lines.py --phase design` exit 0); contract bound at `gate2` (`TEST_CMD`, the 7 change-list
  paths), parses with 0 `UNBOUND`.
- Budget: call-ceiling unknown (no per-tier call-count rows derived); token budget unknown (the host surfaces no usage
  to the harness).

**W2, answered (1) by the maintainer (inbox, 2026-12-21):** the ticket-blind challenger judges 11 of 12 rebuilt requirements met and leaves
row 7 — AC3's "the anchor's `relation_unmodelled_for_language` count for `find_callers` falls" — **can't tell**, not
not-met: "the count is data on the anchor host, which I could not reach … treating it as covered is the caller's call."
W1 already moved that count to a post-merge re-count, and it is recorded as an exclusion; but mango lets an exclusion
cover a not-met row only, so `check_lines.py` reads `m + g != n` and review does not close. The reviewer's findings
are landed and every other check is green. How should review close?

1. **Count row 7 as W1's exclusion (recommended, 9/10).** It is the exact half W1 deferred; the challenger names the
   anchor host as the only missing evidence. Recorded as `0 can't tell | 1 not met | 1 covered`, citing this answer.
2. **A fresh challenger round with W1's record (5/10).** As 503's round 2: about 70k tokens, and the anchor host is
   still unreachable, so it may return the same can't tell.
3. **Hold the PR until the anchor count is measured (3/10).** Closes row 7 on data, but undoes W1's choice and blocks
   the stack behind 503.

**W1, answered (1) by the maintainer (inbox, 2026-12-21):** AC3 asks that the Python/TS anchor's `relation_unmodelled_for_language`
count for `find_callers` falls. The anchor's index lives on its own host, so this run cannot measure it. Which
evidence closes AC3?

1. **Prove in the PR, measure after the merge (recommended).** Fixtures and the public samples (P8) prove the rule
   here; the anchor re-count runs on the anchor host after the merge, and 502 stays open until it lands (as 498's W1).
2. Hold the PR until the anchor count is measured on the anchor host.
3. Drop the anchor half of AC3; the fixtures and P8 close it.

## Phase 0 — refine

`PREMISE: 4 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 0 claim(s) surfaced | 0 by symbol | 0 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 13 unresolved surfaced | 1 want-decision asked | 12 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `code_atlas/tools/find_callers.py:553` (the `unlinked_calls > 0` →
`relation_unmodelled_for_language` branch), the CALLS row of `adapters/python/README.md`, `contract_version`
(`code_atlas/contract.py`, 21), `scripts/cross_repo_validate.py`.

**Mechanism re-verified.** `parse_file` on a probe tree (`from pkg import mod`, `import pkg.mod`,
`import pkg.sub.deep as d`, `from . import mod as rel`, a PEP 420 `from ns.inner import svc`, a function-body import,
a parameter named `mod`) emits every call as `CALLS <leaf> HEURISTIC`: `emit_call` reaches the `obj.m()` fallback
(`adapters/python/src/parse.py:919`), because only `receiver_class` (the local type table) qualifies a receiver.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | what evidence closes AC3's anchor half, with the anchor host not reachable from this run | want (acceptance bar) | resolved by human (inbox answer — accepted the recommendation): (1) prove in the PR on fixtures and the public samples (P8); the anchor re-count runs on the anchor host after the merge; 502 stays open until it lands |
| H1 | a contract field, or a `contract_version` bump | how | neither: the adapter emits a dotted `target_raw`, as `f()` after `from pkg.mod import f` already does (`parse.py:884`, `resolve_name` → `import_bindings`); the resolver links it by exact qname (`code_atlas/resolver.py`, `nodes_by_qualified_names`). Contract stays 21 |
| H2 | a package with no `__init__.py` (`from ns.inner import svc`) | how | resolve `ns.inner.svc` itself as a module file (`imports.py`, `resolve_dotted_under` checks `<rel>.py` / `<rel>/__init__.py`); PEP 420 makes it a module, so it binds (ticket Why: "the import statement binds the module name (language spec, R2)") |
| H3 | which local writes stop a module name linking | how | the scope's parameters and any non-import write (the AC: "the type table's existing rule"; README module-scope row: "any other write … re-opens the name"; `emit_attribute_ref`'s shadow check, `parse.py:1108`). An import binds, so a function-body import links (Scope 1) |
| H4 | `import pkg.mod` then `pkg.mod.f()` | how | the receiver's dotted chain, resolved on disk as a module, then one attribute (Scope 2: "the callee's full qname") |
| H5 | `mod.C()` and `mod.C.m()` | how | `mod.C()` → `pkg.mod.C`, since `C()` stays CALLS (README CALLS row); `mod.C.m()` keeps today's edge: its receiver is a class, not a module |
| H6 | a module attribute only re-exported by a package `__init__`, or absent | how | the qualified edge stays unlinked; today's bare HEURISTIC `f` reaches only same-name Methods (`resolver.py`, `_BARE_NAME_KIND = "Method"`), so nothing correct is lost |
| H7 | a module outside the repo (stdlib, third-party) | how | not bound, today's edge kept: bind only when the filesystem resolves inside the repo (`parse.py`, `note_import_alias`, 226) |
| H8 | calls only, or REFERENCES too (`cb = mod.f`) | how | calls only: the Goal names `find_callers`, Scope 2 the callee |
| H9 | one name bound to two modules (`try: import a as m` / `except: import b as m`) | how | ambiguous → not linked, as `declared` does for same-file names (`parse.py:494`, "ambiguous names fall back to bare") |
| H10 | replace today's bare edge, or add beside it | how | replace: one CALLS per call site (`emit_call` emits one edge per call) |
| H11 | an incremental after `pkg/mod.py` is added or removed | how | the same staleness the 226 `from … import` binding already has; 498's dependents rule re-parses the importers of a removed qname |
| H12 | P8 | how | run `scripts/cross_repo_validate.py --public-only` before the PR and re-floor what moves by design (AGENT_BRIEF P8) |

**Exposure-checker:** 1 ticket-blind dispatch, 6 found — REFERENCES (→ H8), `mod.C()` / `mod.C.m()` (→ H5), a module
outside the repo (→ H7), conflicting bindings (→ H9), incremental staleness (→ H11), replace or add (→ H10).

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-21 | W1 asked; the run parks until it is answered | autorun |
| 2026-12-21 | W1: (1) prove in the PR on fixtures and the public samples (P8); the anchor re-count runs on the anchor host after the merge; 502 stays open until it lands | by human (inbox answer — accepted the recommendation) |
| 2026-12-21 | Gate 2 cleared on the design artifacts; AC3's anchor half recorded as an `anchor-host data` exclusion (fourth of its class, escalated as W1) | autorun |
| 2026-12-21 | W2 asked: row 7 can't tell blocks review; the run parks | autorun |
| 2026-12-21 | W2: (1) count row 7 as W1's exclusion — record `0 can't tell | 1 not met | 1 covered`, citing this answer; close review, then finalise | by human (inbox answer) |

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Why · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=4 R=3 G=1 AC=3`

`CLARIFICATION: 13 raised | 13 self-resolved (cited: 12 by source, 1 by the human's W1 answer) | 0 for human decision`

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "lists the calls made through a module name the caller imported … as resolved edges" | `mod.f()` links to `pkg.mod.f` at RESOLVED | in scope |
| R1 | Scope 1 | "Fixture covering `from pkg import mod`, `import pkg.mod`, `import pkg.mod as m`, a relative `from . import mod`, and an import inside a function body" | a seeded tree with the five forms, plus H2's namespace package | in scope |
| R2 | Scope 2 | "The adapter names the callee's full qname when the receiver is a name the file bound to a module" | H1, H3–H7, H9, H10 | in scope |
| R3 | Scope 3 | "Update the CALLS row of the adapter README" | the CALLS row names the module receiver | in scope |
| AC1 | AC 1 | "`find_callers(pkg.mod.f)` lists each call site in the fixture, tier RESOLVED, `reason: ok`" | one row per call site, every tier RESOLVED | in scope |
| AC2 | AC 2 | "A local variable that shadows the module name does not link" | a parameter, an assignment and a module-level rebind stay unlinked | in scope |
| AC3 | AC 3 | "The Python/TS anchor's `relation_unmodelled_for_language` count for `find_callers` falls. Run `cross_repo_validate.py` and re-floor (P8)" | P8 here; the anchor half after the merge (W1) | in scope |
| C1 | Constraint | "The adapter parses only (R1.4)" | the change is in `adapters/python/` | in scope |
| C2 | Constraint | "No language branch in the core (R1.1)" | no `code_atlas/` change | in scope |
| C3 | Constraint | "Comments ≤ 3 lines (R7.5)" | every new comment | in scope |
| C4 | Rulebook (R7.2) | "record the task's token spend" | ledger rows | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | each call site, RESOLVED, `ok` | `find_callers` on the fixture: one row per call line, `confidence_tier == "RESOLVED"`, `reason == "ok"` | falsifiable |
| AC2 | does not link | the shadowed call's edge has `target_qname is None` | falsifiable |
| AC3 | the count falls | P8: the public-only run passes; the anchor count on the anchor host after the merge (W1, a recorded exclusion) | falsifiable |

### Gap analysis

- `collect_imports` records `import a.b as m` only as a classification marker (`import_markers`), and `from pkg import
  mod` binds `mod` → `pkg.mod` only when `pkg` itself resolves; neither records that the name is a module.
- `emit_call` qualifies an attribute call only through `receiver_class`; a module receiver falls to the bare HEURISTIC
  method name, which the resolver offers only to same-name Methods.
- `scope_names` holds each function's parameters and stored names; `_stored_names` counts an import as a store, so a
  shadow check reusing it would block Scope 1's function-body import.

`BASELINE: green — 25 passed across the 4 touched-area test files (Docker)`

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_python_cross_file_import_links.py tests/test_python_module_scope_receiver.py tests/test_python_adapter_nodes.py tests/test_python_source_roots.py
25 passed in 5.95s
Ran at 5fd9b3cc8daac74bc87db5dec6504ef21ee44f2e (pre-change)
```

Re-run on the stacked base (a clean worktree at `5fd9b3cc`); the first run, `25 passed` at `main@dca136a4`, agreed.

On native Windows the same files fail 10 of 25 at adapter launch (`AdapterError … cannot run`): the platform limit
AGENTS.md names, not a regression.

`TRACK: backend — 0/7 touched files under UI paths`

`RULE SECTIONS: 3 applicable — 3 by change-type | 0 by recalled handle — R1.1 (change-type: adapter vs core) ✅ no core change, R2 (change-type: adapter rule) ✅ the rule is the language's import semantics, R6.5 (change-type: new behaviour) ✅ the proving test fails on the base code`

`SCOPE: M` · `TIER: full`

code graph: find_callers adapters.python.src.parse.parse_file → 2 callers (`adapters/python/index.py` `serve`, `main`), `reason: ok` — the change stays inside `parse_file`'s closures.

- **Gate 1 status:** cleared — `j = 0` (W1 answered, 2026-12-21)

## Phase 2 — design

### Approach

1. `parse.py` `collect_imports`: a `module_bindings` map, local name → module qname, filled only when the filesystem
   resolves a module inside the repo: `import a.b as m` → `m`; `from X import Y` → `Y` when `X.Y` is a module (H2);
   `from . import y` → `y`. A name bound to two modules maps to `None` (H9). `import a.b` records nothing: H4 resolves
   the receiver's chain.
2. `parse.py` `emit_call`: after `receiver_class`, a receiver that is a bound name, or a dotted chain resolving to an
   in-repo module, emits `CALLS <module>.<attr>` with no tier (H1, H10); otherwise today's HEURISTIC edge.
3. Shadow (H3): a scope's parameters and its non-import stores, and at module level any non-import write of the name,
   keep today's edge.

### Rejected alternatives

- (a) Resolve `mod.f` in the core resolver: the core would need Python's import rules, a language branch (R1.1).
- (b) Emit ALIASES from the module name: ALIASES remaps a whole qname, not a receiver, and it reaches every file.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| a dotted `target_raw` naming an in-repo function links by exact qname | verified | `f()` after `from pkg.mod import f` already emits `pkg.mod.f` (`parse.py:884`, `resolve_name` → `import_bindings`) and links (226's `tests/test_python_cross_file_import_links.py`, green in the baseline) |
| `resolve_dotted_under` tells a module from a package attribute | verified | it returns a path only for `<rel>.py` or `<rel>/__init__.py` (`adapters/python/src/imports.py:16-27`) |
| the change stays inside `parse_file`'s closures | verified | the code-graph query below: `resolve_import`'s 3 callers are `import_target_raw`, `emit_imports`, `note_import_alias` |

code graph: find_callers adapters.python.src.imports.resolve_import → 3 callers (`imports.import_target_raw`, `parse.parse_file::emit_imports`, `parse.parse_file::note_import_alias` at 533, 539), `reason: ok` — no caller outside the adapter.

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | `module_bindings`, the module receiver in `emit_call`, the shadow check | `adapters/python/src/parse.py` | Python CALLS edges of every indexed repo; the public samples' floors (row 4) | G1 R2 AC1 AC2 C1 | 1/1 |
| 2 | proving tests on a seeded tree | `tests/test_python_module_attribute_calls.py` | none identified | R1 AC1 AC2 | 1/1 |
| 3 | the CALLS row | `adapters/python/README.md` | none identified | R3 | 1/1 |
| 4 | floors re-measured if moved by design (P8) | `scripts/cross_repo_samples.json` | the weekly cross-repo job | AC3 | 1/1 |
| 5 | working doc, frontmatter | `docs/tasks/502_python-module-attribute-calls.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |
| 6 | BACKLOG row | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |
| 7 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |

**Test blast radius (mechanical).** An AST scan lists every `name.attr()` call whose receiver an import bound, in every
fixture file and every multi-line source string under `tests/` (stdlib receivers dropped). No hit names a module that
resolves inside its test tree, so no existing assertion moves:

```
$ py -3 -I scan502.py <clean worktree at the base>   # fixture files, then multi-line strings in tests/test_*.py; stdlib dropped
tests/test_no_code_execution_on_repo_content.py:182+2: yaml.load()  <- yaml
tests/test_no_code_execution_on_repo_content.py:183+2: yaml.load()  <- yaml
tests/test_no_code_execution_on_repo_content.py:184+2: yaml.unsafe_load()  <- yaml
tests/test_no_code_execution_on_repo_content.py:189+2: y.load()  <- yaml
tests/test_no_code_execution_on_repo_content.py:221+4: yaml.load()  <- yaml
tests/test_no_code_execution_on_repo_content.py:221+5: yaml.safe_load()  <- yaml
tests/test_python_module_scope_receiver.py:18+29: k.bar()  <- k      (`import k`, no k.py in the tree)
Ran at 5fd9b3cc8daac74bc87db5dec6504ef21ee44f2e (pre-change)
```

`HANDLES: 0 recalled | 0 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

### Rule compliance

- R1.1: no `code_atlas/` change. R1.4: the adapter only names a target; the resolver links it. R2: the rule is
  Python's import semantics, no sample name. R3: no vocabulary or qname change, contract stays 21 (H1). R7.5: every new
  comment ≤ 3 lines. R7.2: rows 5–7. P8: row 4.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 each form links | adapter + resolver + tool | integration: index the seeded tree, `find_callers(pkg.mod.f)` one RESOLVED row per call line, `reason: ok` | authored (the AC names its own answer) | ✅ |
| AC2 shadows do not link | adapter + resolver | integration: the parameter, assignment and module-level rebind calls carry `target_qname is None` | authored | ✅ |
| H7/H9 out-of-repo, ambiguous | adapter | integration: a stdlib receiver and a two-module name keep the HEURISTIC leaf | authored | ✅ |
| AC3 P8 | public samples | `scripts/cross_repo_validate.py --public-only` before the PR, re-floor by design | n/a | ✅ |
| AC3 anchor count | the anchor host | re-count after the merge (W1) | the anchor | ✅ (post-merge by W1) |

| Excluded row | Class | Why | Approved | expiry: |
|---|---|---|---|---|
| AC3 anchor re-count | anchor-host data | the anchor's index lives on its host | maintainer, W1 (2026-12-21) | `grep -c '^status: done' docs/tasks/502_*.md` prints 1 |

Class `anchor-host data` is seen a fourth time (491, 496, 498, 502), so it is not silently re-recorded: it was
escalated as W1 and the maintainer answered it. Predecessors 491 and 496 are discharged (`status: done`); 498's expiry
has not passed.

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 1 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_python_module_attribute_calls.py
```

Every test in it fails on the base code: today each call emits the bare HEURISTIC leaf.

**Regression guards:** `tests/test_python_module_scope_receiver.py`, `tests/test_python_cross_file_import_links.py`

### Rollback

Revert the PR; no schema, contract or stored-data change, so a re-index restores today's edges. One repo
(`config.repos`), no porting.

`SCOPE: M` (unchanged) · `TIER: full`

- **Gate 2 status:** cleared

## Phase 3 — Execute

- Branch: `feat/502-python-module-attribute-calls`, cut from `feat/503-structural-protocol-implementers@5fd9b3cc`
  (stacked; the design was cleared on `main@dca136a4`, and 503's two hunks in `parse.py` and the README's Protocol row
  are disjoint from this change).
- Commits (logical units; no AI co-author trailer): `eba0664e` docs (working doc through Gate 2) · `9bc4acf4` feat
  (`parse.py`, README CALLS row) · `e5d60239` test (`tests/test_python_module_attribute_calls.py`).
- Implementer: `mango:implementer` dispatched (not high-stakes: no path in `high_stakes_paths`, no auth / data access /
  schema change).
- Proving test added: `tests/test_python_module_attribute_calls.py` (5 tests: the five import forms, the PEP 420
  namespace module, `mod.C()`, shadowed receivers, out-of-repo and ambiguous receivers). The shadow and
  out-of-repo tests open with a control assertion that the unshadowed call links, so none of them passes vacuously
  on the base code.
- **Verification sweep — BOTH axes.** *File axis:* zero stray references ✅ (ruff and both mypy runs clean, below) ·
  diff ⊆ approved list ✅ (`parse.py`, the test, the README, this doc; rows 4, 6, 7 below) · each hunk maps to a row ✅.
  Row 4 untouched: the public cross-repo run moved no floor (below). *Behaviour axis:* Approach 1 (`module_bindings`)
  implemented-as-approved, plus D2 · Approach 2 (module receiver in `emit_call`, no tier, replaces the leaf)
  implemented-as-approved · Approach 3 (shadow) implemented-as-approved, plus D2's lambda guard; D1 recorded.
- **Design-conformance deviations:**

  | Approved Gate-2 bullet | What was implemented instead | `path:line` | Surfaced to review |
  |------------------------|------------------------------|-------------|--------------------|
  | Approach 1/3: a function-body import binds | D1: bindings are file-wide, so an import inside function A also links `mod.f()` in a function B of the same file that has no local `mod` (Python would raise `NameError` there). Same rule `import_bindings` already follows (226) | `adapters/python/src/parse.py:531` | yes |
  | Approach 1/3 | D2: two extra guards that only withhold a link: a lambda parameter named like the module (`lambda_params`, file-wide), and a name an import bound to a non-module as well (`nonmodule_locals`) | `adapters/python/src/parse.py:682`, `:534` | yes |
  | Approach 1 | D3: `note_module_import` passes `source_roots` to `resolve_import`; the existing `import_bindings` path still does not | `adapters/python/src/parse.py:544` | yes |

- **Empirical output.**

  Fails without the change — the base code (`parse.py` stashed to `5fd9b3cc`) plus only the new test file and this
  doc, in Docker (`scripts/docker-test.sh` builds the image from the working tree):

  Ran at 5fd9b3cc8daac74bc87db5dec6504ef21ee44f2e (pre-change)

  ```
  $ bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_python_module_attribute_calls.py
  E  assert 'relation_unm..._for_language' == 'ok'     (pkg.mod.f, results [])
  E  assert 'relation_unm..._for_language' == 'ok'     (ns.inner.svc.f, results [])
  E  AssertionError: assert 'C' == 'pkg.mod.C'
  E  AssertionError: assert None == 'pkg.mod.f'
  E  AssertionError: assert None == 'pkg.mod.f'
  FAILED test_each_import_form_links_the_module_call_resolved
  FAILED test_a_namespace_package_module_links
  FAILED test_a_module_attribute_class_call_links_to_its_class
  FAILED test_a_shadowed_module_name_does_not_link
  FAILED test_outside_and_ambiguous_receivers_keep_the_heuristic_leaf
  5 failed in 2.96s
  ```

  After, Docker (`docker/Dockerfile`, image `code-atlas-test-502`), at `84e2c687` — the last code commit; every commit
  after it touches only this doc, BACKLOG and TOKEN_LEDGER (`git diff --name-only 84e2c687 4a7d5b6c`): the touched-area
  files `31 passed in 7.66s`, `tests/contract tests/test_python_*.py` `426 passed in 32.17s`, `ruff check .` and both
  `mypy` runs clean (first run at `e5d60239`: 30 and 425 passed before review added 6 tests). The gate at the tree under
  review supersedes these (Phase 4).

  P8, native Windows, at `84e2c687`: `py -3 scripts/cross_repo_validate.py --public-only` →
  `{"public_ok": 11, "public_failed": 0}` (the first try failed 2 samples on `PermissionError` deleting the previous
  run's read-only `.git` objects in `artifacts/cross-repo-cache/*__work`; cleared, then re-run). No adapter or core
  file changed after it, so it stands for the tree under review.

  No floor moved, so `scripts/cross_repo_samples.json` (row 4) is not edited. The whole suite ran once in Docker
  before the PR, inside `gate.sh --docker` (Phase 4).
- **Golden/snapshot change:** none.
- **Design-invalidation / re-gate:** none.

## Phase 4 — Review

- Seats: `REVIEWER: ON` (`mango:reviewer`, Sonnet — `cost_tier: standard`, no high-stakes path) · `CHALLENGER: ON`
  (ticket-blind: the raw ticket above the separator plus the branch, never this doc).
- **Reviewer** (read `e3461160`): conditional LGTM — LGTM once findings 1 and 2 land. 1 (Important) a `global` write
  in another function did not withhold the link, nor a star import; 2 (Important) the withhold guards had no test;
  3 (Important, bookkeeping) BACKLOG, ledger and status before the PR; 4 (Note) a class-body write is not seen;
  5 (Note) a package `__init__` that re-exports a same-named attribute. D1, D2, D3 accepted (D1: note it in the README).
- **Verify-only round** (main loop, no re-dispatch: the fixes stay in `parse.py`, the test and the README):
  `659c378d` — `_global_names` joins `module_rebound`, a star import withholds every module receiver (finding 1); a
  ninth-case test of every withheld receiver (finding 2); the README CALLS row names D1 and notes 4–5. `84e2c687` —
  the nested def's qname is `nested.a::inner`. Finding 3: BACKLOG and frontmatter `in-progress`, the ledger row.
- **Challenger:** round 1 at `e3461160`, then one resume at `84e2c687` carrying W1's decision text and the P8 output
  only; it re-read the two new commits and re-ran 415 tests in Docker.

  As the challenger returned it (round 1 + resume): `12 rebuilt | 11 met | 0 not met | 1 can't tell | 0 covered`.
  Row 7 (AC3a, the anchor's `relation_unmodelled_for_language` count falls) was the can't tell: "the count is data on the
  anchor host, which I could not reach, so the evidence I had cannot decide it either way … treating it as covered is
  the caller's call." W1's exclusion covers a not-met row only. **W2, answered (1) by the maintainer (inbox,
  2026-12-21): count row 7 as W1's exclusion** — the anchor half AC3 moved to the post-merge re-count. Recorded as:

`CHALLENGER VERDICT: 12 requirement(s) rebuilt | 11 met | 1 not met | 0 can't tell | 1 not-met covered by a recorded exclusion`

- **Scope, file axis:** diff ⊆ approved list ✅ (rows 1–3, 5, 6, 7; row 4 untouched, no floor moved). **Behaviour axis:**
  Approach 1–3 as approved; D1–D3 accepted by the reviewer.
- **Proving test / regressions.** At `84e2c687` the touched-area files gave `31 passed in 14.51s` in Docker. The whole
  gate, once, in a clean clone of the commit below (a worktree's `.git` is a pointer file the image lacks: a run from
  the worktree itself went red on the git-sweep tests and `test_container_hardening.py`, and on one wall-clock test):

  Ran at 893c5abe406d50b733d35973c7cd249bfd5ab460

  ```
  $ sh scripts/gate.sh --docker
    PASS ruff check .
    PASS mypy (code_atlas + onboarding_llm)
    PASS pytest -q (whole files per worker, 481)
    PASS ruff check (R6.6, Python adapter)
    PASS mypy --strict (R6.6, Python adapter)
    27 passed · 0 failed · 0 skipped
  GATE GREEN — all 27 checks passed (container gate)
  ```

- **Measured proof:**

  ```
  PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not green@head | 0 flaky | 1 could-not-run
    (the command): could-not-run — no proving-test command in Phase 2
  ```

  This doc predates `PROTOCOL: v0.2`; the fails-without run (Phase 3) and the gate above carry the proof.
- **Ph3/4 proven by:** G1, AC1 — `test_each_import_form_links_the_module_call_resolved` · R1 — the seeded `FILES` ·
  R2 — `test_a_namespace_package_module_links`, `test_a_module_attribute_class_call_links_to_its_class` · AC2 —
  `test_a_shadowed_module_name_does_not_link`, `test_every_withheld_receiver_keeps_the_heuristic_leaf`,
  `test_outside_and_ambiguous_receivers_keep_the_heuristic_leaf` · R3 — README CALLS row · AC3 — P8 public run (Phase 3);
  the anchor half is W1's exclusion · C1, C2 — no `code_atlas/` diff · C3 — comments ≤ 2 lines · C4 — ledgers. `11/11`.
- **Verdict: clean** — reviewer LGTM with findings 1–2 landed; challenger `m + g == n` after the maintainer's W2 answer.
- **Reviewed at** `893c5abe406d50b733d35973c7cd249bfd5ab460` (the code the seats read is `84e2c687`; every commit after it
  touches only this doc, `docs/BACKLOG.md` and `docs/TOKEN_LEDGER.md`).

## Phase 5 — finalise

```
DISCLOSURE
  1a. REVIEWER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no reviewer.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  2. UNCHECKED AGENT CLAIMS: 1 — no command derived these values.
       - PROVING-TEST-GREEN: 
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 ~/.claude/plugins/cache/mango-plugins/mango/1.38.0/scripts/reconcile.py run .mango/run-contract-502.txt --phase post-merge --repo . --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view feat/502-python-module-attribute-calls --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. Both seats ran: the rule-book reviewer (`mango:reviewer`, Sonnet) gave a conditional LGTM; findings 1–2 landed in
     659c378d and 84e2c687, checked in a verify-only round, not re-dispatched. The challenger ran one round and two
     resumes: 11 met, row 7 (the anchor count) can't tell.
  6. Row 7 is counted as W1's exclusion on the maintainer's W2 answer, not on evidence: nobody has measured the anchor's
     relation_unmodelled_for_language count for find_callers. It is re-counted on the anchor host after the merge.
  7. PROOF could-not-run: this doc predates PROTOCOL v0.2 and names no proving-test command; the fails-without run
     (Phase 3, 5 failed at the base) and the gate carry the proof.
  8. The gate ran once, at 893c5abe, from a clean clone of the commit: GATE GREEN, 27/27. A first run from the worktree
     at 4a7d5b6c went red on git-sweep tests and test_container_hardening (the worktree's .git is a pointer file
     the image lacks, LESSONS 477-C1) and on one wall-clock test: env, not the change.
  9. P8 (cross_repo_validate --public-only, 11/11) ran at 84e2c687, native Windows; no adapter or core file changed
     after it. The anchor (private) samples were not run.
  10. Deviations D1–D3 (Phase 3) are accepted by the reviewer. D1 links a module call in a function that never
      imported the module, when another function of the same file did (Python raises NameError there).
  11. Notes 4–5 of the reviewer (a class-body write; a package __init__ re-exporting a same-named attribute) are not
      handled; the README CALLS row names them.
  12. Stacked on 503: merge 503's PR first, with a merge commit. Unmeasured: main-loop spend. Deferred to the
      maintainer: the merge, the post-merge RECONCILE, the anchor re-count, any tracker write.
```

```
RECONCILE
  conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge
  phase     : close | reviewer: on | challenger: on | branch: feat/502-python-module-attribute-calls
    PR-EXISTS: HOLDING — 
    TREE-COMPARISON: PENDING-MERGE — not run before the merge — run --phase post-merge after it
    LOCAL-HEAD-PUSHED: HOLDING — 
    PROVING-TEST-GREEN: HOLDING — STEP 1/20: FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
  PENDING MERGE: 1 condition(s) not verified by this run — never holding. After merging: git fetch origin && reconcile.py run <contract> --phase post-merge
```

**Durable lesson:** none new. 477-C1 recurred: the gate image built from `.worktrees/502` went red on the git-reading
tests, and the same commit from a clone ran GATE GREEN. `docs/LESSONS.md` matches DEFER, so the update is below — it
replaces 477-C1's `status` line and appends one evidence line.

```deferred docs/LESSONS.md
### 477-C1 — an image built from a git worktree cannot read its repository (update: seen again in 502)

- status: proposed · seen: 477, 487, 502
- evidence (append): 502: `gate.sh --docker` from `.worktrees/502` at `4a7d5b6c` went red, 25 failed and 16
  `test_container_hardening` errors (the 13 failures listed: 12 git-reading tests, one wall-clock test); `893c5abe` from a clone of the worktree ran GATE GREEN (27/27).
```

`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=1 T6=0 | 0 unclassified`
`RECURRENCE: 1 recurring | 0 superseded (0 retired) | 1 promotion candidate(s)`
`FALSIFY: 1 candidate(s) checked | 1 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 1 proposed | 0 human-ratified | destinations: docs/LESSONS.md | mango files written: 0`

477-C1 is type 5 (environment): it stays in `docs/LESSONS.md` however often it recurs; the falsification check is this
run's two gate runs (Phase 4). The classification is a proposal the maintainer confirms on the PR.

**Follow-ups:** the anchor re-count after the merge (W1); 502 stays `in-progress` until it lands. The wall-clock tests'
host sensitivity is the ticket the maintainer asked for in this fleet, not filed by this run.

**Outward actions** (handover authorisation): push `feat/502-python-module-attribute-calls`; open its PR against
`feat/503-structural-protocol-implementers`. Opened [#264](https://github.com/cuongdinhngo/code-atlas/pull/264).
Deferred: merge, post-merge RECONCILE, tracker writes.

`LEDGER TOTAL: 334,929 · top cost driver: execute/implementer`. Main-loop spend unmeasured.

## Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 61,880 |
| execute | `implementer` | 107,369 |
| review | `reviewer` | 87,667 |
| review | `challenger` round 1 + two resumes (as reported after the last) | 78,013 |
