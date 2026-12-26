---
id: 506
slug: structural-receiver-calls
title: "A call on a Protocol-typed receiver reaches the classes that satisfy it structurally"
phase: 2
milestone: Verification
status: deferred
depends_on: [503]
---

> **Deferred 2026-12-25 ([510](510_agent-support-direction.md)).** Gate: a field report names a missing link through a structural receiver.

> Split from 503 (Scope 3, the maintainer's W2 answer, 2026-12-21).

## Goal

`find_callers` and `impact` on a method of a class that satisfies a structural Protocol include
the calls made through a receiver typed as that Protocol, labelled as structural guesses.

## Why

- 503 lists structural implementers in `find_implementations` only. A call `p.send()` on a receiver
  typed as a port Protocol still links to the Protocol's member, never to the `send` of the class
  that satisfies it (Round 5, one PR).
- 503's cost rule: this changes call answers, not one tool, so it waits for the anchor numbers
  from `scripts/structural_match_cost.py` (503 W1-b).

## Scope / Deliverables

1. Design gate: link at resolve time or answer at query time, with the anchor cost from 503.
2. Rows reached through a structural match carry tier `HEURISTIC` and the `structural` mark.

## Acceptance criteria

- Fixture: a Protocol `P.send`, a class `C` defining `send` without naming `P`, a function calling
  `p.send()` with `p: P`. `find_callers` on `C.send` lists that function, marked structural.
- A nominal implementer's callers are unchanged.

## Constraint

- No `if language ==` in the core (R1.1). Store access in `store.py` (R1.4). Comments ≤ 3 lines.
