---
id: 493
slug: callers-outside-the-diff
title: "0.15 child 2: callers outside the diff — RESOLVED becomes a finding, anything else not_seen"
phase: 2
milestone: "Factory sensor 2027"
status: done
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
- **Current phase:** finalise
- **Next action:** maintainer — review and merge the PR; after the merge, the post-merge RECONCILE (Phase 5 DISCLOSURE 3b)
- **Blocked on:** —
- Gate 0: cleared — j = 0 · Gate 1: cleared · Gate 2: cleared · Gate 3: cleared · Gate 4: clean (challenger only) (`check_lines.py` exit 0 at each; `mango_sched.py changelist` reads the table as readable, 7 paths)
- Contract bound at Gate 2: `TEST_CMD` = the proving test below, `CHANGED_PATHS` = the 7 change-list paths; parses at gate2, 0 UNBOUND.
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
| 2026-12-17 | Gates 1 and 2 closed on artifacts; stop at g2 (`--until g2`) | agent, under autorun |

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
| 1 | `removed` | `test_a_caller_outside_the_diff_is_a_finding` (`t_out`, `t_in`, `t_gone`) | ✅ |
| 2 | `moved` | same test (`mover_fn`, one key per judged line) | ✅ |
| 3 | `signature_changed` | same test (`sig_fn`) | ✅ |
| 4 | `body_changed` | same test (`body_fn`) | ✅ |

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
1 passed in 32.52s
Ran at c1ec9a9047a631a8230e5975a67a6c41a045723c (pre-change)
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
383 passed in 105.83s (0:01:45)
Ran at c1ec9a9047a631a8230e5975a67a6c41a045723c (pre-change)
```

Host: native Windows 11, run with the worktree detached at the base `c1ec9a90`. The full suite runs once in
Docker before the PR.

`TRACK: backend — 0/7 touched files under UI paths`

`RULE SECTIONS: 7 applicable — 7 by change-type | 0 by recalled handle — R1.1 (change-type: core module edit) ✅ the judge reads statuses, qnames and paths only, no language name; test_core_is_language_agnostic.py runs, R1.4 (change-type: a new store read) ✅ the live-index check is GraphStore.nodes_by_qualified_names, no SQL outside store.py; test_sql_confinement.py runs, R3.5 (change-type: new output keys) N/A because the review JSON's version constant is child 4's (ticket Constraint) and no persisted document's shape moves — the /2 snapshot is read, not written, R4.2 (change-type: new output) ✅ findings keep the sorted callers_base order and the test asserts two equal runs, R5.6 (change-type: an empty answer) ✅ every judged symbol carries callers_outside_diff or a not_seen reason, never an empty list, R7.5 (change-type: new code) ✅ comments in symbol_changes.py and query.py stay ≤ 3 lines, R7.6 (change-type: a doc grows) ✅ impact-and-claims.md gains the two keys beside callers_base; tier 1 untouched`

`SCOPE: M` · `TIER: full`

- Self-audit: recall injected and blocked nothing; 4/4 sections decomposed; every AC falsifiable; `BASELINE` captured;
  `j = 0`; inventory N = 4; no uncodified standard applied; backend track, so no surface inventory.
- **Gate 1 status:** cleared — closed on artifacts under autorun (attended; the maintainer may interject)

## Phase 2 — design

### Approach

