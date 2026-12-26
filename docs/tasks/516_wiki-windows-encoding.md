---
id: 516
slug: wiki-windows-encoding
title: "Wiki kit: work under a Windows console's code page"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: []
---

## Problem

On native Windows a Python child writes a pipe in the ANSI code page. `wiki_kit/graph.py` read it as UTF-8, so
the `·` in the index status crashed `anchor`, `fit` and every other command that asks the graph. The kit's own
output had the same default: a title outside the code page could not be printed.

## Fix

- The graph query is started with `PYTHONIOENCODING=utf-8`.
- `code-atlas-wiki` writes stdout and stderr as UTF-8.

## Acceptance

- AC1: with the pipes set to `cp1252`, `harvest` to `fit` run, and `retrieve` and `render` print a title in UTF-8.
