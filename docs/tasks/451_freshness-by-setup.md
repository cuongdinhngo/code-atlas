---
id: 451
slug: freshness-by-setup
title: "Epic: installing code-atlas sets up the hooks that keep the index fresh, or says it did not"
phase: 2
milestone: Freshness
status: done
depends_on: [452, 453, 454, 455]
---

## Why this exists

Field report, 2026-11-24, from both anchor projects (the PHP anchor and a Python/TS one): agents stop asking
code-atlas, and the index is often behind HEAD. The two are one problem — a `behind` or
`rebuild required` index refuses or answers stale, the agent falls back to grep, and the habit holds.

What the anchors show:

- **The git hooks have not refreshed once on the PHP anchor:** `.code-atlas/refresh.log` holds 40 runs,
  20 `skipped: coverage_loss`, 20 `skipped: no_usable_adapter`, 0 `refreshed`. The adapter commands
  live in `~/.profile` only; the log carries no time or detail, so which hook context lost them is
  not yet known (452 proves it first).
- **Each anchor wrote its own freshness layer:** `.claude/hooks/code-atlas-session-refresh.sh`,
  `code-atlas-symbol-guard.sh` (the PHP anchor 19 KB, the Python/TS anchor an 11 KB port) and an
  `install-git-hooks` script. The copies already differ.
- **The session hook refreshes only `behind`;** `incomplete` and a contract change wait for a human
  (202, 053), so an upgrade leaves the index on `rebuild required` — this repo, today, at v20/v21.
- **Hooks find the scripts through `PATH`** (`command -v`); a git run from an IDE or GUI may lack it
  and the hook exits 0 silently.

## Goal

Setting up the hooks is the step after install, done by one product command, and an install without
them reports itself as unguarded instead of looking like a working one.

## Tickets (in order)

| # | Ticket | Closes |
|---|---|---|
| 452 | One adapter config every hook context reads; git hooks call absolute paths | the 40 skips |
| 453 | `code-atlas-setup`: install the hooks, report `unguarded` when they are missing | "a broken setup looks like a working one" |
| 454 | The anchors' session refresh and symbol guard become product scripts | the per-anchor copies |
| 455 | Opt-in background full rebuild on contract change or `incomplete` | `rebuild required` that never clears |

## Decisions this epic reopens (record in PLAN §19 when each lands)

- `contrib/git/README.md` / 053: "this project never writes into a user's `.git`" — 453 writes there,
  only on the explicit `code-atlas-setup` command.
- 202 / 053: "nothing auto-rebuilds; the hook does not build" — 455 builds only where setup recorded
  consent, behind 356's shadow index.

## Done when

All four tickets are done, and on both anchors one session start plus one `git pull` leaves
`get_index_status` `current` with no human command, measured on each anchor.

## Done — 2026-12-19

All four tickets merged as #183–#186 (setup docs #187) and shipped from 0.12.0. Both anchors run 0.13.0.
- **PHP anchor: met.** One `git pull` (43 files): the hooks refreshed by themselves in about 10 min
  (258 files reparsed), and `get_index_status` went `behind` → `current` at HEAD with no human
  command. The session was not restarted for the reading.
- **Python/TS anchor: met.** An 8-commit `git pull` ended at 17:49:46, and the hooks wrote `graph.db`
  at 17:49:57, `current` at HEAD (22,590 → 22,951 symbols, 0 parse failures). The pulling session ran
  no build command. The reading is evidence-based (timestamps), not live-polled; accepted by the maintainer.
- **Field notes (PHP):** `code-atlas-setup --check` crashes with `UnicodeEncodeError` on a cp1252
  console unless `PYTHONIOENCODING=utf-8`. It reports `unguarded — setup from another release`
  while `--dry-run` plans no change, so a re-run cannot clear it. `code-atlas --version` starts
  the MCP server instead of printing a version (both anchors).
