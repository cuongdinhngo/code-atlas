---
id: 472
slug: wiki-stale-capabilities
title: "Wiki stale flags and capabilities.toml"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [470]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K7a** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K7a of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Strong/weak stale flags from fingerprints (384); the `capabilities.toml` writer.

## Acceptance criteria

A fixture edit flips the strong/weak flag as the spec states; `capabilities.toml` is written deterministically.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).
