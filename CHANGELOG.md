# Changelog

One entry per release, newest first. Each heading names the release, its date, and the contract and
schema versions it ships. `tests/test_release_discipline.py` reads the top heading. A change to
`CONTRACT_VERSION` or `SCHEMA_VERSION` therefore needs a new release, and the first test run says so.

Each entry flags the two costs an upgrade can carry:

- **Full rebuild required.** The index's contract or schema moved. Run `code-atlas-build --full`.
  Until then `get_index_status` leads with `rebuild required`.
- **Adapter checkout must be updated.** The adapters speak the new contract. Pull the checkout that
  `CA_<LANG>_CMD` points into, and reinstall its dependencies. An older adapter fails the handshake.

How to upgrade each install route is in the README, under *Upgrading*.

## 0.17.1 — 2027-01-01 · contract 22 · schema 9

The contract, the schema and the adapters did not change: no rebuild and no new adapter checkout is needed.

- **Wiki kit: `ask` about a table, an SQL object or a plain word answers in about three seconds or less** — in a made-up repo of
  20,000 files, 3,418 of them SQL (33 MB, one file of 8.6 MB), on Windows. Without an index: a table 21.7 s before, 0.9 s now; a plain
  word 23.7 s, now 0.9 s; `--before` without a place that exists 28.7 s, now 1.1 s. With an index: 3.2 s, now 0.8 s; 136 s, now 2.7 s;
  150 s, now 3.2 s. The rest of a file was copied for every definition in it, SQL files were opened one by one and searched twice,
  and a file outside the index was parsed whole for every word it mentions. The answers are the same (555).
  These times leave out the start of the command, about 0.7 s before and after; a larger repo or a busy machine takes longer.
- **Wiki kit: `ask` waits about 2 s, no longer 5 to 15 s, for a record that another program holds** — and then says `This ask was not
  recorded: <reason>`. In a small repo an `ask` took 5.9 s before and takes 2.8 s now while another program writes the record, and 15.2 s
  before and 2.2 s now while it holds the whole file (556).
- **`code-atlas --version` and `code-atlas-wiki --version` print the version and exit 0** — the first started the server and waited, the
  second was a usage error (557).

## 0.17.0 — 2027-01-01 · contract 22 · schema 9

The contract, the schema and the adapters did not change: no rebuild and no new adapter checkout is needed. The
new hooks come with the plugin's upgrade, or with `code-atlas-setup` run again in each repo.

- **Wiki kit: the end-of-change list** — `code-atlas-wiki rules-changed [--base REF]` names the curated lines whose code changed or
  went away since the branch started, uncommitted work included, and always exits 0. `code-atlas-setup --curated-list` prints it
  before each push. It is off by default and never stops a push (543). It also names the lines whose methods, fields, tables or SQL
  objects the change names in another file, lists the new files, and prints every name it looked for with `--names` (553).
- **Wiki kit: ask before a change** — `code-atlas-wiki ask --question N --before TEXT TARGET...` shows the curated lines on the code of
  a change only after the author said what they would do without them, and records what was shown in `.code-atlas/asks.db`, on
  this machine only. `--export` prints the record. `code-atlas-setup --curated-lines ask` stops the other tools from showing
  curated lines; the default is as before (549).
- **Wiki kit: hooks that remind an agent to ask** — in a repo whose `wiki/domains.json` has an `ask` part, Claude Code looks before an
  edit, a commit and a pull request whether the curated wiki was asked for this work. `code-atlas-setup --ask-guard
  off|nudge|refuse`: the default tells the agent and stops nothing; `refuse` stops the change, twice at most. Other repos see
  nothing. Setting `skip_branches` names branches where nobody has to ask (550).
- **Wiki kit: the pull request section** — `code-atlas-wiki feedback` prints `## Wiki feedback & improve` from the record: whether the
  wiki was asked, the question and the lines shown. What was used, wrong or missing stays for the author (551).
- **`impact` takes `caller_root`** — the curated lines beside its answer come from the worktree this call names. The radius stays the
  one of the index (552).
- **Curated lines carry their state everywhere** — `before-change`, `brief --on` and the field `curated` of `impact`,
  `read_symbol` and `find_references` now say which lines have code that changed, is gone, was not found or was not compared,
  as `rules --on` does. Before, a line read the same after its code changed (546).
- **`code-atlas query` starts about five times faster in the modes that ask no MCP tool**
  (`--snapshot-symbols`, `--changed-since`, `--linked-files`, `--table-uses`, `--curated-code`,
  `--verify-refs`, `--refs-diff`, `--undocumented`, `--adoption`): they no longer load the MCP server
  library. Answers are unchanged (545).
- **`code-atlas-wiki rules-check`, `rules --on` and `rules-changed` are much faster on a large
  checkout**, most of all on Windows and with an index some commits behind: a committed file is searched in git's own
  store, any other is opened once, and git is asked for many objects at a time. Without an index no second process is
  started (548). Answers are
  unchanged, but for these: an SQL object is now found also in an edit that the old search did not see (`skip-worktree`,
  `assume-unchanged`, a filtered file, a root below the top of the repository). An edit that `git status` does not see
  either can be missed: one that kept the size and the time of the file, one behind a filter since removed, or a
  `git replace` (547).

## 0.16.0 — 2026-12-31 · contract 22 · schema 9

The contract and the schema did not change. **Adapter checkout must be updated**, and one `code-atlas-build --full` gives the
new rows of 539; without it the old index still answers.

- **A briefing's tables come from what the person named** — tables and views given with `--on`, then those in the title,
  then those a given SQL object writes and reads, then past changes' (537).
- **`code-atlas query --table-uses NAME`** — for a table, each object that writes it, once, with the file that runs; for
  a trigger or procedure, the tables it writes and reads (537).
- **Briefing: five small faults** — the page names every code folder to Grep and every SQL object in the title; tickets
  with no description share one line; two first pages at once no longer fail on Windows; `brief-build` prints each step (538).
- **A trigger, procedure, function or view made by `EXEC('CREATE …')` is in the index**, with what it reads, writes and calls.
  A text joined with `+` or held in a variable is still not read, and its file says so. `AFTER INSERT AS` in a trigger's
  header is no longer a write to a table `AS` (539).
- **Wiki kit: read a curated wiki** — `code-atlas-wiki rules` lists the domains, topics and lines of product rules that people
  wrote in `wiki/domains/`, or the lines that hold given words. It needs no `wiki.config.json`, tracker or index. A purge no
  longer rewrites files there (540).
- **Wiki kit: check a curated wiki** — `code-atlas-wiki rules-check` exits 14 for a line that breaks the format or stands on code
  that does not exist, and warns when the method, SQL object or text behind a line changed. `--stamp=ID,...` renews the
  fingerprints of the named lines only. `rules` marks changed methods and SQL objects too (541).
- **Wiki kit: curated lines beside the code** — `code-atlas-wiki rules --on TARGET` shows the lines on a file, method, symbol,
  SQL object or table. `before-change`, `brief --on` and the tools `impact`, `read_symbol` and `find_references` (field
  `curated`) show the count, the ids and the first lines, with no `wiki.config.json` needed. Without a curated line on the
  code, every answer is as before (542).

## 0.15.1 — 2026-12-30 · contract 22 · schema 9

