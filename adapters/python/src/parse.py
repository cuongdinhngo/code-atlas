"""Walk a ``.py`` file with stdlib ``ast`` and emit contract nodes/edges (task 020 + 217)."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from src.body_hash import stamp as stamp_body_hashes
from src.imports import import_target_raw, resolve_import
from src.loads import (
    NAME_LOADERS,
    PATH_LOADERS,
    callee_names,
    canonical,
    exec_file_path,
    file_relative_target,
)
from src.sql_literal import columns as read_sql_columns
from src.sql_literal import joined as read_sql_joined
from src.sql_literal import read as read_sql_literal
from src.types import (
    bound_class,
    class_prop_type_map,
    class_self_types,
    param_type_map,
    receiver_class,
)

MEMBER_SEP = "::"

_MODIFIER_DECORATORS = frozenset({"staticmethod", "classmethod", "property"})
_CONSTRUCTORS = frozenset({"__init__", "__new__"})
# Builtins that write the module namespace by a name the statement does not spell (368).
_NAMESPACE_WRITERS = frozenset({"exec", "globals", "locals", "vars"})
# Matched on the leaf, so a bare `Protocol`, `typing.Protocol` and `t.ABC` all classify alike.
_INTERFACE_LEAVES = frozenset({"Protocol", "ABC"})
_ENUM_LEAVES = frozenset({"Enum"})
# Interface.extra key (contract.STRUCTURAL_FLAG): the core lists classes matching its shape (503).
_STRUCTURAL_FLAG = "structural"
_STRIP_CONTAINERS = frozenset(
    {"Optional", "Union", "list", "dict", "List", "Dict", "tuple", "Tuple", "set", "Set"}
)
_SKIP_TYPE_NAMES = frozenset(
    {
        "int",
        "str",
        "bool",
        "bytes",
        "float",
        "complex",
        "None",
        "Any",
        "object",
        "Optional",
        "Union",
        "list",
        "dict",
        "List",
        "Dict",
        "tuple",
        "Tuple",
        "set",
        "Set",
        "Callable",
        "Iterable",
        "Sequence",
        "Mapping",
        "Type",
        "ClassVar",
        "Final",
        "Literal",
        "Self",
    }
)


def to_posix(path: str) -> str:
    return path.replace("\\", "/")


def module_name(qpath: str) -> str:
    """Repo-relative path → dotted module (``a/b/__init__.py`` → ``a.b``, ``a/b.py`` → ``a.b``)."""
    p = to_posix(qpath)
    if p.endswith("/__init__.py"):
        p = p[: -len("/__init__.py")]
    elif p.endswith(".py"):
        p = p[: -len(".py")]
    return p.replace("/", ".") if p else ""


def member(container: str, name: str) -> str:
    return f"{container}{MEMBER_SEP}{name}"


def dotted(container: str, name: str) -> str:
    return f"{container}.{name}" if container else name


def _decorator_leaf_name(deco: ast.expr) -> str | None:
    node: ast.expr = deco.func if isinstance(deco, ast.Call) else deco
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _decorator_names(node: ast.AST) -> list[str]:
    names: list[str] = []
    for deco in getattr(node, "decorator_list", []) or []:
        leaf = _decorator_leaf_name(deco)
        if leaf:
            names.append(leaf)
    return names


def _method_modifiers(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    mods: list[str] = []
    if isinstance(node, ast.AsyncFunctionDef):
        mods.append("async")
    for name in _decorator_names(node):
        if name in _MODIFIER_DECORATORS and name not in mods:
            mods.append(name)
    return mods


def _function_modifiers(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    return ["async"] if isinstance(node, ast.AsyncFunctionDef) else []


def _annotation_text(ann: ast.expr | None) -> str | None:
    """Source spelling of a type annotation, or None when absent (R5.2 — never invent)."""
    if ann is None:
        return None
    return ast.unparse(ann)


def _callable_params(
    node: ast.FunctionDef | ast.AsyncFunctionDef, *, skip_receiver: bool
) -> list[dict[str, str | None]]:
    """Contract ``params`` entries: name + declared type text (null when unannotated)."""
    args = node.args
    entries: list[ast.arg] = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    out: list[dict[str, str | None]] = []
    for i, arg in enumerate(entries):
        if skip_receiver and i == 0 and arg.arg in ("self", "cls"):
            continue
        out.append({"name": arg.arg, "type": _annotation_text(arg.annotation)})
    for prefix, star in (("*", args.vararg), ("**", args.kwarg)):
        if star is not None:
            out.append(
                {"name": f"{prefix}{star.arg}", "type": _annotation_text(star.annotation)}
            )
    return out


def _literal_kind(node: ast.expr) -> str | None:
    """Contract ``args`` category for one call argument — shape, never value (049)."""
    if isinstance(node, ast.Constant):
        if node.value is None:
            return "null"
        if node.value is True:
            return "true"
        if node.value is False:
            return "false"
        if isinstance(node.value, (int, float, complex)):
            return "number"
        if isinstance(node.value, str):
            return "string"
        if isinstance(node.value, (bytes, bytearray)):
            return "string"
        return None
    if isinstance(node, ast.JoinedStr):
        return "string"
    if isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.Dict)):
        return "array"
    return None


def _arg_literals(call: ast.Call) -> list[str | None] | None:
    """One category per positional arg; starred args drop the whole list (unknown arity)."""
    if any(isinstance(a, ast.Starred) for a in call.args):
        return None
    # Keyword-only calls still record positionals; keywords are not positional slots.
    return [_literal_kind(a) for a in call.args]


def _kwarg_literals(call: ast.Call) -> dict[str, str | None] | None:
    """Keyword → category (372); a `**` spread hides which keywords arrive, so none are recorded."""
    if any(kw.arg is None for kw in call.keywords):
        return None
    return {kw.arg: _literal_kind(kw.value) for kw in call.keywords if kw.arg is not None}


# Contract v16 (398): a longer value is not captured — its null means "no value".
_ARG_STRING_MAX = 256


def _string_value(node: ast.expr) -> str | None:
    """A plain ``str`` literal's value, else null — an f-string or bytes has none (398)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        if len(node.value) <= _ARG_STRING_MAX and _encodable(node.value):
            return node.value
    return None


