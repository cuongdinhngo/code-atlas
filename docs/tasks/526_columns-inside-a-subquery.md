---
id: 526
slug: columns-inside-a-subquery
title: Link a column named without an alias inside a subquery
phase: 2
milestone: null
status: done
depends_on: [410, 520, 523]
---

# 526 — Columns without an alias inside a subquery

## Problem

A bare name was bound only when the whole statement read one table. One `APPLY`, `EXISTS` or derived table was
enough to leave every bare column in it, the outer query's too, as "not known".

## Decisions

- **Each query is read on its own.** Its bare names belong to its one table. With a second table, a join or a
  derived table beside it, none is bound.
- **The link needs the column to exist.** The adapter names `Orders::Region`; the resolver links it only when
  `Orders` has `Region`. T-SQL looks in the inner table first, so a column it has is never the outer table's.
- **A `*` hides the columns of its own query only.** Before, a `*` in a subquery hid the outer query's too.
- **An alias used again in a subquery is that subquery's**, so its `alias.col` is bound there.
- **In `.sql` files each `UNION` arm is its own query too**, and an alias is looked up in its own query first, then
  in the one around it. An alias of a CTE is no longer read as the table that had the same alias elsewhere.
- The host copies (`sql_literal_cases.json`) keep one alias list for a whole string: an alias used twice binds
  nothing in the outer query.

## Limits

- A bare name in a subquery that is the outer table's column stays unlinked.
- A bare name beside two tables stays unlinked, even when only one of them has the column.

## Acceptance

- [x] AC1: `APPLY`, `EXISTS`, `IN` and a derived table link their bare columns, from PHP and from a procedure.
- [x] AC2: the outer query keeps its own bare columns.
- [x] AC3: a name the inner table lacks, two tables, and a `*` link nothing wrong.

Proving: `tests/test_subquery_columns.py`.
