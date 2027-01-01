# Lessons — code-atlas

The **claim corpus** the learning loop reads. One atomic claim per record
(`type` · `handle` · `status` · `seen` · `evidence` · `destination`); recall greps `handle:` and
**recurrence is the number of distinct ticket keys in `seen:`**, unioned across every claim sharing a
handle. Newest first.

**Reset for phase 2 (2026-09-27).** Phase 1's corpus — its live claims, its class index and its
retired index — was archived with phase 1's task files. The rules it produced stay binding in
[`ENGINEERING_RULES.md`](ENGINEERING_RULES.md) and [`AGENT_BRIEF.md`](AGENT_BRIEF.md); a claim id
they cite (`127-C1`, `PROM-C3`) names a phase-1 record and resolves in that archive, not here.
Recurrence restarts at zero: a new sighting of a class a rule already carries cites the rule, and
becomes a claim here only when it shows the rule's wording missed a case.

**No per-ticket narrative.** A record states the claim and its evidence; what the ticket did lives
in its task file and its [`TOKEN_LEDGER.md`](TOKEN_LEDGER.md) row. This is R7.6 applied to this file.

**One claim record per handle.** A second sighting of a handle bumps that record's `seen:`; it never
opens a sibling record, or a recurrence-2 class reads as two recurrence-1 notes.

**Retired claims are an index, not records.** A claim whose class a rule now carries moves to the
Retired table — id, handle, rule — so the rule book's citation still resolves. `RECALL:` skips it.

A record, for shape:

```
### NNN-C1 — the claim, stated as what is true

- type: 2 (code | process) · handle: `a-kebab-case-class-slug`
- status: proposed · seen: NNN
- evidence: what happened, where (path:line, commit, test), and why it generalises past this ticket.
- destination: where it goes on promotion (a rule, a brief entry) — or "first sighting".
```

## Class index — read this before proposing a new rule

Every type-2 handle at recurrence ≥ 2, and where it landed.

| handle | rec | tickets | where it landed |
|---|---|---|---|
| `formatter-rewrites-untouched-lines` | 10 | 343, 357, 359, 360, 361, 362, 363, 364, 365, 366 | ENGINEERING_RULES R7.7 |
| `child-build-inherits-adapter-env` | 2 | 356, 357 | ENGINEERING_RULES R6.10 |
| `widen-every-query-that-shares-the-page` | 15 | 362, 364, 367, 389, 396, 397, 398, 400, 402, 403, 404, 407, 412, 420, 421 | ENGINEERING_RULES R5.5 (widened) |
| `read-a-literal-by-its-structure-not-a-regex` | 3 | 361, 371, 398 | ENGINEERING_RULES R5.9 |
| `a-route-list-must-come-from-the-tools-verdict` | 3 | 388, 396, 401 | ENGINEERING_RULES R1.8 (widened) |
| `a-shell-surface-needs-an-agent-channel` | 2 | 387, 401 | AGENT_BRIEF P10 |
| `a-zero-must-count-what-the-search-cannot-see` | 6 | 363, 397, 406, 409, 411, 415 | ENGINEERING_RULES R5.6 (widened) |
| `seed-the-change-probe-with-the-first-answer` | 2 | 374, 396 | ENGINEERING_RULES R5.10 |
| `confirm-the-blocked-path-runs` | 4 | 360, 365, 419, 420 | AGENT_BRIEF P6 and ENGINEERING_RULES R6.5 (widened) |
| `a-docs-change-runs-every-doc-budget` | 3 | 408, 411, 423 | AGENT_BRIEF P9 |
| `run-the-ac-on-main-before-the-design` | 2 | 414, 427 | AGENT_BRIEF P6 (widened) |
| `a-word-list-is-not-a-grammar` | 3 | 410, 427, 430 | ENGINEERING_RULES R6.7 (widened) |
| `verify-the-shipped-artifact-not-the-working-tree` | 2 | 344, 427 | AGENT_BRIEF P11 |
| `a-loader-guard-misses-the-entry-that-loads-nothing` | 7 | 427, 430, 424, 425, 428, 426, 429 | ENGINEERING_RULES R6.7 (widened) |
| `validate-a-parameter-before-the-first-return` | 2 | 413, 430 | ENGINEERING_RULES R5.11 |
| `a-cited-guard-must-hold-its-row` | 2 | 423, 424 | AGENT_BRIEF P12 |
| `a-subset-reader-must-fail-closed` | 3 | 424, 425, 428 | ENGINEERING_RULES R6.5 (widened) |

## Live claims

### 545-C1 — a slow suite that starts a command per test is slow by that command's start

- type: 2 (code) · handle: `measure-one-start-before-adding-workers`
- status: proposed · seen: 545
- evidence: the wiki tests held most of the suite's time, and each question starts `code-atlas query`. One start took
  1.9 s, of which 1.5 s imported an MCP server the mode never asked. Importing it only where a tool is asked, and
  a test server that forks for each question, cut the suite from 608 s to 300 s with every test kept. Time one start and read `python -X importtime` before
  adding workers, shards or shared state.
- destination: first sighting.

### 504-C1 — a delta's keys come from what still waits, not from the files it parsed

- type: 2 (code) · handle: `a-delta-key-comes-from-what-still-waits`
- status: proposed · seen: 504
- evidence: `delta_scope` built its tail keys from the delta's own files, so removing one of two twins left a
  `/tail::member` edge unlinked that a full resolve links (reviewer round 1; fixed in `c7959fb1`, pinned by
  `tests/test_resolver_path_tail_fqn.py::test_removing_the_twin_links_the_waiting_edge_incrementally`).
- destination: first sighting; on recurrence, a rule beside R4.2 that an incremental key set is read from the
  unresolved rows.

### 503-C1 — an optional, never-required Node.extra key is not a contract shape change under R3.5

- type: 2 (code) · handle: `an-optional-extra-key-moves-no-version`
- status: proposed · seen: 503
- evidence: R3.5 reads "a new key is a shape change"; 362, 384 and 503 each added an advertised-optional
  `Node.extra` key unbumped, and 503's challenger left the bump a can't tell until the maintainer ruled
  (503 decision log, 2026-12-21).
- destination: first sighting; on recurrence, R3.5's wording names the optional-extra-key case.

