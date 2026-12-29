---
id: 532
slug: briefing-second-run
title: Choose a briefing's past tickets by the code about to change
phase: 2
milestone: null
status: done
depends_on: [531]
---

# 532 — Briefing, second run

## Problem

Once the cause of a ticket is found, the method about to change is known, but the page still chose past tickets by the
words of the title. Earlier tickets on that very method were often missing.

## Decisions

- **With `--on`, only the code decides**: same method, table or SQL object, then same file, newest first. The title is
  optional, and its words only break a tie of one day.
- **Tickets that share only words leave this page.** Without `--on` the page is chosen by words, as before.
- **A change with no text on record still gets its line**, marked so. It is a fact that it touched the method.
- **A same-code line goes last when the page is cut**, the weakest of them first.
- **A page with nothing on record says so in its first line.** Every page says what it does not cover.

## Measured, outside this repo

Pages of an anchor repo as known at an earlier commit, given the changed code but no title. A ticket counts when a line
describes it.

| Fixes with an earlier ticket on the same code | First half | Second half |
|---|---|---|
| method, not described before | 27 of 30 | 38 of 43 |
| method, described before | 22 of 22 | 19 of 20 |
| SQL object | 4 of 4 | 3 of 3 |

The misses have no text on record, or stand behind six newer tickets on the same code.

## Limits

- This shows that the ticket is found, not that it helps. Whether a briefing improves a fix was not measured.
- A renamed method or a moved file starts with no history.

## Acceptance

- [x] AC1: a method, a file, a table or an SQL object gives a page with no title.
- [x] AC2: the order is code first, then date, then words, and each line says what matched.
- [x] AC3: a ticket on the same method is never cut before a weaker line.
- [x] AC4: with nothing on record the first line says so and says to read the code.

Proving: `tests/test_wiki_briefing.py`.
