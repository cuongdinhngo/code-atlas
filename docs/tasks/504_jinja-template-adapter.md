---
id: 504
slug: jinja-template-adapter
title: "A Jinja adapter: macros, blocks and the extends / include / import chain of `.j2` templates"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

From Round 5 (the Python/TS anchor, 2026-12-06..12-20). It was the most repeated idea in
> both phases.

## Goal

Jinja templates are indexed by their own adapter, which follows the Jinja language spec. Agents
can ask which templates extend a base, which ones override a block, and who calls a macro.

## Why

- **Round 5:** 64 phase-1 and 66 phase-2 PRs were blocked by unindexed template code (theme C).
  The `.j2` and template-side JS lines nobody could query roughly doubled.
  - Template blocks and their overrides needed Grep.
  - Five more PRs on `{% block %}` / `{% extends %}` chains, and five on JS inside `.js.j2`.

## Scope / Deliverables

1. `adapters/jinja/`, self-contained, launched via `CA_JINJA_CMD`; read
   `docs/ADAPTER_PLAYBOOK.md` first. Emit:
   - `{% macro %}` as Function; a macro call as CALLS;
   - `{% block %}` as a named member of its template;
   - `{% extends %}` as EXTENDS; `{% include %}` / `{% import %}` / `{% from … import %}` as
     IMPORTS;
   - a child's block onto the parent's same-named block as an override.
2. Design gate: JS inside `.js.j2` and `<script>` blocks of `.html.j2`. Either the Jinja adapter
   emits the JS spans for the JS parser, or it is split out. Adapters never import each other
   (R1.4).
3. Pass the conformance suite (`tests/contract/`) and the playbook's five gates.

## Out of scope (R2: a repo's convention, not a standard)

- Naming a JS file by its folder convention, and reading Python string constants as JS files.
- The ES spec does name an anonymous default export `default`. If the TS adapter does not emit
  that, it is its own ticket.

## Acceptance criteria

- Fixture with a base, two children and a macro file: list the children of the base, the
  overrides of a block, and the callers of a macro.
- Identical input → identical rows (R4.2). Re-run `cross_repo_validate.py` and re-floor (P8).

## Constraint

- No Jinja knowledge in `code_atlas/` (R1.1). Contract vocabulary changes bump `contract_version` (R3).