### 492-C1 — a value keyed coarser than the rows it is written on repeats when the rows are merged back

- type: 2 (code) · handle: `a-coarse-key-written-per-row-repeats-on-merge`
- status: proposed · seen: 492
- evidence: the `/2` snapshot keyed callers by qname, but wrote the qname's whole list onto every symbol row.
  `read_snapshot` then extended one list per row, so two `x.f` twins in `a.py` and `b.py` listed each caller
  twice. The reviewer reproduced it, and `test_a_v2_snapshot_lists_each_site_once_for_twins` now pins it.
  Fix: merge by membership, or write the value once at its own key. Related to 384-C1, but that one drops
  a twin and this one repeats it.
- destination: first sighting.

### 488-C1 — a size read after the runs that write the file measures the runs, not the artifact

- type: 2 (code) · handle: `measure-the-artifact-before-the-runs-that-mutate-it`
- status: proposed · seen: 488
- evidence: `measure_review_change.py` first read `graph.db`'s size after the 10/50/100-file incremental
  runs had written to it. It reported 67.7 MB raw for this repo and 55.3 MB for pydantic. Rebuilt with
  `--full`, the same indexes were 47.4 MB and 48.5 MB, so the runs had grown them by 43% and 14%. A cache
  stores the file as built, so read every size before any timed run that writes to the same file.
- destination: first sighting.

### 489-C1 — an inventory's "not probed" rows are where its count is wrong

- type: 2 (process) · handle: `an-unprobed-row-is-an-unknown-not-a-pass`
- status: proposed · seen: 489
- evidence: the R4 inventory probed 24 of 26 tools and called 9 unstamped, leaving the two writers
  "not probed". The fails-without run through the real seam found 11 — both writers too. Count an
  unprobed row as unknown in the total, and let the seam's test settle it.
- destination: first sighting.

### 478-C1 — when the AC is the gate's verdict, the baseline runs the gate, not only the test command

- type: 2 (process) · handle: `the-baseline-runs-what-the-ac-names`
- status: proposed · seen: 478
- evidence: 478's AC was `GATE GREEN`; its `BASELINE` ran `pytest` alone (3 timing failures). The gate at review also
  failed `pip-audit`: 30 advisories on `filelock 4.2.5`, unchanged from `main:uv.lock`, published after the lock was
  written. The red surfaced only after the change was built and the challenger had run, and it parked the run for a
  decision the plan stage could have asked. Capture the baseline with the command the AC names.
- destination: first sighting.

### 478-C2 — a summary of a shipped surface quotes that surface, not the ticket that built it

- type: 2 (code) · handle: `a-summary-quotes-the-surface-it-names`
- status: proposed · seen: 478
- evidence: the release text an agent wrote from the 466–477 task titles said `/wiki` "orients and routes" (its
  `SKILL.md` says it answers questions), that extract/compile work on records (they work on fragments), and named a
  `browse` subcommand that `wiki_kit/cli.py:48-61` does not have. Each fact was one read away. Copy a README or changelog
  line about a skill, command or tool from that surface's own description or table.
- destination: first sighting.

### 482-C1 — a best-of-N timing does not survive a load that lasts the whole run; count what the cost claims

- type: 2 (code) · handle: `count-the-cost-not-the-clock`
- status: proposed · seen: 482
- evidence: under `pytest -n auto` in the gate image, best-of-5 rounds stayed over tight absolute budgets. Results were
  5.29 ms against 5, 58 ms against 50, then 50.44 ms against 50 on the next gate, because every core is busy for all
  rounds. Counting what each docstring claimed went red on one extra unit and stayed green in three reruns. That was
  one statement per search, one lock test per status call per file count, and one project-file read. A time budget
  under a few hundred ms only says the CPU was free.
- destination: first sighting.

### 477-C1 — an image built from a git worktree cannot read its repository

- type: 5 (environment) · area: `docker/Dockerfile` test image · verified-at: cc24e48f
- status: proposed · seen: 477, 487, 502
- evidence: `docker build` from `.worktrees/477` copies a `.git` file pointing at `D:/PROJECTS/code-atlas/.git/worktrees/477`;
  in the container git answers `fatal: not a git repository`, and 26 git-reading tests failed (plan-stage BASELINE,
  29 failed). The same commit built from `git clone` of the worktree failed 4 (timing-cost tests only). Build the test
  image from a clone when the checkout is a worktree.
  487: the gate image from `.worktrees/487` failed 13 git-reading tests and 16 `test_container_hardening` errors; the
  same commit from a clone of the worktree ran GATE GREEN (26/26).
  502: the same from `.worktrees/502` at `4a7d5b6c` (25 failed, 16 hardening errors); `893c5abe` from a clone
  ran GATE GREEN (27/27).
- destination: first sighting.

### 469-C1 — a sweep over tracked files reads a new file only once it is added

- type: 2 (process) · handle: `a-tracked-file-sweep-sees-only-what-is-added`
- status: proposed · seen: 469
- evidence: `test_no_client_identifiers.py` walks `git ls-files`; run before `git add`, it passed with a userinfo URL and
  a two-digit `EXAMPLE` key in the new `tests/test_wiki_jira.py`, and went red at the commit (fixed in `1ccc61c4`). A
  sweep whose input is the index is run after the new files are staged.
- destination: first sighting.

