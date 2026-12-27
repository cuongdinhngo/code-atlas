---
id: 519
slug: wiki-jira-adf-nodes
title: "Wiki kit: read every published ADF node, and name every unknown one in one run"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [469]
---

## Problem

A `code-only` harvest of 253 Jira tickets on 0.14.0 ran 129 s, then exited 4 with `ADF: unknown node type caption`.
Nothing was written. Three causes, all in the Jira adapter (469):

- `caption`, the text under an image (`mediaSingle`), was in neither allow-list. 469 left the list short on purpose
  (its H10 and F2) until a real reply asked for more.
- The error stopped at the first node and named no ticket, so each retry cost a full fetch to find the next one.
- A hidden ticket holding such a node stopped the harvest too, although its row would have been dropped.

## Fix

The allow-lists were compared with Atlassian's published schema (`@atlaskit/adf-schema` 57.10.0,
`json-schema/v1/full.json`). Twelve node types were refused; each is now read:

| Node | Read as |
|---|---|
| `caption` | its inline text, like a paragraph |
| `blockCard`, `embedCard` | the url, like `inlineCard` |
| `layoutSection`, `layoutColumn`, `blockTaskItem`, `bodiedSyncBlock` | their blocks |
| `bodiedExtension` | its blocks; its settings are not read |
| `extension`, `inlineExtension` | the display text; their settings are not read |
| `placeholder` | its text |
| `syncBlock` | empty: the reply holds a reference, not the content |

- `harvest` prints how many app blocks, synced blocks and cards with no url were read in part, so none is skipped
  silently.
- An unknown type still fails closed. All tickets are read first; then one error gives each type, its count and its
  tickets (20 at most), never ticket text and never a hidden key.
- Only hidden tickets hold an unknown node: the harvest goes on without them.

## Acceptance

- AC1: a caption's text, mention and line break are read; an unknown inline node in it is refused.
- AC2: `code-only` stores no caption word, only the code it names; `redact` gives a caption the same text as a
  paragraph, a mention included.
- AC3: each of the twelve types reads as in the table, and a part not read is counted.
- AC4: one run names every unknown type and its tickets, no hidden key among them, and writes nothing.

## Left out

- The schema's stage-0 nodes (`bodiedRule`, `extensionFrame`, `multiBodiedExtension`) are not published and stay refused.
- A ticket's `url` is `{base_url}/browse/{key}`. With the API gateway as `base_url` that is not the Jira site's page.
- `code-atlas-setup` on a cp1252 console (451's field note): no open task covers it.
