---
id: 490
slug: parameter-aliases
title: "A wrong but unambiguous parameter name answers, instead of failing schema validation (483 A1)"
phase: 2
milestone: Verification
status: done
depends_on: [483]
---

## Goal

A client that calls a tool with a common wrong parameter name (`name` or `symbol` for `qname`,
`file` for `path`) gets the answer. A name that maps to no single parameter gets a refusal that
names the right one. Both are decided at the tool's entry (R5.11).

## Why

- **Round 6 (483 M0):** 45 of 62 errors on the two anchors are a wrong parameter name. It is still
  10 of 450 calls (2%) on the Python/TS anchor at 0.13.0.
- **Round 5:** 39 of 43 failures were the same class.
- These errors are unstamped, so the scorecard's A1 row undercounts them. See *Open* below.

## Scope / Deliverables

1. **Re-verify at kick-off:** list the wrong names actually sent. Round 6 holds counts only, so
   take them from the anchors' error text (parameter names only, never the client's query text)
   or replay Round 5's 39.
2. Decide where the mapping lives:
   - the input schema is closed by `close_schema` (`code_atlas/main.py:182`), so FastMCP rejects an
     unknown name before the tool runs;
   - an alias is either declared in the schema (deprecated, optional), or the refusal names the
     correct parameter;
   - an alias given together with its canonical name is refused, never merged.
3. The first MCP-stdio end-to-end test: spawn the server, send a wrong-name call over stdio, and
   assert the answer (or the refusal text).

## Measurement (pre-registered, 483 rules)

| Layer | Check | Baseline | Target |
|---|---|---|---|
| Mechanism | replay the recorded wrong-name calls | Round 5: 39 fail | 39/39 answer or name the right parameter |
| Behaviour | A1 errors / calls, first build after release | 1/213 (0%) · 10/450 (2%) | 0 wrong-name errors on both anchors |

**Stop rule:** if the next scorecard still shows wrong-name errors above 1% on either anchor, read
the names sent before adding more aliases. Never alias every guess.

## Open

- Stamping error answers with the server build (`stamped()` stamps only a returned dict) would let
  the scorecard split A1 by build without the collector inferring it. Decide at design: in scope
  here, or its own ticket.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-19
- **Current phase:** finalise
- **Next action:** maintainer review and merge of the PR
- **Blocked on:** —
- **KEY:** 490 · **work_doc_mode:** embed · Run mode: `/mango:autorun 490 --no-reviewer` in the main session, then 491
  (the maintainer chose one autorun at a time over orchestrate) — `REVIEWER: OFF` (waived by `--no-reviewer`) ·
  `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/490-parameter-aliases` from `main@280177d7`. Contract `.mango/run-contract-490.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 4 reference(s) checked | 0 missing | 2 ambiguous (surfaced, not blocking)`
`RECALL: 2 claim(s) surfaced | 0 by symbol | 1 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 9 unresolved surfaced | 4 want-decision asked | 5 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `close_schema` (`code_atlas/main.py:182` at the base), `stamped()`, R5.11
(`docs/ENGINEERING_RULES.md:188`), Round 6 in epic 483 (M0). Ambiguous: "the anchors' error text" lives outside the
repo and holds counts only (5 and 40 "schema rejected a parameter name"), no names; "the first MCP-stdio end-to-end
test" — a stdio test exists (`tests/test_mcp_server.py:219`), this is the first wrong-name one.

By handle: 412-C1 (`a-new-parameter-meets-the-surface-guards`) — does not apply, no parameter is added. By area: 366-C1
(FastMCP middleware does not see roots notifications) — the same shape: the SDK validates the call before any FastMCP
middleware runs, so the rename wraps the lowlevel `CallToolRequest` handler.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | which names alias, and the replay bar | want (acceptance bar) | **maintainer: seed from the ticket** — `name`/`symbol`→`qname`, `file`→`path`; replay = those names over every served tool; the real names stay unmeasured until the next scorecard, and the stop rule governs additions |
| W2 | stamp error answers with the server build (*Open*) | want | **maintainer: its own ticket** — out of 490, a follow-up |
| W3 | silent rename or a note on the answer | want | **maintainer: one short note**, `` `name` read as `qname` `` |
| W4 | the behaviour target when a refusal names the right parameter | want (acceptance bar) | **maintainer: keep the pre-registered target** — a refusal still counts as an error |
| H1 | which tools take the aliases | how | 490:13-15 names `qname` and `path`; every tool whose schema has one; no tool has a real `name`/`symbol`/`file` (manifest) |
| H2 | declared in the schema or hidden | how | hidden, a pre-validation rename: a declared alias is a new parameter on 11 tools, against the surface budget (412-C1, `tests/test_tool_surface_budget.py`) |
| H3 | where the rename runs | how | ahead of `jsonschema.validate` in the SDK's lowlevel handler (`mcp/server/lowlevel/server.py:538`), the only place before the closed schema refuses |
| H4 | alias beside its canonical name | how | refused, never merged (490:34) |
| H5 | wording of a refusal | how | names the parameter(s) carrying the target, then every parameter (490:14 "names the right one") |

**Exposure-checker:** 1 ticket-blind dispatch, 5 found — tools (→ H1), schema vs hidden (→ H2), silent vs note
(→ W3), admission bar for aliases (folded into W1), behaviour target wording (→ W4).

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-19 | autorun 490 then 491, `--no-reviewer`, each its own PR | maintainer |
| 2026-12-19 | W1 seed from ticket · W2 own ticket · W3 one note · W4 keep target | maintainer |

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Why · Scope / Deliverables · Measurement · Open) | 5 decomposed | ROWS: C=3 R=4 G=1 AC=2`

