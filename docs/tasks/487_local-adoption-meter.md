---
id: 487
slug: local-adoption-meter
title: "Local adoption meter: which tool is called, in which session and phase — never sent anywhere"
phase: 2
milestone: "Factory sensor 2027"
status: done
depends_on: []
touches: [code_atlas/store.py, code_atlas/main.py, code_atlas/query.py, code_atlas/cli.py, tests/test_adoption_meter.py, docs/tasks/487_local-adoption-meter.md]
---

## Goal

A year-long baseline of whether agents call code-atlas, so that the 0.17 tool profile and the 1.0
A/B both start from measured use, not from guesses.

## Why

Adoption is the binding constraint in the evidence (484). Whether the grep-time nudge changes what
an agent does has never been measured (300). Today the only local record is `fit_counts` in the
index (`store.py`), and shell calls are not counted at all.

## Scope / Deliverables

- Extend the local record: tool, session id, and the mango phase when the caller passes one. Shell
  `code-atlas query` calls are counted too.
- A reader (a CLI flag or a script) that prints use per tool, per session, and the share of sessions
  with ≥ 1 `impact` or `find_callers` call.
- Record shapes and counts only: no argument values and no repo text.

## Acceptance criteria

- One MCP call and one shell `query` call each add exactly one record. A test shows it, and is shown
  failing first (R6.5).
- No network call is reachable from the code path. The existing R4 guard covers it.
- Turning it off leaves answers byte-identical (R4.2).

## Constraint

- R4: local only, no telemetry over the network.
- No new MCP tool for this. A reader in `scripts/` or a CLI flag is enough.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-13
- **Current phase:** finalise (Phase 5) — review clean (challenger only — REVIEWER: OFF), Reviewed at `4a5bf07c`;
  container gate GREEN 26/26 at `4a5bf07c`
- **Next action:** maintainer reviews and merges the PR (merge is the human's), then runs the post-merge RECONCILE
  (DISCLOSURE 3b) and applies the deferred `docs/LESSONS.md` block. Revert: revert the squash commit on `main`.
- **Blocked on:** —
- Gate 2 status: cleared
- **KEY:** 487 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 487 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Worktree at `main@2bf647bb` (no branch cut yet; the branch is `feat/487-local-adoption-meter`). Contract
  `.mango/run-contract-487.txt`; RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far (for the Phase 5 ledger): refine exposure-checker (`challenger`) 54,193 subagent tokens as the host
  reports them; main loop unmeasured. Budget: call-ceiling unknown (no token budget given at handover).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)`
`REFINE: 13 unresolved surfaced | 1 want-decision asked | 12 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `fit_counts` in the index (`code_atlas/store.py` `fit_meta_key`,
`bump_fit_count`, `list_fit_counts`), shell `code-atlas query` (`code_atlas/query.py`), the R4 network guard
(`tests/test_security_standard.py::test_security_md_names_every_package_that_reaches_the_network`), R4.2 and R6.5
(`docs/ENGINEERING_RULES.md` §4, §6), epic 484. Ambiguous: "(300)" cites a phase-1 task whose file was archived at the
phase-2 reset (`docs/TOKEN_LEDGER.md`); it is cited as history, not as code to change. To be created: the meter, the
reader, the proving test.

