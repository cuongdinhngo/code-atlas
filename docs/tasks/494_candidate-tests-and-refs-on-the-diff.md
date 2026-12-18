---
id: 494
slug: candidate-tests-and-refs-on-the-diff
title: "0.15 child 3: candidate tests and verify_refs, scoped to the diff"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: [493]
---

> Child 3 of epic [484](484_factory-structural-sensor.md)'s 0.15 step. Base and head come from
> [`design/review-change.md`](../design/review-change.md) row 3 (488): no base needed, both read the
> live index at head.

## Goal

For a change `base..head`, name the tests that exercise what it touched, and the references in
docs and instruction files that the change left pointing at a moved or gone symbol or path. Both
are scoped to the diff, never to the whole repo.

## Why

- 492 lists the changed symbols and 493 the callers left outside the diff. A reviewer still has to
  ask "which tests should run?" and "which doc now lies?". Both answers exist today, but only
  repo-wide or from a path list the caller assembles by hand.
- `candidate_tests.build_candidate_test_report` already seeds from `changed_indexed` paths, and
  `verify_refs` already reports moved/gone references. Neither takes a `base..head` change.

## Scope / Deliverables

1. Feed 492's changed paths (the same changed and drifted set 493 uses) into the candidate-test
   report; the evidence rows and `unmeasured` reasons stay as the report defines them.
2. `verify_refs` scoped to the diff: only references whose target is a symbol or path the change
   removed, moved or re-signed. Analysis decides whether this is a filter on the existing rows or a
   seed from 492's verdicts.
3. Expose both beside 492/493's whole-diff form in `code-atlas query`, without a new MCP tool. The
   tool is child 5.

## Acceptance criteria

- On a fixture repo with two commits, a changed function with a test that calls it lists that test;
  a test that reaches no changed symbol is not listed. Two runs give the same rows (R4.2).
- A doc that names a symbol the change removed is reported; a doc that names an untouched symbol
  is not, even if `verify_refs` repo-wide would report it for another reason.
- A change touching only unindexed files answers with the report's `unmeasured` reason, never an
  empty pass (R5.6).

## Constraint

- `contract_version` stays 21; no store change (R1.4); no language branch (R1.1); comments ≤ 3 lines (R7.5).
- The stamp, the JSON schema and the exit codes are child 4's. This ticket adds no schema version.