`CLARIFICATION: 9 raised | 9 self-resolved (cited: 5 by source, 4 by the human's W1–W4 answers) | 0 for human decision`

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "a common wrong parameter name (`name` or `symbol` for `qname`, `file` for `path`) gets the answer. A name that maps to no single parameter gets a refusal that names the right one" | rename the three; refuse the rest naming the parameters | in scope |
| R1 | Scope 1 | "list the wrong names actually sent" | the anchors hold counts only; W1 seeds from the ticket | in scope |
| R2 | Scope 2 | "Decide where the mapping lives" | H2/H3: a rename ahead of the SDK's validation; the schema stays closed | in scope |
| R3 | Scope 2 | "an alias given together with its canonical name is refused, never merged" | also two aliases of one target | in scope |
| R4 | Scope 3 | "spawn the server, send a wrong-name call over stdio, and assert the answer (or the refusal text)" | both, in one stdio session | in scope |
| AC1 | Measurement | "replay the recorded wrong-name calls … answer or name the right parameter" | W1: the seeded names over every served tool | in scope |
| AC2 | Measurement | "0 wrong-name errors on both anchors" (first build after release) | W4; read from the next scorecard | in scope (post-release) |
| C1 | Stop rule | "Never alias every guess" | 3 aliases, no more | in scope |
| C2 | Open | "Stamping error answers with the server build" | W2: its own ticket | out of scope |
| C3 | Rulebook (R7.2) | "record the task's token spend" | frontmatter, BACKLOG row removed, TOKEN_LEDGER row | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | every replayed call answers or names the parameters | 78 (tool, alias) pairs: `{renamed: 18, hinted: 11, listed: 49}` | falsifiable |
| AC2 | 0 wrong-name errors on both anchors | the next scorecard's A1 row | falsifiable, after release |

### Gap analysis

- `close_schema` sets `additionalProperties: false`; FastMCP serves with `strict_input_validation=True`, so the SDK
  refuses an unknown key in `jsonschema.validate` (`mcp/server/lowlevel/server.py:538`) before FastMCP's middleware
  (`fastmcp/server/mixins/mcp_operations.py:77`). Verified live: `read_symbol` with `name=` returns `Input validation
  error: Additional properties are not allowed ('name' was unexpected)`.
- `impact` / `impact_modules` take plural `qnames` / `paths`; a list is a different shape, so an alias there is refused
  and pointed at the plural.