**0.15.0 was never released**: its tag has no signature, so the release workflow refused it. This is the same code (536).

**Full rebuild required.** Contract 22: run `code-atlas-build --full` once. **Adapter checkout must be updated.**

- **Wiki kit: a Jira harvest no longer stops on an image caption** — the adapter reads every node type of
  Atlassian's published schema: captions, cards, layouts, block tasks, placeholders, app and synced blocks.
  `harvest` says how many blocks it read in part. One run now names every node type it does not know, with its
  count and tickets, and a hidden ticket neither stops the harvest nor is named (519).
- **`find_references` finds column readers in joined and nested host SQL** — a PHP, TS or Python string is read
  whole: every FROM and JOIN source, subqueries included. A column links only through a name that one table in the
  string goes by. **Full rebuild required** and **adapter checkout must be updated** to get these rows (520).
- **A column answer names what it leaves out** — `column_reads_unknown_files` lists the files and lines that read
  the table and name no column, now including reads that only spell the table. Without `kinds`,
  `readers_left_out` says that readers are not listed and how to ask for them (520).
- **A method of the same name in a test no longer unlinks production callers** — the links stay `HEURISTIC`.
  `unresolved_receivers` also counts a call on what another method returns, and an incremental build agrees with a
  full one when a rival method comes or goes. **Full rebuild required** to get the links back (521).
- **A table or view read without its schema links when exactly one schema has it** — in host SQL and in `.sql` files,
  whatever its case. A name two schemas hold, another schema's or another database's stays unlinked and counted. A
  CTE before an `UPDATE` and a `DELETE`'s alias are no longer read as tables. **Full rebuild required** and
  **adapter checkout must be updated** (522).
- **A host SQL string that opens with `WITH`, `DECLARE` or `SET` is read** — every statement after it, each CTE's own
  query and a cursor's, in PHP, TypeScript and Python. A CTE's name is no table. **Full rebuild required** and
  **adapter checkout must be updated** (523).
- **A table named by a class constant or a static property is read in PHP** — in a `keyed_calls` rule's argument and
  in joined SQL, when the same file settles the value. A query joined from several literals is read whole.
  **Contract 22**: `arg_strings` also holds a constant's value. **Full rebuild required** and **adapter checkout
  must be updated** (524).
- **`find_references` and `find_callers` name the SQL they could not read** — on a table, `unlinked_reads_files` and
  `unlinked_writes_files`; on a table or a column, `joined_sql_files` (joined with unknown text) and
  `unknown_table_files` (table named by a value); on a procedure, `unknown_procedure_files`. PHP (525).
- **A column named without an alias inside a subquery is linked** — in `APPLY`, `EXISTS`, `IN` or a derived table,
  when that query reads one table and the table has the column; in `.sql` files and in PHP, TypeScript and Python
  strings. A `*` in a subquery no longer hides the outer query's columns. **Full rebuild required** and
  **adapter checkout must be updated** (526).
- **`find_callers` follows callers through a parent class, interface or trait** — asked for an overriding method, it
  also lists the callers of the parent's method, each marked `through_parent`, at any depth. `through_parent_count`
  says how many. No rebuild needed (527).
- **`find_callers(end_points=true)` returns only the end points** — actions, API methods, pages and scripts, at any
  depth, each with its path. The new `end_points` setting names them by pattern. The answer also says where the
  walk stopped at an unsure link. No rebuild needed (528).
- **Wiki kit: the page of a ticket briefing** — what earlier tickets left on record for a title, file, method or
  table, set up by the new `briefing` section (config version 3). (529)
- **Two wiki commands: `brief-build` and `brief`.** The first gathers the data from git, the repo's records and an exported
  list of pull requests; the second prints the page. A hidden ticket reaches neither. New exit code 13 (530).
- **`brief-measure --at COMMIT` counts how often a briefing names what later fixes changed**, for two fixed halves of
  the tickets: tune on one, report the other. It does not say whether a briefing makes a fix better (531).
- **`brief --on` chooses past tickets by the code they changed**: same method, table or SQL object first, then same file,
  newest first; each line says which. The title is optional. A page with nothing on record says so first (532).
- **A briefing leaves out past tickets that share only words**, and says which file the others changed. SQL objects need a
  link to the title or a file, and the best files of each search stay (533).
- **`code-atlas-query --linked-files PATH`** lists the files one link away, either way. A briefing uses it to show more files
  beside those it names (534).
- **A briefing says who confirmed each fact, or "not known"**: read from the record with the new `confirmed_field`, the
  `pattern` of a `confirmed_by` row, or the `by` group of `fact_row`. It no longer guesses "developer only" (535).

## 0.14.0 — 2026-12-26 · contract 21 · schema 9

No contract or schema change. **Full rebuild required** (`code-atlas-build --full`, once): it puts the facts of
502, 503, 511 and 517 into an existing index. **Adapter checkout must be updated** for the Python and Jinja rows.
On Windows, stop every code-atlas server before you upgrade.

- **Wiki kit: harvest only some epics and tickets** — `tracker.scope` in `wiki.config.json` (Jira, config
  `schema_version` 2). `fit` and `weekly` print the scope; a config without one behaves as before (512).
- **Wiki kit: store no ticket text** — `"redaction": {"mode": "code-only"}` keeps each ticket's id, state, dates,
  links and the code it names, and refuses extraction. In every mode, errors name a field, never its value (513).
- **Wiki kit: redact ticket text** — `"redaction": {"mode": "redact"}` replaces credentials, emails, phones, birth
  dates, addresses, names it can find, your `patterns` and the terms in a private `terms_file` before anything is
  written. It lowers the risk and does not guarantee removal; `code-only` stores nothing (514).
- **`DELETE` links like `INSERT` and `UPDATE`** — a bare or differently cased table name reaches its one table,
  from SQL and from a `keyed_calls` rule (517).
- **A rule's write names its place** — `find_references` gives the call's `file` and `line` on a rule's `WRITES`
  or `DELETES` row, and `include_source` quotes it (517).
- **`code-atlas-build` exits 0 when only the rules changed**, not 3 (517).
- **Wiki kit on Windows** — it reads the graph and prints in UTF-8 whatever the console's code page; before,
  `anchor` and every other command that asks the graph crashed there (516).
- **Wiki skills: scope, redaction and the records step** — `/wiki-init` changes an existing config and connects the
  tickets to the code tools; `/wiki` says what a scoped, `code-only` or redacted wiki can answer (515).
- **Fewer wrong callers** — a call that more than 64 subtypes could answer (`parent::setUp()` on an unindexed
  test base) is no longer linked to all of them; `find_callers` on such a method answers
  `relationship_not_modelled`. An index with many test classes shrinks after a full rebuild (511).
- **Python: `mod.f()` links** — a call through an imported module (`from pkg import mod`, `import pkg.mod
  as m`) is a `RESOLVED` edge to `pkg.mod.f` (502).
- **Tool surface: `find_implementations`** — lists the classes that satisfy a `typing.Protocol` without
  naming it, after the declared ones, marked `structural: true` at `HEURISTIC` (503).
- **Tool surface: `search_symbol`** — a miss on a behind index reads the changed files (up to 25, never
  stored) before it answers; `drifted_files_unread` counts what it could not read. Such a miss now
  takes seconds, not milliseconds, when the files are large (501).
