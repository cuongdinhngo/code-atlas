# Design — `review_change(base, head)` from one index

> Part of code-atlas's **design record**: *why* 484's 0.15 children read base and head where they do.
> The numbers below are task 488's measurement, re-taken by `scripts/measure_review_change.py`; it
> is not a rule book (→ [`ENGINEERING_RULES.md`](../ENGINEERING_RULES.md)) and not task status
> (→ [`BACKLOG.md`](../BACKLOG.md)).

**Answer: base is a snapshot file, head is the live index.** Base = a `code-atlas-symbols/2` snapshot
— `/1`'s per-symbol fingerprint plus each symbol's RESOLVED inbound call sites — exported from the
index while it sits at the merge-base. Head = the same index after an incremental build to head.
One database, at most one rebuild, and every finding RESOLVED or `not_seen`.

## Measured (2026-12-17)

Host: Windows 11, 16 CPU, Python 3.13.14, `contract_version` 21. Each column is one run of
`python scripts/measure_review_change.py --root <checkout> --diffs 10,50,100` on a fresh full build.

| Quantity | this repo (`cf907db1`) | pydantic (pinned `2261ae19`) | anchor 1 — PHP | anchor 2 — Python/TS |
|---|---|---|---|---|
| index: files / nodes / edges | 858 / 14,031 / 81,665 | 447 / 17,444 / 79,577 | 14,347 / 186,045 / 1,711,623 | 1,264 / 22,590 / 99,122 |
| `/1` export: time, raw, gzip | 0.17 s, 3.9 MB, 0.47 MB | 0.20 s, 4.7 MB, 0.47 MB | 2.30 s, 56.3 MB, 5.1 MB | 0.24 s, 6.7 MB, 0.67 MB |
| `/2` callers pass: time, call sites | 0.59 s, 18,978 | 0.54 s, 5,168 | 354.7 s, not reported | 0.82 s, 16,813 |
| `/2` export: time, raw, gzip | 0.76 s, 6.0 MB, 0.70 MB | 0.74 s, 5.4 MB, 0.52 MB | 357.0 s, 99.3 MB, 8.0 MB | 1.06 s, 8.7 MB, 0.85 MB |
| `compare`, 10 largest files | 0.06 s (1,471 symbols) | 0.17 s (4,574 symbols) | 1.06 s | 0.23 s (7,818 symbols) |
| incremental, 10 files | 4.4 s | 4.6 s | 288.3 s (resolve 156.0 s) | 1.51 s |
| incremental, 50 files | 25.3 s | 11.1 s | 290.5 s (resolve 146.3 s) | 1.67 s |
| incremental, 100 files | 43.9 s (29.5 s on an earlier run) | 11.0 s | 267.9 s (resolve 144.2 s) | 1.76 s |
| `graph.db` as built: raw, gzip | 47.4 MB, 9.4 MB | 48.5 MB, 8.4 MB | 1,782 MB, 264 MB (live index) | 160.3 MB, 31.6 MB |
| `graph.db` after the three runs | 67.7 MB, 15.8 MB | 55.3 MB, 9.9 MB | 1,782 MB, 263 MB | 160.3 MB, 31.4 MB |
| cache restore, hosted runner | pending (X2) | pending (X2) | pending (X2) | pending (X2) |

