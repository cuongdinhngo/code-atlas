---
id: 508
slug: wall-clock-test-rounds
title: "Wall-clock tests measure best-of-N under a loaded gate, bounds unchanged"
phase: 2
milestone: Verify
status: done
depends_on: []
---

## Problem

The local gate runs `pytest -n auto --dist loadfile`, and that load alone pushed two wall-clock tests past
their bounds on the maintainer's Docker host, parking two fleet tickets gate-red (503, 505) on code they
never touched:

- `tests/test_install_skew.py::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout` — 10.21–10.23 s
  against `HOOK_TIMEOUT` 10 s; the same test alone runs in 4.8 s. Best of 3 rounds.
- `tests/test_build_progress.py::test_the_progress_write_is_bounded` — 0.0198 s per publish against 0.01 s;
  passes in isolation. Best of 5 rounds.
- `tests/test_profile_incremental.py::test_phase_times_cover_named_phases_and_sum_near_wall` — the phase sum
  fell outside 15% of wall in this PR's first container gate, the two above green. One profile run.

## Fix

Raise the sample count, never the bound. `tests/timing.py::fastest` already takes the best round and stops
at the first round under the bound, so a quiet host still pays one round; only a loaded host pays more.

- The three hook tests that assert `seconds < HOOK_TIMEOUT` used `HOOK_ROUNDS = 6` (#263); the follow-up
  below replaced it.
- The progress-write test uses `rounds=15`.
- The phase-sum test profiles up to three times and keeps the first run inside the 15% bound.

## Acceptance

- AC1: no bound changes — `HOOK_TIMEOUT` stays 10 s and the per-publish bound stays 0.01 s, `WALL_TOLERANCE` stays 0.15.
- AC2: the container gate (`scripts/gate.sh --docker`) is `GATE GREEN` on the host that went red.

## Out of scope

Isolating timing tests from the `-n auto` load (a serial xdist group) — `--dist loadfile` does not honour
groups, and the best-of-N helper is the repo's existing answer to a loaded host.

## Follow-up (2026-12-22): time the hook, not the launch

Best of 6 did not hold: 505's container gate went red on two hook tests, at 10.04 s and 13.7 s. Under steady
load no round is fast. Silent-boot at two busy loops per CPU: `main` 15.8–17.4 s, 505 13.6–22.1 s, so 505
is not the cause.

The load stretches the interpreter's launch, not the hook. The tests still run the installed console script for
its output, and now time `state.main` in-process, which keeps every wait the hook makes. Bound unchanged, 10 s.

| Silent-boot, `main` image | Seconds |
|---|---|
| Alone | 3.02 |
| Loaded, three runs | 3.31 · 3.30 · 3.27 |
| Mutant: the probe waits 12 s | 12.01, red |
| Mutant: the probe never gives up | 30.02, red |

Rejected: CPU seconds plus the probe's bound. CPU time inflated under load too (up to 20.8 s), and the
never-gives-up mutant passed. **Given up:** a slower interpreter launch or import no longer fails these tests.
