---
id: 540
slug: curated-wiki-read
title: Read a curated wiki — domains, topics, lines, words
phase: 2
milestone: null
status: done
depends_on: [474]
---

# 540 — Curated wiki, part 1: read

## Problem and decision

A repo can hold product rules that people wrote and confirmed, one JSON line each. The kit read only what it harvested, and
stopped without `wiki.config.json`. Format and behaviour: [`curated.md`](../wiki-standard/curated.md).

| Ticket | Part | Command |
|---|---|---|
| 540 | read | `rules [DOMAIN [TOPIC]] [--word W ...]` |
| 541 | check, renew by id | `rules-check [--stamp=ID,...]` |
| 542 | show by code | `rules --on TARGET`, and in the answers that show ticket records |
| 543 | what a change touched | `rules-changed [--base REF]`, optional hook |

1. **The reader is in the core** (`code_atlas/curated.py`): 542's tool answers need it, and the core never imports the kit.
   It reads the checkout on every call, never the index, so an edited line shows at once.
2. **The fingerprint is its own.** The one behind `stale` ignores comments, needs a snapshot and answers "unknown" for an
   edited file. 541 reuses how `stale` finds a method, not what it hashes.
3. **A purge skips `wiki/domains/`.** It rewrote every JSONL file under the knowledge folder.
4. **A hidden line is counted as hidden**, so an answer never says "nothing written down" about it.

## Acceptance

- [x] A repo with only the two wiki paths lists domains, topics, one topic and a word.
- [x] Two words in different fields of one line find it. An answer over the limit names the topics left out.
- [x] A change to the file or to the lines of `path#TEXT` is marked; white space and line endings are not.
- [x] A purge leaves `wiki/domains/` byte for byte. Without a wiki, or with `format` 99: one sentence, exit 0.
- [x] 500 lines by domain or word: under 2 seconds on a run after the first, process start included.

Proving: `tests/test_wiki_rules.py`.
