---
id: 485
slug: factory-scope-decisions
title: "Record the factory-sensor scope decisions (Q1–Q7) and reposition PLAN §1 and AGENTS"
phase: 2
milestone: "Factory sensor 2027"
status: todo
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

| # | Question 🧑 | Proposed |
|---|---|---|
| Q1 | Allow a read-only CI mode (exit code and job summary; no write token, no comment)? | Yes |
| Q2 | Lift "distribution deferred" so code-atlas can ship through the mango marketplace? PyPI stays closed (433). | Yes |
| Q3 | Restate the edit-loop rule as "hint, never block by default" (`--guard refuse` stays opt-in)? | Yes |
| Q4 | Who decides auto-merge for the doc-reference change class? | mango; code-atlas gives the verdict only |
| Q5 | When are the 📊 bars set? | Within 14 days of each one's baseline |
| Q6 | Is a language under the RESOLVED-share bar warn-only, the PHP anchor included? | Yes |
| Q7 | Pillar 2 and the wiki kit (465, 479, 480) in 2027? | Freeze new features; run the 479/480 pilot only off the critical path |

- PLAN §19: one entry with the seven verdicts.
- PLAN §1 and AGENTS "What this is": one sentence on the sensor role, paid for by removing the text
  it supersedes.
- README: no change until 0.15 ships something to say.

## Acceptance criteria

- Every question has a recorded verdict and a date.
- `tests/test_doc_size_budget.py` and `tests/test_agent_chain_budget.py` pass with no ceiling raised.

## Constraint

- No verdict is written by an agent. A missing answer leaves the row open.
- R7.6: every line added to PLAN or AGENTS removes the line it supersedes.
