---
id: 502
slug: python-module-attribute-calls
title: "Python: a call through an imported module (`from pkg import mod; mod.f()`) links to `pkg.mod.f`"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

> From Round 5 (Tiny Studio, PRs #317–#645, 2026-12-06..12-20).

## Goal

`find_callers` on a module-level Python function lists the calls made through a module name the
caller imported (`from pkg import mod` or `import pkg.mod as m`, then `mod.f()`), as resolved
edges.

## Why

- **Round 5:** `find_callers` answered `relation_unmodelled_for_language` 21 of 102 times in
  phase 2 (16% in phase 1). Grep found the callers each time.
  - **#339:** `studio.app.publishing.post_requests`, called as `publishing.post_requests(...)`
    from `studio/api/routers/videos.py:256`.
  - **#441:** `publishing.sync` missed `calendar.view` and `videos.video_rows`.
  - Also #340, #404, #453, #487, #641.
- This is how Tiny Studio calls every app service, and it is ordinary Python: the import
  statement binds the module name (language spec, R2).
- **Mechanism (to re-verify):** the call edge exists but the resolver does not link it, so
  `unlinked_calls > 0` turns the miss into `relation_unmodelled_for_language`
  (`code_atlas/tools/find_callers.py:553`). Today the adapter resolves `obj.m()` only through a
  local type binding (`adapters/python/README.md`, CALLS row).

## Scope / Deliverables

1. Fixture covering `from pkg import mod`, `import pkg.mod`, `import pkg.mod as m`, a relative
   `from . import mod`, and an import inside a function body.
2. The adapter names the callee's full qname when the receiver is a name the file bound to a
   module. The core resolver links it as for any qualified call. Decide whether a contract field
   is needed; if it is, bump `contract_version` (R3).
3. Update the CALLS row of the adapter README.

## Acceptance criteria

- `find_callers(pkg.mod.f)` lists each call site in the fixture, tier RESOLVED, `reason: ok`.
- A local variable that shadows the module name does not link (the type table's existing rule).
- The Python/TS anchor's `relation_unmodelled_for_language` count for `find_callers` falls.
  Run `cross_repo_validate.py` and re-floor (P8).

## Constraint

- The adapter parses only (R1.4). No language branch in the core (R1.1). Comments ≤ 3 lines (R7.5).
