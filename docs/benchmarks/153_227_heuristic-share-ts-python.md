# 153 · 227 — HEURISTIC `CALLS` share on the PHP, TypeScript and Python samples

**Status:** run, pinned public samples, via `scripts/edge_health_report.py --only <sample>`.
**Tickets:** task 153 and task 227 (phase-1 archive). The README quotes the
2026-12-23 table (R6.7); the older runs moved here when phase 1's task files and token ledger left the repo.

## TypeScript — `ky`, 2026-08-27, after 153

```
before (promotion off): all edges=7781  HEURISTIC=4434 (57.0%)  unknown_receiver=4424
after  (promotion on) : all edges=7777  HEURISTIC=4209 (54.1%)  unknown_receiver=4199
```

225 member calls promoted HEURISTIC→RESOLVED (57.0% → 54.1%). The residual is dominated by
return-type-of-call (fluent-chain) receivers — the file-at-a-time limit, not a checker gap.

## Python — `flask` @ d318b683471101618febed18996405ad26462110, 2026-09-08, after 227

CALLS HEURISTIC **83.9% → 82.2%** (5908 → 5709, **−199**).

## All three languages, one denominator — 2026-12-23, `main` at `4d02702c`, Docker

PHP figures, in the README's order: 1.5% · 4.1% · 13.4%.

| Sample | Language | HEURISTIC / all edges | HEURISTIC / `CALLS` |
|---|---|---|---|
| `laravel_app` | PHP | 6 / 475 (1.3%) | 5 / 337 (**1.5%**) |
| `brick_math` | PHP | 91 / 4312 (2.1%) | 91 / 2215 (**4.1%**) |
| `symfony_demo` | PHP | 106 / 1942 (5.5%) | 106 / 792 (**13.4%**) |
| `ky` | TypeScript | 4207 / 7990 (52.7%) | 4207 / 6238 (**67.4%**) |
| `flask` | Python | 2183 / 7369 (29.6%) | 2165 / 3453 (**62.7%**) |

**The README mixed two denominators until this run.** Its PHP (1–4 %) and TypeScript (54.1%) figures
were shares of all edges, printed under a "share of `CALLS`" heading; only Python's 82.2% was a share
of `CALLS`. `edge_health_report.py` prints the all-edges share; the `CALLS` share is
`SELECT confidence_tier, COUNT(*) FROM edges WHERE kind='CALLS' GROUP BY 1` on the same index.

Flask's `CALLS` total fell too (about 6,945 → 3,453), so 82.2% → 62.7% is not one ticket's gain. This
run does not attribute it. The report exits 1 on `flask`: 18 `READS` / `WRITES` / `DELETES` edges have
no named cause in its table. That does not change a count.
