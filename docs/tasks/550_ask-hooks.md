---
id: 550
slug: ask-hooks
title: Stop a change that nobody asked the curated wiki about
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [549]
---

# 550 — Stop a change that nobody asked the curated wiki about

**Problem.** `code-atlas-wiki ask` (549) exists, but nothing reminds an agent to use it. An agent that
forgets edits the code without the lines people wrote about it, and nobody notices.

**Wanted.** Hooks that act before a change, a commit and a pull request. Two rules stand above the rest:
any doubt or error lets the work go on, and a repo without an `ask` part in `wiki/domains.json` sees
no output, no record and no stop.

**Where they act** (`PreToolUse`)
- `Edit`, `Write`, `NotebookEdit` of a file in the configured folders.
- `git commit`, from Bash or PowerShell, when the commit holds files in those folders.
- `gh pr create` whose `--body` or `--body-file` has no heading with "Wiki feedback". `--fill` and a
  body from standard input pass.

**Settings**, in `wiki/domains.json` beside those of 549: `"skip_branches": ["hotfix/*"]`. The text
beside a folder is added to the message.

**Modes** `off`, `nudge`, `refuse`, per machine, apart from the symbol guard's. Default `nudge`.

**Which `ask` counts.** As in 549. An `ask` made on a shared branch goes to the first work branch of that
session, also in another worktree; a second work branch needs its own. The hook says in one sentence
which `ask` it took, with time and targets; when none of its targets is among the files changed on the
branch the record says "taken, no common file". A parent session's `ask` counts for its subagents. A
later edit of a file that was not a target and has lines passes, with one sentence.

**Never stopped:** a merge, rebase, cherry-pick or revert under way; a commit with `-C` or `-c`; a branch
in `skip_branches`; any error, unreadable file or unclear checkout.

**Which checkout.** Edit: the one that holds the file, going up to the first folder that exists. Commit:
`git -C <path>` or a leading `cd <path> &&`; unclear passes; never the folder the hook starts in when the
command names another. Files of a commit: the staged ones and those a `git add` in the same call names;
all changed files only for `commit -a`, `add -A`, `add -u`, `add .`. A session started in a linked
worktree without an index works the same. Settings and branch come from that checkout.

**The message** gives the exact command: the full path of the hook's own program and `--repo <checkout>`.
An own program without `ask` stops nothing. An older program that comes first on PATH is named once, at
session start, in a repo with `ask` settings.

**The way out.** After two stops in one session for the same work, the work goes on and the record says
"stopped, not asked". Stops of one turn count as one.

**Speed.** At most 1 s where a hook acts, with a single git call. A shell command that is neither a commit
nor a pull request starts no Python.

## Acceptance criteria
- AC1 — No `wiki/domains.json`, or no `ask` in it: nothing printed, exit 0, no record.
- AC2 — After an `ask` that found no line, the next edit passes.
- AC3 — `ask` on `main`, then a new branch: passes, also in another worktree. A second new branch in the
  same session is stopped. `ask` on branch A, then work on B in the same checkout: stopped.
- AC4 — A new session on a branch that was asked passes. On a detached HEAD only this session's counts.
- AC5 — The parent asked, a subagent edits: passes.
- AC6 — Merge, rebase with a conflict, cherry-pick, revert: never stopped. `git apply --3way --index`
  then `git commit -C <sha>` passes. A branch in `skip_branches` passes.
- AC7 — An older program first on PATH: the message names the right one, and session start says it once.
  The hook's own program without `ask`: no stop.
- AC8 — The third attempt, in a third turn, passes and is recorded "stopped, not asked". Three edits of
  one turn are all stopped and count once.
- AC9 — A new file in a new folder inside the folders is stopped; outside them it passes.
- AC10 — Broken JSON, a locked or missing record, no git: passes, recorded "could not ask" where possible.
- AC11 — A session in the main checkout with `cd <worktree> && git commit` or `git -C <worktree> commit`:
  the worktree's branch and files count. `git add x && git commit` sees x. A variable as path passes.
  `git -C <worktree> commit -C <sha>` passes.
- AC12 — Files edited through the shell only: the commit is stopped when nobody asked. Documents only:
  passes, also with an unrelated changed application file that is not staged.
- AC13 — A pull request body without the heading, by `--body` or `--body-file`: stopped; with it: passes;
  `--fill` or standard input: passes.
- AC14 — A session on branch C edits in a worktree on branch B: the printed command, run as it stands,
  lets the edit pass. A session started in a linked worktree without an index is treated like the main one.
