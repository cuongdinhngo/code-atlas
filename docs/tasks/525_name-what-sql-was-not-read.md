---
id: 525
slug: name-what-sql-was-not-read
title: Name the SQL an answer could not read, by file and line
phase: 2
milestone: null
status: done
depends_on: [214, 335, 520, 524]
---

# 525 — No silent gaps

## Problem

A table answer counted the uses it could not link and named none of them. SQL joined with a filter variable, a
table named by a variable and `EXEC $name` left no trace at all, so a short list looked complete.

## Decisions

- **An unread place is a `DYNAMIC` edge to `(dynamic)`,** the target an unknown call already has:
  `READS (dynamic)` is a table named by a value, `READS dbo.Orders::(dynamic)` is unknown text in a statement on
  that table, `CALLS sql:(dynamic)` is a procedure named by a value. They link to nothing and are never hits.
- **A value is not a gap.** `Id = $id`, `IN ($ids)`, `LIKE '%$x%'` and `TOP $n` change no table and no column.
- **The answer lists files and lines** in the form of 520's `column_reads_unknown_files`.
- **`unlinked_*_count` keeps its meaning:** unread text is not a use that failed to link.
- **`unknown_procedure_files` skips the procedure's own language:** a host `$fn()` cannot run a SQL procedure.

## Limits

- PHP only, like 524.
- A filter added with `.=` in a later statement is not seen; the first string looks complete.
- A keyed rule of kind `CALLS` whose key is a variable is not named.

## Acceptance

- [x] AC1: a table answer names the files behind its unlinked count.
- [x] AC2: table and column answers name joined SQL and tables named by a value, narrowed by `kinds` and path.
- [x] AC3: a procedure answer names `EXEC $name`; a host function's answer does not.
- [x] AC4: values and prose are not named.

Proving: `tests/test_unread_sql.py`.
