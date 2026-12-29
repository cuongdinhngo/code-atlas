---
id: 533
slug: briefing-choice
title: Show in a briefing only what a file or the title points to
phase: 2
milestone: null
status: done
depends_on: [532]
---

# 533 — Briefing, what it shows

## Problem

A briefing made from a title showed past tickets that shared its words and nothing else, and most of them had changed
none of the files the fix needed. It also dropped a file that one search ranked first when the other did not know it.

## Decisions

- **A past ticket needs a file of section 3**, and its line names that file. A very wide change does not count.
- **A fact that says the behaviour is meant to be so stays**, with or without a shared file: it can end the work.
- **The first file of the history and the first two of Grep always stay.** The numbers were chosen on the first half of
  the tickets only; the rest is filled as before.
- **An SQL object needs the title, a file that names it, or a change together with such a file.** Another SQL
  object does not count as such a file, or one weak guess would bring the next.

## Measured, outside this repo

Pages of an anchor repo as known at an earlier commit, from the title only.

| | First half, before | after | Second half, before | after |
|---|---|---|---|---|
| Pages that name a changed file | 58 of 85 | 64 of 85 | 69 of 99 | 69 of 99 |
| Pages that name a changed SQL object | 6 of 12 | 7 of 12 | 2 of 9 | 1 of 9 |
| Past tickets shown | 213 | 119 | 242 | 134 |
| of these, on a file the fix changed | 46 | 44 | 47 | 47 |

The second half had been looked at before this change, and its files did not improve. One SQL object is lost there. A
later change of the ranking needs new tickets.

## Limits

- About six in ten past tickets shown still changed none of the fix's files.
- Whether a briefing improves a fix was not measured.

## Acceptance

- [x] AC1: a ticket that shares every word and no file is left out; the others say which file they changed.
- [x] AC2: the best file of each search stays, though the other search does not know it.
- [x] AC3: an SQL object with neither a title nor a file behind it is left out.

Proving: `tests/test_wiki_briefing.py`.
