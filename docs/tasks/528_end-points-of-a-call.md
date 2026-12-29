---
id: 528
slug: end-points-of-a-call
title: Return only the end points, with the path to each
phase: 2
milestone: null
status: done
depends_on: [525, 527]
---

# 528 — End points

## Problem

To learn which pages a change reaches, a reader had to pick them out of every caller at every depth, page after page.

## Decisions

- **An option on `find_callers`, not a new tool:** `end_points=true`. It excludes the depth, argument and tier filters.
- **The repository says what an end point is.** The `end_points` setting holds `kind=pattern` items over qualified
  names. Without it only files are named, and the answer says so. No framework name is in the core (R1.1, R2).
- **Code outside any function is an end point by itself**, named by its file; a pattern may give it a kind.
- **Only sure links are followed.** A caller behind another link is in `stopped_at`, with its tier and path.
- **`without_caller`** holds the symbols where the walk ended with nothing known to call them.
- **The walk goes on past an end point**, so an action that another one calls does not hide that one.
- It follows callers through a parent (527), a closure to the function that holds it, and a table or a column to
  what reads and writes it. Test code is left out.

## Limits

- One walk opens at most 5,000 symbols; past that `truncated` is true and the answer is a floor.
- `path` is one shortest path, not all of them.
- A file that another file includes is named as it is; its includers are not followed.
- In another worktree the walk reads the built index; `worktree_files_unread` counts the changed files.

## Acceptance

- [x] AC1: each end point comes back once, with its kind, depth and path, at any depth.
- [x] AC2: an unsure link and a symbol without callers are named, not dropped.
- [x] AC3: paging and `truncated` hold; a malformed pattern is refused.

Proving: `tests/test_end_points.py`.
