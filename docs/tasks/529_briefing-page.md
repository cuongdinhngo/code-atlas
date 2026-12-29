---
id: 529
slug: briefing-page
title: A briefing page for the start of a ticket
phase: 2
milestone: null
status: done
depends_on: [467]
---

# 529 — Briefing page

## Problem

An anchor repo built its own scripts that print one page of earlier tickets, files and tables for a new ticket. They
work for that repo only: its folders, words, headings and names are written into the code.

## Decisions

- **In the wiki kit, not in the core.** It reads tickets, and it reads the graph only through `wiki_kit/graph.py`.
- **Every repo-specific value is a setting**, in the new `briefing` section; config version 3.
- **Three PRs.** This one holds the settings, the index and the page as a library. The build of the data and the
  commands come next, then the changes to what the page chooses. No command is added here.
- **Same page first, better page later.** The page is the anchor's page, so that a later change is measured alone.
- **A missing or empty input is an error**, never a thinner page. So is a git failure.
- **A method is looked up by name and file in the graph**, not in a file outline, which holds 50 rows.

## Limits

- Nothing here shows that a briefing improves a fix; that was not measured.
- "Confirmed by" falls back to "developer only" when the data does not say. The trust step replaces that.

## Acceptance

- [x] AC1: a title, a file, a method or a table gives a page; the parts and the limits hold.
- [x] AC2: a missing or empty input, a git failure and a bad setting each stop with an error that names it.
- [x] AC3: 248 of the anchor's 249 reference pages are the same, compared outside this repo. The other one is over
  its own length limit there; here one more line is cut, so that the limit holds.

Proving: `tests/test_wiki_briefing.py`.