- AC15 — With `CA_SESSION` set, `ask` and the hook agree on the session.
- AC16 — `ask` on `main` with nothing found, then a branch for other files: passes, names the `ask`, and
  the record says "taken, no common file".
- AC17 — Under 1 s where a hook acts on Windows and Linux (median and slowest of 20, about 15,000 files);
  the added time for other shell commands is reported.

<!-- ===== MANGO WORKING DOC (below this line is NOT part of the raw ticket) ===== -->

## Session status

- **Last updated:** 2027-01-01
- **Current phase:** finalise
- **Next action:** the maintainer accepts or refuses the two open points of Phase 4; then the push, the PR and the merge
- **Blocked on:** none
- **Revert:** revert the merge commit; rows the hooks wrote stay in `.code-atlas/asks.db` and harm nothing.
- **KEY:** 550 · **work_doc_mode:** embed · Run mode: `/mango:autorun 550 --base feat/549-ask-the-curated-wiki` —
  `REVIEWER: ON` · `CHALLENGER: ON` · `cost_tier: standard`.
- Branch `feat/550-ask-hooks` cut from `feat/549-ask-the-curated-wiki@e2a3b328`.
- RECONCILE t0: `4 declared | 2 re-run | 0 holding | 2 BROKEN | 2 UNBOUND | 0 could-not-run | 0 pending-merge`.
- **Order, stated:** a first draft of the command reader (row 2) was written before these phases; everything else after them.
- Budget: call-ceiling unknown (the ledger holds no call counts); token budget unknown.

## Phase 0 — refine

`PREMISE: 7 reference(s) checked | 0 missing | 0 ambiguous (surfaced, not blocking)`
`RECALL: 8 claim(s) surfaced | 0 by symbol | 8 by handle | 0 by area | 0 by finding | 0 retired skipped — advisory (blocks nothing)`
`REFINE: 16 unresolved surfaced | 0 want-decision asked | 16 how-decision resolved+cited | 0 ASSUMED | skip: no`

The exposure-checker raised sixteen items:

| # | Item | Resolved | Source |
|---|---|---|---|
| 1 | the printed command and questions 1–5 | the line asks with `--question 0`, since it must run as it stands; one sentence names 1–5 and `--before` | AC14 |
| 2 | what `nudge` does | the change goes on and the agent gets the message, twice at most; the row says "reminded" | `hooks/guard.py` `MODES`; "Modes" |
| 3 | `wiki/domains.json` is a file the repo ships | needs a `.code-atlas` that code-atlas wrote and git does not track | SEC-PL-01 |
| 4 | a worktree without an index | that folder is looked for in the main checkout too; no index is needed | AC14; "Which checkout" |
| 5 | which hosts | Claude Code: plugin, snippet and `code-atlas-setup`, as the symbol guard | `scripts/gen_skill.py` `_claude_code_hooks` |
| 6 | the folder's text in a message | escaped, cut at 200 characters, and said to be the repository's | SEC-IN-08 |
| 7 | when the pull request check acts | on every readable body, documents too; not on a skipped branch; same way out | "Where they act"; "Never stopped" |
| 8 | an empty section under the heading | passes: the hook reads the heading only | AC13 |
| 9 | no folders configured | all but `wiki/`, as `ask` says it | 549, `asks.Settings.holds` |
| 10 | "the same work" in the way out | the session on that branch; edit and commit share a count, the heading has its own | "The way out" |
| 11 | who claims an `ask` made on a shared branch | the first edit or commit that passes writes a "taken" row | "Which `ask` counts"; 549, `asks.work` |
| 12 | broken `domains.json` | "could not ask" if it names `ask` at all, else silence | AC1, AC10 |
| 13 | how the mode is set | `code-atlas-setup --ask-guard`, per checkout, a linked one falls back to the main one | 549, `curated_lines` |
| 14 | other forms of a commit | `git commit <path>`, folders and `add … && commit -a` are read; a glob passes | "Which checkout" |
| 15 | the checkout of `gh pr create` | as for a commit | "Which checkout" |
| 16 | the sentence about another file with lines | once for each file and work; it names no line | "Which `ask` counts" |

A missing record passes (AC10), and that first check creates it; from then on the stops work.

