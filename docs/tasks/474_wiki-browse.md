---
id: 474
slug: wiki-browse
title: "Wiki browse read side: show, retrieve, render"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [471]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K8a** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K8a of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

`show`, `retrieve`, `render` in D4's order: explanation, *Before you change it*, collapsed evidence.

## Acceptance criteria

A fixture question renders explanation → before-change → collapsed evidence.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-04
- **Current phase:** design (Phase 2) — Gate 2 cleared; plan stage ends here (`--until g2`)
- **Next action:** `autorun 474 --resume` runs execute on `feat/474-wiki-browse`
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 474 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 474 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/474-wiki-browse`, cut from `main@f8286eb1`, in a worktree. Contract `.mango/run-contract-474.txt`;
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far (for the Phase 5 ledger): refine exposure-checker (`challenger`) 57,776 subagent tokens as the host
  reports them; main loop unmeasured. Budget: call-ceiling unknown (no ledger history for this tier).

## Phase 0 — refine

`PREMISE: 10 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 23 unresolved surfaced | 0 want-decision asked | 23 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K8, D4, D7, the 474/475 split),
`docs/wiki-standard/answers.md`, `pages.md`, `schemas.md` (Record, Fragment), `exclusion.md`, `tiers.md`, `README.md`
("Who writes what"), the CLI stubs `show` / `retrieve` / `render` (`wiki_kit/cli.py`), `wiki_kit/records.py`
(`record_problems`, 471), `wiki_kit/report.py` (`extractable`, 476). To be created: `wiki_kit/browse.py`, the proving test.

