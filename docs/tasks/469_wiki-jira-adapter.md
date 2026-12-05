---
id: 469
slug: wiki-jira-adapter
title: "Wiki tracker adapter: Jira (read-only)"
phase: 2
milestone: "Domain wiki kit"
status: todo
depends_on: [467, 468]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K4** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K4 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

Jira REST GET only, ADF → text, changelog, into the ticket schema.

## Acceptance criteria

Passes 468's shared schema test; the adapter has no write verb.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-05
- **Current phase:** design
- **Next action:** build stage — `autorun 469 --resume` runs execute on the approved change list (branch and contract exist)
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design` exit 0; contract bound at gate2
- **KEY:** 469 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 469 --until g2` under `/mango:orchestrate` —
  `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` · `--defer docs/LESSONS.md`. HOW-decisions
  are the run's under the handover; a genuine want-decision parks.
- Branch `feat/469-wiki-jira-adapter` from `main@0279ea73`, in a worktree. Contract `.mango/run-contract-469.txt`;
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 29 unresolved surfaced | 0 want-decision asked | 29 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (D1–D7, row 469), 467 and 468 (both `done`), 468's shared
schema test (`tests/test_wiki_ticket_schema.py` over `tests/wiki_trackers.ADAPTERS`), the Ticket table
(`docs/wiki-standard/schemas.md`), R4.1, R2.4. To be created: `wiki_kit/jira.py` and its synthetic pages.

Exposure-checker (`challenger`, 1 dispatch, 57,397 tokens — the Phase 5 ledger row): 8 un-exposed, filed as H22–H29, and 3 called misclassified (H2, H10, H13).
Each of the three stays how on a citation that sets no acceptance bar, and all three are in DISCLOSURE for the maintainer:
H2 follows the ticket's own words "ADF → text" (ADF is the REST v3 body format; Data Center has none); H10 follows 468's
merged H17 (mentions are tracker text, kept verbatim); H13 and H22 follow exclusion.md, which makes a person, not a
tracker attribute, the judge of what is hidden — and a key-level gate cannot hide part of a ticket.

