"""One template → contract rows (the model is in the adapter README).

A template is its ``File``; a ``{% block %}`` is a ``Method`` and a ``{% macro %}`` a ``Function``,
both named ``<path>::<name>`` (a block and a macro of one name share it, told by kind). ``extends``,
``include``, ``import`` and ``from … import`` name other templates; a call is a ``CALLS`` from the
enclosing block or macro. Everything else in a template is data, and some of that data is script.
"""

from __future__ import annotations

import bisect
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .body_hash import stamp
from .expr import Call, Ex, closing, find_calls, is_op, literal, split_top, tokens
from .lexer import TemplateError, Tok, lex
from .names import resolve
from .regions import Piece, script_regions, whole_regions

# Jinja's own callables (designer docs): the default globals and the names a macro or a `for`
# body is given. None of them is a template's symbol, so none becomes a link.
BUILTIN_CALLABLES = frozenset(
    {"super", "caller", "varargs", "kwargs", "range", "dict", "lipsum", "cycler", "joiner"}
    | {"namespace", "loop", "self"}
)
# What opens a body an `{% end… %}` closes.
_OPENERS = frozenset(
    {"if", "for", "with", "block", "macro", "call", "filter", "autoescape", "apply", "trans"}
)
# Statements whose expressions can hold a call.
_EXPRESSION_TAGS = frozenset({"if", "elif", "for", "with", "do", "autoescape", "set"})
_TEMPLATE_OPTIONS = frozenset({"ignore", "with", "without"})
_SCRIPT_SUFFIXES = {".js": ".js", ".mjs": ".mjs"}
_TEMPLATE_SUFFIXES = (".j2", ".jinja", ".jinja2")
_FILE = "File"


def to_posix(path: str) -> str:
    return path.replace("\\", "/")


def _is_name(token: Ex, *values: str) -> bool:
    return token.kind == "name" and token.value in values


def _find(toks: list[Ex], value: str) -> int | None:
    return next((i for i, token in enumerate(toks) if _is_name(token, value)), None)


def _names_before(toks: list[Ex], stop: Callable[[Ex], bool]) -> list[str]:
    """The names a ``set`` / ``for`` target binds: every name before the first ``stop`` token."""
    for at, token in enumerate(toks):
        if stop(token):
            bound = [t for i, t in enumerate(toks[:at]) if i == 0 or not is_op(toks[i - 1], ".")]
            return [t.value for t in bound if t.kind == "name"]
    return []


def _failure(qpath: str, message: str) -> dict[str, Any]:
    return {"path": qpath, "ok": False, "error": message}


def _whole_suffix(qpath: str) -> str | None:
    """``.js`` / ``.mjs`` for ``app.js.j2``: a template that is script from its first byte."""
    stem, _, last = qpath.lower().rpartition(".")
    if f".{last}" not in _TEMPLATE_SUFFIXES:
        return None
    return _SCRIPT_SUFFIXES.get(f".{stem.rpartition('.')[2]}")


