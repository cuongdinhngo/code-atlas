---
name: wiki-lint
description: >-
  Check the wiki's fragments and pages against the standard and explain each finding in plain words.
  Use when the person asks whether the wiki is sound, or after a page or fragment changed. Writes nothing.
---

# /wiki-lint — run the check, explain the findings

This skill writes no file. It runs the check and explains.

## Run

- `code-atlas-wiki lint` checks every fragment and every page.
- `code-atlas-wiki lint --retest A..B` (two full commit ids) checks only the pages that cite a file
  changed between A and B. Use it when the person names two commits.

Exit 0 means no finding. Exit 11 prints one `path:line rule` per finding, then coverage. A page that
holds a graph list also gets a `graph lists: <n> re-run | <m> not re-run (…)` line.

## Explain each finding

Say what the rule means, where it is, and what fixes it. Never name an excluded key.

| Rule | Meaning | Fix |
|---|---|---|
| `uncited` | a sentence or bullet has no ticket link backed by a fragment, and no `path:line` | add the citation or cut the sentence |
| `quote` | quoted words are not in the ticket they cite | copy the words exactly from the ticket |
| `anchor-line` | a fragment cites an anchor its ticket's line does not hold | use an anchor from that line |
| `tier` | a ticket is tier D or below `pages.min_tier` | drop the citation or fragment |
| `code` | a code block is not those lines of the file at the page's revision | reprint it from the file |
| `graph-list` | a graph list differs from what `before-change` prints now | rerun it and paste the list |
| `excluded-key` | a hidden ticket's key is in a written file | tell the person; `harvest` purges data files, pages are rewritten |
| `sensitive` | a value `redact` would replace is in a fragment or a page | tell the person the line, never the value; remove it |
| `code-only` | a fragment or page written from ticket text, which the config no longer keeps | tell the person to delete it |
| `fragment`, `page`, `unreadable` | a row, a page's front matter or a file is malformed | rewrite it in the standard shape |

A graph list counted as not re-run was not compared: the graph is at another revision than the
page's, or could not answer. Say that it is unchecked, not that it passed.

Offer `/wiki-extract` for a fragment finding and `/wiki-compile` for a page finding. Fix nothing yourself.
