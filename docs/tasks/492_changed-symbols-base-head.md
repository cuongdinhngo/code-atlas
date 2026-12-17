---
id: 492
slug: changed-symbols-base-head
title: "0.15 child 1: the symbols a change touched, base..head, from a /2 snapshot and the live index"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: [488]
---

> Child 1 of epic [484](484_factory-structural-sensor.md)'s 0.15 step. Where base and head are read
> is decided in [`design/review-change.md`](../design/review-change.md) (488); this ticket builds it.

## Goal

Given a merge-base snapshot and an index at head, list every symbol the change added, removed,
moved, or changed in signature or body. Each removed or changed symbol carries the RESOLVED callers it
had at base, so child 2 can judge them without a second index.

## Why

- No tool takes a change today (484 *Why*). `compare` (384) judges symbols the caller names, by
  qname or path; nothing derives the subject from `base..head`.
- Child 2 (callers outside the diff) needs the base's callers. The base index is gone once the
  head is built, so they must ride in the snapshot. That is format `code-atlas-symbols/2` (488).

## Scope / Deliverables

1. Snapshot format `code-atlas-symbols/2`: `/1` plus, per symbol, its RESOLVED callers at base.
   Read with one batched `edges_by_targets(…, RESOLVED)` call per 500 symbols, through `GraphStore`.
   No store change (R1.4).
2. `/1` snapshots still read; a `/1` base gives no callers, and says so. It never answers
   "no callers".
3. The changed-symbol set for `base..head`: the files git reports changed between the snapshot's
   `rev` and the index's `last_commit`, judged by `compare`. A file edited since the build stays
   `unknown` (384's `drifted` rule).
4. Expose it where `compare` already is (`code-atlas query`), without a new MCP tool. The tool is
   child 5.

## Acceptance criteria

- A fixture repo with two commits gives the expected added / removed / moved / signature / body
  rows, and the same rows on a second run (R4.2).
- A removed symbol with a RESOLVED caller at base lists that caller. A HEURISTIC-only caller is not
  listed as resolved.
- `/1` round-trips unchanged; `/2` export time on this repo stays within 2× the design's 0.76 s.

## Constraint

- `contract_version` stays 21: a snapshot format is not the adapter contract (488 *The stamp*).
- No language branch (R1.1); comments ≤ 3 lines (R7.5).
- Anchor timings are 488 X1's, not this ticket's.
