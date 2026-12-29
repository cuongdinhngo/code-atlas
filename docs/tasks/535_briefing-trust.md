---
id: 535
slug: briefing-trust
title: Say in a briefing who confirmed each fact, or "not known"
phase: 2
milestone: null
status: done
depends_on: [534]
---

# 535 — Briefing, trust per fact

## Problem

A line of a briefing says who confirmed it. `brief-build` never wrote that, so every record, pull request and fact was
printed as "confirmed by: developer only". That is a guess in the place of a missing value. Where a label was given, it
was kept per ticket, so one fact confirmed by the client made every other line of that ticket look confirmed too.

## Decisions

- **Who confirmed it belongs to one row of the data.** It is never lent to another row of the same ticket.
- **Two places can say it**: the fact's own table row, then a line of its record for the whole record. Both are settings,
  as are the people: client, product decision, QA, developer, or others.
- **Nothing found is "not known"**, for every kind of source. A word that no pattern fits is "not known" too.
- **Only the label is stored**, never the words it was read from: they may hold a person's name.
- Date, region and the later change of the same code were there already and stay as they are.

## Limits

- A pattern sees words, not meaning: "not by the client" fits "client".
- The date is the day the record last changed, not the day of the confirmation.
- The wiki's own extracted facts carry no such field, so they say "not known".
- Whether the facts still agree with the code is not checked here.

## Acceptance

- [x] AC1: a fact's own word, then its record's line, decides who confirmed it; a product decision can be one.
- [x] AC2: a missing or unknown word gives "not known", and another fact's confirmation is not used.

Proving: `tests/test_wiki_brief_build.py`, `tests/test_wiki_briefing.py`.
