---
id: 517
slug: delete-links-and-rule-lines
title: "DELETE links like any write, and a rule's write names its file and line"
phase: 2
milestone: "Graph quality"
status: done
depends_on: [364]
---

## Problem

A `keyed_calls` pilot on a large PHP + T-SQL repo linked 1,717 of 1,760 rule edges with no wrong link in the sample,
and showed three gaps:

- 1,739 of 2,174 SQL `DELETES` edges were unlinked, 1,046 of them a bare name whose `dbo.` table is indexed.
  The case-insensitive, default-schema link (215) covered `WRITES` and `ALTERS` only.
- A rule's `WRITES` / `DELETES` row carried no file or line, so two writes in one function read the same.
- A build that only re-applied changed rules exited 3, "nothing to do".

## Fix

- `DELETES` joins the kinds that take 215's link, unique match only. A name two schemas hold stays unlinked.
- `find_references` places a rule write at its source's file and the call's line. A source declared in two files
  names neither.
- The build exits 0 when `rules_reapplied` is true.
- README: stop every server before an upgrade on Windows, and how to repair a broken install.

## Acceptance

- AC1: `DELETE FROM t` links to `dbo.T`, and the link survives an incremental that re-parses the table.
- AC2: two rule writes in one function are two rows with their own lines, quoted by `include_source`.
- AC3: changed rules exit 0; the next build exits 3.

## Left out

- SQL after a `DECLARE` in a PHP string: two cases, not reproduced yet.
- A table added later does not link the bare writes already waiting in other files until a full build. `WRITES`
  has the same limit.
