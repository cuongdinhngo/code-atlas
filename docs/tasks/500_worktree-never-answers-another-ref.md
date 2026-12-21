---
id: 500
slug: worktree-never-answers-another-ref
title: "A query from a linked worktree is never answered, unqualified, from another branch's checkout"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

> From Round 5 (Tiny Studio, PRs #317–#645, 2026-12-06..12-20). The only class in that round where
> code-atlas gave a wrong answer, not a missing one.

## Goal

An agent working in a linked worktree never gets a plain `no_such_symbol` or `no_matches` that was
computed from the index checkout's other branch. It gets the worktree's answer through the overlay
(389), or a reason that says the caller's checkout is unknown.

## Why

- **#404:** `find_callers Pipeline._lesson_target` answered `no_such_symbol` and
  `find_references MAX_VIDEO_S` answered `no_matches`, with
  `answered_about_ref: feat/starters-syllabus-v2`. The agent's worktree held both names. It fell
  back to Grep. Same class: **#409, #640**.
- The agent read the empty answer as the truth. The `answered_about_ref` field was there, but the
  `reason` was a confident miss.
- **Mechanism (to re-verify at kick-off):** with no client roots and no `CA_CALLER_ROOT`,
  `caller_checkout` returns `None` (`code_atlas/ref_check.py:201`). `attach_ref_check` then leaves
  the answer unchanged (`ref_check.py:233`), so neither the overlay (`overlay.py:147`) nor
  `ref_mismatch` applies.

## Scope / Deliverables

1. Reproduce: two linked worktrees on different branches, the server rooted at one of them, a
   client that sends no roots, and a query for a name that exists only in the other worktree.
2. Decide the route (design gate). Candidates:
   - the plugin's session hook passes the session's checkout, so `caller_root` is set;
   - when roots are unknown and the repository has more than one worktree, a miss gets a weaker
     reason (`caller_checkout_unknown`) that names `caller_root` as the call that lifts it.
3. Let a query name a ref (`origin/main`) only if step 2 shows a cheap route. Otherwise split it out.

## Acceptance criteria

- In step 1's fixture, the query answers from the caller's worktree, or its reason is not
  `no_such_symbol` / `no_matches` and it names how to get the worktree's answer.
- A single checkout with no linked worktrees answers exactly as today (R4.2).
- An MCP-stdio test covers the "no roots" client.

## Constraint

- No language branch (R1.1). Git access stays in `gitutil.py`. Comments ≤ 3 lines (R7.5).
- A new `reason` value goes through `nav_result.py` and the conformance tests.