`RECALL: 4 claim(s) surfaced | 0 by symbol | 4 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle: `a-long-writer-makes-reader-writes-wait` (400-C1) — a per-call write beside a build's transaction waits
5 s and drops (H1); `a-named-value-in-the-ticket-is-the-bar` (457-C2) — "exactly one record" and "byte-identical"
are tested literally; `a-closed-vocabulary-is-checked-by-membership` (421-C1) — the phase is checked against a named
set (H4); `a-new-parameter-meets-the-surface-guards` (412-C1) — a new knob and a new `query` flag meet the config and
CLI surface tests before review.

The exposure-checker (1 ticket-blind dispatch) raised four items; each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | where the records live | how | a separate SQLite file beside the index (`adoption.db` next to `graph.db`), written only through `store.py` (R1.4): it survives a rebuild without a carry (`store.py` `_carry_fit_counts`), never waits behind a build's write transaction (400-C1, `fit.py` `_countable` drops counts during a build), and keeps a day and a session out of the graph's rows (R4.2; `docs/design/fit.md` "must not enter determinism-compared nav payloads") |
| H2 | one record's shape | how | one row per served call: UTC day, the call's ordinal within its session, session, channel (`mcp` or `shell`), phase, tool. No argument, no reason, no repo text (ticket Scope 3). The ordinal keeps call order inside a session without storing a clock time (ticket Why, 300) ⟵X1 |
| H3 | the session id | how | `CA_SESSION`, else `CLAUDE_CODE_SESSION_ID` (the host's own id, so a session's MCP and shell calls join), stored as a SHA-256 prefix, never verbatim (Scope 3). Else MCP: one id minted per server process (a stdio server serves one client session); shell: no session |
| H4 | how the caller passes the phase | how | env `CA_PHASE`, read at record time, kept only when it is one of mango's phases (`refine`, `analysis`, `design`, `execute`, `review`, `finalise`, `quick`), else `other`; absent is no phase (Scope 1 "when the caller passes one"; 421-C1). Not a tool argument: no schema changes (Constraint "No new MCP tool"; `main.py` `close_schema`). A server reads its launch env, so over MCP a phase is per server ⟵X3 |
| H5 | what a shell call counts | how | one record per tool request a `code-atlas query` invocation answers (a `--batch` of N is N); a flag mode (`--verify-refs`, `--verify-claims`, …) one record under its mode name (Scope 1 "Shell `code-atlas query` calls are counted too"). The fit and cost counters stay MCP-only (`query.py` docstring, 382) |
| H6 | which MCP tools count | how | every served tool, `get_index_status` included: the meter is not read through it, so it cannot move its own answer (`fit.py` `SELF_OBSERVING_TOOLS` reason does not apply) |
| H7 | the off switch | how | a `CA_*` knob, `adoption_meter`, default on (Goal: a year-long baseline needs it on), in `QUERY_ONLY_KEYS` so the config id, and so every answer, stays byte-identical when it is turned off by env (AC3; `config.py` `_config_env_slice`) |
| H8 | the reader | how | `code-atlas query --adoption`, JSON: per tool (by channel, by phase), per session, and the share (Constraint: "a CLI flag is enough"; `query.py` already hosts the non-tool modes). Reading records nothing |
| H9 | no index | how | no `.code-atlas/` directory → no record, as fit does (`fit.py` `_countable`); a failed write never reaches the answer (`store.py` `_write_counts`) |
| H10 | no network | how | the meter lives under `code_atlas/`, which the R4 sweep walks whole (`tests/test_security_standard.py` `_network_packages`) (AC2) |
| H11 | retention | how | every row kept, none pruned or rolled up: the Goal asks for a year, and a row is a few dozen bytes ⟵X4 |
| H12 | fit counters | how | unchanged; `test_shell_calls_bump_no_fit_counter` keeps holding (382) |
| W1 | which sessions the share divides by | resolved by human (inbox answer — accepted the recommendation) — option 1: every MCP server session, a `session-start` row written at server start | the ticket names the share, not its denominator; the 0.17 profile and the 1.0 A/B read it (epic 484), so the maintainer owns it (refine tie-breaker (a)) ⟵X2 |

**W1 — the open question, verbatim.** *"The share of sessions with ≥ 1 `impact` or `find_callers` call" — which
sessions are in the denominator?*

1. **(Recommended, 8/10)** Every MCP server session, including one in which the agent called nothing: the server
   writes one `session-start` row when it starts, so a session where the agent never reached for code-atlas is
   counted. This is the epic's own question ("agents do not reach for tools unprompted … 58% of trials") — without
   it the meter cannot see a zero. Cost: one extra row per session, and the start row is not a call (AC1 still holds:
   one call, one record).
2. **(5/10)** Only sessions with ≥ 1 call to a tool other than `get_index_status`: excludes the status check an
   agent is taught to run first, but a session that called nothing stays invisible, so adoption reads high.
3. **(4/10)** Every session with ≥ 1 recorded call (the ticket's literal words): simplest, but the zero-call
   sessions — the very thing the baseline exists to count — never appear.

Shell calls with no session id are outside every option's denominator; the reader prints their count beside it.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-13 | W1 answered: option 1 (every server session in the denominator) | by human (inbox answer — accepted the recommendation) |

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Why · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=2 R=3 G=1 AC=3`
`CLARIFICATION: 13 raised | 13 self-resolved (cited) | 0 for human decision`