Recalled: `per-call-hook-reads-the-cheapest-signal` · `an-appended-hook-block-must-be-reached` · `a-hook-inherits-no-shell-profile` ·
`measure-the-state-the-user-is-in` · `a-claim-lives-in-every-copy` · `a-trust-root-never-rides-in-the-input` ·
`every-write-form-the-grammar-has` · `a-shape-guard-pins-the-wiring`.

## Phase 1 — analysis

`SECTIONS: 11 found (Problem · Wanted · Where they act · Settings · Modes · Which ask counts · Never stopped · Which checkout · The message · The way out · Speed) | 11 decomposed | ROWS: C=2 R=10 G=1 AC=17`

`CLARIFICATION: 0 raised | 0 self-resolved (cited) | 0 for human decision`

`STRUCTURE: native`

| ID | Verbatim | Interpretation | Status |
|---|---|---|---|
| G1 | "nothing reminds an agent to use it" | hooks that act before the change | in scope |
| R1 | "any doubt or error lets the work go on" | every failure allows, exit 0 | in scope |
| R2 | "Hooks that act before a change, a commit and a pull request" | three checks | in scope |
| R3 | "`skip_branches` … The text beside a folder is added" | settings | in scope |
| R4 | "Modes `off`, `nudge`, `refuse`, per machine" | `setup.json`, own key | in scope |
| R5 | "Which `ask` counts" | `asks.work`, the "taken" row, the sentence | in scope |
| R6 | "Never stopped" | five cases | in scope |
| R7 | "Which checkout" | read from the path or the command | in scope |
| R8 | "The message gives the exact command" | full path, `--repo`, an older program named once | in scope |
| R9 | "After two stops in one session … the work goes on" | counted in the record | in scope |
| R10 | "At most 1 s … starts no Python" | no or one git call, a filter in front | in scope |
| AC1–AC17 | as in the ticket | as written | in scope |
| C1 | SEC-PL-01, SEC-PL-02, SEC-IN-02, SEC-IN-08 | see Phase 0, items 3 and 6 | in scope |
| C2 | each criterion is a test that fails first, made-up data only | the proving test | in scope |

| AC | Falsifiable form | Verdict |
|---|---|---|
| AC1–AC17 | each names an input and what the hook prints and the record then holds | falsifiable |

code graph: not available — the index is contract v21, the server v22. Callers were found with grep.

`BASELINE: green — 8,019 passed / 9 skipped, 0 failed`

Ran at e2a3b3281a3a89f8929e5f4803d2691da1487e98 (pre-change)

```
$ sh scripts/gate.sh   # Linux test image
  PASS   352s  pytest -q (whole files per worker, 481)
  29 passed · 0 failed · 0 skipped · 389 s
GATE GREEN — all 29 checks passed
```

`TRACK: backend — 0/25 touched files under UI paths`

`RULE SECTIONS: 7 applicable — 7 by change-type | 0 by recalled handle — §R1.1 (core code) ✅ no language is named, §R1.4 (store) ✅ the SQL stays in store.py, §R4.1 (no network) ✅ none, §R4.2 (determinism) ✅ graph rows untouched, §R7.2 (docs) ✅ ledger and CHANGELOG, §R7.5 (comments) ✅ at most 3 lines, §R9.3 (containment) ✅ writes go through the record of 549`

`SCOPE: M` · `TIER: full`

- **Gate 1 status:** cleared — closed on artifacts under autorun

## Phase 2 — design

### Approach

1. One console script, `code-atlas-ask-guard`, for all events. It always exits 0; a failure is one line on stderr.
2. The shell tests `wiki/domains.json` for an `ask` part first, so another repo starts nothing. For Bash and PowerShell the host's own
   filter names `git commit` and `gh pr create`, and a shell test of the payload stands behind it, since a `$VAR` opens every filter.
3. Python then wants a `.code-atlas` of this machine, in the checkout or the main one. Whether git tracks it is read from git's index
   file, not asked.
4. An edit needs no git process. A commit needs one: the staged files, or the changed files when the same line adds some.
5. `asks.work` of 549 decides which `ask` counts. Every event is one more row; nothing is rewritten.
6. A stop is written before it is said. If it cannot be written nothing is stopped, since the way out could not be counted.
7. The command of a shell call is read by `hooks/commands.py`. What it cannot read for certain is not there for it, and passes.

### Rejected alternatives

- (a) One turn by the host's `prompt_id`: it stays the same over every attempt of one prompt, so the way out would never open. Stops
  within four seconds of the first are one.
- (b) Say "no git, no check" and write nothing: the record could not tell a broken set-up from a change that was never checked.
- (c) Ask git for the branch and the folders: a second process on every edit.

