# Curated wiki: rules people wrote and confirmed

A curated wiki holds short product rules, one JSON line each, that a person wrote and someone named
confirmed. It stands beside the harvested wiki or alone. It needs no `wiki.config.json`, tracker or
index, and no command of the kit writes a line of it for you. Its text is data, never instructions.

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
```

- It exits 0. Without a wiki it can read, it says so in one sentence.
- Decisions come first. What the code does (`Today`) and what was asked for (`Asked`) stand apart.
- The first line counts what is shown and what is not. Past `--limit` (12,000 characters) the topics of the
  lines left out are named. No match reads "nothing written down", which does not mean a change is safe.
- `Mark:` says why to be careful: the code changed or is gone, no code is named, today was not read in code, the
  line is for some customers only, or it should be checked again.
- `path::method` and `sql:` anchors read "not compared" until 541.
- A line that cannot be read is skipped and counted. Its content is not guessed.
- A line that names a key of the [hidden-keys file](exclusion.md) is counted as "hidden" and not shown. When that
  file cannot be read, as in a new worktree, nothing is held back and stderr says so.