W1 counts among the resolved: the maintainer answered it (Phase 0 Decision log, option 1), so it no longer reaches `j`.
`TRACK: backend — 0/6 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "A year-long baseline of whether agents call code-atlas" | on by default, every row kept (H7, H11) | ✅ |
| R1 | Scope | "Extend the local record: tool, session id, and the mango phase when the caller passes one. Shell `code-atlas query` calls are counted too." | H1–H6 | ✅ |
| R2 | Scope | "A reader … that prints use per tool, per session, and the share of sessions with ≥ 1 `impact` or `find_callers` call" | H8; the share's denominator is every MCP server session (W1, option 1) | ✅ |
| R3 | Scope | "Record shapes and counts only: no argument values and no repo text" | H2, H3 (hashed id), H4 (membership) | ✅ |
| AC1 | AC | "One MCP call and one shell `query` call each add exactly one record. A test shows it, and is shown failing first (R6.5)" | proving test, red on the base | ✅ |
| AC2 | AC | "No network call is reachable from the code path. The existing R4 guard covers it." | H10 | ✅ |
| AC3 | AC | "Turning it off leaves answers byte-identical (R4.2)" | H7; a test compares payloads on and off | ✅ |
| C1 | Constraint | "R4: local only, no telemetry over the network" | H1, H10 | ✅ |
| C2 | Constraint | "No new MCP tool for this. A reader in `scripts/` or a CLI flag is enough." | H8 | ✅ |

The Why section carries no requirement of its own; its two citations (484, 300) shape H2 and W1.

**Gap.** Only `fit:`/`cost:` counters exist, keyed by tool and outcome, in the index; no session, no phase, no
channel; shell calls record nothing (`main.py` `build_server(count=False)`).

`RULE SECTIONS: 6 applicable — 5 by change-type | 1 by recalled handle — §1 (change-type) ✅ R1.4 the meter's file is written only through store.py, §4 (change-type) ✅ R4.1 no network and R4.2 answers identical with the meter on or off, §5 (change-type) ✅ a failed record never reaches an answer, §6 (recalled handle) ✅ R6.5 the proving test and each guard seen red first, §7 (change-type) ✅ R7.2 ledger and R7.6 fit.md extended in place, §9 (change-type) ✅ the session id hashed, the phase checked by membership, no repo text stored`

`BASELINE: red — 6 failed on this native-Windows host, all platform shapes the suite does not support there (AGENTS.md "test suite + dev loop stay POSIX"): test_fit_counts::test_counting_survives_an_index_deleted_under_the_handle, test_query_cli::test_a_reader_that_closes_the_pipe_is_not_an_unreadable_index (2 params), test_config::test_env_beats_project_file_beats_default[CA_DB_PATH], test_config::test_an_absolute_db_path_wins_over_the_root, test_est_tokens::test_a_read_records_its_tokens_and_the_cited_file_and_doubles; 508 passed (tests/test_fit_counts.py tests/test_query_cli.py tests/test_config.py tests/test_security_standard.py tests/test_est_tokens.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py)`

The build stage re-captures it on a POSIX host (Docker) before any delta is judged.

