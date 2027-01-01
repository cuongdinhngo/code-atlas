---
id: 552
slug: impact-caller-root
title: impact takes a caller_root
phase: 2
milestone: "Wiki kit"
status: in-progress
depends_on: [551]
---

# 552 — `impact` takes a `caller_root`

**Problem.** `impact` puts the curated lines on the code beside its answer. It reads them in the main
checkout unless the client reports the linked worktree as its root. An agent whose session started in the
main checkout and who works in a linked worktree gets the lines of the wrong branch, or none.
`read_symbol` and `find_references` take a `caller_root` for this (408); `impact` has none.

**Wanted.** `impact(caller_root=<top of the worktree>)` for one call.

- The curated lines and their states come from that checkout.
- The radius itself stays that of the index, and the answer says that it is about another commit when it
  is, as an answer with roots does (366).
- A value that is no checkout of this repository is refused, with the same words as in the other tools.
- Without it nothing changes.

## Acceptance criteria
- AC1 — With `caller_root`, `curated` holds the lines of the linked worktree and the state of its code,
  while the session's root is the main checkout.
- AC2 — The answer about a worktree on another commit is labelled as it is with roots.
- AC3 — A relative path, a folder that is not there and a checkout of another repository are refused.
- AC4 — Without `caller_root` the answer is byte for byte what it was.
- AC5 — The tool's text and the agent guides say what it changes and what it does not.
