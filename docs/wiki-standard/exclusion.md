# Exclusion gate

Some tickets must never reach the wiki: a security report, a customer's incident. Keeping them off
pages by habit failed before lint refused them (epic 465), so the gate is a file the kit cannot run
without, and a check that fails the build.

## The hidden-keys file

- Path: `paths.exclude_file`, default `wiki/.hidden-keys`.
- Format: 407's `exclude` format, so the same file feeds both. One ticket `id` per line
  ([schemas.md](schemas.md#ticket--ticketsyyyy-mmjsonl)): `FIELD-123`, or `123` for GitHub's `#123`.
  `#` starts a comment, inline too, and blank lines are skipped — which is why no `id` holds a `#`.
- A match is exact. Patterns and keys derived from labels are 471's to decide, not this standard's.
- A person fills it: whoever knows which tickets are sensitive. The kit never adds or removes a key.
- It is gitignored. A committed copy would publish the very list it protects, so the kit refuses
  to run while git tracks the file.

## What it guarantees

1. **A missing file stops every command** with a non-zero exit. An empty file is how a repo says
   "nothing is hidden"; a missing one is never read as that.
2. **An excluded ticket is dropped when it is read**, before anything is written. It reaches no
   shard, anchor, fragment, record, page, answer, log line or count: `fit`, `weekly` and lint's
   coverage do not count it either.
3. **A key added later is purged** on the next run, from every file under `paths.knowledge_dir`.
   Until then lint fails.
4. **lint and `check-answer` refuse any excluded key** found in any file the kit wrote or in any
   answer, including a mention inside another ticket's quote.
5. 407 drops the same ids from the index (`exclude`), so no code-atlas tool lists them either.

## Where it is checked

| Check | Ticket |
|---|---|
| file present, untracked; drop on read; purge | 471 |
| lint over every written file | 473 |
| `check-answer` over every answer | 475 |
