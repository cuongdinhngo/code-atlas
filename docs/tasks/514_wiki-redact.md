---
id: 514
slug: wiki-redact
title: "Wiki harvest: replace sensitive values in a ticket's text and keep the rest"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [513]
---

## Problem

`code-only` (513) leaves nothing to extract facts from. A tracker with some personal data needs its text kept
readable and its sensitive values out.

## Fix

- `redaction.mode: redact`, with an optional private `terms_file` and the repo's own `patterns`. What is replaced and
  what is not: [redaction.md](../wiki-standard/redaction.md).
- `wiki_kit/redact.py` runs after the hidden-ticket drop and the schema check, before any write.
- The adapters hand over names in mentions and comment authors in memory; no row holds them.
- `harvest` gives older fragments the new placeholders; other rows are cleaned or rebuilt.

## Decisions

- Placeholders match within one ticket only: a shared one would link everything about one person.
- No hash of the terms file is stored, since a short list could be guessed from it. Readers scan the stored
  tickets for a listed term instead.
- A false replacement costs one word; a missed one costs a person's data. Where the two conflict outside code,
  the pattern replaces.

## Acceptance

- AC1: each category is replaced; paths, symbols, keys, commit ids and versions are not.
- AC2: no raw value is in any file, stdout, stderr or error, first run or after a switch from `off`.
- AC3: a changed pattern or terms file stops every reader until the next `harvest`.
- AC4: a missing, tracked or unignored terms file exits 6; a bad line is named by number only.

## Known limits

- A name in free text with no title, role word, mention or listed term is not found.
- Titles, role words and addresses are English only.