1. `symbol_changes.py` gains `outside_diff(store, verdicts, diff)`, run on the verdicts `attach_callers` returned.
   For each `removed` / `moved` / `signature_changed` / `body_changed` verdict:
   - `callers_base` is `None` (a `/1` base) → `not_seen: "snapshot_has_no_callers"`;
   - `callers_base` is `[]` → `not_seen: "no_resolved_caller_at_base"` (no caller, or HEURISTIC only — `/2` holds RESOLVED only);
   - otherwise each site `[qname, file, line]` is kept when its `qname` has a node in the live index and its `file`
     is not in `diff`; kept sites → `callers_outside_diff: [...]` (in `callers_base`'s sorted order), none →
     `not_seen: "every_caller_gone_or_in_diff"`.
   The three reasons are a module constant `NOT_SEEN_REASONS` (a frozenset; tests check membership, 421-C1). The
   live-index check is one `store.nodes_by_qualified_names(<distinct caller qnames>, limit=1)` call, which the store
   already batches. Any other status passes through untouched.
2. `query._changed_since`: in the whole-diff branch only, the verdicts go through `outside_diff` with
   `diff = set(changed) | set(drifted)` — the same set that became `paths`. Subject modes (`--qname` / `--path`) are
   unchanged (H6). Exit codes unchanged (H8).
3. `docs/design/impact-and-claims.md` documents the two keys beside `callers_base`; the module docstrings name 493.

**Rejected alternatives.** (a) A `--callers-outside` flag — a second switch for the one mode the diff exists in, and
it would pull the brief and both skills into the change (`test_agent_surface_names_shell_route.py:47-55`), where H9
leaves teaching to child 5. (b) One output line per finding — a symbol with three outside callers would print four
lines and the reader would regroup them; the ticket asks for "one row per symbol" on the `not_seen` side, and the
symbol's line already carries its status. (c) Re-reading the callers from the live index at head — head's callers
are not base's, and a removed symbol has none left (design `review-change.md`, row 2).

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| A call through `from src.lib import target` is carried RESOLVED in `/2`; `x.lone()` on an untyped receiver is not | verified | spike in Phase 1 (`Ran at c1ec9a90`, pre-change) |
| A file outside `changed_between` has the same bytes at head, so the base line is the head line | verified | `gitutil.py:331-341` (`git diff --name-only --no-renames` lists every differing path) |
| `nodes_by_qualified_names` takes any number of qnames in one call | verified | `store.py:2302-2308` → `_nodes_batched` |
| A deleted caller file is in `changed_between` | verified | `--no-renames` lists deletions; the AC3 integration case fails if not |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | `outside_diff`, `NOT_SEEN_REASONS`, docstring | `code_atlas/symbol_changes.py` | `query.py:390` (only caller of the verdict pipeline); `wiki_kit/graph.py:95-105` uses subject modes, unaffected | G1 R1 R2 C1 C2 | 1/1 |
| 2 | whole-diff branch calls `outside_diff`; docstring | `code_atlas/query.py` | `tests/test_symbol_changed_since.py:390-425` (whole-diff lines gain keys; asserts statuses and run equality only) | R3 C3 | 1/1 |
| 3 | proving tests (AC1–AC3, inventory N = 4) | `tests/test_callers_outside_diff.py` | none identified | AC1 AC2 AC3 | 1/1 |
| 4 | the two keys and their reasons | `docs/design/impact-and-claims.md` | tier 2, no budget | C4 | 1/1 |
| 5 | working doc | `docs/tasks/493_callers-outside-the-diff.md` | `test_backlog_bookkeeping.py`, `test_doc_size_budget.py` | C4 | 1/1 |
| 6 | BACKLOG row status | `docs/BACKLOG.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |
| 7 | spend row | `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | C4 | 1/1 |

`docs/LESSONS.md` matches DEFER: a lesson, if any, is written as a deferred block under Phase 5, never edited here.

Test blast radius (pre-change, by symbol and by flag):

```
$ grep -rn -e "changed-since" -e "_changed_since" -e "callers_base" --include=*.py code_atlas wiki_kit scripts tests contrib
code_atlas/query.py:626:        adoption.record(config, adoption.SHELL, "changed-since")
code_atlas/query.py:627:        return _changed_since(config, base, args.qname, args.path)
code_atlas/symbol_changes.py:174:                found["callers_base"] = None
code_atlas/symbol_changes.py:177:                found["callers_base"] = list(callers.get(str(found["qname"]), []))
wiki_kit/graph.py:101:        f"--changed-since={snapshot}",
tests/test_review_change_measure.py:13:from tests.test_symbol_changed_since import Repo
tests/test_symbol_changed_since.py:421:    assert [_short(site[0]) for site in moved["callers_base"]] == ["uses_mover"]  # base qname
tests/test_symbol_changed_since.py:456:    assert removed["lonely"]["callers_base"] == []
tests/test_symbol_changed_since.py:475:    assert verdict["callers_base"] is None
tests/test_wiki_stale.py:278:        if not any(part.startswith("--changed-since=") for part in argv):
$ sed -n 97,104p wiki_kit/graph.py
    if not qnames and not paths:
        return []
    argv = [
        *QUERY_ARGV,
        f"--changed-since={snapshot}",
        *(f"--qname={qname}" for qname in qnames),
        *(f"--path={path}" for path in paths),
Ran at c1ec9a9047a631a8230e5975a67a6c41a045723c (pre-change)
```

`wiki_kit` never runs the whole-diff form (it returns early with no subject), so its lines do not change. The
existing whole-diff tests read `status` and `callers_base` and compare two runs; added keys break none of them. No
generated surface changes: no flag is added.

### Recalled handles

| # | Handle | Answer |
|---|---|---|
| 1 | `a-closed-vocabulary-is-checked-by-membership` (421-C1) | traced — the one existing reason string lives at `symbol_changes.py:175` and is asserted by equality in one test; the three reasons become `NOT_SEEN_REASONS` and the proving test asserts membership plus distinctness |
| 2 | `an-unprobed-row-is-an-unknown-not-a-pass` (489-C1) | traced — today a judged symbol's line has no judgement key at all (grep below finds no `not_seen`), the exact unprobed-reads-as-pass shape; the proving test asserts every judged line carries exactly one of the two keys |
| 3 | `a-coarse-key-written-per-row-repeats-on-merge` (492-C1) | traced — `callers_base` is copied per verdict from one qname-keyed list (`symbol_changes.py:177`); `outside_diff` filters that per-line copy and never merges lines, so a twin's line repeats nothing within itself |
| 4 | `an-absent-reason-is-ok` (396-C1) | traced — the grep below finds no reader in `query.py` / `symbol_changes.py` that keys on `reason == "ok"`; the new key is `not_seen`, always present when no finding is, so absence never stands for a judgement |

```
$ grep -rn "snapshot_has_no_callers" code_atlas tests docs/design
code_atlas/symbol_changes.py:175:                found["callers_base_reason"] = "snapshot_has_no_callers"
tests/test_symbol_changed_since.py:476:    assert verdict["callers_base_reason"] == "snapshot_has_no_callers"
docs/design/impact-and-claims.md:155:`callers_base`; from a `/1` snapshot it is `null` with `callers_base_reason: snapshot_has_no_callers`.
$ grep -rn "not_seen" code_atlas
$ grep -rn 'reason == "ok"\|get("reason")' code_atlas/symbol_changes.py code_atlas/query.py
code_atlas/query.py:186:        now = {"reason": str(payload["reason"])} if payload.get("reason") else {}
code_atlas/query.py:322:        and any(row.get("reason") == doc_refs.PLANNED_BUT_EXISTS for row in rows)
Ran at c1ec9a9047a631a8230e5975a67a6c41a045723c (pre-change)
```

`HANDLES: 4 recalled | 4 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

### Rule compliance

R1.1 no language name in either module; R1.4 the live-index read is `GraphStore.nodes_by_qualified_names`, no SQL
added; R3.5 no version constant (child 4's), `contract_version` 21 untouched; R4.2 findings keep `callers_base`'s
sorted order, two runs asserted equal; R5.6 every judged symbol carries findings or a closed-set reason, never an
empty list; R7.5 comments ≤ 3 lines; R7.6 the design doc grows by the two keys it documents, tier 1 untouched.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 untouched caller → one finding; edited caller → `not_seen`; two runs equal | integration (git + adapter + build + query) | integration: `test_a_caller_outside_the_diff_is_a_finding` | n/a | ✅ |
| AC2 HEURISTIC-only and `/1` → distinct reasons, no finding | integration (adapter tiers, snapshot formats) | integration: `test_heuristic_only_and_a_v1_base_are_not_seen_with_distinct_reasons` | n/a | ✅ |
| AC3 a deleted caller is no finding | integration (git deletion) + logic (resolve check alone) | integration: `test_a_caller_outside_the_diff_is_a_finding` (deleted-file case); unit: `test_a_caller_gone_from_the_index_is_no_finding` | n/a | ✅ |
| Inventory N = 4 (each judged status) | integration | `test_a_caller_outside_the_diff_is_a_finding` asserts one row per status | n/a | ✅ |

Every expected value is written before the run (a named caller, a named reason), so no AC is input-shape-dependent.

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_callers_outside_diff.py
```
Each test fails at base: `symbol_changes.outside_diff` and `NOT_SEEN_REASONS` do not exist, and no whole-diff line
carries `callers_outside_diff` or `not_seen`.

**Regression guards:** none

### Rollback

Revert the squash commit; no schema, no contract, no stored data change. One repo (`app`).

`SCOPE: M` (confirmed; 3 code/test files and 4 docs, as analysis estimated) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun (attended; the maintainer may interject)

## Phase 3 — execute

`implementer` dispatched once (85,025 subagent tokens): commit `095f4335` (code, tests, design doc).

**Fails-without:** the two modules stashed back to the base code, the new test file kept.
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_callers_outside_diff.py
E   ImportError: cannot import name 'NOT_SEEN_REASONS' from 'code_atlas.symbol_changes'
ERROR tests/test_callers_outside_diff.py
1 error in 13.57s
Ran at c1ec9a9047a631a8230e5975a67a6c41a045723c (pre-change)
```
The branch's docs-only commits carry the base's code, so the base code ran. It fails at collection, as design
predicted: `NOT_SEEN_REASONS` and `outside_diff` do not exist at base.

**Verification sweep on the reviewed tree** (a detached scratch worktree at `f3ff9a29`, `PYTHONPATH` set to it):
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_callers_outside_diff.py
3 passed in 21.10s
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider -rs tests/test_callers_outside_diff.py tests/test_symbol_changed_since.py \
    tests/test_core_is_language_agnostic.py tests/test_sql_confinement.py tests/test_agent_surface_names_shell_route.py \
    tests/test_review_change_measure.py
SKIPPED [1] tests\test_symbol_changed_since.py:148: needs the PHP CLI and `composer install` in <scratch>\adapters\php
SKIPPED [1] tests\test_symbol_changed_since.py:148: needs the Node CLI and `npm install` in <scratch>\adapters\typescript
SKIPPED [1] tests\test_symbol_changed_since.py:182: needs the PHP CLI and `composer install` in <scratch>\adapters\php
SKIPPED [1] tests\test_symbol_changed_since.py:182: needs the Node CLI and `npm install` in <scratch>\adapters\typescript
SKIPPED [1] tests\test_symbol_changed_since.py:223: needs the Node CLI and `npm install` in <scratch>\adapters\typescript
381 passed, 5 skipped in 120.68s (0:02:00)
$ .venv/Scripts/python.exe -m ruff check code_atlas/query.py code_atlas/symbol_changes.py tests/test_callers_outside_diff.py
All checks passed!
$ .venv/Scripts/python.exe -m mypy code_atlas/query.py code_atlas/symbol_changes.py
Success: no issues found in 2 source files
Ran at f3ff9a298e3ef6351bb690b7191f8b8cfe72139f
```
The 5 skips are the scratch tree's missing adapter installs, in pre-existing tests. The implementer's run in this worktree
at `095f4335` (same code; `f3ff9a29` adds only this doc) gave `386 passed` = the 383 baseline plus the 3 new tests. Run
there, mypy over the new test also reports 2 pre-existing errors in the untouched `tests/test_symbol_changed_since.py`
(reached through its `Repo` import); the gate's mypy covers `code_atlas` and `onboarding_llm` only (`scripts/gate.sh:150`).

**Diff ⊆ approved list:** `git diff --name-only c1ec9a90..HEAD` lists 6 files, all rows 1–6 of the change list; row 7
(`docs/TOKEN_LEDGER.md`) comes at finalise. `high_stakes.py`: `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`.

**Design conformance:**
- Approach 1 (`outside_diff`, `NOT_SEEN_REASONS`, one batched `nodes_by_qualified_names`): implemented as approved. The
  live read asks only for callers whose file is outside the diff, and is skipped when there are none.
- Approach 2 (whole-diff branch only, `diff = changed ∪ drifted`): implemented as approved. `attach_callers` moved inside
  the `with GraphStore` block, because the live check needs the open store; output and exit codes are unchanged.
- Approach 3 (design doc, docstrings): implemented as approved.
- Deviations: none.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON`. `high_stakes.py`: `HIGH-STAKES: 0 changed path(s) match high_stakes_paths`
(exit 0), so the waiver holds.

**Challenger.** One ticket-blind dispatch (79,391 subagent tokens), given only the text above the separator and the
`c1ec9a90..f3ff9a29` range without this doc. It ran the new test file and `test_symbol_changed_since.py` in place: 28 passed.
- Its table has 14 rows (Scope 1–3 split into R1–R6, AC1 into three, AC2, AC3, the three constraints). All 14 are met.
- Its notes, each adjudicated, none taken:
  1. `unknown`, `unknown_at_base` and `unchanged` lines carry neither key — out of scope by H7: *Scope* 1 names the four
     judged statuses, and an `unknown` line already answers `unknown` with its own reason (R5.6).
  2. The live check is "the qname has a node", not "in the same file". A kept site's file is outside the diff, so its
     bytes are unchanged at head and the caller is still defined there: the check cannot keep a caller that is gone.
  3. The line is the base line: equal at head for a file outside the diff (H4).
  4. No test for a caller in a renamed file: `--no-renames` lists both sides (`gitutil.py:331-341`), as AC3's deleted file
     proves for the old side.

`CHALLENGER VERDICT: 14 requirement(s) rebuilt | 14 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

**Scope:** 6 files, all on the change list; design conformance: no deviation (Phase 3). **Regression:** the 383-test
baseline set plus the new file, 386 passed at `095f4335`; `wiki_kit` never runs the whole-diff form (design). Not a
`PROTOCOL: v0.2` doc, so `proof.py` does not apply. Layer-match: no ❌ (verification plan all ✅, 0 exclusions).

**`Ph3/4 proven by`: 11/11 rows**

| Rows | Proven by |
|---|---|
| G1, R1, AC1, AC3 | `test_a_caller_outside_the_diff_is_a_finding` + `test_a_caller_gone_from_the_index_is_no_finding` |
| R2, AC2, C2 | `test_heuristic_only_and_a_v1_base_are_not_seen_with_distinct_reasons`; every judged line carries one key |
| R3 | whole-diff branch only (`query.py`); subject-mode tests in `test_symbol_changed_since.py` green |
| C1 | no `contract.py` / `store.py` in the diff; `test_core_is_language_agnostic` + `test_sql_confinement` green |
| C3 | no schema constant, exit codes unchanged |
| C4 | Phase 5 |

Inventory N = 4: 4/4 confirmed item by item (table above).

Verdict: **clean (challenger only — REVIEWER: OFF)**.

Reviewed at f3ff9a298e3ef6351bb690b7191f8b8cfe72139f — files: `code_atlas/query.py`, `code_atlas/symbol_changes.py`,
`tests/test_callers_outside_diff.py`, `docs/design/impact-and-claims.md`, `docs/BACKLOG.md`; working doc:
`docs/tasks/493_callers-outside-the-diff.md` (exempt).

## Phase 5 — finalise

**Stale-review guard:** `git diff --name-only f3ff9a29..HEAD` touches only this doc, `docs/BACKLOG.md` and
`docs/TOKEN_LEDGER.md` — bookkeeping, so the review is not stale. No `pr_checklist_path` is set.

**Durable lesson:** none. The run met its design with no wrong assumption and no skipped check; the challenger's notes
were all answered by citations already in the doc. `docs/LESSONS.md` (DEFER) is untouched and no deferred block is needed.
`CLAIMS: 0 claim(s) from 0 lesson entr(ies) | T1=0 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

```
DISCLOSURE
  1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result below carries no reviewer finding because none was sought.
  1b. CHALLENGER: ON — one ticket-blind round, 14 requirements rebuilt, 14 met; 4 notes adjudicated, none taken (Phase 4).
  1c. HIGH-STAKES WAIVER: the waiver was checked against high_stakes_paths.
      HIGH-STAKES: 0 changed path(s) match high_stakes_paths
  2. UNCHECKED AGENT CLAIMS: 0 — no command derived these values.
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is NOT verified by this run — it has meaning only once the PR is merged, so RECONCILE at close counts it `pending-merge`, never holding. After merging, run: git fetch origin && python3 <mango>/scripts/reconcile.py run .mango/run-contract-493.txt --phase post-merge --repo . --pr <pr.json> — where <pr.json> is gh pr view feat/493-callers-outside-the-diff --json state,headRefOid,mergeCommit
  4. This list is the ONE artifact nothing can check: only the agent knows what it chose not to verify. A near-empty list on a long run is a reason to distrust the run, not to trust it. Every line below this one is appended by the agent.
  5. The fails-without run fails at collection (an ImportError on NOT_SEEN_REASONS), not on each assertion: at base the names the tests import do not exist.
  6. No test drives a caller in a renamed file, or a caller live at head in a second file; both are argued from `--no-renames` (Phase 4, notes 2 and 4).
  7. mypy over the new test reports 2 pre-existing errors in tests/test_symbol_changed_since.py (untouched; outside the gate's mypy scope).
  8. Unmeasured: main-loop spend; the plan stage's split between the runner and its exposure-checker (Cost ledger).
  9. Deferred to the maintainer: the merge, the post-merge RECONCILE, and any tracker write.
```

**Outward actions** (AGENTS.md standing approval plus the handover grant): push `feat/493-callers-outside-the-diff`; open
its PR against `main`. Deferred: merge, post-merge RECONCILE, tracker writes. Revert: close the PR, or `git revert` its
squash commit; no stored data or contract moved.

## Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 63,966 |
| plan stage (refine → Gate 2) | `ticket-runner` (orchestrate) | 216,014 (host-reported for the runner; whether it includes the exposure-checker above is not surfaced) |
| execute | `implementer` | 85,025 |
| review | `challenger` round 1 | 79,391 |

`LEDGER TOTAL: 380,430 · top cost driver: ticket-runner (plan stage)`. The total counts the plan stage as the host
reported it and does not add the exposure-checker on top. Subagent dispatch only; the main loop is unmeasured.
