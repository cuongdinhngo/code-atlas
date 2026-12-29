---
id: 524
slug: table-name-in-a-constant
title: Read a table name held by a class constant or a static property
phase: 2
milestone: null
status: done
depends_on: [335, 364, 398, 523]
---

# 524 — A table named by a constant

## Problem

`insertRow(self::ORDERS, $row)` and `'SELECT … FROM ' . self::ORDERS . ' WHERE …'` named no table, so the
method was missing from the table's writers and readers.

## Decisions

- **The PHP adapter reads the value when this file settles it:** `self::`, `parent::` or a class named here,
  through a parent declared here, and a constant built from others.
- **A static property counts only when nothing in the file writes to it.** `static::` can mean a subclass's
  value, and a class of another file is not open here: neither gives a name.
- **Joined text is read up to its first unknown part,** as one string, so a query split over several literals
  now gives all its tables and columns. A later literal that is a statement of its own is still read, once.
- **Contract 22:** `arg_strings` / `kwarg_strings` carry the value while `args` stays null, since a constant
  is not a literal. Questions about literal arguments keep their answers.

## Limits

- PHP only: neither other host adapter was asked for it.
- A static property that another file reassigns is read as its declared value.
- A constant of another file is not read (its place is for 525 to name).

## Acceptance

- [x] AC1: a keyed write links through a constant, a named argument, a static property and a parent's constant.
- [x] AC2: joined SQL gives its reads, deletes and columns, on the line the statement begins.
- [x] AC3: `static::`, a reassigned property and another file's class give no name.

Proving: `tests/test_table_name_in_a_constant.py`.
