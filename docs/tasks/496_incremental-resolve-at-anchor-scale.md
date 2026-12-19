---
id: 496
slug: incremental-resolve-at-anchor-scale
title: "An incremental build on the PHP anchor spends ~540 s in resolve whatever the diff size"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: [488]
---

> Found by 488's X1 run (2026-12-19). [`design/review-change.md`](../design/review-change.md) puts the
> head side of every 0.15 child on the incremental build. On the PHP anchor that build takes over 11
> minutes, so the design's head side does not hold there until this is fixed.

## Goal

An incremental build's resolve time follows the size of the change, not the size of the graph. On
the PHP anchor a 10-file change resolves in seconds, not minutes.

## Why

- **X1, PHP anchor** (14,337 files, 185,901 nodes, 1,710,582 edges): the incremental build takes
  665.3 / 680.2 / 667.1 s for 10 / 50 / 100 files. Resolve accounts for 530.7 / 545.4 / 548.0 s of
  that, flat across the three sizes. Parse takes 66–84 s and meta about 26 s.
- **X1, Python/TS anchor** (1,264 files, 99,122 edges): 1.51 / 1.67 / 1.76 s. This repo: 4.4–43.9 s.
  The cost does not scale with the edge count alone. Something on the PHP path is global.
- The resolve is meant to be delta-scoped (096, `code_atlas/indexer.py:782`). It falls back to a
  full pass when the alias map moved during the parse, and its key set includes every bare method
  name the delta declares (`code_atlas/resolver.py:74`). Either could make it global. Neither is
  confirmed yet.
- 484's children 1, 3, 5, 6 and 7 all pay this cost per review. The CI per-PR bar (488 X3) is
  deferred until this lands.

## Scope / Deliverables

1. **Find out which path ran, on the anchor.** For a 10-file incremental: did `delta` stay set, or
   did the alias map move? How many keys does `delta_scope` produce, and how many unresolved edges
   do they select? Report counts only (R2.4).
2. Fix the cause the counts show. Analysis picks the approach. It never imports a repo's names or
   framework (R2).
3. Re-run `scripts/measure_review_change.py --root <anchor> --diffs 10,50,100` on the PHP anchor and
   replace its incremental rows in the design.

## Acceptance criteria

- On the PHP anchor, the resolve phase of a 10-file incremental is under 10% of today's 530.7 s.
  Bars set by the maintainer at X3 take precedence over this number.
- A delta build and a full build of the same tree give the same edge rows (R4.2, 096's invariant).
- A fixture shaped like the cause, found in step 1, proves the scoped path in CI without the anchor.

## Constraint

- `contract_version` stays 21. Store access stays in `store.py` (R1.4). No language branch in the
  core (R1.1). Comments are ≤ 3 lines (R7.5).
- Anchor data never leaves the anchor host. The ticket and design hold counts and timings only.