`BASELINE: green — 175 passed across the 4 touched-area test files (Docker)`

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_mcp_server.py tests/test_tool_surface.py tests/test_tool_manifest.py tests/test_provenance_stamp.py
175 passed in 23.67s
Ran at 280177d77eeb4244305ded1b3740afaaf9450945 (pre-change)
```

The host run of the same set is 15 failed / 160 passed: the fake adapter cannot launch through a quoted path on native
Windows (`AdapterError … WinError 2`), the platform limitation 494 and 495 recorded. Index-dependent values are read in Docker.

`TRACK: backend — 0/4 touched files under UI paths`

`RULE SECTIONS: 4 applicable — 4 by change-type | 0 by recalled handle — R5.11 (change-type: a tool's entry) ✅ the rename and refusal are decided before the tool runs, R6.5 (change-type: new behaviour) ✅ the proving test fails on the base wiring (6 failed), R6.6 (change-type: new Python) ✅ ruff clean and mypy clean on both modules, R7.5 (change-type: new code) ✅ comments ≤ 3 lines`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. `code_atlas/param_alias.py`: `ALIASES` and `remap(tool, arguments, parameters)` — renames an alias whose target the
   tool has, notes it, refuses an unknown name (`unknown()`: the parameters carrying an alias's target, else a near
   spelling at cutoff 0.8, then every parameter) and refuses two names for one parameter.
2. `code_atlas/main.py`: `serve()` records each tool's schema property names; `accept_aliases` wraps the SDK's
   `CallToolRequest` handler — refuse as `isError`, or rename and delegate, so strict validation runs on canonical
   names. A `ContextVar` carries the notes; `noted` adds `parameter_note` to the tool's dict answer.
3. `docs/SECURITY_STANDARD.md` SEC-MCP-04: the proving test joins the row — the schema stays closed.

code graph: find_callers code_atlas.main.build_server exclude_tests — 4 production callers (`code_atlas.main.main`, `code_atlas.query._run`, `onboarding_llm.server.run`, `scripts.gen_tool_manifest.build_manifest`), reason `ok`; every one gets the aliases, none reads the request handler.

### Rejected alternatives

- (a) Declare the aliases in the schema (deprecated, optional): 11 tools gain a parameter, against the surface budget,
  and every client is shown three names nobody should send.
- (b) A FastMCP middleware: runs after the SDK has already refused the call (gap analysis).
- (c) Turn off `strict_input_validation`: reopens every unknown key, against SEC-MCP-04.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| a `ContextVar` set in the async handler reaches the tool body | verified | the stdio and in-process tests read `parameter_note` on the answer |
| `request_handlers[CallToolRequest]` is the SDK's validating handler after `build_server` | verified | the base-wiring run: 6 tests fail with the SDK's own message |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | the map and refusal | `code_atlas/param_alias.py` | none (new) | G1 R2 R3 C1 | 1/1 |
| 2 | handler wrap, note | `code_atlas/main.py` | the 4 callers of `build_server` | G1 R2 | 1/1 |
| 3 | proving test | `tests/test_param_aliases.py` | none (new) | AC1 R3 R4 | 1/1 |
| 4 | SEC-MCP-04 row | `docs/SECURITY_STANDARD.md` | `test_security_standard.py` | R2 | 1/1 |
| 5 | working doc, frontmatter | `docs/tasks/490_parameter-aliases.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |
| 6 | BACKLOG row removed | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |
| 7 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C3 | 1/1 |
| 8 | core module count 115 → 116 (added at the gate, deviation) | `tests/test_sql_confinement.py`, `tests/test_core_is_language_agnostic.py` | themselves | C3 | 2/2 |

### Recalled handles

| # | Handle | Answer |
|---|---|---|
| 1 | 412-C1 (`a-new-parameter-meets-the-surface-guards`) | does not apply — no parameter is added; `tests/fixtures/tool_manifest.json` is unchanged and `test_tool_manifest.py` passes |
| 2 | 366-C1 (FastMCP middleware blind spot) | traced — `mcp_operations.py:77` registers the SDK handler with `validate_input`; the wrap sits in front of it |

`HANDLES: 2 recalled | 1 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 replay | logic over the served schemas | `test_every_seeded_alias_over_every_tool_answers_or_names_the_parameters` | the served server's own schemas | ✅ |
| G1 answer | integration (client → server) | `test_an_aliased_read_answers_as_the_canonical_one_does`, `test_file_is_read_as_path` | fake adapter | ✅ |
| R3 doubled name | integration | `test_a_refusal_reaches_the_client_naming_the_right_parameter` | fake adapter | ✅ |
| R4 stdio | end to end (two processes) | `test_a_wrong_name_over_stdio_answers_and_a_doubled_one_is_refused` | fake adapter | ✅ |
| AC2 behaviour | field (scorecard) | the next scorecard's A1 row, after release | the two anchors | ✅ (post-release by the ticket's own definition) |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_param_aliases.py
```

### Rollback

Revert the squash commit: no stored data, no contract or schema change. One repo (`app`).

`SCOPE: M` (confirmed: 2 code files, 1 test, 4 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

Main session, commits `4d636947` (map, wiring, proving test) and `75730620` (the refusal hint). Deviation: the replay
showed `file` → "Did you mean `depth`?" on tools without `path` (difflib); an alias now points only at parameters
carrying its target, and the replay is a test.

Proving test and the touched-area files, post-change (re-run on the reviewed tree):

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_param_aliases.py tests/test_mcp_server.py tests/test_tool_surface.py tests/test_tool_manifest.py tests/test_provenance_stamp.py tests/test_security_standard.py tests/test_sql_confinement.py tests/test_core_is_language_agnostic.py
635 passed in 24.16s
Ran at 5f0858433d25d429c20bfce878d1756d671e4757
```

