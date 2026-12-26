---
id: 513
slug: wiki-code-only
title: "Wiki harvest: keep a ticket's link to the code and none of its text"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [512]
---

## Problem

A pilot tracker holds personal data. `exclude_file` drops the whole ticket, and with it the link to the code.
Error messages also repeated the bad value: `ticket_problems` printed a refused title or body.

## Fix

- `redaction.mode: code-only`, config `schema_version` 2. A row keeps its id, type, state, dates, links and `named`,
  the names in its text that the graph resolves ([redaction.md](../wiki-standard/redaction.md)).
- `harvest` asks the graph with 470's own lookup, so the tiers are those the full text gives.
- `fit` refuses extraction and says why; `lint` and `show` refuse what was written from ticket text.
- `harvest.json` records the mode; every reader refuses rows harvested under another one.
- In every mode a message names a field and a reason, never a value.

## Acceptance

- AC1: a name planted in the title, body, a label, a comment and the changelog reaches no file, stdout or stderr.
- AC2: anchors equal those of mode `off`, `unresolved` aside.
- AC3: switching modes cleans the older rows, or every reader refuses.
- AC4: a refused ticket or tracker reply is described without its value.

## Known limits

- Older commits, an existing index and compiled pages are not cleaned; `harvest` says so.
- `type` and `state` are kept as the tracker names them.
