---
id: 488
slug: review-change-design
title: "Design spike: where review_change gets RESOLVED facts for base and head, measured on the anchor"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: [485]
---

## Goal

A measured design for `review_change(base, head)` that answers at RESOLVED without building two
databases. The 0.15 children of 484 are numbered from it.

## Why

A removed symbol's callers live only in the base graph, and the changed callers live only in head.
Today a worktree either builds its own DB (~83 s on the anchor) or uses the 389 overlay, which is
HEURISTIC-only and capped at 25 files, and a HEURISTIC fact is never a finding. The RESOLVED overlay
is planned for 0.17, which is too late for 0.15.

## Scope / Deliverables

Design doc only; no product code.

Proposed direction, to test:
- **Base = a snapshot.** Extend `code-atlas-symbols/1` (`symbol_changes.py`, 384) to `/2` by
  adding each symbol's RESOLVED callers. Export it from the main index, which 451's hooks keep fresh.
- **Head = the live index** after an incremental build. In CI, that is the cached base DB plus an
  incremental build. The 389 overlay is a fallback, and anything from it is reported as `not_seen`.
- **A removed symbol:** each base caller that still exists in head, outside the diff, is a RESOLVED
  finding.

Measure on the anchor and on one pinned sample:
- snapshot export time and size;
- `compare` time for a 10-file diff;
- the incremental time for diffs of 10, 50 and 100 files (the reviewer's head cost);
- the `graph.db` size, raw and compressed, and its cache-restore time on a hosted runner. These
  feed the CI feasibility gate in 484.

Decide 🧑: does the JSON schema take its own version, or ride `contract_version`?

## Acceptance criteria

- The design names the base and head source for each of the 0.15 children listed in 484, with the
  measured numbers and the host that took them.
- The rejected alternatives (two DBs, overlay-only, waiting for 0.17) each have a measured or cited
  reason.
- The maintainer sets the 10-file time bar, and the CI per-PR p90 bar, from these numbers (484, Q5).
- The design says how the result's stamp (merge-base SHA, head SHA, `contract_version`) lets a
  second reviewer reproduce the author's run, and where `--verify-claims` is reused.

## Constraint

- R1.1: the design has no language branch. R1.4: only `store.py` touches SQLite.
- A snapshot format change is not a contract change. If the design needs one anyway, it says so,
  and R3 applies.
