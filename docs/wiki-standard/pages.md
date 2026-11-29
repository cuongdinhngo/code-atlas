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
   a unit of prose with no citation fails.
2. **Quoted ticket words.** In quotation marks, with the ticket link. **lint:** the quote must be a
   byte-exact substring of that ticket ([schemas.md](schemas.md#ticket--ticketsyyyy-mmjsonl)).
3. **Code printed from the file.** A fenced block under a `path:start-end` caption, copied by the
   kit from the file at `revision`, never typed by a skill. **lint:** the block must equal those lines.
4. **Lists generated from the graph.** Callers, implementations, tables, records: produced by a
   command the kit runs, under a caption naming it. A skill does not edit them. **lint:** a re-run
   at `revision` gives the same list.

A free summary with no citation, a number nobody counted and code written from memory are refused.

## Order on the page

The order a developer accepted ([answers.md](answers.md)): the explanation first, then *Before you
change it*, then the evidence collapsed in a `<details>` block. Leading with the evidence was rejected
as unreadable.

## Tiers and exclusion on a page

- Every ticket citation carries its tier letter; a tier C citation reads *named, not linked*
  ([tiers.md](tiers.md)). **lint:** a citation of a ticket below `pages.min_tier` fails.
- **lint:** an excluded key anywhere on a page fails ([exclusion.md](exclusion.md)).

## Stale pages

`code-atlas-wiki stale` (472) compares the symbols a page cites with the 384 snapshot taken at the
page's `revision`. A cited symbol whose body changed flags its section **strong**; a cited file
that changed with no cited symbol changed flags it **weak**. The flag is written on the page; the
text is not rewritten until the next compile.

## No repo-specific code

A page is made from the config and the skills alone. A rule that only fits one repo belongs in
that repo's config, never in `wiki_kit/` (R2, epic 465 K12).
