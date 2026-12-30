"""Which tables a database object uses, and what writes a table: each object once (537).

A migration that redefines an object adds its links again, so a raw count of write rows grows with
the history. Here the definition that runs answers for the object, by the rule every reader of
several definitions shares (``one_definition_first``). When no rule picks one, all of them count.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from code_atlas import contract
from code_atlas.contract import MEMBER_SEPARATOR
from code_atlas.store import GraphStore, Row
from code_atlas.tools.symbol_pointers import declared_precedence, one_definition_first

WRITE_KINDS = (contract.WRITES, "DELETES")
TABLE_KINDS = ("Table", contract.VIEW_KIND)
# More definitions than this of one name and no rule may pick among them: the page would be cut.
_DEFINITIONS = 1000
_CANDIDATES = 5


def table_uses(store: GraphStore, names: Sequence[str]) -> list[dict[str, object]]:
    """One answer per name, in order; ``kind`` is null for a name the index does not hold.

    A table or view answers with its ``writers``; any other symbol with the tables it ``writes``
    and ``reads``, its own first, then those written through a routine it calls.
    """
    precedence = declared_precedence(store)
    found = store.nodes_by_qualified_names_casefold(names, limit=_DEFINITIONS)
    out: list[dict[str, object]] = []
    for name in names:
        rows = found[name]
        tables = [row for row in rows if row["kind"] in TABLE_KINDS]
        if not rows:
            out.append({"name": name, "qname": None, "kind": None})
            continue
        first = (tables or rows)[0]
        answer = {"name": name, "qname": first["qualified_name"], "kind": first["kind"]}
        if tables:
            answer |= _writers(store, {str(row["qualified_name"]) for row in tables}, precedence)
        else:
            answer |= _used(store, rows, precedence)
        out.append(answer)
    return out


def _runs(rows: Sequence[Row], precedence: Sequence[str]) -> tuple[Row | None, str | None]:
    """The definition that runs and the rule that picked it; no row when the rules pick none."""
    ordered, rule = one_definition_first(
        rows, complete=len(rows) < _DEFINITIONS, precedence=precedence
    )
    return (ordered[0] if rule or len(ordered) == 1 else None), rule


def _used(
    store: GraphStore, rows: Sequence[Row], precedence: Sequence[str]
) -> dict[str, object]:
    kinds = (*WRITE_KINDS, contract.READS, "CALLS")
    links = _links(store, rows, kinds, precedence)
    called = [target for kind, target in links if kind == "CALLS"]
    through: list[str] = []
    for definitions in store.nodes_by_qualified_names(called, limit=_DEFINITIONS).values():
        through += [t for _, t in _links(store, definitions, WRITE_KINDS, precedence)]
    writes = _owners([*(t for kind, t in links if kind in WRITE_KINDS), *through])
    reads = _owners(target for kind, target in links if kind == contract.READS)
    return {"writes": writes, "reads": [table for table in reads if table not in writes]}


def _links(
    store: GraphStore, rows: Sequence[Row], kinds: Sequence[str], precedence: Sequence[str]
) -> list[tuple[str, str]]:
    """``(kind, target)`` of the definition that runs, in the order of its lines."""
    runs, _ = _runs(rows, precedence)
    sources = sorted({str(row["qualified_name"]) for row in rows})
    return [
        (kind, target)
        for kind, target, path in store.links_from(sources, kinds)
        if runs is None or path == runs["file_path"]
    ]


def _owners(targets: Iterable[str]) -> list[str]:
    """The tables of ``targets``, a column standing for its own; each once, the first place kept."""
    return list(dict.fromkeys(target.partition(MEMBER_SEPARATOR)[0] for target in targets))


def _writers(
    store: GraphStore, tables: set[str], precedence: Sequence[str]
) -> dict[str, object]:
    """Every object that writes the table, with the file that runs; a script's own rows apart."""
    files: dict[str, set[str]] = {}
    for table in sorted(tables):
        for source, path in store.sources_linked_to(table, WRITE_KINDS):
            files.setdefault(source, set()).add(path)
    writers: list[dict[str, object]] = []
    scripts = 0
    for source, rows in store.nodes_by_qualified_names(sorted(files), limit=_DEFINITIONS).items():
        runs, rule = _runs(rows, precedence)
        if not rows or all(row["is_test"] for row in rows):
            continue
        if rows[0]["kind"] == "File":
            scripts += 1
        elif runs is None or runs["file_path"] in files[source]:
            writers.append({
                "qname": source,
                "kind": rows[0]["kind"],
                "file": runs["file_path"] if runs else None,
                "line": runs["line_start"] if runs else None,
                "definitions": len(rows),
                "decided_by": rule,
                # No rule picks one: some of its files, for the reader to judge.
                "candidate_files": [] if runs else sorted(files[source])[-_CANDIDATES:],
            })
    return {"writer_count": len(writers), "script_file_count": scripts, "writers": writers}