def _encodable(value: str) -> bool:
    """A lone surrogate (``"\\ud800"``) has no UTF-8 form to store."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _dict_string_keys(node: ast.Dict) -> list[str]:
    keys: list[str] = []
    for key in node.keys:
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            keys.append(key.value)
    return keys


def _arg_keys(call: ast.Call) -> list[list[str] | None]:
    """Parallel to ``args``: string keys of a dict literal, else null (063)."""
    out: list[list[str] | None] = []
    for arg in call.args:
        if isinstance(arg, ast.Dict):
            out.append(_dict_string_keys(arg))
        elif isinstance(arg, (ast.List, ast.Tuple, ast.Set)):
            out.append([])
        else:
            out.append(None)
    return out



def _is_upper_const(name: str) -> bool:
    return name.isupper() and any(c.isalpha() for c in name)


def _is_final_annotation(ann: ast.expr | None) -> bool:
    """True for ``Final`` / ``Final[...]`` / ``typing.Final`` (PEP 591)."""
    if ann is None:
        return False
    if isinstance(ann, ast.Subscript):
        return _is_final_annotation(ann.value)
    if isinstance(ann, ast.Name):
        return ann.id == "Final"
    if isinstance(ann, ast.Attribute):
        return ann.attr == "Final"
    return False


def _is_const_name(name: str, ann: ast.expr | None) -> bool:
    """Constant under R2: PEP 8 upper-case and/or a Final annotation."""
    return _is_final_annotation(ann) or _is_upper_const(name)


def _attr_dotted(expr: ast.Attribute) -> str:
    parts: list[str] = []
    cur: ast.expr = expr
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    # The loop exits only on a non-Attribute, so a Name is the only spelling left to keep.
    parts.append(cur.id if isinstance(cur, ast.Name) else "(dynamic)")
    parts.reverse()
    return ".".join(parts)


def _unwrap_base(base: ast.expr) -> ast.expr:
    """Peel ``Protocol[T]`` / ``Enum[…]`` to the named base expression."""
    return base.value if isinstance(base, ast.Subscript) else base


def _marker_from_base_expr(
    base: ast.expr,
    *,
    import_markers: dict[str, str],
) -> str | None:
    """Return a classification marker (Protocol/ABC/Enum/…) for a base expression."""
    node = _unwrap_base(base)
    if isinstance(node, ast.Name):
        name = node.id
        return import_markers.get(name, name)
    if isinstance(node, ast.Attribute):
        return _attr_dotted(node)
    return None


def _is_interface_marker(marker: str) -> bool:
    return marker.rsplit(".", 1)[-1] in _INTERFACE_LEAVES


def _is_protocol_marker(marker: str) -> bool:
    return marker.rsplit(".", 1)[-1] == "Protocol"


def _is_enum_marker(marker: str) -> bool:
    return marker.rsplit(".", 1)[-1] in _ENUM_LEAVES


def _type_name_worthy(raw: str) -> bool:
    if not raw or raw == "(dynamic)":
        return False
    leaf = raw.rsplit(".", 1)[-1]
    if leaf in _SKIP_TYPE_NAMES or raw in _SKIP_TYPE_NAMES:
        return False
    if "." in raw:
        return True
    return bool(leaf) and leaf[0].isupper()


def _name_targets(stmt: ast.Assign | ast.AnnAssign) -> set[str]:
    """Names an assignment binds directly — the ones its own bind-or-forget step decides."""
    targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
    return {t.id for t in targets if isinstance(t, ast.Name)}


def _stored_names(stmt: ast.stmt, *, imports: bool = True) -> set[str]:
    """Every module-scope name a top-level statement may rebind; a nested body's locals are not."""
    out: set[str] = set()
    pending: list[ast.AST] = [stmt]
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(node.name)
            pending.extend(node.decorator_list)
            continue
        if isinstance(node, ast.Lambda):
            continue
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            out.add(node.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            if imports:
                out.update((a.asname or a.name).split(".", 1)[0] for a in node.names)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            out.add(node.name)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            out.add(node.name)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            out.add(node.rest)
        pending.extend(ast.iter_child_nodes(node))
    return out


def _loop_stored_names(stmt: ast.stmt) -> set[str]:
    """Names any loop inside a top-level statement writes (its target and its body's stores)."""
    loops = (ast.For, ast.AsyncFor, ast.While)
    return {name for n in _scope_nodes(stmt) if isinstance(n, loops) for name in _stored_names(n)}


def _rebinds_unseen(stmt: ast.stmt) -> bool:
    """A star import, or a call that writes the module namespace without naming a target."""
    for node in _scope_nodes(stmt):
        if isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names):
            return True
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in _NAMESPACE_WRITERS
        ):
            return True
    return False


def _scope_nodes(stmt: ast.stmt) -> list[ast.AST]:
    """A statement's nodes in its own scope: nested def/class/lambda bodies are left out."""
    out: list[ast.AST] = []
    pending: list[ast.AST] = [stmt]
    while pending:
        node = pending.pop()
        out.append(node)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        pending.extend(ast.iter_child_nodes(node))
    return out


def _global_names(tree: ast.Module) -> set[str]:
    """Names a function declares ``global``: a call may rebind them at any time, so never typed."""
    return {name for n in ast.walk(tree) if isinstance(n, ast.Global) for name in n.names}