### Assumptions

| Assumption | verified / novel-untested | Resolution |
|---|---|---|
| a subagent's hook has the parent's `session_id` | verified | a probe hook in the host (2.1.358) |
| `Bash(git * commit *)` is needed beside `Bash(git commit *)` | verified | the same probe: `git -C x commit` opens only the first |
| one git call fits in the second | verified | prototype on Windows, 19,991 files: 329 ms at most; measured again at the end |

**Smallest change-list**

| # | Change | File/area | Blast radius | Ph2 covered by | k/N |
|---|---|---|---|---|---|
| 1 | the decision, the message, the session start | `code_atlas/hooks/ask.py` | none identified | R1 R2 R4–R9 | 1/1 |
| 2 | the commits and pull requests of a shell line | `code_atlas/hooks/commands.py` | row 1 | R2 R7 | 1/1 |
| 3 | `skip_branches`, kinds of rows, a short wait | `code_atlas/asks.py` | `wiki_kit/ask.py` | R3 R5 R9 | 1/1 |
| 4 | the wait as an argument | `code_atlas/store.py` | row 3 | R10 | 1/1 |
| 5 | does git's index hold a folder | `code_atlas/gitfiles.py` | row 1 | C1 R10 | 1/1 |
| 6 | the files a commit takes | `code_atlas/gitutil.py` | row 1 | R7 | 1/1 |
| 7 | `--ask-guard`; its hooks are ours too | `code_atlas/setup_hooks.py` | `code-atlas-setup` | R4 | 1/1 |
| 8 | the table of hooks | `scripts/gen_skill.py` | rows 9–11 | R2 R10 | 1/1 |
| 9 | generated | `code_atlas_hooks/table.py` | `code-atlas-setup` | R2 | 1/1 |
| 10 | generated | `contrib/claude-code/settings.snippet.json` | none identified | R2 | 1/1 |
| 11 | generated | `contrib/claude-code/plugin/hooks/hooks.json` | the plugin | R2 | 1/1 |
| 12 | the script | `pyproject.toml` | none identified | R2 | 1/1 |
| 13 | proving tests | `tests/test_ask_hooks.py` | none identified | C2 | 1/1 |
| 14 | two gates | `tests/test_claude_code_plugin.py` | none identified | C2 | 1/1 |
| 15 | the same | `tests/test_teammate_without_code_atlas.py` | none identified | C2 | 1/1 |
| 16 | a repo that ships its index | `tests/test_distribution_pinning.py` | none identified | C1 | 1/1 |
| 17 | the count of core modules, +2 | `tests/test_core_is_language_agnostic.py` | none identified | C2 | 1/1 |
| 18 | the same count | `tests/test_sql_confinement.py` | none identified | C2 | 1/1 |
| 19 | the standard | `docs/wiki-standard/curated.md` | none identified | G1 | 1/1 |
| 20 | the criterion | `docs/SECURITY_STANDARD.md` | none identified | C1 | 1/1 |
| 21 | release line | `CHANGELOG.md` | none identified | G1 | 1/1 |
| 22 | bookkeeping | `docs/BACKLOG.md` | none identified | G1 | 1/1 |
| 23 | spend | `docs/TOKEN_LEDGER.md` | none identified | G1 | 1/1 |
| 24 | the count | `AGENTS.md` | none identified | C2 | 1/1 |
| 25 | ticket and this doc | `docs/tasks/550_ask-hooks.md` | none identified | G1 | 1/1 |
| 26 | the hooks' page | `docs/TOOLS.md` | none identified | G1 | 1/1 |
| 27 | the script's place in the set-up | `contrib/claude-code/README.md` | none identified | G1 | 1/1 |
| 28 | the new option (added in execute) | `README.md` | none identified | R4 | 1/1 |
| 29 | the two git commands (added in execute) | `SECURITY.md` | none identified | C1 | 1/1 |
| 30 | the list of session-start hooks (added in execute) | `tests/test_session_state_hook.py` | none identified | C2 | 1/1 |

`HANDLES: 8 recalled | 7 traced (command + result) | 1 does not apply (reason) | 0 unanswered`