- **Tool surface: a miss in a repo with linked worktrees** — when the client names no checkout, a miss
  answers `caller_checkout_unknown`, not `no_such_symbol` / `no_matches`. Every such miss, and an empty
  `search_symbol`, names `caller_root` as the call that reads the caller's worktree (500).
- **Tool surface: parameter names** — `name` or `symbol` for `qname`, and `file` for `path`, answer with a
  `parameter_note`; any other unknown name is refused, naming the right one (490).
- **Every standard and verbose answer names its server build** (489).
- **`code-atlas query --changed-since` judges a whole diff** when no `--qname` or `--path` is given: every changed
  symbol, its callers outside the diff (`--snapshot-symbols --with-callers`), then one line with
  the candidate tests and the doc references left stale (492–494).
- **`code-atlas query --adoption`** — a local meter of which tool is called, never sent anywhere;
  `CA_ADOPTION_METER=false` stops it (487).
- **Faster incrementals** — a resolve reads only the rows it could link (496), and a dependent is re-parsed
  only when what it links to can move (498).
- **The grep guard's refusal names the call that lifts it** (491).
- **Windows: the session-start refresh runs again** — it is started without a console (#231).
- **Adapter: Jinja** — indexes `.j2` / `.jinja` / `.jinja2` templates: a block is a `Method`, a macro a
  `Function`, `extends` links file to file so `find_implementations` and `read_symbol` show a block's
  overrides, and `<script>` bodies are indexed as JavaScript. Set `CA_JINJA_CMD` (504).
- **Tool surface: `verify_refs`** — gains the `runtime` state (a dotted `gone` name the code holds
  whole in quotes), the `history` row class (a name on a checked `- [x]` task line, reported, never
  counted) and an `offset` parameter that pages the rows (505).

## 0.13.0 — 2026-12-06 · contract 21 · schema 9

A domain wiki grown from a repo's ticket tracker, cited and checked against the code-atlas graph. No
rebuild is forced and no adapter checkout needs updating: contract and schema are unchanged.

- **The wiki kit** — the `code-atlas-wiki` CLI and the `wiki_kit/` package (outside `code_atlas/`), with
  five plugin skills: `/wiki`, `/wiki-init`, `/wiki-extract`, `/wiki-compile`, `/wiki-lint`. Tracker
  adapters read GitHub and Jira, read-only (`harvest`). `anchor` ties each ticket to commits, files,
  symbols and tables and gives it a trust tier A–D; `records` exports them behind an exclusion gate.
  `stale`, `lint` and `capabilities.toml` keep the wiki true; `show`, `retrieve` and `render` read it
  back at no token cost, `before-change` and `check-answer` serve an agent at work, and `fit` and
  `weekly` report on it. Standard: `docs/wiki-standard/README.md` (466–477).
  Proven on synthetic fixtures; a real-repo pilot follows.

- **Upgrading with `CA_TOOLS` set serves no new tool** — the allow-list is exact, so a list written for
  0.10 never received `compute` or `verify_refs`. `get_index_status` now names what the list cuts in
  `tools_not_served` (with a hint), on every level; the session-start line adds `hidden by CA_TOOLS`;
  the skill tells the agent to say so rather than fall back to grep. Unset `CA_TOOLS`, or add the
  names (464).

## 0.12.0 — 2026-11-28 · contract 21 · schema 9

Docs that stay true: `verify_refs` reads members on their declared type, knows paths, memory and
planned work, and answers which exports no doc names; setup can install the freshness hooks. No
rebuild is forced. **Adapter checkout must be updated** — the PHP adapter (447) and the SQL adapter
(448) changed. **Re-run `setup.py <repo> --write-agent-brief`** so the repo's brief teaches the new rows.

- The agent brief and the skill teach how to act on a `verify_refs` row — fix only `actionable`, read an
  `unknown` row's `reason` before editing, leave `weak` rows, mark planned code instead of deleting it,
  drop a marker once `planned_but_exists` — and the brief gains the occasion *editing CLAUDE.md, a skill,
  memory or a doc*. **After upgrading, re-run `setup.py <repo> --write-agent-brief`**: the brief in a
  repo's `AGENTS.md` is a copy and does not update itself (456–462).
- `code-atlas --help` (`-h`, `help`) prints usage and exits: `query` and its CI flags (`--verify-refs`,
  `--undocumented`, `--fail-on`, `--refs-diff`), the sibling commands, and that no argument starts the MCP
  server. It used to start the server and wait on stdin (462).
- The `verify_refs` tool's new `undocumented` parameter (path globs), and `code-atlas query --undocumented GLOB…
  --docs GLOB…`, list the top-level symbols there that no doc names — the other direction — less an allowlist
  file (`refs_undocumented_allow`). Public is what an adapter's modifiers say; with none, every candidate is
  public and `coverage.visibility_not_emitted` says so. `--fail-on any` makes it a CI gate (461).
- `refs_planned_markers` (`.code-atlas.toml`, e.g. `["⏳", "(planned)"]`) marks a doc line's references as
  planned: an absent target is `planned`, never actionable; a present one is `ok` (`planned_but_exists`),
  counted as `markers_to_drop` (rows in `markers_to_drop_rows`), listed by `--format md`, and
  `--fail-on planned_but_exists` fails on it. The `verify_refs` tool's `state` and `--state` accept `planned`.
  Unset, the answer is unchanged byte for byte (460).
- A link in host memory (`[t](note.md)` in `MEMORY.md`) is looked for in the memory folder first: present is
  `ok` (`exists_in_memory`), missing there and in the repo is an actionable `gone` (`missing_from_memory`)
  in the memory class. A link leaving the folder keeps the repo's rules (459).
- A name ending in a file suffix — the index's, the doc set's, or one a tracked file carries (`.wav`,
  `.j2`) — is a path: `atoms.json` is `never_existed`, no longer the member `json` of `atoms` read as
  `gone`. An `ok` symbol (`Series.json`) and an external one (`response.json`) still win (458).
- A dotted word whose head is a function or method is `unknown` (`container_is_callable`), not `gone`:
  `run.end` names a telemetry event, not a member of `Pipeline.run`. A lowercase first word matched only
  by a value's or a function's name (`tts`, `jobs`) is `weak` (`matched_by: member_name`), so never
  actionable; a package name keeps the row strong. An indexed `table.column` is `ok` (`table_column`) (457).
- `verify_refs` follows a dotted reference through a field's, property's or method's declared type:
  `Timeline.theme.vars` is `ok` (`via_declared_type`) when `theme`'s class declares `vars`. The type is
  the class the annotation's `REFERENCES` edge reaches (PHP, Python, TypeScript; SQL types nothing), so
  `X | None` works; a method only when it declares a return and takes no parameter, since its edges
  also name its parameters' types. No type, or two, is `unknown` (456).
- `code-atlas-setup --auto-rebuild` lets a session start a detached `code-atlas-build --full` when the
  contract moved or the index is `incomplete` — the old index answers until it publishes (356); one start
  per six hours and contract, a failed one named in the state line rather than retried. Off by default (455).
- `code-atlas-guard` replaces the grep nudge's hook: at `PreToolUse`, before a symbol-shaped grep
  answers, it nudges (default) or, with `code-atlas-setup --guard refuse`, denies it until code-atlas
  was asked about that name — only a name the index holds, and only on the main thread. `code-atlas-state` restates a routing reminder at every session start and
  after compaction, and starts the background refresh itself when the index is behind — the plugin no
  longer refreshes on every start (454).
- `code-atlas-setup` installs the hooks that keep the index fresh: a marked block in each git hook
  (absolute path, `core.hooksPath` honoured, never a non-shell or global hook), the Claude Code hooks in
  `.claude/settings.local.json` unless the plugin has them, and your shell's adapter commands in the user
  file. `get_index_status` ends with `unguarded: run code-atlas-setup` until it has run; a first
  `code-atlas-build` runs it, `--no-hooks` declines (453).
- Adapter commands can live in `~/.config/code-atlas/config.toml` (`[adapter_cmd]`; `$XDG_CONFIG_HOME`,
  `%APPDATA%` on Windows), read by the server, `code-atlas-refresh` and every hook, so a git hook run
  without the shell's `CA_<LANG>_CMD` still refreshes. The environment still wins; a repo's own file
  stays gated (452). A skipped refresh prints one dated line naming the hook (`--trigger`) and the
  adapter: `<UTC> code-atlas refresh skipped (post-commit): coverage_loss — lost: php`.

- `$this->model->m()` links when `$model` is untyped but its class assigns it `new Model()` in every
  write, or documents `/** @var Model */` (PHP, `HEURISTIC`); two different classes, any other write or
  a non-`null` default leave it untyped and counted in `unresolved_receivers` (447). No rebuild is
  forced: a file reads its properties when it next re-parses; `code-atlas-build --full` reads them all now.
- `exec insert_order` — from T-SQL or a PHP string — links to `dbo.Insert_Order`: a routine call that
  misses exactly links by casefold to one routine of a language whose adapter announces the new
  `case_insensitive_routines` capability (SQL); one name in two schemas stays unlinked. The build
  report and `get_index_status` count what stays unlinked in `exec_unresolved` (448). Contract
  unchanged and no rebuild forced: the next full build links them; update the SQL adapter checkout.
- `read_symbol(pattern="needle")` returns only the matching lines of a long body, numbered, with
  `context` lines around each (default 2, max 10) and overlaps merged; `pattern_matches` counts them
  all, 50 are shown (`pattern_truncated`). A literal is case-insensitive; `pattern_regex=true` takes a
  regex under the rules file's safety check. Three parameters on the tool surface (449).
- `read_symbol Child::__construct`, for a class that declares no constructor, reads its nearest
  ancestor's (`inherited_from`, `asked`); behind an unindexed ancestor it says `ancestry_unresolved`.
  `find_callers Base::__construct` lists `new Child(...)` for every heir with no constructor of its
  own, marked `via_subclass` (450). Nothing to rebuild.

## 0.11.0 — 2026-11-08 · contract 21 · schema 9

Verify & Compute: which references an agent was told still hold, and exact answers over the graph.
**Full rebuild required.** Contract 21 covers the SQL `body_hash`, a declared definition order and
the adapters' `qualified` shapes. **Adapter checkout must be updated.** Every adapter speaks 21.

- **The actionable set (443).** Each `verify_refs` row is `strong` (a path git or the tree knows, a
  path with a folder and a suffix, or an adapter-shaped symbol, written as code) or `weak`; a
  `moved` or `gone` strong row outside the archive is *actionable*, and only those drive the default
  answer, the session line and `--fail-on`. The default MCP answer is the actionable counts per class
  and up to 20 compact rows, instruction files first; `state`, `doc_class`, `strength` or `limit`
  ask for every state (`limit` alone only widens the page). Strong rows the scan could not settle are
  counted apart as `unchecked`, never ok; `--fail-on unknown` fails on them. A reference doc's weak
  rows leave the summaries unless `strength` names them.
- **`--format jsonl` and `--refs-diff` (443).** Every row, uncapped and keyed, for a private
  baseline; `--refs-diff OLD NEW` counts fixed / new / unchanged actionable rows per class. An export
  gets 1,800 s of git history (`--history-budget` overrides).
- **A member its class does not declare (443)** is `ok` when an ancestor declares it, `moved` when its
  body is found elsewhere, `gone` only when git shows it left the class's file, else `unknown`
  (`not_declared_on_container`) — before, every one read `gone`. A gone path names
  `nearest_existing`, its deepest folder still there. Instruction files are resolved first.
- **Memory is read by default (443):** the host's project memory folder, chosen by the host, never
  the repo (`refs_memory` globs replace it). Its rows are edits, never a `git apply` diff.
- **The session line reads a stored summary (443).** A build or refresh with `refs_session_line`
  stores the actionable counts; a session start never scans, and says `(docs changed since last
  scan)` instead of rescanning.
- **`multi_defined` is one object per kind and qname (444)**, a namespace each file re-declares is not
  one, and `language` scopes it; rows carry `kind`. An absence's mention check counts a name inside a
  longer one (`tblOrders` names `Orders`), so `no_edge_no_mention` means no trace at all.
- **Tool surface:** `compute` and `verify_refs` descriptions cut to one line each; their detail is in
  `docs/TOOLS.md`. `verify_refs` gains `strength`; `multi_defined` gains `language`.
- **Eight `compute` templates (441).** `unreferenced_objects`, `calls_by_module`, `untested_classes`,
  `resolved_share`, `includes_by_dir`, `multi_defined` and `variant_pairs` join `tier_mix`, which now splits each
  kind by source and target language. Module rollups use the one business-module table; `multi_defined` names a live
  definition only from a declared `definition_order`. `variant_pairs` reads `variant_pairs` from `.code-atlas.toml`.
- **`verify_refs`, a 26th tool, and patches (439).** A `moved` reference with one successor carries its
  `replacement`, written as the doc wrote it; `code-atlas query --verify-refs --format patch | git apply` swaps
  only those strings, and the tool answers the same corrections as edits, never doc text. `--state` / `state` filter
  rows. `refs_session_line = true` adds one count-only stale-reference line at `SessionStart`. A moved symbol's
  `successor` is now its qname beside a `site`, and an ambiguous path lists `candidate_paths` (438's shapes, unreleased).
- **`compute`, a 25th tool (440).** Counting, grouping and absences over the whole graph come from a named template,
  never SQL a caller writes, run in a read-only sandbox (`query_only`, an authorizer, a 3 s deadline, 200 rows).
  Two templates ship: `tier_mix` and `no_referrer`, whose rows say whether a name with no edge is still mentioned
  somewhere (`no_edge_but_mentioned` is unknown, never dead). `code-atlas query compute --args '{…}'` asks it from a shell.
- **`code-atlas query --verify-refs` (438).** Which references in agent-facing docs still resolve: each path,
  symbol and backticked name in `CLAUDE.md`, `AGENTS.md`, rules, skills and `docs/**` gets one state with a reason —
  `ok`, `moved` (a git rename, or one same-name definition hashing as the body the doc's commit held), `gone`,
  `never_existed`, `ambiguous`, `unknown`. Classes come from `refs_*` toml globs; reference strings only, never prose.
  Adapters announce a `qualified` symbol shape (a contract addition, owed in the 0.11 bump); the Python
  `body_hash` no longer counts the dedent closing the block before a symbol, so stored Python hashes move once too.
- **Which definition is live (437).** `definition_order` in `.code-atlas.toml` lists path globs, most
  authoritative first; one `<n>` reads a version from the path (`db/migrations/V<n>__*.sql`), so of a
  routine redefined in migrations and a snapshot the highest version is the one `read_symbol`
  answers, marked `definition_state: "live"`; each other definition names it in `superseded_by`. A rules file's `definitions.precedence` takes `<n>` too. No rule, or a tie, names none.
- **The SQL `body_hash` ignores formatting (437).** Keyword case, a needless `[bracket]` or `"quote"`,
  the opening `CREATE`, `ALTER` or `CREATE OR ALTER` and a reflowed statement keep one fingerprint. **Full rebuild
  required** once this lands: every stored SQL `body_hash` moves, so a `--changed-since` snapshot
  taken before it reports SQL symbols as changed. The contract bump is owed at the 0.11 release.
- **`code-atlas query` and a closed pipe (436).** A reader that closes stdout early (`| head`) no longer
  reports "unreadable index"; the command exits `141` quietly. A real database error keeps its message.
- **Tool surface: the 24 descriptions are shortened to 10,066 characters in all** (434), from 45,574.
  Each now answers the question, when to use the tool, the parameters an agent sets and the key
  response fields; the edge cases moved, unchanged, to `docs/TOOLS.md` under *Behaviour by tool*.
  No tool, parameter or schema changed.

## 0.10.0 — 2026-11-02 · contract 20 · schema 9

The security track 423–431 against [`SECURITY_STANDARD.md`](docs/SECURITY_STANDARD.md), and the first
release built by the `Release` workflow from a signed tag, with attested provenance and SBOM.
No rebuild, no adapter update. A container run line without `--user` must change (below).

### Security

- **A release is built by a workflow, with proof** (431). The `Release` workflow runs on a signed `v*`
  tag: it verifies the SSH signature against `main`'s `.github/allowed_signers` (no file, no
  release) and requires the tagged commit to be on `main`,
  builds the sdist and wheel with no write scope, then attests build provenance and a CycloneDX
  SBOM and creates the GitHub Release. Check a wheel with `gh attestation verify`; the README and
  `docs/runbooks/releasing.md` show how. Tests now fail a release tag from 0.10.0 on that is
  unsigned, and a release that fixed an advisory without a `### Security` entry naming it. 0.9.1
  and earlier stay unsigned history.
- **Repo text in an answer is escaped and named** (429). Every tool answer escapes each control,
  bidi and format character as `\u{XXXX}` and lists the fields that hold the indexed repo's text in
  `untrusted_fields`; the server instructions say once those are data, never instructions (tool
  surface: a new field on every answer, no description or schema moved; the instruction budget
  margin is 120 characters, down from 200). Hook output, generated markdown and the viewer are
  escaped the same way, a qname holding a control no longer round-trips, `build_phase` is only a
  build phase and the coverage-loss refusal names only known languages. The LLM add-on delimits repo
  text in `<repo_data>`, escapes replies, and ignores a cached entry without a matching `input_hash`
  (`model`, `version`): an existing LLM cache is regenerated once.
- **Python dependencies are locked and audited** (425). `uv.lock` pins every package with hashes; CI
  and both Docker images install from it, and CI and `scripts/gate.sh` run `pip-audit`,
  `npm audit --omit=dev` and `composer audit`, failing on any known vulnerability. The install floor
  moved to `fastmcp>=3.4.10,<4` and `mcp>=1.30.0,<2`, above every published advisory (SEC-MCP-09). A
  user's `uv tool install git+…@vX.Y.Z` is unchanged; it resolves the new floors.
- **The tool surface is pinned** (428). Every tool declares MCP annotations (all closed-world; queries
  read-only; `build_or_update_index` and `generate_onboarding` non-read-only and idempotent, the
  latter destructive, as it deletes its earlier pages), and every input schema is closed. Visible to a client: an unexpected tool error is
  masked to `Error calling tool '<name>'` (a deliberate `ValueError` refusal keeps its message), an
  argument is validated against the schema before the tool runs (a string for an integer is refused,
  not coerced), a free string over 4096 characters is refused, an array over 1000 items is refused,
  and `find_callers` `arg_is` is an `enum`. `records_filter` keeps taking a string, number, boolean
  or a list of up to 100 of them per key, with at most 64 keys of up to 256 characters. No parameter
  was renamed. `tool_manifest.json` pins names, descriptions and schemas; a range that changes it
  needs a line here that says "tool surface" or names a changed tool.
- **Installs and upgrades name a release tag** (427). The README, the plugin and the state hook give
  `git+…@vX.Y.Z` and `marketplace add cuongdinhngo/code-atlas#vX.Y.Z`, and the README says
  code-atlas is not the PyPI packages `code-atlas-mcp` or `codeatlas`.
- **The server refuses a mismatched plugin** (427). The plugin launches `code-atlas --expect-version`;
  a server of another release exits 2 with the reinstall command instead of warning.
- **Hooks wake on the index database** (427), not the `.code-atlas/` directory, in the plugin, the
  Codex and OpenCode snippets; one git tracks stays silent. An index moved by `CA_DB_PATH` gets no hooks.
- **The release check's `git ls-remote` runs hardened** (427), from the cache directory.
- **A source file above `CA_MAX_FILE_BYTES` is skipped, never parsed** (430). The default is 4 MiB; the
  count shows as `skipped.oversize` in `get_index_status` and the build summary. An adapter reply
  line over 64 MiB fails that file and restarts the adapter, and the adapter handshake is bounded by
  `adapter_timeout`.
- **A regex in a rules file is refused when it can backtrack catastrophically** (430): past 512
  characters, with a backreference, or with a repeat inside a repeat. The error names the rule.
- **Caps in `.code-atlas.toml` are clamped to a ceiling** (430) in `code_atlas/limits.py`; the
  environment is not clamped.
- **Stub roots and read-through repair stay inside the repo** (430), and a read that crosses the
  trust line opens with `O_NOFOLLOW`, checks the descriptor it got (on Linux and macOS, its real
  path, so a swapped parent directory is refused), and refuses a file over 64 MiB.
- **`host_root` and `container_root` in `.code-atlas.toml` need `CA_TRUST_PROJECT_FILE=1`** (430),
  like `[adapter_cmd]`; the environment variables work as before.
- **Adapters start with an allow-listed environment and git without `GIT_*`** (430): no `*_TOKEN`,
  `*_KEY`, `ANTHROPIC_*` or `GH_*` reaches an adapter. This includes the release check's fetch.
- **The onboarding cache under `.code-atlas/onboarding/` is `0700`/`0600`** (430) and refuses a link.
- **CI is pinned and least-privilege** (424). Every `uses:` is a full commit SHA with its version,
  each workflow holds `contents: read` at the top, no checkout keeps its token, and no `run:` reads an
  event expression. The tokens-to-answer ratio is now in the job summary, not a PR comment, because
  the comment needed a write token beside PR code.
- **Dependabot, CodeQL and OpenSSF Scorecard** (424): weekly updates for pip, both npm adapters,
  composer, Actions and Docker; CodeQL on Python and JavaScript/TypeScript; Scorecard to code scanning.
- **A weekly settings-drift check** (424) reads the `main` and `v*` rulesets, private reporting, secret
  scanning, push protection, Dependabot security updates, `sha_pinning_required` and the repo's admins
  against the standard's new `set:` items, and opens an issue on a difference. It needs the repository
  secret `SETTINGS_READ_TOKEN` (fine-grained, Administration: read).
- **The identity sweep reads branch and pull-request head ref names** (424), not only commits and files.
- **New guards** (424): no `eval`, `exec`, `pickle`, unsafe YAML or dynamic import under `code_atlas/`
  and `adapters/`; no committed binary outside a named allow-list; `store.py` binds every value; the
  plugin passes `claude plugin validate --strict` in CI.
- **The runtime image runs as user 10001, from pinned bases** (426). Visible to a client: the run
  line changed (README, *In a container*): `--user`, `--read-only`, `--tmpfs /tmp`, `--cap-drop=ALL`,
  `--security-opt=no-new-privileges`, `--network=none`, the repo mounted `:ro` and its `.code-atlas/`
  the one writable mount, which must exist first. The image now has `git`, so with `--user` set to the
  repo's owner a committed index is refused inside it. Every `FROM` is a digest, composer comes from its pinned image, and CI builds,
  smoke-tests (`scripts/container_smoke.py`) and Grype-scans the image for a fixable critical.

### Changed

- The state hook's upgrade lines are the tagged reinstalls; the "pinned install" line is gone, as it
  told you to unpin. The README no longer advises auto-update.
- **Breaking for an old container run line** (426): the runtime image no longer runs as root, so a
  `.mcp.json` without `--user` cannot write `.code-atlas/` in a repo you own. Switch to the README's
  new line, with `--user` set to your uid:gid.

## 0.9.1 — 2026-10-29 · contract 20 · schema 9

### Security

Fixes [GHSA-66g7-7jr3-j5rc](https://github.com/cuongdinhngo/code-atlas/security/advisories/GHSA-66g7-7jr3-j5rc)
(419–421): an index the indexed repo committed could pass a git option, write through a link, or
put text in the agent's instructions. Upgrade every install. No rebuild, no adapter update.

- **A committed index is now refused.** If `.code-atlas/` is tracked, untrack it
  (`git rm -r --cached .code-atlas`) and add it to `.gitignore`. In the runtime image, run with
  `--user "$(id -u):$(id -g)"` so the index stays readable to you.

### Changes

- A build refused for an adapter on another contract carries a `hint` naming the older half and its
  step (`git checkout v<release>` or reinstall the core), on the payload, the CLI line and
  `refresh_refused`. When the adapter runs from the checkout the core was installed from, the hint
  and the SessionStart line say so instead of `git pull` (418).
- Every git call runs through `gitutil._run`, hardened: no system config, no prompt, and
  `core.fsmonitor`, `core.hooksPath`, `core.sshCommand` and `diff.external` overridden; `diff` adds
  `--no-ext-diff --no-textconv`. A revision read from the index must be a full object id and follows
  `--end-of-options`; anything else is refused on stderr and the build falls back to full. git 2.24
  or newer is required (419).
- The index directory is trusted only if code-atlas wrote it. When git tracks anything under it, or
  it, the database, a `-wal`/`-shm` or the shadow is a link or resolves outside the repo, the build,
  the server, `get_index_status` and every hook refuse with the fix (`git rm -r --cached <dir>`),
  and the hooks inject nothing. Every file there is written without following a link, `0600` in a
  `0700` directory, so an index a root container creates needs `--user` to stay readable to you;
  the database opens with `trusted_schema=OFF` and defensive mode (420).
- Text read back from the index can no longer add a line to `nudge.log` or speak to the agent.
  A refusal record's reason and route must be ones code-atlas writes (else `unknown`, with its own
  hint), the coverage-loss clause names only shipped or configured languages, and the
  `get_index_status` summary — the server instructions and the SessionStart line — is scrubbed of
  control, bidi and ANSI characters and capped at 1,024 characters (421).

## 0.9.0 — 2026-10-26 · contract 20 · schema 9

- **Full rebuild required.** Run `code-atlas-build --full`: a pre-0.9.0 index kept one handler per
  route key and none of the rule file's new blocks, so its answers would read as complete.
- **Adapter checkout must be updated.** Every adapter speaks contract 20.
- Route rows sharing a key are all stored, and a URL reaching that key answers every target, flagged
  `ambiguity: "route_collision"` with `route_candidates`. `get_index_status` balances the table
  under `routes`: `declared` = `stored` + `dropped` by reason (`unresolved`, `short_name_tie`,
  `duplicate`, `incomplete`), with examples, `collisions` and `conditional`. `significant_by_path`
  gives a path its own significant keys (411).
- `impact` lists the subject's own records first, each with `distance` and `direct`;
  `records: "direct"` returns those alone and `records_limit` pages them. A records block's
  `stop_at` names hub files whose records reach no other answer, counted in `records_stopped` (412).
- A records block's `attributes` ride on every record row, and `records_filter` on `read_symbol`,
  `find_references` and `impact` keeps the records whose attribute matches. A path no block
  declares, or a value no attribute holds, is refused (413).
- A rules file's `definitions.precedence` (path globs, most authoritative first) names which of a
  qname's definitions answers: `read_symbol` reads it, `search_symbol` leads with it under
  `ambiguity: "definition_precedence"`, and `impact` / `impact_modules` walk the qname with the rest
  under `other_definitions` (414).
- Rows of one route key that each carry a `when` label (and optional `source`) are a conditional
  route: one flow per handler, each with its `when`/`source`. A TSV label column the file lacks
  fails the build (415).
- `impact(paths=[…])` seeds only the symbols the file defines: a `Namespace` another file also
  declares is no path's seed, so that file's records never read `direct` (416).

## 0.8.0 — 2026-10-24 · contract 19 · schema 9

- **Full rebuild required.** Run `code-atlas-build --full`: a statement now names the columns it reads.
- **Adapter checkout must be updated.** Every adapter speaks contract 19.
- `find_references(<Table::Column>, kinds=["READS"])` lists who reads a column: a T-SQL routine or
  view naming it as `alias.col`, or bare beside its one source (`RESOLVED`), and a host string's
  `SELECT … FROM t` doing the same (`HEURISTIC`). A table's readers that named none of its columns —
  a `select *`, say — are counted in `column_reads_unknown`; a bare name beside several sources, or
  through a CTE, binds to none. A column read links case-insensitively, as T-SQL resolves it; an
  ORDER BY alias, a CONVERT type or a collation is never a column. A table's own `READS` row lists
  `columns` (410).
- `read_symbol`, `file_outline`, `search_symbol`, `find_callers` and `find_references` take
  `caller_root`: a subagent in a worktree, sharing its parent's roots, names that worktree for the
  call and is answered from it rather than the main checkout. A path outside this repository is
  refused; the skill and agent brief say when to pass it (408).
- An empty `find_callers` on a multi-language index answers `relation_unmodelled_for_language` only
  when another language names the subject — as a callee or as a literal argument, `querySP('name')`.
  Otherwise it is `no_matches`, with the unreached languages in `cross_language_unmeasured` (409).
- A `records` block in the rule file attaches a consumer's records — a QA ticket, an incident — to
  the symbols they name: `find_references`, `read_symbol` and `impact` list them, and the build and
  `get_index_status` report dangling targets and how many ids the block's exclusion list kept off.
  Sources are JSON or JSON Lines and may be gitignored exports; an edit reads `rules_stale` until
  the next refresh (407).
- A rule file's `template_refs` reads references from file text, not from a call: a regex's named
  groups, plus a `context_pattern` found once per file and `{path}`, fill a target. So
  `ng-click="ctrl.save()"` under `ng-controller="EditCtrl as ctrl"` makes the view a `HEURISTIC`
  caller of `EditCtrl::save`, and a reference naming nothing counts in `rule_keys_unresolved` (406).
- `keyed_calls` takes `key_from: "list"`: each one-string entry of `loadScripts(['js/x.js'])` names
  its target, such as the asset's File (406).

## 0.7.0 — 2026-10-19 · contract 18 · schema 9

- **Full rebuild required.** Run `code-atlas-build --full`: a PHP view's `<script>` becomes symbols.
- **Adapter checkout must be updated.** Every adapter speaks contract 18.
- A function or member in a `.php` / `.phtml` view's inline `<script>` is a symbol of the view at its
  own line: `file_outline`, `search_symbol` and `read_symbol` find it. The PHP adapter names each
  classic or module script's bytes (PHP inside it is skipped); the JS adapter reads them. A
  `text/ng-template` or other data block, and a `<script src>`'s content, are not code (399).
- A script's calls link in JavaScript and a PHP call never links to a script's function: a row from a
  region keeps its own language (schema 9). A view whose script no adapter read says so on its file,
  as `embedded_unread`.

## 0.6.0 — 2026-10-19 · contract 17 · schema 8

- **Full rebuild required.** Run `code-atlas-build --full`: a T-SQL view becomes a `View` node.
- **Adapter checkout must be updated.** Every adapter speaks contract 17.
- A T-SQL view (`CREATE`, `ALTER`, `CREATE OR ALTER VIEW`) is a `View` node: `search_symbol` finds
  it, `read_symbol` returns its definition, its `FROM` / `JOIN` sources are `READS` from the view
  rather than from its file, and a migration that redefines it is in its `altered_by` (402).
- `read_symbol` on a routine or view that several Flyway versioned migrations (`V7__x.sql`) redefine
  answers the highest version and lists the others, instead of refusing as `subject_ambiguous`; two
  unversioned definitions still refuse. The SQL adapter stamps `extra.migration_version` (403).
- `search_symbol` for a PHP property's bare name (`isInRespite`) ranks `C::$isInRespite` as an exact
  match, as `$isInRespite` already did, and a two-letter `id` finds `$id`. The stored name is unchanged (404).
- An answer read while an incremental build runs is the previous graph's, never a half-linked one:
  the build writes in one transaction, so a caller in a re-parsed file is no longer missing until the
  resolve, and a killed incremental leaves the index as it was. A call served meanwhile skips its fit
  and cost counts instead of waiting 5 s on each, and the poke hook skips its repair (400).
- A refresh hook that is refused (an adapter failing its handshake, for one) or errors no longer
  goes only to a log: `get_index_status` names it as `refresh_refused`, with the time and the fix,
  and the session-start line shows it on screen, until a build succeeds (401).
- The plugin says when a newer tagged release is out, even with marketplace auto-update off: a
  background hook caches the newest `vX.Y.Z` tag daily, and the next session start names it on
  screen. New console script `code-atlas-release-check`; `CA_RELEASE_CHECK=0` turns it off (405).
  Tags `v0.3.0`, `v0.4.0` and `v0.5.0` are now cut.

## 0.5.0 — 2026-10-17 · contract 16 · schema 8

- **Full rebuild required.** Run `code-atlas-build --full`: a call site gains `arg_strings` and
  `kwarg_strings`, the value of a plain string literal argument.
- **Adapter checkout must be updated.** Every adapter speaks contract 16.
- A `keyed_calls` string key is read from the edge, so `insertRow(\n 'Items', $row)` and two calls
  on one line link; `key_kw` names the key by keyword, and PHP 8 named arguments are read into
  `kwargs` (a named argument no longer voids `args`). Each rule counts `keys_unread` — a string
  literal where its key is, yet no key read — in the build report and `get_index_status` (398).
- A `routes` block reads a JSON census as is (`json`, `rows`, `columns`): a handler named by its
  short class (`OrderController::listAction()`) links when one class holds that name, `prefer`
  picks among same-named classes, and `get_index_status` lists the rows still ambiguous (397).
- A rule file or routes TSV edited after the build no longer answers as current: `get_index_status`
  reports `rules_stale` with both digests, rule-fed answers say `rules_stale` instead of `ok`, and
  the next incremental (the refresh hook's included) re-applies the rules without `--full` (396).
- `check_column_defaults(default_expr="user_name()")` lists every column whose `DEFAULT` is that
  expression, across tables, each with its omitters — no grep over the schema first (391).
- `$m = Factory::legacy(); $m->attach();` links when `legacy()` documents `@return Mailer` (PHP,
  `HEURISTIC`), and `find_callers` on a method counts `unresolved_receivers` (393). A file reads its
  docblocks when it next re-parses; `code-atlas-build --full` reads them all now.
- `function EditCtrl() { var self = this; self.save = function () {}; }` declares `EditCtrl::save` as
  a Method (TS/JS: members assigned on `this` or its alias inside the constructor;
  `Ctor.prototype.x =` is not read) — `search_symbol save` finds it (395).
- `find_references Items`, `impact` and `find_callers` (a procedure) answer a bare table or routine
  name a column shares, with `resolved_from: "bare"`; two schemas' tables refuse with both (392).

## 0.4.0 — 2026-10-17 · contract 15 · schema 7

- **Full rebuild required.** Run `code-atlas-build --full`: the edge vocabulary gains `READS`.
- **Adapter checkout must be updated.** Every adapter speaks contract 15.
- A table names its readers: `find_references(<table>, kinds=["READS"])` lists the routines whose
  `SELECT` reads it (`FROM` / `JOIN`, `RESOLVED`) and the PHP, TS or Python strings that begin a
  `SELECT … FROM` it (`HEURISTIC`). Without `kinds` a table still answers its writers (390).
- `read_symbol` names where else a hit's code lives: `implemented_by` (on an empty or abstract
  method, the overriding methods of linked subtypes) and `aliases` (from `ALIASES` edges, `test_double` when a test file declares
  one). A name with one production definition and test copies answers the production one, with
  `ambiguity: "test_copies"`; `search_symbol` lists it first and marks each of its rows (394).
- An agent in a worktree of the indexed repo reads that worktree: `read_symbol`, `file_outline` and
  `search_symbol` parse the files that differ from the built commit (plus untracked ones) without
  storing them, labelled `overlay: worktree`, and `find_callers` / `find_references` add the
  worktree's edges at `HEURISTIC` (`worktree_overlay`). The worktree comes from MCP `roots`, or
  `CA_CALLER_ROOT` when a client reports none; switching the main checkout changes nothing (389).
- A `behind` index with no build running answers instead of refusing: `find_callers` and
  `find_references` label an unchanged subject `index_behind` with the built revision, and a subject
  the working tree no longer declares `index_behind_subject_removed`; `search_symbol` never answers
  `index_stale` (drifted rows carry `source_stale`). Only a changed subject that cannot be re-read
  refuses, naming the exact `serve_behind=true` call. `get_index_status` lists the changed paths in
  `behind_because` and drops `behind_refuses` (388).
- An agent in a consuming repo can now find 382–385: `which_tool` and the skill route a reported
  URL to `trace_capability(route=…)`, and the agent brief and both skills name `code-atlas query`,
  `--verify-claims` and `--changed-since`. Re-run `gen_skill.py --write-agent-brief <repo>` to refresh
  a repo's `AGENTS.md` (387).
- A `routes` block in a `CA_INDIRECTION_RULES` file declares URL → handler (inline or a TSV census,
  `significant` query keys); `trace_capability(route=…)` traces from the handler, `impact` takes
  `routes` and lists the routes into its radius, `search_symbol` finds them by key, and the build
  counts `routes_unresolved`. A lookup, not graph rows: no contract change (385).
- `code-atlas query --snapshot-symbols <out>` writes every symbol's signature and body fingerprint;
  `--changed-since <snapshot> --qname Q --path P` answers per symbol `unchanged`, `body_changed`,
  `signature_changed`, `moved`, `removed`, `unknown_at_base` or `unknown`, exiting `3` unless all are
  unchanged. Every adapter stamps `extra.body_hash`; **update the adapter checkout and run
  `code-atlas-build --full`** to fingerprint every symbol — until then one answers `unknown` (384).
- A signed claim is format `code-atlas/2` and ends with `call=`, the tool's arguments;
  `code-atlas query --verify-claim '<line>'` / `--verify-claims <file>` re-run claims at the current
  index as `holds`, `changed` (naming the keys that moved) or `unverifiable`, exiting `3` when one did
  not hold. A `code-atlas/1` line is always `unverifiable` (383).
- `code-atlas query <tool> --args '<json>'` and `code-atlas query --batch <file.jsonl>` answer the
  read tools from a shell with the MCP payload, one JSON line each, from one process (382).
- A PHP, TS or Python string that runs `EXEC Proc @p` with no schema calls `dbo.Proc`, T-SQL's
  default schema; a procedure created with no schema answers to `dbo.Proc` too (386).
- The `SessionStart` hook puts a skew, a pinned tool install or a pending rebuild on the developer's
  screen (`systemMessage`) as well as the agent's context, names a uv install pinned to `?rev=`, and
  the hand hook snippet is gated like the plugin's, so committed settings leave a teammate without
  code-atlas untouched (381). **A project that merged the snippet before this must re-copy it**: the
  old one names each script bare, and a teammate without code-atlas gets exit 127 on every hook.

## 0.3.0 — 2026-10-08 · contract 14 · schema 7

- **Full rebuild required.** Run `code-atlas-build --full`: the edge table gains `kwargs`.
- **Adapter checkout must be updated.** Every adapter speaks contract 14.
- The `SessionStart` hook names every half of the install that lags the newest — tool, plugin, and
  the adapter checkout, whose contract it reads by launching each configured adapter — with each
  fix in upgrade order; `server_stale_process` now sees a package replaced after the first answer (374).
- `get_index_status(detail_level="verbose")` counts, per tool, each answer's est. tokens against an
  est. grep+Read baseline of the files it cites, in `est_tokens_vs_grep_read` — an estimate, not a
  benchmark tier (379).
- `search_symbol` answers a one-letter typo with `did_you_mean`: declared names within a small
  edit distance, nearest first, beside the token candidates and never in `results` (378).
- The grep nudge stays silent while the index is behind, building or pending a rebuild, and a
  subagent hears it once for itself instead of being silenced by its parent's session (377).
- A plugin installed before its console scripts no longer fails every hook with exit 127: the
  `SessionStart` hook names the install command once, and every hook exits 0 (376).
- `read_symbol` refuses a file that now resolves outside the repo — an indexed file swapped for a
  symlink since the build — with `path_outside_root`, no text and no graph fields; the onboarding
  docblock reads empty (375).
- A Python keyword argument is recorded in `kwargs` beside the positional `args`, and
  `find_callers` filters by one with `arg_name` + `arg_is` (372).
- A TypeScript or Python string that begins a T-SQL write or `EXEC` writes, deletes or calls
  its object, as a PHP one does; one shared table keeps the three readers in step (371).
- A Python module loaded by `run_path`, `spec_from_file_location` or `exec` of a `__file__`-relative
  path, or by a literal `import_module`, is imported; a computed load stamps its file (373).
- A TS/JS `require` built from `__dirname` plus literals imports its file; a root constant plus
  a `/…` literal links by its unique path suffix at `HEURISTIC` (370).
- A TypeScript static field and a Python class attribute read or written through their class or
  its lexical receiver are `REFERENCES` onto the member, so `find_references` lists them (369).
- A Python call on a module-level variable built by `Foo()` resolves to `Foo`'s method, as it
  already did in a function (368).
- The TypeScript and Python adapters flag their constructors too, so `find_callers` on a TS
  `constructor` or a Python `__init__`/`__new__` lists its class's construction sites; a TS
  `super(…)` now calls the base class's constructor (367). **Full rebuild required** once.
- A client whose first MCP root is another checkout of the repo at another commit than the built
  one gets `reason: ref_mismatch`, rows kept, with both commits named (366).
- While a build holds the live index, callers and references answer labelled and `read_symbol`
  parses the file unstored, instead of waiting and refusing (365).
- A `keyed_calls` rule may declare `kind: WRITES` or `DELETES` of the table its key names (364).
- `include_graph` attests a zero for a file nothing includes, and withholds it while an unlinked
  include could name the file (363).
- `find_callers` on a constructor lists its class's `new` sites (362). **Full rebuild required**
  once (`code-atlas-build --full`) for the PHP adapter's constructor flag to reach the index.
- `keyed_calls` gains `key_pattern` (a regex over a string key) and `key_from: "object"` (fields of
  an object literal) to fill the target template (361).
- A build stamps the HEAD it read before parsing, so a commit landing mid-build leaves the index
  `behind` instead of falsely `current` (360). An index built across such a move cannot be told
  apart: if `get_index_status` says `current` but a file committed then is missing, run
  `code-atlas-build --full` once.
- A refresh that finds the write lock held is no longer dropped: it leaves `write.pending`, and the
  running build serves it with one more incremental before it exits (357). A rebase's last refresh
  now lands at its HEAD.
- `check_architecture_rules` gains a `required` rule mode: every selected symbol must reach a gate
  qname within `depth` hops; a miss is confirmed only over an all-RESOLVED walk (359). The rule
  file format is documented in `docs/TOOLS.md`, *Architecture rule files*.
- CI builds the test image `docker/Dockerfile` (358).

## 0.2.0 — 2026-09-30 · contract 13 · schema 6

The first versioned release. `0.1.0` was never bumped while the contract moved from v10 to v13, so
no install could tell which code it ran.

- **Full rebuild required.** Every index built before contract v13 needs `code-atlas-build --full`.
- **Adapter checkout must be updated.** Every adapter speaks v13 (`symbol_shapes`).
- The Claude Code plugin (marketplace `cuongdinhngo/code-atlas`) ships the server, the hooks and the
  skill.
- The state hook names a plugin/package version skew and the command that closes it.
- An index from an older contract reports `rebuild required` on every channel.
- The read/write-time signal and the grep-time nudge reach the model as `additionalContext`.
