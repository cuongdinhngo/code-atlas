---
name: wiki-init
description: >-
  Set up the domain wiki in a repo: write wiki.config.json from a few answers, record which tickets
  must stay hidden, then read the tracker and print what extraction would cost. Use once per repo,
  before /wiki-extract. Spends no model tokens beyond this conversation and writes no tracker data back.
---

# /wiki-init — config, hidden tickets, then the quote

Everything below writes inside the repo only. The tracker is read, never written.

## 1. Refuse to overwrite

If `wiki.config.json` already exists at the repo root, do not touch it. Run
`code-atlas-wiki config` on it, show what it prints (or the bad keys it names), and stop. To change
a config the person edits the file.

## 2. Ask these things, and only these

- `tracker.kind`: `github` or `jira`.
- `tracker.project`: GitHub `owner/name`, or the Jira project key.
- `tracker.key_pattern`: a regular expression for one ticket key. GitHub: `#([0-9]+)`.
  Jira: for example `[A-Z][A-Z0-9]+-[0-9]+`.
- Jira only, the scope: "The whole project, or only some epics and tickets? Give their keys." An epic
  brings its children and their sub-tasks.
- `redaction.mode`: "Does this tracker hold personal or customer data?" No: `off`, the text is stored as it
  is. Yes, one of two; if the person is not sure, `code-only`:
  - `code-only` stores no ticket text, only the code each ticket names. It allows `anchor`, `fit` and
    `records`, not `/wiki-extract`.
  - `redact` replaces the sensitive values it finds and allows `/wiki-extract`. Say that it lowers the risk
    and does not guarantee removal: patterns cannot find every name.

Every other key takes the schema's default. A `jira` tracker also needs `tracker.base_url`; the
config check names it if it is missing, so ask for it then and nothing else.

## 3. Write the config

Copy the template, replace each `<…>` with the answer (a JSON string), and write it as
`wiki.config.json`:

```json
{
  "schema_version": 1,
  "tracker": {
    "kind": "<tracker.kind>",
    "project": "<tracker.project>",
    "key_pattern": "<tracker.key_pattern>"
  }
}
```

For a scope, set `"schema_version": 2` and add to `tracker` the list or lists the person named, for
example `"scope": {"epics": ["FIELD-10"], "tickets": ["FIELD-42"]}`. Leave `scope` out for the whole project.
For `code-only`, set `"schema_version": 2` and add `"redaction": {"mode": "code-only"}` beside `tracker`.
For `redact`, also set `"terms_file": "wiki/.sensitive-terms"` in it. The person writes that file, one
`person:`, `customer:` or `site:` line each: do not ask for the names here and do not read the file. Add its path to
`.gitignore`. For a number format of their own, such as a customer number, add
`"patterns": [{"name": "customer-number", "regex": "…"}]`.

## 4. Ask which tickets must stay hidden

Ask: "Which tickets must never reach the wiki (a security report, a customer's incident)? Give their
ids, or say none." Write the answer to the hidden-keys file, `wiki/.hidden-keys` unless the config
sets `paths.exclude_file`: one ticket id per line (`123` for a GitHub `#123`, the key for Jira).

- An empty file only on an explicit "none". If the person has not answered, ask again.
- Never add an id yourself, from a label, a title or a guess.
- Add the file's path to `.gitignore`, then confirm with `git check-ignore`. It must never be
  committed: the file is the list it protects.

## 5. Run the four commands

Run these in order from the repo root and stop at the first failure, naming its exit code. `anchor`
reads the code graph, and so does `harvest` under `code-only`: if one says there is no index, build one with `code-atlas-build` and start the
block again. A Jira login comes from the `JIRA_EMAIL` and `JIRA_API_TOKEN` environment variables.

```sh
code-atlas-wiki config
code-atlas-wiki harvest
code-atlas-wiki anchor
code-atlas-wiki fit
```

## 6. Stop at the quote

Show `fit`'s output as it is: the scope if it prints one, the ticket count, the share linked to a commit, the tier mix and the
quote in tokens. Say that extraction spends that many tokens, and wait for the person's go. Do not
start `/wiki-extract` yourself. If it prints `extraction: refused` instead of a quote, say why and stop.
