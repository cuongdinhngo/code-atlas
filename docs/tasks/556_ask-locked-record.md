---
id: 556
slug: ask-locked-record
title: "ask waits for a record that another program holds"
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [549]
---

# 556 — ask waits for a record that another program holds

**Problem.** When another program holds `.code-atlas/asks.db`, `code-atlas-wiki ask` answers, but late.

**Cause.** Not the slow search of 555 alone: an `ask` about one file, which searches nothing, took 1.2 s with a free record, 6.4 s when
another program was writing it and 8.2 s when it held the whole file. The record was read and then written, each with the store's own
wait of 5 s.

**Change.** The record is read once. The write waits 2 s; when reading was already refused, each of the two waits 0.5 s, for which SQLite
on Windows takes about 1 s. The last line says `This ask was not recorded: <reason>`. Other programs keep their waits.

## Acceptance criteria
- AC1 — The waits an `ask` allows add up to 2 s at most, for both kinds of lock; the test adds them up and measures no time.
- AC2 — The curated lines are still shown, and the output says that the ask was not recorded.

## Result
One file, on Windows, in a made-up repo: 6.4 s before and 2.6 s now while another program writes; 8.2 s before and 2.5 s now while it
holds the whole file. The answer itself takes 0.4 to 1.2 s of each.
