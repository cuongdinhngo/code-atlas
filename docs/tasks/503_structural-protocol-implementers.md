---
id: 503
slug: structural-protocol-implementers
title: "find_implementations lists the classes that satisfy a structural Protocol, labelled heuristic"
phase: 2
milestone: Verification
status: in-progress
depends_on: [483]
---

> From Round 5 (the Python/TS anchor, 2026-12-06..12-20).

## Goal

`find_implementations` on a `typing.Protocol` lists the classes that define every member the
Protocol declares, even when they do not name it as a base. Each such row is marked as a
structural match, not a declared one.

## Why

- **Round 5:** `find_implementations` answered `no_matches` in 15 of 15 calls across both phases.
  The anchor's ports are structural Protocols, which is the standard PEP 544 usage.
  - One PR: a port Protocol listed nothing; Grep was needed.
  - Another: `search_symbol(<port>, kind=Class)` returned only the one class named after it.
  - Three more PRs, same class.
- **Today:** the adapter emits IMPLEMENTS only when a class names the Protocol or ABC as a base
  (`adapters/python/README.md`, Protocol row). A structural match needs other files' classes, so
  the adapter cannot decide it alone.

## Scope / Deliverables

1. Design gate: where the match runs.
   - Candidate: the adapter marks an Interface as structural (a contract field). The core matches
     member-name sets at resolve time for any language that sets it. TypeScript interfaces are
     structural too, so the rule is not Python-only (R1.1).
   - State the cost on the Python/TS anchor before choosing.
2. Matched rows carry HEURISTIC tier and a `structural` mark. Declared IMPLEMENTS stay as today.
3. A call on a Protocol-typed receiver reaches the structural implementers only if step 1 shows it
   is cheap. Otherwise split it out.

## Acceptance criteria

- Fixture: a Protocol with two methods, one class with both (not subclassing), one class with
  only one. `find_implementations` lists the first, structural, and not the second.
- A nominal subclass lists exactly as today.
- The contract change, if any, bumps `contract_version` and passes `tests/contract/` (R3).

## Constraint

- No `if language ==` in the core (R1.1). Store access in `store.py` (R1.4). Comments ≤ 3 lines.

MANGO WORKING DOC (below this line is NOT part of the raw ticket)

## Session status

- **Last updated:** 2026-12-21
- **Current phase:** finalise — Gate 2 status: cleared (autorun, from the artifacts below); review clean; GATE GREEN
  (container, from a clone at `51711653`, quiet host)