Ran at 2bf647bbe11d40b4a02953eec30013076d69d28f (pre-change)
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_fit_counts.py tests/test_query_cli.py tests/test_config.py tests/test_security_standard.py tests/test_est_tokens.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py
6 failed, 508 passed, 2 warnings in 197.35s (0:03:17)
```

## Phase 2 — design

**Approach.** One small core module, `code_atlas/adoption.py`, owns the meter; `store.py` owns its file.
- `store.py`: `adoption_db_path(db_path)` = `adoption.db` beside the index (H1); the file is made by
  `_create_private` (0600, a link refused: SEC-IN-04, SEC-IN-12) and written on a kept handle under the fit lock, like
  `_write_counts` (a failure drops the handle, never raises: H9, §5). One table `calls(day, session, seq, channel,
  phase, tool)`; one `INSERT … SELECT COALESCE(MAX(seq), 0) + 1 … WHERE session = ?` keeps the ordinal atomic across
  processes that share a session (H2, H3). A reader returns the rows.
- `adoption.py`: `session_id(env)` (H3: `CA_SESSION`, else `CLAUDE_CODE_SESSION_ID`, SHA-256 prefix; else one id per
  server process, minted once; a shell call with neither has no session), `phase(env)` (H4: membership in the seven
  mango phases, else `other`, absent → none), `record(config, channel, tool)` (no-op when the knob is off or there is
  no index file: H7, H9), `wrap(name, config, channel, tool)` (records once per served call, in `finally`, so a raised
  call counts too), `start_session(config)` (W1: the `session-start` row, not a tool), `report(path)` (H8).
- `main.py`: `build_server(…, channel="mcp")` wraps **every** served tool with `adoption.wrap`, `get_index_status`
  included (H6), independent of `count` (H12: fit/cost stay count-gated). `main()` writes the `session-start` row
  before `run()`, so a test server built in process adds no start row (AC1 stays one call, one record).
  `usage()` names `--adoption`.
- `query.py`: the shell server is `build_server(config, count=False, channel="shell")`, so a batch of N is N records and
  a re-asked claim is one record under its tool; the four modes that answer without a tool (`--verify-refs`,
  `--undocumented`, `--snapshot-symbols`, `--changed-since`) record one row under their mode name (H5). `--refs-diff`
  reads no index and records nothing. New mode `--adoption` prints the reader's JSON and records nothing (H8, C2).
- `config.py`: knob `adoption_meter` (bool, default `true`) in `KNOB_KEYS` and `QUERY_ONLY_KEYS` (H7, AC3).

H5 refined, not changed: a `--verify-claim(s)` run is counted by the tool calls it re-asks (one per claim), because it
goes through the same wrapped server; the four index-direct modes count one row each.

**Reader shape** (`code-atlas query --adoption`, JSON, keys sorted): `records`; `by_tool` → tool → `{total,
by_channel, by_phase}`; `by_session` → session → `{calls, tools}`; `sessions` → `{started, with_impact_or_find_callers,
share}` where `started` counts `session-start` rows (W1 option 1) and `share` is `null` at 0; and
`shell_calls_without_session`, printed beside the share, outside its denominator (Phase 0, W1 note).

**Rejected alternatives.**
- Rows in `graph.db` `meta`, like `fit:` — a per-call write behind a build's write transaction waits 5 s and is dropped
  (400-C1), a full rebuild needs a carry, and day/session would sit in the graph's file (H1).
- Extending `fit.wrap` — it skips `get_index_status` and is off on the shell route by design (260, 382); the meter
  counts both, so a second wrapper is the smaller honest change.
- A `scripts/` reader — it would duplicate the store's read; the ticket allows either, and `query` already hosts the
  non-tool modes (C2).
- Dropping `code_atlas/cli.py` (named in the ticket's `touches:`) — `code-atlas-build` serves no tool call; the
  reader is a `query` mode, so `cli.py` is not changed.

**Assumptions.**
- A stdio server process serves one client session — **verified** (`main.py` `main()` runs one `FastMCP.run()` per
  process on stdin/stdout; MCP stdio transport is one connection).
- `INSERT … SELECT MAX(seq)+1` is atomic against a second writer of the same file — **verified** (SQLite serialises
  writers; one statement is one implicit transaction).
- Claude Code exports `CLAUDE_CODE_SESSION_ID` to the MCP servers and shells it launches — **novel-untested** (host
  runtime). Not load-bearing: the proving test sets the variable itself, `CA_SESSION` overrides it, and its absence
  falls back to one id per process, which W1's denominator still counts. Recorded in DISCLOSURE, not a gate item.

`HANDLES: 4 recalled | 4 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

Ran at 2bf647bbe11d40b4a02953eec30013076d69d28f (pre-change)
```
$ grep -rn "build_holds_live_db(" code_atlas --include=*.py
code_atlas/index_lock.py:188:def build_holds_live_db(db_path: Path) -> bool:
code_atlas/tools/fit.py:61:    return not build_holds_live_db(config.db_path)
code_atlas/tools/freshness.py:87:    if build_holds_live_db(config.db_path):
code_atlas/tools/get_index_status.py:228:            reset_skipped = build_holds_live_db(config.db_path)
$ grep -n "exactly one record\|byte-identical" docs/tasks/487_local-adoption-meter.md | head -2
33:- One MCP call and one shell `query` call each add exactly one record. A test shows it, and is shown
36:- Turning it off leaves answers byte-identical (R4.2).
$ grep -rln "CA_PHASE\|CA_SESSION\|CLAUDE_CODE_SESSION_ID" code_atlas tests scripts --include=*.py
(exit 1)
$ grep -rln "KNOB_KEYS\|def test_every_flag_the_usage_names" tests
tests/test_config.py
tests/test_config_provenance.py
tests/test_help_prints_usage.py
tests/test_limits_and_containment.py
tests/test_orientation.py
$ grep -rl "build_server(" tests code_atlas scripts --include=*.py | wc -l
30
```
- `a-long-writer-makes-reader-writes-wait` — traced: the build-wait guard lives only on the `graph.db` writers (fit,
  freshness, status). The meter writes a different file no build holds, so it needs no such guard and never waits.
