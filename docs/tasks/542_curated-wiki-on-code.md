---
id: 542
slug: curated-wiki-on-code
title: Show the curated lines that stand on a piece of code
phase: 2
milestone: null
status: todo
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
