---
id: 510
slug: agent-support-direction
title: "Direction for 2027: the graph serves the agent working on the PHP anchor"
phase: 2
milestone: "Agent support 2027"
status: in-progress
depends_on: []
---

## Goal

Every open item is judged by one question: does it make a coding agent's next change on the PHP
anchor better? What does not is stopped or waits behind a written gate.

## Why

Measured on the PHP anchor on 2026-12-25 (counts only, R2.4).

**The `review_change` screen (484).** 600 merged PRs, 91 signature changes in 50 of them, 27 with a
RESOLVED caller outside the diff: **0 breaking**. 67 removed functions, no caller missed. Limits: PHP
only, the merged state only, today's index. The sensor would have had nothing to say.

**What agents say.** 200 scored PR feedbacks, mean 6.7 of 10, flat over six weeks. Themes are
keyword matches and overlap:

| What fell short | Share |
|---|---|
| Worktree or another branch | 36% (mean 6.1, against 7.1 for the rest) |
| Views and JavaScript | 32% |
| SQL, procedures, tables | 30% |
| Names held in strings, runtime dispatch | 20% |
| Index behind | 14% |

**What agents do.** 1,445 calls in local transcripts. At least 183 of 1,321 graph calls came while the
agent worked in a linked worktree, and `caller_root` was passed **0 times**. The hook's `cwd` names
that worktree in only 66 of the 183, so a hook that fills the argument in would miss 64%.

**The largest gap needs no code.** 1,862 PHP calls write a table through three wrapper methods; 1,735
name it in a literal. Only about 5% have a write edge today. A `keyed_calls` rule with `kind: WRITES` /
`DELETES` (364) would link **1,694 (97.6%)** of the literals. This is a prediction from the stored
literals and the Table nodes; the build that proves it is step 2.

## Scope / Deliverables

1. **Worktree answers.** 500 makes a miss say so. The anchor's own agent guidance still names a
   per-worktree `CA_DB_PATH`; it should name `caller_root`. Re-count the calls after two weeks. A hook
   is designed only if the guidance does not move the count.
2. **Table writers by declaration.** Prove the rule by a build on a clone, then propose it to the
   anchor's rule file. No wrapper name enters this repo (R2.4).
3. **Ticket history at the moment of change.** 479: tickets as records on the answers agents already
   read, before any page is compiled.
4. **Close what waits on a count.** 501–505 re-count and close; no new scope. 498 and 499 closed on
   2026-12-25: 511 took a merged PR's incremental from a median 150 s to 22 s, which answers the
   "index behind" theme before any new work on it.

**Stopped:** 484, at 0.15 child 3. The landed code stays and is maintained.
**Behind a gate:** 506 and 507 until a feedback names the missing link; any new tool, adapter or Pillar 2 work until
an anchor count asks for it.

## Acceptance criteria

- `caller_root` is passed in at least half of the calls made from a worktree, over two weeks.
- A built index on the clone links at least 90% of the literal table writes.
- The feedback mean over the 50 PRs after steps 1–3 is recorded beside 6.7, whichever way it moves.

## Constraint

- Every change in the anchor repo is proposed to its maintainers and waits for their go.
- Anchor data stays on the anchor host: counts, ratios and structure only (R2.4).