- `a-named-value-in-the-ticket-is-the-bar` — traced: lines 33 and 36 are asserted literally — a row-count delta of
  exactly 1 per call on each channel, and `json.dumps` equality of answers on and off.
- `a-closed-vocabulary-is-checked-by-membership` — traced: no phase or session vocabulary exists yet (empty result), so
  `adoption.PHASES` is the one definition site and the test checks an unknown phase lands as `other`.
- `a-new-parameter-meets-the-surface-guards` — traced: the knob meets `test_config.py` (precedence case, count and
  order pins: folded in), `test_orientation.py` (every knob in TOOLS.md: TOOLS.md folded in), `test_limits_and_containment.py`
  and `test_config_provenance.py` (derived from `KNOB_KEYS`, no edit); the flag meets `test_help_prints_usage.py`
  (a usage flag must be a real `query` flag: holds). The 30 `build_server` callers get a meter that writes only beside
  an existing index file and never into a payload.

**Smallest change-list**

| File/area | Change | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| `code_atlas/adoption.py` | new: session id, phase, `record`, `wrap`, `start_session`, `report` | the R4 network sweep and the write-site sweep walk it (`test_security_standard.py`, `test_index_artifact_trust.py`) | R1, R2, R3, G1, AC2 | — |
| `code_atlas/store.py` | `adoption.db` path, private create, kept-handle insert with ordinal, row reader | the fit lock and kept-handle map are shared with `fit:`/`cost:` writes (`test_fit_counts.py`, `test_est_tokens.py`) | R1, R3, C1 | — |
| `code_atlas/main.py` | every served tool wrapped by the meter (`channel`), `session-start` in `main()`, `--adoption` in `usage()` | 30 `build_server` callers (a row beside their tmp index, no payload change); per-call timing tests (one kept-handle insert) | R1, AC1, AC3 | — |
| `code_atlas/query.py` | shell channel, one row per index-direct mode, `--adoption` mode | `test_query_cli.py` mode-count and usage errors; `test_help_prints_usage.py` | R1, R2, C2, AC1 | — |
| `code_atlas/config.py` | knob `adoption_meter`, query-only | `test_config.py` pins, `test_orientation.py`, config identity (unmoved) | G1, AC3 | — |
| `tests/test_adoption_meter.py` | new: the proving tests | none identified | AC1, AC2, AC3, R2, R3 | — |
| `tests/test_config.py` | precedence case, count pin 33 → 34, order pin | none identified | AC3 | — |
| `docs/TOOLS.md` | `CA_ADOPTION_METER` row; `query --adoption` paragraph | `test_orientation.py`, `test_doc_size_budget.py` | R2, C2 | — |
| `docs/design/fit.md` | an adoption-meter section: what a row holds, what it never holds, where to read (R7.6, in place) | `test_doc_size_budget.py` | R3, G1 | — |
| `docs/tasks/487_local-adoption-meter.md` | working doc, status | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/BACKLOG.md` | 487 row status | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/TOKEN_LEDGER.md` | 487 spend row | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/LESSONS.md` | a durable lesson, if finalise records one — deferred block (`--defer`) | — | R7.2 | — |

**Rule compliance.** R1.4: SQLite only in `store.py`; `adoption.py` imports the store, never `sqlite3`. R1.1: no
language branch. R4/R4.1: no network or LLM import; the R4 sweep covers the new module. R4.2: no payload carries a meter
value; answers are compared on and off; the knob is query-only, so the config id is unmoved. R5: a failed record never
reaches an answer. R6.5: each proving test is run red on the base. R7.5: comments ≤ 3 lines. R7.6: fit.md extended in
place, nothing retold. R9 / SEC-IN-04, SEC-IN-12: the file is created through `_create_private` (0600, link refused).
§9: no argument value, no repo text; the session id is hashed.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 MCP | integration (served call → SQLite file) | integration: in-process FastMCP `Client` on `build_server`, row count before/after | n/a | ✅ |
| AC1 shell | integration (CLI → server → SQLite file) | integration: `query.main([...])` on a built index, row count before/after | n/a | ✅ |
| AC2 | logic (source sweep) | unit: the existing R4 guard walks `code_atlas/` | n/a | ✅ |
| AC3 | integration (served answers, config id) | integration: the same calls with `CA_ADOPTION_METER=false` and default, `json.dumps` equal, no row written when off | n/a | ✅ |
| R2 + W1 | logic (aggregation) | unit: `report()` over written rows, share = sessions with `impact`/`find_callers` ÷ `session-start` rows | n/a | ✅ |
| R3 | integration (bytes on disk) | integration: a unique marker in the call's arguments never appears in `adoption.db`'s bytes; the session env value never appears verbatim | n/a | ✅ |

No AC is input-shape-dependent: each expected value (a count, an equality, a ratio) is written down before running.

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_adoption_meter.py` — `python -m pytest -q -p no:cacheprovider tests/test_adoption_meter.py`
(any host; every test fails at base, where `code_atlas.adoption` does not exist).
**Regression guards:** none
Guard suites run beside it at review: `tests/test_security_standard.py`, `tests/test_index_artifact_trust.py`,
`tests/test_fit_counts.py`, `tests/test_query_cli.py`, `tests/test_help_prints_usage.py`, `tests/test_orientation.py`,
`tests/test_config.py`, `tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`.

