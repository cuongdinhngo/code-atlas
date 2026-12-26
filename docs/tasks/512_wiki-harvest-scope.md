---
id: 512
slug: wiki-harvest-scope
title: "Wiki harvest: read only the epics and tickets the config names"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [469, 476]
---

## Problem

`harvest` always reads the whole Jira project. A pilot on a private project needs a few epics, and must not
pull the rest onto disk.

## Fix

- `tracker.scope: {"epics": [...], "tickets": [...]}`, config `schema_version` 2. Version 1 is unchanged.
- An epic is itself, its children and their sub-tasks. Epics and tickets are a union. `since` applies on top.
- The filter is in the JQL. Each named key is asked for alone, because Jira fails a whole `key in` list on one
  bad key without naming it. `parent in` finds direct children only, so it runs twice.
- `harvest` cuts `anchors/` and `records/` to the tickets it kept and writes `harvest.json`. `anchor`,
  `records`, `fit` and `weekly` refuse shards harvested under another scope or `since`.
- GitHub refuses the key. Its adapter reads the whole repo because `anchor` needs every pull request.

## Acceptance

- AC1: the JQL for epics, tickets, both and none; with none it is byte for byte the query sent before.
- AC2: a key that is malformed or of another project is a bad config, and never reaches the tracker.
- AC3: a named key that is missing, unreadable or not an epic is an error naming it; nothing is written.
- AC4: a ticket that leaves the scope leaves every shard the kit writes; `lint` reports its fragments.
- AC5: `fit` prints the scope; `weekly` says when it changed.

## Known limits

- Jira leaves out a child this login may not read, and does not say so. Only a named key can be reported.
- A child in another project is counted in `harvest`'s output, not read.
- `issuetype.hierarchyLevel` decides what an epic is. A reply without it is trusted.
