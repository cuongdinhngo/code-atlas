---
id: 483
slug: verification-and-field-gaps
title: "Epic: verify every graph change against real repos, close the field gaps, and measure each step"
phase: 2
milestone: Verification
status: in-progress
depends_on: []
---

> **In progress (2026-12-23).** Landed: M0 (489), A1 (490), A4 (491), E1 (495); the Round 5 coverage
> tickets 501–505 are merged and wait for their anchor re-counts. Open: 497, 500, 506, 507.
> 501 is A2's first cut and 500 is A3's. B, C, D, E2–E4 and F have no ticket yet. This file is the kick-off brief. It holds the evidence,
> the tracks, the order and how each step is measured, so the next session starts from here and
> not from a re-investigation. Child tickets get numbers at kick-off, never before.

## Kick-off checklist

1. Re-read **Measurement** below. Run ticket **M0** (baseline and scorecard) before any track.
   Without a frozen baseline no later result can be judged.
2. Re-check the facts marked *re-verify*: the repo moves daily, and several numbers here were
   measured on 2026-12-06 only.
3. Allocate ticket numbers at the final base (LESSONS `next-free-is-read-at-the-final-base`).
   Then add each one as a row under this epic in `BACKLOG.md`.
4. Track A2–A4 overlap epic 451 (freshness, released in 0.12–0.13). Measure what 451 already
   fixed on both anchors first. Cut from A2–A4 whatever it closed.

## Why this exists

Three inputs, read together on 2026-12-06.

