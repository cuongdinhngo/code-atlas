---
id: 467
slug: wiki-kit-skeleton
title: "Wiki kit skeleton: package, CLI, config, shards"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [466]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K2** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K2 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

`wiki_kit/` package, `code-atlas-wiki` console script, config loader + schema check, monthly JSONL shards; R4.1 and R2.4 gates extended to `wiki_kit/`.

## Acceptance criteria

`--help` lists the commands; a bad config fails loud; a shard round-trips byte-identical.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
