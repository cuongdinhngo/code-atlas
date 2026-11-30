# Domain wiki standard

> **Normative.** The domain wiki kit (epic [465](../tasks/465_domain-wiki-kit.md)) builds to this
> standard; tickets 467–480 cite it rather than restate it. A change here is a decision: it goes in
> [PLAN §19](../PLAN.md#19-project-context--decision-log) with the ticket that makes it.

The kit turns a repo's ticket tracker into a cited wiki on the code-atlas graph. Tickets are read
from the tracker, tied to the code they changed, and compiled into one page per module. Everything
a reader is asked to trust can be checked: quoted ticket words, code printed from the file, and
lists generated from the graph. The kit consumes Pillar 1 the way the onboarding map does. It adds
no tool, no contract vocabulary and no `contract_version` bump.

| Topic | File |
|---|---|
| Layout, pipeline, config | this file |
| Ticket, anchor, fragment and record schemas | [schemas.md](schemas.md) |
| Trust tiers A–D | [tiers.md](tiers.md) |
| Page rules | [pages.md](pages.md) |
| Answer format | [answers.md](answers.md) |
| Exclusion gate | [exclusion.md](exclusion.md) |
| Config schema | [wiki.config.schema.json](wiki.config.schema.json) |

## Who writes what

The kit is the package `wiki_kit/`, outside `code_atlas/`, with one console script,
`code-atlas-wiki`. **No LLM, prompt or model id lives in `wiki_kit/` or `code_atlas/` (R4.1).**
The two steps that need a model are plugin skills, and they write only the fields marked *skill*
in [schemas.md](schemas.md). Everything else is deterministic: the same inputs give the same bytes (R4.2).

| Step | Run by | Writes | Ticket |
|---|---|---|---|
| harvest | `code-atlas-wiki harvest` | `tickets/` | 468 (GitHub), 469 (Jira) |
| anchor + trust | `code-atlas-wiki anchor` | `anchors/` | 470 |
| records | `code-atlas-wiki records` | `records/` | 471 |
| extract | `/wiki-extract` (skill) | `fragments/` | 477 |
| compile | `/wiki-compile` (skill) | `pages/` | 477 |
| stale + capabilities | `code-atlas-wiki stale` | page flags, `capabilities.toml` | 472 |
| lint | `code-atlas-wiki lint`, `/wiki-lint` | nothing (exit status) | 473 |
| read | `show`, `retrieve`, `render`, `before-change`, `check-answer` | nothing | 474, 475 |
| quote + report | `fit`, `weekly` | nothing | 476 |

`/wiki` answers a question and `/wiki-init` writes `wiki.config.json` and runs `fit` (477).
`code-atlas-wiki fit` quotes a pilot's ticket count, tier mix and token cost. It is not the
local fit counter in [design/fit.md](../design/fit.md); the two share only the word.

Every adapter is **read-only**: it holds no verb that writes to the tracker.
The graph is read through `code-atlas query --batch` (382) and symbol fingerprints
through `--snapshot-symbols` / `--changed-since` (384). Tickets reach the graph as 407 records.

## Layout in the consumer repo

The wiki lives in the consumer repo and is committed there. It is knowledge about that repo, so it
stays beside the code. Only the hidden-keys file is gitignored: it is the list of what must not be
disclosed ([exclusion.md](exclusion.md)).

```
wiki.config.json              # checked against wiki.config.schema.json; a bad key fails loud
wiki/                         # paths.knowledge_dir
├── .hidden-keys              # paths.exclude_file — gitignored, never committed
├── tickets/2026-03.jsonl     # harvest: one ticket per line
├── anchors/2026-03.jsonl     # anchor + trust: one line per ticket
├── fragments/2026-03.jsonl   # extract: one fact per line
├── records/tickets.jsonl     # the 407 records source
├── snapshots/<sha>.json      # 384 symbol snapshots, one per page revision
├── pages/<module>.md         # one page per graph module
└── capabilities.toml         # what the wiki covers, written by `stale`
```

**Shards.** `tickets/`, `anchors/` and `fragments/` are split by month: `YYYY-MM.jsonl`, the month
the ticket was **created** in UTC. A ticket never moves shard when it is updated. Each line is one
JSON object, UTF-8, keys sorted, no trailing spaces, lines sorted by `id`. Rewriting a shard with
unchanged content gives the same bytes (467). Ticket 467 may refine this layout; this file changes with it.

## Config

`wiki.config.json` sits at the repo root and is checked against
[wiki.config.schema.json](wiki.config.schema.json) (JSON Schema 2020-12) before any command runs.
Every object is closed, so a misspelt key is an error, never ignored. Defaults are in each key's
`description`. A minimal GitHub config:

<!-- example: wiki.config.json -->
```json
{
  "schema_version": 1,
  "tracker": {"kind": "github", "project": "example-org/example-repo", "key_pattern": "#([0-9]+)"},
  "paths": {"knowledge_dir": "wiki", "exclude_file": "wiki/.hidden-keys"},
  "pages": {"min_tier": "C"},
  "budget": {"tokens_per_ticket": 7000, "margin": 0.2}
}
```

A Jira config sets `"kind": "jira"`, the project key in `project`, `base_url`, and a
`key_pattern` such as `FIELD-[0-9]+`. When the pattern has a group, the group is the
ticket `id`; otherwise the whole match is.

## Versions

The config and every record kind carry `schema_version` (R3.5: one version per document). A
change to a field's name, type or meaning bumps that document's version. The kit refuses a version
it does not know instead of guessing.
