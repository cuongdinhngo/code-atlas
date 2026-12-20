---
id: 498
slug: incremental-dependents-fan-out
title: "A pull-shaped incremental re-parses only the dependents a change can move"
phase: 2
milestone: Sensor
status: todo
depends_on: [496]
---

> Split from [496](496_incremental-resolve-at-anchor-scale.md) (cause 2). 496 removed the fixed resolve
> floor; this ticket is the part of a pull-shaped incremental that grows with the graph, not the diff.

## Goal

The time of an incremental after a `git pull` follows the files the pull changed and the files whose
rows those changes can move. It does not follow every file that merely names a changed file's qnames.

## Why

**496 step 1, PHP anchor (2026-12-19), `profile_incremental` with a spy:**

| Scenario | Files named | Files re-parsed | Keys in the delta | Siblings | Resolve |
|---|---|---|---|---|---|
| one_edit | 1 | 2 | 7 | 0 | 212.6 s (the floor 496 removed) |
| pull_shaped (10) | 10 | 1,698 | 48,055 | 239,996 | 540.9 s |

- **The fan-out is the dependents rule** (`code_atlas/indexer.py`, `file_paths_targeting` in the
  reconcile phase). Every file with an edge whose target is a qname in a changed file is re-parsed.
  Ten touched files pulled 1,688 dependents into the parse, and their keys into the resolve.
- **After 496 (2026-12-20):** pull_shaped(10) still re-parses 1,697 files: parse 83.7 s, resolve
  144.6 s of 277.7 s wall. X1 at 10/50/100 files: 288.3 / 290.5 / 267.9 s.
- **The 10 files were the first 10 by path, not a real pull.** Step 1 below replays real PRs.

## Step 1 — real diffs (2026-12-20)

**PHP anchor:** the 20 most recent merged PRs whose body carries code-atlas feedback (not every
developer uses code-atlas), each replayed as one incremental from its parent commit.

| | Median | p90 | Max |
|---|---|---|---|
| Files re-parsed | 179 | 185 | 203 |
| Re-parsed / named | 36.4 | 61.3 | 89.0 |
| Resolve | 67.8 s | 90.1 s | 92.2 s |
| Wall | 149.7 s | 176.0 s | 181.6 s |

- **The fan-out is real:** 14 of 20 PRs re-parse more than 10× the files they name. 13 PRs re-parse
  180–203 files: parse 32–38 s, resolve 67–92 s, wall 149–182 s.
- **Without fan-out a PR still costs 72–83 s:** the 7 PRs that re-parse 2–25 files spend 23.6–30.5 s
  in `meta` and 27–35 s in resolve. That floor is [499](499_incremental-fixed-cost.md), not this ticket.
- Two PRs re-parse 117–119 files in 1–2 s of parse: light dependents.
- **Python/TS anchor:** unmeasured. Step 2 proceeds on the PHP numbers.

## Scope / Deliverables

1. Measure first. On both anchors, replay the last 20 merged PRs as incrementals and record per PR:
   files named, dependents re-parsed, keys, resolve and wall time. Counts only (R2.4).
2. If the fan-out dominates on real diffs: re-parse a dependent only when a qname it targets was
   removed, renamed or re-signed. A body-only edit keeps every qname, so it moves no dependent's rows.
   `symbol_changes` already classifies such changes.
3. Re-measure on both anchors and update `docs/design/review-change.md`'s incremental rows.

## Acceptance criteria

- A body-only edit to a file that 1,000 files depend on re-parses that file alone. An edit that renames
  a qname re-parses its dependents, as it does today.
- A delta build and a full build of the same tree give the same edge rows (R4.2), with fixtures for
  rename, removal, re-signature and a body-only edit.
- Step 1's numbers are recorded in this ticket before step 2 starts. If real diffs show no fan-out,
  the ticket closes on the measurement alone.

## Constraint

- `contract_version` stays 21. Store access stays in `store.py` (R1.4). No language branch (R1.1).
- Anchor data never leaves the anchor host: counts and timings only.
