---
id: 466
slug: wiki-spec
title: "Wiki kit spec and decision record"
phase: 2
milestone: "Domain wiki kit"
status: in-progress
depends_on: [465]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K1** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K1 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Spec + decision record: PLAN §1 line and §19 entry; `docs/wiki-standard/` (layout, ticket/fragment/record schemas, tiers A–D, page rules, answer format, exclusion gate); `wiki.config.schema.json`.

## Acceptance criteria

The maintainer approves it; the R2.4 sweep is green on it.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-11-29
- **Current phase:** execute
- **Next action:** write the doc set, then review
- **Blocked on:** nothing
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 466 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 466` under `/mango:orchestrate` —
  `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard`. HOW-decisions are the run's under the
  handover; a genuine want-decision parks.
- Branch `docs/466-wiki-spec` from `main@338518e7`, in a worktree. Contract `.mango/run-contract-466.txt`;
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.

## Phase 0 — refine

`PREMISE: 6 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 3 claim(s) surfaced | 0 by symbol | 3 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 24 unresolved surfaced | 0 want-decision asked | 24 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md`, PLAN §1 and §19, R2.4 (`tests/test_no_client_identifiers.py`),
R4.1, `code_atlas/`. To be created: `docs/wiki-standard/`, `wiki.config.schema.json`, `wiki_kit/` (K2).
Recalled by handle (the change adds a shared schema vocabulary): `a-named-value-in-the-ticket-is-the-bar` (457-C2) —
every topic Scope names gets its own file by that name; `a-closed-vocabulary-is-checked-by-membership` (421-C1) — tiers
A–D are an enum the test checks by membership; `a-claim-lives-in-every-copy` (435-C1) — the epic's numbers (7k/ticket,
+20 %, the K12 stop rule) are cited from the epic, not re-quoted with new values.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | where the standard lives | how | `docs/wiki-standard/` (ticket Scope) |
| H2 | where the config schema lives | how | `docs/wiki-standard/wiki.config.schema.json`; K2's loader decides packaging (Scope lists it beside the standard; 467 owns the loader) |
| H3 | file split | how | one file per topic Scope names: README (layout), schemas, tiers, pages, answers, exclusion (Scope; 457-C2) |
| H4 | schema dialect | how | JSON Schema 2020-12, `additionalProperties: false` throughout (a bad config fails loud — 467 T) |
| H5 | knowledge layout, shards | how | one configured directory; monthly JSONL shards keyed by the ticket's created month, so a ticket never moves shard (R4.2); 467 may refine (465 breakdown, 467 N) |
| H6 | tiers A–D | how | A commit-linked + anchors resolve, B commit-linked + file-only/partial, C no commit but resolvable names in text, D nothing resolvable — record only; consistent with the K12 stop rule (465 K5, K12) |
| H7 | answer format | how | D4: explanation with `file:line` and ticket links → *Before you change it* → evidence collapsed; Browse / Question / Ticket |
| H8 | exclusion gate | how | gitignored hidden-keys file fed to 407's `exclude`; missing file fails loud; an excluded key reaches no output (465 K6; TOOLS.md 407) |
| H9 | page rules | how | only checkable output: quoted ticket words, code printed from the file, lists generated from the graph; every unit cited (465 Why) |
| H10 | fragment | how | one fact + one verbatim quote + its ticket id (465 Why, "a verbatim quote per fact") |
| H11 | PLAN §1 | how | one line: the kit consumes Pillar 1 like the map (465 D1) |
| H12 | PLAN §19 | how | one decision entry, paid for by pruning (R7.6; PLAN is at its ceiling) |
| H13 | CONVENTION | how | `wiki-standard/` in §1's docs line and one §8.1 row — §8.1 is a closed set (CONVENTION §8.1) |
| H14 | the name `fit` | how | `code-atlas-wiki fit` is named apart from the local fit counter (`docs/design/fit.md`) |
| H15 | proving test | how | a stdlib test of the schema and the doc set, plus the R2.4 sweep (ticket AC) |
| H16 | example identifiers | how | synthetic and R2.4-safe: `FIELD-123` for a key, `#123` for GitHub (`ALLOWED_KEY_PREFIXES` in the sweep) |
| H17 | is the wiki committed | how | yes — D1 "knowledge stays in the consumer repo", the committable map's precedent (AGENTS.md); only the hidden-keys file is gitignored (465 K6), and no excluded key reaches a written file |
| H18 | who fills the hidden-keys file | how | a person, one key per line — 407's `exclude` format (TOOLS.md 407); a label-driven source is 471's to add |
| H19 | the page unit | how | a module page (465 Why: "35 module pages"), module as the graph's (`impact_modules`) |
| H20 | ticket fields | how | id, title, body, url, state, dates, labels required; comments, changelog, links optional (468/469 N; 469 "changelog") |
| H21 | versioning | how | `schema_version` on every record and the config (R3.5: one version per document) |
| H22 | "verbatim" | how | byte-exact substring of the stored ticket text after the adapter's text normalisation (473 T) |
| H23 | exclusion match style | how | exact keys; patterns are 471's (471 N) |
| H24 | core change | how | none: no `contract_version` bump, no tool (465 Why: "the core needs nothing new"; D1) |