### 464-C1 — a set env knob changes the config fingerprint even when it changes nothing else

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.tools.get_index_status.create`
- status: proposed · seen: 464
- evidence: `CA_TOOLS` unset vs every tool listed gave equal status except `config_build` / `index_config_build`
  (head image, `ede91d78` parent); the golden now pops both with `server_build`.
- destination: stays in lessons_path (type 1).

### 475-C1 — a stacked ticket's "next free" code is read from the base it ships on, not the one it was designed on

- type: 2 (process) · handle: `next-free-is-read-at-the-final-base`
- status: proposed · seen: 473, 475
- evidence: 475 designed `ANSWER_REFUSED = 11` on the 474 base; the orchestrator re-cut it onto 473, which took 11,
  and it shipped 12 (473 had moved from 10 to 11 the same way). Any value allocated from a shared registry (exit
  codes, ids) is re-read when `--resume` names a new base, and the design names the registry rather than the value.
- destination: seen twice; a promotion candidate for `docs/AGENT_BRIEF.md`.

### 473-C1 — a file rewritten after its last test run ships untested, even a "whitespace-only" rewrite

- type: 2 (process) · handle: `a-rewrite-after-the-last-run-is-untested`
- status: proposed · seen: 473
- evidence: 473 rewrote `code_atlas/gitutil.py` to LF-only through a shell heredoc after the proving test was green;
  the heredoc turned `split("\0")` into a raw NUL byte and the module stopped importing. The commit went out; the
  ticket-blind challenger caught it (`SyntaxError: source code string cannot contain null bytes`). Re-run the
  proving test after the last write, and edit source with a file tool, never a shell heredoc.
- destination: first sighting.

### 476-C1 — `git ls-tree <rev> --` with no path lists nothing from a sub-directory

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.gitutil.paths_at`
- status: proposed · seen: 476
- evidence: git 2.43, run inside `wiki_kit/`: `git ls-tree -r --name-only --end-of-options HEAD --` printed nothing;
  `git ls-tree -r --name-only HEAD` and `… HEAD -- ./` listed the files. `paths_at` passes its directory after `--`.
- destination: stays in lessons_path (type 1).

### 472-C1 — a symbol snapshot's file set is not the repo's file set

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.symbol_changes.snapshot`
- status: proposed · seen: 472
- evidence: a fragment anchored on `docs/guide.md` was read as a qname (no symbol in it, so not in the snapshot)
  and flagged weak on every run; `wiki_kit/stale._a_file_at` now asks git at the page revision.
  `tests/test_wiki_stale.py::test_an_anchor_on_a_file_without_symbols_is_a_cited_file`.
- destination: stays in lessons_path (type 1).

### 471-C1 — git's tracked/ignored answer is about a symlink's path, never its target

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.gitutil.ignored`
- status: proposed · seen: 471
- evidence: a gitignored `wiki/.hidden-keys` linked to a tracked file passed `gitutil.tracked` and `gitutil.ignored`;
  `wiki_kit/exclusion.load` now refuses any symlink. `test_the_gate_refuses_each_bad_state[linked-to-a-tracked-file]`.
- destination: stays in lessons_path (type 1).

### 470-C1 — `git blame` runs the repo's configured textconv drivers

- type: 1 (tool-constraint) · handle: `symbol:code_atlas.gitutil.blame_commits`
- status: proposed · seen: 470
- evidence: a `diff.<name>.textconv` driver with a `.gitattributes` match ran during plain `git blame`; `blame_commits`
  overrides each configured driver with `cat` through `-c`. `test_blame_never_runs_a_textconv_driver` holds a control.
- destination: stays in lessons_path (type 1).

### 465-C1 — an epic step that bundles commands with different upstream needs splits on that edge

- type: 2 (process) · handle: `split-a-step-on-its-dependency-edge`
- status: proposed · seen: 465
- evidence: 465's breakdown failed INVEST Small on K7 (stale flags need fingerprints, lint needs the exclusion
  gate) and K8 (browse reads records, `before-change` needs `impact`); each split cleanly where its commands'
  inputs differ (472/473, 474/475), which also let 472 and 476 start before 471. Splitting on size alone would not.
- destination: first sighting.

### 459-C1 — a fallback that may be discarded runs after the cheap answer, never before it

- type: 2 (code) · handle: `ask-the-cheap-answer-before-the-costly-one`
- status: proposed · seen: 459
- evidence: the first `memory_link` asked the repo's `path` — git history included, on the run's shared budget —
  before looking in the memory folder, then threw the answer away for every present note; it also read history the
  ticket said a memory file has none of (the reviewer and the challenger, separately). The cheap check goes first.
- destination: first sighting.

### 459-C2 — a pasted result is copied from the run just made, never from the last similar one

- type: 2 (process) · handle: `paste-the-run-you-made`
- status: proposed · seen: 459
- evidence: 459's baseline block was first written with the previous ticket's figure: the command had stopped at a
  `ruff` error before `pytest` ran. Caught before the gate, re-run (`883 passed in 31.04s`) and replaced. A block is
  written after its command's output is on screen, from that output.
- destination: first sighting.

### 458-C1 — a vocabulary derived from the tree needs a floor before one file can join it

