---
id: 478
slug: wiki-release
title: "Wiki kit README section and release"
phase: 2
milestone: "Domain wiki kit"
status: done
depends_on: [477]
---

> Stub from epic [465](465_domain-wiki-kit.md), step **K11** (breakdown ratified 2026-11-29). Its
> decisions D1–D7 and out-of-scope list bind this ticket; analysis fills the rest.

## Goal

Step K11 of the domain wiki kit, as the epic's step table states it.

## Scope / Deliverables

README section, CHANGELOG entry, plugin version; the release cut (publishing still takes its own approval).

## Acceptance criteria

The release check is green.

## Constraint

No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1); no tracker write; no data from
the anchor project (R2.4).

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2026-12-06
- **Current phase:** review
- **Next action:** the maintainer's call on the red gate, then review re-close
- **Blocked on:** PARK: gate-red | 2 open item(s) | at 2026-12-06T06:38Z
- Gate 0: cleared (j = 0 — W1–W3 answered by the maintainer) · Gate 1: cleared — `check_lines.py --phase analysis` exit 0 (6 pass, 0 FAIL, 0 MISSING) · Gate 2: cleared — `check_lines.py --phase design` exit 0 (8 pass, 0 FAIL, 0 MISSING, 0 BROKEN); contract bound at gate2 (`TEST_CMD`, 17 `CHANGED_PATHS`)
- **KEY:** 478 · **work_doc_mode:** embed · Run mode: `/mango:autorun 478 --no-reviewer` — `REVIEWER: OFF` · `CHALLENGER: ON` ·
  `cost_tier: standard`. Handover: the AGENTS.md standing approval (push `chore/478-wiki-release`, open its PR); nothing else.
- Branch `chore/478-wiki-release` (head `da0c0372`) from `main@2b2241c2`. Contract `.mango/run-contract-478.txt` (parses at t0);
  RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
  Merge strategy read from topology: squash-or-rebase (this narrows the judgement, it does not remove it).