class _Template:
    def __init__(
        self,
        qpath: str,
        text: str,
        data: bytes,
        toks: list[Tok],
        roots: tuple[str, ...],
        declarations_only: bool,
    ) -> None:
        self.qpath = qpath
        self.text = text
        self.data = data
        self.toks = toks
        self.roots = roots
        self.declarations_only = declarations_only
        self.newlines = [i for i, char in enumerate(text) if char == "\n"]
        self.nodes: list[dict[str, Any]] = [
            {
                "kind": _FILE,
                "name": Path(qpath).name,
                "qualified_name": qpath,
                "file_path": qpath,
                "line_start": 1,
                "line_end": max(text.count("\n") + (not text.endswith("\n")), 1),
            }
        ]
        self.edges: list[dict[str, Any]] = []
        self.exprs: dict[int, list[Ex]] = {}
        self.macros: set[str] = set()
        self.aliases: dict[str, tuple[str, str | None]] = {}
        self.imported: dict[str, tuple[str, str | None]] = {}
        self.locals: set[str] = set()

    def line_of(self, at: int) -> int:
        return bisect.bisect_left(self.newlines, at) + 1

    def inner(self, index: int) -> list[Ex]:
        if index not in self.exprs:
            tok = self.toks[index]
            self.exprs[index] = tokens(self.text, tok.inner_start, tok.inner_end)
        return self.exprs[index]

    # -- edges ---------------------------------------------------------------------------

    def add_edge(
        self,
        kind: str,
        source: str,
        target: str,
        line: int,
        tier: str | None = None,
        call: Call | None = None,
    ) -> None:
        row: dict[str, Any] = {
            "kind": kind,
            "source_qname": source,
            "target_raw": target,
            "file_path": self.qpath,
            "line": line,
        }
        if tier:
            row["confidence_tier"] = tier
        if call is not None:
            self.add_arguments(row, call)
        self.edges.append(row)

    @staticmethod
    def add_arguments(row: dict[str, Any], call: Call) -> None:
        found = [literal(list(part)) for part in call.positional]
        row["args"] = [category for category, _ in found]
        if "string" in row["args"]:
            row["arg_strings"] = [
                value if category == "string" else None for category, value in found
            ]
        named = {name: literal(list(part)) for name, part in call.keywords}
        if named:
            row["kwargs"] = {name: category for name, (category, _) in named.items()}
            strings = {name: value for name, (_, value) in named.items() if value is not None}
            if strings:
                row["kwarg_strings"] = strings

    def mark_dynamic_import(self) -> None:
        extra = dict(self.nodes[0].get("extra") or {})
        extra["unmodelled_resolution"] = ["dynamic_import"]
        self.nodes[0]["extra"] = extra

    # -- template names ------------------------------------------------------------------

    @staticmethod
    def literal_name(expr: list[Ex]) -> str | None:
        """The template name an expression spells out as a string literal; None if computed."""
        if expr and all(token.kind == "string" for token in expr):
            return "".join(token.value for token in expr)
        return None

    def reference(self, kind: str, index: int, rest: list[Ex], cut: int | None) -> None:
        """Emit the edge a template name makes: a path, or DYNAMIC when the name is computed."""
        expr = rest if cut is None else rest[:cut]
        if not expr:
            return
        line = self.line_of(self.toks[index].start)
        name = self.literal_name(expr)
        if name is not None:
            target, tier = resolve(name, self.roots)
            self.add_edge(kind, self.qpath, target, line, tier)
            return
        stop = rest[cut].at if cut is not None and cut < len(rest) else self.toks[index].inner_end
        source = " ".join(self.text[expr[0].at : stop].split())
        self.add_edge(kind, self.qpath, source[:256], line, "DYNAMIC")
        self.mark_dynamic_import()

    # -- scans ---------------------------------------------------------------------------

    def statements(self) -> list[tuple[int, str, list[Ex]]]:
        out: list[tuple[int, str, list[Ex]]] = []
        for index, tok in enumerate(self.toks):
            if tok.kind != "block":
                continue
            toks = self.inner(index)
            if toks and toks[0].kind == "name":
                out.append((index, toks[0].value, toks[1:]))
        return out

    def collect(self, statements: list[tuple[int, str, list[Ex]]]) -> None:
        """The names a call may resolve against: macros, imports, and locally bound names."""
        for _, name, rest in statements:
            if name == "macro" and rest and rest[0].kind == "name":
                self.macros.add(rest[0].value)
                if len(rest) > 1 and is_op(rest[1], "("):
                    self.locals.update(self.param_names(rest[2 : closing(rest, 1)]))
            elif name == "set":
                self.locals.update(_names_before(rest, lambda t: is_op(t, "=")))
            elif name == "for":
                self.locals.update(_names_before(rest, lambda t: _is_name(t, "in")))
            elif name == "with":
                for part in split_top(rest):
                    if len(part) > 1 and part[0].kind == "name" and is_op(part[1], "="):
                        self.locals.add(part[0].value)
            elif name == "call" and rest and is_op(rest[0], "("):
                self.locals.update(self.param_names(rest[1 : closing(rest, 0)]))
            elif name == "import":
                at = _find(rest, "as")
                bound = self.target(rest[:at]) if at is not None else None
                if at is not None and at + 1 < len(rest) and bound is not None:
                    self.aliases[rest[at + 1].value] = bound
            elif name == "from":
                self.collect_from(rest)

    @staticmethod
    def param_names(toks: list[Ex]) -> list[str]:
        return [part[0].value for part in split_top(toks) if part[0].kind == "name"]

    def collect_from(self, rest: list[Ex]) -> None:
        at = _find(rest, "import")
        bound = self.target(rest[:at]) if at is not None else None
        if at is None or bound is None:
            return
        for part in split_top(rest[at + 1 :]):
            cut = next((i for i, t in enumerate(part) if _is_name(t, "with", "without")), None)
            named = part if cut is None else part[:cut]
            if not named or named[0].kind != "name":
                continue
            local = named[2].value if len(named) > 2 and named[1].value == "as" else named[0].value
            self.imported[local] = (f"{bound[0]}::{named[0].value}", bound[1])

    def target(self, expr: list[Ex]) -> tuple[str, str | None] | None:
        name = self.literal_name(expr)
        return None if name is None else resolve(name, self.roots)

    # -- walk ----------------------------------------------------------------------------

    def run(self) -> dict[str, Any]:
        statements = self.statements()
        self.collect(statements)
        by_index = {index: (name, rest) for index, name, rest in statements}
        stack: list[tuple[str, dict[str, Any] | None]] = []

        def scope() -> str:
            for tag, node in reversed(stack):
                if node is not None and tag in ("block", "macro"):
                    return str(node["qualified_name"])
            return self.qpath

        for index, tok in enumerate(self.toks):
            if tok.kind == "var":
                self.calls(scope(), self.inner(index))
            elif index in by_index:
                name, rest = by_index[index]
                self.statement(index, name, rest, stack, scope)
        last = self.nodes[0]["line_end"]
        for _, node in stack:
            if node is not None:
                node["line_end"] = last
        return self.result()

    def statement(
        self,
        index: int,
        name: str,
        rest: list[Ex],
        stack: list[tuple[str, dict[str, Any] | None]],
        scope: Callable[[], str],
    ) -> None:
        tok = self.toks[index]
        if name == "extends":
            self.reference("EXTENDS", index, rest, None)
        elif name == "include":
            cut = next((i for i, t in enumerate(rest) if _is_name(t, *_TEMPLATE_OPTIONS)), None)
            self.reference("IMPORTS", index, rest, cut)
        elif name in ("import", "from"):
            self.reference(
                "IMPORTS", index, rest, _find(rest, "as" if name == "import" else "import")
            )
        elif name in ("block", "macro"):
            node = self.declare(name, rest, self.line_of(tok.start))
            if name == "macro" and node is not None and len(rest) > 1 and is_op(rest[1], "("):
                self.calls(str(node["qualified_name"]), rest[2 : closing(rest, 1)])
            stack.append((name, node))
        elif name == "call":
            self.calls(scope(), rest[closing(rest, 0) + 1 if rest and is_op(rest[0], "(") else 0 :])
            stack.append((name, None))
        elif name == "set" and not any(is_op(t, "=") for t in rest):
            stack.append((name, None))  # the block form: `{% set x %}…{% endset %}`
        elif name in _OPENERS:
            if name in _EXPRESSION_TAGS:
                self.calls(scope(), rest)
            stack.append((name, None))
        elif name in _EXPRESSION_TAGS:
            at = next((i for i, t in enumerate(rest) if is_op(t, "=")), -1)
            self.calls(scope(), rest[at + 1 :])
        elif name.startswith("end") and name[3:] in _OPENERS | {"set"}:
            self.close(name[3:], stack, self.line_of(tok.end - 1))

    def close(self, tag: str, stack: list[tuple[str, dict[str, Any] | None]], line: int) -> None:
        if not any(open_tag == tag for open_tag, _ in stack):
            return
        while stack:
            open_tag, node = stack.pop()
            if node is not None:
                node["line_end"] = line
            if open_tag == tag:
                return

    def declare(self, tag: str, rest: list[Ex], line: int) -> dict[str, Any] | None:
        if not rest or rest[0].kind != "name":
            return None
        name = rest[0].value
        node: dict[str, Any] = {
            "kind": "Method" if tag == "block" else "Function",
            "name": name,
            "qualified_name": f"{self.qpath}::{name}",
            "file_path": self.qpath,
            "line_start": line,
            "line_end": line,
        }
        if tag == "block":
            modifiers = [t.value for t in rest[1:] if t.value in ("scoped", "required")]
            if modifiers:
                node["modifiers"] = modifiers
        elif len(rest) > 1 and is_op(rest[1], "("):
            parts = split_top(rest[2 : closing(rest, 1)])
            node["params"] = [{"name": part[0].value, "type": None} for part in parts]
        self.nodes.append(node)
        self.add_edge("CONTAINS", self.qpath, node["qualified_name"], line)
        return node

    def calls(self, source: str, toks: list[Ex]) -> None:
        if self.declarations_only:
            return
        for call in find_calls(toks):
            target = self.call_target(call)
            if target is not None:
                self.add_edge("CALLS", source, target[0], self.line_of(call.at), target[1], call)

    def call_target(self, call: Call) -> tuple[str, str | None] | None:
        chain = call.chain
        if len(chain) == 2 and chain[0] in self.aliases:
            raw, tier = self.aliases[chain[0]]
            return f"{raw}::{chain[1]}", tier
        if len(chain) != 1 or chain[0] in BUILTIN_CALLABLES:
            return None
        name = chain[0]
        if name in self.imported:
            return self.imported[name]
        if name in self.macros:
            return f"{self.qpath}::{name}", None
        return None if name in self.locals or name in self.aliases else (name, None)

    # -- result --------------------------------------------------------------------------

    def hash_pieces(self) -> list[tuple[int, str]]:
        pieces: list[tuple[int, str]] = []
        for index, tok in enumerate(self.toks):
            if tok.kind == "data":
                for word in re.finditer(r"\S+", self.text[tok.start : tok.end]):
                    pieces.append((self.line_of(tok.start + word.start()), word.group()))
            elif tok.kind in ("var", "block"):
                pieces.append((self.line_of(tok.start), "{{" if tok.kind == "var" else "{%"))
                pieces.extend(
                    (self.line_of(t.at), f"{t.kind[0]}:{t.value}") for t in self.inner(index)
                )
        return pieces

    def embedded(self) -> list[dict[str, Any]]:
        offset = self.byte_offsets()
        pieces: list[Piece] = []
        for tok in self.toks:
            start, end = offset(tok.start), offset(tok.end)
            pieces.append((start, self.data[start:end]) if tok.kind == "data" else None)
        whole = _whole_suffix(self.qpath)
        found = (
            whole_regions(self.data, pieces, whole)
            if whole is not None
            else script_regions(self.data, pieces)
        )
        return [
            {"suffix": suffix, "spans": [[start, end] for start, end in spans]}
            for suffix, spans in found
        ]

    def byte_offsets(self) -> Callable[[int], int]:
        if len(self.text) == len(self.data):
            return lambda at: at
        prefix = [0]
        for char in self.text:
            prefix.append(prefix[-1] + len(char.encode("utf-8")))
        return lambda at: prefix[at]

    def result(self) -> dict[str, Any]:
        stamp(self.nodes, self.hash_pieces())
        result: dict[str, Any] = {
            "path": self.qpath,
            "ok": True,
            "nodes": self.nodes,
            "edges": self.edges,
        }
        regions = self.embedded()
        if regions:
            result["embedded"] = regions
        return result


def parse_file(
    path: str,
    declarations_only: bool = False,
    source_roots: tuple[str, ...] | list[str] | None = None,
) -> dict[str, Any]:
    qpath = to_posix(path)
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        return _failure(qpath, f"cannot read file: {exc}")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return _failure(qpath, f"not valid UTF-8: {exc.reason} at byte {exc.start}")
    try:
        toks = lex(text)
    except TemplateError as exc:
        return _failure(qpath, f"syntax error: {exc.message} at line {exc.line}")
    roots = tuple(source_roots or ())
    return _Template(qpath, text, data, toks, roots, declarations_only).run()
