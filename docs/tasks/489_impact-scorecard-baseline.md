---
id: 489
slug: impact-scorecard-baseline
title: "483 M0: freeze the north-star baseline and add scripts/impact_scorecard.py"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: [482]
touches: [scripts/impact_scorecard.py, tests/test_impact_scorecard.py, docs/tasks/483_verification-and-field-gaps.md, docs/tasks/489_impact-scorecard-baseline.md]
---

## Goal

Measure the north star (the share of PRs where code-atlas could not answer, and the false-empty
rate) as a frozen baseline, so that every later 📊 bar in 483 and 484 has a "before".

## Why

This is 483's step **M0**, which blocks every 483 track. 484 needs it before 0.14 can close. The
plan, the metric table and the method are in 483 (*M0* and *Measurement*); they are not repeated here.

## Scope / Deliverables

- As 483 M0 states: re-run both anchors' collectors over a fixed window and freeze it as the
  "Round 6 baseline" (window, counts, collector version), kept outside the repo.
- `scripts/impact_scorecard.py`: takes the collectors' JSON path as an argument and splits the
  results **by server build, not by date**.
- Re-verify whether every answer carries the server build. If it does not, stamping it is part of
  this ticket.

## Acceptance criteria

- The scorecard prints 483's metric table from the frozen window. The numbers are recorded in 483
  with the host and the date.
- No anchor data is committed (R2.4; `tests/test_no_client_identifiers.py` passes).

## Constraint

- Counts and shapes only. A test drives the script on a synthetic fixture.
