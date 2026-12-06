---
id: 482
slug: wall-clock-cost-asserts
title: "Wall-clock cost asserts keep main's container gate red"
phase: 2
milestone: "Maintenance"
status: todo
depends_on: []
---

## Goal

`scripts/gate.sh --docker` on `main` reads `GATE GREEN` again, without loosening what each test
protects: the added cost of the feature it guards stays small.

## Finding

478's container gate at `b1589ada` (2026-12-06) failed its `pytest` job on four wall-clock asserts
alone; everything else, `pip-audit` included, passed. 478 recorded them as a coverage-gap exclusion
that expires when `main`'s container gate passes its `pytest` job.

| Test | Assert |
|---|---|
| `test_install_skew.py::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout` | `seconds < HOOK_TIMEOUT` |
| `test_config_provenance.py::test_the_added_cost_is_one_small_read` | `per_call_ms < 1.0` over 500 calls |
| `test_search_exactness_band.py::test_banding_adds_no_query_and_no_measurable_cost` | `per_call_ms < 5.0` over 200 calls |
| `test_status_during_a_build.py::test_the_probe_costs_one_lock_test_per_call` | `per_call < 0.05` s |
| `test_edge_health_per_language.py::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by` | `per_call_ms < 50.0` over 50 calls |

- The set moves between runs: this ticket's own gate at `7b536dd3` failed the last four rows, and
  `test_install_skew` passed. Fix the family (every `perf_counter` budget in `tests/`), not a list.
- Three were already red in 478's baseline at `2b2241c2`, before its change.
- `test_install_skew` passed in the gate at `da0c0372` and 4 of 4 reruns in the same image: load, not
  code.
- The gate runs `pytest -n auto --dist loadfile` (481), so these asserts share the cores with the
  rest of the suite.

## Scope

Decide per test, and record why: keep the claim but measure it without load (a serial marker, a
retry on a slow sample, a budget relative to a baseline call), or turn a time budget into a count
(calls, reads, lock tests) where the count is the real claim.

## Acceptance criteria

- `scripts/gate.sh --docker` on this ticket's head prints `GATE GREEN`.
- Each listed test still fails when its guarded cost is made large (a sleep or an extra read
  injected in the code under test), shown once per test.
