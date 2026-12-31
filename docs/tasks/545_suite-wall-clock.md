---
id: 545
slug: suite-wall-clock
title: Cut the time of the suite, the gate and CI
phase: 2
milestone: "Maintenance"
status: in-progress
depends_on: [543]
---

## Goal

The local Linux gate and CI's longest job take clearly less time, with every test still run and no check loosened.

## Finding

Measured 2026-12-31 in the Linux test image, 11 workers of a 16-thread laptop.

- `pytest` is 677 to 748 s of a 12 to 20 minute gate. CI answers in 3 min 21 s to 4 min 10 s; its longest job is shard 2/4 (up to 231 s).
- `tests/shard_weights.json` is from 481: 276 of 454 test files have no weight. Four files hold 31% of the weighted time.
- `tests/test_wiki_stale.py` runs 184 s alone, 152 s of it CPU. Three of its tests spend 40 of 45 s inside 21 starts of
  `python -m code_atlas.query`, about 1.9 s each. The adapters and git take under 1 s together.
- `python -m code_atlas.query --help` takes 1.9 s and imports 1,511 modules; `import code_atlas.indexer` takes 0.2 s. The
  difference is `fastmcp`, imported at the top of `query.py`, `ref_check.py`, `tools/prompts.py` and `main.py`.
- Users pay the same 1.9 s: hooks and the wiki kit start this command for each question.

## Scope / Deliverables

- A mode of `code-atlas query` that asks no MCP tool does not import `fastmcp`.
- The slowest test files stop repeating the same expensive set-up where the tests do not need their own copy.
- `tests/shard_weights.json` is rebuilt from a fresh whole-suite report, and CI's shards are balanced by it.
- The gate prints where its time went (seconds per step), so the next slow step is seen without a profile.

## Acceptance criteria

- `code-atlas query --snapshot-symbols`, `--changed-since`, `--linked-files`, `--table-uses`, `--verify-refs`,
  `--undocumented`, `--adoption` and `--curated-code` import no `fastmcp`: a test proves it for each.
- Payloads and exit codes of `code-atlas query` are unchanged.
- The whole suite, same image, same 11 workers, before and after, with the same tests collected (new ones added): the
  measured seconds are recorded here, and the time falls by at least 25%.
- `scripts/gate.sh` prints `GATE GREEN` on the head, and prints seconds per step.

## Constraint

- No test is removed, skipped or loosened. No new dependency.
- `fastmcp` stays the only way a tool is asked: `--batch`, `--tool` and the claim modes still go through the server.
