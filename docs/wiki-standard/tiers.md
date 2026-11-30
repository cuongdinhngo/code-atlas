# Trust tiers A–D

A tier says how firmly a ticket is tied to the code. `code-atlas-wiki anchor` (470) computes it
from signals it can count; **no model writes a tier** (epic 465, K5). The letters are the schema's
`$defs.tier` enum in [wiki.config.schema.json](../../wiki_kit/wiki.config.schema.json) and the record attribute
`tier` that 407's `records_filter` reads.

## Signals

- **Commit link.** A commit on the default branch whose message names the ticket by
  `tracker.key_pattern`, a merged PR whose title, body or branch names it, or a PR or commit the
  ticket links to. A commit on no default-branch history does not count.
- **Anchors.** The files, symbols and tables those commits changed, looked up in the graph at its
  current build. An anchor *resolves* when the graph still holds it.
- **Named identifiers.** Paths, qnames and table names in the ticket text that resolve in the graph.

The first tier whose rule holds is the ticket's tier.

## Tier A

Commit-linked, and at least `trust.a_resolved_share` (default 0.8) of its anchors resolve, at
least one of them a symbol or a table. The strongest source: the change is known and still in the code.

## Tier B

Commit-linked, with at least one anchor that resolves, but short of A: only files resolve, or too
few anchors do. The change is known; where it landed is coarse or has partly moved.

## Tier C

No commit link with a resolving anchor, but at least one identifier named in the ticket text
resolves. A page may cite it, labelled *named, not linked*: the ticket talks about the code, and
nothing shows it changed it. `pages.min_tier` set to `B` keeps tier C off pages.

## Tier D

Nothing resolves. The ticket stays in its `tickets/` shard and nothing else: no fragment, record
or page cites it, whatever `pages.min_tier` says.

## How the tiers are used

- Every citation of a ticket on a page or in an answer shows its tier letter.
- `fit` (476) prints the tier mix before a token is spent. The pilot's stop rule reads the A+B
  share ([epic 465](../tasks/465_domain-wiki-kit.md), K12): it is written there and not repeated here.
- A tier is recomputed on every `anchor` run, so a refactor that moves the code can lower it.
