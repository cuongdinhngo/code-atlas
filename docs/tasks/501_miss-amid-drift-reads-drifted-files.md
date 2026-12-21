---
id: 501
slug: miss-amid-drift-reads-drifted-files
title: "A miss while the index is behind searches the drifted files before it answers index_behind"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

> From Round 5 (Tiny Studio, PRs #317–#645, 2026-12-06..12-20).

## Goal

When a name is not in the built graph and indexed files have drifted, the tool parses the drifted
files on demand and answers from them. It labels those rows as read from the working tree.
`index_behind` with no rows remains only for a drift the tool cannot read.

## Why

- **Round 5 phase 2:** 49 `index_behind` answers out of 1,158 code-atlas calls: `search_symbol` 43,
  `find_callers` 5, `find_references` 1. Phase 1 had 26. That is about one call in 24.
- 68 phase-2 PRs (theme A) name the index being behind. **#538:**
  `search_symbol("retry", path_prefix="station")` came back empty, so the agent grepped.
  **#606:** `formatTime` came back `index_behind` in a small file.
- **Today (to re-verify at kick-off):**
  - a miss with drift and no checkable subject becomes `index_behind` + `last_commit`
    (`code_atlas/tools/freshness.py:202`, `search_symbol.py:641`);
  - drifted rows that did match are already answered and flagged (`search_symbol.py:595`);
  - the worktree overlay already parses changed files per call without storing them
    (`code_atlas/overlay.py:45`).

## Scope / Deliverables

1. Measure, from the step-3 fixtures and the PHP anchor: how many files drift in a typical
   `index_behind` miss, and what parsing them costs.
2. On a miss amid drift, parse the drifted indexed files (git diff since `last_commit`, plus
   untracked files) within a stated budget and search their nodes. Reuse the overlay's parse path;
   do not build a second one.
3. Rows from those files carry the overlay's label and the HEURISTIC tier. Over budget, the answer
   stays `index_behind` and says how many files it did not read.

## Acceptance criteria

- Fixture: build, then add a function to an indexed file and leave more files drifted than the
  subject check repairs. `search_symbol` for the new name returns it, labelled.
- Over budget: `index_behind` with the unread-file count, as today plus one field.
- Same input, same rows (R4.2). Nothing is written to `graph.db`.
- Phase-2-style transcripts show `index_behind` below 1% of calls (measured in Round 7).

## Constraint

- Store access stays in `store.py` (R1.4). No language branch (R1.1). Comments ≤ 3 lines (R7.5).
