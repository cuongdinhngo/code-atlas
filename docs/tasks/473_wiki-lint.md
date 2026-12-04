---
id: 473
slug: wiki-lint
title: "Wiki lint"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [471]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K7b** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K7b of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Lint on citations, verbatim quotes, excluded keys, `--retest A..B`, coverage.

## Acceptance criteria

Lint fails on an uncited unit, a quote not in its ticket, and an excluded key.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-04
- **Current phase:** design (Phase 2) — Gate 2 closed on artifacts (`check_lines.py --phase design` exit 0)
- **Next action:** `autorun 473 --resume`: execute the approved change list, then review (challenger only), then finalise
- **Blocked on:** none
- Gate 2 status: cleared
- Gate 0 cleared on the maintainer's answers to W1–W3. Gate 1 cleared on the container baseline (flaky: 6 timing-bound
  exclusions). Gate 2 cleared, with the contract bound at gate2 (`TEST_CMD`, `CHANGED_PATHS`).
- **KEY:** 473 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 473 --until g2` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`.
  The handover grants the branch push and the PR only; it hands no want-decision back, so each one parks.
- Branch `feat/473-wiki-lint`, local only, cut from `main@f8286eb1`, in a worktree. Contract `.mango/run-contract-473.txt`;
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far (for the Phase 5 ledger): refine exposure-checker (`challenger`) 63,951 subagent tokens as the host
  reports them; main loop unmeasured. Budget: call-ceiling unknown (no ledger history for this tier).

## Phase 0 — refine

`PREMISE: 6 reference(s) checked | 0 missing | 2 ambiguous (surfaced, not blocking)`
`RECALL: 2 claim(s) surfaced | 0 by symbol | 2 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 19 unresolved surfaced | 3 want-decision asked | 16 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K7b, D1–D7), `code_atlas/`, `wiki_kit/`, R4.1,
R2.4 (`docs/ENGINEERING_RULES.md`). Ambiguous, surfaced: `--retest A..B` (named only in the epic and this ticket,
defined nowhere) and "coverage" (a prose noun; the epic's INVEST marks it "N: coverage bar"). To be created: the
`lint` command behind the `wiki_kit/cli.py` stub, its module, the proving test.

By handle: `a-named-value-in-the-ticket-is-the-bar` (457-C2) — the AC names three failures (uncited unit, quote not
in its ticket, excluded key); each needs its own failing fixture. `a-closed-vocabulary-is-checked-by-membership`
(421-C1) — tiers and the hidden-key set are closed sets read from `anchor.TIERS` and `exclusion`, never re-typed.

The exposure-checker (1 ticket-blind dispatch) raised nine items; each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | what lint reads | how | every file the kit wrote under `paths.knowledge_dir` — shards, records, pages, `capabilities.toml` (exclusion.md guarantee 4) |
| H2 | an uncited unit | how | a sentence or bullet of prose with no ticket link and no `path:line`; headings, front matter, fences, captions and the stale flag line are not prose (pages.md rule 1, "Stale pages") ⟵X1 |
| H3 | a quote check | how | a byte-exact substring of the ticket's `title`, `body` or a comment body; nothing normalised (schemas.md "Verbatim means this text"), for page quotes and fragment `quote` |
| H4 | finding an excluded key | how | exact id on token boundaries, GitHub ids as `#123`, a fragment `6/2` as ticket `6`; inside another ticket's quote too (exclusion.md "A match is exact", guarantee 4) |
| H5 | fragment checks | how | quote in its ticket, `anchors` ⊆ the ticket's anchor line, ticket not tier D and not excluded (schemas.md "Lint (473) fails a fragment …") |
| H6 | a citation below `pages.min_tier` | how | fails (pages.md "Tiers and exclusion on a page") |
| H7 | missing hidden-keys file | how | exit 6, nothing read (exclusion.md guarantee 1; `wiki_kit/exclusion.py`) |
| H8 | what lint writes | how | nothing; the verdict is the exit status (README "Who writes what") |
| H9 | "whose fragment backs it" | how | a kept fragment of that ticket whose `module` is the page's module exists; the claim's meaning is not checked (pages.md rule 1; schemas.md fragment `module`) ⟵X2 |
| H10 | a valid `path:line` | how | parsed with stale's citation pattern (`wiki_kit/stale.py` `_CITE`), one parser (R1.8) ⟵X3 |
| H11 | exit code and output | how | the next free exit code after the ones in use; one line per finding, `file:line rule`; an excluded key is reported without the key (exclusion.md guarantee 2, "no log line") ⟵X4 |
| H12 | which checks apply to which file kind | how | key scan on every file; quote/anchor/tier on fragments; citation/quote/tier on pages (schemas.md, pages.md, exclusion.md 4) ⟵X6 |
| H13 | front matter | how | lint enforces the rules marked **lint** only (pages.md intro); a page without front matter already fails `stale` (exit 8) ⟵X7 |
| H14 | tier letter / "named, not linked" | how | only the marked part — a citation below `min_tier` — fails (pages.md intro) ⟵X8 |
| H15 | fixtures | how | synthetic only (D7, R2.4) |
| H16 | no model | how | lint is deterministic code in `wiki_kit/` (R4.1, D1) |
| W1 | **coverage**: what lint measures and what bar fails it | want — resolved by human (inbox answer) | (a) report only: the share of tickets at or above `pages.min_tier` that some page cites; never fails |
| W2 | **`--retest A..B`**: what it re-tests, and lint's scope without it | want — resolved by human (inbox answer) | (a) re-check only the pages whose cited files or symbols changed between commits A and B ⟵X9 |
| W3 | **code blocks and generated lists** (pages.md rules 3 and 4): checked in 473, and with what | want — resolved by human (inbox answer) | (b) rule 3 (code equals the file at `revision`, via git) in 473; rule 4 (graph lists) moves to 477, where compile defines the caption ⟵X5 |

