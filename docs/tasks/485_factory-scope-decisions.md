---
id: 485
slug: factory-scope-decisions
title: "Record the factory-sensor scope decisions (Q1–Q7) and reposition PLAN §1 and AGENTS"
phase: 2
milestone: "Factory sensor 2027"
status: done
depends_on: []
---

## Goal

The maintainer decides each question below, and the decision lands in PLAN §19 before any 0.15
child starts. The docs that frame the product as "a tool an agent asks" also describe "a sensor a
change is checked by".

## Why

Three standing rules were written for a lookup-only product: no PR/CI work, distribution deferred,
and nothing in the edit loop. The epic (484) needs each one reopened in the decision log, not
quietly overridden. The guard hook already bends the third rule.

## Scope / Deliverables

Decided by the maintainer on 2026-12-12. "Best approach" means the maintainer delegated the choice
of wording to the proposal and approved it.

| # | Question | Verdict |
|---|---|---|
| Q1 | Allow a read-only CI mode (exit code and job summary; no write token, no comment)? | **Yes, but deferred.** Refined the same day: the primary channel is PR review, run by the author before the PR and re-run by a second reviewer. CI waits for 488's numbers |
| Q2 | Ship through the mango marketplace? | **No code-atlas work.** mango lists code-atlas from its own side; PyPI stays closed (433) |
| Q3 | Edit-loop rule | **Best approach:** hooks hint, never block by default; `--guard refuse` stays opt-in |
| Q4 | Who decides auto-merge for the doc-reference class? | **mango where the repo runs mango, otherwise a human.** code-atlas never decides; it supplies the evidence |
| Q5 | When are the 📊 bars set? | **Best approach:** by the maintainer, within 14 days of each one's baseline |
| Q6 | Warn-only under the RESOLVED-share bar? | **Best approach:** per repo × language, read from that repo's own `edge_health_by_language`, so the PHP anchor is included |
| Q7 | Pillar 2 and the wiki kit in 2027? | **Pillar 2 is frozen** (maintenance only; it has not proven useful). **The wiki kit stays a 2027 direction:** 479–480 judge it and close 465 |

- PLAN §19: one entry with the seven verdicts.
- PLAN §1 and AGENTS "What this is": one clause on the sensor role. PLAN §14 is condensed now that
  Pillar 2 is frozen; that pays for it.
- README: no change until 0.15 ships something to say.

## Acceptance criteria

- Every question has a recorded verdict and a date.
- `tests/test_doc_size_budget.py` and `tests/test_agent_chain_budget.py` pass with no ceiling raised.

## Constraint

- No verdict is written by an agent. A missing answer leaves the row open.
- R7.6: every line added to PLAN or AGENTS removes the line it supersedes.

## Working-doc ledger

| Phase | Spend |
|---|---|
| Whole ticket | 0 dispatches; main loop only (decisions asked in conversation, docs edited directly), unmeasured |
