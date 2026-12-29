---
id: 534
slug: briefing-beside
title: Show in a briefing the files the code links to the ones it names
phase: 2
milestone: null
status: done
depends_on: [533]
---

# 534 — Briefing, files beside

## Problem

A briefing finds files by words: those of earlier tickets and those of the code. A file the fix needs is often one step
away in the code from a file already on the page, and nothing said so.

## Decisions

- **`code-atlas-query --linked-files PATH`** gives the files one link away, either way, for many files in one answer. The
  command for impact answers the same question, but took too long for a page.
- **A name declared in more than one file ties to none of them**, or one common name would link half the repo.
- **The searches rank the neighbours.** A file has too many for the link alone to say anything. One that no search knows
  is left out, and the others keep the order the searches gave them.
- **`limits.files_beside`, 4 by default**; 0 turns it off. They are guesses, so a page that is too long loses them early.

## Measured, outside this repo

Pages of an anchor repo as known at an earlier commit, from the title only. Code and graph were those of that commit.
Only a file still on the printed page counts.

| | First half | Second half |
|---|---|---|
| Pages that name a changed file, before | 64 of 85 | 69 of 99 |
| Four more files from the searches alone | 66 of 85 | 73 of 99 |
| Four files the code links | 70 of 85 | 75 of 99 |

- **Most of the gain on the second half comes from showing ten files in place of six**: 4 of the 6 pages. The link adds 2.
- One page took 7.8 s in the middle case, and 8.2 s for the first ten titles, with a new checkout.

## Limits

- The links that helped are calls and uses between classes. A screen's script or template is linked only where the
  graph has that link; it is no more likely to be shown than any other file.
- The second half had been looked at before this change. A later change of the ranking needs new tickets.
- Whether a briefing improves a fix was not measured.

## Acceptance

- [x] AC1: the command lists both directions, leaves out a name declared twice, and says when a file is not indexed.
- [x] AC2: a linked file that a search knows is shown with the file it is linked to; the setting turns it off.

Proving: `tests/test_query_cli.py`, `tests/test_wiki_briefing.py`.
