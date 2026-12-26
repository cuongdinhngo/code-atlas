---
id: 515
slug: wiki-agent-guide
title: "Wiki skills: an agent knows how to use scope, redaction and the records"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [514]
---

## Problem

An agent in a consumer repo reads the plugin's skills, not this repo's docs. The skills did not say how to add a
scope or redaction to a config that exists, what a `code-only` or redacted wiki can answer, or that `/wiki` and
`impact` see no ticket until `records` has run and the index has a `records` block.

## Fix

- `/wiki-init`: section 7 changes an existing config, section 8 runs `records` and connects it to the index.
- `/wiki`: what a scope, `code-only` and `redact` mean for an answer.
- `/wiki-extract`, `/wiki-compile`: placeholders are kept, and never joined across tickets.

## Acceptance

- AC1: section 8's own rules block and toml line, on a synthetic `code-only` repo, make `retrieve` and
  `before-change` list the ticket and none of its text.
