---
id: 541
slug: curated-wiki-check
title: Check a curated wiki, and renew a line by id
phase: 2
milestone: null
status: todo
depends_on: [540]
---

# 541 — Check a curated wiki, and renew a line by id

`code-atlas-wiki rules-check [--stamp=ID,...]`, for the format in [`curated.md`](../wiki-standard/curated.md).

- An error (exit not 0): a line that breaks the format, or an anchor that does not exist. Only PHP files give an error for a
  method that is not there, because only there does the index record every one.
- A warning (exit 0): the anchored method, object or text changed; "not found, check the name"; an unknown table.
- `path::method` covers every method of that name. The error comes only when none is left.
- The method is read from the file on disk. A documentation comment above it is outside it.
- `--stamp` changes the fingerprints of the named lines and no other byte. No form renews all.
- Report how long the check takes on a large repo, first and second run.
