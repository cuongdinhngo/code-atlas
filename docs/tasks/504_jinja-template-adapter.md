---
id: 504
slug: jinja-template-adapter
title: "A Jinja adapter: macros, blocks and the extends / include / import chain of `.j2` templates"
phase: 2
milestone: Verification
status: in-progress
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

MANGO WORKING DOC (below this line is NOT part of the raw ticket)

## Session status

- **Last updated:** 2026-12-22
- **Current phase:** finalise
- **Next action:** merge [#268](https://github.com/cuongdinhngo/code-atlas/pull/268) (gate green at `6d7ab389`), then run the gate-4 field round on the Round 5 repo (W1, R7c)
- **Blocked on:** none
- **KEY:** 504 · **work_doc_mode:** embed · Run mode: `/mango:orchestrate` → `autorun 504 --until g2 --base main --defer docs/LESSONS.md` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Base `main@a2c9d1ad` (moved from `dca136a4` after the plan; baseline and greps re-run there); branch `feat/504-jinja-template-adapter`. Contract `.mango/run-contract-504.txt` (parses at
  t0; bound at Gate 2); RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- Budget: call-ceiling unknown (no fresh-token split in `docs/TOKEN_LEDGER.md`); token budget unknown.

## Phase 0 — refine

`PREMISE: 10 reference(s) checked | 0 missing | 2 ambiguous (surfaced, not blocking)`
`RECALL: 4 claim(s) surfaced | 0 by symbol | 4 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 7 unresolved surfaced | 1 want-decision asked | 6 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `docs/ADAPTER_PLAYBOOK.md`, `tests/contract/`, `scripts/cross_repo_validate.py`,
task 483, R1.1, R1.4, R2, R3, R4.2 (`docs/ENGINEERING_RULES.md`), P8 (`docs/AGENT_BRIEF.md`). To be created:
`adapters/jinja/`, `CA_JINJA_CMD`. Ambiguous, not blocking: the Round 5 PR numbers (another repo's) and
"the JS parser" (a prose noun; the TypeScript adapter reads `.js`).

Recalled (advisory): `a-guest-row-needs-its-own-language` (399, embedded JS rows), `inheritance-walk-needs-the-languages-precedence`
(450, the block-override walk), `a-closed-vocabulary-is-checked-by-membership` (421, any new kind), `a-named-value-in-the-ticket-is-the-bar` (457).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| W1 | what evidence closes deliverable 3's "five gates": gate 3 needs a pinned public Jinja sample with floors (none is pinned in `scripts/cross_repo_samples.json`), gate 4 a field round on a real repo (the Round 5 repo is not in this checkout) | want (acceptance bar) | resolved by human (inbox answer — asked to weigh pros/cons and take the best; accepted the recommendation): (1) prove gates 1, 2, 5 and pin one public Jinja repo for gate 3 in this PR; gate 4's field round runs on the Round 5 repo after the merge, 504 open until it lands |
| H1 | JS inside `.js.j2` / `<script>` of `.html.j2` | how | the v18 host→guest `embedded`/`spans` mechanism (`code_atlas/contract.py:43`, `:273-278`; playbook §3) — no adapter imports another (R1.4); design picks in-scope or split-out, both named by the ticket |
| H2 | "override" with no `OVERRIDES` edge kind | how | derived from `EXTENDS` between templates plus the same-named block member by the resolver's hierarchy walk (playbook §1.1 "free"; `code_atlas/tools/symbol_pointers.py:43-46`); node kind at design; a vocabulary change bumps `contract_version` (ticket Constraint, R3.1) |
| H3 | template-name resolution (the loader's search path is not in the template) | how | the "include path from the file's dir or a root + literal tail" mechanism (playbook §1.1, 353/370/373); never a repo directory name (R2.2) |
| H4 | owned suffixes | how | `.j2` / `.jinja` / `.jinja2`, dialect declared (ticket Goal; playbook §6 last bullet); `.html` is not claimed |
| H5 | parser and runtime dependency | how | a tool choice, analysis's (refine Step 3); an adapter may carry its own dependencies, pinned by a committed lock (R8.1, R8.3) |
| H6 | linking Python `render_template(...)` / `get_template(...)` calls to template nodes | how | not in scope: the Goal asks only template-to-template questions, and a framework's render call is a convention (R2.2) that a user's `CA_INDIRECTION_RULES` file already covers (playbook §3, `args` row) |

code graph: search_symbol symbol_pointers — 50 hits (main@88f8b86 index), `code_atlas/tools/symbol_pointers.py` holds the override pointer H2 cites

**Exposure-checker:** 1 ticket-blind dispatch, 2 found — the parser dependency (→ H5) and render-call linking (→ H6).

**W1, verbatim for the maintainer:** *Deliverable 3 asks for the playbook's five gates. This run can prove gates 1, 2
and 5 and re-run cross-repo (P8). Gate 3 needs a public Jinja repo pinned with floors, and gate 4 a field round on a
real repo. Which do you want this PR to prove, and which run after the merge?*

1. **(Recommended)** Prove gates 1, 2 and 5 here and pin one public Jinja repo for gate 3 in this PR; run the gate-4 field
   round on the Round 5 repo after the merge, 504 staying open until it lands — the 496/498 W1 shape. 8/10.
2. Prove gates 1, 2 and 5 here; gates 3 and 4 both after the merge. 6/10: no real-code survival check before merge.
3. All five gates in this PR. 3/10: needs the Round 5 repo on the run's host.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-21 | run 504 in the fleet, plan stage to Gate 2 | maintainer (handover) |
| 2026-12-21 | W1: (1) prove gates 1, 2, 5 and pin one public Jinja repo for gate 3 in this PR; gate 4's field round runs on the Round 5 repo after the merge, 504 open until it lands | by human (inbox answer — asked to weigh pros/cons and take the best; accepted the recommendation) |

## Phase 1 — analysis

`PREMISE: 10 reference(s) checked | 0 missing | 2 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 4 claim(s) surfaced | 0 by symbol | 4 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)

