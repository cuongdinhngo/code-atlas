---
id: 479
slug: wiki-pilot
title: "Wiki pilot on the repo fit picks"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [478]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K12** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K12 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Pilot in the repo `fit` picks, run in that repo's session. Stop rule (written in 465): under 100 tickets linked to a commit, or tier A+B under 30 % — not a fit, pick another, spend nothing.

## Acceptance criteria

Zero repo-specific code added to the kit; spend within +20 % of the quote; lint 0 errors.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
