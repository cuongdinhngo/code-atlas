# Redaction

`redaction.mode` decides what a harvest keeps of a ticket's text. It works beside the
[exclusion gate](exclusion.md): a hidden ticket appears in no form, a redacted one keeps its link to the code.

| Mode | Text on disk | Extraction |
|---|---|---|
| `off` (default) | as the tracker gives it | allowed |
| `code-only` | none | refused |

## Rules for every mode

- A message, a log line or an error names a field and a reason, never a ticket's value.
- `harvest.json` records the mode. Under another one, every command that reads the shards refuses until the
  next `harvest`, so no command reads rows kept under looser rules.

## `code-only`

Use it for data that must not be stored at all.

- **Kept:** `id`, `source`, `url`, `type`, `state`, `created`, `updated`, `links`, and `named`: the paths and symbols
  in the title, body and comments that resolve in the graph, spelled as the graph spells them. A pull
  request also keeps a `mentions` link to each kept ticket its text names.
- **Dropped:** `title`, `body`, `labels`, comments, the changelog, and every name that resolves to nothing.
- The text is read into memory and never written. Telling code from prose needs the graph, so `harvest`
  refuses without a current index, before it asks the tracker.
- `anchor`, `records`, `fit` and `weekly` work, with the tiers the full text gives at that revision. `unresolved` is empty; a
  record's title is its id. `fit` prints `extraction: refused` in place of the quote.
- `lint` reports `code-only` on every fragment and on every page that links a ticket; `show` refuses such a page.

## Turning it on

The next `harvest` rewrites `tickets/`, drops older titles and unresolved names from `records/` and `anchors/`,
and removes `fragments/`. It cannot clean three places, and says so:

- **git history** holds what was committed before. Rewriting it is a person's decision.
- **the code-atlas index** holds record titles until the next build.
- **pages** are kept; `lint` names those to delete.

If the tracker cannot be read, nothing on disk changes and the other commands keep refusing.
