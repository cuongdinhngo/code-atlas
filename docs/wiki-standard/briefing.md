# Briefing

> **Normative.** Part of the [domain wiki standard](README.md) (529).

A briefing is one short page for the start of a ticket. From the ticket's title, or from the file, method or
table it names, it lists what earlier tickets left on record and where to look. No model runs: words are matched
and counted, so the same question over the same data gives the same page (R4.1, R4.2).

**It gives starting points, not the answer.** Nobody has measured whether it makes a fix better, so no doc or
page may say so. A keyword it did not find is named, and "not found" is never proof that nothing exists.

## The page

| Part | Holds |
|---|---|
| 1. KNOWN BEFORE | facts, records and changes of earlier tickets, each with its date, region, who confirmed it and its request; "meant to be so" comes first |
| 2. RULES TO KEEP, PAST BREAKS | the repo's own rules for the files found; which request broke a file and which repaired it |
| 3. WHERE TO LOOK NEXT | files, methods, tables, SQL objects and tests, each with the ticket that touched it |
| 4. WHO COULD LOSE ACCESS | only when the title can refuse someone: the repo's own question |
| 5. NOT FOUND | the keywords on no record and in no file |

The page is cut to `limits.page_characters`; the places to look are cut last. A method or a table is printed only
when the code graph has it now, under the name the graph gives it.

## Settings

Every value that belongs to one repo is in the `briefing` section of `wiki.config.json` (`schema_version` 3); the
[schema](../../wiki_kit/wiki.config.schema.json) explains each key. `code_dirs` and `since` are required:

```json
"briefing": {
  "code_dirs": ["app"],
  "test_dirs": ["tests"],
  "record_dirs": ["docs/checks"],
  "since": "2026-01-01T00:00:00Z",
  "sql": {"dirs": ["db/procs"], "schema": "dbo"},
  "regions": [{"name": "North", "pattern": "north"}]
}
```

## Data

The page reads five files in `data_dir`. A missing or an empty one stops it with an error, and so does a git failure.

| File | One line or entry |
|---|---|
| `rows.jsonl` | a piece of text: `src` (`docs`, `ticket`, `change`, `fact`, `request`), `ticket`, `keys`, `date`, `region`, `title`, `head`, `text`; a fact also has `id`, `proof`, `by_design` |
| `changes.jsonl` | a commit: `id`, `at`, `request`, `title`, `keys`, `files`, `methods`, `tables`, `tests` |
| `requests.jsonl` | a pull request: `number`, `at`, `keys`, `title`, `ticket_title`, `summary`, `cause`, `region`, `broke`, `hidden` |
| `sql.json` | the SQL objects by name, and the ones each change touched |
| `code-words.db` | which file holds which word, at one commit; files changed since are read again |

The data holds words of tickets, so `data_dir` is gitignored. The page's own index is kept beside the data under
a name that changes when the data or the settings do.
