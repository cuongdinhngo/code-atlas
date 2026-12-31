---
id: 543
slug: curated-wiki-changed
title: Name the curated lines a change touched
phase: 2
milestone: null
status: todo
depends_on: [542]
---

# 543 — Name the curated lines a change touched

`code-atlas-wiki rules-changed [--base REF]` against the commit the branch started from, uncommitted work included. It always
exits 0. An optional hook comes through `code-atlas-setup` and is off by default.

- A line that was out of date before is named only when the change touched its code again, and is marked so.
- A new migration that names an anchored object counts. A renamed one with the same text does not.