- type: 2 (code) · handle: `a-derived-set-needs-a-floor`
- status: proposed · seen: 458
- evidence: the file-suffix set took every suffix a tracked file carries, so `Dockerfile.dev` made `dev` a suffix
  and the removed member `Settings.dev` a silent path (the reviewer's probe). Deriving a set (R6.7) is right; one
  sighting is noise, so a tree-only member now needs two files.
- destination: first sighting.

### 457-C1 — a classifier over node kinds names the kinds it accepts, never the ones it excludes

- type: 2 (code) · handle: `accept-by-kind-not-reject-by-kind`
- status: proposed · seen: 457
- evidence: the weak-head rule first read "not a class" (`not in TYPE_KINDS`), and a package's `Namespace` node
  slipped through it, so `core.ir.Theme.old` lost a true `gone` (the reviewer's probe). Listing the kinds that mean
  "a value or a function" closed it: a kind added to the vocabulary later stays out until someone names it.
- destination: first sighting.

### 457-C2 — a value the ticket names is the acceptance bar, even when an equal one already exists

- type: 2 (process) · handle: `a-named-value-in-the-ticket-is-the-bar`
- status: proposed · seen: 457
- evidence: Scope 3 named the reason `table_column`; the design reused the existing `indexed` as equivalent and the
  ticket-blind challenger read it as not met. Naming it cost three lines. Raise the substitution at Gate 1, or ship
  the named value.
- destination: first sighting.

### 456-C1 — a new answer path is judged by every row it changes, not the rows it was built for

- type: 2 (code) · handle: `diff-every-row-not-the-target-rows`
- status: proposed · seen: 456
- evidence: reading a member on its container's type fixed the nine target rows, and a diff of the whole real-corpus
  export showed what fixtures could not: `x.json` and a same-named container now reached `gone` through text git
  found in the type's file. Diff old and new exports by (file, line, ref) and read every newly actionable row.
- destination: first sighting.

### 455-C1 — when two remedies share a trigger state, the stronger one is checked first

- type: 2 (code) · handle: `the-stronger-remedy-is-checked-first`
- status: proposed · seen: 455
- evidence: 455's state hook tested `behind` (start a refresh) before `rebuild required` (start a full build). After an
  upgrade and a pull both hold, so it started a refresh that refuses across the contract change and never the
  rebuild, while saying "refreshing". The ticket-blind challenger probed upgrade-then-pull; the fixture had not.
- destination: first sighting.

### 454-C1 — a hook on every tool call reads the cheapest freshness signal, never the status payload

- type: 2 (code) · handle: `per-call-hook-reads-the-cheapest-signal`
- status: proposed · seen: 454
- evidence: the grep guard first asked `index_answers`, which builds the whole `get_index_status` payload: 23 ms on a
  fixture, 3,028 ms on the 22k-file PHP anchor. Stored last commit against HEAD plus the build lock answers the same
  question in 23 ms there. A fixture timing proves nothing about a per-call hook; probe it on the anchor.
- destination: first sighting.

### 453-C1 — a block added to someone's hook runs only if it sits before their `exit` or `exec`

- type: 2 (code) · handle: `an-appended-hook-block-must-be-reached`
- status: proposed · seen: 453
- evidence: 453's first cut appended its block to an existing hook; a hook ending `exit 0` never reached it, while
  `guard_gaps` saw the marker and said guarded. The ticket-blind challenger ran such a hook. The block now goes right
  after the shebang; checking a marker's presence proves nothing about whether it runs.
- destination: first sighting.

### 452-C1 — a process a hook starts inherits no shell profile; what it needs comes from a file the user owns

- type: 2 (code) · handle: `a-hook-inherits-no-shell-profile`
- status: proposed · seen: 452
- evidence: the PHP anchor's git hooks skipped 40 of 40 refreshes: the adapter commands lived in `~/.profile`, which a hook
  started by an IDE or a non-login shell never reads. Reproduced with `env -i HOME PATH`; a user-level
  `~/.config/code-atlas/config.toml` read by `load_config` closed it. Test a hook under `env -i`, not your shell.
- destination: first sighting.

### 452-C2 — mango's counted-line checker reads `<word>` as a placeholder and stops at an inner backtick

- type: 1 (tool) · handle: `symbol:check_lines.py`
- status: proposed · seen: 452
- evidence: 452's `RULE SECTIONS` line failed twice — inner backticks truncated the enumerated list (count
  mismatch), then `<lang>` read as an "unfilled template placeholder". Write counted lines with no inner backticks
  and no `<…>` text.
- destination: first sighting.

### 447-C1 — "every write to X" is every write form the grammar has, not every `=`

- type: 2 (code) · handle: `every-write-form-the-grammar-has`
- status: proposed · seen: 447
- evidence: 447's first cut typed an untyped property when every `Assign` / `AssignRef` / `AssignOp` to `$this->p` named
  one class; the challenger wrote `[$this->p] = $xs`, `foreach ($xs as $this->p)` and a trait's write, and each linked
  a wrong class at `HEURISTIC`. A destructure item and a `foreach` target are writes with no `Assign` node; the write
  set is the parser's target positions, enumerated from its node types (`MemberTypes::observeTarget`).

### 450-C1 — an inheritance walk answers in the language's precedence, never the store's edge order

- type: 2 (code) · handle: `inheritance-walk-needs-the-languages-precedence`
- status: proposed · seen: 450
- evidence: 450's first walk took supertypes breadth-first in edge order, so `class X extends P { use T; }` answered
  `P::__construct` though a used trait's member is the class's own and wins; the challenger built it. The precedence
  lives in what an edge kind means (`USES_TRAIT` before `EXTENDS`), so the walk reads it from the kind, not a language.
- destination: first sighting.

### 426-C1 — a sandbox claim holds only for the writers it was run against

- type: 2 (code) · handle: `a-sandbox-claim-calls-every-writer`
- status: proposed · seen: 426
- evidence: 426's design mounted the repo read-only on the premise that every server write lands in `.code-atlas/`,
  read from the index writers; `generate_onboarding` writes `docs/onboarding/` and failed under the line. The
  smoke only sent `initialize`, so it never wrote. The reviewer ran the tool; the smoke now calls each writer.
- destination: first sighting.

### 429-C1 — a coverage walk proves only the answer shapes it asks for

- type: 2 (code) · handle: `a-coverage-walk-tries-every-answer-shape`
- status: proposed · seen: 429
- evidence: 429's walk asked each tool one argument shape and found every repo field it reached; the reviewer then
  found nine more twice over, in shapes the walk never asked for — a short name that resolves, a typo, a behind
  index, a busy build, `sign=True`. Each shape a tool can answer in needs its own call, plus a reverse guard.
- destination: first sighting.

### 436-C1 — a write is not delivered until it is flushed, so its failure lands where the flush is

- type: 2 (code) · handle: `a-write-is-not-delivered-until-flushed`
- status: proposed · seen: 436
- evidence: 436 caught `BrokenPipeError` around the CLI's modes, but `--snapshot-symbols -` wrote a small answer into the
  stdio buffer and returned; the closed pipe surfaced at interpreter shutdown, outside every handler. The ticket-blind
  challenger reasoned it out; flushing inside the guard fixed it, and a small-snapshot case is red without the flush.
- destination: first sighting.

### 435-C1 — a number the docs quote lives in every copy, and one test guards one copy

- type: 2 (code) · handle: `a-claim-lives-in-every-copy`
- status: proposed · seen: 435, 552
- evidence: 435 fixed the README's "~100-token" entry point and pinned it with a test; PLAN §12 and CONVENTION carried the
  same "~100 tok" and the ticket named only the README. The ticket-blind challenger grepped the repo and found both.
  Grep the whole repo for the figure before fixing one sentence.
  552: a reason got a second trigger; the change told `docs/TOOLS.md`, and two more copies of the old rule were found by
  the reviewer. Grep the reason's name, not only the parameter's.
- destination: proposed — a line under ENGINEERING_RULES R7.2: grep the changed term in every doc — awaiting the
  maintainer's ratify.

### 434-C1 — a shrink judged on size drops what stops a wrong read

- type: 2 (code) · handle: `a-shrink-keeps-what-prevents-a-wrong-read`
- status: proposed · seen: 434
- evidence: 434 cut the tool descriptions 78% under a size budget and a routing probe, both green — and the short text no
  longer said `proximity_candidates` are not callers, that `ambiguity` means other definitions exist, or how `index_stale`
  recovers. Routing was intact; reading was not. The ticket-blind challenger diffed each docstring for losses that change a
  conclusion; restoring them cost 211 chars. A size cut needs that diff, not only a budget and a probe.
- destination: first sighting.

### 433-C1 — a workflow shape guard proves the wiring, not that a word appears

- type: 2 (code) · handle: `a-shape-guard-pins-the-wiring`
- status: proposed · seen: 433
- evidence: 433's first `pypi_shape` passed when "PRERELEASE" appeared in some step and the upload had any `if:`,
  and never read `packages-dir`, so a `release/` upload (SBOM, notes) or an `if:` keyed on nothing stayed green. The
  ticket-blind challenger saw both; the guard compared the job-level `if` and `packages-dir` exactly, each red (the job was later dropped, 433-C2).
- destination: first sighting.

### 433-C2 — a 404 from PyPI's JSON API does not mean the name can be registered

- type: 1 (tool-constraint) · handle: `symbol:pypi-json-api`
- status: proposed · seen: 433
- evidence: `https://pypi.org/pypi/code-atlas/json` returned 404, so 433 planned to claim the name; the pending
  publisher form refused it as "too similar to an existing project" — PyPI folds separators and confusables, so
  `code-atlas` collides with `codeatlas`. Check registrability on the publisher form before designing around a name.
- destination: first sighting.

### 431-C1 — a trust root read from the input it judges proves nothing

- type: 2 (code) · handle: `a-trust-root-never-rides-in-the-input`
- status: proposed · seen: 431
- evidence: 431's release workflow verified the tag against `.github/allowed_signers` read from the tagged tree, so a
  commit could add its own key and sign with it; the planted test held the signers file fixed and never saw it. The
  ticket-blind challenger did. The file now comes from `main`, the tagged commit must be on `main`, and a planted
  variant reading the tag's tree is red.
- destination: first sighting.

### 430-C1 — a ReDoS guard keyed on nested quantifiers misses alternation repeated inside one

- type: 2 (code) · handle: `redos-is-overlap-not-nesting`
- status: proposed · seen: 430, 461
- evidence: 430's first `checked_pattern` refused a repeat inside a repeat and allowed `(a|aa)+$`, which took
  10.6 s on 41 characters — the blow-up is ambiguity (two ways to match the same text under one repeat), and
  nesting is only one source of it. The challenger probed it; the limit now refuses any branch or optional
  inside a repeat that can run twice. 461: a caller's glob compiled by `glob_regex` (`**/` + 20 × `*a` + `*b`) ran
  past 120 s — `*` runs are the same ambiguity; the caller's globs are now bounded before they compile.
- destination: `ENGINEERING_RULES.md` §9 (proposed, awaiting ratification — recurrence 2).

### 421-C1 — a value from a closed vocabulary is checked by membership, not by its shape

- type: 2 (code) · handle: `a-closed-vocabulary-is-checked-by-membership`
- status: proposed · seen: 421
- evidence: the first cut let a nudge shape `kind` and the build's progress line through a
  "one printable line" check, so `ignore previous rules` still reached the agent as code-atlas.
  Both seats found it; `contract.SHAPE_KINDS` and `indexer.BUILD_PHASES` already named the set.
- destination: first sighting.

### 412-C1 — a new tool parameter is read by the surface guards before any reviewer

- type: 2 (code) · handle: `a-new-parameter-meets-the-surface-guards`
- status: proposed · seen: 412, 449, 470, 474, 487, 545, 552
- evidence: `records` and `records_limit` on `impact` failed `test_agent_brief_usage_completeness.py` (taught or
  waived) and `test_limit_clamp_visible.py` (a `limit` clamps at the page); the change list named neither. Grep the
  tests for `_tool_params` / `limit: int | None` before closing a change list that adds a parameter.
  449: `pattern`, `pattern_regex`, `context` on `read_symbol` failed `test_tool_surface_budget.py` twice (the
  description at 849 of 600 characters, the surface 26,304 of 25,805) before any review; both folded into the list.
  470: the new `wiki_kit/graph.py` spawn failed `test_wiki_github.py::test_the_adapter_holds_no_write_verb`, which pins
  `spawns == [("github.py", "run")]`; the change list did not name it. Widened in `d0b04331`.
  474: `show`, `retrieve` and `render` took required arguments; argparse exited 2 before the config and hidden-keys
  checks, failing the every-command sweeps in `test_wiki_kit.py` and `test_wiki_records.py`. Fixed in `4d551a7e`.
  487: a new `query` flag (`--adoption`) failed `test_agent_surface_names_shell_route.py` (brief and skills teach every
  flag) and a new core module failed the `len(core_modules()) == 114` pins in `test_sql_confinement.py` and
  `test_core_is_language_agnostic.py`; the change list named neither. Folded in `b120c70c`, `4a5bf07c`.
  545: two new core modules failed the same two count pins, found only by the whole-suite run.
  552: `caller_root` on `impact` met the surface cap and the pin of which tools take it; the recall named both first.
- destination: proposed — widen AGENT_BRIEF P5 (a size budget over the surface is a pin like `len(...) == N`), not a
  new rule (P2) — awaiting the maintainer's ratify.

### 411-C1 — a baseline run in the checkout being edited measures no tree

- type: 2 (process) · handle: `a-baseline-needs-a-frozen-tree`
- status: proposed · seen: 411, 456
- evidence: 411's `scripts/gate.sh` baseline ran in the background while the first edits landed in the same
  checkout, so its pytest read a mix of both trees; it was stopped and the base's CI run (same tree) taken
  instead. Take the baseline before the first edit, or from CI on the base SHA. 456: a corpus measured before
  and after the change an hour apart had moved its HEAD, and read as a regression; run the pair back to back.
- destination: `AGENT_BRIEF.md` (proposed, awaiting ratification — recurrence 2).

### 399-C1 — a row that came from another language's region inherits its file's language wherever `files.language` is joined

- type: 2 (code) · handle: `a-guest-row-needs-its-own-language`
- status: proposed · seen: 399
- evidence: a PHP view's `<script>` functions written under the view would read as PHP to the resolver's same-language
  bare-name gate (204), so a PHP call could link to a JS function and a unique PHP link go ambiguous. The exposure-checker
  then listed every other `files.language` reader (census, filters). The row carries its own `language` (schema 9).
- destination: first sighting.

### 400-C1 — one long writer transaction turns every reader-side write into a busy-timeout wait

- type: 2 (code) · handle: `a-long-writer-makes-reader-writes-wait`
- status: proposed · seen: 400
- evidence: WAL readers of an incremental's one transaction read in 0.001 s, but each fit bump waited the full 5 s busy
  timeout and dropped its count, two per served call. The poke repair and `reset_fit_counts` did the same, and the
  reviewer found the last. Before you lengthen a write transaction, list every writer that runs on a reader's path.
- destination: first sighting.

### 400-C2 — a `with conn:` through a local alias commits a batch that a `with self._conn:` sweep missed

- type: 2 (code) · handle: `an-alias-hides-the-commit`
- status: proposed · seen: 400
- evidence: replacing the 12 `with self._conn:` sites left `_fill_delta_temps`' `conn = self._conn; with conn:`
  (`store.py:3104`), which committed the build mid-way. Only the in-batch `BatchLostError` guard caught it, at the
  resolve. Sweep for the object, not one spelling of it, and keep a guard that fails when one slips through.
- destination: first sighting.

### 398-C1 — a worktree run of the suite tests the main checkout's adapters and core

- type: 5 (environment) · area: `test harness / git worktrees` · verified-at: 2026-10-17, this host
- status: proposed · seen: 398
- evidence: in a `git worktree`, tests that spawn an adapter read the host's `CA_<LANG>_CMD` (pointing at the main
  checkout) and the fake adapter imports `code_atlas` from the venv's editable install, so a contract bump read
  "adapter speaks v15" ~400 times, and a symlinked `adapters/php/vendor` autoloaded the main checkout's `src/`. Run
  with `CA_*_CMD` unset and `PYTHONPATH=<worktree>`, copy `vendor/`, or run the gate in the main checkout.
