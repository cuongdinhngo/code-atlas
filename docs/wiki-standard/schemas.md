# Schemas — ticket, anchor, fragment, record

Four record kinds, one JSON object per line ([layout](README.md#layout-in-the-consumer-repo)).
Every kind carries `schema_version` (an integer, `1` today) and is closed: a field not listed here
is an error. **Writer** says who fills a field: an *adapter* (468, 469), *anchor* (470), *records*
(471) or a *skill* (477). A skill fills only the fields marked *skill*; lint checks each one.

Times are ISO 8601 in UTC (`2026-03-04T05:06:07Z`). Lists are sorted and hold no duplicates, so
the bytes do not depend on the order the tracker returned them in.

No field holds a person: no author, assignee or reporter. No later step needs one, and a name is
personal data the wiki would then publish.

## Ticket — `tickets/YYYY-MM.jsonl`

What the tracker says, as text. Writer: adapter. Both adapters pass one shared schema test (469).

| Field | Type | Required | Meaning |
|---|---|---|---|
| `schema_version` | integer | yes | `1` |
| `id` | string | yes | the ticket key: `FIELD-123` for Jira, the number alone (`123`) for GitHub, shown as `#123`. Never holds `#`, which starts a comment in 407's `exclude` file |
| `source` | `github` \| `jira` | yes | the adapter that read it |
| `url` | string | yes | the ticket's web page |
| `type` | string | yes | the tracker's own type: `issue`, `pull_request`, `bug`, `story`, … |
| `title` | string | yes | |
| `body` | string | yes | plain text; Jira ADF converted to text by the adapter; may be empty |
| `state` | string | yes | the tracker's state name, as it prints it; GitHub's merged PR reads `merged` |
| `created`, `updated` | string | yes | times |
| `labels` | list of string | yes | may be empty |
| `comments` | list of `{created, body}` | no | absent when `harvest.comments` is false |
| `changelog` | list of `{at, field, from, to}` | no | field changes; absent when `harvest.changelog` is false |
| `links` | list of `{rel, target}` | no | links the tracker itself records: a PR, a commit, another ticket |
| `named` | list of string | no | only under [`code-only`](redaction.md): the names in the text that the graph resolves, as it spells them; `title`, `body` and `labels` are then empty, `comments` and `changelog` absent |

**GitHub** (468) reads `gh api --method GET --paginate` on the repo's issues (PRs included),
issue comments and issue events. `type` is `issue` or `pull_request`; `state` is `open`,
`closed`, or `merged` for a merged PR; a null body is `""`, any other text is kept as GitHub
returns it. `changelog` maps the events `renamed`, `labeled`, `unlabeled`, `milestoned`,
`demilestoned`, `closed`, `reopened` and `merged`; every other event is skipped. `links` holds
`{"rel": "commit"}` for the commit a `referenced`, `closed` or `merged` event names. `comments`
are the issue thread, not PR review comments. `since` keeps tickets created on or after it.

**Jira** (469) reads Cloud REST v3 `GET`s: `/search/jql` for the project's issues (sub-tasks included,
changelog expanded), and an issue's `/comment` or `/changelog` only when the embedded list is
truncated. `id` is the issue key; `type` is the issue type lower-cased; `state` is the status name;
`body` is the description's ADF read as text: every node of Atlassian's published schema, a card as
its url, an app block (`extension`) as its display text; `harvest` counts the blocks it read in part.
An unknown node kind fails the harvest, naming each kind and its tickets but no hidden one; so does a
non-ADF body. `changelog` keeps `status`, `resolution`, `summary`, `issuetype`, `priority`, `labels`,
`fixVersions`, `versions` and `components`, never an assignee or a custom field. `comments` skips one the tracker restricted or marked internal. `links` holds `{"rel": "ticket"}` for each issue link
(either direction) and the parent; no commit link. `since` keeps tickets created on or after it.

**Verbatim means this text.** A quote is checked against `title`, `body` and the comment bodies
exactly as stored here, after the adapter's conversion to text. A byte-exact substring match is
the only match; nothing is normalised again at lint time.

## Harvest state — `harvest.json`

One JSON object, present only when the config narrows (512) or redacts (513) the harvest. Writer: `harvest`,
last. `schema_version` is `1`; `scope`, `since`, `redaction` (the mode) and, under `redact`, `patterns` and `rules`
(the version of the built-in ones) are the config's, as harvested.
`anchor`, `records`, `fit` and `weekly` refuse any difference with the config; every other reader refuses
other redaction rules.

## Anchor — `anchors/YYYY-MM.jsonl`

Where a ticket touched the code, and how far to trust it. Writer: anchor. No skill writes here.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `schema_version` | integer | yes | `1` |
| `id` | string | yes | the ticket's `id` |
| `commits` | list of string | yes | full SHAs on the default branch that name the ticket (`tracker.key_pattern`) or that the ticket links to |
| `prs` | list of string | yes | PR URLs found the same way |
| `files` | list of string | yes | repo paths those commits changed that the graph indexes |
| `symbols` | list of string | yes | qnames those commits changed, read through the batch query (382) |
| `tables` | list of string | yes | `Table` qnames those commits or the ticket text name |
| `named` | list of string | yes | identifiers in the ticket text that resolve in the graph |
| `unresolved` | list of string | yes | identifiers that look like code and resolve to nothing |
| `tier` | `A` \| `B` \| `C` \| `D` | yes | [tiers.md](tiers.md) |
| `revision` | string | yes | the commit the graph was built at |

`symbols` holds no `Table`; `tables` holds those the commits changed and those the text names, and a
text-named one is also in `named`. [tiers.md](tiers.md#signals) says how each list is read.

## Fragment — `fragments/YYYY-MM.jsonl`

One fact a skill read in one ticket, with the words that say it. The fact is the claim; the
quote is the proof. Extraction with a verbatim quote per fact is what held up (epic 465).

| Field | Type | Required | Writer | Meaning |
|---|---|---|---|---|
| `schema_version` | integer | yes | skill | `1` |
| `id` | string | yes | skill | `<ticket id>/<n>`, `n` from 1 in reading order |
| `ticket` | string | yes | skill | the ticket's `id` |
| `fact` | string | yes | skill | one sentence, in the skill's words |
| `quote` | string | yes | skill | a verbatim substring of the ticket (see above) |
| `module` | string | yes | skill | the page it belongs on: a module from the ticket's anchors |
| `anchors` | list of string | yes | skill | the qnames, paths or tables of the ticket's anchor line this fact is about; a subset of them |

Lint (473) fails a fragment whose `quote` is not in its ticket, whose `anchors` are not a subset
of the ticket's anchor line, or whose ticket is tier D or excluded.

## Record — `records/tickets.jsonl`

One line per ticket of tier A, B or C: the shape 407's `records` block reads, so `impact`,
`find_references` and `read_symbol` list the ticket on the code it touched. Writer: records, which
refuses (exit 7) unless every ticket has exactly one anchor line; no line writes no file.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `schema_version` | integer | yes | `1` |
| `id`, `title`, `url` | string | yes | from the ticket; under `code-only` the title is the `id` |
| `targets` | list of string | yes | the anchor line's `symbols`, `files` and `tables`, then `named`, in that order; each listed once |
| `tier` | `A` \| `B` \| `C` | yes | from the anchor line |
| `state` | string | yes | from the ticket |

The consumer's code-atlas config reads it with this block (407, 413):

```json
{"records": {"sources": ["wiki/records/*.jsonl"], "kind": "ticket", "exclude": "wiki/.hidden-keys",
             "fields": {"id": "id", "title": "title", "url": "url", "targets": ["targets"]},
             "attributes": ["tier", "state"]}}
```

`records_filter` (`{"tier": ["A", "B"]}`) then narrows any answer to the stronger tiers.
