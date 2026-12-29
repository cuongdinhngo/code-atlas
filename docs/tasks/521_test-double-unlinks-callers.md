---
id: 521
slug: test-double-unlinks-callers
title: A method of the same name in a test no longer unlinks production callers
phase: 2
milestone: null
status: done
depends_on: [393, 498]
---

# 521 — A test double unlinks production callers

## Problem

1. A call whose receiver has no known type links by name, and only while one method of the language has that
   name. A test double with the same method was a second one, so every such production call lost its link.
2. `unresolved_receivers` counted a call on an untyped variable and left out a call on what another method
   returns (`Account::current()->canSeePrices()`), so the answer showed fewer gaps than there were.
3. An incremental build kept the links a full build of the same files drops, and the reverse after a delete.

## Decisions

- **A call outside test code never means a test's method.** The role is the stored `is_test`. A call from
  test code still sees both roles, so a double keeps it ambiguous.
- **The tier stays `HEURISTIC`.** A name match is not proof, and two production classes that share a name
  still leave the call unlinked.
- **An unlinked call counts in both spellings**, bare or `…()::name`, and both are listed as candidates.
- **A delta compares who holds each name, before and after its parse.** A method no longer alone re-parses
  the files that link to it; a name one method now holds alone re-tries the calls waiting on it.

## Limits

- A test the path convention and the adapter both miss is production code here.
- A call through an interface or a parent class is not followed to the implementation.

## Acceptance

- [x] AC1: a test double leaves three production calls linked, all `HEURISTIC`.
- [x] AC2: with a second production class the three calls are unlinked, listed, and counted as three.
- [x] AC3: full and incremental builds hold the same call rows when either file is added or deleted.

Proving: `tests/test_same_name_in_test.py`.
