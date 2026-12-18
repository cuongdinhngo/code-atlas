---
id: 495
slug: weak-assert-lint
title: "A lint refuses a lower-bound or truthiness assert on a count in a fixture test (483 E1)"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

> Track E1 of epic [483](483_verification-and-field-gaps.md). Needs no anchor: the evidence is this
> repo's own test suite.

## Goal

A test over a fixed fixture asserts the exact count it expects. A bare `> 0` / `>= 1` / truthiness
check on `total_count` or `len(...)` is refused by a lint, unless an allowlist entry gives the reason.

## Why

- **483 (AST scan of 10,213 asserts, 2026-12-06):** 52% are exact equality, about 18% are weak, and
  88 are bare `> 0` / `>= 1` checks on fixed fixtures (e.g. `tests/test_ambiguous_qname.py:85`).
- A lower bound on a fixture passes when a change silently drops rows: the class of regression B's
  shadow diff exists to catch, caught here at the test instead.

## Scope / Deliverables

1. **Re-verify at kick-off:** re-run the scan; the 88 is from 2026-12-06 and the suite has grown.
2. The lint: an AST check over `tests/` flagging a lower-bound (`> 0`, `>= 1`, `!= 0`) or truthiness
   assert on `total_count` or `len(...)`. Analysis decides how "fixture test" is told apart from a
   test over a real or sampled repo, where a floor is correct.
3. Run it from `scripts/gate.sh` and `ci.yml` together (`tests/test_ci_and_gate_agree.py`).
4. Burn down: each hit becomes an exact assert, or an allowlist entry with a one-line reason.

## Acceptance criteria

- The lint is seen failing first on a planted weak assert, then passing (R6.5).
- After the burn-down the lint reports 0 un-allowlisted hits; the allowlist count and the number
  converted are both stated in the PR.
- A converted assert still passes on the fixture (the exact value is read from a run, never guessed).

## Constraint

- No product code changes; a hit that is a real bug becomes its own ticket, not a fix here.
- Comments ≤ 3 lines (R7.5). If the burn-down passes ~40 files, split: lint + allowlist here, the
  conversions in a follow-up.