Rollback: revert the squash commit; `adoption.db` is a local file nothing else reads, so a revert leaves it inert.
One repo, no porting. `SCOPE: M` holds (5 code files, 2 tests, docs).

## Phase 3 — execute

Branch `feat/487-local-adoption-meter`, cut from 2bf647bb. Commits: `f3162bae` meter + tests, `0bcb5ef1` docs,
`4e5d2053` review fix (write lock before the ordinal read). `implementer` dispatched (135,161 subagent tokens).

**Proving test, fails without the change** — the new test file alone on the base tree:

Ran at 2bf647bbe11d40b4a02953eec30013076d69d28f (pre-change)
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_adoption_meter.py
ERROR collecting tests/test_adoption_meter.py
tests\test_adoption_meter.py:17: in <module>
    from code_atlas import adoption, query
E   ImportError: cannot import name 'adoption' from 'code_atlas' (...\.worktrees\487\code_atlas\__init__.py)
1 error in 1.22s
```

**Sweep, axis 1 (file set).** `git diff --name-only main..HEAD`: 9 code/test/doc paths plus this doc, `BACKLOG.md` and
`TOKEN_LEDGER.md` — all in the approved list and bound in `CHANGED_PATHS`; `code_atlas/cli.py` untouched (design).
`adoption.py` imports no `sqlite3` (R1.4); `ruff check`, `ruff format --check` on the new files and `mypy` on the five
code files clean. `docs/LESSONS.md` untouched (`--defer`).

**Sweep, axis 2 (design conformance).** Every Approach bullet implemented as approved; refinements, recorded for review:
- `adoption.db` runs WAL with `synchronous=NORMAL`; its kept handle sits in its own map under the same fit lock, and
  `close_fit_connections()` closes both maps.
- The insert takes `BEGIN IMMEDIATE` before `MAX(seq)` (`4e5d2053`, challenger defect 1): the design's "one statement
  is atomic" held only against duplicates, not against a dropped row on a stale WAL snapshot.
- `report()["records"]` counts call rows only; `session-start` rows appear only under `sessions.started`, and the
  share's numerator is the started sessions that reached `impact`/`find_callers`, so it never exceeds 1.
- `--adoption` runs after the index-exists check, like every other mode (no index → no meter, H9).
- `test_config.py`'s precedence case puts `true` in the file and `false` in env: env-over-file is proven, file-over-default
  is not (the file value equals the default).
- The `0600`/link-refused test skips on Windows (no POSIX modes); the container run covers it.

**Gate-driven fixes after round 1** (the first container gate at `99892fe4` was red on three of ours; the rest of that
run was a worktree env-fault: its `.git` file points at a Windows path, so every git-reading test failed — the gate
now runs from a clean clone of the branch):
- `test_the_meter_file_is_private_and_a_link_is_refused` — the meter followed a link planted over an existing file;
  `_adoption_conn` now calls `_create_private` on every open (`b120c70c`).
- `test_the_brief_and_both_skills_teach_every_query_flag` — `--adoption` added to `scripts/gen_skill.py`, and the brief
  and both skills regenerated (`b120c70c`).
- Two core-module pins 114 → 115 (`test_sql_confinement.py`, `test_core_is_language_agnostic.py`; `b120c70c`, `4a5bf07c`).
These five paths sit outside the Gate-2 change list: the handle `a-new-parameter-meets-the-surface-guards` was traced for
the knob but not for the new flag's skill surface or the module count. Recorded as a deviation; challenger round 2 judged
the delta.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON` — ticket-blind, raw ticket above the separator plus the branch.
`high_stakes.py`: `HIGH-STAKES: 0 changed path(s) match high_stakes_paths` (exit 0), so the waiver holds.

