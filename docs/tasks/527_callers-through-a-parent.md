---
id: 527
slug: callers-through-a-parent
title: Follow callers through a parent class or interface
phase: 2
milestone: null
status: done
depends_on: [511, 521]
---

# 527 — Callers through a parent

## Problem

A call names the type it was made on, so it links to the parent's method. Asked for the method that overrides it,
`find_callers` returned no callers, although that method may be the one that runs.

## Decisions

- **The parent's callers follow the direct ones**, each with `through_parent: "<Parent::method>"`, for every class,
  interface and trait above that declares the method. `total_count`, the test counts and the tiers include them;
  `through_parent_count` says how many they are.
- **A caller that also calls the method itself is one direct row.**
- **Left out, because the method cannot run there:** a call on a sibling class, `parent::m()` from an override, and
  a private, static or constructor member.
- **A deeper walk applies this at each hop.** The tier rules stay as they were.
- **Read from the graph when asked.** No new edge and no rebuild: the edge already keeps the receiver's type.

## Limits

- The row says the method *may* run. The graph does not know which class the caller was given.
- A late static call (`static::m()`) is not followed.
- `impact` and `explain_path` do not follow parents yet.

## Acceptance

- [x] AC1: callers through a class, an inherited class and an interface are listed and marked; siblings are not.
- [x] AC2: paging, `exclude_tests`, the argument filter and the counts cover both groups.
- [x] AC3: a deeper walk goes on from such a caller; an edited file's caller is kept.

Proving: `tests/test_through_parent.py`.