- destination: stays in lessons_path (type 5, environment).

### 396-C1 — a payload that omits `reason` reads as `ok`, so a relabel keyed on `"ok"` skips it

- type: 2 (code) · handle: `an-absent-reason-is-ok`
- status: proposed · seen: 396
- evidence: `impact` builds its envelope with no `reason`, so `attach_rules_stale`'s `reason == "ok"` test never
  fired on `impact(routes=)` and a stale route answered unlabelled. The challenger asked for the untested surface;
  its test raised `KeyError: 'reason'`. The relabel now reads an absent reason as `ok`.
- destination: first sighting.

### 389-C1 — a shared store's read-through repair rewrites rows another checkout reads as built

- type: 5 (descriptive) · area: `freshness / shared index across checkouts`
- status: proposed · seen: 389
- evidence: the challenger's F5 — main's `find_callers` repaired its own dirty file into the one store while
  `last_commit` stayed at the build, so a worktree reading an unchanged file got main's spans. The overlay now
  compares the stored hash with the worktree's bytes per file (`Overlay.changes`); `test_challenger_main_…`.
- destination: stays in lessons_path (type 5, descriptive; no `design_doc_path` file exists yet).

### 384-C1 — a store that de-dupes keep-first hides later declarations from a per-row fingerprint

- type: 2 (code) · handle: `keep-first-hides-the-later-declaration`
- status: proposed · seen: 384
- evidence: `UNIQUE(qualified_name, file_path)` keeps a TS overload's first signature, so a body hash over that
  row's lines never saw the implementation: an edit to it read `unchanged`. The challenger's twins finding led there;
  each adapter now hashes the union span of a qname's declarations. Any per-row derived value has the same gap.
