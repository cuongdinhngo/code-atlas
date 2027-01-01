---
id: 546
slug: curated-state-beside
title: A curated line shows its state wherever it is printed
phase: 2
milestone: "Wiki kit"
status: in-progress
depends_on: [542, 547]
---

## Goal

A curated line shows whether its code changed since it was checked, in every place that prints it.

## Finding

Reported by the maintainer with 0.16.0: `before-change` prints curated lines without their state. After the method behind a
line changed, its output is identical to the output before the change.

## Scope / Deliverables

- `before-change` and `brief --on` show the same marks as `rules --on`: "changed" when the code changed, "not compared" when it
  could not be compared.
- The tools `impact`, `read_symbol` and `find_references` show the same state in the field `curated`.

## Acceptance criteria

- After the method behind a line changed, `before-change` and `brief --on` differ from before and carry the mark of `rules --on`.
- A line that could not be compared says so in both commands and in the three tools.
- The three tools name the line whose method or SQL object changed, also from a linked worktree.
- Lines past the first three are not left out of the state.
- A test for each fails on the base.

## Constraint

- The core holds no language branch (R1.1). Where it cannot tell, it says "not compared"; it never says "unchanged" by guess.
- A repo without a curated wiki, or code without a line, gets the answer it always got.
- Made-up data only in the repository.