### Open questions for the maintainer (verbatim, each needs one pick)

1. **W1 — coverage.** What should lint's "coverage" report, and when should it fail? Options: (a) report only — the
   share of tickets at or above `pages.min_tier` that some page cites, never failing; (b) the same share with a
   minimum in `wiki.config.json` that fails lint below it; (c) per module — every module with a kept fragment has a
   page; (d) something else.
2. **W2 — `--retest A..B`.** What should `lint --retest A..B` do? Options: (a) re-check only the pages whose cited
   files or symbols changed between commits A and B; (b) re-run the code-block and graph-list checks at B instead of
   each page's `revision`; (c) drop it from 473 (record the removal in the epic); (d) something else.
3. **W3 — code blocks and graph lists.** Should 473 check pages.md rules 3 (code equals the file at `revision`, via
   git) and 4 (a graph list re-runs the same, via the graph)? Options: (a) both now, defining the list caption format
   here; (b) rule 3 now, rule 4 with 477 when compile defines the caption; (c) neither now — lint stays on records,
   shards and exclusion as the INVEST says, and the epic is amended.

## Decision log

| Date | Decision | By |
|---|---|---|
| 2026-12-04 | W1 (a) coverage is report-only; W2 (a) `--retest A..B` re-checks pages whose cited files/symbols changed; W3 (b) pages.md rule 3 in 473, rule 4 deferred to 477 (record in epic 465) | by human (inbox answer) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=7 G=1 AC=3`
`CLARIFICATION: 19 raised | 19 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/9 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

