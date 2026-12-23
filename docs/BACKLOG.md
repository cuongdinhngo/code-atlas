# Backlog — code-atlas

Task tracker for **phase 2**. One file per task in [`docs/tasks/`](tasks/) (`NNN_slug.md`). Source of
truth for scope is [`PLAN.md`](PLAN.md); the durable decision log is
[PLAN §19](PLAN.md#19-project-context--decision-log) and per-task lessons are in
[`LESSONS.md`](LESSONS.md). This file tracks *what is open*; each ticket's cost is one row in
[`TOKEN_LEDGER.md`](TOKEN_LEDGER.md) (R7.2) — narrative rationale lives in those three.

**Phase 1 — the pre-public build, tasks 001–342 — closed 2026-09-27.** What it delivered is
[PLAN §15](PLAN.md#15-milestones--what-phase-1-delivered). Its done task files, token ledger and
lessons were archived out of the repo, so a task number cited in these docs may have no file here;
the five open tasks below carried over, and new tasks continue from **352**. What stays is what you
read to choose the next ticket: the finding, not the slug.

**Status legend:** `todo` · `in-progress` · `blocked` · `deferred` · `done`

## Open work — Pillar 1 · Graph

Resolved relationships for the agent, and the honesty of the payload that carries them
([PLAN §1](PLAN.md#1-goals--non-goals)).

| # | Task | Theme | Status | Depends on |
|---|---|---|---|---|
| 098 | [Should the graph hold "this file is a copy/port of that one"? — evidence-gated](tasks/098_correspondence-relation-seam.md) | Coverage | deferred | 030, 011, 003 |
| 141 | ["Can this module be split out?" — the cut edges and the cycles that block it — evidence-gated](tasks/141_extractability-cut-edges-and-the-cycles-that-block-it.md) | Coverage | deferred | 120, 087, 140 |
| 380 | [BM25 column weights — evidence-gated](tasks/380_search-bm25-column-weights.md) | Retrieval | deferred | 180 |

## Open work — 0.11 Verify & Compute

Is what an agent was told still true; exact answers over the graph. 442's day-7 result decides.

| # | Task | Theme | Status | Depends on |
|---|---|---|---|---|
| 442 | [0.11 validation: 7-day control vs treatment](tasks/442_validation-0-11.md) | Validate | todo | 437–446, 464 |

## Open work — Domain wiki kit (epic 465)

A cited domain wiki from tracker + graph; K1–K11 (466–478) landed, the pilot is next.

| # | Task | Theme | Status | Depends on |
|---|---|---|---|---|
| 465 | [Epic: domain wiki kit](tasks/465_domain-wiki-kit.md) | Wiki | in-progress | 466–480 |
| 479 | [K12 pilot](tasks/479_wiki-pilot.md) | Wiki | todo | 478 |
| 480 | [K13 human check](tasks/480_wiki-human-check.md) | Wiki | todo | 479 |

## Open work — Verification & field gaps (epic 483)

Landed: M0, A1, A4, E1 (489–491, 495). 500–505: Round 5 (the Python/TS anchor); 501–505 are
merged, their anchor re-counts are left.

| # | Task | Theme | Status | Depends on |
|---|---|---|---|---|
| 483 | [Epic: shadow-diff the graph, close the field gaps, measure each step](tasks/483_verification-and-field-gaps.md) | Verify | in-progress | — |
| 463 | [Near-duplicate bodies — evidence-gated](tasks/463_near-duplicate-bodies.md) | Coverage | deferred | 098 |
| 497 | [The product guard reads a search inside a compound command; one counter defines "the next call"](tasks/497_guard-refuses-compound-search.md) | Verify | todo | 491 |
| 500 | [Worktree query never answered from another branch](tasks/500_worktree-never-answers-another-ref.md) | Verify | todo | 483 |
| 501 | [Miss while behind reads the drifted files](tasks/501_miss-amid-drift-reads-drifted-files.md) | Verify | in-progress | 483 |
| 502 | [Python `mod.f()` call links](tasks/502_python-module-attribute-calls.md) | Coverage | in-progress | 483 |
| 503 | [Structural Protocol implementers](tasks/503_structural-protocol-implementers.md) | Coverage | in-progress | 483 |
| 504 | [Jinja adapter](tasks/504_jinja-template-adapter.md) | Coverage | in-progress | 483 |
| 505 | [verify_refs: history and runtime rows](tasks/505_verify-refs-checked-items-and-runtime-names.md) | Verify | in-progress | 483 |
| 506 | [Structural receiver calls](tasks/506_structural-receiver-calls.md) | Coverage | todo | 503 |
| 507 | [TS structural interfaces](tasks/507_ts-structural-interfaces.md) | Coverage | todo | 503 |

## Open work — Factory sensor 2027 (epic 484)

A change in, a resolved verdict out, at PR review (author, then reviewer); CI deferred. 0.15 children 1–3 landed (492–494).

| # | Task | Theme | Status | Depends on |
|---|---|---|---|---|
| 484 | [Epic: the factory's structural sensor](tasks/484_factory-structural-sensor.md) | Sensor | in-progress | 485–489 |
| 498 | [A pull-shaped incremental re-parses only the dependents a change can move](tasks/498_incremental-dependents-fan-out.md) — the rule is fixed; the anchor re-run is left | Sensor | in-progress | 496 |
| 499 | [A small-PR incremental costs what the PR changed, not a fixed ~72 s](tasks/499_incremental-fixed-cost.md) | Sensor | todo | 496 |

## Waiting on the anchors

Run on an anchor host; each ticket holds the steps (2026-12-19).

- **498** — re-run step 1's 20-PR replay on both anchors; the re-parsed-file counts close it.
- **501–505** — each ticket's post-merge re-count: 501 on the PHP anchor, then Round 7; the rest on Python/TS.
- **488 X3** — the maintainer's two bars; 496 landed and X1 re-ran on the PHP anchor (2026-12-20): 10-file head 288 s, pending 498.
- **442 Day 0** — waits on both tools served on the anchor.
- **497 step 3** — swap each anchor's own guard for the product guard, re-count Round 6 (491's kick-off is in 497). **490's behaviour row** — the next scorecard's wrong-name errors.
- **258** — AC1 and AC5 at anchor scale decide build-time ranking.
- **410** — the column questions wait for a contract-19+ rebuild (E1).

## Open work — Trust (security)

None open: 419–431 landed against [`SECURITY_STANDARD.md`](SECURITY_STANDARD.md); 433 refused PyPI.

## Open work — Pillar 2 · Onboarding

The rendering of what the code actually is, for a human supervising an agent or presenting the
project ([PLAN §1](PLAN.md#1-goals--non-goals)). Same graph, no second pipeline.
M10–M12 have all landed; their decisions live in
[PLAN §19](PLAN.md#19-project-context--decision-log) and `benchmarks/`.

*Nothing open.*

**What still governs open work:** the surface has **26 tools** (`main.TOOL_NAMES`), count-pinned by
tests.
- **Every `deferred` ticket holds its own gate** — 098 and 141 each state theirs, and 141 is at
  n = 0; do not queue one without reading it. Auto *reading orders* stay unscheduled
  ([121](benchmarks/121_onboarding-question-class.md)).

## More languages (§19 pivot, 2026-08-04)

**Only C#/.NET is left**; which ticket carried which tier is
[`ADAPTER_PLAYBOOK.md`](ADAPTER_PLAYBOOK.md) §1. It stays deferred (2026-08-04, §19).

| # | Task | Milestone | Status | Depends on |
|---|---|---|---|---|
| 021 | [C#/.NET adapter](tasks/021_csharp-adapter.md) | M9 | deferred | 019 |
| 026 | [Inverse Docker path rebase (adapter #2)](tasks/026_docker-inverse-path-rebase.md) | M7 | deferred | 008, 019 |

## Follow-ups (not yet ticketed)

One line each, with the pointer that holds the detail. Nothing here is scheduled.

- **PSR-4 / autoload-aware include resolution**, with PSR-0 duplicate-name disambiguation — 042.
- **Tokens-to-answer measures cost, not information** — 046 moved the ratio 0.02 % while doubling the distinct answers. Wants a second axis before it judges a retrieval change.
- **A PHP property is referenced only by a static fetch naming its declaring class** — `$this->x`, `$obj->x` and `self::$x` on an inherited property emit no edge onto it, so `find_references` on it can still answer a confident zero — 336.
- **A separator-normalised `read_symbol` hit ignores `path_prefix`** — `\Foo\bar` re-read as `Foo::bar` returns the body from a file the filter excluded; `find_references`' prefix zero names no `path_excluded` either — 339.
- **Two field reports 365 did not reproduce** — `read_symbol` on a table answered `subject_ambiguous`
  mid-rebuild, and `find_references` answered `index_stale` during a full rebuild, whose shadowed
  live DB still repairs in 365's tests — 365.
- **`read_symbol`'s held-index parse starts every configured adapter** — a stored suffix→adapter
  map would start one; AC2's 1 s bar is proven on PHP alone — 365.
- **PHP members are case-insensitive, the resolver is not** (`validate()` onto `Validate()` stays
  unlinked — a fixture cause, not matched to the field) — 362.
- **A Python `def` nested in a method is emitted as a class Method**, sharing a member's qname — 367.
- **Onboarding's module facts do not order or count a `View`** (`module_facts._KIND_ORDER`), so a
  view-only SQL module summarises as empty — 402.
- **The consumer brief names no contract-change occasion** — its first occasion is a rename; a widened
  return contract under the same name is the field 16–30 miss (probe O6) — 200.
- **A column read under `MERGE … USING` or `UPDATE … FROM` is not credited** — 410.
- **`impact` walks no `READS`/`WRITES`**, so a table's blast radius is its seed alone; its readers and
  writers are `find_references`' answer — 414.
- **A PHP-anchor pull-shaped incremental moved +124 edges with no file added or removed**; not compared with a full build (R4.2) — 496.
- **The PreCompact state line reaches no one** — Claude Code adds no PreCompact stdout to context and
  discards its `systemMessage` (`hooks.md`, read 2026-10-10); the hook still runs there — 381.

## Conventions
- Keep an **open** task's `status` in this table **and** in its frontmatter in sync.
- New task: next free `NNN`, add file + a row here. Record cross-task deps in `depends_on`.
- **A task reaching `done` gets its spend row in [`TOKEN_LEDGER.md`](TOKEN_LEDGER.md) (R7.2) and its
  row here is removed in the same commit** — the ledger row carries it from then on.
- Landed narrative belongs in [PLAN §19](PLAN.md#19-project-context--decision-log) or
  [`LESSONS.md`](LESSONS.md), not here; a ticketed follow-up leaves the
  [Follow-ups](#follow-ups-not-yet-ticketed) list. This is R7.6, with a ceiling in
  `tests/test_doc_size_budget.py`.
