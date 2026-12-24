---
id: 509
slug: edge-health-sql-literal-cause
title: "The edge-health report explains every HEURISTIC edge in the pinned samples"
phase: 2
milestone: Verify
status: done
depends_on: []
---

## Problem

`scripts/edge_health_report.py --only flask` exits 1: 18 `HEURISTIC` edges (13 `READS`, 4 `WRITES`,
1 `DELETES`) have no named cause. The Python, PHP and TypeScript adapters emit them for a table or column
named by SQL inside a string (371, 390), and the report's cause table was not extended. No count was wrong.

The run over every sample found two more faults: `laravel_app` exits 1 on a `static::$password`
`REFERENCES` edge (336), and both SQL samples raise `ZeroDivisionError`, because they hold no `HEURISTIC` edge.

## Fix

One cause, `sql_in_a_string_literal`, for the three access kinds. It is not settleable by type
information: which database the statement runs on is a runtime fact.

A `static::$p` reference joins `late_bound_or_string_name`, the same late binding as `static::m()`. A
share over zero edges prints 0.0%.

## Acceptance

- AC1: a `HEURISTIC` `READS`, `WRITES` or `DELETES` edge gets that cause and passes the check.
- AC2: an emission site the table does not know still fails the check (`other_references` test unchanged).
- AC3: the report exits 0 over every pinned sample (12, in Docker).