W1–W3 count as resolved because the maintainer answered them (Decision log, 2026-12-04). The first run stopped
at `j = 3`. No AC is universal, so there is no inventory N. W1 (a) and W2 (a) each have one clause. W3 (b) has
two clauses: rule 3 in 473 is R6, and rule 4 moving to 477 is R7.

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K7b of the domain wiki kit, as the epic's step table states it" | K7b's row in 465 | ✅ |
| R1 | Scope | "Lint on citations" | H2, H6, H9, H10 | ✅ |
| R2 | Scope | "verbatim quotes" | H3, H5 | ✅ |
| R3 | Scope | "excluded keys" | H4, H7 | ✅ |
| R4 | Scope | "`--retest A..B`" | W2 (a): pages whose cited files/symbols changed in A..B | ✅ by human |
| R5 | Scope | "coverage" | W1 (a): report-only share, never fails | ✅ by human |
| R6 | Decision W3 (b), clause 1 | "rule 3 (code equals the file at `revision`, via git) in 473" | a fenced block must equal its `path:start-end` caption's lines at the page's `revision` | ✅ by human |
| R7 | Decision W3 (b), clause 2 | "rule 4 (graph lists) moves to 477" | pages.md marks rule 4's lint as 477's; 473 adds no graph-list check | ✅ by human |
| AC1 | AC | "Lint fails on an uncited unit" | H2; exit code H11 | ✅ falsifiable |
| AC2 | AC | "a quote not in its ticket" | H3 | ✅ falsifiable |
| AC3 | AC | "and an excluded key" | H4 | ✅ falsifiable |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new module | ✅ |
| C2 | Constraint | "no tracker write" | lint reads files only (H8) | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic fixtures (H15) | ✅ |

**Gap.** `code-atlas-wiki lint` exits 3 ("not built yet", `wiki_kit/cli.py:54`). No module checks a page, a
fragment or an excluded key in written files. `stale.py` already parses pages (`read_page`, `_CITE`, `_LINK`) and
fragments (`read_fragments`), `report.extractable` decides the tier cut, and `exclusion.hidden` decides a hidden row.
`gitutil` reads a blob at a revision (`blob_at`), but nothing lists the paths that changed between two commits.

**Blast radius.** The entry point is `wiki_kit/cli.py` `main`. It reads `stale.read_page`/`read_fragments`,
`anchor.read_tickets`/`read_anchors`, `records.TARGET_LISTS` and `report.extractable`, and changes none of them. One
reader is added to `code_atlas/gitutil.py`, and its only caller is lint. `tests/test_wiki_kit.py:105` derives the
not-built set from `cli.BUILT`, so lint drops out of it without an edit. lint writes nothing and spawns only `git
cat-file` and `git diff`, which are already listed. The derived write, git and network sweeps
(`test_index_artifact_trust.py:313`, `test_security_standard.py:303,363`) cover the new module unchanged. Repos
touched: `app` only.

`BASELINE: flaky — 6 timing-bound tests fail under pytest -n auto and pass serially: test_install_skew::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout, test_config_provenance::test_the_added_cost_is_one_small_read, test_edge_health_per_language::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by, test_search_exactness_band::test_banding_adds_no_query_and_no_measurable_cost, test_status_during_a_build::test_the_probe_costs_one_lock_test_per_call, test_profile_incremental::test_phase_times_cover_named_phases_and_sum_near_wall`

The baseline ran on a POSIX host: a podman container built by `docker/Dockerfile` from a clone checked out at the
base. The tree is the base itself, not this branch's doc commit. The full suite is the delta-green bar. Each of the
six is a wall-clock or cost bound outside the change, so each is a **baseline exclusion**. Execute proves that no
test outside these six goes red.

Ran at f8286eb126876600ad30b07a6f0069913c92bb81 (pre-change)
```
$ docker run --rm code-atlas-test-473base sh -c "pytest -n auto --dist loadfile -q -p no:cacheprovider 2>&1 | tail -40"
FAILED tests/test_install_skew.py::test_a_silent_adapter_cannot_hold_the_hook_past_its_timeout
FAILED tests/test_config_provenance.py::test_the_added_cost_is_one_small_read
FAILED tests/test_edge_health_per_language.py::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by
FAILED tests/test_search_exactness_band.py::test_banding_adds_no_query_and_no_measurable_cost
FAILED tests/test_status_during_a_build.py::test_the_probe_costs_one_lock_test_per_call
FAILED tests/test_profile_incremental.py::test_phase_times_cover_named_phases_and_sum_near_wall
6 failed, 6495 passed, 8 skipped in 519.40s (0:08:39)
```

