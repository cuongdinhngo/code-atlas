---
id: 511
slug: subtype-guess-cap
title: "A call that too many subtypes could answer stays one unlinked claim"
phase: 2
milestone: Sensor
status: done
depends_on: [137]
---

## Problem

A call on a type whose own body and ancestors do not declare the member is linked to the subtypes that do
(137, `_resolve_subtypes`). `_MAX_SUBTYPES` (64) stops the walk down the tree, but it is checked once per
type and not per child. An unindexed base class with 190 direct subtypes therefore yields 190 candidates.

**PHP anchor (2026-12-25), counts only:** the test suite calls `parent::setUp()` and `parent::tearDown()`
on a vendor base class that is not indexed. Each call was linked to every test class in the repo:

| | Call sites | Edges |
|---|---|---|
| `tearDown` | 171 | 335,160 |
| `setUp` | 92 | 174,432 |
| All linked `HEURISTIC` `CALLS` | — | 549,317 |

Those two names are 93% of the guesses. Every one is wrong: `parent::` never reaches a sibling. They also
explain what 498 left over. A pull that touches one test class re-parses about 180 files, because each of
them holds an edge onto that class.

## Fix

- A call that more than `_MAX_SUBTYPES` distinct subtypes could answer is not linked. It stays one row with
  the qualified name the call earned (136). The cap counts the subtypes that declare the member, so a wide
  type with two overriders still links to both.
- `find_callers` and `find_references` on such a subtype answer `relationship_not_modelled`, not
  `no_matches`: an empty answer now also looks for unlinked calls that name the member on an ancestor.

## Acceptance

- AC1: 65 declaring subtypes leave one unlinked row; 64 link all 64.
- AC2: 192 subtypes with 2 declaring link those 2.
- AC3: a capped subtype never gets a plain `no_matches`; a method no unlinked call names still does.
- AC4: measured on the PHP anchor by a full build and 498's 20-PR replay.

## Measured

**PHP anchor, 2026-12-25.** One full build before and after, on the same commit; then 498's 20 merged PRs
replayed again, each as one incremental from its parent.

| | Before | After |
|---|---|---|
| Linked `HEURISTIC` `CALLS` | 549,317 | 40,937 |
| Linked `RESOLVED` `CALLS` | 190,063 | 190,430 |
| All edges | 1,711,623 | 1,204,169 |
| `graph.db` | 1,699 MB | 922 MB |
| Files re-parsed per PR, median · max | 175 · 203 | 4 · 28 |
| Wall per PR, median · max | 66.8 s · 162.5 s | 22.1 s · 28.3 s |
| PRs that re-parse > 10 × the files they name | 12 of 20 | 1 of 20 |

`READS`, `WRITES` and `DELETES` counts are identical. The "before" graph had taken 20 incrementals since its
full build, which explains the small `RESOLVED` difference. Other work ran on the host during part of the
"before" replay, so its wall times are an upper bound; the file counts are not affected.

**Pinned public samples (P8):** `cross_repo_validate.py` with and without the cap, all 12 samples: every count
is identical, so no floor moves. None of them holds a type with that many declaring subtypes.