- **Next action:** [#262](https://github.com/cuongdinhngo/code-atlas/pull/262) merged 2026-12-22; the anchor run is left (W1-b, W1-c)
- **Blocked on:** none
- **KEY:** 503 · **work_doc_mode:** embed · Run mode: `/mango:autorun 503 --until g2` under `/mango:orchestrate`,
  attended — `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Base `main@dca136a4`; branch `feat/503-structural-protocol-implementers` cut (`18b156c9`, `ab3c297d`). Contract
  `.mango/run-contract-503.txt` (parses at t0); RECONCILE t0:
  `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Contract bound at Gate 2 (`run_contract.py validate --phase gate2`: parses); TEST_CMD and 13 CHANGED_PATHS.
- Budget: call-ceiling unknown (no call-count history); token budget unknown (the host surfaces no usage to the harness).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 3 claim(s) surfaced | 0 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 10 unresolved surfaced | 4 want-decision asked | 6 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `find_implementations` (`code_atlas/tools/find_implementations.py:40`), the
Protocol row (`adapters/python/README.md:33`), `IMPLEMENTS` (`code_atlas/contract.py:98`), the HEURISTIC tier
(`code_atlas/contract.py:220`), `contract_version` (`CONTRACT_VERSION = 21`, `code_atlas/contract.py:52`),
`tests/contract/`, `store.py`.

Recalled (advisory): `a-named-value-in-the-ticket-is-the-bar` (457-C2: ship `structural` and HEURISTIC as named),
`count-the-cost-not-the-clock` (482-C1: state the anchor cost as counts, not only seconds),
`inheritance-walk-needs-the-languages-precedence` (450-C1: a Protocol's members include its Protocol bases').

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | the cost bar: who measures "the cost on the Python/TS anchor", and what result rules the design out | want (acceptance bar) | resolved by human (inbox answer — accepted the recommendation): (a) measure on this repo and a generated Python/TS fixture, design on those; the maintainer runs the same script on the anchor after merge; 503 stays open until those numbers land |
| W2 | Scope 3 (a call on a Protocol-typed receiver reaches structural implementers): in this ticket, or split out | want (shares W1's bar) | resolved by human (inbox answer — accepted the recommendation): (a) split Scope 3 into its own ticket now |
| W3 | TypeScript: does the TS adapter set the mark in this ticket, or only the core hook lands | want (scope) | resolved by human (inbox answer — accepted the recommendation): (a) core hook plus Python only; a follow-up ticket turns it on for TS interfaces |
| W4 | precision: a Protocol with no members, or only dunder members; very common member names (`close`); a member a class only inherits | want (acceptance bar) | resolved by human (inbox answer — accepted the recommendation): (a) a Protocol with no non-dunder member matches nothing; own or indexed-inherited members count; no cap (rows HEURISTIC, marked) |
| H1 | where the match runs | how | the ticket's candidate: the adapter marks the Interface, the core matches at resolve — adapters emit bare edges and cross-file work is the core's (R3.3, `docs/ENGINEERING_RULES.md:94`; R1.1) |
| H2 | what "defines every member" compares | how | member-name sets (Scope 1, "matches member-name sets"); no signature compare |
| H3 | a class that already declares the Protocol as a base | how | keeps its declared row only, no second structural row (AC 2; R4.2 identical rows) |
| H4 | the row's label | how | tier `HEURISTIC` (`ConfidenceTier`, `code_atlas/contract.py:220`) plus a `structural` mark, as named (Scope 2; 457-C2) |
| H5 | a Protocol that extends a Protocol | how | its members include the base Protocol's (PEP 544; 450-C1) |
| H6 | the contract change | how | ~~bump 21 → 22~~ revised at Gate 2: a new `extra` key is no bump (precedents `extra.constructor` 362, `body_hash` 384, `stub` 039, `code_atlas/contract.py:339-349`); `tests/contract/` still passes (AC 3 "if any"; R3.1) |

**Exposure-checker:** 1 ticket-blind dispatch, `EXPOSURE: 6 decision(s) found` — the cost bar and go/no-go (→ W1),
Scope 3 (→ W2), TypeScript scope (→ W3), empty/dunder Protocols, inherited members and the noise cap (→ W4), derived
Protocols (→ H5), plus how-items it named (→ H3, H4, H6).

### Open questions for the maintainer

1. **W1 — the anchor cost.** (a) **Recommended, 8/10:** the agent measures the match on this repo and a generated
   Python/TS fixture (count of member-set compares and resolve seconds), designs on those, and you run the same script
   on the Python/TS anchor after the merge; 503 stays open until those numbers land (the 496/498 pattern). (b) 5/10:
   design waits until you run the measurement on the anchor first — exactly what the ticket says, but nothing moves
   until then. (c) 3/10: drop the cost statement.
2. **W2 — Scope 3.** (a) **Recommended, 8/10:** split it into its own ticket now; the cost of step 1 is unknown here
   (W1), and Scope 3 changes call answers, not just `find_implementations`. (b) 4/10: keep it, gated on a threshold
   you name (for example: the resolve grows by under N %).
3. **W3 — TypeScript.** (a) **Recommended, 7/10:** core hook plus Python only; a follow-up ticket turns it on for TS
   interfaces, which are structural by default and would change every TS answer. (b) 5/10: both adapters set the mark
   here.
4. **W4 — precision.** (a) **Recommended, 7/10:** a Protocol with no non-dunder member matches nothing; a member counts
   when the class defines it or inherits it from a class in the index; no cap on common names (rows are HEURISTIC and
   marked). (b) 5/10: own members only, no inheritance. (c) 4/10: also cap at N matches per Protocol.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-21 | fleet run 501–505 granted (attended) | maintainer |
| 2026-12-21 | W1: (a) measure on this repo and a generated Python/TS fixture, design on those; the maintainer runs the same script on the anchor after merge; 503 stays open until those numbers land | by human (inbox answer — accepted the recommendation) |
| 2026-12-21 | W2: (a) split Scope 3 into its own ticket now | by human (inbox answer — accepted the recommendation) |
| 2026-12-21 | W3: (a) core hook plus Python only; a follow-up ticket turns it on for TS interfaces | by human (inbox answer — accepted the recommendation) |
| 2026-12-21 | W4: (a) a Protocol with no non-dunder member matches nothing; own or indexed-inherited members count; no cap (rows HEURISTIC, marked) | by human (inbox answer — accepted the recommendation) |
| 2026-12-21 | R3.5: (a) no `contract_version` bump: `structural` is an optional Node.extra key, advertised never required, as `CONSTRUCTOR_FLAG` (362) / `BODY_HASH` (384) after R3.5 was ratified | by human (inbox answer — asked to weigh pros/cons and take the best; accepted the recommendation) |
| 2026-12-21 | gate-red: re-run `scripts/gate.sh --docker` now, the host quiet (no other runner in flight); GATE GREEN → push, open the PR; the wall-clock tests are noted for a separate ticket | by human (inbox answer) |

## Phase 1 — analysis

`SECTIONS: 5 found (Goal · Why · Scope / Deliverables · Acceptance criteria · Constraint) | 5 decomposed | ROWS: C=4 R=3 G=1 AC=3`

`CLARIFICATION: 10 raised | 10 self-resolved (cited) | 0 for human decision`

Six cited in Phase 0 (H1–H6); W1–W4 answered by the maintainer (Decision log, 2026-12-21). Gate 0 closed on
the resume. `STRUCTURE: native`.

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal · Why | "lists the classes that define every member the Protocol declares, even when they do not name it as a base" | structural implementers listed, marked | in scope |
| R1 | Scope 1 | "Design gate: where the match runs … State the cost on the Python/TS anchor before choosing" | H1; the cost bar is W1 | in scope (Phase 2) |
| R2 | Scope 2 | "Matched rows carry HEURISTIC tier and a `structural` mark" | H4 | in scope |
| R3 | Scope 3 | "A call on a Protocol-typed receiver reaches the structural implementers only if step 1 shows it is cheap" | W2: split out | out of scope (W2-a) |
| W1a | W1 clause 1 | "measure on this repo and a generated Python/TS fixture, design on those" | design-time spike; numbers in Phase 2 | in scope |
| W1b | W1 clause 2 | "the maintainer runs the same script on the anchor after merge" | a committed script that reads an index | in scope |
| W1c | W1 clause 3 | "503 stays open until those numbers land" | BACKLOG/frontmatter not `done` at merge | in scope |
| W2a | W2 | "split Scope 3 into its own ticket now" | a new ticket file + BACKLOG row | in scope |
| W3a | W3 clause 1 | "core hook plus Python only" | only the Python adapter sets the mark | in scope |
| W3b | W3 clause 2 | "a follow-up ticket turns it on for TS interfaces" | a new ticket file + BACKLOG row | in scope |
| W4a | W4 clause 1 | "a Protocol with no non-dunder member matches nothing" | empty required set → no structural rows | in scope |
| W4b | W4 clause 2 | "own or indexed-inherited members count" | class members + its indexed ancestors'; the Protocol's Protocol bases too (H5) | in scope |
| W4c | W4 clause 3 | "no cap (rows HEURISTIC, marked)" | every match listed, paged like declared rows | in scope |
| AC1 | AC 1 | "`find_implementations` lists the first, structural, and not the second" | two-method Protocol fixture | in scope |
| AC2 | AC 2 | "A nominal subclass lists exactly as today" | H3 | in scope |
| AC3 | AC 3 | "bumps `contract_version` and passes `tests/contract/`" | H6 | in scope |
| C1 | Constraint | "No `if language ==` in the core (R1.1)" | the mark is contract data | in scope |
| C2 | Constraint | "Store access in `store.py` (R1.4)" | the member-set read is a store method | in scope |
| C3 | Constraint | "Comments ≤ 3 lines" | R7.5 | in scope |
| C4 | Rulebook (R7.2) | "record the task's token spend" | ledger rows | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | lists the first, not the second | fixture: `find_implementations(P)` rows == {Full}, tier `HEURISTIC`, mark `structural` | falsifiable |
| AC2 | exactly as today | the existing nominal tests' rows unchanged (`tests/test_nav_tools.py:196`) | falsifiable |
| AC3 | bumps (if any) and passes | no vocabulary/field/qname change, so `CONTRACT_VERSION == 21` stays; `pytest tests/contract/` green (Docker) | falsifiable |

code graph: search_symbol find_implementations → `code_atlas.tools.find_implementations.create::find_implementations`
(`code_atlas/tools/find_implementations.py:40`), 10 hits (main checkout's index, `answered_about_ref: main`).
code graph: impact code_atlas/tools/find_implementations.py — `create::find_implementations` (`:40`), `tests/test_mcp_server.py:1`, `tests/test_untracked_files_are_invisible.py:1` (depth 1, `answered_about_ref: main`)
code graph: find_callers code_atlas.store.GraphStore::flagged_members — `find_callers._constructor_heirs` (`code_atlas/tools/find_callers.py:760`), `find_callers._trait_constructor` (`:741`), `read_symbol.inherited_constructor` (`code_atlas/tools/read_symbol.py:457`) — the `extra`-flag reader precedent

### Gap analysis (enhancement)

| Goal | Current | Target |
|---|---|---|
| G1 | `find_implementations` reads only stored `EXTENDS`/`IMPLEMENTS` edges onto the subject (`code_atlas/tools/find_implementations.py:118-122`, `IMPL_KINDS` `code_atlas/contract.py:149`) | also the Classes whose member names cover the Protocol's |
| R2 | the Python adapter emits `Protocol` and `ABC` alike as `Interface` (`adapters/python/src/parse.py:36`, `:636-646`, node at `:968-969`) — the core cannot tell a structural one | a Protocol's node carries `extra.structural: true`; an ABC's does not |

Blast radius: `find_implementations` (one tool); the Python adapter's class node; one new store read. `impact`,
`class_diagram`, the resolver and stored edges are untouched (the match is read at query time, Phase 2). Repos: `app` only.

Inventory: no universal requirement ("all/every/no") in the ticket — N = 1.

`BASELINE: red — 27 failed / 632 passed on the targeted set (native Windows host): 16 adapter-conformance cases (sql, php), 4 tool-parity verify_refs, 2 nav_tools resolve-fixture, 6 python cross-file full_build; every one a full_build or adapter spawn on a host missing POSIX/adapters`

Ran at dca136a46ba958539b910b42dcae64e926f71fe6 (pre-change)

```
$ .venv/Scripts/python.exe -m pytest -q -rf -n auto tests/test_nav_tools.py tests/contract tests/test_answer_pagination.py tests/test_total_count_semantics.py tests/test_honesty_predicate_derived_mapping.py tests/test_qname_subject_honesty.py tests/test_python_cross_file_import_links.py
FAILED tests/contract/test_adapter_conformance.py::test_adapter_conforms[sql:batch-separator] (+ 15 more sql/php cases)
FAILED tests/test_nav_tools.py::test_find_callers_matches_resolve_fixture_baseline
FAILED tests/test_nav_tools.py::test_find_references_matches_resolve_fixture_extends
FAILED tests/contract/test_tool_parity.py::test_tool_parity[{python,php,typescript,sql}:verify_refs]
FAILED tests/test_python_cross_file_import_links.py (6 tests: assert full_build(config, store).failed == 0)
27 failed, 632 passed in 128.21s (0:02:08)
```

Per AGENTS.md this host cannot run the suite green (POSIX + every adapter); the DoD is **delta-green**, proven
once in Docker (`scripts/docker-test.sh`) before the PR. The 27 are baseline exclusions on this host, not blockers.

`TRACK: backend` — 0/9 touched files under UI paths

`RULE SECTIONS: 9 applicable — 9 by change-type | 0 by recalled handle — §1 (change-type) ✅ R1.1 the core reads an extra flag, never a language; R1.4 the member-set read is a store.py method; R1.2 no new seam, §2 (change-type) ✅ R2.1 the adapter keys on PEP 544 typing.Protocol, never a repo name, §3 (change-type) ✅ R3.1/R3.2 the flag name lives in contract.py; a new extra key is not a vocabulary/field/qname change (Phase 2 revisits refine's bump decision); R3.4 tests/contract/ still passes, §4 (change-type) ✅ R4.2 structural rows are ordered by qname, deterministic, §5 (change-type) ✅ R5.2/R5.6 a name-set match is a guess, so HEURISTIC + structural, never RESOLVED; R5.8 paging after the declared rows, §6 (change-type) ✅ R6.1 adapter change ships a fixture + a store/consumer test (R6.9), §7 (change-type) ✅ R7.2 BACKLOG, TOKEN_LEDGER, TOOLS.md, adapter README; R7.5 comments ≤ 3 lines, §8 (change-type) N/A because the change adds no dependency, §9 (change-type) ✅ R9.1 the store decodes the untrusted extra JSON defensively, as flagged_members does; R9.4 no tool name, description or schema changes`

The three recalled handles map to no rulebook section (none carries a `handle:` tag), so they add zero sections.

`SCOPE: M`

`TIER: full`

## Phase 2 — design

### Approach

Match at **query time**, in the core, behind one flag the adapter sets (H1: the adapter marks, the core matches).

1. The Python adapter writes `extra.structural: true` on an `Interface` whose bases name `typing.Protocol`
   (a direct `Protocol` marker, `adapters/python/src/parse.py:636-646`); an `ABC` stays unmarked (PEP 544 vs
   nominal ABCs). TypeScript does not set it (W3-a).
2. `contract.py` names the key, `STRUCTURAL_FLAG = "structural"`, beside `CONSTRUCTOR_FLAG` (R3.2). No bump: an
   `extra` key is no node/edge vocabulary, field or qname change (R3.1), as `extra.constructor` (362), `body_hash`
   (384) and `stub` (039) were not. A full rebuild adds the flag to an existing index, as 367's rebuild note says.
3. `store.py` gains `structural_implementers(qname)`: the subject's required names are the non-dunder
   Method/Property/ClassConst names (`CALLABLE_KINDS` + `VALUE_KINDS`) under it and its indexed ancestors (H5, W4-b);
   candidates come from `idx_nodes_name` (containers holding a required name) plus their indexed subclasses; a
   candidate of kind `Class` whose own + indexed-inherited names cover the set matches. Excluded: the subject
   itself, and any class with a declared `EXTENDS`/`IMPLEMENTS` row onto it (H3). Empty set → no rows (W4-a).
   Ordered by qname (R4.2). The `extra` JSON is decoded defensively (R9.1).
4. `find_implementations`, when the subject node carries the flag, appends one row per match after the declared
   rows: `{qname, file, line, kind: "IMPLEMENTS", confidence_tier: "HEURISTIC", structural: true}`.
   `total_count` and paging span both (R5.8); no cap (W4-c). A subject without the flag answers exactly as today.

**Cost (W1-a)** — design-time spike over adapter output (no index built: the runner may not run the build).
The match itself, all Protocols × all Classes, is cheap; the query-time form compares one Protocol per call.

Ran at dca136a46ba958539b910b42dcae64e926f71fe6 (pre-change)

```
$ .venv/Scripts/python.exe -I <scratch>/spike.py <worktree> <scratch>/gen
this repo: files=671 classes=273 protocols=8 set-compares=2184 structural-matches=48 declared-also-matching=2 match_s=0.0006 (parse_s=44.4, not part of the match)
generated (200 protocols x 5000 classes): files=1 classes=5000 protocols=200 set-compares=1000000 structural-matches=968 declared-also-matching=0 match_s=0.2503 (parse_s=5.5, not part of the match)
```

Counts, not only the clock (482-C1): per call the work is ≤ one compare per candidate class — 273 here, 5,000 on
the generated fixture (~1.25 ms of set compares). The generated fixture is Python only: no TS interface is marked
(W3-a), so the TS estimate is the follow-up's, with the same script's `--all-interfaces`. The anchor run is the
maintainer's after merge (W1-b), with `scripts/structural_match_cost.py`; 503 stays open until it lands (W1-c).

### Rejected alternatives

- **Match at resolve time and store HEURISTIC `IMPLEMENTS` edges** — the ticket's candidate wording. Rejected:
  it pays all Protocols × all Classes on every build (1,000,000 compares on the generated fixture) and every
  incremental run must re-match when any class changes; stored rows would also flow into `impact` and
  `class_diagram`, which is Scope 3's question (split out, W2-a). An edge has no field for the `structural` mark
  without a contract bump (`EDGE_FIELDS`, `code_atlas/contract.py:236`).
- **Bump `contract_version` to 22** (refine H6). Rejected at this gate: R3.1 scopes the bump to vocabulary,
  fields and qname, and a bump cuts a release (version, CHANGELOG, four adapters' `contract_version`) inside a
  fleet ticket. Recorded in DISCLOSURE for the maintainer to overturn at PR review.
- **Compare signatures, not names** (H2) — the ticket says member-name sets; the adapters record no comparable
  signature for every language.

### Assumptions

| # | Assumption | Tag |
|---|---|---|
| A1 | `Protocol`-marked classes reach the adapter's classifier as `Interface` with markers (`parse.py:636-646`) | verified (read) |
| A2 | member nodes sit at `<container>::<name>` and `idx_nodes_name` exists (`store.py:251`) | verified (read) |
| A3 | an `extra` key unknown to an older server is ignored | verified (`flagged_members` reads only its key, `store.py:2966`) |

No `novel-untested` third-party or runtime assumption.

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | Protocol `Interface` carries `extra.structural: true`; ABC does not | adapters/python/src/parse.py | the class node's `extra` only; conformance counts unchanged (`tests/contract/adapter_registry.py:1118`) | R2, W3a | 1/1 |
| 2 | `STRUCTURAL_FLAG` constant, no bump | code_atlas/contract.py | none identified (new name, no reader yet) | R2, AC3, C1 | 1/1 |
| 3 | `structural_implementers` store read | code_atlas/store.py | new method only; no schema change | G1, C2, W4a, W4b | 1/1 |
| 4 | append structural rows, page across both | code_atlas/tools/find_implementations.py | the tool's rows and `total_count`; `tests/test_nav_tools.py:196`, `tests/test_total_count_semantics.py` | G1, R2, AC1, AC2, W4c | 1/1 |
| 5 | proving tests (seeded store + adapter→build→tool) | tests/test_structural_implementers.py | new file | AC1, AC2, W3a, W4a, W4b, W4c, W1b | 1/1 |
| 6 | anchor measurement script (read-only on an index) | scripts/structural_match_cost.py | new file | W1b | 1/1 |
| 7 | Protocol row: structural mark | adapters/python/README.md | doc | R2, C4 | 1/1 |
| 8 | `find_implementations` row: structural rows | docs/TOOLS.md | doc | G1, C4 | 1/1 |
| 9 | Scope 3 follow-up ticket | docs/tasks/506_structural-receiver-calls.md | new file | W2a, R3 | 1/1 |
| 10 | TS-interface follow-up ticket | docs/tasks/507_ts-structural-interfaces.md | new file | W3b | 1/1 |
| 11 | rows 506, 507; 503 stays open | docs/BACKLOG.md | doc | W2a, W3b, W1c, C4 | 1/1 |
| 12 | spend row | docs/TOKEN_LEDGER.md | doc | C4 | 1/1 |
| 13 | working doc | docs/tasks/503_structural-protocol-implementers.md | doc | C4 | 1/1 |

Proof collateral traced (pre-change, `dca136a4`): the tool's other callers of `edge_hit` are untouched; the only
assertions on `find_implementations` rows are `tests/test_nav_tools.py:196` (nominal, unchanged) and
`tests/test_python_cross_file_import_links.py` (`Circle` declares `Drawable`, so H3 keeps it single). No tool
description or schema moves, so `tests/fixtures/tool_manifest.json` is untouched. `docs/LESSONS.md` matches DEFER:
any lesson is written as a deferred block under Phase 5.

`HANDLES: 3 recalled | 3 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

| Handle | Answer |
|---|---|
| a-named-value-in-the-ticket-is-the-bar | traced — `grep -n -o -E "\`structural\` mark\|HEURISTIC tier" docs/tasks/503_…md` → `37:HEURISTIC tier`, `37:\`structural\` mark`: both ship as named (change 4) |
| count-the-cost-not-the-clock | traced — the spike above prints set-compares and matches beside seconds |
| inheritance-walk-needs-the-languages-precedence | traced — code graph `find_callers code_atlas.resolver.ancestry` → `doc_refs.Resolver::_ancestry` (`code_atlas/doc_refs.py:823`), `resolver._resolve_deferred` (`:592`), `resolver._resolve_inherited` (`:791`): membership is a set union over the ancestry, so order does not change the answer; the store read walks `INHERIT_KINDS` (`store.py:3375`) |

### Rule compliance

As Phase 1's RULE SECTIONS; design adds: R1.1 the core reads `STRUCTURAL_FLAG`, never a language; R1.4 SQL only in
`store.py`; R3.3 cross-file matching is the core's; R5.6 a structural row never reads as declared (`structural`).

### Verification plan

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | integration (adapter mark → build → tool) | integration: index a Protocol + full + partial class with the Python adapter, call the tool | n/a (the answer is fixed: Full listed, Partial not) | ✅ |
| AC2 | logic | unit: seeded nominal subclass, rows identical to today, no second structural row | n/a | ✅ |
| AC3 | integration | `tests/contract/` green (Docker) | n/a | ✅ |
| W3a | integration | adapter CLI over `tests/fixtures/python/protocol_abc.py`: `Drawable` marked, `Shape` not | n/a | ✅ |
| W4a/W4b/W4c | logic | unit: dunder-only Protocol → none; inherited member counts; derived Protocol's base members count; no cap | n/a | ✅ |
| W1b | logic | unit: the script on a seeded index prints compares and matches | n/a | ✅ |

Coverage-gap exclusions:

- **Precision on real input** — whether the name-set match is useful on a real repo (48 matches over 8 Protocols
  here) · risk: medium · deferred: no anchor index in this run · follow-up: the maintainer's anchor run (W1-b) ·
  expiry: when the anchor numbers from `scripts/structural_match_cost.py` are recorded in this doc (W1-c) ·
  seen: [503].

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

`uv run pytest -q tests/test_structural_implementers.py` — fails at base (no `structural` rows, no flag, no
script), passes after. The integration case needs a host that runs `full_build` (Docker, per BASELINE).

**Regression guards:** `tests/test_structural_implementers.py::test_nominal_subclass_lists_as_today`, `tests/test_nav_tools.py::test_find_implementations_are_direct_only`

### Rollback and porting

Revert the PR; no schema or contract move, so no index rebuild is needed either way (an older server ignores the
key). One repo (`app`); nothing to port.

`SCOPE: M` — unchanged; Scope 3 and TS are split out, so it did not grow.

Gate 2: HANDLES u = 0, h = t + x; no ❌ in the plan; EXCLUSIONS e = n; proving test named and runnable.

## Phase 3 — Execute

- Branch: `feat/503-structural-protocol-implementers`, cut from `main@dca136a4`.
- Commits (logical units; no AI co-author trailer): `18b156c9` feat (adapter mark, contract name, store
  read, tool rows, proving tests, cost script) · `ab3c297d` docs (README, TOOLS, 506, 507, BACKLOG, budgets) ·
  `a60dbc94` working doc + ledger · `ec5a2bc2`, `b80bb68d` fix (Docker's R3.2 guard, Phase 4).
- Implementer: `implementer — not dispatched (high-stakes: code_atlas/contract.py, code_atlas/store.py match
  high_stakes_paths); main loop implemented` — tokens `unmeasured (main-loop spend, not a dispatch)`.
- Proving test added: `tests/test_structural_implementers.py` (9 tests: 6 seeded-store, 1 cost script,
  1 adapter CLI, 1 adapter → `full_build` → tool).
- **Verification sweep — BOTH axes.** *File axis:* zero stray references ✅ (ruff, both mypy runs clean,
  below) · diff ⊆ approved list ❌ → 2 files outside it, recorded as deviation D1 · each hunk maps to a
  row ✅. *Behaviour axis:* Approach 1 (adapter marks `Protocol`, not `ABC`) implemented-as-approved ·
  Approach 2 (`STRUCTURAL_FLAG`, no bump) implemented-as-approved · Approach 3 (store read) implemented-as-approved,
  plus a `require_flag=False` keyword the cost script's `--all-interfaces` what-if needs (D2) · Approach 4
  (tool rows after the declared ones, one total) implemented-as-approved.
- **Design-conformance deviations:**

  | Approved Gate-2 bullet | What was implemented instead | `path:line` | Surfaced to review |
  |------------------------|------------------------------|-------------|--------------------|
  | Change list (13 files) | D1: `tests/test_doc_size_budget.py` (BACKLOG 2,440 → 2,500) and `tests/test_agent_chain_budget.py` (tier 1 21,900 → 21,950) raised, each with a dated, measured reason in the established pattern; rows 506/507 pushed BACKLOG to 2,483 and tier 1 to 21,915, and R7.6 found nothing they supersede | `tests/test_doc_size_budget.py:295`, `tests/test_agent_chain_budget.py:83` | yes |
  | Approach 3: the store read | D2: `structural_implementers(..., require_flag=True)` plus `is_structural(qname)`, so `scripts/structural_match_cost.py --all-interfaces` (named in Phase 2's cost note) can match unmarked interfaces | `code_atlas/store.py:2992` | yes |
  | R9.4 / "no tool description moves" | kept: the `find_implementations` docstring is pinned in `tests/fixtures/tool_manifest.json`, so it still reads "Direct subtypes only"; structural rows explain themselves (`structural: true`, `HEURISTIC`) and TOOLS.md documents them. Open for review: whether the description should move (manifest + surface changelog) | `code_atlas/tools/find_implementations.py:46` | yes |

- **Empirical output.**

  Fails without the change — the base tree plus only the new test file:

  Ran at dca136a46ba958539b910b42dcae64e926f71fe6 (pre-change)

  ```
  $ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_structural_implementers.py
  E   ModuleNotFoundError: No module named 'scripts.structural_match_cost'
  ERROR tests/test_structural_implementers.py
  1 error in 5.21s
  ```

  After, native Windows (the `full_build` arm hits the same host exclusion as BASELINE's 6 cross-file tests):

  Ran at b80bb68d980905bfa2a781a4808af083b073c8bc

  ```
  $ .venv/Scripts/python.exe -m pytest -q tests/test_structural_implementers.py
  FAILED tests/test_structural_implementers.py::test_find_implementations_over_a_built_index
  1 failed, 8 passed in 2.71s
  $ .venv/Scripts/python.exe -m ruff check code_atlas adapters/python scripts/structural_match_cost.py tests/test_structural_implementers.py
  All checks passed!
  $ .venv/Scripts/python.exe -m mypy
  Success: no issues found in 144 source files
  $ .venv/Scripts/python.exe -m mypy --config-file adapters/python/pyproject.toml adapters/python
  Success: no issues found in 9 source files
  $ .venv/Scripts/python.exe -m pytest -q tests/test_backlog_bookkeeping.py tests/test_doc_size_budget.py tests/test_agent_chain_budget.py tests/test_contract_sole_source.py
  401 passed in 11.90s
  ```

  The delta-green proof on the whole suite runs once in Docker before the PR (Phase 4).
- **Golden/snapshot change:** none. The conformance shapes for `protocol_abc.py` list edges only; the node's new
  `extra` key moves no golden.
- **Design-invalidation / re-gate:** none.

## Phase 4 — Review

- Seats: `REVIEWER: ON` (`mango:reviewer`, Sonnet — not high-stakes-max: `cost_tier: standard`) · `CHALLENGER: ON`
  (ticket-blind; raw ticket text above the separator plus the branch, never this doc).
- **Reviewer:** LGTM — 0 Critical, 0 Important. Notes: N1 the MCP description still reads "Direct subtypes
  only" (kept, pinned in the manifest; move it with the manifest when 506/507 next touch it) · N2 the next
  release's CHANGELOG entry needs a line that a `Protocol` index re-parses before structural rows appear · N3
  false negatives by design (instance attributes set in `__init__`, unindexed bases). D1, D2 accepted.
- **Challenger:** round 1 left row 6 (the R3.5 bump) a can't tell → PARK. After the maintainer's R3.5 answer
  (decision log), round 2: a fresh ticket-blind dispatch at `b80bb68d` with the raw ticket, the diff and the
  W1–W4 + R3.5 decision record only.

`CHALLENGER VERDICT: 9 requirement(s) rebuilt | 5 met | 4 not met | 0 can't tell | 4 not-met covered by a recorded exclusion`

  Counted from its round-2 table: rows 2–5, 9 met; row 1 (design met, anchor cost not met — W1), 6 (no bump —
  R3.5 decision), 7 (Scope 3 — W2, 506), 8 (TS — W3, 507) not met, each covered by a recorded human decision.
  Row 1's split verdict is counted not-met here; its own summary line read `6 met | 3 not met`.
- **Scope, file axis:** diff ⊆ approved list plus D1 (two budget tests) and this run's bookkeeping
  (`docs/TOKEN_LEDGER.md`, this doc). **Behaviour axis:** Approach 1–4 as approved; D2 recorded.
- **Fix after the first Docker run (in scope, verify-only):** `tests/test_contract_sole_source.py` (R3.2) failed
  twice — the store method and the tool's hit re-listed contract field names in one literal. `ec5a2bc2`
  returns the node row; `b80bb68d` builds the hit key by key, as `nav_result.edge_hit` does. Same files, same
  behaviour; re-proved by the guard and the proving test, then the whole suite again.
- **Regression check:** `tests/test_nav_tools.py::test_find_implementations_are_direct_only` and the declared-row
  paths run in the Docker suite below; native host failures are BASELINE's `full_build` exclusion only.
- **Proving test / delta-green** — Docker (`docker/Dockerfile`, image `code-atlas-test-503`, built from a clone
  of this branch at the SHA below; the image runs `ruff check . && mypy code_atlas && pytest -q`):

  Ran at b80bb68d980905bfa2a781a4808af083b073c8bc

  ```
  All checks passed!
  Success: no issues found in 116 source files
  6923 passed, 9 skipped in 903.28s (0:15:03)
  ```

  The earlier image (`a60dbc94`) ran `2 failed, 6921 passed, 9 skipped` — both the R3.2 guard, fixed above.
  `tests/contract/` is inside that run (AC3).
- **Measured proof:** `proof.py run` printed
  `PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not green@head | 0 flaky | 1 could-not-run`
  (`no proving-test command in Phase 2` — this doc predates `PROTOCOL: v0.2`); the fails-without run in Phase 3
  and the Docker run above carry the proof instead.
- **Ph3/4 proven by:** G1, AC1, W3a — `test_full_class_lists_structural_partial_does_not`,
  `test_adapter_marks_protocol_not_abc`, `test_find_implementations_over_a_built_index` (Docker) · AC2 —
  `test_nominal_subclass_lists_as_today` · AC3 — no bump (R3.5 decision, 2026-12-21) + `tests/contract/` green ·
  R2 — the hit's `HEURISTIC` / `structural` keys · W1a — Phase 2 spike · W1b — `test_cost_script_prints_counts` ·
  W1c — BACKLOG `in-progress` · W2a, W3b — 506, 507 · W4a/b/c — the dunder, inherited and paging tests ·
  C1–C3 — Docker ruff/mypy + R1.1/R1.4 guards in the suite · C4 — both ledgers. `19/19` in scope (R3 out, W2).
- **Verdict: clean** after the R3.5 answer (round 1 was `m + g != n`, row 6 can't tell).
  Reviewed at b80bb68d980905bfa2a781a4808af083b073c8bc

## Phase 5 — finalise

**Durable lesson:** one claim. R3.5 says a new key is a shape change, yet `CONSTRUCTOR_FLAG` (362), `BODY_HASH`
(384) and `structural` (503) each added an optional `Node.extra` key with no bump — the rule's wording missed
that case, and round 1's challenger could not tell. `docs/LESSONS.md` matches DEFER, so the record is below.

```deferred docs/LESSONS.md
### 503-C1 — an optional, never-required Node.extra key is not a contract shape change under R3.5

- type: 2 (code) · handle: `an-optional-extra-key-moves-no-version`
- status: proposed · seen: 503
- evidence: R3.5 (docs/ENGINEERING_RULES.md:99) reads "a new key is a shape change"; 362, 384 and 503 each
  added an advertised-optional `Node.extra` key unbumped, and 503's challenger left the bump a can't tell
  until the maintainer ruled (503 decision log, 2026-12-21).
- destination: first sighting; on recurrence, R3.5's wording names the optional-extra-key case.
```

`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

The claim's type is a proposal; the maintainer confirms it on the PR. **Follow-ups:** the anchor run (W1, 503
stays `in-progress`), 506 and 507. **Outward actions** (handover authorisation): push
`feat/503-structural-protocol-implementers`; open its PR — done after `scripts/gate.sh --docker` printed `GATE GREEN — all 27 checks passed (container gate)`. Deferred: merge, post-merge RECONCILE, tracker writes.

`LEDGER TOTAL: 218,491 · top cost driver: review/challenger`. Main-loop spend unmeasured.

```
DISCLOSURE
  1a. REVIEWER: ON — ran: LGTM, 3 non-blocking notes (Phase 4).
  1b. CHALLENGER: ON — round 1 + one resume (1 can't tell → PARK); round 2 after the R3.5 answer: 0 can't tell.
  2. UNCHECKED AGENT CLAIMS: 4 — PR-EXISTS, TREE-COMPARISON, LOCAL-HEAD-PUSHED (t0 values), PROVING-TEST.
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  4. Open: the anchor run (W1-b, W1-c; one coverage-gap exclusion). R3.5 decided (a) by the maintainer.
  5. PROOF could-not-run: this doc has no `PROTOCOL: v0.2` proving-test command; Docker carries the proof.
  6. Two fixes landed after the reviewer read `ab3c297d` (`ec5a2bc2`, `b80bb68d`, R3.2 guard); verify-only,
     not re-dispatched; round-2 challenger read `b80bb68d`.
  7. 506 and 507 were numbered without seeing sibling fleet branches: they may collide.
  8. Native Windows BASELINE red (27 failed / 632 passed, targeted); Docker green at `b80bb68d`.
  9. Gate: 3 container runs at `a4a0401b` failed wall-clock tests only (4/2/2); the re-run on a quiet host at
     `51711653` (docs-only after `a4a0401b`) was GATE GREEN, 27/27. A run from the worktree itself went red on
     git-sweep tests (a worktree's `.git` is a pointer file, absent in the image): env, not the change. The
     wall-clock tests' host sensitivity is noted for a separate ticket, not filed by this run.
  10. This list is the one artifact nothing can check.
```
