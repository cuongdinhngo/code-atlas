# Jinja adapter (tier 1a — task 504)

Reads Jinja templates (`.j2`, `.jinja`, `.jinja2`; `x.html.j2` is read as `.j2`) with a purpose-built
scanner over the default delimiters — **stdlib only**, no `jinja2` import, so a template is never
executed or compiled. A template that does not scan returns `ok: false` with the line; the server
keeps serving.

## Launch

```bash
python adapters/jinja/index.py --file <path>
python adapters/jinja/index.py --server
CA_JINJA_CMD="python /abs/path/adapters/jinja/index.py --server"
```

`CA_JINJA_CMD` is the whole argv, `--server` included. Python ≥ 3.12, like the Python adapter; its own
`ruff` and `mypy --strict` run from `adapters/jinja/pyproject.toml` (R6.6).

## What it emits

| Construct | Emitted as |
|---|---|
| the template | `File`, qname the repo-relative path |
| `{% block x %}` | `Method` `<path>::x`; `scoped` / `required` as `modifiers` |
| `{% macro m(a, b=1) %}` | `Function` `<path>::m` with `params` (also inside a block) |
| `{% extends "p" %}` | `EXTENDS` from the File |
| `include` · `import` · `from … import` | `IMPORTS` from the File |
| `m(…)`, `alias.m(…)`, an imported name | `CALLS` from the enclosing macro, block or File, with `args` / `kwargs` |
| a non-literal template name | the edge at tier `DYNAMIC`, and `File.extra.unmodelled_resolution` `dynamic_import` |
| `<script>` bodies, and a whole `.js.j2` | `embedded` byte-offset regions handed to the JavaScript adapter |

An override is not a new kind. A child template `EXTENDS` its parent, so `find_implementations` lists the
children and `read_symbol` shows a bodiless block's `implemented_by`.

## Names

A template name is looked up as `<source_root>/<name>`, roots in order. The first that exists and stays
inside the repo is the target, as its repo path. Otherwise the edge names `/<name>` at `HEURISTIC` and
the resolver links it to the one file whose path ends with it; two such files, or none, stay unlinked.

## Not emitted

- `self.x()`, `super()`, `caller()`, `loop.*()` and the environment globals: builtins, never a link.
- A call inside `{% raw %}`, a comment or a string literal, a filter or test name, and a call on a
  template variable or a macro's own parameter.
- `arg_keys` (no keyed literal is read) and `extra.type` (a template declares no types).
- A custom delimiter set or extension tag: scanned as the defaults, so such a template can fail to scan.

## Why one syntax-error case

A template fails to scan only for an unterminated tag, expression, comment or `raw`; the registry holds
one fixture for the tag family and one for a comment. Everything else Jinja checks at compile time (a
stray `endif`) is tolerated, because an index should not refuse a half-edited file.