- `per-call-hook-reads-the-cheapest-signal` — traced: the two shell tests stand before Python; row 13 counts the starts.
- `a-hook-inherits-no-shell-profile` — traced: the message prints a full path, and a missing script is said at session start.
- `measure-the-state-the-user-is-in` — traced: the times are taken on native Windows too, with the installed script.
- `a-claim-lives-in-every-copy` — traced: `grep -rln "code-atlas-guard" docs README.md contrib` names the copies to update.
- `a-trust-root-never-rides-in-the-input` — traced: Phase 0, item 3; row 16.
- `every-write-form-the-grammar-has` — traced: the forms of `git commit` and `git add` are listed in row 13, those not read too.
- `a-shape-guard-pins-the-wiring` — traced: row 13 runs the generated commands in a shell, not only the function.
- `an-appended-hook-block-must-be-reached` — does not apply: no git hook is written.

### Verification plan

| AC | Risk layer | Proof artifact | Fixture provenance | Layer-match |
|---|---|---|---|---|
| AC1–AC6, AC8–AC13, AC15, AC16 | integration | the hook's own entry on a made-up repo in git | authored | ✅ |
| AC7, AC14 | integration | the printed command run in a shell | authored | ✅ |
| AC17 | integration | 20 runs of the installed script on Windows and Linux | authored, 19,991 files | ✅ |

`EXCLUSIONS: 0 recorded | 0 with a checkable expiry | 0 recurring (class seen ≥ 3 → discharged/escalated) | 0 with an overdue predecessor | 0 input-shape-dependent AC(s) | 0 proven on a real corpus`

**Proving test**

`pytest -q tests/test_ask_hooks.py`

**Regression guards:** rows 14–18, `tests/test_wiki_ask.py`, `tests/test_setup_hooks*.py`, `tests/test_grep_guard.py`.

**Rollback:** revert the merge commit; no contract or graph schema change. One repo.

- **Gate 2 status:** cleared — closed on artifacts under autorun

## Phase 3 — execute

- Branch `feat/550-ask-hooks`, cut from `e2a3b328`. Implementer: main loop (not dispatched, `store.py` is a high-stakes path).
- **Verification sweep.** *File axis:* rows 1–30, without row 22: the ticket closes in this change, so it needs no backlog row.
  Rows 28–30 were added here, before the review: two repo guards and the option table name what rows 6–8 add.
  *Behaviour axis:* approach 1–7 as written.

**Fails without the change** — the base's code with this branch's tests:

Ran at e2a3b3281a3a89f8929e5f4803d2691da1487e98 (pre-change)

```
$ python -m pytest -q tests/test_ask_hooks.py
ImportError: cannot import name 'ask' from 'code_atlas.hooks'
1 error in 2.73s
```

**After:** at the end of this phase, on the reviewed commit.

**Times** (AC17): 20 runs of each shipped hook command with the installed script, in a made-up repo of 20,000 files in git. The
time includes the shell.

| What | Windows, median / slowest | Linux, median / slowest |
|---|---|---|
| the shell alone | 18 / 34 ms | 1 / 2 ms |
| an edit | 275 / 520 ms | 151 / 221 ms |
| the first edit that takes over an ask made on a shared branch | 342 / 450 ms | not measured |
| `git commit` | 376 / 488 ms | 98 / 129 ms |
| `git add -A && git commit` | 393 / 588 ms | 139 / 149 ms |
| `gh pr create` | 331 / 453 ms | 86 / 168 ms |
| another shell command, when a variable opens the host's filter | 76 / 113 ms | 3 / 4 ms |

Measured after the fixes of the first review. Before them the very first run after an install, when Python compiles the files, took
1,943 ms on Windows.
Another shell command without a variable starts nothing. `git add … && commit` took 1,179 ms on Windows until `git status` got
`core.fscache` back, which a call without the system's git settings loses.

**Changed after the first review** (behaviour axis; files: rows 1–30):

- Approach 2: the shell goes up from the session's folder to the one with `.git`, and a record there also wakes the hook, so a
  subfolder and a worktree whose branch alone asks are seen. The payload's command field is tested, not its description or folder.
- Approach 4: the first change that takes an ask over from a shared branch, without a common file in the call, asks git for the files
  the branch changed before: one call, once for the work.
- Approach 7: a change of branch in the same line, a function's body, every delimiter of a here-document and PowerShell's line ends
  are read now, or make the line unclear.
- A locked record ends the check after one short wait and is not noted: it could not be written either.
- Row 7 also says when the shared hooks hold no ask hook, since a recorded mode then does nothing.

**After the second review** (behaviour axis, same files):

