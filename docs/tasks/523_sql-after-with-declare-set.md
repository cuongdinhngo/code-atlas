---
id: 523
slug: sql-after-with-declare-set
title: Read SQL in a host string that opens with WITH, DECLARE or SET
phase: 2
milestone: null
status: done
depends_on: [390, 520, 522]
---

# 523 — SQL that opens with `WITH`, `DECLARE` or `SET`

## Problem

The host readers looked only at a string's first word. A string that opened with a CTE, a `DECLARE` or a
`SET` gave no edge at all, so its tables, columns, writes and procedure calls were left out without a word.

## Decisions

- **Such a string is cut into its statements,** and each is read by the rules that already hold for a string
  that begins with it: its own kind, its own line, its own columns. Every other string is read as before.
- **Each CTE's query is read on its own;** a CTE's name is never a table in the queries that can see it. A
  table written with its schema (`dbo.Recent`) is still that table.
- **A subquery that fills a `DECLARE` or a `SET` is read;** a cursor's `FOR SELECT` too.
- **The opening must be SQL:** `WITH name AS (`, `DECLARE @x`, `SET @x =`, `SET NOCOUNT ON` and the like, so
  "Set the table from the kitchen" reads as nothing.
- The same rules in PHP, TypeScript and Python, held together by `sql_literal_cases.json`.

## Limits

- A string that opens with another statement is still read for that one alone: `SELECT …; UPDATE …` names
  the first. `IF`, `BEGIN` and `CREATE` open nothing.
- The query of an `INSERT … SELECT` is not read, as before.
- What follows a joined variable is not part of the string, as before.

## Acceptance

- [x] AC1: a CTE, a `DECLARE`, a `SET` and a cursor give the reads, writes, deletes and calls after them.
- [x] AC2: no CTE name is read as a table; prose reads as nothing.
- [x] AC3: each statement of a batch keeps its own line.
- [x] AC4: the three host adapters agree on every case.

Proving: `tests/contract/test_sql_literal_agreement.py`.
