---
id: 548
slug: no-index-no-question
title: Without an index, the curated commands start no second process
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [546, 547]
---

## Goal

`rules --on NAME` and `rules-changed` start no second Python process when the checkout has no index.

## Finding

For a name that only the index can place, `rules --on` starts `code-atlas query` and gives it the question. Without an index
the whole answer is "there is no index". On a large Windows checkout that took 12 to 23 s. Ticket 547 measured the speed
with an index, fresh and behind, and never without one. `rules-check` already looked for the index first.

## Acceptance criteria

- Without an index, `rules --on NAME` and `rules-changed` start no second process, and print what they printed before.
- A test counts the process, not the clock, and fails on the base.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2027-01-01
- **Current phase:** finalise
- **Next action:** the maintainer reviews the PR and merges it after #317
- **Blocked on:** none
- **KEY:** 548 · **TIER: lite** (`/mango:quick`) · branch `fix/548-no-index-no-question` on `fix/546-curated-state-beside@a17bf6be`.
- The combined gate was closed on the maintainer's standing approval (AGENTS.md), not on an answer given for this ticket.

`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`RULE SECTIONS: 3 applicable — 3 by change-type | 0 by recalled handle — §R1.8 (change-type) ✅ the query's own function gives the answer, §R7.5 (change-type) ✅ comments of one line, §R7.6 (change-type) ✅ the changelog entry of 547 grew by one sentence`

Recalled: `measure-the-state-the-user-is-in` · `count-the-cost-not-the-clock`.

| Goal | The one change | Proving test |
|---|---|---|
| No second process without an index | `wiki_kit/graph.py::curated_code` looks for the index, and without one calls the query's own function | `tests/test_wiki_rules_on.py::test_without_an_index_no_process_is_started_to_ask_it` |

## Evidence

- Test alone, without the fix: 2 failed, 84 deselected. With it, the wiki tests: 1,023 passed, 1 skipped (Linux image, at `9490a4bf`).
- Windows, a made-up checkout of 19,991 files without an index, `rules --on dbo.Nope`, 5 runs: middle 0.83 s before, 0.47 s
  after. The 12 to 23 s of the report were not reproduced here; the process that took them is gone.

## Review

`REVIEWER: ON` · `CHALLENGER: OFF` (the lite lane has none). One round on `a17bf6be..f7c2755b`: CHANGES REQUESTED, "LGTM once findings 1-3
land as described". All three landed in `9490a4bf`, inside the two reviewed files, so the second look was verify-only.

| # | Finding | Now |
|---|---|---|
| 1 | a `CA_<LANG>_CMD` that does not parse cost the whole `rules-changed` list | any failure to read the settings goes to the query, which names it |
| 2 | an unknown name in `CA_TOOLS` was no longer reported | checked here too, only when `CA_TOOLS` is set |
| 3 | the test compared the new code with itself | the expected answer comes from the real second process |

Findings 1 and 2 have a test: 2 failed on `f7c2755b`, both pass now.

`Reviewed at 9490a4bf` · files: `wiki_kit/graph.py`, `tests/test_wiki_rules_on.py`

| Dispatch | Tokens |
|---|---|
| `reviewer` | 125,716 |
