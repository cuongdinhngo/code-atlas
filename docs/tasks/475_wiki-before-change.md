---
id: 475
slug: wiki-before-change
title: "Wiki before-change and check-answer"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [474]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K8b** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K8b of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

`before-change` from `impact` plus records; `check-answer`.

## Acceptance criteria

`check-answer` refuses an unresolved ref; `before-change` lists only graph-resolved items on the fixture.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