`SECTIONS: 6 found (Goal · Why · Scope / Deliverables · Out of scope · Acceptance criteria · Constraint) | 6 decomposed | ROWS: C=5 R=9 G=2 AC=3`

`CLARIFICATION: 7 raised | 7 self-resolved (cited: 6 by source, 1 by the human's W1 answer) | 0 for human decision`

STRUCTURE: native. W1 is split into one row per clause (R7a–R7c).

### Requirements matrix

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "indexed by their own adapter, which follows the Jinja language spec" | a fifth adapter, spec-driven (R2.1) | in scope |
| G2 | Why | "template blocks … and their overrides needed Grep" | the three AC1 questions answer through tools | in scope |
| R1 | Scope 1 | "`adapters/jinja/`, self-contained, launched via `CA_JINJA_CMD`" | own entry, manifest, README (R8.1) | in scope |
| R2 | Scope 1 | "`{% macro %}` as Function; a macro call as CALLS" | Function node; CALLS from the enclosing block, macro or file | in scope |
| R3 | Scope 1 | "`{% block %}` as a named member of its template" | Method `<path>::<block>` contained by the File | in scope |
| R4 | Scope 1 | "`{% extends %}` as EXTENDS; `{% include %}` / `{% import %}` / `{% from … import %}` as IMPORTS" | four tags, two edge kinds, as named | in scope |
| R5 | Scope 1 | "a child's block onto the parent's same-named block as an override" | H2: the resolver's walk over EXTENDS + same-named member | in scope (one exclusion, Phase 2) |
| R6 | Scope 2 | "JS inside `.js.j2` and `<script>` blocks of `.html.j2`" | H1: in scope, host→guest spans (Phase 2) | in scope |
| R7a | Scope 3 + W1 | "Pass the conformance suite … gates 1, 2, 5 in this PR" | grammar fixtures, a registry row, `edge_health_report.py` | in scope |
| R7b | Scope 3 + W1 | "pin one public Jinja repo for gate 3 in this PR" | a row in `scripts/cross_repo_samples.json` with floors | in scope |
| R7c | Scope 3 + W1 | "gate 4's field round runs on the Round 5 repo after the merge" | post-merge; 504 stays open | deferred (post-merge) |
| AC1 | AC | "list the children of the base, the overrides of a block, and the callers of a macro" | fixture: base, two children, macro file, through the tools | in scope |
| AC2 | AC | "Identical input → identical rows (R4.2)" | two builds hash equal | in scope |
| AC3 | AC | "Re-run `cross_repo_validate.py` and re-floor (P8)" | `--public-only`, floors from the measured run | in scope |
| C1 | Constraint | "No Jinja knowledge in `code_atlas/` (R1.1)" | grep-gated | in scope |
| C2 | Constraint | "Contract vocabulary changes bump `contract_version` (R3)" | no kind is added, so 21 stays | in scope |
| C3 | Out of scope | "Naming a JS file by its folder convention" | not built (R2.2) | out of scope |
| C4 | Out of scope | "anonymous default export `default`" | its own ticket | out of scope |
| C5 | Rulebook R7.2 | "record the task's token spend" | ledger rows | in scope |

