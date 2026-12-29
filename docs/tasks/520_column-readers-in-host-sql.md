---
id: 520
slug: column-readers-in-host-sql
title: Link the column readers in joined and nested host SQL, and name the ones left out
phase: 2
milestone: null
status: done
depends_on: [410]
---

# 520 — Column readers in host SQL

## Problem

1. A host string's reader kept the first top-level `FROM` only. `SELECT * FROM (SELECT … JOIN dbo.T a …
   ORDER BY a.Col)` gave no edge, so the statement was missing from `T::Col`'s readers. It was not in
   `column_reads_unknown` either: that count held linked table reads only, and gave no place.
2. A Column answer without `kinds` holds writers only and did not say so.

## Decisions

- **Read every FROM / JOIN source of every query in the string.** A column binds only by `alias.col` or
  `table.col`, and only when one table in the whole string goes by that name. A bare column beside
  several sources stays unbound (410 W2). Rows stay `HEURISTIC`.
- **One line per statement:** every edge sits on the string's `SELECT` line (410 H3).
- **No contract bump:** the edge's shape is unchanged, so an index holds the new rows after a full rebuild.
- **The unknown count takes unlinked reads that spell the table** — whole, bare, or behind a database name.
- **The left-out notice is for a Column only**, the subject the report named.

## Limits

- A comma source after the first is not read; its alias still blocks a wrong binding.
- A statement that names one column and leaves another bare is not in the unknown count (410).

## Acceptance

- [x] AC1: a column in a derived table's JOIN links at `HEURISTIC`; a shared alias and a bare name do not.
- [x] AC2: reads naming no column are listed by file and line, narrowed by `path_prefix`, and marked when cut.
- [x] AC3: a Column answer without `kinds` carries `readers_left_out`; one with `kinds` does not.
- [x] AC4: PHP, TypeScript and Python read the shared case table alike.

Proving: `tests/test_column_readers.py`, `tests/contract/test_sql_literal_agreement.py`.