Fails without the wiring (`code_atlas/main.py` at the base, the new module and test present):

```
$ scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_param_aliases.py
6 failed, 9 passed in 6.14s
Ran at 280177d77eeb4244305ded1b3740afaaf9450945 (pre-change)
```

Deviation at the gate: the first `gate.sh --docker` (at `175bc4c0`) was red on 3 tests — two guards pin the core's module
count (115, now 116 with `param_alias.py`), taken in `5f085843` as change-list row 8; and
`test_install_skew.py::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout` at 10.02 s against 10 s under the
full parallel run, green alone in the test image (372 passed with the two guards). Re-run: GATE GREEN, 27/27, at `5f085843`.

`ruff check` clean; `mypy` clean on both modules. `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON`. `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`, so the waiver holds.

**Challenger.** One ticket-blind dispatch plus one resume (74,637 subagent tokens as reported after the resume). It got ticket lines 1–52 and the
`main...ee6a93ef` diff (working doc excluded); it ran the 18 tests in the test image itself, all passed.

Findings, adjudicated:
1. **F1 — `parameter_note` lands on a `minimal` answer too, a key no manifest declares.** Not taken: W3, the
   maintainer's "one short note"; the note is how a caller learns the canonical name, and it appears only on an
   aliased call.
2. **F2 — a refusal made by the rename runs outside `adoption.wrap`.** Not taken: the SDK's schema refusal ran
   there before too; no regression.
3. **F3 — the replay's assert would raise `IndexError` on a tool with no parameter. Taken** (`7765a1cd`): it now
   reads the refusal's whole parameter list. The pinned 18/11/49 stay exact on purpose (495's lint).
4. **F4 — ContextVar isolation across concurrent calls.** Info: each request runs in its own task context.

Its 2 can't-tell were settled on resume, given the maintainer's W1/W2 record: it read the anchor meta files itself
(counts only, no parameter names) and judged R6 met — with the caveat that a replay of real recorded names stays
unmeasured until the next scorecard — and R7 met (W2: its own ticket).

`CHALLENGER VERDICT: 8 requirement(s) rebuilt | 8 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

**`Ph3/4 proven by`: 10/10 rows**

| Rows | Proven by |
|---|---|
| G1 | `test_an_aliased_read_answers_as_the_canonical_one_does`, `test_file_is_read_as_path` |
| R1 | Phase 0: the anchors hold counts only; W1 |
| R2 | `test_an_unknown_name_is_still_refused_before_the_tool_runs`; Phase 3's base-wiring run (6 failed) |
| R3 | `test_two_names_for_one_parameter_are_refused_never_merged`, `test_a_refusal_reaches_the_client_naming_the_right_parameter` |
| R4 | `test_a_wrong_name_over_stdio_answers_and_a_doubled_one_is_refused` |
| AC1 | `test_every_seeded_alias_over_every_tool_answers_or_names_the_parameters`: 18 renamed, 11 hinted, 49 listed |
| AC2 | deferred by its own definition: the next scorecard after release (W4) |
| C1 | `ALIASES` holds 3 entries |
| C2 | W2: out of scope, a follow-up |
| C3 | Phase 5 |

Verdict: **clean (challenger only — REVIEWER: OFF)**.

After the challenger: `5f085843` changes two literals (115 → 116) in the core's module-count guards — checked in the main
loop, not by the challenger; GATE GREEN at it.

Reviewed at 5f0858433d25d429c20bfce878d1756d671e4757 — files: `code_atlas/param_alias.py`, `code_atlas/main.py`, `tests/test_param_aliases.py`,
`docs/SECURITY_STANDARD.md`, `tests/test_sql_confinement.py`, `tests/test_core_is_language_agnostic.py`; working doc exempt.

## Phase 5 — finalise

**Durable lesson:** none new. The SDK-validates-before-middleware constraint is 366-C1's shape, recalled in Phase 0;
the module-count guards caught the new core module as designed. `docs/LESSONS.md` is untouched.
`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

