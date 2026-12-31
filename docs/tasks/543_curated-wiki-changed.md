---
id: 543
slug: curated-wiki-changed
title: Name the curated lines a change touched
phase: 2
milestone: null
status: done
depends_on: [542]
---

# 543 — Name the curated lines a change touched

`code-atlas-wiki rules-changed [--base REF]` against the commit the branch started from, uncommitted work included. It always
exits 0. An optional hook comes through `code-atlas-setup` and is off by default.

- A line that was out of date before is named only when the change touched its code again, and is marked so.
- A new migration that names an anchored object counts. A renamed one with the same text does not.

## Decisions

1. **Two readings, not a diff of lines.** Each anchor is fingerprinted as it was at the start of the branch and as it is now.
   A method that only moved, or white space, is therefore no change. Only anchors in changed files are read.
2. **The start is the merge base with the main branch**, the remote's first, or with `--base REF`. The index is not rebuilt for
   it: `code-atlas query --curated-code --curated-base COMMIT` parses the old text of the changed files in a temporary folder.
3. **A new SQL file is one the start did not have**, unless a removed SQL file held the same text (a rename).
4. **"Out of date before" uses the fingerprint the line carried then**, so a line renewed and then broken again in the branch is
   not blamed on the past.
5. **The hook is `pre-push`**, once per change rather than at every commit. Its block ends in `|| :`, reads nothing from git's
   input, and stays silent when there is nothing to read.

Proving: `tests/test_wiki_rules_changed.py`.
