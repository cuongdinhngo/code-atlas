---
id: 522
slug: schema-less-table-reads
title: Link a table or view read without its schema when exactly one schema has it
phase: 2
milestone: null
status: done
depends_on: [390, 517, 521]
---

# 522 — Table reads without a schema

## Problem

1. `SELECT … FROM Orders` left the table read unlinked while its columns linked, because only writes and
   column reads took the case-insensitive, default-schema match (215/517).
2. The SQL adapter read a CTE as a table when the statement after it was an `UPDATE`, `DELETE` or `INSERT`,
   and read the alias in `DELETE FROM x FROM dbo.T x`. Linking bare names would turn those into wrong links.

## Decisions

- **A bare table read links to the one table or view of that name.** The tier is the read's own: `RESOLVED`
  from a `.sql` file, `HEURISTIC` from a host string.
- **A name with a schema or a database means that one:** only its letter case may differ.
- **CTE names hold for the routine or batch they stand in**, so a table that shares a CTE's name in the same
  routine is not read there. Leaving a read out is better than naming the wrong table.
- **A delta re-examines these links too:** a table or view that gains or loses a rival re-parses the files
  that link to it, and the waiting names of a table in the changed files are tried again. This closes the
  limit 517 left for `WRITES`.

## Limits

- A column read through another schema or database name still links by the bare table name (215/410).

## Acceptance

- [x] AC1: a bare table and a bare view link from PHP and from SQL.
- [x] AC2: two schemas, another schema and another database stay unlinked; the copy elsewhere is counted.
- [x] AC3: full and incremental builds agree when a rival table, a rival view or the missing table comes or goes.
- [x] AC4: a CTE before an `UPDATE` and a `DELETE`'s alias give no read.

Proving: `tests/test_schemaless_table_reads.py`.
