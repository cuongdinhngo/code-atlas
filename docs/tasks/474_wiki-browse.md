---
id: 474
slug: wiki-browse
title: "Wiki browse read side: show, retrieve, render"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [471]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K8a** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K8a of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

`show`, `retrieve`, `render` in D4's order: explanation, *Before you change it*, collapsed evidence.

## Acceptance criteria

A fixture question renders explanation → before-change → collapsed evidence.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