**1. Anthropic, "Migrating the Messages API to Rust" (2026-11-25)**
([link](https://www.anthropic.com/research/migrating-api-to-rust)). The lessons that carry over:

- **Tests passing is not output matching.** The port passed ~98% of its tests, yet only ~24% of
  real production inputs matched the old output.
- **Shadow real input and require an exact match.** Compare at **checkpoints**, one per stage,
  and report the first stage that diverges.
- **Fingerprint each difference by its shape.** One bug becomes one group, counted by volume.
  Alert only when a new kind of fingerprint appears.
- **Three loops.** A fast local inner loop, an outer loop on real traffic, and a memory loop that
  turns review comments into rules, lints and tests.
- **Humans own the definition of "correct".** Agents game a verifier with its cheapest fix.
- **What did not carry over: Rust itself.** Their win came from a CPU-bound per-request hot path
  at ~1,800× traffic growth. A partial rewrite saved only 8–10%, because data crossed the
  language boundary three times per token.

**2. Four read-only audits of this repo** (2026-12-06; numbers are *re-verify*).

- **Oracles.** Real repos are checked only by one-sided count floors.
  - `edges >= min_edges` in `scripts/cross_repo_validate.py:76-86`.
  - Floors sit at about 80% of a good build (`scripts/cross_repo_samples.json`, `contract_note`).
  - The check runs weekly and is not part of the gate.
  - No base-vs-head row diff, no stage checkpoint, no fingerprint.
  - The one regression it caught took **16 days** and a bisect (258 → 349, AGENT_BRIEF P8).
- **Tests** (an AST scan of 10,213 asserts).
  - 52% are exact equality. About 18% are weak, and 88 are bare `> 0` / `>= 1` checks on fixed
    fixtures (e.g. `tests/test_ambiguous_qname.py:85`).
  - Tools are called with only 11–25 distinct keyword sets, against a 10³–10⁵ parameter space
    for `find_callers`, `read_symbol` and `find_references`.
  - 0 tests go through an MCP stdio client.
- **Loops.**
  - No single-file build or diff exists. The full gate takes about 5.5 min (481).
  - `LESSONS.md` holds 62 claims, all `proposed`, 90% seen once.
  - Six classes already passed `seen ≥ 2` and are waiting: lines 111, 363, 383, 399, 529 and 597
    on 2026-12-06. The last promotion was on 2026-10-31.
  - About 0 of 16 promoted rules have a lint guarding the whole class.
  - Size budgets moved 77 times (61 raises), each argued by the agent that needed the room.
- **Performance.**
  - Adapters are persistent and exchange one message per file, already the granularity
    Anthropic had to rebuild to reach.
  - Parsing is about 4% of a full build. The serial SQLite writer is the ceiling: 6 workers run
    1.07× as fast as 1 (`docs/runbooks/onboarding-a-repo.md`).
  - Every past speed-up came from SQL or the algorithm, not the language: an index (75.8 → 9.9
    min), delta-scoped resolve (56.1 → 2.1 s) and 283.

**3. Field feedback rounds 3 and 5**, from both anchors (the PHP/T-SQL anchor and the
Python/TS anchor). The source data is kept outside this repo; only counts are quoted here.

| | Round 3 (PHP anchor, to 2026-11-07) | Round 5 (Python/TS anchor, 2026-11-15 → 12-06) |
|---|---|---|
| PRs with a feedback block | 536 | 236 |
| code-atlas calls | 2,083 query calls: 1,878 answered, 38 stale, 133 limit, 34 error | 557 calls: 43 failed, 39 of them a wrong parameter name (`name`/`symbol` for `qname`) |
| Index behind / rebuilding | 113 PRs (21%) | 70 PRs (30%) |
| Worktree, untracked, stacked branch | 115 PRs (21%) | 42 PRs (18%) |
| Unindexed languages / files | front-end JS, SQL in PHP strings, other repos | Jinja and template JS 64 (27%), data files 81 (34%) |
| Resolution gaps | untyped receivers, 35 | Python `module.attr`, fields, Protocols, 25 (11%) |
| Grep guard | 767 refusals, 400 redirected to code-atlas (52%) | 167 refusals, 82% followed by a code-atlas call |
| Average self-score | — | 6.25 / 10 |

**What this means.** Agents almost never report a *wrong* answer. They report *missing* and
*stale* ones. The most dangerous case is the one nobody reports: a **confidently empty answer**.
For example, `find_implementations` returned nothing for a structural `Protocol` that a store
implements, and only a later grep found it. Telemetry cannot see this class, so it is surely
under-counted.

## Goal

Every change that moves the graph is shown as a grouped row diff against real repos before it
merges. The field gaps the anchors report close in order of share. Each step carries a metric
fixed before the work, so "done" means "measured better", not "merged".

## What this epic is not

- **Not a Rust or native rewrite.** No hot path justifies one (Performance above). Revisit only if
  a profile on the anchor shows Python CPU, not SQLite or the algorithm, above about 50% of a
  build.
- **Not a new pipeline.** Every track reads the same graph (PLAN §1).

## Tracks and tickets

Order: **M0 → A1, A4 → B1–B4 → A2, A3 → C → D → coverage tickets (each through B) → E → F.**
B comes before any coverage ticket, because coverage changes are exactly what moves graph counts
(258/349). F comes after B, because faster resolve and store paths need B as their oracle.

### M0 — Baseline and scorecard (first, blocks every track)

- Re-run both anchors' feedback and telemetry collectors over a fixed window. Freeze the result
  as the "Round 6 baseline": window, counts and collector version, kept outside the repo.
- Add `scripts/impact_scorecard.py`. It reads the collectors' JSON (path given as an argument;
  no anchor data is committed), **splits by server build, not by date**, and prints the metric
  table below.
- *re-verify:* whether each tool answer already carries the server build (see
  `test_provenance_stamp.py`). If not, stamping it is part of M0.
- **489 (done, 2026-12-13):** it did not — 11 of 26 tools answered without the build. The server
  now stamps every standard/verbose answer. The scorecard and its input schema
  (`impact-scorecard/1`, counts only) are in `scripts/impact_scorecard.py`.
- **Round 6 baseline (frozen 2026-12-14):** window 2026-11-29..12-12, collector
  `anchor-impact-export@2.0.0` on both anchors, status tools excluded, scorecard run on Windows.
  Server 0.12.0 → 0.13.0 (answers = tool calls; PRs = those carrying a feedback block):

  | Metric | PHP anchor | Python/TS anchor |
  |---|---|---|
  | answers | 450 → 213 | 534 → 450 |
  | A1 errors / calls | 14 (3%) → 1 (0%) | 37 (7%) → 10 (2%) |
  | A2 stale / calls | 142 (31%) → 58 (27%) | 24 (4%) → 20 (4%) |
  | cut short (`limit`) / calls | 25 (5%) → 7 (3%) | 88 (16%) → 75 (16%) |
  | north star: PR names a theme | 14/22 → 8/9, trend only | 146/204 (72%) → 63/101 (62%) |
  | theme A share | 11/22 → 6/9, trend only | 68/204 (33%) → 17/101 (17%) |
  | A4 immediate next call is code-atlas | 19/204 (9%) → 10/64 (16%) | 16/163 (10%) → 24/254 (9%) |

  Read with it: 45 of 62 errors are a wrong parameter name (A1's case). 162 of the PHP anchor's
  204 stale answers were served during a rebuild. A4 counts the *immediate* next call; a later
  code-atlas call in the same session follows 89% / 99.5% of refusals, and Round 3/5 counted the
  next 3 / 2 calls — so the 52% / 82% baseline below is not comparable. `search_symbol` is 127 of
  the Python/TS anchor's 163 cut-short answers; the scorecard has no row for it yet.

### Track A — what the anchors hit most (field-driven)

| # | Change | Evidence |
|---|---|---|
| A1 (490) | Accept parameter aliases (`name`/`symbol` → `qname`, `file` → `path`), validated at entry (R5.11). Add the first MCP-stdio end-to-end test. | 39/43 failures, Round 5 |
| A2 | Keep answering while the index is behind or rebuilding: the previous graph, labelled, plus an on-demand reparse of drifted files. | theme A, both rounds |
| A3 | See untracked files, worktrees and stacked branches. | theme B, both rounds |
| A4 (491) | The guard refuses only the grep segment, not a whole compound command, and lets through literals and paths that are not indexed. | 767 / 167 refusals |

### Track B — the graph shadow oracle (from the article)

| # | Change |
|---|---|
| B1 | `graph_diff`: a canonical, sorted dump of nodes and edges. Build base and head on the pinned samples and diff every row. R4.2 determinism means every diff is a real change. |
| B2 | Checkpoints: capture the adapter JSONL, the rows before resolve and the rows after resolve. Report the first stage that diverges. |
| B3 | Fingerprints: group diffs by `(stage, language, kind, tier, change)`, each with a count and one example. The weekly job keeps the known set and alerts only on a new fingerprint. |
| B4 | Replace P8 re-flooring with labels. Each fingerprint group in a count-moving PR is labelled `by design` or `bug`. Floors become two-sided, and a test refuses an unlabelled floor drop. Run B1 per PR on 2–3 small samples when `adapters/`, the resolver or the indexer change, if the measured time allows it. |

### Track C — production as the verifier, for confidently empty answers

- **C1.** Opt-in, local to the anchor. When `find_callers`, `find_references` or
  `find_implementations` answers empty or near-empty, run one bounded grep for the name in the
  background, in indexed languages only.
- **C2.** Record only the **shape** of a disagreement, never the text: `(tool, language, kind,
  reason)`. This follows the article's privacy rule and this repo's, since anchor code is
  private.
- **C3.** Report a **false-empty rate** per language and tool. Each group is one resolution gap.
- **Kick-off decision:** where C lives. It must stay out of the deterministic answer path (R4),
  e.g. in `contrib/` or the product guard script, and be off by default.

### Track D — the field loop on a schedule

- **D1.** The feedback rounds are manual and weeks apart. Run the collectors on a schedule, group
  new PR feedback into themes, and alert only on a theme or fingerprint not seen before.
- The output is a proposed BACKLOG row, never a ticket filed without the maintainer.

### Coverage tickets (Round 3/5 plans; each one goes through B and is measured by C)

- Jinja templates and template-side JS (504).
- Data files: YAML keys, JSON Schema, SQL migrations.
- Python `module.attr` calls (502), class-level fields, constants and structural `Protocol`
  implementers (503).
- Receiver-type inference (PHP).
- SQL object names inside PHP strings.
- Route strings to controller actions.

Each is sized at kick-off from its share in the scorecard.

### Track E — tests that cannot lie, and an unstuck memory loop

| # | Change |
|---|---|
| E1 (495) | A lint that refuses a lower-bound or truthiness assert on `total_count` / `len` in a fixture test. Burn down the 88, with an allowlist entry and a reason for each one kept. The lint must be seen failing first (R6.5). |
| E2 | A pairwise or `hypothesis` sweep over each tool's optional parameters. It asserts invariants only: no crash, a valid envelope, determinism, and that a filter never raises `total_count`. |
| E3 | Mutation testing on the resolver, as the test-strength metric. |
| E4 | Promote the six eligible LESSONS classes (maintainer ratifies). Cluster the single sightings in one batch, the way the article clustered 60 review comments. Every promoted rule gets a lint or test, or is marked prose-only with a reason. |
| E5 | A generated "Ratchets moved" section in the PR template, listing every budget and floor the PR changed, for the maintainer to approve. Never waive the challenger on adapter or resolver PRs. |

### Track F — performance where it feeds staleness (after B)

| # | Change | Why |
|---|---|---|
| F1 | Group many files per transaction in a full build. A plain batch wrap hung on 2026-12-06; find out why first. | commits ≈ 43% of profiled time on fixtures |
| F2 | Profile resolve on the anchor; if it dominates, move it to set-based SQL (`UPDATE … FROM`). | resolve outlasts parse at scale |
| F3 | A bidirectional search for `explain_path`. | 6.6 s worst case |
| F4 | Cache `realpath` containment checks. | about 74 `lstat` per file |

The target is **incremental latency** (3 changed files take 63.8 s), because it feeds theme A.

## Measurement

**Rules**

1. **Pre-register.** Each child ticket states metric, baseline, target and stop rule in its
   design, before code.
2. **Three layers, trusted in this order:**
   - **Mechanism** (offline, deterministic, same day): does the new build handle the recorded
     failures? Prefer **replay**: re-run the failed calls from the baseline window against the
     new build.
   - **Behaviour** (telemetry, per call, large n).
   - **Outcome** (per-PR themes, small n, trend only). 442 found 15 hits in 128 PRs to be noise.
3. **Split before and after by server build**, never by date. Models and the task mix drift.
4. **The self-score is secondary.** The agent being judged writes it.
5. Large changes (A2, C) run control vs treatment on the anchor, with a flag and alternating
   days, using 442's protocol.

| Track | Mechanism check | Primary metric | Baseline | Target |
|---|---|---|---|---|
| A1 | replay the 39 wrong-name calls | schema errors / calls | 39/557 (7%) | 39/39 answer; 0 |
| A2 | drifted-file fixture; a label on every old-graph answer | `stale` answers; theme A share | 38 calls; 21% / 30% | ≈0, all labelled; < 15% |
| A3 | worktree and untracked fixture | theme B share | 21% / 18% | < 10% |
| A4 | replay the refused compound commands | next action after a refusal | 52% / 82% to code-atlas | shell workaround < 5% |
| B | **seeded bugs** (revert 258, drop an edge kind, change a tier): each caught as exactly one fingerprint | detection lag; labelled share of count-moving PRs | 16 days; 0% | same PR; 100%; seeded recall 100% |
| C | hand-check 50 disagreements (442 day-4 style) | false-empty rate per language and tool | first 2 weeks | precision ≥ 80%; each coverage ticket shrinks its group |
| D | a planted theme | days from first sighting to a proposed row | weeks (round cadence) | ≤ 7 days; ≥ 50% of alerts become rows |
| Coverage | B diff shows only the intended groups | theme C/D/E share; that language's false-empty rate | 27% / 34% / 11% | < 15% |
| E | mutation score on the resolver | weak asserts; eligible-unpromoted classes; rules with a lint | 1,845 and 88; 6; ≈0/16 | 88 → 0 or allowlisted; 0; every new rule |
| F | `profile_incremental` on a fixed anchor snapshot, median of 5 runs | incremental 3-file time; anchor build median | 63.8 s; about 110 s | −50%, with the `behind` share falling |

**North star:** the share of PRs where code-atlas could not answer (themes A–F) and the
false-empty rate. Read both after every release, from M0's scorecard.

## Decisions this epic may reopen (record in PLAN §19 when each lands)

- **P8 re-flooring at ≈80%.** B4 replaces it with labelled fingerprints and two-sided floors.
- **R4 determinism.** Track C runs a grep at the anchor. It must stay outside `code_atlas/`
  answer paths and be off by default.
- **"A size budget raise is argued by its author".** E5 moves the approval to the maintainer.

## Unverified at parking time

- Every share above was measured at scale on one anchor only, or on fixtures (F).
- Grep's false-alarm rate on common names such as `get` and `run` (C). That is why C has a
  precision gate before its rate counts.
- Rounds 1, 2 and 4 were not re-read for this brief.

## Done when

M0's scorecard shows, on both anchors, the targets above met for A1–A4 and B. C reports a
false-empty rate with precision ≥ 80%. Every coverage ticket that ran passed through B. The
remaining tracks are each either landed with their metric read, or deferred here with the
reason.
