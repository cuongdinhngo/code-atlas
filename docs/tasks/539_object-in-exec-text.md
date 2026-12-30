---
id: 539
slug: object-in-exec-text
title: Read a SQL object that EXEC('CREATE …') makes
phase: 2
milestone: null
status: done
depends_on: [321, 402]
---

# 539 — SQL object created inside an executed text

## Problem

T-SQL wants `CREATE TRIGGER` first in its batch, so a script that guards it with `IF` writes `EXEC('CREATE TRIGGER …')`. The
scanner drops the text of a string, so the index had no such trigger and no reader or writer in it. With no space before the
parenthesis, the file was not even marked as running text nobody read.

## Decisions

- **The text is read as the batch it is**: one scanner, the file's own line numbers, `''` read as `'`. Applies to procedures,
  functions, triggers and views, `CREATE` or `ALTER`, run by `EXEC('…')` or `sp_executesql N'…'`.
- **Only a whole text.** Joined with `+`, held in a variable, over 64 KB or run `AT` a linked server, it is not read: a name cut
  in half would be a guess. Such a file carries `unmodelled_resolution: ["dynamic_sql"]`.
- **`EXEC(` with no space is a dynamic call** like `EXEC (`: the `CALLS` edge and that mark were missing.
- **One name keeps one definition a file.** `EXEC('CREATE VIEW v AS SELECT 1')` before `ALTER VIEW v` is a stand-in; plain code
  wins, else the last text.
- **A name on the line after `CREATE TRIGGER` is read**, in a text or not; the object starts at the `CREATE`.
- **A trigger's header is a header**: `AFTER INSERT` / `AS` on its own line was a write to a table named `AS`, and an `ON` on the
  next line was not recorded as the trigger's table.
- **A text that redefines an object is a second definition of it**, as a plain `CREATE OR ALTER` in another file is: a search shows
  both files, and the callers do not change.
- **No contract change**: no new kind, field or name form.

## Measured

- An anchor repo's 189 SQL files that create an object in a text: 385 more objects, 1,293 more `WRITES` and
  `DELETES`, no earlier edge lost. Every file now has a symbol; before, none of these objects had one.
- The two public SQL samples of `cross_repo_samples.json` (74 files): old and new scanner emit the same counts, so no floor moves (P8).

## Acceptance

- [x] AC1: a trigger made by `EXEC('…')` is a symbol with its lines, reads, writes and calls.
- [x] AC2: a part of a text, or one not run here, makes no symbol, and the file says it runs text that was not read.

Proving: `tests/test_sql_object_in_executed_text.py`.