def parse_file(
    path: str,
    declarations_only: bool = False,
    source_roots: tuple[str, ...] | list[str] | None = None,
) -> dict[str, Any]:
    qpath = to_posix(path)
    roots = tuple(source_roots or ())
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        return {"path": qpath, "ok": False, "error": f"cannot read file: {exc}"}

    text_source = text
    try:
        tree = ast.parse(text, filename=qpath)
    except SyntaxError as exc:
        msg = exc.msg or "invalid syntax"
        return {"path": qpath, "ok": False, "error": f"syntax error: {msg}"}

    # ast.Module has no end_lineno; File/Namespace spans cover the source text (PHP/TS do the same).
    line_end = max(len(text.splitlines()), 1)
    mod = module_name(qpath)
    is_package_init = qpath.endswith("/__init__.py") or qpath == "__init__.py"
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    nodes.append(
        {
            "kind": "File",
            "name": Path(qpath).name,
            "qualified_name": qpath,
            "file_path": qpath,
            "line_start": 1,
            "line_end": line_end,
        }
    )

    def mark_unmodelled_resolution(strategy: str) -> None:
        # File.extra stamp — never invent IMPORTS (279/295).
        file_node = nodes[0]
        extra = dict(file_node.get("extra") or {})
        existing = extra.get("unmodelled_resolution")
        lst = list(existing) if isinstance(existing, list) else []
        if strategy not in lst:
            lst.append(strategy)
            lst.sort()
        extra["unmodelled_resolution"] = lst
        file_node["extra"] = extra


    loader_names = callee_names(tree)

    def canon(func: ast.expr) -> str | None:
        return canonical(func, loader_names)

    def emit_runtime_load(node: ast.Call) -> None:
        # A module the standard library loads at runtime (373): a literal or `__file__`-relative
        # path is an IMPORTS, as an import statement is; anything computed stamps the file (295).
        name = canon(node.func)
        path_at = PATH_LOADERS.get(name or "")
        if path_at is not None:
            arg = node.args[path_at] if len(node.args) > path_at else None
            if arg is None and name == "importlib.util.spec_from_file_location":
                arg = next((k.value for k in node.keywords if k.arg == "location"), None)
            target = file_relative_target(arg, canon, qpath) if arg is not None else None
            if target is None:
                mark_unmodelled_resolution("dynamic_import")
            else:
                add_edge("IMPORTS", qpath, target, node)
            return
        if name in NAME_LOADERS:
            literal = node.args[0] if node.args else None
            dotted_name = literal.value if isinstance(literal, ast.Constant) else None
            relative = isinstance(dotted_name, str) and dotted_name.startswith(".")
            if not isinstance(dotted_name, str) or relative or not dotted_name:
                mark_unmodelled_resolution("dynamic_import")
                return
            target = import_target_raw(
                module=dotted_name, level=0, from_qpath=qpath, source_roots=roots
            )
            add_edge("IMPORTS", qpath, target, node)
            return
        reads_file, path = exec_file_path(node, canon)
        if reads_file:
            target = file_relative_target(path, canon, qpath) if path is not None else None
            if target is None:
                mark_unmodelled_resolution("dynamic_import")
            else:
                add_edge("IMPORTS", qpath, target, node)

    # Graph container for module-level symbols: Namespace for a package __init__, else the File.
    root_container = qpath
    if is_package_init and mod:
        pkg_name = mod.rsplit(".", 1)[-1]
        nodes.append(
            {
                "kind": "Namespace",
                "name": pkg_name,
                "qualified_name": mod,
                "file_path": qpath,
                "line_start": 1,
                "line_end": line_end,
            }
        )
        edges.append(
            {
                "kind": "CONTAINS",
                "source_qname": qpath,
                "target_raw": mod,
                "file_path": qpath,
                "line": 1,
            }
        )
        root_container = mod

    # Same-file name → qname map (ambiguous names fall back to bare).
    declared: dict[str, str | None] = {}
    method_qnames: set[str] = set()
    # Same-file base qnames for ``super().m()`` resolution (020).
    class_bases: dict[str, list[str]] = {}
    # Classification markers per class (Protocol/ABC/Enum / import aliases / bare names).
    class_base_markers: dict[str, list[str]] = {}
    # Local name → Protocol/ABC/Enum marker only (classification; never a link target).
    import_markers: dict[str, str] = {}
    # Local name → in-repo qname when ``from … import`` resolves on disk (link targets).
    import_bindings: dict[str, str] = {}
    class_kind: dict[str, str] = {}
    # Class qname → names its own body assigns: the Property/ClassConst nodes a `Foo.x` can reach.
    class_attrs: dict[str, set[str]] = {}
    # Callable qname → (its parameters, the names its body binds), an enclosing def's included.
    scope_names: dict[str, tuple[frozenset[str], frozenset[str]]] = {}
    # Local name → in-repo module qname an import bound (502); None once two imports disagree.
    module_bindings: dict[str, str | None] = {}
    # Names an import bound to something that is not an in-repo module, and `import a.b` spellings.
    nonmodule_locals: set[str] = set()
    plain_imports: set[str] = set()
    # Callable qname → its parameters and non-import writes, an enclosing def's included.
    scope_rebinds: dict[str, frozenset[str]] = {}
    interface_qnames: set[str] = set()
    # Interfaces satisfied by shape, not by name (PEP 544 `Protocol`); an ABC stays nominal.
    structural_qnames: set[str] = set()

    def remember(name: str, qname: str) -> None:
        if name in declared:
            declared[name] = None
        else:
            declared[name] = qname

    def bind_module(local: str, qname: str | None) -> None:
        # One name, two different imports: ambiguous, so no link (502).
        if qname is None or local in nonmodule_locals:
            nonmodule_locals.add(local)
            module_bindings[local] = None
        elif module_bindings.get(local, qname) != qname:
            module_bindings[local] = None
        else:
            module_bindings[local] = qname

    def note_module_import(local: str, imported: str, module: str | None, *, level: int) -> None:
        if level > 0 and module is None:
            found = resolve_import(
                module=None, level=level, from_qpath=qpath, name=imported, source_roots=roots
            )
        else:
            found = resolve_import(
                module=dotted(module or "", imported),
                level=level,
                from_qpath=qpath,
                source_roots=roots,
            )
        bind_module(local, module_name(found) if found else None)

    def note_import_alias(
        local: str, imported: str, module: str | None, *, level: int
    ) -> None:
        note_module_import(local, imported, module, level=level)
        leaf = imported.rsplit(".", 1)[-1]
        if module in ("typing", "abc") and leaf in ("Protocol", "ABC"):
            import_markers[local] = f"{module}.{leaf}"
            return
        if module == "enum" and leaf == "Enum":
            import_markers[local] = "enum.Enum"
            return
        if leaf in ("Protocol", "ABC", "Enum"):
            import_markers[local] = leaf
            return
        # Ordinary import — bind only when the filesystem resolves inside the repo (226).
        if level > 0 and module is None:
            resolved = resolve_import(
                module=None, level=level, from_qpath=qpath, name=imported
            )
            if resolved:
                import_bindings[local] = module_name(resolved)
            return
        resolved = resolve_import(module=module, level=level, from_qpath=qpath)
        if resolved:
            import_bindings[local] = dotted(module_name(resolved), imported)

    def collect_imports(stmt: ast.AST) -> None:
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                local = alias.asname or alias.name.split(".", 1)[0]
                # ``import typing`` / ``import enum as e`` — Attribute bases use the module name.
                import_markers[local] = alias.name
                if alias.asname:
                    found = resolve_import(
                        module=alias.name, level=0, from_qpath=qpath, source_roots=roots
                    )
                    bind_module(local, module_name(found) if found else None)
                else:
                    plain_imports.add(alias.name)
            return
        if isinstance(stmt, ast.ImportFrom):
            module = stmt.module
            level = stmt.level or 0
            for alias in stmt.names:
                if alias.name == "*":
                    continue
                local = alias.asname or alias.name
                note_import_alias(local, alias.name, module, level=level)

    def collect(stmt: ast.AST, class_qname: str | None, func_qname: str | None) -> None:
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            collect_imports(stmt)
            return
        if isinstance(stmt, ast.ClassDef):
            qn = (
                member(class_qname, stmt.name)
                if class_qname is not None
                else dotted(mod, stmt.name)
            )
            remember(stmt.name, qn)
            bases: list[str] = []
            markers: list[str] = []
            for base in stmt.bases:
                marker = _marker_from_base_expr(base, import_markers=import_markers)
                if marker is not None:
                    markers.append(marker)
                node = _unwrap_base(base)
                if isinstance(node, ast.Name):
                    local = declared.get(node.id)
                    bases.append(local if local else node.id)
                elif isinstance(node, ast.Attribute):
                    bases.append(_attr_dotted(node))
            class_bases[qn] = bases
            class_base_markers[qn] = markers
            for child in stmt.body:
                collect(child, qn, None)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if class_qname is not None:
                qn = member(class_qname, stmt.name)
                method_qnames.add(qn)
            elif func_qname is not None:
                qn = member(func_qname, stmt.name)
            else:
                qn = dotted(mod, stmt.name)
            remember(stmt.name, qn)
            for child in stmt.body:
                collect(child, class_qname, qn)
        elif isinstance(stmt, (ast.Assign, ast.AnnAssign)):
            targets: list[ast.expr] = []
            if isinstance(stmt, ast.Assign):
                targets = list(stmt.targets)
            elif isinstance(stmt, ast.AnnAssign) and stmt.target is not None:
                targets = [stmt.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    if class_qname is not None and func_qname is None:
                        class_attrs.setdefault(class_qname, set()).add(target.id)
                    if class_qname is not None:
                        remember(target.id, member(class_qname, target.id))
                    else:
                        ann = stmt.annotation if isinstance(stmt, ast.AnnAssign) else None
                        if _is_const_name(target.id, ann):
                            remember(target.id, dotted(mod, target.id))
        elif isinstance(stmt, ast.If):
            for nested in (*stmt.body, *stmt.orelse):
                collect(nested, class_qname, func_qname)
        elif isinstance(stmt, (ast.For, ast.AsyncFor, ast.While)):
            for nested in (*stmt.body, *stmt.orelse):
                collect(nested, class_qname, func_qname)
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            for nested in stmt.body:
                collect(nested, class_qname, func_qname)
        elif isinstance(stmt, ast.Try):
            for nested in stmt.body:
                collect(nested, class_qname, func_qname)
            for handler in stmt.handlers:
                for nested in handler.body:
                    collect(nested, class_qname, func_qname)
            for nested in (*stmt.orelse, *stmt.finalbody):
                collect(nested, class_qname, func_qname)

    for stmt in tree.body:
        collect(stmt, None, None)

    # A module-level write, `global` or lambda parameter of a name keeps its calls unlinked (502);
    # a star import may rebind any name, so it keeps every module receiver unlinked.
    module_rebound = {n for stmt in tree.body for n in _stored_names(stmt, imports=False)}
    module_rebound |= _global_names(tree)
    star_import = any(
        isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names)
        for n in ast.walk(tree)
    )
    lambda_params = {
        a.arg
        for lam in ast.walk(tree)
        if isinstance(lam, ast.Lambda)
        for a in ast.walk(lam.args)
        if isinstance(a, ast.arg)
    }

    # Classify ClassDefs after the full collect (bases + aliases available).
    for qn, markers in class_base_markers.items():
        kind = "Class"
        for marker in markers:
            if _is_interface_marker(marker):
                kind = "Interface"
                if any(_is_protocol_marker(m) for m in markers):
                    structural_qnames.add(qn)
                break
            if _is_enum_marker(marker):
                kind = "Enum"
                break
        class_kind[qn] = kind
        if kind == "Interface":
            interface_qnames.add(qn)

    known_class_names: set[str] = {
        qn.rsplit(".", 1)[-1]
        for qn, kind in class_kind.items()
        if kind in ("Class", "Enum", "Interface")
    }

    def resolve_name(name: str) -> str:
        local = declared.get(name)
        if local:
            return local
        if name in declared:
            return name
        bound = import_bindings.get(name)
        if bound:
            return bound
        return name

    def add_node(
        kind: str,
        name: str,
        qname: str,
        node: ast.AST,
        *,
        modifiers: list[str] | None = None,
        params: list[dict[str, str | None]] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        row: dict[str, Any] = {
            "kind": kind,
            "name": name,
            "qualified_name": qname,
            "file_path": qpath,
            "line_start": getattr(node, "lineno", 1) or 1,
            "line_end": getattr(node, "end_lineno", None) or getattr(node, "lineno", 1) or 1,
        }
        if modifiers:
            row["modifiers"] = modifiers
        if params is not None:
            row["params"] = params
        if extra:
            row["extra"] = extra
        nodes.append(row)

    def add_edge(
        kind: str,
        source: str,
        target_raw: str,
        node: ast.AST,
        tier: str | None = None,
        *,
        call: ast.Call | None = None,
    ) -> None:
        row: dict[str, Any] = {
            "kind": kind,
            "source_qname": source,
            "target_raw": target_raw,
            "file_path": qpath,
            "line": getattr(node, "lineno", 1) or 1,
        }
        if tier:
            row["confidence_tier"] = tier
        if call is not None and kind in ("CALLS", "NEW"):
            args = _arg_literals(call)
            if args is not None:
                row["args"] = args
                row["arg_keys"] = _arg_keys(call)
                if "string" in args:
                    # Present whenever a string is passed: a null then means "no value" (398).
                    row["arg_strings"] = [_string_value(a) for a in call.args]
            kwargs = _kwarg_literals(call)
            if kwargs is not None:
                row["kwargs"] = kwargs
                named = {kw.arg: _string_value(kw.value) for kw in call.keywords if kw.arg}
                strings = {name: value for name, value in named.items() if value is not None}
                if strings:
                    row["kwarg_strings"] = strings
        edges.append(row)

    def decorator_target_raw(deco: ast.expr) -> str | None:
        node: ast.expr = deco.func if isinstance(deco, ast.Call) else deco
        if isinstance(node, ast.Name):
            return resolve_name(node.id)
        if isinstance(node, ast.Attribute):
            return _attr_dotted(node)
        return None

    def emit_decorator_refs(owner_qname: str, node: ast.AST) -> None:
        for deco in getattr(node, "decorator_list", []) or []:
            leaf = _decorator_leaf_name(deco)
            if leaf in _MODIFIER_DECORATORS:
                continue
            target = decorator_target_raw(deco)
            if target:
                add_edge("REFERENCES", owner_qname, target, deco)

    def annotation_type_targets(ann: ast.expr) -> list[str]:
        found: list[str] = []

        def consider(raw: str) -> None:
            if _type_name_worthy(raw) and raw not in found:
                found.append(raw)

        def walk(expr: ast.expr) -> None:
            if isinstance(expr, ast.Name):
                consider(resolve_name(expr.id))
                return
            if isinstance(expr, ast.Attribute):
                consider(_attr_dotted(expr))
                return
            if isinstance(expr, ast.Constant):
                return
            if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.BitOr):
                walk(expr.left)
                walk(expr.right)
                return
            if isinstance(expr, ast.Subscript):
                value = expr.value
                slice_node = expr.slice
                container_name: str | None = None
                if isinstance(value, ast.Name):
                    container_name = value.id
                elif isinstance(value, ast.Attribute):
                    container_name = value.attr
                if container_name not in _STRIP_CONTAINERS:
                    walk(value)
                if isinstance(slice_node, ast.Tuple):
                    for elt in slice_node.elts:
                        walk(elt)
                else:
                    walk(slice_node)
                return
            if isinstance(expr, ast.Tuple):
                for elt in expr.elts:
                    walk(elt)

        walk(ann)
        return found

    def emit_annotation_refs(owner_qname: str, ann: ast.expr | None, at: ast.AST) -> None:
        if ann is None:
            return
        for target in annotation_type_targets(ann):
            add_edge("REFERENCES", owner_qname, target, at)

    def emit_function_annotation_refs(
        owner_qname: str, node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> None:
        emit_annotation_refs(owner_qname, node.returns, node)
        args = node.args
        for arg in [*args.posonlyargs, *args.args, *args.kwonlyargs]:
            emit_annotation_refs(owner_qname, arg.annotation, arg)
        if args.vararg is not None:
            emit_annotation_refs(owner_qname, args.vararg.annotation, args.vararg)
        if args.kwarg is not None:
            emit_annotation_refs(owner_qname, args.kwarg.annotation, args.kwarg)

    def base_edge_kind(base: ast.expr, target_raw: str) -> str:
        marker = _marker_from_base_expr(base, import_markers=import_markers)
        if marker and _is_interface_marker(marker):
            return "IMPLEMENTS"
        if target_raw in interface_qnames:
            return "IMPLEMENTS"
        # Same-file name that resolves to an Interface.
        if isinstance(base, ast.Name):
            resolved = resolve_name(base.id)
            if resolved in interface_qnames:
                return "IMPLEMENTS"
            leaf = base.id
            aliased = import_markers.get(leaf)
            if aliased and _is_interface_marker(aliased):
                return "IMPLEMENTS"
        return "EXTENDS"

    def emit_imports(node: ast.Import | ast.ImportFrom) -> None:
        if isinstance(node, ast.Import):
            for alias in node.names:
                target = import_target_raw(
                    module=alias.name, level=0, from_qpath=qpath, source_roots=roots
                )
                add_edge("IMPORTS", qpath, target, node)
                if alias.asname:
                    # ALIASES is FQN-shaped: prefer the dotted module over the file path.
                    real = (
                        module_name(target)
                        if target.endswith(".py") or target.endswith("/__init__.py")
                        else target
                    )
                    add_edge("ALIASES", dotted(mod, alias.asname), real, node)
            return
        # ImportFrom
        level = node.level or 0
        module = node.module
        # One IMPORTS edge per statement to the module (or the first named relative leaf).
        if level > 0 and module is None and node.names:
            # `from . import x, y` — one IMPORTS per name (each may be its own module).
            for alias in node.names:
                if alias.name == "*":
                    continue
                target = import_target_raw(
                    module=None, level=level, from_qpath=qpath, name=alias.name, source_roots=roots
                )
                add_edge("IMPORTS", qpath, target, node)
                if alias.asname:
                    add_edge("ALIASES", dotted(mod, alias.asname), target, node)
            return
        target = import_target_raw(module=module, level=level, from_qpath=qpath, source_roots=roots)
        add_edge("IMPORTS", qpath, target, node)
        for alias in node.names:
            if alias.name == "*" or not alias.asname:
                continue
            # `from a import b as y` — alias points at the imported name under the module.
            resolved_mod = resolve_import(
                module=module, level=level, from_qpath=qpath, source_roots=roots
            )
            if resolved_mod:
                # Prefer symbol qname under the defining module when we know the file.
                real = dotted(module_name(resolved_mod), alias.name)
            elif module:
                real = dotted(module, alias.name)
            else:
                real = alias.name
            add_edge("ALIASES", dotted(mod, alias.asname), real, node)

    def module_receiver(recv: ast.expr, scope: str) -> str | None:
        # A receiver an import bound to an in-repo module: its qname, else None (502).
        parts: list[str] = []
        cur = recv
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if not isinstance(cur, ast.Name):
            return None
        root = cur.id
        if star_import or root in module_rebound or root in lambda_params:
            return None
        if root in scope_rebinds.get(scope, ()):
            return None
        if not parts:
            return module_bindings.get(root)
        parts.append(root)
        chain = ".".join(reversed(parts))
        if root in nonmodule_locals or root in module_bindings:
            return None
        if not any(p == chain or p.startswith(chain + ".") for p in plain_imports):
            return None
        found = resolve_import(module=chain, level=0, from_qpath=qpath, source_roots=roots)
        return module_name(found) if found else None

    def emit_call(
        node: ast.Call,
        scope: str,
        enclosing_class: str | None,
        locals_: dict[str, str],
        self_props: dict[str, str],
    ) -> None:
        emit_runtime_load(node)
        func = node.func
        if isinstance(func, ast.Name):
            # ``super()`` alone is not a call edge; ``super().m()`` is handled via Attribute.
            if func.id == "super":
                return
            add_edge("CALLS", scope, resolve_name(func.id), node, call=node)
            return
        if isinstance(func, ast.Attribute):
            method = func.attr
            recv = func.value
            # self.m() / cls.m() with a known enclosing class → same-file Method when present.
            if (
                isinstance(recv, ast.Name)
                and recv.id in ("self", "cls")
                and enclosing_class is not None
            ):
                target = member(enclosing_class, method)
                if target in method_qnames:
                    add_edge("CALLS", scope, target, node, call=node)
                else:
                    add_edge("CALLS", scope, method, node, "HEURISTIC", call=node)
                return
            # super().m() — prefer a same-file base Method; else HEURISTIC bare name.
            if (
                isinstance(recv, ast.Call)
                and isinstance(recv.func, ast.Name)
                and recv.func.id == "super"
                and enclosing_class is not None
            ):
                for base in class_bases.get(enclosing_class, []):
                    target = member(base, method)
                    if target in method_qnames:
                        add_edge("CALLS", scope, target, node, call=node)
                        return
                add_edge("CALLS", scope, method, node, "HEURISTIC", call=node)
                return
            # Local type table (227): annotated / ``Foo()``-bound receiver → ``<Class>::method``.
            cls = receiver_class(recv, locals_, self_props)
            if cls:
                add_edge("CALLS", scope, member(resolve_name(cls), method), node, call=node)
                return
            # mod.f() where an import bound `mod` to an in-repo module → its full qname (502).
            target_mod = module_receiver(recv, scope)
            if target_mod:
                add_edge("CALLS", scope, dotted(target_mod, method), node, call=node)
                return
            # obj.m() — method name known, receiver not: HEURISTIC ceiling (emit-do-not-gate).
            add_edge("CALLS", scope, method, node, "HEURISTIC", call=node)
            return
        add_edge("CALLS", scope, "(dynamic)", node, "DYNAMIC", call=node)

    def _bind_or_forget(
        locals_: dict[str, str],
        name: str,
        ann: ast.expr | None,
        value: ast.expr | None,
    ) -> None:
        # Flow-forgetful (137/153): a typed binding sticks; an unknown write re-opens the name.
        bound = bound_class(ann, value, known_classes=known_class_names)
        if bound:
            locals_[name] = bound
        else:
            locals_.pop(name, None)

    def walk_body(
        body: list[ast.stmt],
        container: str,
        scope: str,
        enclosing_class: str | None,
        locals_: dict[str, str],
        self_props: dict[str, str],
    ) -> None:
        for stmt in body:
            walk_stmt(stmt, container, scope, enclosing_class, locals_, self_props)

    def walk_stmt(
        stmt: ast.stmt,
        container: str,
        scope: str,
        enclosing_class: str | None,
        locals_: dict[str, str],
        self_props: dict[str, str],
    ) -> None:
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            emit_imports(stmt)
            return

        if isinstance(stmt, ast.ClassDef):
            if enclosing_class is None and container in (qpath, mod):
                qn = dotted(mod, stmt.name)
            elif enclosing_class is not None:
                qn = member(enclosing_class, stmt.name)
            else:
                qn = dotted(mod, stmt.name)
            kind = class_kind.get(qn, "Class")
            structural = {_STRUCTURAL_FLAG: True} if qn in structural_qnames else None
            add_node(kind, stmt.name, qn, stmt, extra=structural)
            add_edge("CONTAINS", container, qn, stmt)
            emit_decorator_refs(qn, stmt)
            for base in stmt.bases:
                node = _unwrap_base(base)
                if isinstance(node, ast.Name):
                    base_target = resolve_name(node.id)
                    add_edge(base_edge_kind(base, base_target), qn, base_target, base)
                elif isinstance(node, ast.Attribute):
                    base_target = _attr_dotted(node)
                    add_edge(base_edge_kind(base, base_target), qn, base_target, base)
            # One read-only table per class, built before any method is walked: what the class
            # declares, not what the last-visited method happened to say (see class_self_types).
            child_props = {
                **class_prop_type_map(stmt.body),
                **class_self_types(stmt.body, known_classes=known_class_names),
            }
            walk_body(stmt.body, qn, qn, qn, {}, child_props)
            return

        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if enclosing_class is not None:
                kind = "Method"
                qn = member(enclosing_class, stmt.name)
                mods = _method_modifiers(stmt)
            elif container in (qpath, mod):
                kind = "Function"
                qn = dotted(mod, stmt.name)
                mods = _function_modifiers(stmt)
            else:
                # Nested function — Function CONTAINS inside parent.
                kind = "Function"
                qn = member(container, stmt.name)
                mods = _function_modifiers(stmt)
            params = _callable_params(stmt, skip_receiver=kind == "Method")
            ret = _annotation_text(stmt.returns)
            extra: dict[str, Any] = {"type": ret} if ret is not None else {}
            # `Foo(...)` passes its arguments to both `__new__` and `__init__` (data model §3.3.1),
            # so each is a constructor its class's calls reach (367) — in the class body only.
            if kind == "Method" and container == enclosing_class and stmt.name in _CONSTRUCTORS:
                extra["constructor"] = True
            add_node(
                kind,
                stmt.name,
                qn,
                stmt,
                modifiers=mods or None,
                params=params,
                extra=extra,
            )
            add_edge("CONTAINS", container, qn, stmt)
            emit_decorator_refs(qn, stmt)
            emit_function_annotation_refs(qn, stmt)
            if not declarations_only:
                outer_params, outer_stored = scope_names.get(container, (frozenset(), frozenset()))
                own = {a.arg for a in ast.walk(stmt.args) if isinstance(a, ast.arg)}
                body = {name for child in stmt.body for name in _stored_names(child)}
                scope_names[qn] = (outer_params | own, outer_stored | body)
                writes = {
                    name for child in stmt.body for name in _stored_names(child, imports=False)
                }
                scope_rebinds[qn] = scope_rebinds.get(container, frozenset()) | own | writes
                # Fresh locals at a module/class-level def; nested defs inherit (153).
                nested = kind == "Function" and container not in (qpath, mod)
                child_locals = (
                    {**locals_, **param_type_map(stmt)}
                    if nested
                    else param_type_map(stmt)
                )
                walk_body(stmt.body, qn, qn, enclosing_class, child_locals, self_props)
            return

        if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
            targets: list[ast.expr] = []
            if isinstance(stmt, ast.Assign):
                targets = list(stmt.targets)
            elif stmt.target is not None:
                targets = [stmt.target]
            owner_for_ann: str | None = None
            value = stmt.value if isinstance(stmt, (ast.Assign, ast.AnnAssign)) else None
            ann = stmt.annotation if isinstance(stmt, ast.AnnAssign) else None
            for target in targets:
                if isinstance(target, ast.Name):
                    if enclosing_class is not None and container == enclosing_class:
                        qn = member(enclosing_class, target.id)
                        typ = _annotation_text(ann)
                        kind = (
                            "ClassConst"
                            if _is_const_name(target.id, ann)
                            else "Property"
                        )
                        add_node(
                            kind,
                            target.id,
                            qn,
                            stmt,
                            extra={"type": typ} if typ is not None else None,
                        )
                        add_edge("CONTAINS", enclosing_class, qn, stmt)
                        owner_for_ann = qn
                    elif container in (qpath, mod) and _is_const_name(target.id, ann):
                        qn = dotted(mod, target.id)
                        typ = _annotation_text(ann)
                        add_node(
                            "Const",
                            target.id,
                            qn,
                            stmt,
                            extra={"type": typ} if typ is not None else None,
                        )
                        add_edge("CONTAINS", container, qn, stmt)
                        owner_for_ann = qn
                        if not declarations_only:
                            # A settings module's `DEFAULT = Foo()` types it as any name (368).
                            _bind_or_forget(locals_, target.id, ann, value)
                    elif not declarations_only:
                        _bind_or_forget(locals_, target.id, ann, value)
            if isinstance(stmt, ast.AnnAssign):
                # Class-body / annotated assign → REFERENCES from the Property/Const (or scope).
                src = owner_for_ann or scope
                emit_annotation_refs(src, stmt.annotation, stmt)
            if not declarations_only:
                for target in targets:
                    if not isinstance(target, ast.Name):
                        _walk_targets(target, scope, enclosing_class)
            if not declarations_only and isinstance(stmt, ast.Assign) and stmt.value:
                _walk_expr(stmt.value, scope, enclosing_class, locals_, self_props)
            elif not declarations_only and isinstance(stmt, ast.AnnAssign) and stmt.value:
                _walk_expr(stmt.value, scope, enclosing_class, locals_, self_props)
            return

        if not declarations_only:
            for child in ast.iter_child_nodes(stmt):
                if isinstance(child, ast.stmt):
                    walk_stmt(child, container, scope, enclosing_class, locals_, self_props)
                else:
                    _walk_expr(child, scope, enclosing_class, locals_, self_props)

    def emit_attribute_ref(node: ast.Attribute, scope: str, enclosing_class: str | None) -> None:
        # `Foo.x` / `self.x` / `cls.x` onto an attribute its class body declares (369, as 336).
        recv = node.value
        if not isinstance(recv, ast.Name):
            return
        params, stored = scope_names.get(scope, (frozenset(), frozenset()))
        if recv.id in stored or (recv.id not in ("self", "cls") and recv.id in params):
            return  # a local of that name shadows the receiver
        if recv.id in ("self", "cls") and enclosing_class is not None:
            owner = enclosing_class
        else:
            owner = resolve_name(recv.id)
            if class_kind.get(owner) != "Class":
                return
        if node.attr in class_attrs.get(owner, ()):
            add_edge("REFERENCES", scope, member(owner, node.attr), node)

    # Literals a `+` continues, and strings no statement runs (docstrings, bare expressions).
    continued: set[int] = set()
    unread = {
        id(node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
    }

    def emit_sql_literal(node: ast.expr, text: str, closed: bool, scope: str) -> None:
        # A literal that begins a T-SQL write or EXEC writes, deletes or calls its object (371).
        if id(node) in unread:
            return
        statement = read_sql_literal(text, closed)
        # Every further FROM / JOIN of a SELECT, on the statement's line (520).
        further = read_sql_joined(text, closed)
        if statement is None and not further:
            return
        kind, target, offset = statement or ("READS", None, len(text) - len(text.lstrip()))
        # The source's own line breaks before the keyword, never the cooked text's: an escaped
        # `\n` is no line break, and a triple-quoted one is.
        source = ast.get_source_segment(text_source, node) or ""
        keyword = text[offset:].split(None, 1)[0].lower()
        at = source.lower().find(keyword)
        line = (getattr(node, "lineno", 1) or 1) + source.count("\n", 0, max(at, 0))
        # A SELECT's columns ride its table's line, so one statement stays one row (410).
        raws = [target, *(f"{target}{MEMBER_SEP}{col}" for col in read_sql_columns(text, closed))]
        raws = raws if target is not None else []
        raws += [f"{table}{MEMBER_SEP}{col}" if col else table for table, col in further]
        for raw in raws:
            edges.append(
                {
                    "kind": kind,
                    "source_qname": scope,
                    "target_raw": raw,
                    "file_path": qpath,
                    "line": line,
                    "confidence_tier": "HEURISTIC",
                }
            )

    def _walk_targets(target: ast.expr, scope: str, enclosing_class: str | None) -> None:
        # An assignment target is a write, never a call site: only its attribute refs are read.
        for node in ast.walk(target):
            if isinstance(node, ast.Attribute):
                emit_attribute_ref(node, scope, enclosing_class)

    def _walk_expr(
        expr: ast.AST,
        scope: str,
        enclosing_class: str | None,
        locals_: dict[str, str],
        self_props: dict[str, str],
    ) -> None:
        if isinstance(expr, ast.Call):
            emit_call(expr, scope, enclosing_class, locals_, self_props)
        elif isinstance(expr, ast.Attribute):
            emit_attribute_ref(expr, scope, enclosing_class)
        elif isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            emit_sql_literal(expr, expr.value, id(expr) not in continued, scope)
        elif isinstance(expr, ast.JoinedStr):
            head = expr.values[0] if expr.values else None
            if isinstance(head, ast.Constant) and isinstance(head.value, str):
                emit_sql_literal(expr, head.value, len(expr.values) == 1, scope)
            for part in expr.values:
                if isinstance(part, ast.FormattedValue):
                    _walk_expr(part, scope, enclosing_class, locals_, self_props)
            return
        elif isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
            # `"DELETE FROM dbo." + t`: the literal before `+` is cut short, as PHP's `.` (335).
            left = expr.left
            while isinstance(left, ast.BinOp) and isinstance(left.op, ast.Add):
                left = left.right
            continued.add(id(left))
        callee = expr.func if isinstance(expr, ast.Call) else None
        for child in ast.iter_child_nodes(expr):
            if child is callee and isinstance(child, ast.Attribute):
                # A method call is a CALLS already; only its receiver is a read.
                _walk_expr(child.value, scope, enclosing_class, locals_, self_props)
                continue
            _walk_expr(child, scope, enclosing_class, locals_, self_props)

    # The module's top-level statements share one forgetful table (368); see walk_module_stmt.
    module_locals: dict[str, str] = {}
    never_bound = _global_names(tree)
    for stmt in tree.body:
        if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
            walk_stmt(stmt, root_container, root_container, None, module_locals, {})
            forget = _stored_names(stmt) - _name_targets(stmt)
        else:
            # A compound statement's bindings do not outlive it: no join across branches. A loop's
            # back edge reaches its body again, so what the loop writes is open from its start.
            looped = _loop_stored_names(stmt)
            inner = {k: v for k, v in module_locals.items() if k not in looped}
            walk_stmt(stmt, root_container, root_container, None, inner, {})
            forget = _stored_names(stmt)
        if _rebinds_unseen(stmt):
            module_locals.clear()
        for name in forget | never_bound:
            module_locals.pop(name, None)

    stamp_body_hashes(text_source, nodes, tree)
    return {"path": qpath, "ok": True, "nodes": nodes, "edges": edges}
