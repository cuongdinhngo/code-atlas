---
id: 499
slug: incremental-fixed-cost
title: "A small-PR incremental costs what the PR changed, not a fixed ~72 s"
phase: 2
milestone: Sensor
status: done
depends_on: [496]
---

> Split from the step-1 replay of [498](498_incremental-dependents-fan-out.md) (2026-12-20). 498 owns the
> dependents fan-out; this ticket owns what an incremental costs when there is no fan-out at all.

## Goal

An incremental for a PR that re-parses a handful of files takes seconds on the PHP anchor, not ~72 s.

## Why

**498 step 1, PHP anchor (2026-12-20): 20 merged PRs replayed as incrementals.** In the 7 PRs that
re-parse 2–25 files, so with no fan-out:

| Phase | Time |
|---|---|
| `meta` | 23.6–30.5 s |
| resolve | 27–35 s |
| wall | 72–83 s |

- **`meta` costs 19–26 s in every 496 scenario, noop included**, and 23.6–30.5 s on every replayed PR.
  It is the largest cost that does not depend on the diff.
- **Resolve is 27–35 s for a 2-file PR**, against 5.2 s for 496's 1-file `.js` edit. Not explained yet.
  Two readings to test: PHP files carry many more keys per file, or the PR adds or removes a file, so
  `delta_scope(files_fixed=False)` drops the path-kind scoping 496 added.

## Closed by 511 (2026-12-25)

[511](511_subtype-guess-cap.md) removed 509,000 wrong edges, and the fixed cost went with them. Same 20 PRs:

| | Bar | Measured |
|---|---|---|
| Wall, the 19 PRs that re-parse ≤ 25 files | ≤ 30 s | median 22.0 s, max 28.3 s |
| `meta`, any replayed PR | ≤ 5 s (noop) | median 4.0 s, max 5.0 s |
| Wall, noop | — | about 8 s |

Step 1's profile was not run: the bar was met before step 2 needed one. No code changed under this ticket, so
498's delta-equals-full fixtures still cover the second criterion.

## Scope / Deliverables

1. Profile `meta` on the PHP anchor: which statements run, rows read, time each. Profile resolve on one
   no-fan-out replayed PR: keys in the delta, rows selected per kind, `files_fixed`.
2. Fix what step 1 shows. `meta` work that does not depend on the delta runs only when its input
   changed.
3. Re-measure the 7 no-fan-out PRs and update `docs/design/review-change.md`'s incremental rows.

## Acceptance criteria

- On the PHP anchor, a replayed PR that re-parses ≤ 25 files completes in ≤ 30 s wall, measured by the
  498 replay driver. A noop incremental's `meta` is ≤ 5 s.
- A delta build and a full build of the same tree give the same rows (R4.2).
- Step 1's profile is recorded in this ticket before step 2 starts.

## Constraint

- `contract_version` stays 21. Store access stays in `store.py` (R1.4). No language branch (R1.1).
- Anchor data never leaves the anchor host: counts and timings only.
