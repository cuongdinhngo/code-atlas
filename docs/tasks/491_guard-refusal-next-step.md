---
id: 491
slug: guard-refusal-next-step
title: "After a grep-guard refusal, the next call is a code-atlas query, not a shell workaround (483 A4)"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

## Goal

When the grep guard (`code-atlas-guard`, 454) refuses a search, the agent's next call is the
code-atlas query that lifts the refusal. It should not be a reworded grep or another shell command.

## Why

**Round 6 (483 M0, window 2026-11-29..12-12):**

| Anchor | Refusals | Immediate next call: shell | Immediate next call: code-atlas | Any later code-atlas call in the session |
|---|---|---|---|---|
| PHP | 280 | 202 (72%) | 29 (10%) | 250 (89%) |
| Python/TS | 417 | 366 (88%) | 40 (10%) | 415 (99.5%) |

- The agent does reach the index in the end, but only after one or more shell detours. Each detour
  is a wasted call and a chance to act on a grep answer instead.
- **Round 3/5's 52% / 82% is not this measure.** It counted a code-atlas call within the next 3 / 2
  calls, so it is not a baseline for the immediate-next figure.

## Scope / Deliverables

1. **Re-verify at kick-off.** 483's original A4 is partly shipped already:
   - the product guard allows names the index does not hold (`code_atlas/hooks/guard.py:158`);
   - so for each anchor, check whether it runs the product guard or its own older copy.
2. Classify the refused calls from the Round 6 window by shape, as counts only:
   - plain grep;
   - compound command (`&&`, `|`, `;`);
   - grep for a literal or a path;
   - the call that follows each refusal.

   A `PreToolUse` deny applies to the whole Bash call, so "refuse only the grep segment" is not
   available as such. Decide from the counts.
3. Make the refusal actionable:
   - the deny text names the exact call to make (`search_symbol` with the refused name);
   - it says that a reworded grep stays refused.
4. Collector: also count "code-atlas within the next 2 / 3 calls" after a refusal, so later
   rounds can be read against Round 3/5.

## Measurement (pre-registered, 483 rules)

| Layer | Check | Baseline | Target |
|---|---|---|---|
| Mechanism | replay the refused commands from the window against the new guard | — | each one refused with the named call, or allowed for a stated reason |
| Behaviour | immediate next call after a refusal is shell | 72% · 88% | < 5% shell workaround |

**Stop rule:** if the immediate shell share does not fall below 50% on both anchors in the first
build after release, the deny text is not the lever. Re-read the shapes from step 2 before changing
anything else.