Read it as: the snapshot side costs under a second and under 1 MB gzip on both; the head side is the
incremental build, and it is the number that decides every bar.
**X1, the anchor run (one run each, on each anchor's live index, not a fresh full build):** on the
Python/TS anchor (2026-12-19) every row is under 2 s. The PHP column's incremental, index and DB rows
are the re-run after [496](../tasks/496_incremental-resolve-at-anchor-scale.md) (2026-12-20, `95ecb4dc`);
before it an incremental took 665–680 s, resolve ~540 s of it. **The PHP head side still does not hold
at 10–100 files:** 268–291 s, because a touched file re-parses every file that targets its qnames
([498](../tasks/498_incremental-dependents-fan-out.md)). A 1-file edit resolves in 5.2 s (was 212.6 s).
Its `/2` rows are from 2026-12-19; the callers pass takes 354.7 s there. Re-run: (1) `code-atlas-build --full`, (2)
`python scripts/measure_review_change.py --root <anchor checkout> --diffs 10,50,100`, (3) paste the
report's counts and timings into the anchor column (the report holds no path, R2.4).

Every incremental row touched the number of files it names (the report's `diff_files`). Timings vary
run to run on one host — this repo's 100-file build took 29.5 s and 43.9 s on two runs — so a bar is
set from the anchor's numbers over several runs, never from one.

Two findings the numbers carry. **pydantic resolves 5,168 call sites of 79,577 edges**: most of its
inbound calls are HEURISTIC, so a removed symbol there is mostly `not_seen`, never a pass — the
per-language warn-only rule in 484 is load-bearing. **Incremental runs leave free pages**: the DB
grew 14–43% over three runs, so a CI cache must store the DB as built, never as left by a job.

## Base and head per 0.15 child

| # | 0.15 child (484) | Base | Head | Measured here | Host |
|---|---|---|---|---|---|
| 1 | changed symbols, base..head | `/2` snapshot, `symbol_changes.snapshot` + the callers pass | live index after incremental; `compare()` | export 0.76 s / 0.74 s; compare 0.06 s / 0.17 s | this host |
| 2 | callers outside the diff | the snapshot's RESOLVED `callers` per removed or changed symbol | each caller must still exist in head and sit outside the diff → RESOLVED finding; HEURISTIC or no caller → `not_seen` | 18,978 / 5,168 RESOLVED call sites carried | this host |
| 3 | candidate tests + `verify_refs` on the diff | none needed: both read one revision | live index at head (`candidate_tests.py`, `tools/verify_refs.py`) | incremental 4.4 s / 4.6 s at 10 files | this host |
| 4 | stamp, schema, exit codes, shared fixture | the snapshot's `rev` = merge-base SHA | the index's `last_commit` = head SHA | stamp read in 0 extra passes (both are meta keys) | this host |
| 5 | `code-atlas review` + MCP `review_change` | a `/2` file the caller passes (or the author's exported one) | the server's own index | 10 files: 4.4 s incremental + 0.06 s compare | this host |
| 6 | ratchet baseline `--fail-on new` | the previous run's finding set, a file beside the snapshot | this run's findings | 0 index passes beyond child 2's run (4.4 s / 4.6 s at 10 files) | this host |
| 7 | retrospective validation, ≥ 50 merged PRs | per PR: check out the merge-base, incremental, export `/2` | check out the PR head, incremental, compare | per PR ≈ two incrementals: 2 × 11.0 s / 43.9 s at 100 files; PHP anchor 2 × 268–291 s until 498 | this host |

Child 1 needs the `/2` format: the callers pass is one batched `edges_by_targets(…, RESOLVED)` read
per 500 symbols, so `/2` adds a read through `GraphStore` and **no store change** (R1.4). X1: the
pass takes 354.7 s on the PHP anchor and 0.82 s on Python/TS. At PHP scale a dedicated store query
is where the time goes back.

**CI (Q of 484, W3).** Per PR: restore the cached base DB built on the merge-base (same OS as the
runner — `core.autocrlf` changes the bytes the digest hashes, so a DB from another OS reparses every
file), export `/2`, incremental to head, compare. The 389 overlay is the fallback when no cached DB
exists; it parses at most `OVERLAY_PARSE_CAP = 25` files (`code_atlas/overlay.py:38`) and its edges
are HEURISTIC, so everything it answers is `not_seen`. **X2's measurement:** a throwaway
`workflow_dispatch` that (1) builds the anchor-sized sample, (2) `actions/cache/save` its
`graph.db`, (3) in a second job restores it and times the restore, ten times; record p50 and p90.

## Rejected alternatives

| # | Alternative | Why rejected |
|---|---|---|
| A1 | two databases, one per revision | doubles the build: 2 × the anchor's cold 1,008 s, and two 47–48 MB DBs per repo here, where the snapshot side is 0.70 MB gzip and under a second |
| A2 | overlay-only head | caps at 25 parsed files (`overlay.py:38`) and answers HEURISTIC only (389), so a 50- or 100-file diff overflows it and no finding could be RESOLVED |
| A3 | wait for the 0.17 RESOLVED overlay | 484 puts the 0.15 children first and lists 488 as never-cut; the incremental head measured here — 4.4–4.6 s at 10 files — already answers at RESOLVED. On the PHP anchor it is 288 s, so this holds there only once 498 lands |

## The stamp

Every `review_change` result carries `{"schema": "code-atlas-review/1", "merge_base": <sha>,
"head": <sha>, "contract_version": 21, "snapshot_format": "code-atlas-symbols/2"}`. The review JSON
takes its own version (`code-atlas-review/1`, R3.5) and names `contract_version` beside it, so either
changing is visible. A second reviewer reproduces the author's run by checking out `merge-base`,
building, exporting `/2`, checking out `head`, incremental, and comparing finding sets: same three
SHAs/versions → same rows (R4.2). Where a finding is a single tool answer (a caller list),
`query --verify-claims` already re-asks it and reports `holds | not_held | unverifiable`
(`code_atlas/query.py:136`) — child 4 reuses it for that row rather than adding a second re-check.

A snapshot format change is not a contract change; nothing here changes the adapter contract, so
`contract_version` stays 21. Bars: the 10-file time bar and the CI per-PR p90 bar are the
maintainer's, set from these rows. **Deferred by the maintainer (2026-12-19):** X3 waited for 496 and a
re-run of X1; both landed 2026-12-20, and the PHP 10-file head is now 288 s; 498 landed, its anchor re-run is pending.
