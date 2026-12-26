---
id: 479
slug: wiki-pilot
title: "Wiki pilot on the PHP anchor"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [478]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K12** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Find out whether the kit makes an agent's change on the PHP anchor better, spending tokens only after
the free layer has shown value.

## Why

Measured on the anchor, 2026-12-25 (counts only):

- **The need is real.** 68% of 370 ticket PRs cite another ticket.
- **A frozen wiki misses it.** 81% of the cited tickets are newer than the hand-built corpus; 6% of the
  ticket PRs cite one it holds facts for.
- **File-level facts are too wide.** 73.5% of PRs touch a file with earlier facts (median 15, p90 82);
  14.3% touch the same method. In a sample of 20, about 4 had a clearly useful fact.
- **History alone finds half.** With no tokens, the five latest tickets on the touched files hold a
  cited one in 53% of the citing PRs, all of them in 68%.
- **Agents already have part of it.** Code comments hold about 9,200 ticket references, so the pilot
  has to compare with and without.

## Scope / Deliverables

Each step runs only if the one before it passed. The bars below are proposed; the maintainer sets them
before step 2 starts.

1. **`fit`, no tokens.** `harvest`, `anchor`, `fit`. The stop rule in 465 applies.
2. **Records, no tokens.** `records` joined to the anchor's index, so `read_symbol`,
   `find_references` and `impact` carry the tickets of the symbol asked about. Bar: a cited ticket
   that is older than the PR is on the answer for a touched symbol or file in ≥ 50% of citing PRs.
3. **With and without, about 1.5M tokens.** 20 merged bug tickets, each from its parent commit, one arm
   with records and one without, graded blind against the merged PR. Bar: the records arm names
   a needed constraint or earlier cause the other missed in ≥ 4 of 20, is misled in 0, and spends
   ≤ 10% more tokens.
4. **Facts for the busiest modules, quoted first.** `/wiki-extract` and `/wiki-compile` on the modules
   that lead the PR count, at most 300 tickets: about 2.1M tokens, 2.5M with the margin.
5. **480** judges the result.

**Stop:** step 2 or 3 under its bar ends the pilot. The kit then stays as shipped, and 465 closes with
the numbers.

## Acceptance criteria

Zero repo-specific code added to the kit; spend within +20 % of each quote; lint 0 errors; every step's
counts recorded here, a failed bar included.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; only counts and
ratios from the anchor (R2.4).
