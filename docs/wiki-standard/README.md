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
| Redaction: what a harvest keeps of the text | [redaction.md](redaction.md) |
| Briefing: one page for the start of a ticket | [briefing.md](briefing.md) |
| Curated wiki: rules people wrote | [curated.md](curated.md) |
| Config schema | [wiki.config.schema.json](../../wiki_kit/wiki.config.schema.json), shipped in the kit |

## Who writes what

The kit is the package `wiki_kit/`, outside `code_atlas/`, with one console script,
`code-atlas-wiki`. **No LLM, prompt or model id lives in `wiki_kit/` or `code_atlas/` (R4.1).**
The two steps that need a model are plugin skills, and they write only the fields marked *skill*
in [schemas.md](schemas.md). Everything else is deterministic: the same inputs give the same bytes (R4.2).

| Step | Run by | Writes | Ticket |
|---|---|---|---|
| config check | `code-atlas-wiki config`, and before every command but the `rules*` ones | nothing (prints the resolved config) | 467 |
| harvest | `code-atlas-wiki harvest` | `tickets/` | 468 (GitHub), 469 (Jira) |
| anchor + trust | `code-atlas-wiki anchor` | `anchors/` | 470 |
| records | `code-atlas-wiki records` | `records/` | 471 |
| extract | `/wiki-extract` (skill) | `fragments/` | 477 |
| compile | `/wiki-compile` (skill) | `pages/` | 477 |
| stale + capabilities | `code-atlas-wiki stale` | page flags, `capabilities.toml` | 472 |
| lint | `code-atlas-wiki lint`, `--retest A..B`, `/wiki-lint` | nothing (exit 11 on a finding) | 473 |
| read | `show`, `retrieve`, `render`, `before-change`, `check-answer` | nothing | 474, 475 |
| curated wiki | `rules`, `rules --on TARGET` ([curated.md](curated.md)) | nothing | 540, 542 |
| curated wiki check | `rules-check`, `--stamp=ID,...` to renew ([curated.md](curated.md#checking)) | the named lines' fingerprints | 541 |
| curated wiki, before a change | `ask`, `ask --export` ([curated.md](curated.md#asking-before-a-change)) | `.code-atlas/asks.db` | 549 |
| curated wiki, end of a change | `rules-changed`, or before each push ([curated.md](curated.md#at-the-end-of-a-change)) | nothing | 543 |
| curated wiki, pull request section | `feedback` ([curated.md](curated.md#in-the-pull-request)) | nothing | 551 |
| quote + report | `fit`, `weekly` | nothing | 476 |
| briefing | `brief-build`, then `brief` or `brief-measure` ([briefing.md](briefing.md)) | `briefing/` (gitignored); the last two only their own index there | 530, 531 |

`/wiki` answers a question and `/wiki-init` writes `wiki.config.json` and runs `fit` (477).
`code-atlas-wiki fit` quotes a pilot's ticket count, tier mix and token cost. It is not the
local fit counter in [design/fit.md](../design/fit.md); the two share only the word.
`fit` reads `tickets/` and `anchors/` only and prices the tickets at or above `pages.min_tier`,
margin included. `weekly [--since YYYY-MM-DD]` compares `anchors/` with the copy committed before
that day (default: 7 days back) and names new tickets and moved tiers; neither prints a verdict.
`show MODULE` prints the module's page, refusing one that names a hidden ticket. `retrieve SUBJECT...` prints, as sorted JSON,
the records and fragments whose id, target, module or anchor is a subject or extends one at a separator.
`render SUBJECT...` prints them in [answers.md](answers.md) order. All three read `records/`, `fragments/` and
`pages/` only, drop hidden tickets and tiers below `pages.min_tier`, and fail (exit 10) on a bad row.
`render` also asks the graph for section 2 and says so when it cannot; `before-change` and `check-answer`
([answers.md](answers.md)) read the graph and `records/`, write nothing, and `check-answer` exits 12 on a refusal.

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
├── domains.json, domains/    # the curated wiki, written by people; no step of the kit writes here
├── harvest.json              # what the last harvest read; only when the config narrows or redacts it
└── capabilities.toml         # what the wiki covers, written by `stale`
```

**Shards.** `tickets/`, `anchors/` and `fragments/` are split by month: `YYYY-MM.jsonl`, the month
the ticket was **created** in UTC. A ticket never moves shard when it is updated. Each line is one
JSON object: UTF-8 with no `\u` escapes for printable text, keys sorted, compact separators (`,` and
`:`), `\n` after every line. Lines are in natural `id` order (`9` before `10`, `123/2` before
`123/10`); a duplicate `id` is refused. A shard with no lines is no file. Rewriting a shard with
unchanged content gives the same bytes (`wiki_kit/shards.py`, 467).

**`capabilities.toml`** holds `schema_version = 1`, the graph `revision`, then one `[[capability]]`
per page in page-file order: `name` (the page's module, one page per module), `page`, `revision`, `stale` (`none`, `weak` or
`strong`), and the sorted `paths`, `symbols`, `strong` and `weak` it cited or flagged. `name` and
`paths` are the shape onboarding's capability table already reads. A rerun gives the same bytes.

## Config

`wiki.config.json` sits at the repo root and is checked against
[wiki.config.schema.json](../../wiki_kit/wiki.config.schema.json) (JSON Schema 2020-12) before any
command runs; a bad config exits 1 and names every bad key. Every object is closed, so a misspelt key
is an error, never ignored. An absent optional key takes the schema's `default`, and
`code-atlas-wiki config` prints the result. A minimal GitHub config:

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
ticket `id`; otherwise the whole match is. Jira reads its login from the environment variables
`JIRA_EMAIL` and `JIRA_API_TOKEN`, never from the config.

**Scope** (512, Jira, `schema_version` 2). `tracker.scope` names the only tickets a harvest reads:

```json
"scope": {"epics": ["FIELD-10"], "tickets": ["FIELD-42"]}
```

An epic means the epic, its children and their sub-tasks; the two lists are a union; `since` applies on top.
A key that is missing, unreadable or not an epic fails the harvest and is named. Jira silently leaves out a
child this login may not read. A ticket that leaves the scope leaves `tickets/`, `anchors/` and `records/` at
the next harvest; its fragments stay, `lint` reports them and no read shows them. After a scope or `since`
change, `anchor`, `records`, `fit` and `weekly` refuse until that harvest. `fit` prints the scope: its link
rate and tier mix are about those tickets, not the project. The GitHub adapter refuses a scope.

**Redaction** (513, 514, `schema_version` 2). `"redaction": {"mode": …}`: `code-only` stores no ticket text;
`redact` replaces sensitive values and may take `terms_file` and `patterns`. Rules:
[redaction.md](redaction.md). Absent, or `off`, keeps the text.

## Versions

The config (1 to 3; scope and redaction need 2, `briefing` needs 3) and every record kind carry `schema_version` (R3.5: one version per document). A
change to a field's name, type or meaning bumps that document's version. The kit refuses a version
it does not know instead of guessing.