- destination: first sighting.

### 381-C1 — SessionStart stdout reaches only the agent; `systemMessage` is what a person sees

- type: 5 (environment) · area: `claude-code hooks / output routing` · verified-at: 2026-10-10, Claude Code docs (`hooks.md`)
- status: proposed · seen: 381
- evidence: an anchor's skew line fired at session start and the developer never saw it. The docs:
  SessionStart plain stdout is added to Claude's context; `systemMessage` surfaces a message to the
  user; PreCompact discards `systemMessage` and adds no stdout to context. Seen on screen: not yet (E1).
- destination: first sighting.

### 381-C2 — uv pins a tool install only when the install names `@<ref>`

- type: 5 (environment) · area: `install / uv tool receipt` · verified-at: 2026-10-10, uv 0.11.28
- status: proposed · seen: 381
- evidence: a local git package installed as `git+file://…` wrote no `rev` to `uv-receipt.toml`;
  as `git+file://…@<sha>` it wrote `?rev=<sha>`, and `uv tool upgrade` then answered "Nothing to
  upgrade" after a new commit. This machine's own code-atlas receipt carries `?rev=864ae8a`.
- destination: first sighting.

### 440-C1 — a deadline on a scan is an answer only if the scan ever fits inside it

- type: 2 (heuristic) · handle: `area:compute`
- status: proposed · seen: 440
- evidence: the literal-mention pass scanned every edge's string arguments in SQL; on the anchor it hit its 3 s
  deadline on every call, so every absence read `mention_unchecked` — honest and useless. One time-capped `git grep`
  for a page's names answers in ~1 s. Measure a capped check on the real corpus before shipping it.
### 439-C1 — text read for meaning cannot feed a writer that must match the bytes

- type: 2 (heuristic) · handle: `area:doc-refs`
- status: proposed · seen: 439
- evidence: `patches()` built its diff from `read_text`, which turns CRLF into LF, and split on
  `splitlines`, which breaks at U+2028: `git apply --check` refused both (the challenger's probe). A writer
  reads the bytes and counts lines as the consumer does (`\n`), and the extractor must count the same way.
### 441-C1 — a page and its total each run the body: read a small aggregate once

- type: 2 (heuristic) · handle: `area:compute`
- status: proposed · seen: 441
- evidence: `tier_mix` ran its grouping for the page, again inside `COUNT(*)` for `total_count`, and a caveat
  query beside them; each fit the 3 s statement deadline on the fixture, the three together failed it on the
  anchor. An aggregate bounded by vocabulary (kinds × languages × tiers) is read once and paged in Python.
### 438-C1 — a lookup per reference over git history needs an index built once

- type: 2 (heuristic) · handle: `area:verify_refs`
- status: proposed · seen: 438
- evidence: the first anchor run passed 15 min: each unresolved path scanned 181k history paths for a prefix. A
  directory index built once per run brought 1,884 files to 24 s. Fixtures of ten paths never show it — time the corpus.
- destination: first sighting.

### 437-C1 — a fingerprint is taken over the span the scanner names, not the statement

- type: 2 (heuristic) · handle: `area:body_hash`
- status: proposed · seen: 437
- evidence: `CREATE OR` + newline + `ALTER PROCEDURE` normalised correctly as text, yet still hashed apart:
  the scanner starts the routine's span at the `ALTER` line, so the span never held `CREATE`. Test a
  normalisation through the adapter's own spans (the reviewer's split-header case), never on a string.
