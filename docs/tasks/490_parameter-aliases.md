---
id: 490
slug: parameter-aliases
title: "A wrong but unambiguous parameter name answers, instead of failing schema validation (483 A1)"
phase: 2
milestone: Verification
status: todo
depends_on: [483]
---

## Goal

A client that calls a tool with a common wrong parameter name (`name` or `symbol` for `qname`,
`file` for `path`) gets the answer. A name that maps to no single parameter gets a refusal that
names the right one. Both are decided at the tool's entry (R5.11).

## Why

- **Round 6 (483 M0):** 45 of 62 errors on the two anchors are a wrong parameter name. It is still
  10 of 450 calls (2%) on the Python/TS anchor at 0.13.0.
- **Round 5:** 39 of 43 failures were the same class.
- These errors are unstamped, so the scorecard's A1 row undercounts them. See *Open* below.

## Scope / Deliverables

1. **Re-verify at kick-off:** list the wrong names actually sent. Round 6 holds counts only, so
   take them from the anchors' error text (parameter names only, never the client's query text)
   or replay Round 5's 39.
2. Decide where the mapping lives:
   - the input schema is closed by `close_schema` (`code_atlas/main.py:182`), so FastMCP rejects an
     unknown name before the tool runs;
   - an alias is either declared in the schema (deprecated, optional), or the refusal names the
     correct parameter;
   - an alias given together with its canonical name is refused, never merged.
3. The first MCP-stdio end-to-end test: spawn the server, send a wrong-name call over stdio, and
   assert the answer (or the refusal text).

## Measurement (pre-registered, 483 rules)

| Layer | Check | Baseline | Target |
|---|---|---|---|
| Mechanism | replay the recorded wrong-name calls | Round 5: 39 fail | 39/39 answer or name the right parameter |
| Behaviour | A1 errors / calls, first build after release | 1/213 (0%) · 10/450 (2%) | 0 wrong-name errors on both anchors |

**Stop rule:** if the next scorecard still shows wrong-name errors above 1% on either anchor, read
the names sent before adding more aliases. Never alias every guess.

## Open

- Stamping error answers with the server build (`stamped()` stamps only a returned dict) would let
  the scorecard split A1 by build without the collector inferring it. Decide at design: in scope
  here, or its own ticket.