`RECALL: 4 claim(s) surfaced | 0 by symbol | 3 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By handle: `a-subset-reader-must-fail-closed` (R6.5) — the reply reader and the ADF walk refuse a shape they do not know
(H10, H19); `accept-by-kind-not-reject-by-kind` (457-C1) — the changelog fields and the ADF node kinds are allow-lists
(H10, H12); `a-trust-root-never-rides-in-the-input` (431-C1) — the next page is built from `base_url`, never a URL the
reply carries, and a redirect is refused (H4, H6). By area: 398-C1 (test harness / git worktrees) — the build stage runs
the suite with `PYTHONPATH` at the worktree.

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | which REST calls | how | `GET /rest/api/3/search/jql` (`jql`, `fields`, `expand=changelog`, `maxResults=100`, `nextPageToken`); `/issue/<key>/comment` and `/issue/<key>/changelog` only for an issue whose embedded list is truncated (`total` > returned) — no N+1 (scope "REST GET only"; 468's rejected alternative 1; SEC-IN-09) |
| H2 | which Jira | how | Cloud REST v3: the only API whose bodies are ADF (scope "ADF → text"); a string body where ADF is expected fails closed, so Data Center is refused, never misread |
| H3 | credentials | how | `JIRA_EMAIL` + `JIRA_API_TOKEN` from the environment as HTTP Basic (Atlassian Cloud REST auth); never a config key (the config schema is closed, 466; SEC-SC-09); missing → a harvest error naming the two variables; the token is never printed |
| H4 | transport | how | stdlib `urllib.request` (R8.2), GET only, 600 s timeout, a reply-size cap, redirects refused so the `Authorization` header cannot follow to another host (SEC-IN-09; 431-C1) |
| H5 | "no write verb" | how | one getter, `http_get`, whose first act is `require_read_only(url)`: `https`, under `base_url`, path one of the three allow-listed; the kit-wide write-word sweep (468) covers `jira.py`, and a sibling test pins the guard first (AC; C2) |
| H6 | pagination | how | the next page is built from `base_url` + `nextPageToken` / `startAt`; a URL in the reply (`self`, `next`) is never followed (431-C1) |
| H7 | `id`, `url`, `project` | how | `id` is the issue key, which must match `^<project>-[0-9]+$`; `url` is `<base_url>/browse/<key>`; `project` must be a Jira key `^[A-Z][A-Z0-9_]*$` before it reaches JQL (schemas.md `id`; SEC-IN-01, R9.1) |
| H8 | `type`, `state` | how | `type` is `issuetype.name` lower-cased (schemas.md's examples `bug`, `story`); `state` is `status.name` as printed (schemas.md "as it prints it") |
| H9 | `body` | how | the ADF text of `description`; null is `""` (schemas.md "may be empty") |
| H10 | ADF → text | how | text nodes verbatim, `hardBreak` a newline, block nodes joined by a newline, `mention`/`emoji`/`status`/`inlineCard`/`date` from their attrs, media nodes empty; marks dropped, text kept; any other node type fails the harvest (R6.5; 457-C1); a mention keeps its text as 468 H17 kept `@name` |
| H11 | times | how | Jira's `2026-03-04T05:06:07.000+0000` converted to UTC `2026-03-04T05:06:07Z`, milliseconds dropped; anything else fails closed (schemas.md "Times are ISO 8601 in UTC") |
| H12 | changelog depth | how | the whole history (every page), items whose `fieldId` is `status`, `resolution`, `summary`, `issuetype`, `priority`, `labels`, `fixVersions`, `versions` or `components`; assignee, reporter and every custom field skipped (schemas.md "field changes", "No field holds a person"; 457-C1; 468 H4) |
| H13 | which comments | how | every comment, author dropped; a comment with a `visibility` restriction or `jsdPublic: false` is skipped — the tracker narrowed its audience below the ticket's, and the key-level gate cannot hide part of a ticket (exclusion.md "Some tickets must never reach the wiki", "A match is exact") |
| H14 | `links` | how | `issuelinks` (both directions) and `parent` → `{rel: "ticket", target: <key>}`; no commit link: Jira's development panel is not public REST, and 470 finds commits by `key_pattern` (schemas.md "another ticket") |
| H15 | `since` | how | JQL `created >= "<since>"` (in the Jira user's zone, a superset), then filtered on the UTC `created` (schemas.md config "created on or after"; 468 H6) |
| H16 | harvest wiring | how | `FETCHERS["jira"]`; `PENDING` and the CLI's not-built harvest branch go; 468's `test_a_jira_harvest_names_the_ticket_that_builds_it` is replaced by a Jira harvest test (README "Who writes what") |
| H17 | tests | how | recorded synthetic pages through an injected getter; the real `http_get` against a fake opener; never the network (D7, R2.4); `ADAPTERS` gains `jira` (468 H11) |
| H18 | threat model | how | SECURITY.md "Network calls" gains the Jira bullet; SEC-IN-09 cites the timeout and size-cap tests (SEC-GV-03) |
| H19 | a bad reply | how | not JSON, a wrong shape or an HTTP error status fails the harvest before a write, naming the status only, never a header or body (R6.5; SEC-MCP-07's no-secret rule) |
| H20 | docs | how | schemas.md gains a Jira paragraph beside GitHub's; README's config paragraph names the two variables (R7.2) |
| H21 | `base_url` | how | `https://host[/context]`, no query, fragment or userinfo, trailing `/` stripped (config schema `^https://`; SEC-IN-01) |
| H22 | issue security levels | how | harvested like any ticket: the hidden-keys file is the one gate and "A person fills it", "no key derived from a label" (exclusion.md) |
| H23 | Service Management internal comments | how | skipped with H13 (`jsdPublic: false`) |
| H24 | one bad ticket | how | fails the whole harvest, nothing written (harvest.py "every ticket is checked … before anything is written"; 468 H19; R6.5) |
| H25 | which issues | how | every issue of the one `project`, every type, sub-tasks included — GitHub's "issues and PRs, all" (config schema `project` "jira: the project key") |
| H26 | link types | how | flattened to `rel: "ticket"`: the Ticket table names the rel kinds a PR, a commit, another ticket, and no consumer reads a link type (anchor.py reads `rel == "commit"` only) |
| H27 | order | how | comments, changelog and links sorted, duplicates dropped (R4.2; `ticket_problems` refuses unsorted) |
| H28 | changelog values | how | `fromString` / `toString`, `""` when null — the text the tracker prints (schemas.md "as it prints it") |
| H29 | month bucketing | how | 468's `harvest` by `created`, unchanged (harvest.py) |

## Phase 1 — analysis

