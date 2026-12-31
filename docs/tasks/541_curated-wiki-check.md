---
id: 541
slug: curated-wiki-check
title: Check a curated wiki, and renew a line by id
phase: 2
milestone: null
status: done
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
- Measured on a private repo of 20,000 files (1 GB index), 500 lines, Windows: first run 56 s, second 1.4 s. All 470 anchors with
  a real name were found, and a check after renewing them gave no warning.

## Decisions

1. **Core places, kit judges.** `code_atlas/curated_code.py` gives an anchor's lines and fingerprint from the index and the files on
   disk; `wiki_kit/rules_check.py` holds the rules. The kit asks through `code-atlas query --curated-code`, one call a run.
2. **An unchanged file is not parsed.** Its index rows are used unless the name also stands outside them: the index drops the
   second of two definitions with one name, and an anchor stands on both.
3. **Text search lives in the kit** (`written.py`), because the core holds no language's syntax (R1.1).

Proving: `tests/test_wiki_rules_check.py`.
