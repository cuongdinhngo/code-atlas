---
id: 475
slug: wiki-before-change
title: "Wiki before-change and check-answer"
phase: 2
milestone: "Domain wiki kit"
status: todo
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
- **Current phase:** design (Phase 2) — Gate 2 cleared; plan stage ends here
- **Next action:** `autorun 475 --resume` (build stage): execute the approved change list
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2 (`TEST_CMD`, `CHANGED_PATHS` = the 11 paths of the change list)
- **KEY:** 475 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 475 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/475-wiki-before-change`, cut from `feat/474-wiki-browse@d1f9310d`, in a worktree. Contract
  `.mango/run-contract-475.txt`; RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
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

`BASELINE: green — 727 passed (tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_wiki_report.py tests/test_wiki_stale.py tests/test_wiki_github.py tests/test_wiki_browse.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py)`

Host: WSL2 Ubuntu, a fresh clone in `~` checked out at the base (the suite is POSIX-only; AGENTS.md's platform exclusion).

Ran at d1f9310d1096d8139b27dbd614d7eb57228f5430 (pre-change)
```
$ python -m pytest -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_wiki_report.py tests/test_wiki_stale.py tests/test_wiki_github.py tests/test_wiki_browse.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py
727 passed in 342.55s (0:05:42)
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
