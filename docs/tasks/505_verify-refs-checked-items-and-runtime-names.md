---
id: 505
slug: verify-refs-checked-items-and-runtime-names
title: "verify_refs: a checked task line is history, and a dotted name the code holds as a string is runtime"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

> From Round 5 (Tiny Studio, PRs #317–#645, 2026-12-06..12-20).

## Goal

A milestone pass with `verify_refs` shows only rows someone can fix. Names on a checked
Markdown task line (`- [x] …`) are reported as history and not counted. Dotted names that the code
holds only as string literals (event names, JSON keys) are reported as runtime names, not as gone
symbols.

## Why

- **Round 5:** 13 phase-1 and 30 phase-2 PRs report `verify_refs` noise.
  - **#416:** most of the 50 rows were history in DONE items.
  - **#643:** `step.end`, `params.account_id` and `channels.list` were listed as gone symbols.
  - `step.end` alone is named in 28 PRs. Also #150, #170, #475, #616.
- **Today:** the doc classes are `instruction`, `memory`, `reference` and `archive`
  (`code_atlas/tools/verify_refs.py:21`). `archive` is reported but never counted
  (`code_atlas/doc_refs.py:54`). A checked task line has no class of its own.

## Scope / Deliverables

1. Re-verify at kick-off:
   - how a path becomes `archive`, and whether Tiny Studio's archive folder already lands there;
   - for #643's rows, whether they are `strong`.
2. A Markdown task-list item marked done (GFM `- [x]`) puts its refs in a history bucket that is
   reported and not counted, like `archive`.
3. A dotted code span whose head is not an indexed symbol, but that appears as a string literal in
   indexed code, gets state `runtime` (weak) instead of `gone`. Decide where the literal lookup
   comes from (the index, or a bounded read).
4. `offset` for paging past the first page of rows.

## Acceptance criteria

- Fixture doc: a `- [x]` line and a `- [ ]` line naming the same gone symbol. Only the open line
  counts.
- Fixture code holding `"step.end"` as a string: the doc's `step.end` is `runtime`, not `gone`.
- The same input gives the same export (R4.2). A new state is added to the `State` literal and the
  docs in one change.

## Constraint

- Markdown task-list syntax is a standard (GFM). No repo path is hard-coded (R2). Comments ≤ 3 lines.
