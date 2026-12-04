---
id: 475
slug: wiki-before-change
title: "Wiki before-change and check-answer"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [474]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K8b** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K8b of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

`before-change` from `impact` plus records; `check-answer`.

## Acceptance criteria

`check-answer` refuses an unresolved ref; `before-change` lists only graph-resolved items on the fixture.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-04
- **Current phase:** finalise (Phase 5) — review clean (challenger only); PR [#220](https://github.com/cuongdinhngo/code-atlas/pull/220) against `feat/473-wiki-lint`
- **Next action:** the maintainer reads DISCLOSURE on the PR, merges #218, #219, then this; then the post-merge RECONCILE
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2 (`TEST_CMD`, `CHANGED_PATHS` = the 11 paths of the change list)
- **KEY:** 475 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 475 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/475-wiki-before-change`, cut from `feat/474-wiki-browse@d1f9310d`, re-based by the orchestrator onto
  `feat/473-wiki-lint@0c9941c8`, in a worktree. Contract `.mango/run-contract-475.txt`, re-written for that base;
  RECONCILE t0 (re-run for the 473 base): `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far (for the Phase 5 ledger): refine exposure-checker (`challenger`) 63,681 subagent tokens as the host
  reports them; main loop unmeasured. Budget: call-ceiling unknown (no ledger history for this tier).

## Phase 0 — refine

`PREMISE: 12 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 24 unresolved surfaced | 0 want-decision asked | 24 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K8, D4, D7, the 474/475 split), `docs/wiki-standard/answers.md`
(section 2, `check-answer`), `README.md` ("Who writes what", `capabilities.toml`), `schemas.md`, `exclusion.md`, `pages.md`,
the CLI stubs `before-change` / `check-answer` (`wiki_kit/cli.py`), `wiki_kit/browse.py` (474's render), `wiki_kit/graph.py`,
`wiki_kit/anchor.py`, `code_atlas/tools/impact.py`, `code_atlas/tools/impact_modules.py`. To be created: `wiki_kit/before.py`,
`wiki_kit/answer.py`, the proving test.

`RECALL: 6 claim(s) surfaced | 0 by symbol | 6 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle: `split-a-step-on-its-dependency-edge` (465-C1) — this ticket is the `impact` side of the K8 split: the graph
is read in two new modules, `browse.py` stays graph-free (H12); `a-named-value-in-the-ticket-is-the-bar` (457-C2) — "refuses
an unresolved ref" and "only graph-resolved items" are the bars, proven literally (H24); `a-new-parameter-meets-the-surface-guards`
(412-C1) — two commands gain arguments and stdin: the every-command sweeps in `test_wiki_kit.py` / `test_wiki_records.py`
and the `anchors` name guard in `test_wiki_anchor.py` are in the guard list (H22); `a-closed-vocabulary-is-checked-by-membership`
(421-C1) — tiers by `records.TIERS`, stale levels by `stale.LEVELS` (H8, H9); `an-absent-reason-is-ok` (396-C1) — `impact`
puts `reason` on a payload only when it refuses a seed, so an absent `reason` reads as answered (H5); `redos-is-overlap-not-nesting`
(430-C1) — `check-answer` runs regexes over untrusted text: no repeat holds a branch that can match the same text twice (H19).

The exposure-checker (1 ticket-blind dispatch) raised 15 items, two of them classed WANT (render's relation to
`before-change`; behaviour without an index). Both are answered by the standard and the kit's precedent, so they are
resolved below as HOW with citations (H11, H13) and named in DISCLOSURE for the maintainer to ratify. Items marked ⟵X.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | what `before-change` takes | how | one or more subjects, each a qname or a repo path, as `impact` takes them (cli.py command row "a change to a symbol"; answers.md section 2 "`impact` on the subject") ⟵X1 |
| H2 | path or qname | how | a subject the graph indexes as a file (`file_outline` found, as `anchor._outlines` reads it) goes as `paths`; any other as `qnames`; the graph decides, not a pattern (R1.8: one resolver) |
| H3 | which graph calls | how | per subject one `impact` (`records: "radius"`, the index's own `impact_depth`) and one `impact_modules`, all in one `--batch` spawn through `graph.ask` (README "graph is read through `code-atlas query --batch`"; impact.py:219 default depth) ⟵X5 |
| H4 | a subject the graph does not resolve | how | `before-change` fails (exit 10) naming it and lists nothing: an item is a graph row or a record (answers.md section 2); fail, not empty, as `show` fails a missing module (474 H3, R5.6) ⟵X15 |
| H5 | reading `impact`'s refusal | how | refused when `seeds_dropped` > 0 or `reason` is present and not `ok`; an absent `reason` is an answer (impact.py:155–165; 396-C1) |
| H6 | callers | how | `impact` result rows at depth ≥ 1: qname, `file:line`, depth, one row per qname at its least depth, ordered (depth, qname) (R4.2); `truncated` prints its own line (R5.6) |
| H7 | modules | how | the `module` of each `impact_modules` row, sorted (answers.md example "3 callers in 2 modules") |
| H8 | tickets in the radius | how | `impact`'s `records` rows whose id is a kept wiki record (`browse.read_records`: checked, not hidden, at or above `pages.min_tier`), strongest tier first then natural id, each with `direct` or its distance (answers.md section 2 "strongest tier first"; exclusion.md guarantee 2; `records.TIERS`) ⟵X6 |
| H9 | stale flags | how | read-only from `capabilities.toml` (472): every capability whose `stale` is not `none` and whose `strong` / `weak` qnames or `paths` meet the subject, a caller or a caller's file; no file → one line "no stale check yet"; a level outside `stale.LEVELS` fails (README `capabilities.toml`; "Read commands never write", exclusion.md guarantee 3) ⟵X7 |
| H10 | `before-change`'s output | how | Markdown: the body of *Before you change it* in answers.md's shape, then the command that produced it; the same lines `render` prints (answers.md section 2 and 3 "the command that produced each list") ⟵X2 |
| H11 | `render` and `before-change` | how | `render` fills section 2 from `before-change` on its subjects plus 474's records on the subject, one ticket list; a subject the graph does not resolve is named on one line, not failed, since Browse subjects include modules and ticket ids (answers.md Browse row "475 adds the graph", section 2 "Generated by `before-change` (475)"; 474 H5) ⟵X3 |
| H12 | where the graph code lives | how | new `wiki_kit/before.py`; `browse.render` takes the result as data and imports nothing new, so `test_browse_reads_no_graph_and_no_git` holds (474 H7; 465-C1) |
| H13 | no index | how | `before-change` fails (exit 10, "no index: build one with code-atlas-build", as `anchor._revision` says it); `render` prints its records and one line saying callers, modules and stale flags were not listed (R5.6; anchor.py:127) ⟵X4 |
| H14 | an index that is not current | how | listed, with one line naming the staleness and revision `impact` returns in-band (impact.py:282 "names the revision in-band") |
| H15 | what `check-answer` reads | how | the answer on stdin, UTF-8, at most 1 MiB, else refused; no path argument, so no path is built from input (answers.md "reads an answer before it is shown"; SEC-IN-01) ⟵X8 |
| H16 | what counts as a ref | how | outside fenced blocks: `path:line` / `path:a-b` by the citation grammar `stale` uses; a backticked span that is a qualified name (holds `::`, `\`, `.` or `->`, is not a path); a ticket by `tracker.key_pattern`, by render's citation (`[id](url), tier X` / `id, tier X`) and by a fragment id `id/n` (answers.md "`path:line`, qname or ticket id"; pages.md; browse `_cite`) ⟵X9 |
| H17 | what resolves | how | a path the graph indexes (`file_outline` found) whose cited lines lie within the file read through `containment`; a qname naming exactly one symbol by `search_symbol` (exact or at a separator, `anchor._lookups`); a ticket that is a kept record (answers.md; schemas.md Record) ⟵X10 |
| H18 | quotes | how | a `"…"` span on a line must be, after undoing render's escaping and whitespace fold, a substring of the title, body or a comment of a ticket that line cites; a quote on a line citing no ticket is refused (answers.md "quotes words not in the cited ticket"; schemas.md "Verbatim means this text") ⟵X11 |
| H19 | untrusted text and regexes | how | every pattern a single negated class or anchored token; no repeat over an alternation that matches the same text twice (430-C1; SEC-PI-03) |
| H20 | excluded keys | how | every ticket ref is checked against the hidden-keys set by exact match; a hit is refused as "names an excluded ticket" with its line number, never the key (exclusion.md guarantees 2 and 4) ⟵X12 |
| H21 | refusal shape | how | every problem listed on stderr (capped at 50), one per line with its line number; a new exit `ANSWER_REFUSED = 11`; a clean answer prints its ref counts and exits 0; a read failure (graph, records) is exit 10 (answers.md "refuses, with a non-zero exit"; cli.py 1–10 taken) ⟵X13 |
| H22 | CLI surface | how | `before-change SUBJECT…` checked as one printable line each, required in `main()` after the config and hidden-keys checks; `check-answer` takes no argument (cli.py `_subject`; 474 deviation 1; 412-C1) |
| H23 | fixtures | how | a synthetic git repo indexed through the real Python adapter, with a records block, as `test_wiki_stale.py` builds it; invented tickets and names (D7, R2.4) ⟵X14 |
| H24 | the AC's proof | how | `check-answer` exit 11 on each kind of unresolved ref, and exit 0 on `render`'s own output (positive control); `before-change` output's every qname is a graph caller and every ticket a record, and an unresolved subject lists nothing (457-C2; R6.5) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=4 G=1 AC=2`
`CLARIFICATION: 24 raised | 24 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/9 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K8b of the domain wiki kit, as the epic's step table states it" | K8b's row in 465: `before-change` + `check-answer` | ✅ |
| R1 | Scope | "`before-change`" | `code-atlas-wiki before-change SUBJECT…` → Markdown (H1, H2, H4, H10, H13, H14) | ✅ |
| R2 | Scope | "from `impact`" | callers and modules from `impact` / `impact_modules` (H3, H5–H7) | ✅ |
| R3 | Scope | "plus records" | the radius's kept records, strongest tier first; stale flags; `render` section 2 (H8, H9, H11) | ✅ |
| R4 | Scope | "`check-answer`" | `code-atlas-wiki check-answer` < answer → exit 0 / 11 (H15–H21) | ✅ |
| AC1 | AC | "`check-answer` refuses an unresolved ref" | exit 11 on an unresolved path, `path:line`, qname or ticket; exit 0 on a resolving one | ✅ |
| AC2 | AC | "`before-change` lists only graph-resolved items on the fixture" | every listed caller, module and ticket is a graph row or a record; an unresolved subject lists nothing | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new modules | ✅ |
| C2 | Constraint | "no tracker write" | both commands read and print | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic fixtures only (D7) | ✅ |

**Gap.** `before-change` and `check-answer` exit 3 ("not built yet", ticket 475); `render`'s section 2 lists records only (474 H16).

`BASELINE: green — 747 passed (tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_wiki_report.py tests/test_wiki_stale.py tests/test_wiki_github.py tests/test_wiki_browse.py tests/test_wiki_lint.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py)`

Re-run for the 473 base the orchestrator re-cut the branch onto (the plan stage's run at `d1f9310d`, 727 passed,
predates 473's `test_wiki_lint.py`). Host: a podman image built from a clone checked out at the base (the suite is
POSIX-only; AGENTS.md's platform exclusion).

Ran at 0c9941c8183790ffc2eddff4486840c1c8b5b05c (pre-change)
```
$ podman run --rm code-atlas-test-475base sh -c "git rev-parse HEAD; pytest -n auto --dist loadfile -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_wiki_report.py tests/test_wiki_stale.py tests/test_wiki_github.py tests/test_wiki_browse.py tests/test_wiki_lint.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py"
0c9941c8183790ffc2eddff4486840c1c8b5b05c
747 passed in 202.10s (0:03:22)
```

`RULE SECTIONS: 7 applicable — 5 by change-type | 2 by recalled handle — §1 (change-type) ✅ R1.4 graph only through graph.ask and R1.8 one resolver per ref kind reused, §2 (change-type) ✅ R2.4 synthetic repo, records and answers only, §4 (change-type) ✅ R4.1 no model in the kit and R4.2 fixed orders give the same bytes, §5 (change-type) ✅ R5.3 a bad subject is a usage error and R5.6 an unresolved subject or a missing index is named, §6 (recalled handle) ✅ R6.5 each refusal seen red beside its positive control, §7 (recalled handle) ✅ R7.2 docs and ledger updated and R7.5 comments ≤ 3 lines, §9 (change-type) ✅ R9.2 graph arguments on stdin, SEC-IN-01 no path from input and SEC-PI-03 untrusted text escaped`

## Phase 2 — design

`HANDLES: 6 recalled | 6 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `split-a-step-on-its-dependency-edge` — traced: `grep -n '"graph", "gitutil", "subprocess", "stale"' tests/test_wiki_browse.py`
  → line 334, the banned-import sweep over `browse.py`; the graph is read only in the new `before.py` and `answer.py`, and
  `render` receives `before-change`'s result as data, so the sweep stays green unchanged.
- `a-named-value-in-the-ticket-is-the-bar` — traced: the AC's two phrases are the test names
  `test_check_answer_refuses_an_unresolved_ref` and `test_before_change_lists_only_graph_resolved_items`; the second asserts
  every listed qname against the fixture graph's own `impact` rows and every ticket against `records/tickets.jsonl`.
- `a-new-parameter-meets-the-surface-guards` — traced: `grep -n "EVERY_COMMAND" tests/test_wiki_kit.py` → line 35, the
  every-command sweeps (`test_every_command_refuses_a_bad_config`, the hidden-keys sweep) run each command with no argument;
  `before-change` requires its subjects in `main()` after those checks and `check-answer` reads stdin only after them.
  `grep -n "def test_only_anchor_writes_anchors" tests/test_wiki_anchor.py` → line 326: no new module names the string
  `"anchors"` except through `.get` (it reads no fragment field by subscript).
- `a-closed-vocabulary-is-checked-by-membership` — traced: `grep -n "^TIERS" wiki_kit/records.py` → `TIERS = ("A", "B", "C")`;
  `grep -n "^LEVELS" wiki_kit/stale.py` → `LEVELS = (NONE, WEAK, STRONG)`; tiers come from kept records, and a
  `capabilities.toml` `stale` value outside `LEVELS` fails the command.
- `an-absent-reason-is-ok` — traced: `grep -n 'payload\["reason"\]' code_atlas/tools/impact.py` → lines 155 and 157 (and
  `explain_lost_subject`, line 165), each only when a seed was refused; `before.py` reads `answer.get("reason", "ok")`, and the test plants an ambiguous and an
  absent subject to see both refusal paths.
- `redos-is-overlap-not-nesting` — traced: the answer patterns are `stale._CITE` (472, reviewed), `anchor._TICK` /
  `anchor._NAME` (470), a quote `"([^"\n]{1,2000})"` (one negated class) and the citation `, tier ([A-D])\b` suffix; a
  test feeds 1 MiB of `"` and of `a.` and must finish under 2 s.

**Approach.** A new `wiki_kit/before.py` holds `before_change(config, keys, subjects, strict)`. It asks
`get_index_status` (no index → `BeforeChangeError`), then one `--batch` with `file_outline` per subject to tell a
file from a qname, then one `--batch` with `impact` (`records: "radius"`) and `impact_modules` per subject. A subject
`impact` refuses (`seeds_dropped`, a `reason` other than `ok`) fails the call when `strict`, and is named as "not in
the graph" otherwise. It returns one JSON-ready dict: subjects, unresolved, revision and staleness, callers (depth ≥ 1,
deduped, ordered), modules (sorted), tickets (the `records` rows that are kept wiki records, via
`browse.read_records`, tier then natural id, with their distance), stale pages (from `capabilities.toml`), truncated.
`browse.py` gains `before_lines(result)` — the section 2 body in answers.md's shape — and `render(..., before=None)`:
when given, section 2 is one ticket list (474's records on the subject ∪ the radius's, tier order) followed by the
callers, modules and stale lines, and the evidence block adds the `before-change` command. A new `wiki_kit/answer.py`
holds `check_answer(config, keys, text) -> Checked` (refs counted, problems listed): it scans the lines outside
fences for the refs of H16, resolves paths and qnames in one `--batch` each (`anchor._outlines`, `anchor._lookups`),
tickets against `browse.read_records`, quotes against `anchor.read_tickets`, and refuses hidden keys without
naming them. `cli.py` adds both commands, exit 11 `ANSWER_REFUSED`, and wires `render` to `before_change(strict=False)`.
**Rejected:** (1) `before-change` reading the wiki's records on its own targets instead of `impact`'s `records` — that
lists tickets the graph did not attach, the opposite of "graph-resolved"; (2) `render` failing without an index —
it would break Browse on a repo not yet indexed and every 474 render test, for a section the line already discloses;
(3) one merged `impact` call for all subjects — it loses which subject dropped (impact.py:582 "a merged radius carries
only the base class"); (4) `check-answer` taking a file path — stdin needs no containment and the skill (477) pipes;
(5) folding `stale.read_fragments` onto 474's checked reader (474's rejected 4) — still not this ticket's code;
recorded again for 473.

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| before-change | `wiki_kit/before.py` | 477 (`/wiki` composes it), `render` | R1–R3, AC2 | 1/4 |
| check-answer | `wiki_kit/answer.py` | 477 (`/wiki` runs it) | R4, AC1 | 2/4 |
| render section 2 from before-change | `wiki_kit/browse.py` | `tests/test_wiki_browse.py`, 477 | R3 | 3/4 |
| CLI | `wiki_kit/cli.py` | `tests/test_wiki_kit.py` command sweeps | R1, R4 | 4/4 |
| proving test | `tests/test_wiki_before_change.py` | — | AC1, AC2, R1–R4, C1–C3 | — |
| 474's render tests, if the no-index line moves an assertion | `tests/test_wiki_browse.py` | — | R3 | — |
| commands described | `docs/wiki-standard/README.md`, `docs/wiki-standard/answers.md` | `test_wiki_kit.py` standard sweep, 477 | R1–R4 | — |
| bookkeeping | `docs/tasks/475_wiki-before-change.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

`docs/LESSONS.md` matches `--defer`: any lesson is written as a deferred block under Phase 5, never to the file.

**Rule compliance.** R1.4: no SQLite; the graph only through `graph.ask`. R1.8: one resolver per ref kind, reused from
`anchor` (`_outlines`, `_lookups`, `tokens`' patterns), `stale` (`_CITE`, fences, `LEVELS`) and `browse`
(`read_records`, `_cite` grammar). R2.4: synthetic data. R4.1: no model, gate-checked. R4.2: fixed orders, the same
input gives the same bytes. R5.3: a bad subject is a usage error. R5.6: an unresolved subject fails `before-change`; a
missing index or graph is named, never an empty section. R6.5: each refusal seen red against its positive control.
R7.5: comments ≤ 3 lines. R9.2: graph arguments ride the batch JSON on stdin, never argv. §9: SEC-IN-01 (no path from
input; file lines read through `containment`), SEC-PI-03 / SEC-IN-08 (answer and ticket text escaped as 474 does).

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic (ref grammar, resolution) | integration: `test_check_answer_refuses_an_unresolved_ref` (path, `path:line` past the end, qname, ticket), `test_check_answer_passes_renders_own_output`, `test_a_quote_not_in_its_ticket_is_refused`, `test_an_excluded_key_is_refused_unnamed` | synthetic repo indexed by the Python adapter | ✅ |
| AC2 | logic (graph answer to list) | integration: `test_before_change_lists_only_graph_resolved_items`, `test_an_unresolved_subject_lists_nothing`, `test_before_change_drops_hidden_and_below_floor_tickets` | synthetic repo + records block | ✅ |
| R3 | layout | integration: `test_render_section_two_comes_from_before_change`, `test_render_without_an_index_says_so` | synthetic | ✅ |
| R1, R4 | process boundary (CLI) | integration: `test_cli_before_change_and_check_answer_exit_codes`, `test_patterns_finish_on_hostile_input` | synthetic | ✅ |
| C1, C2 | static | `tests/test_wiki_kit.py` R4.1 sweep; `tests/test_wiki_github.py` no-write-verb sweep (spawns stay `github.py`, `graph.py`) | the kit's source | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_before_change.py` — `uv run --frozen pytest -q -p no:cacheprovider tests/test_wiki_before_change.py`.
**Regression guards:** `tests/test_wiki_browse.py`, `tests/test_wiki_kit.py`, `tests/test_wiki_anchor.py`,
`tests/test_wiki_records.py`, `tests/test_wiki_stale.py`, `tests/test_wiki_github.py`, `tests/test_wiki_standard.py`,
`tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`.
Rollback: revert the branch. `SCOPE: M` holds.

## Phase 3 — Execute

- Branch `feat/475-wiki-before-change`, re-based by the orchestrator onto `feat/473-wiki-lint@0c9941c8` (474 and 473
  are stacked below; the contract was re-written for that base, RECONCILE t0 re-run, and re-bound at gate2 with the
  same `TEST_CMD` and `CHANGED_PATHS`). Commits: `ce323a84` feat (`before.py`), `3d03d37d` feat (`answer.py`),
  `b13f7d96` feat (render section 2, the two CLI commands, the proving test), `188adfcb` docs (the wiki standard),
  `96b7226a` fix (a stale flag needs a resolved subject — challenger round 1). `implementer` dispatched for the first
  four; the main loop wrote the fix.
- Proving test added: `tests/test_wiki_before_change.py`, 12 cases (the 11 named at Gate 2 plus
  `test_stale_flags_come_from_capabilities_toml`).
- **Sweep — file axis:** zero stray references ✅ (ruff, mypy clean) · diff ⊆ approved list ✅ (`wiki_kit/before.py`,
  `wiki_kit/answer.py`, `wiki_kit/browse.py`, `wiki_kit/cli.py`, `tests/test_wiki_before_change.py`, the two
  wiki-standard docs, the bookkeeping files; `tests/test_wiki_browse.py` needed no change) · each hunk maps to a row ✅
  (R1–R4, AC1–AC2).
- **Sweep — behaviour axis:** `before.py`, `browse.render` section 2 and the no-index line implemented-as-approved;
  the CLI exit code, the quote / excluded-key resolver and three narrowings deviated:

  | Approved Gate-2 bullet | What was implemented instead | `path:line` | Surfaced to review |
  |---|---|---|---|
  | H21: `ANSWER_REFUSED = 11` | `12`: the new base carries 473's `LINT_FAILED = 11`; 12 is the next free code (473 took the same path) | `wiki_kit/cli.py:38` | yes |
  | quotes against `anchor.read_tickets`, keys by an own scan (R1.8) | reuses 473's `lint._key_scan`, `lint._quoted`, `lint._ticket_texts`, which landed on the base: one resolver per kind. The key scan covers the whole text, fenced blocks included (fails closed) | `wiki_kit/answer.py` | yes |
  | H16: a fragment id `id/n` | recognised only after the word "fragment ", the shape render prints, so a path like `a/1` is not read as one | `wiki_kit/answer.py` | yes |
  | H7: the `module` of each `impact_modules` row | rows with `assigned: true` only; an unassigned row names no module | `wiki_kit/before.py` | yes |
  | H13: "no index" from `anchor._revision`'s wording | the graph's own error ("no index at … build one with code-atlas-build"): `graph.ask` raises before the status check | `wiki_kit/before.py` | yes |

- Golden/snapshot change: none. Design-invalidation: none. Untested path: `impact` refusing an *ambiguous* subject
  (`reason` not `ok`) — the Python adapter collapses a duplicate method into one symbol, so no fixture builds it; the
  absent-qname refusal and a mix with a good subject are tested.

Ran at 0c9941c8183790ffc2eddff4486840c1c8b5b05c (pre-change)
```
$ PYTHONUTF8=1 uv run --frozen pytest -q -p no:cacheprovider tests/test_wiki_before_change.py
E   ImportError: cannot import name 'answer' from 'wiki_kit'
1 error in 4.44s
```

Host: Windows, a `git archive` of the base SHA in a scratch directory with only the branch's test file copied in,
`wiki_kit` resolved from that directory. A collection error, not an assertion: the modules the test needs do not
exist before the change.

Ran at 96b7226ac248f46c36f32651b997507ed880c923
```
$ uv run --frozen ruff check wiki_kit tests/test_wiki_before_change.py
All checks passed!
$ uv run --frozen ruff format --check wiki_kit/before.py wiki_kit/answer.py wiki_kit/browse.py wiki_kit/cli.py tests/test_wiki_before_change.py
5 files already formatted
$ uv run --frozen mypy wiki_kit
Success: no issues found in 18 source files
$ podman run --rm code-atlas-test-475 sh -c "ruff check . && mypy && pytest -n auto --dist loadfile -q -p no:cacheprovider 2>&1 | tail -15"
All checks passed!
Success: no issues found in 141 source files
FAILED tests/test_teammate_without_code_atlas.py::test_the_gate_adds_no_measurable_start_up
FAILED tests/test_config_provenance.py::test_the_added_cost_is_one_small_read
FAILED tests/test_edge_health_per_language.py::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by
FAILED tests/test_search_exactness_band.py::test_banding_adds_no_query_and_no_measurable_cost
FAILED tests/test_status_during_a_build.py::test_the_probe_costs_one_lock_test_per_call
5 failed, 6560 passed, 9 skipped in 468.54s (0:07:48)
$ podman run --rm code-atlas-test-475 sh -c "git rev-parse HEAD; pytest -q -p no:cacheprovider <the five ids above> tests/test_wiki_before_change.py tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_records.py"
96b7226ac248f46c36f32651b997507ed880c923
182 passed, 1 skipped in 242.01s (0:04:02)
```

Host: Windows for the first three commands; the podman image was built from a clone checked out at the SHA above.
The five full-suite failures are timing budgets under `-n auto` load (the class 473's container run recorded) and
pass serially in the same image, with the proving test. On native Windows the implementer saw five more red
(`WinError 1314` symlinks, a textconv driver) in files this change does not touch: the platform exclusion.
The challenger's finding seen red (R6.5), then reverted: seeding the stale lookup with every subject again →
`test_stale_flags_come_from_capabilities_toml` failed (`Left contains one more item: {'page': 'payments', ...}`).

## Phase 4 — Review

- `REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON` — the rule-book reviewer was waived by the run's flag; the only
  independent eyes were the ticket-blind challenger's. Verdict: **clean (challenger only — REVIEWER: OFF)**.

`CHALLENGER VERDICT: 16 requirement(s) rebuilt | 16 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

Round 1 at `188adfcb` returned `16 requirements | 13 met | 1 not met | 2 can't tell`. Row 2 (only graph-resolved items)
was not met on the non-strict path: `touched = set(names)` let `render` print a `capabilities.toml` flag for a subject
the graph refused. Row 14 (R2.4) and row 16 (the fixture proves the AC) were can't-tell because it ran no test and did
not audit the fixture. Adjudicated:

| # | Finding (challenger) | Severity | Adjudication |
|---|---|---|---|
| 1 | stale flags for an unresolved subject in `render` | medium | taken in `96b7226a`: only resolved subjects seed the lookup; the stale test plants a flag on an unresolved qname, seen red without the fix |
| 2 | a bare path, a one-word name or a ref outside backticks is not checked | medium | by design (H16): a ref is `path:line`, a qualified name or a ticket; a one-word span is prose as often as a name, and answers.md names exactly these kinds |
| 3 | ticket refs depend on `tracker.key_pattern` | low | by design (H16): the project's own key grammar; a loose pattern fails closed (more refusals) |
| 4 | `_LINKED` near 1.5 s on 1 MiB of `[a](` | low | bounded repeats, linear per start; `test_patterns_finish_on_hostile_input` holds the 2 s ceiling |
| 5 | `before-change` output not re-scanned for excluded keys | low | not taken: tickets come only from kept records (hidden ids dropped, `test_before_change_drops_hidden_and_below_floor_tickets`); qnames and paths are the repo's code, not tracker text |
| 6 | `counts["tickets"]` may count one ticket twice | info | not taken: a count on the success line, no verdict reads it |

- **Round 2 (the challenger resumed, ticket-blind, on `188adfcb..96b7226a`):** row 2 met (only resolved subjects
  reach `_stale`; the new assertion would list a page without the fix); row 14 met (every name, URL and id in the
  fixture is invented); row 16 met on the container run above. No new bug in the delta; 16 met. Findings 2, 4 and 5
  stay open as adjudicated above.
- **Scope, file axis:** the seven product/test/doc files plus this working doc; no file outside the approved list.
  **Behaviour axis:** the five Phase 3 deviations adjudicated — (1) exit 12: accepted, the next free code on the new
  base; (2) 473's resolvers: accepted, R1.8 one resolver per kind; (3) `fragment ` prefix: accepted, it is render's
  shape and keeps paths from reading as fragment ids; (4) `assigned` modules only: accepted, an unassigned row names
  no module; (5) the graph's no-index wording: accepted, the test asserts "no index" either way.
- **Regression:** blast radius 477 not yet built; the every-command sweeps in `tests/test_wiki_kit.py` and the
  `anchors` guard in `tests/test_wiki_anchor.py` green in the container. **Proving test:** green on the tree under
  review; fails without the change (Phase 3, pre-change run). **Layer-match:** no ❌ in the verification plan.
  `k/N`: R1–R4, AC1–AC2, C1–C3 proven by the named tests (4/4 change rows).

Reviewed at 96b7226ac248f46c36f32651b997507ed880c923 — files: `wiki_kit/before.py`, `wiki_kit/answer.py`,
`wiki_kit/browse.py`, `wiki_kit/cli.py`, `tests/test_wiki_before_change.py`, `docs/wiki-standard/README.md`,
`docs/wiki-standard/answers.md`; working doc `docs/tasks/475_wiki-before-change.md` (exempt bookkeeping).

## Phase 5 — finalise

### DISCLOSURE

1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review ran; nobody sought a rule-book finding.
1b. CHALLENGER: ON — ran: round 1 at `188adfcb`, 13 met / 1 not met / 2 can't tell (stale flags for an unresolved
    subject in `render`); fixed in `96b7226a`; round 2 on the delta, 16 met.
2. UNCHECKED AGENT CLAIMS: 0 — no command derived these values. `PR-EXISTS` and `PROVING-TEST` are re-run by
   RECONCILE at close.
3. BUDGET: call-count ceiling unknown (no ledger history for this tier). No degradation taken.
3b. POST-MERGE: `TREE-COMPARISON` is not verified by this run. After merging: `git fetch origin`, then
    `reconcile.py run .mango/run-contract-475.txt --phase post-merge --repo .`.
4. This list is the one artifact nothing can check; every line below is the agent's own.
5. Exit `12` for a refused answer, not the design's `11`: 473, now this branch's base, took 11. Accepted at review by
   the agent, not by a human. 477's `/wiki` skill must read exit 12.
6. `check-answer` checks `path:line`, qualified names (with `::`, `\`, `.` or `->`), ticket and fragment ids. A bare
   path with no line and a one-word backticked name pass unchecked (challenger finding 2, kept by H16). Ratify or
   widen in 477, where the skill's real answers arrive.
7. Two HOW-decisions the exposure-checker classed WANT were resolved by citation (H11 render and before-change, H13
   no index); the maintainer has not ratified them.
8. Untested: `impact` refusing an ambiguous subject (`reason` not `ok`); no Python fixture builds one.
9. Not `GATE GREEN`; `scripts/gate.sh` was not run. The full suite ran in a podman image at `96b7226a`: 5 failed,
   timing budgets under `-n auto` that pass serially in the same image. On native Windows five more fail
   (symlink privilege, a textconv driver) in files this change does not touch.
10. The plan stage's baseline ran at the 474 base; the build stage re-ran it at the 473 base (747 passed).
11. Stacked on `feat/473-wiki-lint` (#219), itself on `feat/474-wiki-browse` (#218). This PR targets 473's branch;
    merge 474, then 473, then this.
12. `proof.py` not run: the doc carries no `PROTOCOL: v0.2`.
13. Outward actions: push + PR only; no tracker transition, no merge.
15. RECONCILE at close reports `PROVING-TEST` BROKEN: its check runs on this Windows host without `PYTHONUTF8=1`, and
    `wiki_kit/graph.py` (472, outside the change list) then decodes the child's cp1252 output as UTF-8. Green with
    `PYTHONUTF8=1` and in the container; the suite is POSIX-only (AGENTS.md).
16. `docs/LESSONS.md` is deferred (`--defer`): the lesson below is a deferred block, not written.

### Durable lesson

Yes: an exit code named at Gate 2 on a stacked branch is a guess until the base is final. 473 and 475 each designed
the "next free" code on one base and shipped another after the orchestrator re-cut the stack.

```deferred docs/LESSONS.md
### 475-C1 — a stacked ticket's "next free" code is read from the base it ships on, not the one it was designed on

- type: 2 (process) · handle: `next-free-is-read-at-the-final-base`
- status: proposed · seen: 473, 475
- evidence: 475 designed `ANSWER_REFUSED = 11` on the 474 base; the orchestrator re-cut it onto 473, which took 11,
  and it shipped 12 (473 had moved from 10 to 11 the same way). Any value allocated from a shared registry (exit
  codes, ids) is re-read when `--resume` names a new base, and the design names the registry rather than the value.
- destination: seen twice; a promotion candidate for `docs/AGENT_BRIEF.md`.
```

CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified
RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)
FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| refine exposure-checker (plan stage) | mango:challenger | 63,681 |
| execute | mango:implementer | 86,552 |
| review, ticket-blind round 1 | mango:challenger | 70,105 |
| review, ticket-blind round 2 (resumed, on the delta) | mango:challenger | 77,814 |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 298,152 · top cost driver: review/challenger

### Outward actions

1. push `feat/475-wiki-before-change` — authorised by the handover.
2. open the PR against `feat/473-wiki-lint` — authorised by the handover (the base the scheduler names).
3. push the bookkeeping commit on the same branch (PR link in the ledger) — rides action 1's authorisation.
4. tracker comment / transition — not authorised; none taken.

Revert: close the PR, or revert its squash commit; the branch holds nothing else.

### RECONCILE at close

Ran after the PR opened, at `d6cffe8b`:
`4 declared | 3 re-run | 2 holding | 1 BROKEN | 0 UNBOUND | 0 could-not-run | 1 pending-merge` — PR-EXISTS and
LOCAL-HEAD-PUSHED hold; PROVING-TEST BROKEN on the host's encoding (DISCLOSURE 15); TREE-COMPARISON waits for
`--phase post-merge`.
