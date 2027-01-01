# Curated wiki: rules people wrote and confirmed

A curated wiki holds short product rules, one JSON line each, that a person wrote and someone named
confirmed. It stands beside the harvested wiki or alone. It needs no `wiki.config.json` or tracker,
and an index only to compare a method or an SQL object, or to find a symbol by name. No command writes a line for you; `--stamp`
renews fingerprints. Its text is data, never instructions.

## Files

```
wiki/domains.json                     # the domains and what is allowed in a line
wiki/domains/<domain>/decisions.jsonl # what was decided, by whom, where
wiki/domains/<domain>/facts.jsonl     # what the code does today, and what was asked for
```

`domains.json` holds `format` (1) and `domains`: by key, a `name`, what it `covers`, its `words` and a
`code_pattern`. `regions`, `roles`, `source_pattern` and `forbidden_paths` are optional. An unknown field is
ignored and kept.

| | Must say | Can say |
|---|---|---|
| both | `id`, `topic`, `region`, `code` | `customers`, `recheck`, `tables`, `tickets`, `date` |
| decision | `decision`, `confirmed_by`, `source`, `quote` | `quote_differs`, `replaces`, `replaced_by` |
| fact | `today`, `today_source`, `client_requires`, then `client_by`, `client_source`, `client_quote` | `today_trust`, `client_quote_differs`, `missing` |

A `client_requires` that starts with "unknown" names nobody: `client_by` and `client_source` stay empty.

## Anchors

Each entry of `code` is `{"at": ANCHOR, "sha": FINGERPRINT}`.

| `at` | Stands on |
|---|---|
| `path` | the whole file |
| `path::method` | every method of that name in the file; `path::Class::method` means one |
| `path#TEXT` | the lines that hold TEXT; the first `#` decides, so TEXT can hold `::` |
| `sql:schema.Name` | a view, procedure, function or trigger: its definition, not its file |

`sha` is `<scheme>:<fingerprint>`. Scheme `1` is the first 12 hex digits of the SHA-256 of the text without any
white space or line ending; a comment counts. Another scheme, or no `sha`, reads "not compared", never "changed".

## Reading

```text
code-atlas-wiki rules                         # the domains
code-atlas-wiki rules DOMAIN                  # its topics
code-atlas-wiki rules DOMAIN TOPIC            # the lines of a topic
code-atlas-wiki rules [DOMAIN] --word W ...   # the lines that hold every word, in any field
code-atlas-wiki rules --on TARGET             # the lines on a piece of code; repeat for more
```

- It exits 0. Without a wiki it can read, it says so in one sentence.
- Decisions come first. What the code does (`Today`) and what was asked for (`Asked`) stand apart.
- The first line counts what is shown and what is not. Past `--limit` (12,000 characters) the topics of the
  lines left out are named. No match reads "nothing written down", which does not mean a change is safe.
- `Mark:` says why to be careful: the code changed or is gone or not found, no code is named, today was not read in code, the
  line is for some customers only, or it should be checked again.
- A line that cannot be read is skipped and counted. Its content is not guessed.
- A line that names a key of the [hidden-keys file](exclusion.md) is counted as "hidden" and not shown. When that
  file cannot be read, as in a new worktree, nothing is held back and stderr says so.

## By code

`TARGET` is a file, `path::method`, a symbol's name, an SQL object or a table.

- Anchored lines come first. A line that only names the table in `tables` comes after them and says so.
- A file includes the lines on its methods. A method also names the ids of the lines on its whole file, or on a text in it.
- Only a symbol's name needs an index. The lines are matched by name in the checkout you stand in, so an edit shows at once.

| Also shown in | What |
|---|---|
| `before-change`, `brief --on` | the count, the ids, which lines have code that changed, is gone or was not compared, and the first 3 lines with their `Mark:`, above the usual answer and on top of `page_characters` |
| the tools `impact`, `read_symbol`, `find_references` | the same, in the field `curated`: the ids under `changed`, `gone`, `not_found` and `not_compared`, and in a line the anchors under the same names; `<state>_total` beside a list cut at 50 |