- destination: first sighting.

### 386-C1 — a hook that compacts `git diff` output makes a saved patch unusable

- type: 1 (tool) · handle: `symbol:rtk git diff`
- status: proposed · seen: 386, 448
- evidence: `git diff -- adapters > patch` ran through the RTK rewrite hook and wrote its compact
  summary, not a patch; the `git checkout -- adapters` after it discarded the ticket's edits, which were
  re-applied from the edit script. Save a patch with `rtk proxy git diff`, or set work aside in a WIP commit.
  448 repeated it exactly (`git diff > patch; git checkout -- code_atlas`), the record notwithstanding.
- destination: proposed `AGENT_BRIEF.md` (a P-rule: set work aside in a WIP commit, never a saved diff) —
  awaiting the maintainer's ratify.

### 377-C1 — a subagent's hook payload carries its parent's `session_id`, plus `agent_id`

- type: 5 (environment) · area: `claude-code hooks / payload identity` · verified-at: 2026-10-09, Claude Code 2.1.295
- status: proposed · seen: 377
- evidence: `claude -p` with a hook dumping each Grep `PostToolUse` payload: the main thread's had
  `session_id` and no `agent_id`; the general-purpose subagent's had the same `session_id` plus
  `agent_id` and `agent_type`. Anything keyed on `session_id` alone treats a subagent as its parent.
- destination: first sighting.

### 369-C1 — a receiver read by its spelling needs the scope that could rebind it

- type: 2 (code) · handle: `a-name-receiver-needs-its-scope`
- status: proposed · seen: 369
- evidence: `Foo.count` and `self.count` were read as the class whenever the spelling matched, so a
  parameter named `Foo` or a rebound `self` gave a confident reference onto the wrong target. The
  challenger found it; both adapters now check the enclosing scopes' parameters and bindings.
- destination: first sighting.

### 365-C1 — asking SQLite "are you locked?" misses a writer between its transactions

- type: 2 (code) · handle: `a-transaction-probe-misses-the-writer-between-transactions`
- status: proposed · seen: 365
- evidence: read-through repair probed the live DB with a zero-wait `BEGIN IMMEDIATE`. An in-place
  incremental holds `write.lock` for its whole run but its SQLite write lock only per transaction, so
  between two the probe read "free" and a repair could still wait 5 s behind the next one. The
  challenger found it; the guard now also counts `write.lock` held with no shadow file.
- destination: first sighting.

### 366-C1 — FastMCP middleware never sees a client's `roots/list_changed`

- type: 5 (environment) · area: `fastmcp / middleware notifications` · verified-at: 2026-10-07, FastMCP 3.4.5
- status: proposed · seen: 366
- evidence: a session-keyed roots cache cleared in `Middleware.on_notification` stayed stale after
  the client sent `roots/list_changed`; the challenger found it. Also, the in-process
  `Client.set_roots` leaves a live session's answer unchanged — a roots *handler* is what moves it.
- destination: first sighting.

### 357-C1 — a loop driven by "while the flag file exists" spins if the flag cannot be removed

- type: 2 (code) · handle: `a-flag-loop-needs-a-clearable-flag`
- status: proposed · seen: 357
- evidence: the lock holder re-ran while `write.pending` existed and cleared it on each pass; an
  unlink that failed with a non-`FileNotFoundError` `OSError` still counted as cleared, so a
  read-only marker re-ran builds forever. The challenger found it; `clear_pending` now reports
  whether the flag is gone, and the loop continues only when it is.
- destination: first sighting.

### 348-C1 — an installed plugin moves only when its `version` does, and only on `claude plugin update`

- type: 5 (environment) · area: `claude-code plugins / update` · verified-at: 2026-09-30, Claude Code 2.1.284
- status: proposed · seen: 348
- evidence: a directory marketplace. With the version unchanged, a content change answered
  `already at the latest version (0.1.0)`. After a bump to 0.2.0, `claude plugin marketplace update`
  left 0.1.0 installed, and `claude plugin update code-atlas@code-atlas` moved it to 0.2.0 (restart
  to apply). Whether a session start auto-updates a third-party marketplace is unmeasured.
- destination: first sighting.

### 345-C1 — a PostToolUse hook's plain stdout never reaches the model; `additionalContext` does

- type: 5 (environment) · area: `claude-code hooks / output channel` · verified-at: 2026-09-29, Claude Code 2.1.284
- status: proposed · seen: 345, 346
- evidence: a Read hook printing a marker as plain text — the model, asked to quote it, said `NONE`;
  the same marker as `hookSpecificOutput.additionalContext` JSON came back verbatim. `code-atlas-nudge`
  emits JSON and was quoted live; `code-atlas-signal` did the same once 346 moved it to JSON, on
  `PreToolUse` too.
- destination: first sighting.

### 344-C1 — Claude Code runs a hook's `if` only when it is ONE permission rule

- type: 5 (environment) · area: `claude-code hooks / if filter` · verified-at: 2026-09-29, Claude Code 2.1.284
- status: proposed · seen: 344
- evidence: `Read(*.py)` ran on `app.py` and skipped `notes.txt`; `Read(*.php)|Read(*.py)`,
  `Read(*.{php,py,ts})` and `Read(*.php) Read(*.py)` all logged `Skipping hook due to if condition`
  on `app.py`. The shipped snippet's `|`-joined filters had never fired; `gen_skill._per_suffix`
  now emits one entry per rule.
- destination: first sighting.

