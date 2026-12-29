"""What a table, column or procedure answer could not read, named by file and line (525).

Three lists, each absent when empty and at most a page long, with the full number of files beside a
cut one: uses that name the subject and did not link, SQL joined with text no adapter knows, and
statements whose table or procedure is itself a value.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from code_atlas.contract import DELETES, MEMBER_SEPARATOR, READS, TABLE_KIND, WRITES
from code_atlas.store import GraphStore

UNLINKED_FILES = {READS: "unlinked_reads_files", WRITES: "unlinked_writes_files"}
JOINED_SQL_FILES = "joined_sql_files"
UNKNOWN_TABLE_FILES = "unknown_table_files"
UNKNOWN_PROCEDURE_FILES = "unknown_procedure_files"
_ROUTINE_KIND = "Function"

Place = tuple[str, str | None, int]


def by_file(places: Iterable[Place], cap: int) -> tuple[list[dict[str, object]], int]:
    """``{file, lines}`` in file order, at most ``cap``, and how many there are.

    A rule's call whose source two files declare cannot be placed, so it names its ``source``.
    """
    found: dict[tuple[str, str], set[int]] = {}
    for source, file, line in places:
        key = ("source", source) if file is None else ("file", file)
        found.setdefault(key, set()).add(line)
    rows: list[dict[str, object]] = [
        {key: name, "lines": sorted(lines)} for (key, name), lines in sorted(found.items())
    ]
    return rows[:cap], len(rows)


def named(field: str, places: Iterable[Place], cap: int) -> dict[str, object]:
    """``field`` with its files, and ``<field minus s>_count`` when the list is cut."""
    rows, total = by_file(places, cap)
    if not rows:
        return {}
    cut = {f"{field.removesuffix('s')}_count": total} if total > len(rows) else {}
    return {field: rows, **cut}


def table_gaps(
    store: GraphStore,
    subject: str,
    subject_kind: str,
    kinds: Sequence[str],
    *,
    cap: int,
    exclude_tests: bool,
    path_prefix: str | None,
) -> dict[str, object]:
    """The gaps of a Table or Column answer, for the relations it was asked."""
    asked = [kind for kind in kinds if kind in (READS, WRITES, DELETES)]
    if not asked:
        return {}
    gaps: dict[str, object] = {}
    table = subject
    if subject_kind == TABLE_KIND:
        for kind in (kind for kind in asked if kind in UNLINKED_FILES):
            gaps.update(
                named(UNLINKED_FILES[kind], store.unlinked_relating_to(table, kind=kind), cap)
            )
    else:
        table = subject.rsplit(MEMBER_SEPARATOR, 1)[0]
    for field, about in ((JOINED_SQL_FILES, table), (UNKNOWN_TABLE_FILES, None)):
        places = store.unread_sql(
            asked, table=about, exclude_test_sources=exclude_tests, path_prefix=path_prefix
        )
        gaps.update(named(field, places, cap))
    return gaps


def procedure_gaps(
    store: GraphStore,
    subject_kind: str,
    subject_file: str,
    *,
    cap: int,
    exclude_tests: bool,
    path_prefix: str | None = None,
) -> dict[str, object]:
    """Calls that run a procedure named by a value, when the subject could be one.

    The host's own functions are not procedures: only a call from another language can mean it.
    """
    if subject_kind != _ROUTINE_KIND:
        return {}
    places = store.unread_sql(
        ("CALLS",), exclude_test_sources=exclude_tests, path_prefix=path_prefix
    )
    own = store.language_of_file(subject_file)
    languages: dict[str, str | None] = {}
    foreign = [
        place
        for place in places
        if place[1] is not None
        and languages.setdefault(place[1], store.language_of_file(place[1])) != own
    ]
    return named(UNKNOWN_PROCEDURE_FILES, foreign, cap)