- Spend so far: refine exposure-checker (`challenger`) 60,486 subagent tokens as the host reports them; main loop unmeasured.
  Budget: call-ceiling unknown (per-call estimate 88,796 from ledger rows 474–477; no token budget supplied).

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)`
`RECALL: 3 claim(s) surfaced | 0 by symbol | 2 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 15 unresolved surfaced | 3 want-decision asked | 12 how-decision resolved+cited | 0 ASSUMED | skip: no`

Referenced as existing, all resolve: epic `465_domain-wiki-kit.md` (K11, D1–D7), `README.md`, `CHANGELOG.md`, the plugin
version (`contrib/claude-code/plugin/.claude-plugin/plugin.json`), R4.1 and R2.4 (`docs/ENGINEERING_RULES.md`), `code_atlas/`,
`wiki_kit/`. Ambiguous: "the release check" — a prose noun with three candidates (W2).

By handle: `a-named-value-in-the-ticket-is-the-bar` (457-C2) — "README section", "CHANGELOG", "plugin version" and "release
check green" are shipped literally; `a-claim-lives-in-every-copy` (435-C1) — the version lives in 10 tracked files
(`git grep 0.12.0`), every copy moves. By area: 348-C1 — an installed plugin moves only when its `version` does.

The exposure-checker (1 ticket-blind dispatch) raised twelve items; each is folded below (marked ⟵X).

| # | Decision | Class | Resolution (citation) |
|---|---|---|---|
| H1 | what "the release cut" holds | how | the bump PR only: version, pins, hook tables, CHANGELOG heading, the strict xfail on `test_the_top_release_is_tagged`; signing and pushing `v<X.Y.Z>` is the maintainer's after the merge (releasing.md "Each release" steps 1–4; precedent #198 then #199; AGENTS.md "publishing an image/release" needs its own confirm; ticket "publishing still takes its own approval") ⟵X2 |
| H2 | which files carry the version | how | every tracked copy: `pyproject.toml`, `uv.lock`, both manifests, the hook tables (`scripts/gen_skill.py`), `contrib/claude-code/README.md`, `README.md`, `AGENTS.md` (releasing.md step 1; precedent 3dab85ed's 12 files; 435-C1) ⟵X6 |
| H3 | contract and schema in the heading | how | unchanged: `CONTRACT_VERSION = 21` (`code_atlas/contract.py:52`), `SCHEMA_VERSION = "9"` (`code_atlas/store.py:38`); no adapter handshake moved since v0.12.0 (only `@types/node` dev bumps), so neither upgrade-cost flag applies ⟵X4 |
| H4 | what the entry lists | how | *Unreleased* becomes the release (releasing.md step 2), so 464's `CA_TOOLS` item rides; one consolidated kit item names 466–477 — CHANGELOG holds no kit line today (`git grep -c wiki CHANGELOG.md` = 0) ⟵X4 |
| H5 | heading date | how | the bump PR's day (precedent: 0.12.0 dated 2026-11-28, the day of #198) ⟵X11 |
| H6 | README section content | how | what the kit is, `code-atlas-wiki`, the five skills (D5), the three answer modes (D4), GitHub/Jira (D6), and a pointer to `docs/wiki-standard/README.md` for the rest — the standard is the source, the README does not retell it (R7.6; `tests/test_doc_size_budget.py`) ⟵X5 |
| H7 | README section placement | how | beside the onboarding map, the other Pillar-1 consumer (465 D1 "a consumer of Pillar 1, like the onboarding map") ⟵X5 |
| H8 | "installable" | how | already packaged: `wiki_kit*` in `packages.find`, schema as package data, `code-atlas-wiki` console script (`pyproject.toml:34-41`); the skills ship in the plugin directory Claude Code discovers (477 H6); a wheel smoke is the runbook's post-release "Verify a release" ⟵X7 |
| H9 | release before pilot | how | yes: the ratified breakdown orders K11 → K12 → K13 and 479 depends on 478 (465:102-103, ratified 2026-11-29) ⟵X8 |
| H10 | epic 465 status after 478 | how | stays open until K13 (465 "Done when: K1–K13 are done") ⟵X10 |
| H11 | anchor data in the docs | how | none: synthetic names only, swept by `tests/test_no_client_identifiers.py` (R2.4; 465 D7) ⟵X12 |
| H12 | `release_check/` package | how | not the AC's check: it is the plugin's "is a newer release out" hook (`release_check/__init__.py:1`), a name collision ⟵X3 |
| W1 | **the release number** | want — resolved by human (2026-12-06): **(a) 0.13.0** | 465:102 names "N: release number" as negotiable; no semver rule in the repo ⟵X1 |
| W2 | **what "the release check is green" means** | want — resolved by human (2026-12-06): **(a)** | acceptance bar: `GATE GREEN`, `test_release_discipline.py` passing, `test_the_top_release_is_tagged` strict-xfail until tagged; the post-tag `Release` run is the maintainer's ⟵X3 |
| W3 | **how the README and CHANGELOG present an unpiloted kit** | want — resolved by human (2026-12-06): **(a)** | one plain line "proven on synthetic fixtures; a real-repo pilot (K12) follows"; D7 proves it on synthetic fixtures only; K12/K13 come after the release ⟵X9 |

### Questions put to the maintainer (verbatim; answered 2026-12-06)

1. **W1 — which version ships the wiki kit?** Options: **(a) 0.13.0 — Recommended, 9/10**: a new package, console script
   and five skills is a feature release, and 0.10 → 0.11 → 0.12 were each a minor bump; **(b) 0.12.1 — 2/10**: a patch
   number for a new feature misleads anyone reading versions; **(c) 1.0.0 — 2/10**: claims a stability promise the
   unpiloted kit has not earned.
2. **W2 — what counts as "the release check is green"?** Options: **(a) Recommended, 8/10**: `scripts/gate.sh` prints
   `GATE GREEN` with `tests/test_release_discipline.py` passing, `test_the_top_release_is_tagged` held by a strict xfail until
   you tag (the 0.12.0 precedent); the post-tag `Release` workflow run is yours, after the merge; **(b) 5/10**: (a) and this
   ticket stays open until the `Release` workflow run is green, closed by a follow-up PR like #199; **(c) 3/10**: only
   `test_release_discipline.py` passes, no full gate.
3. **W3 — how should README and CHANGELOG present the kit?** Options: **(a) Recommended, 8/10**: as a normal feature with one
   plain line "proven on synthetic fixtures; a real-repo pilot (K12) follows", true and short; **(b) 5/10**: labelled
   *experimental* until K13 passes, which needs a later edit to remove; **(c) 4/10**: no caveat at all.

### Decision log

| When | Decision | By |
|---|---|---|
| 2026-12-06 | W1 → (a) 0.13.0 | by human |
| 2026-12-06 | W2 → (a) gate green + strict xfail until tagged | by human |
| 2026-12-06 | W3 → (a) one plain line on the pilot | by human |


## Phase 1 — analysis

`PREMISE: 7 reference(s) checked | 0 missing | 1 ambiguous (surfaced, not blocking)` (carried from refine)
`RECALL: 3 claim(s) surfaced | 0 by symbol | 2 by handle | 1 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)` (carried from refine)
`SECTIONS: 4 found (Goal · Scope / Deliverables · Acceptance criteria · Constraint) | 4 decomposed | ROWS: C=3 R=4 G=1 AC=4`
`CLARIFICATION: 15 raised | 12 self-resolved (cited) | 3 for human decision`
`TRACK: backend — 0/16 touched files under UI paths`
`SCOPE: M`
`TIER: full`
`STRUCTURE: native`

The three for human decision are W1–W3, answered by the maintainer on 2026-12-06 (Decision log) — Gate 0 cleared.

| ID | Source | Verbatim | Interpretation | Ph1 evidence | Status |
|---|---|---|---|---|---|
| G1 | Goal | "Step K11 of the domain wiki kit, as the epic's step table states it" | K11: README section, CHANGELOG, plugin version; release check green | 465:58, 465:102 | ✅ |
| R1 | Scope | "README section" | a `## Domain wiki` section after *What you can ask it*: what the kit is, `code-atlas-wiki`, the five skills, three modes, GitHub/Jira, the W3 pilot line, a pointer to `docs/wiki-standard/README.md` (H6, H7, W3) | README.md:370-430; 465 D4–D6 | ✅ |
| R2 | Scope | "CHANGELOG entry" | *Unreleased* → `## 0.13.0 — <PR day> · contract 21 · schema 9`, lead paragraph, one consolidated kit item (466–477) carrying the W3 line, 464's item kept; no upgrade-cost flag (H3, H4, H5) | CHANGELOG.md:16-22; contract.py:52; store.py:38 | ✅ |
| R3 | Scope | "plugin version" | 0.12.0 → 0.13.0 in every tracked copy, inventory below (H2, W1) | `git grep -n 0.12.0` | ✅ |
| R4 | Scope | "the release cut (publishing still takes its own approval)" | the bump PR only; signing and pushing `v0.13.0` is the maintainer's after the merge, listed in DISCLOSURE (H1) | releasing.md steps 1–4; #198/#199 | ✅ |
| AC1 | AC (W2 clause 1) | "`scripts/gate.sh` prints `GATE GREEN`" | the full gate on the branch prints `GATE GREEN` | AGENTS.md *Before a PR* | ✅ |
| AC2 | AC (W2 clause 2) | "`tests/test_release_discipline.py` passing" | every test in the file passes or is the one xfail below | test_release_discipline.py:83-130 | ✅ |
| AC3 | AC (W2 clause 3) | "`test_the_top_release_is_tagged` held by a strict xfail until you tag" | `@pytest.mark.xfail(_version() == "0.13.0", strict=True, …)`; strict, so it goes red the moment the tag exists and must be dropped (the #199 follow-up) | 3dab85ed's marker; test_release_discipline.py:74 | ✅ |
| AC4 | AC (W3) | "proven on synthetic fixtures; a real-repo pilot (K12) follows" | README's section and the CHANGELOG kit item each name `code-atlas-wiki`, the five shipped skills and the pilot line — a test derives the skill set from `contrib/claude-code/plugin/skills/wiki*/` | 457-C2 (named value is the bar) | ✅ |
| C1 | Constraint | "No LLM, prompt or model id in `code_atlas/` or `wiki_kit/` (R4.1)" | the change touches neither package's code; the R4.1 grep gate stays green | gate.sh:337 | ✅ |
| C2 | Constraint | "no tracker write" | docs and version strings only; nothing runs a tracker | — | ✅ |
| C3 | Constraint | "no data from the anchor project (R2.4)" | synthetic names only in README/CHANGELOG; `tests/test_no_client_identifiers.py` sweeps them | 465 D7 | ✅ |

**Universal inventory — R3, every copy of the version (N = 10), one row each:**
1 `pyproject.toml` · 2 `uv.lock` · 3 `.claude-plugin/marketplace.json` · 4 `contrib/claude-code/plugin/.claude-plugin/plugin.json`
(version + `--expect-version` arg) · 5 `contrib/claude-code/plugin/hooks/hooks.json` · 6 `contrib/claude-code/settings.snippet.json`
· 7 `code_atlas_hooks/table.py` (5–7 regenerated by `scripts/gen_skill.py`) · 8 `contrib/claude-code/README.md` · 9 `README.md`
(install pins + roadmap range) · 10 `AGENTS.md` ("through 0.12.0"). Review confirms each; after the change
`git grep -n "0\.12\.0"` outside CHANGELOG, ledger, lessons and task files must print nothing.

AC values are all falsifiable (a gate verdict line, test outcomes, an xfail marker, strings a test derives); no
manual-check exclusion. The post-tag `Release` workflow run is outside this ticket by W2 (a).

**Gap.** Version 0.12.0 in 10 files; *Unreleased* holds 464 only; no README or CHANGELOG line names the wiki kit
(`git grep -c wiki README.md CHANGELOG.md` = 0); the kit itself is installable already (H8).

**Blast radius.** Version readers: `tests/test_release_discipline.py` (drift, hook tables), `tests/test_claude_code_plugin.py`
and `tests/test_distribution_pinning.py` (manifest/pin agreement), `release_check` (`--expect-version` in hooks.json), the
`code-atlas --expect-version` server arg (plugin.json), `code-atlas-state` hooks. Docs: `tests/test_doc_size_budget.py`
(README, AGENTS.md), `tests/test_no_client_identifiers.py`. One repo (`app`). No core code, no adapter, no schema.

`RULE SECTIONS: 5 applicable — 5 by change-type | 0 by recalled handle — §2 (change-type) ✅ R2.4 the README section and CHANGELOG item use synthetic names only and the identifier sweep covers both files, §3 (change-type) ✅ R3.5 only the package version moves while CONTRACT_VERSION 21 and SCHEMA_VERSION 9 stay and the heading names them, §6 (change-type) ✅ R6.5 the new README/CHANGELOG test is seen red before the docs land and R6.7 it derives the skill set from the plugin directory, §7 (change-type) ✅ R7.2 backlog row and ledger row and R7.6 the AGENTS.md release line is replaced not appended, §9 (change-type) N/A because no advisory was fixed since v0.12.0 so R9.5 asks for no Security section`

`BASELINE: red — 3 failed, all outside the change: the timing-cost tests `test_config_provenance::test_the_added_cost_is_one_small_read`, `test_search_exactness_band::test_banding_adds_no_query_and_no_measurable_cost`, `test_status_during_a_build::test_the_probe_costs_one_lock_test_per_call` (the same timing class 477 recorded)`

Ran at 2b2241c2b15ed7319c0823825f166545b5f69f70 (pre-change) — image built from a fresh clone checked out at that commit.
```
$ docker build -f docker/Dockerfile -t code-atlas-test-478-base . && docker run --rm code-atlas-test-478-base pytest -q -n auto --dist loadfile -p no:cacheprovider
FAILED tests/test_config_provenance.py::test_the_added_cost_is_one_small_read
FAILED tests/test_search_exactness_band.py::test_banding_adds_no_query_and_no_measurable_cost
FAILED tests/test_status_during_a_build.py::test_the_probe_costs_one_lock_test_per_call
3 failed, 6674 passed, 9 skipped in 400.60s (0:06:40)
```
Definition of done becomes **delta-green**: each listed failure is a baseline exclusion; the build proves the change adds none.

## Phase 2 — design

`HANDLES: 2 recalled | 2 traced (command + result) | 0 does not apply (reason) | 0 unanswered`

Ran at 2b2241c2b15ed7319c0823825f166545b5f69f70 (pre-change)

- `a-claim-lives-in-every-copy` — traced: `git grep -n "0\.12\.0" -- . ':!CHANGELOG.md' ':!docs/TOKEN_LEDGER.md' ':!docs/tasks' ':!docs/LESSONS.md'` →
  20 lines in 10 files: `.claude-plugin/marketplace.json:14`, `AGENTS.md:140`, `README.md:185,186,193,194,565`,
  `code_atlas_hooks/table.py:520,531`, `contrib/claude-code/README.md:30,31,32`, `contrib/claude-code/plugin/.claude-plugin/plugin.json:3,16`,
  `contrib/claude-code/plugin/hooks/hooks.json:515,524,545`, `contrib/claude-code/settings.snippet.json:515,526`,
  `pyproject.toml:7`, `uv.lock:473`. Every file is a row below; the same command must print nothing after the change.
- `a-named-value-in-the-ticket-is-the-bar` — traced: `grep -n "| K11 |" docs/tasks/465_domain-wiki-kit.md` →
  `58:| K11 | **Docs + release:** README section, CHANGELOG, plugin version | Release check green |`. The three
  deliverables ship under those names (a README `##` section, a CHANGELOG release entry, the plugin manifest version),
  and "release check green" is W2 (a) literally: `GATE GREEN` plus `test_release_discipline.py`.

**Approach.** Follow releasing.md steps 1–3 exactly as #198 did. Bump `pyproject.toml` to 0.13.0, run `uv lock`
(only the project's own version line moves), run `python scripts/gen_skill.py`: it derives the manifest, the
marketplace entry and the three hook tables from the package version (`gen_skill.py:241-317`), so those five files
are regenerated, never hand-edited. Hand-edit the four prose copies: the two READMEs' install pins and the roadmap
range, and AGENTS.md's "through 0.12.0". Turn *Unreleased* into `## 0.13.0 — 2026-12-06 · contract 21 · schema 9`
with a lead paragraph, the consolidated kit item (466–477) carrying the W3 line, and 464's item unchanged. Add a
`## Domain wiki` README section after *What you can ask it*, short and pointing to `docs/wiki-standard/README.md`
for everything else (R7.6). Add the strict xfail to `test_the_top_release_is_tagged`. A new test derives the shipped
wiki skills from `contrib/claude-code/plugin/skills/wiki*/` (floor: the five D5 names) and checks README's section
and the top CHANGELOG entry each name `code-atlas-wiki`, every skill and the pilot line.
**Rejected:** (1) signing and pushing `v0.13.0` in this ticket: publishing needs its own approval (AGENTS.md; ticket
Scope) and the tag must sit on the merge commit `main` holds (releasing.md step 4); (2) a separate wiki plugin with its
own version: D1 puts the skills in the existing plugin, one install; (3) retelling the wiki standard in the README:
R7.6, and `docs/wiki-standard/README.md` is the source; (4) no new test, relying on review to see the README section:
457-C2 makes the named deliverable the bar, and only a test keeps it from going stale.

Assumptions: `gen_skill.py` derives every generated copy from `pyproject.toml`'s version — **verified**
(`gen_skill.py:241,263,293,303,317`); `uv lock` after a version bump changes only the `code-atlas` entry's `version`
line — **verified** by precedent 3dab85ed (`uv.lock | 2 +-`); a strict xfail goes red once the tag exists —
**verified** (pytest `strict=True` turns an XPASS into a failure; #199 removed 0.12.0's marker after tagging). No
`novel-untested` assumption.

**Smallest change-list**

| File/area | Change | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|
| `pyproject.toml` | `version = "0.13.0"` | every generated copy; `_version()` in tests | R3, AC2 | 1/10 |
| `uv.lock` | `uv lock` — the project's version line | `uv sync --frozen` in CI and Docker | R3 | 2/10 |
| `.claude-plugin/marketplace.json` | regenerated by `gen_skill.py` | `test_claude_code_plugin.py`, `test_distribution_pinning.py` | R3 | 3/10 |
| `contrib/claude-code/plugin/.claude-plugin/plugin.json` | regenerated (version + `--expect-version`) | installed plugins update on version (348-C1); `test_server_build.py` | R3 | 4/10 |
| `contrib/claude-code/plugin/hooks/hooks.json` | regenerated (`--expect-version 0.13.0`) | `test_release_discipline` hook-table check; `test_release_check.py` | R3, AC2 | 5/10 |
| `contrib/claude-code/settings.snippet.json` | regenerated | `test_release_discipline` hook-table check; `test_contrib_snippets.py` | R3, AC2 | 6/10 |
| `code_atlas_hooks/table.py` | regenerated | `test_install_skew.py`, `code-atlas-setup` hook writer | R3 | 7/10 |
| `contrib/claude-code/README.md` | install pins `@v0.13.0` / `#v0.13.0` | `test_distribution_pinning.py` | R3 | 8/10 |
| `README.md` | install pins, roadmap `0.2.0–0.13.0`, new `## Domain wiki` section | `test_distribution_pinning.py`, `test_doc_size_budget.py`, `test_no_client_identifiers.py`, the new test | R1, R3, AC4, C3 | 9/10 |
| `AGENTS.md` | "through 0.13.0" (replaced, not appended — R7.6) | `test_doc_size_budget.py`, `test_agent_chain_budget.py` | R3 | 10/10 |
| `CHANGELOG.md` | *Unreleased* → `## 0.13.0 — 2026-12-06 · contract 21 · schema 9`, lead, kit item, W3 line | `test_release_discipline.py` (drift, notes), `release.yml` notes at tag time, the new test | R2, AC2, AC4, C3 | — |
| `tests/test_release_discipline.py` | strict xfail on `test_the_top_release_is_tagged` while `_version() == "0.13.0"` | the tag follow-up drops it | AC3 | — |
| `tests/test_wiki_release.py` | proving test (README section, CHANGELOG entry) | — | AC4, R1, R2 | — |
| `docs/tasks/478_wiki-release.md` | working doc, status | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/BACKLOG.md` | 478 row removed (done) | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/TOKEN_LEDGER.md` | 478 spend row | `test_backlog_bookkeeping.py` | R7.2 | — |
| `docs/LESSONS.md` | a durable lesson, if finalise records one | — | R7.2 | — |

**Rule compliance.** R2.4: synthetic names only, swept. R3.5: only the package version moves; contract 21 and
schema 9 stay and the heading names them. R6.5: the new test is seen red before the docs land (Phase 3). R6.7: the
skill set is derived from the plugin directory, with a floor of the five D5 names. R7.2: backlog, ledger. R7.5: any
comment ≤ 3 lines. R7.6: the README section points to the standard; AGENTS.md's line is replaced. R9.5: no advisory, no
Security section. R4.1: no file under `code_atlas/` or `wiki_kit/` changes except the generated hook table.

| AC | risk layer | proof artifact | fixture provenance | layer-match? |
|---|---|---|---|---|
| AC1 | integration (whole repo) | integration: `scripts/gate.sh` in the Docker image, `GATE GREEN` | n/a | ✅ |
| AC2 | integration (repo files) | integration: `tests/test_release_discipline.py` | n/a | ✅ |
| AC3 | logic | unit: the xfail marker, outcome `xfailed` in the same run | n/a | ✅ |
| AC4 | integration (repo files) | integration: `tests/test_wiki_release.py` | n/a | ✅ |
| R3 | integration (repo files) | integration: `test_distribution_pinning.py`, `test_claude_code_plugin.py` + the `git grep` above printing nothing | n/a | ✅ |

No AC is input-shape-dependent: each expected output (a verdict line, a test outcome, a named string) is written before running.

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test:** `tests/test_wiki_release.py` — `python -m pytest -q tests/test_wiki_release.py` (any host).
**Regression guards:** `tests/test_release_discipline.py`, `tests/test_distribution_pinning.py`, `tests/test_claude_code_plugin.py`,
`tests/test_release_check.py`, `tests/test_install_skew.py`, `tests/test_server_build.py`, `tests/test_contrib_snippets.py`,
`tests/test_doc_size_budget.py`, `tests/test_agent_chain_budget.py`, `tests/test_no_client_identifiers.py`, `tests/test_backlog_bookkeeping.py`.
Rollback: revert the merge commit before a tag exists; after a tag, cut 0.13.1 (a tag is never moved, releasing.md). One repo, no porting.
`SCOPE: M` holds (17 paths, 5 of them generated; no code path changes).

## Phase 3 — execute

Branch `chore/478-wiki-release` cut from `main@2b2241c2`. Implemented by the `implementer` agent (4 commits: `00ac1a6b`
proving test, `60fb5855` the 0.13.0 bump, `ab8e6a56` the README section, `b325792c` pilot line kept on one line); the
main loop verified the commits, then corrected the skill one-liners and subcommand names against each `SKILL.md`
description and `wiki_kit/cli.py:48-61` (`da0c0372`: `/wiki` answers questions, extract/compile work on fragments,
lint does not check staleness, there is no `browse` subcommand).

**Fails-without (R6.5).** Ran at 2b2241c2b15ed7319c0823825f166545b5f69f70 (pre-change) — base code plus only the new test.
```
$ python -m pytest -q tests/test_wiki_release.py
E       ValueError: substring not found          (README has no "## Domain wiki")
E       AssertionError: the wiki kit is not in a release yet   (top entry is "## Unreleased")
FAILED tests/test_wiki_release.py::test_the_readme_has_a_domain_wiki_section
FAILED tests/test_wiki_release.py::test_the_top_changelog_entry_announces_the_wiki_kit
2 failed, 1 passed in 0.22s
```
The one pass is the skill-floor check (the five skill directories already ship from 477); it is a floor, not proof.

**Proving test, native.** Ran at da0c0372 — `python -m pytest -q tests/test_wiki_release.py tests/test_doc_size_budget.py tests/test_no_client_identifiers.py` → `23 passed in 3.35s`.
The regression guards need a POSIX host (17 native-Windows failures, the same count at base in a throwaway worktree);
their record is the Docker gate run in Phase 4.

**Sweep, axis 1 (file set).** Ran at da0c0372.
```
$ git diff --name-only main..HEAD
.claude-plugin/marketplace.json  AGENTS.md  CHANGELOG.md  README.md  code_atlas_hooks/table.py
contrib/claude-code/README.md  contrib/claude-code/plugin/.claude-plugin/plugin.json
contrib/claude-code/plugin/hooks/hooks.json  contrib/claude-code/settings.snippet.json  pyproject.toml
tests/test_release_discipline.py  tests/test_wiki_release.py  uv.lock
$ git grep -n "0\.12\.0" -- . ':!CHANGELOG.md' ':!docs/TOKEN_LEDGER.md' ':!docs/tasks' ':!docs/LESSONS.md'; echo $?
1
$ ruff check tests/test_wiki_release.py tests/test_release_discipline.py → All checks passed!  ·  mypy tests/test_wiki_release.py → No issues found
```
13 files, all in the approved 17; the other four (this doc, BACKLOG, TOKEN_LEDGER, LESSONS) land in finalise. Hunks
map: version copies → R3; README section → R1/AC4; CHANGELOG → R2/AC4/C3; xfail → AC3; new test → AC4.

**Sweep, axis 2 (design conformance).**
- releasing.md steps 1–3 (bump, `uv lock`, `gen_skill.py`; generated files never hand-edited) — implemented-as-approved (`uv.lock` 1+/1-).
- four prose copies hand-edited, AGENTS.md line replaced — implemented-as-approved.
- *Unreleased* → `## 0.13.0 — 2026-12-06 · contract 21 · schema 9`, lead, one kit item with the W3 line, 464's item unchanged — implemented-as-approved.
- `## Domain wiki` after *What you can ask it*, short, pointing to `docs/wiki-standard/README.md` — implemented-as-approved.
- strict xfail on `test_the_top_release_is_tagged` while `_version() == "0.13.0"` — implemented-as-approved.
- new test derives skills from `skills/wiki*/` with the five-name floor — implemented-as-approved.

Ph3/4 proven by: Phase 3 complete — proving test green at `da0c0372`; review next.

## Phase 4 — review

`REVIEWER: OFF (--no-reviewer)` · `CHALLENGER: ON` — ticket-blind, payload = the raw ticket above the separator + `main..chore/478-wiki-release`.

`CHALLENGER VERDICT: 9 requirement(s) rebuilt | 8 met | 1 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

Rows 1–4 and 6–9 met (README section, CHANGELOG entry, version copies, cut without tag; R4.1, no tracker write, R2.4,
K11 scope). Row 5, *"The release check is green"*, is **not met**. On the first pass it was can't-tell, because the gate
could not run on that host. The challenger re-judged it against the gate log below. Factual check of the README and
CHANGELOG text found no unsupported claim.

Ran at da0c0372 — `scripts/gate.sh --docker` from a fresh clone at that commit.
```
$ sh scripts/gate.sh --docker
      FAILED tests/test_config_provenance.py::test_the_added_cost_is_one_small_read
      FAILED tests/test_edge_health_per_language.py::test_the_stamp_is_read_from_meta_and_the_answer_path_adds_no_group_by
      FAILED tests/test_search_exactness_band.py::test_banding_adds_no_query_and_no_measurable_cost
      FAILED tests/test_status_during_a_build.py::test_the_probe_costs_one_lock_test_per_call
      4 failed, 6675 passed, 9 skipped, 1 xfailed in 385.54s (0:06:25)
  FAIL pip-audit (locked Python deps)
      filelock 4.2.5   CVE-2026-144352 4.3.0      (… 30 advisories, every one fixed in 4.3.0)
  24 passed · 2 failed · 0 skipped
GATE RED — 2 check(s) failed (container gate)
```
Neither red item comes from this diff.
- The four failures are wall-clock budget asserts. Three of them match the `BASELINE`, and the fourth is in the same
  family (477 shipped with the same four failing).
- `filelock 4.2.5` is unchanged from `main:uv.lock:736`. It comes in through `cachecontrol[filecache]`. This diff
  changes only `uv.lock:473`, the project's own version.

Still, AC1 is literally GATE GREEN (W2 (a)), and no human-approved exclusion covers either item.
**Clean? no.** Parked for the maintainer: the 0.13.0 release cannot be called green on a lock with 30 open advisories.
