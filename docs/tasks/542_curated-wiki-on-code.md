---
id: 542
slug: curated-wiki-on-code
title: Show the curated lines that stand on a piece of code
phase: 2
milestone: null
status: done
depends_on: [541]
---

# 542 — Show the curated lines that stand on a piece of code

`code-atlas-wiki rules --on TARGET` for a method, file, SQL object or table. Also in `before-change`, `brief --on`, `impact`,
`read_symbol` and `find_references`: a count, the ids and the first lines.

- **None of these needs `wiki.config.json` for curated lines.** Without that file, a target with curated lines shows them, the
  harvested part is left out, and the exit code is 0.
- A target without a curated line, or a repo without a curated wiki: the same output and exit code as before.
- A line that only names the table in `tables` comes after the anchored ones and is marked so.
- Tests include a repo with `wiki/domains.json` and `wiki/domains/` and no `wiki.config.json`.
- Release after this one.

## Decisions

1. **The match is by name, not by index.** `code_atlas/curated_lines.py` holds it once for the tools and the kit, and loads no
   server library: with it every kit command took 4 s longer (`curated_beside.py` is the tools' part). The index is
   asked only where a symbol's name stands (`code-atlas query --curated-code`, `{"qname": NAME}`).
2. **The tools add one field, `curated`, and only when a line stands on the code.** It is listed in `untrusted_fields`.
3. **The hidden-keys filter moved to the core**, so a tool never shows a line the kit would hide. A linked worktree reads the
   main checkout's file.
4. **`brief --at` stays without curated lines**: they are today's, and that page describes a past commit.

Proving: `tests/test_wiki_rules_on.py`.
