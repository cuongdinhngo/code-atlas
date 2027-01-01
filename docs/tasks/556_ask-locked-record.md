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

**Cause.** Not the slow search of 555: in a small repo, where an `ask` takes 0.4 s, it took 5.9 s when another program was writing the
record and 15.2 s when that program held the whole file. The record was read and then written, each with the store's own wait of 5 s,
and SQLite on Windows takes about 7.5 s for it when reading is refused too.

**Change.** Reading waits 1 s and writing 2 s. When the record could not be read, nothing is written: which lines were shown before is not
known, so the row would call them new. The last line says `This ask was not recorded: <reason>`. Other programs keep their waits. A row
nested too deep to read is passed over like any other unreadable row.

## Acceptance criteria
- AC1 — The waits an `ask` allows add up to 2 s at most, for both kinds of lock; the test adds them up and measures no time.
- AC2 — The curated lines are still shown, and the output says that the ask was not recorded.
- AC3 — An `ask` that could not read the record writes no row, also when the lock is gone by then.

## Result
In a small made-up repo on Windows: 5.9 s before and 2.8 s now while another program writes; 15.2 s before and 2.2 s now while it holds
the whole file. A lock that stops reading and arrives between the read and the write still costs 3.6 s.
