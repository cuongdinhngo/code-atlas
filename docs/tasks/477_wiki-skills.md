---
id: 477
slug: wiki-skills
title: "Wiki plugin skills"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [473, 475, 476]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K10** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K10 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Plugin skills `/wiki`, `/wiki-init`, `/wiki-extract`, `/wiki-compile`, `/wiki-lint` in `contrib/claude-code/plugin/skills/`.

## Acceptance criteria

R2.4 green on the skills; `/wiki-init` writes a config and runs `fit`.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
