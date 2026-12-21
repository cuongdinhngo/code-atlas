---
id: 503
slug: structural-protocol-implementers
title: "find_implementations lists the classes that satisfy a structural Protocol, labelled heuristic"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

> From Round 5 (Tiny Studio, PRs #317–#645, 2026-12-06..12-20).

## Goal

`find_implementations` on a `typing.Protocol` lists the classes that define every member the
Protocol declares, even when they do not name it as a base. Each such row is marked as a
structural match, not a declared one.

## Why

- **Round 5:** `find_implementations` answered `no_matches` in 15 of 15 calls across both phases.
  Tiny Studio's ports are structural Protocols, which is the standard PEP 544 usage.
  - **#534:** `StationClient` listed nothing; Grep was needed.
  - **#441:** `search_symbol("StationClient", kind=Class)` returned only `HttpStationClient`.
  - Also #324, #439, #595.
- **Today:** the adapter emits IMPLEMENTS only when a class names the Protocol or ABC as a base
  (`adapters/python/README.md`, Protocol row). A structural match needs other files' classes, so
  the adapter cannot decide it alone.

## Scope / Deliverables

1. Design gate: where the match runs.
   - Candidate: the adapter marks an Interface as structural (a contract field). The core matches
     member-name sets at resolve time for any language that sets it. TypeScript interfaces are
     structural too, so the rule is not Python-only (R1.1).
   - State the cost on the Python/TS anchor before choosing.
2. Matched rows carry HEURISTIC tier and a `structural` mark. Declared IMPLEMENTS stay as today.
3. A call on a Protocol-typed receiver reaches the structural implementers only if step 1 shows it
   is cheap. Otherwise split it out.

## Acceptance criteria

- Fixture: a Protocol with two methods, one class with both (not subclassing), one class with
  only one. `find_implementations` lists the first, structural, and not the second.
- A nominal subclass lists exactly as today.
- The contract change, if any, bumps `contract_version` and passes `tests/contract/` (R3).

## Constraint

- No `if language ==` in the core (R1.1). Store access in `store.py` (R1.4). Comments ≤ 3 lines.
