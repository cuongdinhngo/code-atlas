---
id: 473
slug: wiki-lint
title: "Wiki lint"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [471]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K7b** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K7b of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Lint on citations, verbatim quotes, excluded keys, `--retest A..B`, coverage.

## Acceptance criteria

Lint fails on an uncited unit, a quote not in its ticket, and an excluded key.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