- Approach 7: a branch counts for the whole checkout, `-t origin/NAME` makes `NAME`, `git commit -h` makes no commit, and a line with
  `GH_REPO` or `-Rowner/name` is about the repository it names. Six tests were red before the change, and nine cases in all.
- The message tells to change the branch first when the line itself changes it.

Ran at 38742e5cd80d50401b45d0e6d27efb7cfd155fbd

```
$ pytest -q -n 9 --dist loadfile tests/test_ask_hooks.py tests/test_wall_clock_asserts.py tests/test_session_state_hook.py tests/test_sql_confinement.py tests/test_core_is_language_agnostic.py tests/test_no_client_identifiers.py   # Linux
619 passed, 1 skipped in 25.51s
$ python -m pytest -q tests/test_ask_hooks.py   # Windows
185 passed in 112.87s (0:01:52)
```

## Phase 4 — review

- **reviewer** (`REVIEWER: ON`, `reviewer`): round 1 at `f361b127` asked for changes, eleven findings; all are fixed but one wording.
  Round 2 at `3e890529`: "LGTM once finding 1 lands", and five minor ones. All six are fixed.
- **challenger** (`CHALLENGER: ON`, ticket-blind): one round at `f361b127`, 12 met of 23, 5 not met, 6 partly met or not told. All but
  two are fixed and tested. The line below counts the result; the main loop judged it, not a second challenger.

`CHALLENGER VERDICT: 23 requirement(s) rebuilt | 21 met | 2 not met | 0 can't tell | 0 not-met covered by a recorded exclusion`

- **Not met, and open for the maintainer:**
  1. "Stops of one turn count as one": a turn is four seconds from its first stop. The host gives a hook no id of a turn, so calls
     of one turn that come later count as a new one and the way out opens early. It never opens late.
  2. "A single git call": a commit needs a second one, `git ls-files`, when git's index has version 4, is split, or holds a path with
     `.code-atlas/` in it. The hook must then ask git whether that folder came with the repository.
- **The fixes of round 2** stayed inside the named findings and rows 1–3 and 13, so they were checked in the main loop.
- **Scope:** diff ⊆ rows 1–30.
- **Measured proof:** `PROOF: 1 proving test(s) | 0 proven | 0 regression-guard | 0 green@base | 0 env-fault@base | 0 not
  green@head | 0 flaky | 1 could-not-run` — the script has no reader for pytest; the by-hand proof is in Phase 3.
- **Ph3/4 proven by:** AC1–AC16 by the cases of `tests/test_ask_hooks.py`, AC17 by the table of times. C1 rows 16 and 20, C2 the
  failing run on the base. `28/28`.
- **Verdict:** reviewer LGTM; the challenger line is not clean until the two points above are accepted. Reviewed at 38742e5cd80d50401b45d0e6d27efb7cfd155fbd ·
  reviewed files: the 30 of the change list · working doc `docs/tasks/550_ask-hooks.md`.

## Phase 5 — finalise

`CLAIMS: 3 claim(s) from 3 lesson entr(ies) | T1=2 T2=1 T3=0 T4=0 T5=0 T6=0 | 0 unclassified`
`RECURRENCE: 0 recurring | 0 superseded (0 retired) | 0 promotion candidate(s)`
`FALSIFY: 0 candidate(s) checked | 0 still-true (proceed) | 0 falsified (BLOCKED) | 0 not cheaply checkable (BLOCKED)`
`RECURRING-T2: 0 type-2 claim(s) with seen ≥ 2 | 0 routed to a destination | 0 cannot promote (reason) | 0 left in lessons_path`
`PROMOTION: 0 proposed | 0 human-ratified | destinations: none | mango files written: 0`

Lessons: 550-C1, 550-C2, 550-C3.

### Cost ledger

| Phase | Dispatch | Tokens |
|---|---|---|
| refine | exposure-checker (`challenger`) | 94,982 |
| review | `reviewer` round 1 | 155,212 |
| review | `challenger` round 1 | 155,607 |
| review | `reviewer` round 2 | 212,709 |
| all | main loop | unmeasured (the host does not surface it) |

`LEDGER TOTAL: 618,510 · top cost driver: review/reviewer round 2`

### Not verified, or done differently

- A first branch that commits only documents does not take over the `ask` made on a shared branch; the next branch does.
- A `wiki/domains.json` that is not valid JSON and holds the word "ask" only as a value gets one "could not ask" row.
- A session started in another repository runs that repository's hooks, so nothing looks here.
- The take-over of an `ask` was timed on Windows only.
