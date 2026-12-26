---
id: 484
slug: factory-structural-sensor
title: "Epic: code-atlas as the factory's structural sensor — a change in, a resolved verdict out (0.14 → 1.0)"
phase: 2
milestone: "Factory sensor 2027"
status: deferred
depends_on: [485, 486, 487, 488, 489]
---

> **Stopped 2026-12-25 after 0.15 child 3 ([510](510_agent-support-direction.md)).** A screen of 600 merged
> PRs on the PHP anchor found 0 breaking signature changes with a RESOLVED outside caller. Reopen when
> a merged PR breaks a caller the graph had RESOLVED.

> **Kick-off brief (2026-12-12).** Children 485–489 are numbered because their shape is known now.
> Every later child gets its number when the step before it lands (the 0.15 tickets after 488's
> design), never earlier (LESSONS `next-free-is-read-at-the-final-base`).

## Goal

code-atlas takes a change (`base..head`), fails closed on facts it has RESOLVED, and says plainly
what it could not see. One graph serves it at **PR review, twice**: the author runs it before opening
the PR, and a second reviewer re-runs it to verify. CI is deferred behind a feasibility gate.

## Why

The evidence was gathered outside the repo on 2026-12-08 (four research notes, one per area). It
says:
- **Graph context helps localisation and cost, not correctness.** Resolve-rate gains against a good
  agentic-grep baseline are not significant (preprint, p = 0.087). A verifier is the role that
  stays open.
- **Agents do not reach for tools unprompted.** One study had zero calls in 58% of trials, even
  when told to use the tool. Usage here is unmeasured (300).
- **Static call graphs are precise but incomplete** (PyCG: ~99% precision, ~70% recall). So block
  only on "this edge exists", and never on "nothing found".
- **Teams keep gates that fail only on new violations** (a ratchet), and drop gates that fail on
  the whole repo.
- **No MCP tool takes a diff today.** `impact`, `check_architecture_rules` and
  `diff_architecture` take paths, names, the whole index or two manifests. `code-atlas query`
  exits 0 for any answer.
- **Signal varies by language.** HEURISTIC share of `CALLS` is 1.5–13.4% on the PHP samples, 67.4% for
  TS, 62.7% for Python (2026-12-23), and about 83% on the PHP anchor (`runbooks/onboarding-a-repo.md`). A RESOLVED
  verdict will be sparse wherever that share is high.

## Scope / Deliverables

Each step has an exit gate, and each step is one release.

| Step | Release | Children | Exit gate |
|---|---|---|---|
| W0 | — | 482, 485 (done) | `gate.sh --docker` GATE GREEN; Q1–Q7 recorded in PLAN §19 |
| Own sensors | 0.14 | 486, 487, 489 (done), 483-E4 | 489's baseline exists; a `store.py` diff counts as high-stakes; 487 has logged ≥ 1 week |
| `review_change` | 0.15 | 488, 492–494 (done); child 4 is next | runs on this repo's PRs; ratchet green on old debt and red on a new violation; retrospective precision published |
| Honesty | 0.16 | 483 B1–B4 and C, then the precision table and HEURISTIC reduction (PHP anchor first) | the per-tool, per-language table is published; languages under the bar are warn-only |
| In the loop | 0.17 | RESOLVED worktree overlay (with 483 F), a 3–5 tool profile picked from 487's data | overlay time and usage are at or above their bars |
| PR review and doc drift | 0.18 | the two checkpoints (mango's review phase; a plugin skill for a repo without mango); the doc-reference change class | both checkpoints run on this repo and one sample, and the second reproduces the first; the class's verdict is defined for mango or a human to act on |
| Decide | 1.0 | 442 protocol, real-agent A/B, outcome join | the exit criterion below |

**Why PR review, not CI (2026-12-12).** A CI runner starts with no index: a cold build of the
anchor takes 1,008 s, and a cached restore plus incremental is unmeasured. At review, the author's
index is already at head and a reviewer's base index is kept fresh by 451's hooks. A finding reaches
the person or the mango phase that decides (Q4). Each accept or dismiss there is the dismissal rate
1.0 needs. **The run is a fixed step of the review, never a tool an agent may skip.**
**CI stays deferred** until 488's numbers show a per-PR p90 under a maintainer-set bar on the anchor.

**Beside the steps, off the critical path (Q7):** the wiki kit's 479–480 judge it and close 465.
Pillar 2 is frozen.

**The 0.15 children, in order** — base and head per child, measured: [`design/review-change.md`](../design/review-change.md):
1. Changed symbols, base..head — **done (492)**.
2. Callers outside the diff (RESOLVED becomes a finding; HEURISTIC or empty becomes `not_seen` with
   a reason, never "ok") — **done (493)**.
3. Candidate tests (`candidate_tests.py`) and `verify_refs` scoped to the diff — **done (494)**.
4. The freshness stamp, a versioned JSON schema, exit codes 0/1/2/3, and one fixture shared with
   mango. The stamp pins the merge-base SHA, the head SHA and `contract_version`, so the reviewer's
   re-run is comparable to the author's (R4.2), via `--verify-claims` where it fits.
5. `code-atlas review` and the MCP tool `review_change`.
6. The ratchet baseline (`--fail-on new`).
7. **Retrospective validation:** run `review` over ≥ 50 merged PRs on the anchor and on this repo,
   and match its findings against fix commits in the 30 days after. This gives a precision figure
   without waiting for mango's outcome ledger.

**Cut order if a step runs > 3 weeks late:** PHP runtime-trace recall → API-break-by-client → graph
patch suggestions → 483 D → 483 E1–E3 → the PostToolUse hint hook.
**Never cut:** 482, 489, 488, the 0.15 children 1–5 and 7, the precision table, warn-only per
language.

## Acceptance criteria (1.0 exit)

- RESOLVED `review_change` findings have a dismissal rate below a maintainer-set ceiling
  (Google's bar is 10%), measured on **≥ 50 findings**.
- At least one class of escape the tests missed is shown, either by the retrospective run or by
  mango's outcome ledger.
- If either fails, the README is narrowed back to navigation and the map, and PLAN §19 says so.

## Constraint

- R4: no LLM or network in the core. Usage is recorded locally only.
- R1.1: no language branch in the core. R3: a vocabulary or qname change bumps `contract_version`.
- Block only on RESOLVED; an empty answer never passes as "ok" (R5.6).
- CI stays read-only: no write token, no PR comment (424).
- Every 📊 bar is set by the maintainer, within 14 days of its baseline. An agent never picks one.
- Tier 1 is at 99.4% of its budget. Every child pays for what it adds (R7.6).
- **code-atlas decides nothing (Q4).** It supplies the verdict. mango acts on it where a repo runs
  mango, otherwise a human does — auto-merge included.
- What lives on mango's side (the marketplace listing, the challenger reading the JSON, the
  scope/drift sensor, the outcome ledger) is tracked there. Nothing here waits on it.
