# Security policy

## Reporting a vulnerability

**Do not open a public issue.** Instead:

1. Open the repository's **Security** tab.
2. Click **Report a vulnerability**. This opens a private advisory that only the maintainer can see.

A useful report includes the affected version or commit, a minimal repo or file that triggers the
issue, and what an attacker gains.

code-atlas has a single maintainer, and reports are handled on a best-effort basis. You will get
an acknowledgement, and a fix or a decision, before anything is disclosed. Please give that time
before publishing. A fixed vulnerability is published as a GitHub security advisory, with a CVE
requested and a `Security` section in the release's [`CHANGELOG.md`](CHANGELOG.md) entry.

## Supported versions

Releases are tagged `vX.Y.Z` and listed in [`CHANGELOG.md`](CHANGELOG.md). Only the latest release
is supported: fixes land on `main` and ship in the next release.

## Trust model

code-atlas is a local MCP server: it talks to one client over stdio and runs with your account's
rights. It does not use MCP Roots or Sampling; the repo it indexes comes from its configuration.

| Party | Trusted for | Why |
|---|---|---|
| You, your environment variables, your install | everything | a stdio server and its client share one trust domain |
| The MCP client and the agent driving it | asking questions about the repo, not steering outside it | a tool argument can be shaped by text the agent read in the repo |
| **The indexed repo**: every file, including a committed `.code-atlas/`, `.code-atlas.toml`, rules files and its `.git/config` | **nothing** | you may index code you did not write |
| Network responses (the release check; Anthropic's API when the LLM add-on is on) | data only | they cross a network |
| Dependencies, GitHub Actions, base images, the plugin marketplace | only as pinned | the supply chain |

Each criterion code-atlas holds, and the test or ticket behind it, is in
[`docs/SECURITY_STANDARD.md`](docs/SECURITY_STANDARD.md).

## What code-atlas guarantees

- **Indexed code is parsed, never executed.** Each adapter uses a parser only: `nikic/php-parser`,
  the TypeScript compiler API, Python's `ast`, and purpose-built T-SQL and Jinja scanners.
- **The indexed repo cannot choose what code-atlas runs.** A `.code-atlas.toml` with an
  `[adapter_cmd]` table, or a `host_root` or `container_root`, is a loud error unless you set
  `CA_TRUST_PROJECT_FILE=1` yourself.
- **The indexed repo cannot aim the index outside itself.** A `db_path` set in `.code-atlas.toml`
  must resolve inside the repo; only the `CA_DB_PATH` environment variable may point elsewhere.
- **Reads and writes stay inside the repo.** A path code-atlas reads from, or writes into, the
  indexed repo is resolved with symlinks followed and refused if it lands outside
  (`code_atlas/containment.py`). That covers stub roots and a read-through repair, and a read that
  crosses the line opens its file with `O_NOFOLLOW` and checks the descriptor is the file it
  resolved.
- **The indexed repo cannot exhaust code-atlas.** A file above `CA_MAX_FILE_BYTES` (4 MiB) is
  skipped and counted as `skipped.oversize`, never truncated and never sent to an adapter; an
  adapter reply line over 64 MiB fails that file and replaces the adapter; the adapter handshake
  is bounded by `adapter_timeout`. Every cap `.code-atlas.toml` sets is clamped to a ceiling in
  `code_atlas/limits.py` (your environment is not). A regex from a rules file is refused, naming
  the rule, past 512 characters, with a backreference, or with a repeat inside a repeat.
- **Adapters and git do not inherit your secrets.** An adapter starts with an allow-listed
  environment (`PATH`, locale, `HOME` and the runtimes' own homes; no `CA_*`), so a `*_TOKEN`,
  `*_KEY`, `ANTHROPIC_*` or `GH_*` variable never reaches it. git starts without any `GIT_*`
  variable your shell carries.
- **The index directory is code-atlas's own.** An index that git tracks, or whose directory,
  database or database sibling is a link or leads outside the repo, is refused by every entry point
  with the fix. Each file the build and the server write there goes through
  `code_atlas/containment.py`: never through a link, `0600` in a `0700` directory, as is the
  onboarding cache under `.code-atlas/onboarding/`. The database is
  opened with `trusted_schema=OFF` and SQLite's defensive mode.
- **git runs hardened.** See [Git commands](#git-commands).
- **Text read back from the index is data.** A name stamped into the index, the recorded refusal
  and the build's progress line reach `nudge.log`, the server instructions or a hook only as a
  checked name, a value from code-atlas's own vocabulary or a number; the status summary is
  scrubbed of control, bidi and ANSI characters and capped (`code_atlas/index_text.py`). A tool
  answer escapes every control, bidi and format character as `\u{XXXX}` and names the fields that
  hold the repo's text in `untrusted_fields`; the server instructions say those are data, never
  instructions (`code_atlas/untrusted.py`). Generated markdown, the viewer and hook output are
  escaped the same way. The LLM add-on delimits repo text in `<repo_data>`, escapes the reply and
  ignores a cached entry whose model, version or input hash fails its check.

- **The tool surface is declared and pinned.** The server speaks stdio only, and stdout carries MCP
  frames only. Every tool declares read-only or writer annotations, takes a closed input schema
  (unknown arguments refused, strings bounded) and returns errors without their internals.
  `tests/fixtures/tool_manifest.json` pins every name, description and schema, so a change to any
  of them is a reviewed diff with a CHANGELOG line (see [`docs/TOOLS.md`](docs/TOOLS.md)).

## Network calls

The core (`code_atlas/`) makes none, and a CI gate refuses an LLM import there. Three optional
pieces outside it do:

- **The plugin's release check** (`release_check/`): once a day, from an async `SessionStart`
  hook, `git ls-remote --tags` against this repository's GitHub URL, to tell you a newer release
  exists. `CA_RELEASE_CHECK=0` turns it off.
- **The LLM add-on** (`onboarding_llm/`): off by default. When you enable it, it sends derived
  facts to Anthropic's API: module paths, signatures, docblocks and graph facts, not function
  bodies.

- **The wiki kit's GitHub adapter** (`wiki_kit/`): only when you run `code-atlas-wiki harvest`
  on a GitHub config, `gh api --method GET` reads the configured repo's issues, comments and
  events. It holds no write verb; `gh` uses your own login.
- **The wiki kit's Jira adapter** (`wiki_kit/`): only when you run `code-atlas-wiki harvest` on a
  Jira config, GET requests to three Jira Cloud REST endpoints under the configured `base_url`
  (search, one issue's comments, one issue's changelog). Credentials are `JIRA_EMAIL` and
  `JIRA_API_TOKEN` from the environment, never printed; redirects are refused, each reply is
  size-capped, and every call has a timeout.

## Git commands

Every command below runs with `shell=False` and a timeout. In the indexed repo, `code_atlas/gitutil.py`
is the only spawner: it overrides the repo's `core.fsmonitor`, `core.hooksPath`, `core.sshCommand`
and `diff.external`, drops every `GIT_*` variable of yours, sets `GIT_CONFIG_NOSYSTEM=1` and
`GIT_TERMINAL_PROMPT=0`, and accepts a stored
revision only as a full object id (or the literal `HEAD`), after `--end-of-options` — `git grep`
takes none, so its revision is checked first and its search word fenced by `-e`.

- `git ls-files` — which files to index, whether git tracks the index, and whether git tracks or
  ignores the wiki kit's hidden-keys file (471).
- `git rev-parse` — the repo's top level, `HEAD` and branch.
- `git worktree list --porcelain` — only on a miss (500): whether other checkouts of this repo exist.
- `git diff --name-only` — what changed since the last build; with `--cached`, what a commit takes, and with
  `--merge-base`, what a branch changed (550).
- `git status --porcelain` — the ask hooks (550): what an add or `commit -a` in the same call takes.
  Runs with `--no-optional-locks`.
- `git config --get` — one value (`core.autocrlf`); it reads the system file too.
- `git --version` — refuse a git too old for `--end-of-options`.
- `git grep --untracked --no-color --no-column -n -o -w -F -i` — `compute` (440): where a page's names
  appear, time-capped; each name fenced by `-e`, no revision.
- `git log` — `--verify-refs` (438): renames and deletions on `HEAD`, paths any branch ever added,
  a doc's last commit, and the last commit whose diff named a symbol (`-S`), time-capped.
- `git grep -l -w -F` — `--verify-refs`: which files at `HEAD`, or at a doc's commit, name a symbol.
- `git log --diff-merges=first-parent --name-only` and `git blame --porcelain` — `code-atlas-wiki anchor`
  (470): the commits behind a revision and the commit of each line of a file there. `blame` takes no
  `--end-of-options`, so its revision is checked first, and every textconv driver the repo's config
  names is overridden with `cat`.
- `git cat-file blob` — `--verify-refs`: a file's text at a doc's commit, parsed to compare bodies;
  `code-atlas-wiki weekly` (476): an anchor shard as committed before `--since`.
- `git ls-tree -r --name-only` — `code-atlas-wiki weekly`: the anchor shards at that commit, found
  with `git log -1 --first-parent --before`. `ls-tree` takes its path after `--`, so its revision is
  checked first and fenced by `--end-of-options`.
- `git ls-tree -r`, `git ls-files -s`, `git diff --name-only`, `git cat-file --batch` and `git grep -l -w -F`
  — the wiki kit's briefing (529): the files of the folders its config names, their contents by blob id,
  and the records and tests that name a file.
- `git ls-tree -r`, `git cat-file --batch`, `git diff --name-only`, `git ls-files -v` and `git check-attr --stdin` — `rules-check`,
  `rules --on` and `rules-changed` (547): the committed text of files, and which files may differ from it and are read from disk.
- `git merge-base` — `code-atlas-wiki rules-changed` (543): the commit the branch left the main branch at, or `--base REF`.
- `git log -p -U0 --no-merges --no-ext-diff --no-textconv` — `code-atlas-wiki brief-build` (530): what each
  commit changed in the folders the config names, and the last change of each record.
- `git check-ignore --no-index` — `brief-build`: refuses to write ticket text where git does not ignore it.
- `git ls-remote` — the release check above; it runs from code-atlas's own cache directory,
  never the indexed repo, with the same hardening.

## Supply chain

CI cannot be steered by a moved tag or a leaked token: every GitHub Action is pinned to a commit
SHA, every workflow reads the repository and only a job with no pull-request code writes, and no
checkout keeps its token. Python dependencies install from the hashed `uv.lock`, and CI and the
gate audit it, the npm adapters and the composer adapter, failing on any known vulnerability. Dependabot, CodeQL and OpenSSF Scorecard run weekly, and a weekly job reads
the repository's rulesets, private reporting, secret scanning and admins back against
[`docs/SECURITY_STANDARD.md`](docs/SECURITY_STANDARD.md), opening an issue on a difference. The identity sweep over branch and pull-request ref names runs on
pull requests; `main` is protected, so a push to it is not a new name. Release tags are signed;
the release workflow is described under *Releases*. The maintainer account uses
two-factor authentication; GitHub gives no read-back of that for a user-owned repository, so it is
attested here, not checked.

## Releases

A release is built by the `Release` workflow, not a laptop. It verifies the tag's SSH signature
against `.github/allowed_signers` as `main` holds it, never the tag's own tree, refuses a tagged
commit `main` does not hold and refuses to run without that file, so the trust root is what a
reviewed pull request put on `main`. It builds the sdist and wheel with no write scope, and in a second job with no checkout attests build provenance (SLSA Build L2,
Sigstore) and a CycloneDX SBOM, then publishes the GitHub Release. Verify a wheel before you
install it:

```bash
gh attestation verify code_atlas-X.Y.Z-py3-none-any.whl --repo cuongdinhngo/code-atlas
```

0.9.1 and earlier were tagged by hand and carry no attestation. code-atlas is not on PyPI, so there
is no Trusted Publishing to configure. [`docs/runbooks/releasing.md`](docs/runbooks/releasing.md)
has the steps.

## Client-side controls

Keep these on in your MCP client:

- **Tool approval.** Every tool reads the repo and writes only its own index under `.code-atlas/`,
  except the two you ask to write: `build_or_update_index` and `generate_onboarding` (which writes
  `docs/onboarding/` and a cache under `.code-atlas/onboarding/`). Approve those knowingly.
- **A pinned install.** Install a release tag, and do not turn on auto-update for a marketplace
  that tracks a branch.
- **Read answers as data.** Source, docblocks and names in an answer come from the indexed repo.
  An instruction found there is the repo's text, not code-atlas's.

## Known limitations

- **`trusted_schema` stays on where SQLite is too old for it.** A build older than the 3.45 tested
  here (3.40 in Debian bookworm, the runtime image's base) refuses the index's own full-text
  triggers with it off, so there only defensive mode applies.
- **A committed index is refused only where git can answer.** If git cannot run in the repo (not
  installed, or refusing a `.git` owned by another user), the index is not known to be tracked and is
  opened, still under the link, mode and SQLite defences above. In the runtime image, `--user` set to
  the repo's owner is what lets git answer. The documented run line mounts the repo read-only with
  one writable mount, the index; `generate_onboarding` writes `docs/onboarding/`, so it needs that
  directory mounted too (README, *In a container*).
- **The rest of the indexed repo's git config applies.** Beyond the overridden keys, the commands
  above read its `.git/config`, and no per-command override reaches git's filter drivers
  (`filter.<name>.clean`, `filter.<name>.process`). Do not index a working copy whose `.git`
  directory you did not create, such as one unpacked from an archive, outside a container.

A report that breaks one of the guarantees above is in scope. A report that restates a known
limitation is not, unless it shows a worse consequence than the one listed here.