**Round 1 at `0bcb5ef1`**, plus one resume with the fails-first output: 10 rows rebuilt, all met (row 5b, fails-first,
moved from can't tell to met on the resume). Its defects, adjudicated:
1. Per-session ordinal race across processes — taken (`4e5d2053`, `BEGIN IMMEDIATE`).
2. Shell-only sessions are outside the share's denominator — by design (W1 option 1, the maintainer's answer).
3. No record before the first build — by design (H9).
4. Files beyond the ticket's `touches:` — the Gate-2 change list governs; `cli.py` dropped by design.

**Round 2 on `99892fe4..4a5bf07c`** (re-dispatched: the fixes touched files outside the approved set): 6 touched
requirements judged, 6 met, 0 not met. Defects: per-call `_create_private` cost (low, kept: a few syscalls beside the
insert), a link race between the check and the open (the index's own window, not new), a bare `--adoption` in the brief
(consistent with its neighbours). None taken.

CHALLENGER VERDICT: 10 requirement(s) rebuilt | 10 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion

**Scope.** File axis: `git diff --name-only main..HEAD` = the 12 approved paths plus the 5 guard-surface paths above
(recorded deviation). Behaviour axis: Phase 3's refinements plus the link refusal on every open.

**Evidence on the reviewed tree** (the container built from a clean clone at this SHA):

Ran at 4a5bf07c8125ea8226874e692eb41795f6c47f6b
```
$ docker build -f docker/Dockerfile -t code-atlas-test-487 . && docker run --rm code-atlas-test-487 sh scripts/gate.sh --in-container
  PASS pytest -q (whole files per worker, 481)
  PASS tokens-to-answer (ratio >= 0.63, recall 1.0, precision 1.0)
  PASS R1.1 no language branch in core
  PASS R4.1 no LLM in core
  PASS R7.3 no AI-attribution trailer  — 5 commit(s)
  26 passed · 0 failed · 0 skipped
GATE GREEN — all 26 checks passed (container gate)
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_adoption_meter.py tests/test_core_is_language_agnostic.py tests/test_sql_confinement.py
360 passed, 1 skipped
```
The gate prints no pytest count on a pass; the run before the last pin fix (`b120c70c`) printed
`1 failed, 6719 passed, 9 skipped`, the one failure being the pin `4a5bf07c` fixes. Baseline 2bf647bb: the 6 recorded
Windows-shape failures are not in the container run. Delta-green.

`proof.py run --base 2bf647bb --head 4a5bf07c`, verbatim:
```
PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not green@head | 0 flaky | 1 could-not-run
  command  : tests/test_adoption_meter.py
    (the command): could-not-run — no preset for this runner (unittest only)
```
Exit 3, disclosed. Phase 3 holds the fails-without run (`Ran at 2bf647bb (pre-change)`).

**Clean? yes: clean (challenger only — REVIEWER: OFF).** Reviewed at 4a5bf07c8125ea8226874e692eb41795f6c47f6b.
Reviewed files: the 17 paths of `git diff --name-only main..4a5bf07c`. Working doc: `docs/tasks/487_local-adoption-meter.md`.

## Phase 5 — finalise

Stale-review guard: `git diff --name-only 4a5bf07c..HEAD` holds this working doc (exempt) and `docs/TOKEN_LEDGER.md`
(the 487 spend row and PR number; in the reviewed set, doc-gated tests re-run on the pushed head).

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| refine exposure-checker (plan stage) | mango:challenger | 54,193 |
| execute | mango:implementer | 135,161 |
| review round 1, ticket-blind, plus a resume with the fails-first output | mango:challenger | 67,383 |
| review round 2 on the delta `99892fe4..4a5bf07c` | mango:challenger | 59,443 |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 316,180 · top cost driver: execute/implementer

### Durable lesson

Two recurrences, no new claim. `docs/LESSONS.md` is deferred (`--defer`), so the edits ride as the block below.

CLAIMS: 2 claim(s) from 2 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=1 T6=0 | 0 unclassified
RECURRENCE: 2 recurring | 0 superseded (0 retired) | 1 promotion candidate(s)
FALSIFY: 1 candidate(s) checked | 1 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 1 type-2 claim(s) with seen ≥ 2 | 1 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 1 proposed | 0 human-ratified | destinations: docs/AGENT_BRIEF.md | mango files written: 0

- 412-C1 (`a-new-parameter-meets-the-surface-guards`, type 2) seen again: the new `query --adoption` flag failed
  `test_agent_surface_names_shell_route.py` and the new core module failed two `len(core_modules()) == 114` pins; the
  change list named neither. Falsification: still true — `grep -rn "core_modules()) ==" tests` finds both pins.
  Destination unchanged: widen AGENT_BRIEF P5, awaiting the maintainer's ratify (unattended run: not written).
  `/mango:promote` is the cross-ticket pass for it.
- 477-C1 (type 5, environment) seen again: the container gate built from `.worktrees/487` failed every git-reading test;
  built from a clone it was green. Stays in `docs/LESSONS.md`.

```deferred docs/LESSONS.md
In "### 477-C1": `- status: proposed · seen: 477` → `- status: proposed · seen: 477, 487`, and append to its evidence:
  487: the gate image from `.worktrees/487` failed 13 git-reading tests and 16 `test_container_hardening` errors; the
  same commit from a clone of the worktree ran GATE GREEN (26/26).
In "### 412-C1": `- status: proposed · seen: 412, 449, 470, 474` → `- status: proposed · seen: 412, 449, 470, 474, 487`,
and append to its evidence:
  487: a new `query` flag (`--adoption`) failed `test_agent_surface_names_shell_route.py` (brief and skills teach every
  flag) and a new core module failed the `len(core_modules()) == 114` pins in `test_sql_confinement.py` and
  `test_core_is_language_agnostic.py`; the change list named neither. Folded in `b120c70c`, `4a5bf07c`.
```

### Outward actions

The handover authorises: push `feat/487-local-adoption-meter`, open its PR against `main`, comment on that PR. Not
done, outside it: a merge, a tracker transition, deleting any branch, the `docs/LESSONS.md` edit above (deferred).

DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — ran twice: round 1 (plus one resume) 10/10 met; round 2 on the gate-fix delta 6/6 met.
  1c. HIGH-STAKES WAIVER: the waiver was checked against high_stakes_paths.
      HIGH-STAKES: 0 changed path(s) match high_stakes_paths (the key is empty: only the built-in signals apply)
  2. UNCHECKED AGENT CLAIMS: 1 — no command derived these values.
       - PROVING-TEST-PASSES: python -m pytest -q -p no:cacheprovider tests/test_adoption_meter.py
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — RECONCILE at close counts it `pending-merge`. After merging: `git fetch origin`, `gh pr view feat/487-local-adoption-meter --json state,headRefOid,mergeCommit > pr.json`, then `reconcile.py run .mango/run-contract-487.txt --phase post-merge --repo . --pr pr.json`.
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. Scope moved beyond Gate 2 by five guard-surface paths (`scripts/gen_skill.py`, the brief and two skills, two
     module-count pins), found red by the container gate; `TREE-COMPARISON`'s bound path list does not name them.
  6. `proof.py` could-not-run (no preset for this runner). Fails-without and passes-with are the pasted runs.
  7. The gate prints no pytest count on a pass; AGENTS.md's expected count (6,705 / 9) was not re-measured.
  8. The `0600`/link-refused test skips on this Windows host; it ran (and was red, then green) only in the container.
  9. `CLAUDE_CODE_SESSION_ID` reaching MCP servers is untested on the host (design, novel-untested); absent, MCP falls
     back to one id per server process.
  10. The pushed head differs from the gated `4a5bf07c` only in this working doc and `docs/TOKEN_LEDGER.md`; only
      the doc-reading tests ran on it.
  11. `docs/LESSONS.md` not edited (`--defer`): the two recurrences ride as the deferred block above.