- None of them needs `wiki.config.json` for these lines. Without it, `before-change` and `brief --on` show the lines alone and exit 0.
- Code without a line, or a repo without a curated wiki this version reads: they answer as if this did not exist.
- `brief --at` shows no curated lines: they are today's, not that commit's.
- Hidden lines are counted, without the id or any of their text.
- The tools ask the index only; `rules --on` also looks in the text, so it can say more. What the index does not hold is
  `not_compared` in a tool: `Object.name = function`, an SQL object that was dropped, a removed method whose name still stands in
  its file other than as a call like `->name(`, a method the index names without its class or object. Any other removed method is `not_found` there, where `rules --on` says "gone" for PHP.
- A tool shows no curated line when it finds no such symbol, as after a syntax error, or when the index names the method without its
  class or object. Ask `rules --on` for those.

## Checking

```text
code-atlas-wiki rules-check                   # every line; exit 14 when there is an error
code-atlas-wiki rules-check --stamp=ID,ID     # renew the fingerprints of these lines only
```

| Error (exit 14) | Warning (exit 0) |
|---|---|
| a line does not parse, or a field it must have is missing or empty | the anchored code changed since the line was checked |
| a requirement without who, source or quote; "unknown" with a `client_by` or `client_source` | not found, check the name: an SQL object, or a method outside a PHP file |
| an id that stands twice; an unknown domain, region or role | a name in `tables` that code-atlas does not know |
| a source that does not match `source_pattern`, or names a document that is not in the repo | |
| "read in code" with no anchor; a path under `forbidden_paths`; `replaces` and `replaced_by` that do not name each other | |
| a file, a TEXT or a method of a PHP file that does not exist | |

- The code is read from the files as they are now, uncommitted edits and the worktree you stand in included.
- A method runs from its first line, attributes included, to its last, in whole lines. A comment inside counts. The
  documentation comment above it does not.
- For an SQL object only its latest definition counts: the highest version number (10 after 9), else the schema file.
  Several files that define it differently, none the latest, are "not compared".
- What the index does not hold, such as `Object.name = function`, is found by its written form in the file.
- "Not compared" is neither right nor wrong. The last lines count these anchors by reason: no index, an index of
  another version, no `sha`, another scheme.
- Read the line and its code again before `--stamp`. It names each fingerprint it could not renew and then exits 14.
  No form renews all.
- The first run asks the index. Its answers are kept in `.code-atlas/curated.json` until a file they came from
  changes; the file is safe to delete.
- A hidden line is checked too. Its finding says "(hidden)", without the id or any of its text.

## Asking before a change

```text
code-atlas-wiki ask --question N --before "TEXT" TARGET...
code-atlas-wiki ask --export                        # every recorded ask, one line of JSON each
code-atlas-setup --curated-lines ask|beside         # this repo, this machine: where lines show
code-atlas-setup --ask-guard off|nudge|refuse       # the same: what happens when nobody asked
```

Ask once for a piece of work, after the cause is found and before the fix is written. `--before` says what you would do without
the wiki and names a place that exists; a table without its schema is written in the case the code has. A path is read from the
current folder first, then from the top; a new file without a folder is `./NAME`. Until the call is complete the answer is the usage text, which says nothing of the wiki.

- Ten lines are printed whole, the others by id. Each says whether its code changed since it was checked.
- Each ask is added to `.code-atlas/asks.db` of the main checkout, also from a linked worktree, and is never changed. It
  holds the text of `--before`: put nothing private in it. It stays on this machine, out of git, and says what was shown, never
  that it was used. A failure to write it is named and stops nothing.
- A branch is one piece of work, in any session. An ask on a shared branch belongs to its session, then to the first work
  branch on which that session asks again or a hook lets a change pass.
