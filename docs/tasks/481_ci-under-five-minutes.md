---
id: 481
slug: ci-under-five-minutes
title: "CI under five minutes"
phase: 2
milestone: "Maintenance"
status: done
depends_on: []
---

## Goal

A PR's CI answers in about five minutes, not twelve. The required checks keep their names, and
every test still runs on both Pythons.

## Finding

- Nearly all the time was pytest: 703 s of a 12 min `lint · type · test (py3.12)` job. Setup and
  every other job took under 2.5 min.
- `pytest-xdist` alone is not enough. On 4 pinned cores, `-n 4` took 552 s locally (~380 s on a
  runner).
- The default `--dist load` splits a file across workers, and two files fail that way: their tests
  share state in order. `--dist loadfile` keeps each file whole, and they pass.
- The status-budget test counted the temp path. An xdist worker path (`popen-gw0/`) or a `+dirty`
  build pushed the payload past 545 chars. That has nothing to do with the product.

## Change

- `ci.yml`: the suite now runs in 4 shards per Python, each `pytest -q -n auto --dist loadfile`.
  - `lint · type (pyX)` runs beside the shards.
  - The aggregate job keeps the ruleset's required name `lint · type · test (pyX)`, so no
    ruleset edit is needed.
- `tests/conftest.py`: with `CA_TEST_SHARD=i/n`, the suite is split by whole files, longest file
  first (LPT), weighted by `tests/shard_weights.json`.
- `scripts/shard_weights.py`: rebuilds those weights from a JUnit report.
- `scripts/gate.sh`: runs the same `-n auto --dist loadfile`. Measured here: 16 workers 328 s,
  against about 1,030 s serial.
- `tests/test_mcp_server.py`: the budget test swaps the host-only `index_root` and `server_build`
  for fixed stand-ins.
- `pytest-xdist` is added to the `dev` extra and locked.

## Proving tests

`tests/test_test_shards.py`:
- the 4 shards partition the collected suite exactly;
- `ci.yml` runs the shard count the test checks;
- every weighted file exists;
- the LPT split is deterministic;
- a bad spec is refused.

## Ledger

No mango lifecycle and no dispatch. The main loop is unmeasured.