Exposure-checker (`challenger`, 1 dispatch): 8 returned (H17–H24); it filed H17–H19 as want, re-classified here as how
on the citations above — the epic and 407 answer each; the spec as a whole is AC1's (the maintainer approves it on the PR).

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=7 G=1 AC=2`
`CLARIFICATION: 24 raised | 24 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/14 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K1 of the domain wiki kit, as the epic's step table states it" | K1's row in 465 | ✅ |
| R1 | Scope | "PLAN §1 line and §19 entry" | H11, H12 | ✅ |
| R2 | Scope | "`docs/wiki-standard/` (layout" | README.md — H5, H17 | ✅ |
| R3 | Scope | "ticket/fragment/record schemas" | schemas.md — H10, H20, H21 | ✅ |
| R4 | Scope | "tiers A–D" | tiers.md — H6 | ✅ |
| R5 | Scope | "page rules, answer format" | pages.md, answers.md — H7, H9, H19 | ✅ |
| R6 | Scope | "exclusion gate)" | exclusion.md — H8, H18, H23 | ✅ |
| R7 | Scope | "`wiki.config.schema.json`" | H2, H4 | ✅ |
| AC1 | AC | "The maintainer approves it" | manual check: approval on the PR | ✅ (manual-check exclusion) |
| AC2 | AC | "the R2.4 sweep is green on it" | `tests/test_no_client_identifiers.py` over the new files | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | no code here; the spec puts every LLM step in a skill | ✅ |
| C2 | Constraint | "no tracker write" | the spec makes every adapter read-only | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic examples only (H16) | ✅ |

**Gap.** Nothing exists: no `docs/wiki-standard/`, no schema, PLAN names no kit. Budgets are the constraint, not the
code: PLAN sits at 19,995 of 20,000 tokens, CONVENTION at 7,218 of 7,230, tier 1 at 21,752 of 21,800
(`scripts/agent_chain_cost.py`), so every line added there is paid for by a prune or an argued raise.

`BASELINE: green — the R2.4 sweep, doc-size, chain-budget and backlog suites: 312 passed`

Ran at 338518e7 (pre-change)
```
$ .venv/bin/python -m pytest -q tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_agent_chain_budget.py tests/test_backlog_bookkeeping.py
312 passed in 2.43s
```

`RULE SECTIONS: 5 applicable — 4 by change-type | 1 by recalled handle — §2 (change-type) ✅ R2.4 every example synthetic, the sweep covers the new files, §3 (change-type) ✅ R3.5 the config and each record carry their own schema_version and no contract_version moves, §4 (change-type) ✅ R4.1 the spec puts every LLM step in a skill outside code_atlas/ and wiki_kit/, §6 (recalled handle a-closed-vocabulary-is-checked-by-membership) ✅ R6.5 the new test seen failing on the base and R6.7 tier names read from the schema, §7 (change-type) ✅ R7.2 bookkeeping and R7.6 PLAN and CONVENTION additions paid by prunes`

## Phase 2 — design