Ran at f8286eb126876600ad30b07a6f0069913c92bb81 (pre-change)
```
$ docker run --rm code-atlas-test-473base sh -c "pytest -q -p no:cacheprovider <the six ids above> 2>&1 | tail -3"
......                                                                   [100%]
6 passed in 19.55s
```

`RULE SECTIONS: 9 applicable — 9 by change-type | 0 by recalled handle — §1 (change-type) ✅ R1.4 lint reads files and spawns git through gitutil, no SQLite, and R1.8 reuses stale's page parser and _CITE, report.extractable and exclusion.hidden, §2 (change-type) ✅ R2.4 every fixture synthetic in tmp_path, §3 (change-type) N/A because no node/edge vocabulary, qname or versioned document shape changes, §4 (change-type) ✅ R4.1 no model in wiki_kit/lint.py, which the 467 gate covers, and R4.2 findings sorted by file and line, §5 (change-type) ✅ R5.3 a bad --retest range is a usage error and R5.6 a cited name whose file cannot be found is retested, never read as unchanged, §6 (change-type) ✅ R6.5 and R6.8 each AC failure built in a fixture and its test seen red, §7 (change-type) ✅ R7.2 bookkeeping; R7.5 comments of 3 lines or fewer; R7.6 pages.md replaces the rule-4 line, §8 (change-type) N/A because no dependency is added, §9 (change-type) ✅ R9.1 a caption path read from a page is checked repo-relative before git reads it and R9.2 the new diff reader takes two full object ids after --end-of-options`

Neither recalled handle is a rulebook `handle:`, so that source adds no section. The handles are answered in
Phase 2.

## Phase 2 — design

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-named-value-in-the-ticket-is-the-bar`: traced. The AC names three failures, and each one gets its own failing
  fixture and test (`test_an_uncited_unit_fails`, `test_a_quote_not_in_its_ticket_fails`,
  `test_an_excluded_key_fails_without_printing_it`).
- `a-closed-vocabulary-is-checked-by-membership`: traced. Tiers come from `anchor.TIERS` through
  `report.extractable`, the anchor-line lists come from `records.TARGET_LISTS`, and a hidden row is judged by
  `exclusion.hidden`. lint re-types none of these sets.

Ran at f8286eb126876600ad30b07a6f0069913c92bb81 (pre-change)
```
$ grep -n "Lint fails on" docs/tasks/473_wiki-lint.md
24:Lint fails on an uncited unit, a quote not in its ticket, and an excluded key.
$ grep -n "^TIERS\|^TARGET_LISTS\|^def extractable\|^def hidden" wiki_kit/anchor.py wiki_kit/records.py wiki_kit/report.py wiki_kit/exclusion.py
wiki_kit/anchor.py:39:TIERS: tuple[str, ...] = tuple(schema()["$defs"]["tier"]["enum"])
wiki_kit/records.py:22:TIERS = ("A", "B", "C")
wiki_kit/records.py:24:TARGET_LISTS = ("symbols", "files", "tables", "named")
wiki_kit/report.py:43:def extractable(tier: str, min_tier: str) -> bool:
wiki_kit/exclusion.py:60:def hidden(row: Mapping[str, Any], keys: frozenset[str]) -> bool:
$ grep -rn "cli.BUILT\|NOT_BUILT" tests/ --include=*.py
tests/test_wiki_github.py:386:    assert cli.main(["--repo", str(tmp_path), "harvest"]) == cli.NOT_BUILT
tests/test_wiki_kit.py:105:@pytest.mark.parametrize("command", sorted(set(cli.COMMANDS) - cli.BUILT))
tests/test_wiki_kit.py:110:    assert code == cli.NOT_BUILT
```

`test_wiki_github.py:386` is the Jira-harvest arm of `NOT_BUILT`, and lint does not touch it.
`test_wiki_kit.py:105-110` is parametrized over the derived set, so it needs no edit.

**Approach.** Add a new module, `wiki_kit/lint.py`. It reads the tree and writes nothing (H8), then returns sorted
findings, each `path:line rule`, plus one coverage line. It makes five checks:

1. **Key scan.** It scans every file under `paths.knowledge_dir` except the hidden-keys file (H1, H4, H12):
   - A JSONL row that `exclusion.hidden` judges hidden is a finding.
   - On any line, an excluded key is a finding where it stands on token boundaries: `FIELD-12` not followed by
     a word character, a GitHub id as `#12` or `/issues/12` or `/pull/12`, and a fragment `12/3` read as ticket
     `12`.
   - The finding names the rule `excluded-key` and never the key (H11).
