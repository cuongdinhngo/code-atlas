# Briefing

> **Normative.** Part of the [domain wiki standard](README.md) (529, 530).

A briefing is one short page for the start of a ticket. From the ticket's title, or from the file, method or
table it names, it lists what earlier tickets left on record and where to look. No model runs: words are matched
and counted, so the same question over the same data gives the same page (R4.1, R4.2).

**It gives starting points, not the answer.** Nobody has measured whether it makes a fix better, so no doc or
page may say so. A keyword it did not find is named, and "not found" is never proof that nothing exists.

## The page

| Part | Holds |
|---|---|
| first line | "nothing is on record" when that is so, and what no page covers: customer data and other systems |
| 1. KNOWN BEFORE | facts, records and changes of earlier tickets, each with its date, region, who confirmed it and its request; "meant to be so" comes first |
| 2. RULES TO KEEP, PAST BREAKS | the repo's own rules for the files found; which request broke a file and which repaired it |
| 3. WHERE TO LOOK NEXT | files, methods, tables, SQL objects and tests, each with the ticket that touched it |
| 4. WHO COULD LOSE ACCESS | only when the title can refuse someone: the repo's own question |
| 5. NOT FOUND | the keywords on no record and in no file |

- **A past ticket is shown only when it changed a file of section 3**, and its line names that file. One that shares
  only words is left out. The exception is a fact that says the behaviour is meant to be so.
- **A file is found by the history of tickets and by Grep.** The first of the one and the first two of the other always stay.
- **Up to `limits.files_beside` more files are shown when the code links them to one above**, by a call, an include or a
  use, either way. One must also be known to a search, whose order decides; the line names the file it is linked to.
- **An SQL object is shown only when the title names it, a file of section 3 names it, or it changed with one.**
- **Tables come in this order:** those and the views given with `--on`; those the title names; those a given SQL object
  writes, then reads; past changes' for the room left of three. A plain word such as "Orders" counts as a table only
  when the given object uses it; an underscore, a capital inside or a schema makes it one at once.
- **A table that more than 20 objects write says how many**, with the command that lists each once.

The page is cut to `limits.page_characters`; the places to look are cut last. A method or a table is printed only
when the code graph has it now, under the name the graph gives it.

## Who confirmed it

Each line of section 1 ends with its date, its region, who confirmed it, and the last other ticket that changed the
same methods. **What is not on record is printed as "not known"**; nothing is guessed from the kind of source.

- `confirmed_by` lists who can confirm: such as the client, a product decision, QA, a developer. The first row whose
  `pattern` fits wins, so put the strongest first. A pattern sees words only: "not by the client" fits "client".
- `confirmed_field` names the record's line that says it, `**Confirmed by:** ...`; it holds for the whole record.
- The group `by` of `patterns.fact_row` reads it from the fact's own table row, which goes before the record's line.
- **One fact's confirmation is never lent to another**, nor to a pull request or a commit of the same ticket.
- The date is the day the record last changed, not the day someone confirmed it. The wiki's own facts say "not known".

## A second run, once the cause is known

Give `--on` the code about to change: a file, `file::method`, a table or an SQL object, once for each. A title is
then optional. Section 1 now holds the tickets that changed that code, and each line says what they share:

1. the same method, table or SQL object; then the same file;
2. the newest first;
3. the title's words decide only between two tickets of one day.

`limits.same_code` tickets get a line; the next ones are named in a list. When the page is too long, the
weakest line goes first, so a ticket on the same method outlives one on the same file. A target that matches no code on
record is named.

## Settings

Every value that belongs to one repo is in the `briefing` section of `wiki.config.json` (`schema_version` 3); the
[schema](../../wiki_kit/wiki.config.schema.json) explains each key. `code_dirs` and `since` are required:

```json
"briefing": {
  "code_dirs": ["app"],
  "test_dirs": ["tests"],
  "record_dirs": ["docs/checks"],
  "requests": "wiki/briefing/merged.json",
  "since": "2026-01-01T00:00:00Z",
  "sql": {"dirs": ["db/procs"], "schema": "dbo"},
  "regions": [{"name": "North", "pattern": "north"}]
}
```

## Commands

```bash
gh pr list --state merged --limit 5000 --json number,title,mergedAt,body > wiki/briefing/merged.json
code-atlas-wiki brief-build
code-atlas-wiki brief "Dry bed is skipped" --on garden/beds.py --region North
```

- **The kit calls no tracker or host here.** The person exports the pull requests; `requests` names that file.
  Keep it in the gitignored `data_dir`: it holds ticket words, and no command deletes it. Leave the key out and the page has none.
- **`brief-build` reads git at `HEAD`**: the changes under the code, test and SQL folders since `since`, the Markdown
  records in `record_dirs`, the exported pull requests, and the wiki's own facts when `/wiki-extract` ran.
- **Each step of the build** is printed to stderr with the seconds since it began.
- **`--at COMMIT` on both commands** gives the page as it could have been at that commit, from data of its own.
- **Exit 13** when an input is missing or empty, git fails, or the data is out of date.

A hidden ticket reaches no file and no page. Text that matches `patterns.leave_out` (security, by default) is left out
and counted. After a change of the hidden keys, the settings or the redaction, `brief` asks for a new build, and the next
command that writes deletes the old data. `redaction.mode: redact` masks names as elsewhere; `code-only` refuses to build.

## Measuring

```bash
code-atlas-wiki brief-build
code-atlas-wiki brief-build --at COMMIT
code-atlas-wiki brief-measure --at COMMIT
```

`brief-measure` takes every ticket fixed after `COMMIT` (a change whose title matches `patterns.fix`), makes its page
as known at `COMMIT`, and counts the pages that name what the fix changed. Run it before and after a change of the page.

- **A file or an SQL object** counts only when it was there at `COMMIT`; one named is enough.
- **An earlier ticket on the same code** is one that changed the same method or SQL object before `COMMIT`. It counts
  when section 1 describes it, once from the title alone and once with the changed code given.
- **Two halves, reported apart.** The ticket's id decides its half, for good. Tune on the first; report the second.
- **A ticket without a title in the pull requests is left out**, and counted.

A count says what a page shows. It does not say that the page helps.

## Data

The page reads five files in `data_dir`. A missing or an empty one stops it with an error, and so does a git failure.
`built.json` is written last and says what the data was built from.

| File | One line or entry |
|---|---|
| `rows.ndjson` | a piece of text: `src` (`docs`, `ticket`, `change`, `fact`, `request`), `ticket`, `keys`, `date`, `region`, `title`, `head`, `text`; a fact also has `id`, `proof`, `by_design` |
| `changes.ndjson` | a commit: `id`, `at`, `request`, `title`, `keys`, `files`, `methods`, `tables`, `tests` |
| `requests.ndjson` | a pull request: `number`, `at`, `keys`, `title`, `ticket_title`, `summary`, `cause`, `region`, `broke`, `hidden` |
| `sql.json` | the SQL objects by name, and the ones each change touched |
| `code-words.db` | which file holds which word, at one commit; files changed since are read again |

The data holds words of tickets, so `data_dir` is gitignored. The page's own index is kept beside the data under
a name that changes when the data or the settings do.
