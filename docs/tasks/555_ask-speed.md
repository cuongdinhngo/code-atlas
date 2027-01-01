---
id: 555
slug: ask-speed
title: "ask about a table, an SQL object or a plain word is slow"
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [549]
---

# 555 — `ask` about a table, an SQL object or a plain word is slow

**Problem.** In a large repo on Windows `code-atlas-wiki ask` takes about 1 s for a file or a method, 15 to 18 s for a table or an
SQL object, and 18 to 66 s for a plain word or a `--before` that names no place. The answer is right.

**Causes, each measured alone** in a made-up repo (20,000 files, 3,418 SQL files of 33 MB together, one of 8.6 MB with 2,609 objects):

1. `_commented` copied the rest of the file for every definition: about 20 s for a table in the large file.
2. An English word stands in 730 to 1,950 SQL files, and each was opened by itself: 2 to 6 s. One git process gives the same
   texts in 0.7 s.
3. The pattern for `CREATE` ignores case, so Python tries it at every letter: 3 to 8 s for 25 MB. Looking for the word first takes a tenth.
4. With an index: an SQL file outside it (too large for the index, or not parsed) was parsed whole by the adapter for every plain word
   it mentions, up to several times: most of 136 s. Now only a file that holds `CREATE` or `ALTER` before the name is parsed.
5. With an index: the SQL files were searched a second time for the same words, and up to 10,000 unlinked reads and writes were read
   again for each word: about 3 s of a nine-word question.

`_indented` also copied the rest of the file, for every Python method of the asked name. No other slice to the end of a text inside a
loop is in the code that `ask`, `rules --on`, `rules-check` and `rules-changed` run.

## Acceptance criteria
- AC1 — A test that counts copied characters, not seconds, fails on the old code. `tests/test_wiki_search_cost.py`.
- AC2 — The answers stay the same: a definition in a comment, at the start and at the end of a file, for every caller of `_commented`.
- AC3 — An edited, a new or an unreadable file is still read from the disk.
- AC4 — A table, a plain word, and a `--before` without a place take about 3 s or less each.

## Result
The same made-up repo on Windows, first ask of each (nothing remembered), middle of three runs; before is v0.17.0.

| `ask` about | no index, before | now | with an index, before | now |
|---|---|---|---|---|
| a file | 0.7 s | 0.5 s | not measured | 0.3 s |
| a table | 21.7 s | 0.9 s | 3.2 s | 0.8 s |
| a plain word | 23.7 s | 0.9 s | 136 s | 2.7 s |
| `--before` without a place (nine words) | 28.7 s | 1.1 s | 150 s | 3.2 s |

What is left of the last row is a dozen short git commands and the start of Python, none of them over 0.5 s. The same question asked
again takes about 1 s.

**Known and left.** A file that fails to parse is tried up to four times.