2. **Fragments.** Each kept row of `fragments/*.jsonl` must pass three checks (H5):
   - its `quote` is a byte-exact substring of the ticket's `title`, `body` or a comment `body` (H3);
   - its `anchors` are a subset of the anchor line's `TARGET_LISTS`;
   - its ticket is not tier D.
3. **Pages.** Each `pages/*.md` is read by `stale.read_page`. A page it refuses is a `page` finding (H13). A
   unit is a bullet, or a sentence of a paragraph, outside fences, front matter, headings, stale flags,
   HTML-only lines and code captions (H2). A sentence ends at `.`, `!` or `?` followed by whitespace. Each unit
   must cite:
   - either a `path:line` matched by `stale._CITE`, or a link whose text holds a key that has a kept fragment for
     the page's module (H9, H10). Anything else is `uncited`;
   - every ticket key in its links at or above `pages.min_tier`. Below that is `tier` (H6);
   - every quoted span (`"…"` or `“…”`, outside code spans) as a byte-exact substring of one of the unit's
     linked tickets. Anything else is `quote` (H3).
4. **Code blocks (R6).** A fenced block must sit under a `path:start-end` caption on the line before it. The
   path must be repo-relative and must not contain `..`. The block must equal those lines of
   `gitutil.blob_at(revision, path)`. A missing caption, an unreadable file or a mismatch is `code`.
5. **Coverage (R5).** Coverage is the share of kept tickets at or above `min_tier` whose key some page links. It
   prints as `report._share` output and never fails (W1 a).

`--retest A..B` (R4, W2 a) takes two full object ids. It checks only the pages that have a cited file in
`gitutil.changed_between(A, B)`. A page's cited files are:
- its `path:line` and caption paths;
- its fragment anchors that are files, and the files of its symbol anchors, read from `snapshots/<revision>.json`.

A cited name with no file found retests the page (R5.6). If git cannot answer, the run fails. The key scan, the
fragment checks and coverage always run whole, because exclusion guarantee 4 covers "any file the kit wrote".

`cli.py` runs lint and exits `10` (`LINT_FAILED`) on any finding or unreadable input. A bad range is a usage
error (exit 2).

**Rejected alternatives:**
1. Judging `--retest` by symbol fingerprints (384), as `stale` does. That needs a built graph and a snapshot at A,
   and lint should run with no index. A changed file is a superset that over-checks, never under-checks.
2. Comparing two `blob_at` reads per cited file instead of `git diff`. `None` cannot tell "absent" from "git
   failed" (R5.6).
3. A separate quote/citation parser. A second `path:line` reader would drift from `stale`'s (R1.8).
4. Exempting tables or `<details>` evidence from the unit rule until 477. That leaves a hole an uncited summary
   walks through. 477 adds the generated-list exemption together with its caption (R7).

**Assumptions.**
- `stale.read_page` strips earlier flags and refuses a page without front matter or a full revision: verified
  (`wiki_kit/stale.py:153-182`).
- `gitutil._run` puts `--no-ext-diff` on every `diff`: verified (`code_atlas/gitutil.py`, `_run`).
- `git diff --name-only -z A B` lists the paths that differ between two commits: verified git behaviour, and the
  `--retest` integration test runs it in a real repo.

