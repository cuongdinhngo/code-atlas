---
id: 469
slug: wiki-jira-adapter
title: "Wiki tracker adapter: Jira (read-only)"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [467, 468]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K4** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K4 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Jira REST GET only, ADF → text, changelog, into the ticket schema.

## Acceptance criteria

Passes 468's shared schema test; the adapter has no write verb.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
