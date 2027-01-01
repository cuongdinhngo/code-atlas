---
id: 557
slug: version-option
title: "code-atlas --version prints the version"
phase: 2
milestone: "Wiki kit"
status: done
depends_on: [549]
---

# 557 — code-atlas --version prints the version

**Problem.** `code-atlas --version` started the MCP server and waited on stdin. `code-atlas-wiki --version` was a usage error.

**Change.** Both print `<command> <version>` and exit 0. `code-atlas --version` starts without the MCP library and reads no config, and
`code-atlas --help` names the option.

## Acceptance criteria
- AC1 — `code-atlas --version` and `code-atlas-wiki --version` print the version and exit 0, and no `.code-atlas` folder is made.
  `tests/test_help_prints_usage.py`.
