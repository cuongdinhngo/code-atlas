---
id: 464
slug: tools-hidden-by-allowlist
title: "Say which tools a `CA_TOOLS` allow-list hides, so an upgrade's new tools are not lost silently"
phase: 2
milestone: "0.11 Verify & Compute"
status: done
depends_on: [268]
---

## Why this exists

Round-4 field read on the anchor (2026-11-27, 819 PRs over 3 weeks, 128 with the 0.11 trial lines
filled in). `verify_refs` and `compute` were used **0** times. That was not because agents chose
not to use them: the anchor's `CA_TOOLS` still listed the 24 tools of 0.10, so the session never
received either tool. All 120 "not used" lines meant "not available", and 442 never started.

- `allowed_tools()` (`code_atlas/main.py`) serves exactly the names listed. A list written for one
  version freezes the tool set: every tool a later version adds stays off, and nothing says so.
- The server instructions are already cut to the tools that are served (268, `instructions.py`).
  The plugin's `SKILL.md` is static text, so it still routes to `compute` and `verify_refs`.
- `get_index_status` already receives the served set (`create(config, registered)`), but only
  uses it for suggestions. No field names what was cut.

## Scope

1. `get_index_status` adds `tools_not_served`: the names in `TOOL_NAMES` that `CA_TOOLS` leaves
   out, plus one hint (unset `CA_TOOLS`, or add the names). Omitted when nothing is cut
   (omit-when-empty, 061). Shown at `minimal` too, because it explains every later miss.
2. The SessionStart state line adds `hidden by CA_TOOLS: <names>` (or a count past 3) whenever
   the cut hides a tool. Wording is decided in design. The line is what a person sees; status is
   what an agent sees.
3. `SKILL.md` gains one sentence: a tool named here that is not in your tool list is hidden by
   `CA_TOOLS`. Say so in the answer instead of silently falling back to grep.
4. Upgrade note in README and CHANGELOG: when `CA_TOOLS` is set, new tools are not served.

Out of scope: a deny-list or `+new` syntax for `CA_TOOLS`. One allow-list stays the only knob
(R1.2); this ticket makes its cost visible, nothing more.

## Acceptance

1. `CA_TOOLS` = the 0.10 list → status `tools_not_served == ["compute", "verify_refs"]` with
   the hint; `CA_TOOLS` unset → no field (golden).
2. The state hook under the same env shows the hidden count; unset → line unchanged byte for byte.
3. `tests/test_claude_code_plugin.py` holds the `SKILL.md` sentence.
4. The anchor, with the field shipped: the status read before the restart in 442 names the two
   tools. Report it.

## Session status

