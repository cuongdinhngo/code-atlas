---
id: 468
slug: wiki-github-adapter
title: "Wiki tracker adapter: GitHub (read-only)"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [467]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K3** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K3 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

GitHub Issues + PRs through `gh`, read-only, into the ticket schema; owns the shared schema test 469 reuses.

## Acceptance criteria

Synthetic raw pages map to the ticket schema; the adapter has no write verb.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