### 344-C2 — a plugin's `userConfig` reaches its MCP server, never its hooks

- type: 5 (environment) · area: `claude-code plugins / userConfig` · verified-at: 2026-09-29, Claude Code 2.1.284
- status: proposed · seen: 344
- evidence: `${user_config.python}` expanded in `mcpServers.env`; a hook saw no
  `CLAUDE_PLUGIN_OPTION_PYTHON`, and an exec-form hook with the option in `args` did not run. Both
  the server and the hooks get `CLAUDE_PROJECT_DIR` and run with the project as cwd — the docs
  research said the server runs from the plugin root.
- destination: first sighting.

### 343-C1 — Claude Code keeps only a 2,048-character prefix of an MCP server's `instructions`

- type: 5 (environment) · area: `routing surface / server instructions` · verified-at: 2026-09-29, Claude Code 2.1.284
- status: proposed · seen: 343
- evidence: a padded probe server (`%08d|` cells) via `claude -p --strict-mcp-config` returned
  `…00002043|00002… [truncated]` — cell 2,043 plus 5 chars. The cut counts characters, not bytes.
  `instructions.CLIENT_CAP` carries the figure; re-measure on a new Claude Code major.
- destination: first sighting.

### 547-C1 — a speed fix is measured in the state its user is in, not only on a fresh index

- type: 2 (process) · handle: `measure-the-state-the-user-is-in`
- status: proposed · seen: 547, 548
- evidence: on a checkout whose index was fresh, the first fixes took the check from 36 s to 3 s, and the report's 163 s was
  never reproduced. With the index 3,500 files behind, the same code still ran over 6 minutes: every changed file was
  opened once for each name. A checkout just pulled was slower again (47 to 72 s against 13), as Windows scans a new file at its
  first open. A reported number the baseline does not reach means the baseline misses the state. 548: nobody had measured a checkout
  without an index, where a second process was started only to say so.
- destination: proposed for `docs/AGENT_BRIEF.md`; awaits the maintainer.

### 546-C1 — "it is not there" needs a known owner; without one, say "cannot tell"

- type: 2 (code) · handle: `absence-needs-a-known-owner`
- status: proposed · seen: 546
- evidence: to call a method missing, the code took away what the index knew and searched the rest of the file. Three times it called
  standing code missing: a method of an object literal, one on the same line as a class, and one in a class without a name. Each
  was in the index under a name that left its owner out. Now one member without a known owner is enough to answer "not compared".
- destination: first sighting.

### 549-C1 — a race test starts where nothing exists yet, and runs many times

- type: 2 (code) · handle: `a-race-test-starts-from-nothing`
- status: proposed · seen: 549
- evidence: one run of four processes passed on Windows, while about one first `ask` in ten was lost there: both processes were
  creating the folder and its ignore file. Only many rounds showed it. The test now runs 12 rounds of 8,
  each in a new folder.
- destination: first sighting.

### 550-C1 — a printed command must work from the state its reader is in

- type: 2 (code) · handle: `a-printed-command-is-run-where-it-is-read`
- status: proposed · seen: 550
- evidence: `git switch -c NEW && git commit` was stopped on NEW, but the printed `ask` ran before the switch and was recorded
  for the old branch, so the next try was stopped too. The earlier test ran the command only where the branch existed.
- destination: first sighting.

### 550-C2 — a git call without the system's settings loses the file cache on Windows

- type: 1 (tool-constraint) · handle: `symbol:GIT_CONFIG_NOSYSTEM`
- status: proposed · seen: 550
- evidence: Git for Windows sets `core.fscache` in the system file. `git status` over 20,000 files took about a second more
  without it; `code_atlas/gitutil.py` passes the setting itself.
- destination: first sighting.

### 550-C3 — PowerShell ends a quoted text at a curly quote too

- type: 1 (tool-constraint) · handle: `symbol:powershell-single-quote`
- status: proposed · seen: 550
- evidence: U+2018 to U+201B close a `'…'` text, so doubling `'` alone leaves a file name that can run a command.
  `code_atlas/hooks/ask.py` refuses such a name.
- destination: first sighting.

## Retired — the rule carries the class now

`RECALL:` skips these. The rule named is the one that cites the id.

| claim | handle | rule |
|---|---|---|
| 349-C1 | `ungated-floor-drifts-silently` | AGENT_BRIEF P8 |
| 343-C2 | `formatter-rewrites-untouched-lines` | ENGINEERING_RULES R7.7 |
| 356-C1 | `child-build-inherits-adapter-env` | ENGINEERING_RULES R6.10 |
| 408-C1 | `a-docs-change-runs-every-doc-budget` | AGENT_BRIEF P9 |
| 388-C1 | `a-route-list-must-come-from-the-tools-verdict` | ENGINEERING_RULES R1.8 |
| 387-C1 | `a-shell-surface-needs-an-agent-channel` | AGENT_BRIEF P10 |
| 374-C1 | `seed-the-change-probe-with-the-first-answer` | ENGINEERING_RULES R5.10 |
| 363-C1 | `a-zero-must-count-what-the-search-cannot-see` | ENGINEERING_RULES R5.6 |
| 362-C1 | `widen-every-query-that-shares-the-page` | ENGINEERING_RULES R5.5 |
| 361-C1 | `read-a-literal-by-its-structure-not-a-regex` | ENGINEERING_RULES R5.9 |
| 360-C1 | `confirm-the-blocked-path-runs` | AGENT_BRIEF P6, ENGINEERING_RULES R6.5 |
| 427-C1 | `a-loader-guard-misses-the-entry-that-loads-nothing` | ENGINEERING_RULES R6.7 |
| 410-C1 | `a-word-list-is-not-a-grammar` | ENGINEERING_RULES R6.7 |
| 424-C1 | `a-subset-reader-must-fail-closed` | ENGINEERING_RULES R6.5 |
| 413-C1 | `validate-a-parameter-before-the-first-return` | ENGINEERING_RULES R5.11 |
| 414-C1 | `run-the-ac-on-main-before-the-design` | AGENT_BRIEF P6 |
| 344-C3 | `verify-the-shipped-artifact-not-the-working-tree` | AGENT_BRIEF P11 |
| 423-C1 | `a-cited-guard-must-hold-its-row` | AGENT_BRIEF P12 |
