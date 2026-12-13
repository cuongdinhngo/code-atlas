---
id: 486
slug: high-stakes-paths
title: "Declare high_stakes_paths in .harness.json"
phase: 2
milestone: "Factory sensor 2027"
status: todo
depends_on: []
touches: [.harness.json, docs/tasks/486_high-stakes-paths.md]
---

## Goal

A diff that touches the contract, the store, the release or the security workflows is routed to
mango's heavier review tier.

## Why

mango can review high-stakes paths more strictly, but this repo has never declared any:
`high_stakes_paths` is absent from `.harness.json`. Without it, mango's scope/drift sensor has no
blast-radius target here.

## Scope / Deliverables

- Add `high_stakes_paths` to `.harness.json`. Proposed list 🧑:
  - `code_atlas/contract.py`
  - `code_atlas/store.py`
  - `.github/workflows/release.yml`
  - the workflows `SECURITY_STANDARD.md` names
- The maintainer approves the final list.

## Acceptance criteria

- `/mango:doctor` passes.
- A diff touching `code_atlas/store.py` is classified as high-stakes, and one touching only `docs/`
  is not. Show both once.

## Constraint

- The config change only. No mango file is edited from this repo.
