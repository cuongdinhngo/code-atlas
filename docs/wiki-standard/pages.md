# Page rules

A page is what a developer reads before touching a module. Of what the wiki held, **only checkable
output stayed right**: quoted ticket words, code printed from the file and lists generated from the
graph were exact, while free-text summaries misled (epic 465). These rules keep a page to the first
three kinds. `code-atlas-wiki lint` (473) enforces every rule marked **lint**.

## One page per module

- A page covers one module as the graph defines it (`impact_modules`), at `pages/<module>.md`.
- The page starts with a front-matter block: `module`, `revision` (the commit the graph was built
  at), `tickets` (the ids it cites, sorted) and `kit` (the `code-atlas-wiki` version).
- A module with no fragment from a ticket at or above `pages.min_tier` gets no page.

## What a page may contain

1. **Prose that cites.** A sentence or bullet in the skill's words, ending with at least one
   citation: a ticket link `[FIELD-123](url)` whose fragment backs it, or a `path:line`. **lint:**
   a unit of prose with no citation fails. A unit is a bullet, a table row, or a sentence of a
   paragraph (it ends at `.`, `!` or `?` and a space); headings, fences, captions, stale flags and
   lines that are only HTML are not prose. A link backs a unit only when its ticket has a fragment
   for the page's module.
2. **Quoted ticket words.** In quotation marks, with the ticket link. **lint:** the quote must be a
   byte-exact substring of that ticket ([schemas.md](schemas.md#ticket--ticketsyyyy-mmjsonl)).
3. **Code printed from the file.** A fenced block under a `path:start-end` caption, copied by the
   kit from the file at `revision`, never typed by a skill. **lint:** the caption is the line just
   above the fence, and the block must equal those lines of the file at `revision`.
4. **Lists generated from the graph.** The output of `before-change`, under the caption line
   `` `code-atlas-wiki before-change SUBJECT...` `` in the exact form `render` prints it. A skill does
   not edit the list. **lint:** it re-runs `before-change` and the block must equal the list it
   prints, stale-flag lines aside (`stale` rewrites those after compile). A list is not re-run when
   the graph is at another revision than the page's or cannot answer; `lint` counts it on its own
   line, `graph lists: <n> re-run | <m> not re-run (…)`, printed only when a page holds a list.
   A not-re-run list is never a pass.

A free summary with no citation, a number nobody counted and code written from memory are refused.

`code-atlas-wiki lint` writes nothing and exits 11 on any finding, one `path:line rule` line each,
never naming an excluded key. It also prints coverage, the share of tickets at or above
`pages.min_tier` that a page links; coverage never fails. `lint --retest A..B` (two full commit ids)
checks only the pages citing a file that changed between A and B, a fragment anchor resolved
through the page's snapshot; an anchor it cannot resolve checks the page. The key scan, fragments
and coverage always run whole.

## Order on the page

The order a developer accepted ([answers.md](answers.md)): the explanation first, then *Before you
change it*, then the evidence collapsed in a `<details>` block. Leading with the evidence was rejected
as unreadable.

## Tiers and exclusion on a page

- Every ticket citation carries its tier letter; a tier C citation reads *named, not linked*
  ([tiers.md](tiers.md)). **lint:** a citation of a ticket below `pages.min_tier` fails.
- **lint:** an excluded key anywhere on a page fails ([exclusion.md](exclusion.md)).

## Stale pages

`code-atlas-wiki stale` (472) judges what each section cites against the 384 snapshot taken at
the page's `revision` (`snapshots/<revision>.json`; `stale` writes the graph revision's when absent).
A section runs from its heading to the next; text before the first heading is the top section.
It cites the `path:line` files outside fences and link URLs, the tickets its links name, and the
`anchors` of those tickets' fragments for the page's module (a snapshot file is a cited file,
anything else a cited symbol).

- **strong** — a cited symbol's body or signature changed, or it was removed.
- **weak** — no strong, and a cited file changed in any way, or a cited symbol moved or cannot be
  judged: an unknown is never read as unchanged.

The flag is one line after the section's heading, `> **Stale (strong)** since `<rev>`: ...`,
naming what changed; a rerun replaces it and a cleared section loses it. The text is not
rewritten until the next compile. A page without front matter, `module` or a full `revision`, a
missing snapshot or an unexpected graph answer fails the run (exit 8) before anything is written.

## No repo-specific code

A page is made from the config and the skills alone. A rule that only fits one repo belongs in
that repo's config, never in `wiki_kit/` (R2, epic 465 K12).