- **Last updated:** 2026-12-05
- **Current phase:** finalise (Phase 5) — PR [#222](https://github.com/cuongdinhngo/code-atlas/pull/222) open against `main`
- **Next action:** human merge; then the post-merge RECONCILE
- **Blocked on:** 
- Gate 2 status: cleared — `check_lines.py --phase design`; contract bound at gate2
- **KEY:** 464 · **work_doc_mode:** embed · `TRACK: backend` · Run mode: `autorun 464 --no-reviewer` under
  `/mango:orchestrate` — `REVIEWER: OFF` (`--no-reviewer`) · `CHALLENGER: ON` · `cost_tier: standard` ·
  `docs/LESSONS.md` deferred. HOW-decisions are the run's under the handover; a genuine want-decision parks.
- Branch `feat/464-tools-hidden-by-allowlist`, cut from `main@0279ea73`, in a worktree. Dependency 268 landed
  (`beb62598`, PR #350). Contract `.mango/run-contract-464.txt`; RECONCILE t0:
  `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Budget: call-ceiling unknown (no call-count history for this tier).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`REFINE: 13 unresolved surfaced | 0 want-decision asked | 13 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: `allowed_tools()` and `TOOL_NAMES` (`code_atlas/main.py`), the cut instructions
(268, `code_atlas/instructions.py`), `get_index_status.create(config, registered)`, the SessionStart state hook
(`code_atlas/hooks/state.py`), the generated `SKILL.md` (`scripts/gen_skill.py`), `tests/test_claude_code_plugin.py`,
omit-when-empty (061).

`RECALL: 5 claim(s) surfaced | 1 by symbol | 2 by handle | 2 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`

By symbol: 452-C2 (write counted lines with no inner backticks). By handle: `a-claim-lives-in-every-copy` (435-C1) —
the "24 tools" count lives in README twice, both moved to 26 (H8); `a-baseline-needs-a-frozen-tree` (411-C1) — the
baseline runs from a clean clone of the base SHA, not the worktree. By area: 381-C1 (`systemMessage` is what a person
sees), 398-C1 (worktree harness: line endings and `.git` file break committable tests).

The exposure-checker (1 ticket-blind dispatch) raised three items; each is folded below (E1–E3).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | where the hidden set comes from | how | `config.tools`, not the registered set: the state hook and the instructions call `create(config, ())`, so only the config sees the cut on every path (`state.py`, `instructions.py`) |
| H2 | field shape | how | `tools_not_served` list in `TOOL_NAMES` order plus a sibling `tools_not_served_hint`; both omitted when nothing is cut, present on every level and on an unbuilt index (Scope 1; 061) |
| H3 | one wording for every reader | how | the clause rides `summary`, so status, the instructions header and the state line say the same words (268 builds the header from the summary) |
| H4 | settled index | how | the clause is appended to the REMINDER, never replacing it: the route stays and the cut is added. Off the settled path the line is the summary, which already ends with it |
| H5 | a person sees it | how | `screen_lines` treats a line carrying `hidden by CA_TOOLS` as acted, so it goes to `systemMessage` (Scope 2 "what a person sees"; 381-C1) |
| H6 | wording | how | ` — hidden by CA_TOOLS: a, b`; past three names ` — hidden by CA_TOOLS: N tools` (Scope 2 "or a count past 3") |
| H7 | AC4, the anchor read | how | a recorded exclusion with an expiry: it needs the shipped release on the anchor, read in 442 (454's AC4 precedent) |
| H8 | README counts | how | "24" becomes "26" in both places, with the upgrade note (Scope 4; 435-C1) |
| H9 | CHANGELOG | how | a new `Unreleased` section above 0.12.0 carries the note (Scope 4; CONVENTION changelog form) |
| H10 | unknown names in `CA_TOOLS` | how | unchanged: out of scope, the ticket names only the hidden direction |
| E1 | a deliberate trimmer also gets the notice | how | yes: Scope 2 says "whenever the cut hides a tool", and Out of scope says this ticket "makes its cost visible". H4 keeps the reminder, so a trimmer loses nothing. The checker filed it as a want; reclassified here as how, not ratified by a human — disclosed |
| E2 | the instructions size cap | how | the cap test gains a "hidden" state with the widest three names (`tests/test_server_instructions.py`) |
| E3 | other doc surfaces | how | `docs/TOOLS.md` documents the field; PLAN.md "default stays 24" is decision-log history and stays; TOOLS.md's older duplicate `CA_TOOLS` row ("25") is out of scope — disclosed |

## Phase 1 — analysis

`SECTIONS: 3 found (Why this exists · Scope · Acceptance) | 3 decomposed | ROWS: C=1 R=4 G=1 AC=4`
`CLARIFICATION: 13 raised | 13 self-resolved (cited) | 0 for human decision`
`TRACK: backend — 0/15 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

| ID | Source | Verbatim | Interpretation | Status |
|---|---|---|---|---|
| G1 | Why | "nothing says so" | name the cut wherever a reader meets the tool surface | ✅ |
| R1 | Scope 1 | "`get_index_status` adds `tools_not_served`" | H1, H2 | ✅ |
| R2 | Scope 2 | "The SessionStart state line adds `hidden by CA_TOOLS`" | H3–H6 | ✅ |
| R3 | Scope 3 | "`SKILL.md` gains one sentence" | via `gen_skill.py`, both generated copies | ✅ |
| R4 | Scope 4 | "Upgrade note in README and CHANGELOG" | H8, H9 | ✅ |
| AC1 | Acceptance 1 | "0.10 list → `tools_not_served == ["compute", "verify_refs"]` … unset → no field (golden)" | R1 | ✅ |
| AC2 | Acceptance 2 | "state hook … shows the hidden count; unset → line unchanged byte for byte" | R2 | ✅ |
| AC3 | Acceptance 3 | "`tests/test_claude_code_plugin.py` holds the `SKILL.md` sentence" | R3 | ✅ |
| AC4 | Acceptance 4 | "The anchor … names the two tools. Report it." | H7 exclusion | ✅ |
| C1 | Out of scope | "One allow-list stays the only knob (R1.2)" | no deny-list, no new syntax | ✅ |

**Gap.** Nothing names a tool `CA_TOOLS` leaves out; `SKILL.md` routes to tools that may not be served.

`BASELINE: green — 336 passed (tests/test_mcp_server.py tests/test_server_instructions.py tests/test_six_tool_preset_and_ops.py tests/test_session_state_hook.py tests/test_state_line_on_screen.py tests/test_claude_code_plugin.py tests/test_skill_drift.py tests/test_release_discipline.py tests/test_doc_size_budget.py tests/test_get_index_status_health.py tests/test_index_status_summary.py tests/test_refused_refresh_in_status.py tests/test_behind_status_routes.py tests/test_status_during_a_build.py tests/test_config.py)`

Run in the test image built from a clean clone of the base SHA (`git -c core.autocrlf=false clone`, 411-C1); the
worktree image ran 13 red on CRLF and the `.git` file, not on code (Phase 2, handles).

Ran at 0279ea730288982071bb720fd0434d29368ae2b6 (pre-change)
```
$ podman run --rm code-atlas-test-464-base python -m pytest -q -p no:cacheprovider tests/test_mcp_server.py tests/test_server_instructions.py tests/test_six_tool_preset_and_ops.py tests/test_session_state_hook.py tests/test_state_line_on_screen.py tests/test_claude_code_plugin.py tests/test_skill_drift.py tests/test_release_discipline.py tests/test_doc_size_budget.py tests/test_get_index_status_health.py tests/test_index_status_summary.py tests/test_refused_refresh_in_status.py tests/test_behind_status_routes.py tests/test_status_during_a_build.py tests/test_config.py
336 passed in 41.96s
```

`RULE SECTIONS: 9 applicable — 9 by change-type | 0 by recalled handle — §1 (change-type) ✅ R1.2 one allow-list stays the only knob, §2 (change-type) N/A because no adapter is touched, §3 (change-type) N/A because the adapter contract and its vocabulary are unchanged, §4 (change-type) ✅ R4.2 the unset path is byte-identical, §5 (change-type) ✅ R5.6 and 061 omit-when-empty, §6 (change-type) ✅ R6.5 each new guard seen red, §7 (change-type) ✅ R7.5 short comments and R7.6 counts replaced not added, §8 (change-type) N/A because no indexing or query hot path changes, §9 (change-type) N/A because no subprocess, path input or tool argument is added`

## Phase 2 — design

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

- `a-claim-lives-in-every-copy` — traced: `git show 0279ea73:README.md | grep -n 24 | grep -i tool` → two lines,
  473 (`all 24`) and 495 (`stays all 24`); both now read 26, and the line-7 and line-387 counts already said 26.
- `a-baseline-needs-a-frozen-tree` — traced: the first baseline image built from the worktree ran 13 red
  (`test_every_generated_file_is_committable` ×8, `test_skill_drift` ×2, `test_release_discipline` ×3) — CRLF
  checkout and a `.git` file, not code. The baseline below is rebuilt from `git -c core.autocrlf=false clone` of
  the base SHA.

**Approach.** `main.tools_not_served(config.tools)` returns the `TOOL_NAMES` a set `CA_TOOLS` leaves out, in serving
order. `get_index_status` attaches the list and the hint on every level (unbuilt included) and ends the summary
with `hidden_clause` (H6). The state hook appends the same clause to the REMINDER on a settled index (H4) and puts
a line carrying it on screen (H5). `gen_skill.py` adds the sentence and both `SKILL.md` copies are regenerated.
README, CHANGELOG and TOOLS.md carry the upgrade note.
**Rejected:** (1) computing the cut from the registered set: the hook and the instructions pass `()`, so they would
see every tool as hidden; (2) replacing the REMINDER with the cut line: it drops the route for a deliberate trimmer
(E1); (3) a `+new` or deny-list syntax: out of scope, R1.2; (4) a static note in `SKILL.md` naming 0.11's tools: the
next release adds a third.

| Change | File | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| hidden set | `code_atlas/main.py` | `get_index_status` | R1 | 1/5 |
| field, hint, clause | `code_atlas/tools/get_index_status.py` | instructions header, state line | R1, R2, AC1 | 2/5 |
| state line | `code_atlas/hooks/state.py` | SessionStart, `screen_lines` | R2, AC2 | 3/5 |
| skill sentence | `scripts/gen_skill.py`, `contrib/skill/SKILL.md`, `contrib/claude-code/plugin/skills/code-atlas/SKILL.md` | `test_skill_drift.py` | R3, AC3 | 4/5 |
| upgrade note | `README.md`, `CHANGELOG.md`, `docs/TOOLS.md` | `test_doc_size_budget.py` | R4 | 5/5 |
| proving test | `tests/test_tools_not_served.py` | — | AC1, AC2 | — |
| skill guard | `tests/test_claude_code_plugin.py` | — | AC3 | — |
| instructions cap | `tests/test_server_instructions.py` | — | R2 (E2) | — |
| bookkeeping | `docs/tasks/464_tools-hidden-by-allowlist.md`, `docs/BACKLOG.md`, `docs/TOKEN_LEDGER.md` | `test_backlog_bookkeeping.py` | R7.2 | — |

**Rule compliance.** R1.2: no new knob. R1.4: no SQLite. R4.2: unset `CA_TOOLS` gives byte-identical status and an
unchanged state line, asserted. R5.6 / 061: field omitted when empty. R6.5: each guard's red run goes in Phase 3.
R7.5: comments ≤ 3 lines. R7.6: README counts replaced, not added beside.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | logic + MCP boundary | integration: `test_the_0_10_list_names_the_two_tools_it_hides`, `test_unset_or_a_full_list_adds_nothing`, `test_the_served_status_tool_carries_the_field` | synthetic repo with the fake adapter | ✅ |
| AC2 | process boundary (hook stdin/stdout) | integration: `test_the_state_hook_shows_the_cut_on_screen`, `test_a_behind_index_carries_the_cut_on_its_summary_line` | synthetic indexed project | ✅ |
| AC3 | generated artifact | unit: `test_the_skill_says_a_missing_tool_is_hidden_by_ca_tools` plus `test_skill_drift.py` | the committed SKILL copies | ✅ |
| AC4 | real deployment | manual-recorded: the anchor's status read in 442 | the anchor | ❌ excluded, expiry below |

**Exclusion (AC4).** The anchor runs a released build; this field reaches it only once a release ships 464.
expiry: the first release whose CHANGELOG lists 464, read by 442's pre-restart status check — 442 reports the
`tools_not_served` value it sees. Precedent: 454's AC4. Approval: the handover hands how-decisions to the run; not
ratified by a human — disclosed.

`EXCLUSIONS: 1 recorded | 1 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_tools_not_served.py` — run in the head image (the hook tests need POSIX):
`podman run --rm code-atlas-test-464-head python -m pytest -q -p no:cacheprovider tests/test_tools_not_served.py`.
**Regression guards:** `tests/test_mcp_server.py`, `tests/test_server_instructions.py`,
`tests/test_six_tool_preset_and_ops.py`, `tests/test_session_state_hook.py`, `tests/test_state_line_on_screen.py`,
`tests/test_claude_code_plugin.py`, `tests/test_skill_drift.py`, `tests/test_doc_size_budget.py`,
`tests/test_backlog_bookkeeping.py`. Rollback: revert the branch. `SCOPE: M` holds.

## Phase 3 — execute

`implementer` not dispatched; main loop implemented. Commits: `7d539502` (code, generated skills, tests, docs) and
`ede91d78` (proving-test fix, below).

**Sweep.** Axis 1: `git diff --name-only 0279ea73 HEAD` names 12 files, every one in the change table; no file
outside it. `ruff check .` clean, `mypy code_atlas` clean (114 files). `ruff format` is not a gate and the repo is not
format-clean, so it was not applied. Axis 2: every approach bullet implemented as approved, with these deviations,
surfaced to review:

1. Process: the code was drafted before this doc's Phases 0–2 were written; the design records the decisions the
   code already took, and the challenger saw only the ticket and the diff.
2. The unset-vs-full golden first compared every field and went red in the head image on `config_build` and
   `index_config_build`: setting `CA_TOOLS` changes the config hash, which predates this ticket. `ede91d78` leaves
   those two fingerprints out with `server_build`; every other field still must match. The unset-only arm (no
   field, no hint, no clause) is unchanged.

Fails-without: the proving test against the base code (the base image, the test file piped in).

Ran at 0279ea730288982071bb720fd0434d29368ae2b6 (pre-change)
```
$ podman run --rm -i code-atlas-test-464-base sh -c "cat > tests/test_tools_not_served.py && python -m pytest -q -p no:cacheprovider tests/test_tools_not_served.py" < tests/test_tools_not_served.py
FAILED tests/test_tools_not_served.py::test_the_served_status_tool_carries_the_field
FAILED tests/test_tools_not_served.py::test_the_state_hook_shows_the_cut_on_screen
FAILED tests/test_tools_not_served.py::test_a_behind_index_carries_the_cut_on_its_summary_line
11 failed in 5.26s
```

Red runs of each guard (R6.5), in the head image, each mutation discarded with the container: clause dropped from
the summary → 7 failed; settled reminder without the clause → 1 failed (`test_the_state_hook_shows_the_cut_on_screen`);
the line not put on screen → 1 failed (the same hook test, no `systemMessage`); an empty list attached for a full list → 3
failed; the count threshold raised to 30 → 2 failed (`test_past_three_names_the_line_counts`, the behind-index line).

## Phase 4 — review

- reviewer verdict: **REVIEWER: OFF** — waived by `--no-reviewer` (the run's args); no rule-book review ran.
- **CHALLENGER: ON** — ticket-blind; given the raw ticket and the diff `0279ea73..7d539502` with this file excluded.

| # | Requirement it rebuilt | Verdict |
|---|---|---|
| 1 | status adds `tools_not_served`, the `TOOL_NAMES` `CA_TOOLS` leaves out | met — `main.tools_not_served`, `_attach_tools_not_served` |
| 2 | one hint beside it | met — `tools_not_served_hint` |
| 3 | omitted when nothing is cut | met — early return on unset, nothing written for an empty set |
| 4 | shown at `minimal` | met — attached in `_status` and `_unbuilt`, every level |
| 5 | the state line says `hidden by CA_TOOLS`, a count past 3 | met — `hidden_clause`, settled and summary paths |
| 6 | the line is what a person sees | met — `systemMessage` asserted |
| 7 | the `SKILL.md` sentence | met — `gen_skill.py` and both copies |
| 8 | README and CHANGELOG upgrade note | met |
| 9 | AC1: 0.10 list names the two tools; unset adds no field | met |
| 10 | AC2: hook shows the cut; unset byte-identical | met (by reading) |
| 11 | AC3: the plugin test holds the sentence | met |
| 12 | AC4: the anchor read in 442 | not met — needs a shipped release; covered by the Phase 2 exclusion, which the challenger could not see |
| 13 | no deny-list or `+new` syntax | met |

CHALLENGER VERDICT: 13 requirement(s) rebuilt | 12 met | 1 not met | 0 can't tell | 1 not-met covered by a recorded exclusion

- Findings: no bug, no byte-identity break on the unset path. Observations, answered: (a) the instructions header
  also carries the clause — by design (H3), and the cap test's new "hidden" state holds the budget; (b) README 24 →
  26 — H8, the copy the ticket's note sits in; (c) `scrubbed` caps the summary at 1,024 characters after the clause —
  the clause is at most three names or a count, and a summary near the cap is not a path any test reaches, so left;
  (d) the call-time import of `code_atlas.main` avoids a cycle and is commented — left.
- Scope reconciliation: `git diff --name-only 0279ea73 HEAD` lists only files in the approved table. Behaviour axis:
  Phase 3 deviation 2 narrows a test's golden comparison, not the code; accepted.
- The delta after the challenger's tree (`7d539502..ede91d78`) is that one test change; no second round.
- Measured proof: no `PROTOCOL: v0.2` line, so `proof.py` was not run; fails-without is the Phase 3 block.
- Gate: the container gate at `ede91d78` ran 25 of 26 checks green; pytest went red on four timing assertions
  (6,573 passed, 4 failed, 9 skipped) while other worktrees' containers loaded the host. The same four files pass alone
  on this tree and on the base (43 and 43, below). The gate is re-run on the final tree in Phase 5.
- `Ph3/4 proven by`: G1, R1–R4, AC1–AC3, C1 — `tests/test_tools_not_served.py`, `tests/test_claude_code_plugin.py`,
  `tests/test_skill_drift.py`, challenger rows 1–13 — 9/10; AC4 by the exclusion.
- **Clean?** yes — `clean (challenger only — REVIEWER: OFF)`.

Ran at ede91d78d87c3f75023c19e9f682dc375ba92e6a
```
$ podman run --rm code-atlas-test-464-gate python -m pytest -q -p no:cacheprovider tests/test_tools_not_served.py tests/test_mcp_server.py tests/test_server_instructions.py tests/test_six_tool_preset_and_ops.py tests/test_session_state_hook.py tests/test_state_line_on_screen.py tests/test_claude_code_plugin.py tests/test_skill_drift.py tests/test_doc_size_budget.py tests/test_config_provenance.py tests/test_edge_health_per_language.py tests/test_search_exactness_band.py tests/test_status_during_a_build.py
246 passed in 27.26s
$ podman run --rm code-atlas-test-464-gate python -m pytest -q tests/test_config_provenance.py tests/test_edge_health_per_language.py tests/test_search_exactness_band.py tests/test_status_during_a_build.py
43 passed in 6.16s
```

- Reviewed at ede91d78d87c3f75023c19e9f682dc375ba92e6a · reviewed files: code_atlas/{main.py,tools/get_index_status.py,hooks/state.py}, scripts/gen_skill.py, both SKILL.md copies, tests/test_{tools_not_served,server_instructions,claude_code_plugin}.py, README.md, CHANGELOG.md, docs/TOOLS.md · working doc: docs/tasks/464_tools-hidden-by-allowlist.md (exempt)

## Phase 5 — finalise

### DISCLOSURE

1a. REVIEWER: OFF — waived by `--no-reviewer`. No rule-book-grounded review of the diff ran; a clean result carries no reviewer finding because none was sought.
1b. CHALLENGER: ON — ran: round 1, 13 rebuilt, 12 met, AC4 not met and covered by the recorded exclusion; no finding.
2. UNCHECKED AGENT CLAIMS: 2 — `PR-EXISTS` (value `no PR at t0`) and `PROVING-TEST` (the command); RECONCILE at close runs both checks.
3. BUDGET: call-count ceiling unknown — no ledger history for this tier. No degradation taken.
3b. POST-MERGE: `TREE-COMPARISON` is not verified by this run. After merging: `git fetch origin`, then
    `reconcile.py run .mango/run-contract-464.txt --phase post-merge --repo .`.
4. This list is the one artifact nothing can check; every line below is the agent's own.
5. AC4 is an exclusion (expiry: the first release listing 464, read in 442), approved under the handover, not by a human.
6. E1 was filed by the exposure-checker as a want-decision and reclassified here as how from the ticket text (Scope 2,
   Out of scope); not ratified — confirm on the PR.
7. The code was drafted before the doc's Phases 0–2 (Phase 3 deviation 1); execute ran in the main loop, no implementer.
8. Gate: the container gate (Podman, a clean LF clone) at `ede91d78` ran 25/26 green; pytest red on four timing
   assertions under host load, green alone on both trees. Re-run on the final tree; the result goes on the PR.
9. Tests ran only in the container: the hook and adapter tests do not run on this Windows host.
10. Out of scope, left: TOOLS.md's older duplicate `CA_TOOLS` row ("25"); PLAN.md "default stays 24" (decision log).
11. Outward actions: push + PR + PR comments only; no tracker transition, no merge. `docs/LESSONS.md` deferred.

### Durable lesson

Yes, as a candidate for the deferred bookkeeping PR (not written to `docs/LESSONS.md`): a golden "unset equals the
full list" comparison of a status payload must leave out the config fingerprint, because any set env knob changes
the config hash even when it changes nothing else.

```deferred docs/LESSONS.md
### 464-C1 — a set env knob changes the config fingerprint even when it changes nothing else

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.tools.get_index_status.create`
- status: proposed · seen: 464
- evidence: `CA_TOOLS` unset vs every tool listed gave equal status except `config_build` / `index_config_build`
  (head image, `ede91d78` parent); the golden now pops both with `server_build`.
- destination: stays in lessons_path (type 1).
```

CLAIMS: 1 claim(s) from 1 lesson entr(ies) | T1=1 T2=0 T3=0 T4=0 T5=0 T6=0 | 0 unclassified
RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)
FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)
RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path
PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0

### Cost ledger

| Dispatch | Agent | Tokens |
|---|---|---|
| refine exposure-checker | mango:challenger | 59,641 |
| execute | — (main loop; no implementer dispatched) | unmeasured (main loop) |
| review, ticket-blind (round 1) | mango:challenger | 64,877 |
| main loop | — | unmeasured (the harness counts subagent dispatch only) |

LEDGER TOTAL: 124,518 · top cost driver: review/challenger

### Outward actions

1. push `feat/464-tools-hidden-by-allowlist` — authorised by the handover.
2. open the PR against `main` — authorised by the handover: [#222](https://github.com/cuongdinhngo/code-atlas/pull/222).
3. push the bookkeeping commit on the same branch (PR link in the ledger) — rides action 1's authorisation.
4. PR comments (gate result, RECONCILE) — authorised by the handover.
5. tracker comment / transition — not authorised; none taken.

Revert: close the PR, or revert its squash commit; the branch holds nothing else.