**Follow-up (W2):** stamp error answers with the server build, so the scorecard splits A1 by build — its own ticket,
not yet numbered.

**Outward actions** (handover authorisation + AGENTS.md standing approval): push `feat/490-parameter-aliases`; open its PR.
Opened [#252](https://github.com/cuongdinhngo/code-atlas/pull/252). Deferred: merge, post-merge RECONCILE, tracker writes.

```
DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — enabled for this run. Whether it ran is the review phase's record, not this line: a run that stopped before review ran no challenger.
  1c. HIGH-STAKES WAIVER: the waiver was checked against high_stakes_paths.
      HIGH-STAKES: 0 changed path(s) match high_stakes_paths
  2. UNCHECKED AGENT CLAIMS: 4 — no command derived these values.
       - PR-EXISTS: no PR at t0
       - TREE-COMPARISON: branch absent at t0
       - LOCAL-HEAD-PUSHED: branch absent at t0
       - PROVING-TEST: bash scripts/docker-test.sh pytest -q -p no:cacheprovider tests/test_param_aliases.py
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 /c/Users/cuong.ngo/.claude/plugins/cache/mango-plugins/mango/1.38.0/scripts/reconcile.py run .mango/run-contract-490.txt --phase post-merge --repo D:/PROJECTS/code-atlas --pr <pr.json> — where <pr.json> is the PR host's view of the merged PR as JSON with state, headRefOid and mergeCommit (with gh: gh pr view feat/490-parameter-aliases --json state,headRefOid,mergeCommit > <pr.json>)
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. The 1b line names the seat only: the challenger did run — one ticket-blind round plus one resume, 8 of 8 met; F3 taken in 7765a1cd; F1 (note on a minimal answer) and F2 (alias refusals outside the adoption meter) not taken, reasons in the working doc's Phase 4.
  6. Its 2 can't-tell (R6, R7) were settled on resume with the maintainer's W1/W2 record, not with new code: the anchors hold counts only, so no recorded wrong name was replayed. The mechanism replay is the 3 seeded aliases over all 26 tools (18 renamed, 11 hinted, 49 listed); the ticket's "39/39" over real names stays unmeasured until the next scorecard.
  7. Behaviour target (W4, unchanged): 0 wrong-name errors on both anchors, read from the first scorecard after a release carrying 490. Not measurable in this PR.
  8. After the challenger: 5f085843 changed two module-count literals (115 → 116), outside the Gate-2 change list (row 8 added as a deviation) and outside the bound CHANGED_PATHS of TREE-COMPARISON. Checked in the main loop and by the gate, not by the challenger.
  9. First `gate.sh --docker` (175bc4c0) was GATE RED on 3 tests: the two guards above, and `test_install_skew.py::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout` at 10.02 s vs 10 s under the full parallel run — green alone in the test image, not touched by this change. Second run at 5f085843: GATE GREEN, 27/27, whole `pytest -q` included.
  10. Index-dependent tests run in the test image (Docker), not on this host: the fake adapter cannot launch on native Windows (WinError 2), the 15 host failures recorded in BASELINE. Host `gate.sh` cannot run here (`.venv/bin/python`).
  11. The base-wiring ("fails without") run kept the new module and test uncommitted on the base commit; it is stamped `(pre-change)`.
  12. W2 follow-up (stamp error answers with the server build) is not numbered yet; the TOKEN_LEDGER row's PR link was written as #252 before the PR opened, then checked against the opened PR's number.
  13. Unmeasured: main-loop spend. Deferred to the maintainer: the merge, the post-merge RECONCILE, any tracker write.
```

```
RECONCILE
  conditions: 4 declared | 3 re-run | 3 holding | 0 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge
  phase     : close | reviewer: off | challenger: on | branch: feat/490-parameter-aliases
    PR-EXISTS: HOLDING — OPEN
    TREE-COMPARISON: PENDING-MERGE — not run before the merge — run --phase post-merge after it
    LOCAL-HEAD-PUSHED: HOLDING — 
    PROVING-TEST: HOLDING — (the test image built and the proving test passed)
  PENDING MERGE: 1 condition(s) not verified by this run — never holding. After merging: git fetch origin && reconcile.py run <contract> --phase post-merge
```

## Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 54,353 |
| review | `challenger` round 1 + one resume settling its 2 can't-tell | 74,637 |

`LEDGER TOTAL: 128,990 · top cost driver: challenger (review)`. Analysis, design and execute ran in the main loop, unmeasured.
