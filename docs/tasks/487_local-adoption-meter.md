---
id: 487
slug: local-adoption-meter
title: "Local adoption meter: which tool is called, in which session and phase — never sent anywhere"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: []
touches: [code_atlas/store.py, code_atlas/main.py, code_atlas/query.py, code_atlas/cli.py, tests/test_adoption_meter.py, docs/tasks/487_local-adoption-meter.md]
---

## Goal

A year-long baseline of whether agents call code-atlas, so that the 0.17 tool profile and the 1.0
A/B both start from measured use, not from guesses.

## Why

Adoption is the binding constraint in the evidence (484). Whether the grep-time nudge changes what
an agent does has never been measured (300). Today the only local record is `fit_counts` in the
index (`store.py`), and shell calls are not counted at all.

## Scope / Deliverables

- Extend the local record: tool, session id, and the mango phase when the caller passes one. Shell
  `code-atlas query` calls are counted too.
- A reader (a CLI flag or a script) that prints use per tool, per session, and the share of sessions
  with ≥ 1 `impact` or `find_callers` call.
- Record shapes and counts only: no argument values and no repo text.

## Acceptance criteria

- One MCP call and one shell `query` call each add exactly one record. A test shows it, and is shown
  failing first (R6.5).
- No network call is reachable from the code path. The existing R4 guard covers it.
- Turning it off leaves answers byte-identical (R4.2).

## Constraint

- R4: local only, no telemetry over the network.
- No new MCP tool for this. A reader in `scripts/` or a CLI flag is enough.
