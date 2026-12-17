---
id: 493
slug: callers-outside-the-diff
title: "0.15 child 2: callers outside the diff — RESOLVED becomes a finding, anything else not_seen"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: [492]
---

> Child 2 of epic [484](484_factory-structural-sensor.md)'s 0.15 step. Base and head come from
> [`design/review-change.md`](../design/review-change.md) row 2 (488). The input is 492's changed-symbol set.

## Goal

For each symbol a change removed or changed, judge the RESOLVED callers it had at base. A caller
that still exists at head and sits outside the diff is a finding: the change reached code the author
did not touch. Every symbol that cannot be judged that way answers `not_seen`, with a reason. It never
answers "ok".

## Why

- 492 lists what changed, each row with the callers it had at base (`callers_base`). Nothing yet
  says which of those callers the change left behind. A caller outside the diff is where a removed or
  re-signed symbol breaks code nobody re-read.
- 484 blocks only on RESOLVED (R5.6). An empty or HEURISTIC-only answer must read as "not seen",
  never as "no impact". pydantic carries 5,168 RESOLVED call sites of 79,577 edges (488), so on many
  repos `not_seen` will be the common answer, and it has to be honest.

## Scope / Deliverables

1. From 492's verdicts (statuses `removed`, `moved`, `signature_changed`, `body_changed`): each base
   caller is checked against head.
   - The caller's qname must still resolve in the live index.
   - Its file must be outside the diff (the changed and drifted paths 492 used).
   - Both true → a finding row carrying the symbol, its status, and the caller's qname, file and line.
2. `not_seen` rows, each with a reason from a closed set:
   - the base is a `/1` snapshot, so it carries no callers;
   - the symbol had no RESOLVED caller at base;
   - every caller is gone at head, or sits inside the diff.
   One row per symbol; never silent.
3. Expose it beside 492's whole-diff form in `code-atlas query`, without a new MCP tool. The tool is
   child 5.

## Acceptance criteria

- On a fixture repo with two commits, a removed function with a RESOLVED caller in an untouched file
  gives one finding naming that caller. The same caller edited in the same change gives no finding,
  and the symbol reads `not_seen` with its reason. Two runs give the same rows (R4.2).
- A symbol whose only base caller was HEURISTIC, and a `/1` base, each read `not_seen` with a
  distinct reason. Neither is a finding, and neither is an empty pass.
- A caller deleted at head is not reported as a finding.

## Constraint

- `contract_version` stays 21; no store change (R1.4); no language branch (R1.1); comments ≤ 3 lines (R7.5).
- Block only on RESOLVED; an empty answer never passes as "ok" (R5.6).
- The stamp, the JSON schema and the exit codes are child 4's. This ticket adds no schema version.