`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=3 G=1 AC=2`
`CLARIFICATION: 29 raised | 29 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/14 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Goal | "Step K4 of the domain wiki kit, as the epic's step table states it" | K4's row in 465 | ✅ |
| R1 | Scope | "Jira REST GET only" | `wiki_kit/jira.py`; H1, H3–H7, H21 | ✅ |
| R2 | Scope | "ADF → text, changelog" | H9–H13, H28 | ✅ |
| R3 | Scope | "into the ticket schema" | `ticket_problems`; `harvest` writes shards (H8, H14–H16, H27) | ✅ |
| AC1 | AC | "Passes 468's shared schema test" | `ADAPTERS["jira"]` runs every test in `tests/test_wiki_ticket_schema.py` | ✅ |
| AC2 | AC | "the adapter has no write verb" | H5 | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | 467's gate covers the new module | ✅ |
| C2 | Constraint | "no tracker write" | H5 | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | `EXAMPLE` project on `tracker.example.org`, synthetic pages only (D7) | ✅ |

**Gap.** `harvest` on a Jira config exits 3 naming 469 (`wiki_kit/harvest.py` `PENDING`, `wiki_kit/cli.py`); no Jira reader,
no ADF walk. The network sweep already sees a `urllib.request` import and SECURITY.md already lists `wiki_kit/`.

`BASELINE: red — tests/test_wiki_kit.py::test_a_config_linked_from_outside_the_repo_is_refused, tests/test_wiki_kit.py::test_a_shard_directory_linked_out_of_the_repo_is_refused (WinError 1314: this Windows host cannot create a symlink; a platform exclusion — the suite is POSIX, AGENTS.md — not a regression)`

Ran at 0279ea73 (pre-change)
```
$ .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_wiki_github.py tests/test_wiki_ticket_schema.py tests/test_wiki_kit.py tests/test_security_standard.py tests/test_no_client_identifiers.py tests/test_doc_size_budget.py tests/test_backlog_bookkeeping.py tests/test_agent_chain_budget.py
2 failed, 547 passed, 4 skipped in 39.47s
```

`RULE SECTIONS: 6 applicable — 4 by change-type | 2 by recalled handle — §2 (change-type) ✅ R2.4 synthetic pages only, §4 (change-type) ✅ R4.1 no model in the kit and R4.2 the same pages give the same bytes, §8 (change-type) ✅ R8.2 stdlib HTTP, no new dependency, §9 (change-type) ✅ R9.1 and SEC-IN-01/09 for a new network reader, §6 (recalled handle) ✅ R6.5 the reply reader, the ADF walk and the URL guard fail closed, each guard seen red, §3 (recalled handle) ✅ R3.5 the ticket document stays at schema_version 1 (no field added)`

## Phase 2 — design

`HANDLES: 3 recalled | 3 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-subset-reader-must-fail-closed` — traced: `grep -c "raise HarvestError" wiki_kit/github.py` → 11
  in the sibling reader (`pages`, `_text`, `_number`, labels); `jira.py` follows it, and `test_a_reply_of_the_wrong_shape_fails_closed`
  plus `test_an_unknown_adf_node_fails_closed` are the proving rows.
- `accept-by-kind-not-reject-by-kind` — traced: `github.py` `_CHANGES` is an allow-list (8 kinds); `jira.py` holds
  `CHANGELOG_FIELDS` and `ADF_BLOCKS`/`ADF_INLINE` the same way; `test_the_changelog_keeps_only_listed_fields` plants
  `assignee` and a custom field.
- `a-trust-root-never-rides-in-the-input` — traced: `github.py` builds every endpoint from `config.project`
  (`_fetch`); `jira.py` builds every URL from `base_url`, and `test_a_reply_url_is_never_followed` plants a foreign
  `self`/`next`; `test_a_redirect_is_refused` plants a 302.

**Approach.** `jira.py` mirrors `github.py`: `require_read_only(url)` and one `http_get(url)` (a urllib opener with
redirects refused, Basic auth from the environment, a timeout and a size cap) are the only network path; `fetch_tickets`
pages `/search/jql`, tops up a truncated comment or changelog list per issue, and maps each issue to a ticket through
`adf_text`. `harvest.py` registers it; `cli.py` loses the not-built harvest branch.
**Rejected:** (1) per-issue comment and changelog calls for every issue: N+1 against the rate limit; (2) the `jira` PyPI
client: a new dependency for three GETs (R8.2); (3) `curl` through `subprocess`: the token would sit in an argv or a
file, and a second spawn joins the sweep's allow-list; (4) REST v2 with wiki markup: the ticket names ADF.
**Assumptions:** Cloud's `/search/jql` returns `issues`, `nextPageToken` and `isLast`, and honours `expand=changelog`
(Atlassian REST v3 reference, the enhanced search that replaced `/search`). Not checkable offline; DISCLOSURE names it.

Smallest change-list

| File/area | Change | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| `wiki_kit/jira.py` | the adapter: guard, getter, ADF walk, mapping | 470 reads its tickets | R1, R2, R3, AC2 | 1/3 |
| `wiki_kit/harvest.py` | `FETCHERS["jira"]`, `PENDING` removed | `cli.py` | R3 | 2/3 |
| `wiki_kit/cli.py` | the not-built harvest branch removed | `tests/test_wiki_kit.py` | R3 | 3/3 |
| `tests/test_wiki_jira.py` | proving tests | — | AC1, AC2, R1, R2 | — |
| `tests/wiki_trackers.py` | `jira_config`, `recorded_jira`, `ADAPTERS["jira"]` | every shared schema test | AC1 | — |
| `tests/fixtures/wiki/jira_pages.json` | synthetic pages | — | AC1, C3 | — |
| `tests/test_wiki_github.py` | the not-built Jira test removed (H16) | — | R3 | — |
| `SECURITY.md` | the Jira bullet under "Network calls" | `test_security_standard.py` | C2 | — |
| `docs/SECURITY_STANDARD.md` | SEC-IN-09 cites the Jira timeout and size-cap tests | `test_security_standard.py` | C2 | — |
| `docs/wiki-standard/schemas.md` | the Jira mapping paragraph | 470 | R2 | — |
| `docs/wiki-standard/README.md` | the two credential variables | — | R1 | — |
| `docs/tasks/469_wiki-jira-adapter.md` | working doc, status | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/BACKLOG.md` | 469's row | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/TOKEN_LEDGER.md` | 469's spend row | `test_backlog_bookkeeping.py` | R7.2 | — |