No assumption is `novel-untested`.

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| lint checks | `wiki_kit/lint.py` (new) | 477's `/wiki-lint` skill; reads stale, anchor, records, report, exclusion, shards | R1–R6, AC1–AC3, H1–H14 | 1/4 |
| `lint [--retest A..B]`, exit 10 | `wiki_kit/cli.py` | `tests/test_wiki_kit.py:105` (derived, no edit) | R4, AC1–AC3 | 2/4 |
| `changed_between` reader | `code_atlas/gitutil.py` | `test_git_revision_arguments.py`, `test_security_standard.py:303` (diff already listed) | R4 | 3/4 |
| proving test | `tests/test_wiki_lint.py` (new) | none identified | AC1–AC3, R1–R6 | 4/4 |
| units, coverage and `--retest` stated; rule 4 lint moved to 477 | `docs/wiki-standard/pages.md` | 477 compile; `tests/test_doc_size_budget.py` | R1, R5, R7 | — |
| lint row: `--retest`, exit 10 | `docs/wiki-standard/README.md` | 477 skills | R4 | — |
| bookkeeping | `docs/tasks/473_wiki-lint.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `tests/test_backlog_bookkeeping.py` | R7.2 | — |
| lesson (deferred block, `--defer`) | `docs/LESSONS.md` | the bookkeeping branch | R7.2 | — |

**Rule compliance.**
- R1.4: no SQLite.
- R1.8: one page parser, one citation pattern, one tier predicate, one hidden predicate.
- R2.4: synthetic fixtures only.
- R4.1: no model.
- R4.2: findings sorted.
- R5.3: a bad range is a usage error.
- R5.6: an unknown file retests.
- R6.5: each check's red run goes in Phase 3.
- R7.5: comments stay at 3 lines or fewer.
- R9.1: a caption path from a page is validated before git reads it.
- R9.2: revisions are full object ids after `--end-of-options`, and only `gitutil` spawns git.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 uncited unit | logic | unit: `test_an_uncited_unit_fails` | authored | ✅ |
| AC2 quote not in its ticket | logic | unit: `test_a_quote_not_in_its_ticket_fails` (page quote and fragment quote) | authored | ✅ |
| AC3 excluded key | logic | unit: `test_an_excluded_key_fails_without_printing_it` (page, another ticket's quote, records) | authored | ✅ |
| R1 tier and backing | logic | unit: `test_a_citation_below_min_tier_fails`, `test_a_ticket_link_without_its_fragment_is_uncited` | authored | ✅ |
| R2 fragment anchors | logic | unit: `test_a_fragment_outside_its_anchor_line_fails` | authored | ✅ |
| R4 `--retest A..B` | integration (git) | integration: `test_retest_checks_only_pages_whose_cited_files_changed`, `test_retest_refuses_a_range_that_is_not_two_object_ids` | authored git repo in `tmp_path` | ✅ |
| R5 coverage | logic | unit: `test_a_clean_wiki_passes_and_reports_coverage` | authored | ✅ |
| R6 code blocks | integration (git) | integration: `test_a_code_block_must_equal_the_file_at_revision` | authored git repo in `tmp_path` | ✅ |
| CLI exit and no write | process boundary | integration: `test_cli_lint_exits_10_and_writes_nothing` | authored | ✅ |

None of these ACs is input-shape-dependent. Each test writes down its expected finding (`path:line rule`) before
it runs. The unit rule is a fixed definition in pages.md, not a judgement. The residual risk is that a real
compiled page splits where a reader would not, for example at "e.g.". That only fails closed (more `uncited`
findings, never fewer), and it goes in DISCLOSURE.

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_lint.py`, run with `uv run --frozen pytest -q -p no:cacheprovider tests/test_wiki_lint.py`.
**Regression guards:** `tests/test_wiki_kit.py`, `tests/test_wiki_stale.py`, `tests/test_wiki_report.py`,
`tests/test_git_revision_arguments.py`, `tests/test_security_standard.py`, `tests/test_index_artifact_trust.py`,
`tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`.

**Rollback.** Revert the branch. lint writes nothing, so no data needs undoing. Porting: one repo (`app`).
`SCOPE: M` holds. The new module is about 300 lines, and the other files change in single places.

**Not in this change, and recorded:** epic 465's K7b row and 477's stub are other tickets' docs. The runner does
not edit them, so the rule-4 move is stated in `docs/wiki-standard/pages.md` and in this ticket's Decision log.