### AC validation

| AC | Stated value | Falsifiable form | Verdict |
|---|---|---|---|
| AC1 | children, overrides, callers | `find_implementations(base)` = the two children; `read_symbol(base::content).implemented_by` = both children's `content`; `find_callers(macro)` = its call sites | falsifiable |
| AC2 | identical rows | sha256 of ordered nodes + edges, two `--full` builds, equal | falsifiable |
| AC3 | re-floor | `cross_repo_validate.py --public-only` exits 0 with the new row's floors at ≈80 % of its measured counts | falsifiable |

### Gap analysis

- No adapter owns `.j2` / `.jinja` / `.jinja2`; `shipped_adapters()` reads `adapters/*` (`code_atlas/adapter.py:468-498`), so a new
  directory joins `unconfigured_adapters` and the poke snippet's suffix guard on its own.
- The core picks an adapter by `PurePosixPath(path).suffix` (`code_atlas/indexer.py:1758`): `x.html.j2` reaches `.j2`.
- A Jinja name is relative to the loader's search path, which the template does not hold (H3). `IMPORTS` is
  `repo-relative` with a HEURISTIC `/…` tail fallback (`code_atlas/contract.py:140-145`, `resolver.py:276-304`); `EXTENDS`
  is an FQN kind and has no tail fallback, so an unrooted `{% extends %}` would never link (playbook §6, first trap).
- `implemented_by` walks `EXTENDS` children for a member of the same name, only when the base member is bodiless
  (`code_atlas/tools/symbol_pointers.py:42-100`).
- Host→guest spans exist since v18 (399); PHP's `ScriptRegions.php` is the reference host.

code graph: find_callers code_atlas.resolver._link_by_path_suffix — `code_atlas/resolver.py:201` (`resolve_edges`, RESOLVED), the one call site this change extends.
code graph: find_callers code_atlas.tools.symbol_pointers.implemented_by — `code_atlas/tools/read_symbol.py:536` (`_attach_pointers`), the reader AC1's overrides answer comes through.

`BASELINE: green — 471 passed across the 10 touched-area test paths (Docker)`

```
$ docker build -q -f docker/Dockerfile -t code-atlas-test-504 . && docker run --rm code-atlas-test-504 pytest -q -p no:cacheprovider tests/contract tests/test_resolver.py tests/test_adapter_parity.py tests/test_cross_repo_workflow_installs_every_adapter.py tests/test_poke_snippet_covers_every_adapter.py tests/test_setup_script.py tests/test_ci_and_gate_agree.py tests/test_available_adapters.py tests/test_cross_repo_validation.py
471 passed in 14.59s
Ran at a2c9d1adac4f3f880d15f6ff6a481fced0a369ef (pre-change)
```

`TRACK: backend — 0/38 touched files under UI paths` (the 38 change-list paths, Phase 2)

`RULE SECTIONS: 13 applicable — 11 by change-type | 2 by recalled handle — R1.1 (change-type: core resolver edit) ✅ the tail link keys on a raw's leading slash and tier, never a language, R1.4 (change-type: new adapter) ✅ the adapter parses only and imports no other adapter, R1.6 (change-type: new adapter) ✅ capabilities declared at handshake, R2.1 (change-type: new adapter) ✅ tags and delimiters from the Jinja template designer spec, R2.2 (change-type: new adapter) ✅ no repo or framework name in adapters/jinja, R3.1 (change-type: contract use) N/A because no node or edge kind, field or qname rule moves, R3.4 (change-type: new adapter) ✅ a registry row and JINJA_R62_CASES, R4.2 (change-type: new adapter) ✅ AC2's two-build hash, R6.2 (change-type: new adapter) ✅ the construct inventory lands before the fixtures, R6.6 (change-type: new adapter) ✅ ruff + mypy strict on adapters/jinja in ci.yml and gate.sh, R8.3 (change-type: new adapter) ✅ zero dependencies, so no lock; the grammar pins Python 3.12 as the Python adapter does, R1.9 (recalled handle: a-closed-vocabulary-is-checked-by-membership) ✅ every emitted kind is an existing member, validated by contract.py:647, R5.6 (recalled handle: a-guest-row-needs-its-own-language) ✅ an ambiguous template name stays unlinked, never a pick`

`SCOPE: L` · `TIER: full` · `TRACK: backend`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. **Adapter `adapters/jinja/`**, stdlib only, the Python adapter's shape (`index.py`, `src/`, `pyproject.toml`, README).
   A spec lexer over the default delimiters (`{{ }}`, `{% %}`, `{# #}`, `-`/`+` whitespace control, `{% raw %}`) keeps
   byte offsets; an expression tokenizer reads call sites (a name or `a.b` followed by `(`; a filter after `|` and a test
   after `is` are not calls).
