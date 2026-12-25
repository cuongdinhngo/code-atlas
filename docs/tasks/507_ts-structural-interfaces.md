---
id: 507
slug: ts-structural-interfaces
title: "TypeScript interfaces carry the structural mark, so find_implementations lists their shape matches"
phase: 2
milestone: Verification
status: deferred
depends_on: [503]
---

> **Deferred 2026-12-25 ([510](510_agent-support-direction.md)).** Gate: a field report names a missing TypeScript shape match.

> Split from 503 (the maintainer's W3 answer, 2026-12-21).

## Goal

The TypeScript adapter sets `extra.structural` on an `interface`, so `find_implementations` lists
the classes whose members cover it without an `implements` clause, as 503 does for Python.

## Why

- TypeScript checks interfaces by shape (the handbook's "structural typing"); 503 landed the
  core match and turned it on for Python `Protocol` only.
- Every TS interface would gain rows, so the cost and the noise need the anchor first:
  `scripts/structural_match_cost.py <graph.db> --all-interfaces` prints the what-if.

## Scope / Deliverables

1. Measure the what-if on the TS anchor; state counts and seconds.
2. The TS adapter marks `interface` declarations (not `type` aliases unless the design gate says so).
3. Conformance fixture and the adapter README row.

## Acceptance criteria

- Fixture: an interface with two members, a class with both (no `implements`), a class with one.
  `find_implementations` lists the first, structural, and not the second.
- A class with `implements I` lists exactly as today.

## Constraint

- No `if language ==` in the core (R1.1). Adapters never import the core. Comments ≤ 3 lines.
