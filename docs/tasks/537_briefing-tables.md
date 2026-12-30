---
id: 537
slug: briefing-tables
title: Choose the tables of a briefing from what the person named
phase: 2
milestone: null
status: done
depends_on: [532, 533]
---

# 537 — Briefing, tables

## Problem

The "Tables:" line knew only the tables of past changes. `brief "Wrong total in Orders after a refund" --on dbo.trg_Refund`
printed two others, although the title names `Orders` and the trigger writes it. A view given with `--on` was never printed.

## Decisions

- **The order is what was named, then what the code says, then what the past says**: tables and views given with `--on`; those
  the title names; those a given SQL object writes, then reads; past changes' for the room that is left.
  `limits.common_table_share` removes only the last kind.
- **A table named in the title has an underscore, a capital inside or a schema.** A plain word counts only when an SQL object
  given with `--on` uses that table too, because most plain words mean the thing itself (measured below).
- **A given object's tables are those of the definition that runs**, so a table only an old migration wrote is left out.
  Tables written through a routine it calls come after its own, one call deep.
- **`code-atlas query --table-uses NAME`** answers both ways: the tables of an object, and the writers of a table. A writer is
  listed once, with the file that runs. The page only counts them: a list of 161 would fill it.

## Measured, outside this repo

Words of 2,951 past titles in an anchor repo that spell one of its tables or views, and those whose table that ticket changed.
Tables are on record for 765 of 3,273 changes, so each share is a lower bound.

| Word in the title | Found | The ticket changed that table |
|---|---|---|
| with an underscore, a capital inside or a schema | 117 | 54 |
| plain, capitalised as the table is | 421 | 29 |
| any other case | 817 | 34 |

## Limits

- When no rule picks the newest of several definitions, every one counts and `candidate_files` lists up to five of them.
  Declaring `definition_order` settles it.
- A trigger that another trigger's write fires is not followed.

## Acceptance

- [x] AC1: the example prints `Orders`, then `OrderLines`.
- [x] AC2: a title that names no table, without `--on`, prints the line it printed before.
- [x] AC3: a table of more than 20 writers says how many, and the command lists each once with its newest file.

Proving: `tests/test_wiki_briefing.py`, `tests/test_query_cli.py`.