2. **Model.** A template is its `File` (`templates/base.j2`), as a JS module is (CONVENTION §3). `{% block x %}` →
   `Method` `<path>::x` (block names are template-wide, so nested blocks stay flat), modifiers `scoped`/`required` as
   written; `{% macro m(a, b=1) %}` → `Function` `<path>::m` with `params`; `{% extends %}` → `EXTENDS` from the File;
   `{% include %}` / `{% import %}` / `{% from … import %}` → `IMPORTS` from the File; a call → `CALLS` from the
   enclosing macro, block or File, with `args`; `{% call m() %}` is a call of `m`. A non-literal name → `DYNAMIC` and
   `File.extra.unmodelled_resolution`. `body_hash` on every symbol.
3. **Names (H3).** Each `source_roots` entry the request carries is a declared search path: the first `<root>/<name>`
   that exists, inside the repo, gives a repo-relative target at RESOLVED. Otherwise the target is the tail `/<name>` at
   HEURISTIC. A macro reached through `import … as f` / `from … import m as n` targets `<template>::m`; an unbound name
   stays bare for the resolver's same-language bare-name rule.
4. **Resolver (`code_atlas/resolver.py`).** An FQN edge at HEURISTIC whose raw starts with `/` links like a path tail:
   `/x/base.j2` to the one File ending with it, `/x/macros.j2::m` to `<that file>::m`; zero or two files leave it
   unlinked (R5.6). No adapter emits a `/`-led FQN raw today, so nothing else moves.
5. **JS (R6, H1).** The host names its JS bytes: a `.js.j2` / `.mjs.j2` (and `.jinja`, `.jinja2`) template's data
   spans as `.js` / `.mjs`; in any other template, each `<script>` element's data spans by the HTML standard's rules,
   ported from `ScriptRegions.php`. Jinja tags are holes the spans step over. The TS adapter reads them (399).
6. **Override (R5, H2).** No new kind: `EXTENDS` between Files plus the same-named `Method` is what `implemented_by` walks.

### Rejected alternatives

- (a) `jinja2` as the parser: exact, but a runtime dependency to install in CI, Docker and `setup.py`, and its lexer
  drops byte offsets that the spans need.
- (b) A `Class` per template: its qname would collide with the File's path or invent a name the template never declares.
- (c) Resolve a name by the nearest ancestor directory: on the gate-3 sample `base.jinja2` exists in eight directories,
  and the nearest one is the wrong parent for every app template outside `templates/`.
- (d) Split the JS deliverable into its own ticket: the host side is one module beside a reference implementation, and
  the fleet runs 501–505 in parallel, so a new ticket number could collide.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| `EXTENDS` from a `File` source is stored, linked and walked | novel-untested | the proving test is an integration test through the real indexer, resolver and `read_symbol`/`find_implementations`; it fails if not |
| the TS adapter parses data spans with holes | verified | 399's PHP `<script>` regions already step over PHP holes (`ScriptRegions.php:10-12`) |
| a `/`-led FQN raw is emitted by no shipped adapter | verified | `grep -rnE "tail" adapters/*/src` → `php/src/Visitor.php:990-1022` (an `include` path, `INCLUDES`) and `typescript/src/parse.js:326,608` (a `require`, `IMPORTS`): every `/…` tail built today is a path kind |

