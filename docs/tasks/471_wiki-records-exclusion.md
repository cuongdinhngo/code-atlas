---
id: 471
slug: wiki-records-exclusion
title: "Wiki records export and exclusion gate"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [470]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K6** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K6 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Records export (407) and the exclusion gate: a gitignored hidden-keys file.

## Acceptance criteria

An excluded key reaches no record, page, answer, log or count; a missing exclusion file fails loud.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
