---
id: 473
slug: wiki-lint
title: "Wiki lint"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [471]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K7b** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K7b of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Lint on citations, verbatim quotes, excluded keys, `--retest A..B`, coverage.

## Acceptance criteria

Lint fails on an uncited unit, a quote not in its ticket, and an excluded key.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-04
- **Current phase:** analysis (Phase 1) — stopped at Gate 0 (`j = 3`)
- **Next action:** the maintainer answers W1–W3 below; then `autorun 473 --resume` re-captures the baseline and runs design
- **Blocked on:** PARK: want-decision | 3 open item(s) | at 2026-12-04T05:11Z
- Gate 2 status: not reached
- **KEY:** 473 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 473 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  The handover grants the branch push and the PR only; it hands no want-decision back, so each one parks.
- Branch `feat/473-wiki-lint`, local only, cut from `main@f8286eb1`, in a worktree. Contract `.mango/run-contract-473.txt`;
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far (for the Phase 5 ledger): refine exposure-checker (`challenger`) 63,951 subagent tokens as the host
  reports them; main loop unmeasured. Budget: call-ceiling unknown (no ledger history for this tier).

## Phase 0 — refine

`PREMISE: 6 reference(s) checked | 0 missing | 2 ambiguous (surfaced, not blocking)`
`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 19 unresolved surfaced | 3 want-decision asked | 16 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K7b, D1–D7), `code_atlas/`, `wiki_kit/`, R4.1,
R2.4 (`docs/ENGINEERING_RULES.md`). Ambiguous, surfaced: `--retest A..B` (named only in the epic and this ticket,
defined nowhere) and "coverage" (a prose noun; the epic's INVEST marks it "N: coverage bar"). To be created: the
`lint` command behind the `wiki_kit/cli.py` stub, its module, the proving test.

By handle: `a-named-value-in-the-ticket-is-the-bar` (457-C2) — the AC names three failures (uncited unit, quote not
in its ticket, excluded key); each needs its own failing fixture. `a-closed-vocabulary-is-checked-by-membership`
(421-C1) — tiers and the hidden-key set are closed sets read from `anchor.TIERS` and `exclusion`, never re-typed.

The exposure-checker (1 ticket-blind dispatch) raised nine items; each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | what lint reads | how | every file the kit wrote under `paths.knowledge_dir` — shards, records, pages, `capabilities.toml` (exclusion.md guarantee 4) |
| H2 | an uncited unit | how | a sentence or bullet of prose with no ticket link and no `path:line`; headings, front matter, fences, captions and the stale flag line are not prose (pages.md rule 1, "Stale pages") ⟵X1 |
| H3 | a quote check | how | a byte-exact substring of the ticket's `title`, `body` or a comment body; nothing normalised (schemas.md "Verbatim means this text"), for page quotes and fragment `quote` |
| H4 | finding an excluded key | how | exact id on token boundaries, GitHub ids as `#123`, a fragment `6/2` as ticket `6`; inside another ticket's quote too (exclusion.md "A match is exact", guarantee 4) |
| H5 | fragment checks | how | quote in its ticket, `anchors` ⊆ the ticket's anchor line, ticket not tier D and not excluded (schemas.md "Lint (473) fails a fragment …") |
| H6 | a citation below `pages.min_tier` | how | fails (pages.md "Tiers and exclusion on a page") |
| H7 | missing hidden-keys file | how | exit 6, nothing read (exclusion.md guarantee 1; `wiki_kit/exclusion.py`) |
| H8 | what lint writes | how | nothing; the verdict is the exit status (README "Who writes what") |
| H9 | "whose fragment backs it" | how | a kept fragment of that ticket whose `module` is the page's module exists; the claim's meaning is not checked (pages.md rule 1; schemas.md fragment `module`) ⟵X2 |
| H10 | a valid `path:line` | how | parsed with stale's citation pattern (`wiki_kit/stale.py` `_CITE`), one parser (R1.8) ⟵X3 |
| H11 | exit code and output | how | the next free exit code after the ones in use; one line per finding, `file:line rule`; an excluded key is reported without the key (exclusion.md guarantee 2, "no log line") ⟵X4 |
| H12 | which checks apply to which file kind | how | key scan on every file; quote/anchor/tier on fragments; citation/quote/tier on pages (schemas.md, pages.md, exclusion.md 4) ⟵X6 |
| H13 | front matter | how | lint enforces the rules marked **lint** only (pages.md intro); a page without front matter already fails `stale` (exit 8) ⟵X7 |
| H14 | tier letter / "named, not linked" | how | only the marked part — a citation below `min_tier` — fails (pages.md intro) ⟵X8 |
| H15 | fixtures | how | synthetic only (D7, R2.4) |
| H16 | no model | how | lint is deterministic code in `wiki_kit/` (R4.1, D1) |
| W1 | **coverage**: what lint measures and what bar fails it | want — **unresolved** | the acceptance bar; the epic leaves it open ("N: coverage bar"). Asked below |
| W2 | **`--retest A..B`**: what it re-tests, and lint's scope without it | want — **unresolved** | defined nowhere in the standard; a new design choice ⟵X9. Asked below |
| W3 | **code blocks and generated lists** (pages.md rules 3 and 4): checked in 473, and with what | want — **unresolved** | the epic's INVEST says lint "needs only records + exclusion", pages.md says lint checks code against the file at `revision` and re-runs graph lists; no caption format exists yet ⟵X5 |

