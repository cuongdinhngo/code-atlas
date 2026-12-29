---
id: 530
slug: briefing-build
title: Build a briefing's data from git, records and pull requests
phase: 2
milestone: null
status: done
depends_on: [529]
---

# 530 — Briefing build

## Problem

529 composes the page from five data files, but nothing in the kit writes them. A second repo cannot get a page.

## Decisions

- **Two commands**: `brief-build` writes the data, `brief` prints a page. One of them alone never does both.
- **Pull requests come from a file the person exports.** The kit makes no network call here.
- **Hidden tickets are dropped before anything is written**, with the numbers of their pull requests. The page drops
  any line that still names one, such as a file name or a comment in the code.
- **The data carries a seal** over the settings, the hidden keys and the redaction. Another seal means no page.
- **`.ndjson`, not `.jsonl`**: the purge of hidden tickets rewrites every `.jsonl` below the knowledge folder.
- **Changes are read from the patches in one `git log`**, with the function names git's own drivers give.

## Limits

- A file that changed only in comments or blank lines still counts as changed; its method does not.
- Compared, outside this repo, with the data of the anchor's own builder: the dates, commits, request numbers,
  test files and the pull requests that broke something are the same. Titles about security are blank here, which is
  stricter, and a few hidden flags, regions and record lines differ.
- Nothing here shows that a briefing improves a fix; that was not measured.

## Acceptance

- [x] AC1: git, records, pull requests and SQL files become the five data files.
- [x] AC2: a hidden ticket, a security text or a masked name reaches no file and no page.
- [x] AC3: a second made-up repo gets its page from settings alone.
- [x] AC4: a build at an earlier commit holds nothing later.
- [x] AC5: a missing or empty input and a git failure each stop the build.

Proving: `tests/test_wiki_brief_build.py`.
