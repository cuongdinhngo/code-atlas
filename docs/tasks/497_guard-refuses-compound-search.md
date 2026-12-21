---
id: 497
slug: guard-refuses-compound-search
title: "The product guard reads a search inside a compound command, and one counter defines 'the next call'"
phase: 2
milestone: Verification
status: todo
depends_on: [491]
---

> Follows the kick-off of [491](491_guard-refusal-next-step.md), run on both anchors (2026-12-19).
> 491 shipped the deny text. This ticket makes the product guard reach the commands the anchors
> actually send, so that text can fire.

## Goal

The product guard refuses a symbol search that sits inside a compound Bash command, such as
`cd <repo> && grep …`, with the same rules and the same deny text as a bare `grep`. Each anchor
then runs the product guard alone, and one counter defines the A4 numbers.

## Why

**491 kick-off, Round 6 window (2026-11-29..12-12), counts from each anchor's transcripts:**

| Anchor | Refusals | Compound | Plain | Literal/path | Other | Next: shell | Next: code-atlas | Next: other |
|---|---|---|---|---|---|---|---|---|
| PHP | 461 | 428 | 23 | 0 | 10 | 213 | 104 | 144 |
| Python/TS | 417 | 400 | 16 | 1 | 0 | 53 | 290 | 74 |

- **Every refusal came from the anchor's own older guard.** The product guard is installed on both
  anchors and refused 0 calls.
- **The product guard reads only a command that starts with a search** (`_search_start`,
  `code_atlas/hooks/nudge.py:125`). On Python/TS, 412 of 417 commands open with `cd <repo> &&`. If
  the anchors dropped their own guard today, the product guard would let nearly all of these through.
  491's deny text would never show.
- **The counts do not reproduce 491's baseline.** 491 records PHP 280 refusals, 72% next shell, and
  Python/TS 88% next shell. Today's count gives 461 and 46% on PHP, 13% on Python/TS. Neither anchor
  has `anchor-impact-export` installed. Both counts came from an ad-hoc transcript counter, and it
  files ToolSearch, Read, Grep and Glob as "other". 491's target (< 5% shell) and stop rule (< 50%)
  mean nothing until one counter is the definition.

**Round 5 (Tiny Studio, 2026-12-06..12-20):**

- A refused compound command silently dropped an edit in the same command (#372, #410, #562).
- Greps that only search files outside the index were refused: `.venv`, and paths outside the
  repo (#420, #502, #504).

## Scope / Deliverables

1. The guard reads every segment of a compound command (`&&`, `||`, `;`, `|`) and refuses when any
   segment is a symbol search the index answers. A `cd` segment never decides on its own. A
   `PreToolUse` deny covers the whole call, so the deny text says which segment it refused **and
   that no segment of the command ran**. A search whose path arguments all lie outside the indexed
   tree is allowed.
2. One counter, kept in this repo, reads a session transcript and emits 483's refusal record
   (`next`, `first_code_atlas`) for `scripts/impact_scorecard.py`. It spells out how ToolSearch
   (loading code-atlas), Read, Grep and Glob are classed. It emits counts and shapes only (R2.4).
3. On each anchor: retire the own-copy guard for the product guard (maintainer step on the host),
   then re-count the Round 6 window with the new counter. That count becomes 491's baseline.

## Acceptance criteria

- `cd /x && grep -rn <indexed name> .` is refused naming `search_symbol`. `cd /x && grep -rn
  "api.example.com" .` and `ls | grep foo` are allowed. So is a compound with no search segment.
- Replaying the Round 6 window's refused commands against the new guard refuses each one or allows
  it for a stated reason (491's mechanism row). Counts only.
- The counter, run twice on one transcript, gives the same record (R4.2). A fixture transcript pins
  each class of the next call.

## Constraint

- Hooks stay in `code_atlas/hooks/`. No language branch (R1.1). Comments are ≤ 3 lines (R7.5).
- Anchor transcripts never leave the anchor host. Only the counter's counts come back.
