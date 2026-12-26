# Redaction

`redaction.mode` decides what a harvest keeps of a ticket's text. It works beside the
[exclusion gate](exclusion.md): a hidden ticket appears in no form, a redacted one keeps its link to the code.

| Mode | Text on disk | Extraction |
|---|---|---|
| `off` (default) | as the tracker gives it | allowed |
| `redact` | the text, with placeholders for the sensitive values found | allowed |
| `code-only` | none | refused |

## Rules for every mode

- A message, a log line or an error names a field and a reason, never a ticket's value.
- `harvest.json` records the mode and the patterns. Under other ones, or when a stored ticket holds a term
  listed since, every command that reads the shards refuses until the next `harvest`.

## `redact`

**It lowers the risk and does not guarantee removal.** Patterns cannot find every name written in free text.
Use `code-only` for data that must not be stored.

| Replaced | By |
|---|---|
| terms in `terms_file` | `Person A`, `Customer A`, `Site A` |
| names after a title (`Mr`, `Dr`…) or a role word (`resident`, `patient`, `client`, `first name`…) | `Person A` |
| names in a mention, and the ticket's comment authors, wherever its text repeats them | `Person A` |
| passwords, tokens, keys, logins in a url · email · phone · date of birth · street address | `[credential]` · `[email]` · `[phone]` · `[date-of-birth]` · `[address]` |
| the repo's own `patterns` | `[name]` |

- It covers the title, body, comments, labels and changelog, in memory, before anything is written. `type` and
  `state` lose listed terms only. `id`, `url`, `links` and dates are never changed.
- **One value, one placeholder, within one ticket.** Letters start again in each ticket: a placeholder that
  matched across tickets would let a reader collect everything about one person. No map is stored.
- **Code comes through**: paths, qualified names, ticket keys, commit ids and versions. A pattern may replace
  a bare word (`McAdam`, `customer_123`) only whole. A listed term, a credential and an email always win, and a
  term inside a path, a symbol or a url replaces all of it.
- Titles, role words and addresses are English. A date is a birth date only near a word that says so.
- `harvest` prints how many values per category, never one of them nor where it was.
- `lint` reports `sensitive` on a fragment or a page line that holds such a value, names aside; `show` refuses the page.
  A quote is checked against the redacted text.

**Terms file.** `redaction.terms_file` is held to the [hidden-keys rule](exclusion.md): missing, tracked by git
or not ignored stops every command (exit 6). One line per person, customer or site, other names after `|`:

```text
# comment
person: Jane Example | Janie
customer: Example Care
site: Example House
```

A term matches at any case and across `.`, `_`, `-` or camel case. List a term that is part of
`tracker.project` or `base_url` and the kit refuses: every id and url would repeat it. Without a terms file
`harvest` runs and says what it cannot look for.

**Patterns.** `"patterns": [{"name": "health-number", "regex": "\\b[A-Z]{3}[0-9]{4}\\b"}]`: Python regular
expressions, each replaced by its name in brackets.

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

The next `harvest` rewrites `tickets/` and drops older titles and unresolved names from `records/` and
`anchors/`. `code-only` removes `fragments/`; `redact` gives each fragment its ticket's placeholders, and removes one
whose quote is no longer in the text. A path or symbol that came from a commit stays, even if it holds a
term. Three places cannot be cleaned, and `harvest` says so:

- **git history** holds what was committed before. Rewriting it is a person's decision.
- **the code-atlas index** holds record titles until the next build.
- **pages** are kept; `lint` names those to delete or the lines to fix.

If the tracker cannot be read, nothing on disk changes and the other commands keep refusing.