### Smallest change-list

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | entry: handshake, serve, `--file` | `adapters/jinja/index.py` | `gen_skill.declared_extensions` reads its META | R1 | 1/1 |
| 2 | manifest, ruff/mypy config | `adapters/jinja/pyproject.toml` | ci.yml, gate.sh | R1 | 1/1 |
| 3 | README: launch, constructs, fields | `adapters/jinja/README.md` | none identified | R1 | 1/1 |
| 4 | lexer, expressions, parse, names, script regions, body hash | `adapters/jinja/src/*.py` | none identified | R2 R3 R4 R6 | 1/1 |
| 5 | `/`-tail link for FQN edges | `code_atlas/resolver.py` | every resolve; incremental dependents (498) | R4 R5 | 1/1 |
| 6 | grammar fixtures + AC1 repo | `tests/fixtures/jinja/**` | none | AC1 R7a | 1/1 |
| 7 | parity fixture | `tests/fixtures/parity/jinja.j2` | playbook §7 table | R7a | 1/1 |
| 8 | CLI helper | `tests/jinja_adapter_cli.py` | none | R7a | 1/1 |
| 9 | registry row, `JINJA_R62_CASES` | `tests/contract/adapter_registry.py` | every contract test, parity report | R7a | 1/1 |
| 10 | adapter tests (constructs, spans, determinism) | `tests/test_jinja_adapter.py` | none | R2 R3 R4 R6 AC2 | 1/1 |
| 11 | proving test (AC1 through the tools) | `tests/test_jinja_template_navigation.py` | none | AC1 R5 G2 | 1/1 |
| 12 | resolver tail test | `tests/test_resolver_path_tail_fqn.py` | none | R4 R5 | 1/1 |
| 13 | install marker row | `tests/test_cross_repo_workflow_installs_every_adapter.py` | none | R7b | 1/1 |
| 14 | `CA_JINJA_CMD` | `scripts/setup.py` | `tests/test_setup_script.py` | R1 | 1/1 |
| 15 | `_ADAPTERS` row | `scripts/cross_repo_validate.py` | `tests/test_cross_repo_validation.py` | R7b AC3 | 1/1 |
| 16 | public sample pin + floors | `scripts/cross_repo_samples.json` | weekly cross-repo job | R7b AC3 | 1/1 |
| 17 | launch env | `.github/workflows/cross-repo.yml` | install-marker test | R7b | 1/1 |
| 18 | ruff + mypy steps | `.github/workflows/ci.yml` | `tests/test_ci_and_gate_agree.py` | R1 | 1/1 |
| 19 | ruff + mypy steps | `scripts/gate.sh` | `tests/test_ci_and_gate_agree.py` | R1 | 1/1 |
| 20 | regenerated hooks (suffixes) | `contrib/claude-code/settings.snippet.json` | poke suffix guard | R1 | 1/1 |
| 21 | regenerated hooks | `contrib/claude-code/plugin/hooks/hooks.json` | plugin | R1 | 1/1 |
| 22 | regenerated hooks | `code_atlas_hooks/table.py` | `code-atlas-setup` | R1 | 1/1 |
| 23 | §1, §1.1, §4 rows; §7 regenerated | `docs/ADAPTER_PLAYBOOK.md` | `tests/test_adapter_parity.py` | R7a | 1/1 |
| 24 | §3 Jinja qname line | `docs/CONVENTION.md` | none | R3 | 1/1 |
| 25 | adapter list | `README.md` | none | R1 | 1/1 |
| 26 | "four adapters" → five | `AGENTS.md` | `tests/test_agent_chain_budget.py` | R1 | 1/1 |
| 27 | Unreleased line | `CHANGELOG.md` | none | R1 | 1/1 |
| 28 | working doc, frontmatter | `docs/tasks/504_jinja-template-adapter.md` | `tests/test_backlog_bookkeeping.py` | C5 R7c | 1/1 |
| 29 | BACKLOG row | `docs/BACKLOG.md` | `tests/test_backlog_bookkeeping.py` | C5 | 1/1 |
| 30 | spend row | `docs/TOKEN_LEDGER.md` | `tests/test_backlog_bookkeeping.py` | C5 | 1/1 |
| 31 | Jinja column of the tool matrix (added at execute) | `tests/contract/tool_parity.py` | `tests/contract/test_tool_parity.py` | R7a | 1/1 |
| 32 | Jinja `EDITS` row (added at execute) | `tests/test_symbol_changed_since.py` | none | R7a | 1/1 |
| 33 | ruff + mypy mapping rows (added at execute) | `tests/test_ci_and_gate_agree.py` | none | R1 | 1/1 |
| 34 | `waiting_tail_raws`: the `/`-led raws still unlinked (added at review) | `code_atlas/store.py` | `delta_scope` only | R4 R5 | 1/1 |
| 35 | cause `unrooted_file_name` (added at review) | `scripts/edge_health_report.py` | gate 5's report | R7a | 1/1 |
| 36 | its test (added at review) | `tests/test_edge_health_report.py` | none | R7a | 1/1 |
| 37 | payload ceiling 800 → 850 (added at the gate) | `tests/test_payload_weight.py` | none | R1 | 1/1 |
| 38 | the same ceiling (added at the gate) | `tests/test_index_root.py` | none | R1 | 1/1 |

**Deviation D1 (2026-12-22, execute).** Rows 31-33 were missing from the plan. Each is a per-adapter table that an existing
guard compares with the registry or `ci.yml`, so row 9 or 18 turns it red without its entry. Added under autorun, no
behaviour beyond the approved rows; disclosed in the PR.