`RECALL: 4 claim(s) surfaced | 0 by symbol | 4 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle: `a-named-value-in-the-ticket-is-the-bar` (457-C2) — the AC names the order "explanation → before-change →
collapsed evidence": render prints those three headings in that order and the evidence inside `<details>` (H14–H17);
`a-closed-vocabulary-is-checked-by-membership` (421-C1) — tiers are checked against `records.TIERS` (H10);
`split-a-step-on-its-dependency-edge` (465-C1) — 474 reads records, 475 needs `impact`: nothing here calls the graph
(H7, H16); `a-new-parameter-meets-the-surface-guards` (412-C1) — new CLI arguments meet the kit's own guards
(`tests/test_wiki_kit.py` command table and standard sweep), not MCP tool guards: no tool is added (H20).

The exposure-checker (1 ticket-blind dispatch) raised seven items; each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | what `show` takes and prints | how | a module; its page file printed as stored (answers.md Browse row "existing pages and records, printed"; pages.md "One page per module", `pages/<module>.md`) |
| H2 | resolving the page safely | how | the stems of `pages/*.md` are listed and compared to the argument; no path is built from it; read through `containment` (SEC-IN-01) |
| H3 | a missing page | how | fails naming the module and how many pages exist; never empty output (R5.6) |
| H4 | a page naming a hidden key | how | `show` refuses it, naming no key: pages are not cut, they are refused until rewritten (exclusion.md guarantees 2–3); keys found with `tracker.key_pattern`, as `stale` finds them |
| H5 | what `retrieve` takes | how | one or more subjects: a module, a qname, a path or a ticket id (answers.md Browse row "a module, a symbol or a ticket id") |
| H6 | how a subject matches | how | exactly, or a target / anchor that extends it at a separator (`anchor._SEPARATORS`: `\`, `::`, `.`, `/`); no fuzzy match, so the same subjects give the same rows (R4.2, R1.8) |
| H7 | what `retrieve` reads | how | `records/tickets.jsonl` and `fragments/` only — no graph, no git (epic 474 row "I: no `impact` dependency"; README "Who writes what": read → nothing) |
| H8 | the tier floor | how | only tickets at or above `pages.min_tier`, through `report.extractable` (pages.md "Tiers and exclusion"; tiers.md Tier D; R1.8) |
| H9 | exclusion | how | hidden rows dropped on read through `exclusion.hidden`; a missing file stops the command first (exit 6, `cli.py`); a hidden subject answers exactly as an unknown one (exclusion.md guarantees 1–2) ⟵X5 |
| H10 | row checks | how | records through `records.record_problems`; fragments against the Fragment table (schemas.md); a bad row fails the command, nothing printed (R6.5) |
| H11 | `retrieve`'s output | how | one JSON document, keys sorted: subjects, records strongest tier first then natural id, fragments in natural id order (answers.md Question row: `/wiki` answers from `retrieve`'s output; R4.2) |
| H12 | what `render` takes and where it writes | how | the same subjects; it runs `retrieve` in-process and prints Markdown to stdout; it writes no file (README "Who writes what": read → nothing) ⟵X2 |
| H13 | which mode 474 renders | how | Browse only; Question and Ticket are `/wiki`'s (477) (answers.md "Three modes") |
| H14 | the Browse explanation | how | each matched fragment's `fact`, ending with its ticket citation and tier letter (answers.md section 1; pages.md "Prose that cites") |
| H15 | a tier C citation | how | the id with *named, not linked*, no link (tiers.md Tier C; pages.md "Tiers and exclusion on a page") ⟵X1 |
| H16 | *Before you change it* before 475 | how | the records on the subject, strongest tier first; `impact` callers and stale flags are 475's (answers.md section 2; epic K8 split, 475 row "N: what lands in *Before you change it*") ⟵X4 |
| H17 | the evidence block | how | every matched fragment's quote with its ticket citation and fragment id, then the `retrieve` command that produced the lists; no code excerpt, because the Browse explanation cites no `path:line` (answers.md section 3: evidence for what the explanation cites) ⟵X3 |
| H18 | a partial or empty result | how | an empty section prints its own line ("no fact extracted", "no ticket recorded"), exit 0; a record with no fragment still lists under *Before you change it* (R5.6) ⟵X6 |
| H19 | untrusted text in Markdown | how | every ticket- or skill-written string is escaped (`&`, `<`, `>`) and folded to one line, so it cannot close `<details>` or open HTML (SEC-PI-03; SEC-IN-08) |
| H20 | subject arguments | how | each one printable line with no backtick, else a usage error, exit 2 (R5.3) |
| H21 | where they read from | how | `--repo` and `wiki.config.json`, as every command (`cli.py`) ⟵X7 |
| H22 | the failure exit code | how | a new `BROWSE_FAILED = 10`; 1–9 are taken (`cli.py`) |
| H23 | fixtures | how | synthetic records, fragments and pages in `tmp_path` (D7, R2.4) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=4 G=1 AC=3`
`CLARIFICATION: 23 raised | 23 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/7 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K8a of the domain wiki kit, as the epic's step table states it" | K8a's row in 465: Browse read side | ✅ |
| R1 | Scope | "`show`" | `code-atlas-wiki show MODULE` (H1–H4) | ✅ |
| R2 | Scope | "`retrieve`" | `code-atlas-wiki retrieve SUBJECT…` → JSON (H5–H11) | ✅ |
| R3 | Scope | "`render`" | `code-atlas-wiki render SUBJECT…` → Markdown (H12–H19) | ✅ |
| R4 | Scope | "in D4's order: explanation, *Before you change it*, collapsed evidence" | render's three sections in that order | ✅ |
| AC1 | AC | "A fixture question renders explanation" | the explanation section comes first (H14, H15) | ✅ |
| AC2 | AC | "→ before-change" | *Before you change it* second (H16) | ✅ |
| AC3 | AC | "→ collapsed evidence" | evidence last, inside `<details>` (H17) | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new module | ✅ |
| C2 | Constraint | "no tracker write" | the three commands read files and print | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic fixtures only (D7) | ✅ |

**Gap.** `show`, `retrieve` and `render` exit 3 ("not built yet"); no fragment reader checks a row against the
Fragment table (`stale.read_fragments` checks three fields only).

`BASELINE: green — 695 passed (tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_wiki_report.py tests/test_wiki_stale.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py)`

Host: WSL2 Ubuntu, a fresh clone in `~` checked out at the base (the suite is POSIX-only; the same files on native
Windows gave 25 failed / 28 errors, the platform exclusion AGENTS.md names, not a regression).

Ran at f8286eb126876600ad30b07a6f0069913c92bb81 (pre-change)
```
$ python -m pytest -q -p no:cacheprovider tests/test_wiki_kit.py tests/test_wiki_anchor.py tests/test_wiki_records.py tests/test_wiki_report.py tests/test_wiki_stale.py tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_standard.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py
695 passed in 245.65s (0:04:05)
```

`RULE SECTIONS: 6 applicable — 5 by change-type | 1 by recalled handle — §1 (change-type) ✅ R1.8 one tier predicate, one record check and one separator set reused, §2 (change-type) ✅ R2.4 synthetic records, fragments and pages only, §4 (change-type) ✅ R4.1 no model in the kit and R4.2 the same subjects give the same bytes, §5 (change-type) ✅ R5.3 a bad subject is a usage error and R5.6 an empty section says so, §6 (recalled handle) ✅ R6.5 every row checked before anything prints, each guard seen red, §9 (change-type) ✅ SEC-IN-01 no path from an argument and SEC-PI-03 untrusted text escaped`

## Phase 2 — design

`HANDLES: 4 recalled | 4 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-named-value-in-the-ticket-is-the-bar` — traced: the AC's order is the bar; `answers.md` names the headings
  **Explanation.**, **Before you change it.** and `<details><summary>Evidence</summary>`; render prints exactly those,
  and `test_a_fixture_question_renders_in_d4_order` asserts their byte offsets increase and the evidence sits inside
  `<details>`.
- `a-closed-vocabulary-is-checked-by-membership` — traced: `grep -n "^TIERS" wiki_kit/records.py` → `TIERS = ("A", "B",
  "C")`; every record row goes through `record_problems` (`tier in TIERS`) and the fragment check refuses an unknown
  field; `test_a_bad_row_fails_and_prints_nothing` plants a tier `E`.
- `split-a-step-on-its-dependency-edge` — traced: `grep -n "import" wiki_kit/browse.py` (at execute) must name no
  `graph`, `gitutil` or `subprocess`; `test_browse_reads_no_graph_and_no_git` asserts it on the module source.
- `a-new-parameter-meets-the-surface-guards` — traced: `grep -n "EVERY_COMMAND\|BUILT" tests/test_wiki_kit.py` →
  the command-table sweep and `test_an_unbuilt_command_names_its_ticket` (parametrised over `COMMANDS - BUILT`); adding
  the three to `BUILT` drops them from that test, and the standard sweep keeps every `code-atlas-wiki X` a command.

**Approach.** A new `wiki_kit/browse.py` holds the read side. `read_records` and `read_fragments` read
`records/tickets.jsonl` and the `fragments/` month shards, drop hidden rows (`exclusion.hidden`), check every row
(`record_problems`; a new `fragment_problems` against the Fragment table) and keep tickets at or above
`pages.min_tier` (`report.extractable`). `retrieve(subjects)` matches records by `id` or `targets` and fragments by
`ticket`, `module` or `anchors` (exact, or extended at a separator), adds the records behind every matched fragment,
and returns one JSON-ready dict in a fixed order. `render(subjects)` lays that result out in D4's order —
explanation from fragment facts, *Before you change it* from the records, evidence (quotes + the `retrieve` command)
in `<details>` — escaping every untrusted string. `show(module)` finds the page among the listed `pages/*.md` stems,
refuses a page naming a hidden key, and returns its text. `cli.py` adds the three commands, `SUBJECT…` arguments
checked as one printable line each, and exit 10 (`BROWSE_FAILED`).
**Rejected:** (1) `render` reading `retrieve`'s JSON on stdin — Browse would need two processes, and a hand-edited
document would render as if retrieved; (2) filling *Before you change it* from `impact` now — that is 475's
dependency, the edge the epic split on; (3) matching a question's words against titles and facts — a ranking is a
judgement, and Question mode belongs to `/wiki` (477); (4) moving `stale.read_fragments` onto the new checked reader —
correct, but it widens a read-side ticket into 472's code; recorded for 473/475 to fold, not done here.

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| show, retrieve, render | `wiki_kit/browse.py` | 475 (extends *Before you change it*), 477 (`/wiki` reads `retrieve`) | R1–R4, AC1–AC3 | 1/2 |
| CLI | `wiki_kit/cli.py` | `tests/test_wiki_kit.py` | R1–R3 | 2/2 |
| proving test | `tests/test_wiki_browse.py` | — | AC1–AC3, R1–R4, C1–C3 | — |
| browse commands described | `docs/wiki-standard/README.md`, `docs/wiki-standard/answers.md` | `test_wiki_kit.py` standard sweep, 475, 477 | R1–R4 | — |
| bookkeeping | `docs/tasks/474_wiki-browse.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

`docs/LESSONS.md` matches `--defer`: any lesson is written as a deferred block under Phase 5, never to the file.

**Rule compliance.** R1.4: no SQLite. R1.8: one tier predicate (`extractable`), one record check
(`record_problems`), one separator set. R2.4: synthetic data. R4.1: no model, gate-checked. R4.2: natural order,
a fixed record order, sorted JSON keys. R5.3: a bad subject is a usage error. R5.6: an empty section says so; a
missing page fails. R6.5: every row checked before anything prints; each guard's red run goes in Phase 3. R7.5:
comments ≤ 3 lines. §9: SEC-IN-01 (no path from an argument; reads through `containment`), SEC-PI-03 / SEC-IN-08
(skill- and ticket-written text escaped before it is rendered).

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1–AC3, R4 | logic (layout) | unit: `test_a_fixture_question_renders_in_d4_order`, `test_a_tier_c_citation_is_named_not_linked`, `test_untrusted_text_cannot_close_the_evidence_block` | synthetic records + fragments | ✅ |
| R2 | logic (matching, order, exclusion) | unit: `test_retrieve_matches_exactly_or_at_a_separator`, `test_retrieve_drops_hidden_and_below_floor_rows`, `test_a_bad_row_fails_and_prints_nothing` | synthetic | ✅ |
| R1 | file boundary | integration: `test_show_prints_a_page_and_refuses_a_hidden_key`, `test_show_builds_no_path_from_its_argument` | synthetic pages in `tmp_path` | ✅ |
| R1–R3 | process boundary (CLI) | integration: `test_cli_runs_show_retrieve_render`, `test_a_bad_subject_is_a_usage_error` | synthetic | ✅ |
| C1, C2 | static | `tests/test_wiki_kit.py` R4.1 sweep; `test_browse_reads_no_graph_and_no_git` | the kit's source | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_browse.py` — `uv run --frozen pytest -q -p no:cacheprovider tests/test_wiki_browse.py`.
**Regression guards:** `tests/test_wiki_kit.py`, `tests/test_wiki_records.py`, `tests/test_wiki_report.py`,
`tests/test_wiki_stale.py`, `tests/test_wiki_standard.py`, `tests/test_no_client_identifiers.py`,
`tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`. Rollback: revert the branch. `SCOPE: M` holds.
