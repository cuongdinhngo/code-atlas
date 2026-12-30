---
id: 538
slug: briefing-small-faults
title: Fix five small faults of the briefing
phase: 2
milestone: null
status: done
depends_on: [537]
---

# 538 — Briefing, small faults

## Problem and decision

1. **The page said to Grep the first of `code_dirs` only.** It now names every folder.
2. **A title that names three SQL objects showed two**, in name order. Every named one is shown, those given with `--on`
   first, then the title's in its order. `limits.sql_objects` counts suggestions only, so it now adds to the named ones.
3. **Tickets with no description took one line each.** They share one line, and a full page drops that line first.
4. **Two first pages started together after a build: on Windows one stopped with "Access is denied".** The index file's name
   is a hash of its data and it appears whole, so the page uses the one that is there. If none is there it still stops.
5. **`brief-build` took very different times and said nothing meanwhile.** Each step is printed to stderr as it starts, with
   the seconds since the build began. The cause of the difference is not known; the next slow run will name its step.

## Acceptance

- [x] AC1 to AC5: one test for each point above.

Proving: `tests/test_wiki_briefing.py`, `tests/test_wiki_brief_build.py`.