### Open questions for the maintainer (verbatim, each needs one pick)

1. **W1 — coverage.** What should lint's "coverage" report, and when should it fail? Options: (a) report only — the
   share of tickets at or above `pages.min_tier` that some page cites, never failing; (b) the same share with a
   minimum in `wiki.config.json` that fails lint below it; (c) per module — every module with a kept fragment has a
   page; (d) something else.
2. **W2 — `--retest A..B`.** What should `lint --retest A..B` do? Options: (a) re-check only the pages whose cited
   files or symbols changed between commits A and B; (b) re-run the code-block and graph-list checks at B instead of
   each page's `revision`; (c) drop it from 473 (record the removal in the epic); (d) something else.
3. **W3 — code blocks and graph lists.** Should 473 check pages.md rules 3 (code equals the file at `revision`, via
   git) and 4 (a graph list re-runs the same, via the graph)? Options: (a) both now, defining the list caption format
   here; (b) rule 3 now, rule 4 with 477 when compile defines the caption; (c) neither now — lint stays on records,
   shards and exclusion as the INVEST says, and the epic is amended.

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=5 G=1 AC=3`
`CLARIFICATION: 19 raised | 16 self-resolved (cited) | 3 for human decision`
`TRACK: backend — 0/0 touched files under UI paths`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K7b of the domain wiki kit, as the epic's step table states it" | K7b's row in 465 | ✅ |
| R1 | Scope | "Lint on citations" | H2, H6, H9, H10 | ✅ |
| R2 | Scope | "verbatim quotes" | H3, H5 | ✅ |
| R3 | Scope | "excluded keys" | H4, H7 | ✅ |
| R4 | Scope | "`--retest A..B`" | W2 — open | ⛔ Gate 0 |
| R5 | Scope | "coverage" | W1 — open | ⛔ Gate 0 |
| AC1 | AC | "Lint fails on an uncited unit" | H2; exit code H11 | ✅ falsifiable |
| AC2 | AC | "a quote not in its ticket" | H3 | ✅ falsifiable |
| AC3 | AC | "and an excluded key" | H4 | ✅ falsifiable |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new module | ✅ |
| C2 | Constraint | "no tracker write" | lint reads files only (H8) | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic fixtures (H15) | ✅ |

**Stopped at Gate 0.** `j = 3`: W1–W3 are want-decisions with no answer available in an unattended run, and the
handover grant hands none back. Gate 1 (baseline, rule sections, scope, tier) and design wait for the answers.
`check_lines.py --phase analysis` exits 2 (`RULE SECTIONS` MISSING): expected, Gate 1 was not attempted.

No baseline recorded. A run of the ten wiki and bookkeeping test files on this native-Windows host at `f8286eb1` gave
`25 failed, 513 passed, 28 errors`. That is the POSIX-only limit AGENTS.md names, not a regression, and it does not
count as a baseline. Resume captures it on a POSIX host (WSL2 or `scripts/docker-test.sh`).