`HANDLES: 3 recalled | 3 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

Ran at 338518e7 (pre-change)
```
$ sed -n "/^## Scope/,/^## Acceptance/p" docs/tasks/466_wiki-spec.md | sed -n 3p
Spec + decision record: PLAN §1 line and §19 entry; `docs/wiki-standard/` (layout, ticket/fragment/record schemas, tiers A–D, page rules, answer format, exclusion gate); `wiki.config.schema.json`.
$ git grep -n -e "tier\": \[" -- docs/TOOLS.md | head -3
docs/TOOLS.md:333:its declared ``attributes``; ``records_filter`` (``{"tier": ["A"]}``) keeps those whose
docs/TOOLS.md:511:its declared ``attributes``; ``records_filter`` (``{"tier": ["A"]}``) keeps those whose
docs/TOOLS.md:631:(``{"tier": ["A", "B"]}``) keeps records whose declared attribute equals a value; a name
$ git grep -c -e "7k tokens" -e "+20 %" -e "under 30 %" -- docs
docs/tasks/465_domain-wiki-kit.md:7
docs/tasks/466_wiki-spec.md:1
docs/tasks/476_wiki-fit-weekly.md:1
docs/tasks/479_wiki-pilot.md:2
```

- `a-named-value-in-the-ticket-is-the-bar` — traced: Scope names six topics and one schema file; each gets a file by
  that name and the test asserts every one exists.
- `a-closed-vocabulary-is-checked-by-membership` — traced: the record's `tier` attribute is what 407's
  `records_filter` already filters on (`{"tier": ["A"]}`); the schema holds the enum `A B C D` once and the test reads
  tiers.md's headings against it by membership.
- `a-claim-lives-in-every-copy` — traced: the epic's numbers live in 465, 476 and 479; the spec states only the two the
  config needs as defaults (7,000 tokens a ticket, a 0.2 margin), equal to the epic's, and cites the epic for the rest.

**Approach.** A doc set under `docs/wiki-standard/`, one file per Scope topic, each normative and short: what a K-ticket
builds to, not how. The config schema sits beside it as JSON Schema 2020-12, closed at every level. PLAN gains one §1
line and one §19 entry, CONVENTION one layout word and one §8.1 row; each paid for by a prune in the same file.
**Rejected:** (1) one `WIKI_STANDARD.md` — an UPPER_SNAKE standing doc needs an argument CONVENTION §8.1 reserves for
a new reader class, and six topics in one file is the shape R7.6 warns about; (2) the schema inside `wiki_kit/` now —
that package is 467's, and a directory holding only a JSON file is a dead package; (3) a `jsonschema` dev dependency to
validate the example — a dependency for one test; a stdlib walk of the subset the schema uses is enough.
**Assumptions:** none novel — no third-party or runtime behaviour is relied on.

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| index + layout | `docs/wiki-standard/README.md` | 467 (shards, layout), 477 (skills) | R2, G1 | 1/7 |
| schemas | `docs/wiki-standard/schemas.md` | 468, 469 (ticket), 471 (record → 407) | R3 | 2/7 |
| tiers | `docs/wiki-standard/tiers.md` | 470, 476, 479 stop rule | R4 | 3/7 |
| page rules | `docs/wiki-standard/pages.md` | 473 lint, 477 `/wiki-compile` | R5 | 4/7 |
| answer format | `docs/wiki-standard/answers.md` | 474, 475, 480 | R5 | 5/7 |
| exclusion gate | `docs/wiki-standard/exclusion.md` | 471, 473; 407's `exclude` | R6 | 6/7 |
| config schema | `docs/wiki-standard/wiki.config.schema.json` | 467's loader | R7 | 7/7 |
| proving test | `tests/test_wiki_standard.py` | — | R2–R7, AC2 | — |
| decision record | `docs/PLAN.md` | `test_doc_size_budget.py` (19,995 / 20,000) | R1 | — |
| layout + §8.1 row | `docs/CONVENTION.md` | `test_doc_size_budget.py`, `test_agent_chain_budget.py` | R1 (H13) | — |
| ceilings, only if a prune cannot pay | `tests/test_doc_size_budget.py`, `tests/test_agent_chain_budget.py` | the two budget tests | R1 (H13) | — |
| bookkeeping | this file, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

**Rule compliance.** R2.4: examples use `FIELD-123` / `#123`; the sweep runs over the tracked tree, new files included
once added. R4.1: the spec names the five skills as the only LLM writers. R3.5: `schema_version` on the config and on
every record kind. R6.5: the new test fails on the base (no files). R6.7: the test derives tier names from the schema,
never a second list. R7.6: PLAN and CONVENTION additions paid for by prunes in the same commit.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic (a person's judgement of the spec) | manual-recorded: the maintainer's PR review | n/a | ✅ (exclusion below) |
| AC2 | logic (text in tracked files) | unit: `tests/test_no_client_identifiers.py` over the tracked tree | n/a | ✅ |
| R2–R7 | logic (files, a JSON document) | unit: `tests/test_wiki_standard.py` | n/a | ✅ |

**Coverage-gap exclusions.** AC1 — the maintainer's approval · risk tier: low (docs only) · why deferred: only the
maintainer can give it; the PR is where it is given · follow-up: the PR review · `expiry: when the 466 PR is merged or
closed` · `seen: 466`.

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_standard.py` — `.venv/bin/python -m pytest -q tests/test_wiki_standard.py tests/test_no_client_identifiers.py`.
**Regression guards:** `tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`, `tests/test_agent_chain_budget.py`, `tests/test_backlog_bookkeeping.py`.
Rollback: revert the branch. Porting: one repo. `SCOPE: M` holds.

## Phase 3 — execute

Main loop, in the worktree, at `20018ddd`. **Sweep.** Axis 1: the diff is a subset of the approved list (`git diff --name-only 338518e7`
names 12 files, every one in the change table; the two ceiling files were not needed — prunes paid for every addition:
PLAN 20,000 of 20,000, CONVENTION 7,229 of 7,230). `ruff check` and `ruff format --check` clean on the new test.
Axis 2: every change row implemented as approved. One finding while writing, folded in as a how-decision: 407's
`exclude` reader cuts each line at the first `#` (`code_atlas/records.py` `_excluded`), so a GitHub ticket's `id` is
its number alone (`123`, shown `#123`) and `tracker.key_pattern`'s first group is the id — otherwise a hidden GitHub key
would read as a comment and be served.

Ran at 338518e7 (pre-change)
```
$ .venv/bin/python -m pytest -q tests/test_wiki_standard.py   # base 338518e7 + the new test only
15 failed in 0.17s
```
