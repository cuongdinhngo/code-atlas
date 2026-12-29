---
id: 531
slug: briefing-measure
title: Count how often a briefing names what later fixes changed
phase: 2
milestone: null
status: done
depends_on: [530]
---

# 531 — Briefing measure

## Problem

A change of the page's ranking cannot be judged: nothing in the kit says whether the page names the right places more
or less often than before.

## Decisions

- **Past tickets are the test.** The page is made as known at a commit; the fixes made after it are the answers.
- **Two halves by a hash of the ticket's id**, reported apart, so that tuning on one leaves the other honest.
- **The earlier tickets are counted twice**, from the title and with the changed code given, because the second use of
  the page comes after the cause is found.
- **No verdict and no threshold.** The numbers belong to one repo at one commit; the person compares two runs.

## Limits

- It counts what a page shows. Whether a briefing improves a fix was not measured.
- A method the fix added also counts as changed code; it matches no earlier ticket.

## Acceptance

- [x] AC1: the cases and the counts over a made-up repo are the ones counted by hand.
- [x] AC2: a ticket is always in the same half.
- [x] AC3: a missing build, or no fix with a title, stops with an error.

Proving: `tests/test_wiki_brief_measure.py`.