`docs/LESSONS.md` matches `--defer`: any lesson is written as a ```` ```deferred docs/LESSONS.md ```` block under Phase 5.

**Rule compliance.** R1.4: tickets are written only through 468's `harvest` and `shards`. R2.4: synthetic pages on
`tracker.example.org`. R4.1: no model import or id, gate-checked. R4.2: sorted lists, canonical shards, a rerun is
byte-equal. R6.5: the reader, the ADF walk and the URL guard fail closed; each guard's red run goes in Phase 3. R7.5:
comments ≤ 3 lines. R8.2: stdlib only. §9: GET only, `https`, a timeout and a size cap, no redirect, no secret in an
error, the network reader listed in SECURITY.md.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic (JSON mapping) | unit: the shared schema test over `ADAPTERS["jira"]`, `test_an_issue_maps_to_a_ticket`, `test_adf_becomes_text` | synthetic (`tests/fixtures/wiki/jira_pages.json`) | ✅ |
| AC2 | network boundary (HTTP method and URL) | unit: `test_require_read_only_refuses_every_other_url`, `test_the_getter_checks_before_it_opens`, the kit-wide write-word sweep, `test_a_redirect_is_refused` | synthetic (a fake opener) | ✅ |
| R2 | logic | unit: `test_the_changelog_keeps_only_listed_fields`, `test_a_truncated_list_is_topped_up`, `test_a_restricted_comment_is_skipped` | synthetic | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

AC1's bar is 468's shared test over synthetic pages (epic D7 "Proven on synthetic fixtures only"), so no AC depends on a
real tenant's shapes; the pilot (K12) is where a real reply is first read.

**Proving test:** `tests/test_wiki_jira.py` + `tests/test_wiki_ticket_schema.py` — `uv run --no-sync python -m pytest -q -p no:cacheprovider tests/test_wiki_jira.py tests/test_wiki_ticket_schema.py`.
**Regression guards:** `tests/test_wiki_github.py`, `tests/test_wiki_kit.py`, `tests/test_security_standard.py`, `tests/test_no_client_identifiers.py`, `tests/test_doc_size_budget.py`, `tests/test_backlog_bookkeeping.py`.
Rollback: revert the branch. `SCOPE: M` holds.