**Deviation D2 (2026-12-22, review).** Rows 34-36. The reviewer showed that an incremental resolve left a `/tail::member`
edge unlinked after its twin was removed, where a full one links it: the keys were built from the delta's own files. The
store owns SQL (R1.4), so the fix is one read there. `edge_health_report.py` exited 1 on the Jinja sample: its causes
named no path tail, so gate 5 could not pass. `store.py` is a high-stakes path; the read adds no schema and no write.

**Deviation D3 (2026-12-22, gate).** Rows 37-38. The first gate run went red on two soft ceilings over an empty `find_callers` answer:
every payload lists each unconfigured adapter, and a fifth one adds a 45-byte row (764 → 809 bytes, measured with and without
`adapters/jinja`). The ceiling had moved for adapter 4 the same way; it is now 850.

`docs/LESSONS.md` is deferred (`--defer`): a lesson lands as a ```` ```deferred docs/LESSONS.md ```` block under Phase 5.
Test blast radius, `Ran at a2c9d1adac4f3f880d15f6ff6a481fced0a369ef (pre-change)`: `grep -rlE "shipped_adapters|unconfigured_adapters" tests`
→ 17 files; the ones pinning a literal list (`test_available_adapters.py`, `test_coverage_edge_zero_handoff.py`) plant
their own `tmp_path` adapters dir, so a new directory moves none of them. `grep -rlE "CA_PYTHON_CMD|adapters/python"`
outside `docs/` → the per-language enumerations folded in above (rows 13–19).

`HANDLES: 4 recalled | 3 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