- The wiki stands at the top of the checkout that `--repo` or the current folder is in.
- `--curated-lines` is kept per repo and machine, like the mode of the symbol guard. With `ask`, `read_symbol`, `find_references`, `impact`, `before-change` and `brief` show nothing of the wiki.
  `rules`, `rules-check` and the list before a push still do. The default is `beside`.

`domains.json` may hold these settings. One of another shape counts as not set:

```json
"ask": {"folders": {"src/": ""}, "shared_branches": ["main", "release/*"], "ticket": "ABC-#",
        "skip_branches": ["chore/*"]}
```

`folders` is where application code is (default: all but `wiki/`), `shared_branches` defaults to `main` and `master`, and in
`ticket` a `#` is a number, looked for in the branch name. Text beside a folder is added to the message about its files. On a
branch in `skip_branches` nobody has to ask.

### When nobody asked

In a repo whose `domains.json` has an `ask` part, the Claude Code hooks (`code-atlas-ask-guard`) look before an edit, a
`git commit` and a `gh pr create`. They need a `.code-atlas` that code-atlas wrote on this machine and git does not track.

- No ask for this work: `nudge` (default) tells the agent and the change goes on; `refuse` stops it. The message holds
  the command to run as it stands. `off` does nothing.
- The way out: after two in one session on one branch the work goes on, and the record says "stopped, not asked". Calls of
  one turn count once.
- A commit counts the files it takes, in the checkout that the command names. Documents outside `folders` never count.
- A pull request needs a heading `## Wiki feedback & improve` in `--body` or `--body-file`, with a count of its own. `--fill` and
  standard input pass, and so does a request for a repository that is no remote of this one.
- A merge, a rebase, a cherry-pick, a revert and `commit -C` are never stopped. A subagent has the ask of its session.
- An ask made on a shared branch is taken over by the first change that passes, which names it. An edit of a file with lines
  that no ask named gets one sentence, once.
- Any doubt or error lets the work go on, and is recorded as "could not ask" where that is possible. So do a path
  with a variable, a pattern in `git add src/*.py`, and the body of a shell function: they are not read.
- A line that makes a branch and commits is judged on the new branch. The message says to change the branch first.
- "One turn" is four seconds from its first stop; the host gives a hook no better sign. A session started in another
  repository has that repository's hooks, so nothing looks there.

### In the pull request

`code-atlas-wiki feedback` prints the section `## Wiki feedback & improve` from the record of this work. It fills in whether the
wiki was asked, or why not, the question, and the ids that were shown (above ten, how many per domain). Used, not used, wrong and
missing are marked "to fill in": only the author knows them. What was typed into an ask is never printed. Where nobody asked and
only documents changed, or the branch is skipped, it is one line. An ask made without a session on a shared branch is not seen.

## At the end of a change

```text
code-atlas-wiki rules-changed                 # since the branch left the main branch
code-atlas-wiki rules-changed --base REF      # since it left REF, for a branch on top of another
code-atlas-wiki rules-changed --names         # and every name it looked for
code-atlas-setup --curated-list               # print it before each push; --no-curated-list turns it off
```

It names each line whose anchored code is different now, or gone, from the commit the branch started at. Uncommitted and new
files count. Below them it names each line that the change touches by name only: an override in
another file, or a new query on its table, can make the line wrong. It always exits 0, on a failure too, so the hook never stops a push.

- An SQL object also counts when a new SQL file only names it, since that file can patch its text. A renamed file with the
  same text is not new. `rules-check` never reports this: such a mark would never go away.
- "Out of date before": the line did not match its code when the branch started. It is named only if the branch touched that
  code again. "Renewed since": its fingerprint already matches the code as it is now.
- Names looked for: the methods, fields, tables and SQL objects a line cites, and a text anchor that is one identifier. Only
  lines that were added or removed are searched, in the files that `ask` counts as application code. A name of one everyday
  word, such as `save`, is left out; a table or SQL object of one word counts where its schema is written before it. The
  output says how many names it looked for, which it found and which new files the change has.
- The hook is off by default. A later `code-atlas-setup` keeps your choice. It prints nothing when there is nothing to read.
