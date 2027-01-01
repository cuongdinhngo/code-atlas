---
id: 549
slug: ask-the-curated-wiki
title: Ask the curated wiki before a change, and record what was shown
phase: 2
milestone: "Wiki kit"
status: in-progress
depends_on: [546, 548]
---

## Goal

In a repository with a curated wiki (`wiki/domains.json`) a person or agent asks the wiki once for a piece of work, after the
cause is found and before the fix is written. The machine records what was asked and what was shown. This ticket is the command,
the record and one switch; the hooks and the report are later tickets.

## Scope / Deliverables

**Two rules above all others.** Any doubt or error lets the work go on. Without `wiki/domains.json` nothing changes: no record.

**1. `code-atlas-wiki ask --question N [--before TEXT] [--not-clean TEXT] [--repo CHECKOUT] <file | path::method | table | SQL object> ...`**

- At least one target that is a file, method, table or SQL object. A plain word may be added but is not enough alone. A target that
  does not exist yet (a new file) is accepted and recorded as new.
- `--question` is 0 to 5. For 1 to 5 `--before` is required: what the author would do without the wiki. It names at least one place
  in the code, as `path::method`, `path:line`, a table or an SQL object, and the command checks that the place exists.
- Nothing about the wiki is shown before the input is complete, not even how many lines there are. A wrong call gets only the usage.
- At most ten lines in full; the others as id and topic, marked "id only". For each line whether its code changed since it was
  checked, or "not compared" with the reason.
- "No line found" is a valid answer and counts as asked. A second `ask` adds to the record and never changes the first.
- One sentence reminds the author to put nothing private into `--before`.
- `--repo` names the checkout; without it, the current folder. It works without an index.
- The session id follows one rule, also for the later hooks, which see only the host's own id while a command sees `CA_SESSION` first.

**2. The record.** A local store beside the index, in the main checkout, also for work in a linked worktree. Never committed, never
sent. One entry per `ask`: id · time · hashed session · branch or "detached" · checkout · ticket key found in the branch name by a
pattern the repository may set · role, if given · targets · question · `before` and its time · ids shown in full · ids shown as
"id only", and when one was opened later · for each id the first time it was shown in this work · ids with changed code, or "not
compared" · application files already changed, compared with the point where the branch left the main branch, not with HEAD ·
`--not-clean` text · state of the switch · hash of the wiki files · tool version · characters shown · error.

- It never says "used" or "helped".
- Two processes may write at the same time without losing or damaging an entry.
- `ask --export` prints the entries as JSON lines.

**3. The switch.** A setting per machine, default as today. Switched on, `read_symbol`, `find_references`, `impact`,
`before-change` and `brief` show nothing about the curated wiki: no lines, ids, number or note. `ask`, `rules` and `rules-check`
still do.

## Acceptance criteria

- AC1. Without `wiki/domains.json`, `ask` writes no record.
- AC2. With the switch at its default, the answers of the five tools are byte for byte what they were.
- AC3. Extra keys in `wiki/domains.json` change nothing in `rules-check`.
- AC4. Question 2 without `--before`, or with a place that does not exist: usage only, nothing about the wiki, no entry.
- AC5. Only a plain word: no entry.
- AC6. No line found: an entry is written.
- AC7. Twelve lines found: ten in full, two as "id only".
- AC8. A later `ask` leaves the first entry unchanged; a line keeps its first showing time.
- AC9. An `ask` after a committed edit lists that file as already changed.
- AC10. Two processes ask at the same time: two whole entries.
- AC11. An `ask` in a linked worktree is in the record of the main checkout.
- AC12. The switch is on: none of the five tools shows a number, id or line, on any path, errors included.
- AC13. `CA_SESSION` is set: the record also holds the host's own id, so a hook can find the session.
- AC14. `--before` with a table or an SQL object as its place is accepted.

## Constraint

- No language branch in the core (R1.1); `store.py` alone touches SQLite (R1.4); no network, no model.
- Each criterion is a test that fails first. Made-up data only.