| Handle | Answer |
|---|---|
| `a-guest-row-needs-its-own-language` | traced: `grep -n ROW_LANGUAGE code_atlas/resolver.py` → `:863-864` (a sibling keeps its row language), `:872` (`_site_language` reads the row's own first). Guest JS rows carry `.js`'s language, so a macro's bare-name call never links to a JS function |
| `inheritance-walk-needs-the-languages-precedence` | does not apply because the adapter emits one inheritance kind, `EXTENDS`, and the spec allows one parent per template, so no kind precedence is in play |
| `a-closed-vocabulary-is-checked-by-membership` | traced: `grep -nE "kind.*not in" code_atlas/contract.py` → `:601` (shape kinds), `:647` (`row["kind"] not in kinds`); the registry row runs every emitted row through it |
| `a-named-value-in-the-ticket-is-the-bar` | traced: `grep -noE "CA_JINJA_CMD|adapters/jinja/|as Function|as CALLS|as EXTENDS" docs/tasks/504_*.md` → lines 30–34; each named value is shipped as named, `IMPORTS` for `{% include %}` included (not `INCLUDES`) |

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1 children / overrides / callers | integration (adapter → indexer → resolver → tool) | `tests/test_jinja_template_navigation.py` over the real indexer with `CA_JINJA_CMD` | authored | ✅ |
| AC2 identical rows | integration | `test_two_full_builds_hash_equal` in `tests/test_jinja_adapter.py` | authored | ✅ |
| AC3 re-floor | runtime (real code) | `scripts/cross_repo_validate.py --public-only`, output pasted at execute | n/a | ✅ |
| R2–R4 constructs (gates 1, 2) | logic (adapter) | `tests/test_jinja_adapter.py` + the registry row in `tests/contract/` | authored | ✅ |
| R4/R5 tail link | integration | `tests/test_resolver_path_tail_fqn.py` | authored | ✅ |
| R6 JS spans | integration (host → core → TS guest) | `test_js_template_functions_are_indexed_as_js` in `tests/test_jinja_adapter.py` | authored | ✅ |
| R7a gate 5 | runtime | `scripts/edge_health_report.py` over the pinned sample, pasted at execute | n/a | ✅ |
| R5 override of a block whose default body calls something | integration | none in this PR (`implemented_by` reads bodiless bases only) | n/a | ❌ excluded |
| R7c gate 4 | runtime (real repo) | the field round on the Round 5 repo after the merge (W1) | n/a | ❌ excluded |

| Excluded row | Class | Why | Approved | expiry: |
|---|---|---|---|---|
| R7c gate-4 field round | post-merge real-repo measurement (seen: 496, 498) | the Round 5 repo is not on this host | maintainer, W1 (2026-12-21) — the third sighting, escalated and answered there | `grep -c '^### Field round' docs/tasks/504_*.md` prints 1 |
| R5 non-empty base block | override pointer on a concrete member | `implemented_by` is gated on a bodiless base for every language; the field round measures how many base blocks call something | autorun, recorded for the maintainer (first sighting) | `grep -c '^### Field round' docs/tasks/504_*.md` prints 1 |

`EXCLUSIONS: 2 recorded | 2 with a checkable expiry | 1 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

### Proving test

```
docker build -q -f docker/Dockerfile -t code-atlas-test-504 . >/dev/null && docker run --rm code-atlas-test-504 pytest -q -p no:cacheprovider tests/test_jinja_template_navigation.py tests/test_resolver_path_tail_fqn.py
```

**Regression guards:** none

### Rollback

Revert the squash commit: a new adapter directory, one resolver branch keyed on a raw no adapter emitted before, no
schema or contract change. One repo (`app`).

`SCOPE: L` (confirmed: 1 adapter of 5 modules, 1 core file, 11 test/fixture paths, 10 wiring files, 8 docs) · `TIER: full`

- **Gate 2 status:** cleared — closed on artifacts under autorun

### Cost ledger

| Phase | Dispatch | Subagent tokens |
|---|---|---|
| refine | exposure-checker (`challenger`, ticket-blind) | 59,240 |
| execute | `implementer` | 212,852 |
| review | `reviewer`, round 1 plus three resumes | 140,433 |
| review | `challenger`, ticket-blind, round 1 plus one resume | 86,626 |

`LEDGER TOTAL: 499,151 · top cost driver: execute/implementer`

Four dispatches; main loop unmeasured.

## Phase 3 — Execute

- Branch `feat/504-jinja-template-adapter`, cut from `main@a2c9d1ad`. Commits: `df7ca7bc` adapter · `3718e13b` resolver tail ·
  `f02436f1`, `c29c4781` fixtures, registry row, proving test · `abf8fc8e`, `d78a5f18` wiring, hook tables · `d0c7609f`, `aaba1512`,
  `814c76c5` docs, sample pin · `c7959fb1`, `9fb15570` review fixes · `c4d3db42` floors · `6d7ab389` payload ceiling.
- Implementer: one `mango:implementer` dispatch, 212,852 tokens; the main loop finished the sample pin, the docs and the review fixes.
- **Verification sweep — both axes.** *File axis:* diff ⊆ change list, rows 31-33 (D1), 34-36 (D2) and 37-38 (D3) recorded. *Behaviour axis:*
  Approach 1-6 implemented-as-approved; Approach 4 also reads the store for the raws still waiting (D2).
- **Empirical output.** Fails without the change: the base tree plus only the two proving test files and their fixtures.

  Ran at a2c9d1adac4f3f880d15f6ff6a481fced0a369ef (pre-change)

  ```
  $ python -m pytest -q tests/test_jinja_template_navigation.py tests/test_resolver_path_tail_fqn.py
  FAILED tests/test_resolver_path_tail_fqn.py::test_a_unique_tail_links_the_file
  FAILED tests/test_resolver_path_tail_fqn.py::test_a_member_links_only_when_the_file_declares_it
  FAILED tests/test_resolver_path_tail_fqn.py::test_an_incremental_resolve_after_the_parent_arrives_equals_the_full_one
  FAILED tests/test_resolver_path_tail_fqn.py::test_removing_the_twin_links_the_waiting_edge_incrementally[/layouts/base.t]
  FAILED tests/test_resolver_path_tail_fqn.py::test_removing_the_twin_links_the_waiting_edge_incrementally[/layouts/base.t::content]
  5 failed, 4 passed, 3 skipped in 0.97s
  ```

  The 3 skips are the navigation tests: the base has no Jinja adapter to launch, so they cannot fail there, only skip.

  With the change, in the container (`docker/Dockerfile`), every `CA_*_CMD` set as `cross-repo.yml` sets them:

  Ran at 6d7ab389c6f41034002676461e3ea818e4df8f5b

  ```
  $ python scripts/cross_repo_validate.py --public-only
  {"wrote": "/app/artifacts/cross-repo-report.json", "public_ok": 12, "public_failed": 0}
  $ python scripts/edge_health_report.py --only eoj3        # exit 0
    all edges=1395  HEURISTIC=455 (32.6%)  linked=291 unlinked=1104
  $ python -m pytest -q tests/test_jinja_template_navigation.py tests/test_resolver_path_tail_fqn.py
  12 passed in 2.25s
  $ sh scripts/gate.sh --in-container
    29 passed · 0 failed · 0 skipped
  GATE GREEN — all 29 checks passed (container gate)
  ```
- **Golden/snapshot change:** the three generated hook tables gain the template suffixes; no other golden moves.

## Phase 4 — Review

- Seats: `REVIEWER: ON` (`mango:reviewer`) · `CHALLENGER: ON` (`mango:challenger`, ticket-blind: the raw ticket and the branch, never this doc).
- **Reviewer**, four rounds. Round 1 (`814c76c5`) CHANGES REQUESTED: 1 Important, an incremental resolve differed from a full one after
  a twin's removal; 5 minor. Fixed in `c7959fb1`. Round 2 LGTM, with a note that the new read scanned by the wrong index; taken in
  `9fb15570`. Round 3 (to `c4d3db42`) and round 4 (to `6d7ab389`, the payload
  ceiling: a re-pin, not a weakened check) LGTM, no findings.
- **Challenger**, one round and one resume. Round 1 (`814c76c5`) left the determinism / P8 row a can't tell; the resume read the container
  log and `test_two_full_builds_hash_equal` at `c4d3db42` and judged it met. Its caveat, that cross-repo ran before `9fb15570`, is
  closed by the re-run at `6d7ab389` above. It did not read `6d7ab389`, which moves two test ceilings only.

`CHALLENGER VERDICT: 10 requirement(s) rebuilt | 10 met | 0 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

- **Scope:** diff ⊆ the 38-row list. **Behaviour:** as approved, D1-D3 surfaced.
- **Measured proof:** `PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not green@head | 0 flaky | 1 could-not-run`
  (the script reads `unittest` commands only); the two runs pasted in Phase 3 carry the proof.
- **Known limits:** an edge already linked keeps its link when a twin is added later, until a full build (inherited from 353) · custom
  delimiters and extension tags are not read · an ambiguous template name stays unlinked without `source_roots` · `implemented_by`
  names overrides of a bodiless base block only (the R5 exclusion).
- **Ph3/4 proven by:** G1, R1 — the registry row and `tests/contract/` · G2, R5, AC1 — `tests/test_jinja_template_navigation.py` ·
  R2, R3, R4, R6 — `tests/test_jinja_adapter.py` · R4, R5 tail — `tests/test_resolver_path_tail_fqn.py` · R7a — conformance and
  `edge_health_report.py` exit 0 · R7b, AC3 — the cross-repo run · AC2 — `test_two_full_builds_hash_equal` · C1, C2 — the R1.1 and
  contract guards in the gate · C5 — both ledgers. R7c waits for the merge (W1).
- **Verdict: clean.** Reviewed at 6d7ab389c6f41034002676461e3ea818e4df8f5b

## Phase 5 — finalise

```deferred docs/LESSONS.md
### 504-C1 — a delta's keys come from what still waits, not from the files it parsed

- type: 2 (code) · handle: `a-delta-key-comes-from-what-still-waits`
- status: proposed · seen: 504
- evidence: `delta_scope` built its tail keys from the delta's own files, so removing one of two twins left a `/tail::member` edge
  unlinked that a full resolve links (reviewer round 1; fixed in `c7959fb1`, pinned by
  `tests/test_resolver_path_tail_fqn.py::test_removing_the_twin_links_the_waiting_edge_incrementally`).
- destination: first sighting; on recurrence, a rule beside R4.2 that an incremental key set is read from the unresolved rows.
```

`CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=0 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

**Outward actions** (handover authorisation): push the branch, open its PR. Not done: merge, tracker writes. **Follow-up:** the gate-4 field
round on the Round 5 repo after the merge (W1); 504 stays `in-progress` until it lands.

```
DISCLOSURE
  1a. REVIEWER: ON — ran, 4 rounds: CHANGES REQUESTED, then LGTM three times.
  1b. CHALLENGER: ON — ran, 1 round + 1 resume: 10 met, 0 can't tell.
  2. UNCHECKED AGENT CLAIMS: 1 — PROVING-TEST (its output is pasted in Phase 3).
  3. BUDGET: call-count ceiling unknown — no ledger history for this tier.
  3b. POST-MERGE: TREE-COMPARISON is not verified by this run; it has meaning only once the PR is merged.
  4. The plan missed 8 files (D1-D3). `store.py` is a high-stakes path: one read added, no schema and no write.
  5. Gate 4 (a field round on a real repo) is not done; it runs after the merge (W1).
  6. On the base tree the navigation tests skip, not fail: the failing half of the proof is the resolver tests.
  7. Gate: the first full run at `c4d3db42` was RED on two payload-size ceilings, a real effect of the fifth adapter (D3); the second, at `6d7ab389`, was GATE GREEN, 29/29. Commits after it change docs only.
  8. PROOF could-not-run: the script reads `unittest` only; the pasted container runs carry the proof.
  9. This list is the one artifact nothing can check.
```
