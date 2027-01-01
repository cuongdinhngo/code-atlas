"""The curated lines a tool puts beside its answer about a piece of code (542).

They are read from the caller's checkout. A repo with no curated wiki this version reads, or code
no line stands on, gets the answer it always got.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path

from code_atlas import asks, contract, curated, curated_code
from code_atlas.config import Config
from code_atlas.curated import DECISION, Line, Print
from code_atlas.curated_lines import (
    FIRST,
    IDS,
    MORE,
    HiddenKeysUnread,
    Site,
    by_state,
    cut,
    hidden_scan,
    names_hidden,
    standing,
    states,
)
from code_atlas.ref_check import caller_checkout
from code_atlas.store import ROW_LANGUAGE, GraphStore


def beside(
    config: Config, find: Callable[[], Sequence[Site]], caller_root: Path | None = None
) -> dict[str, object]:
    """``{"curated": ...}`` for a tool's answer about the code ``find`` names, or nothing at all:
    how many lines, their ids and states, and the first ones. ``find`` runs only for a wiki."""
    root = caller_checkout(config, caller_root) or config.root
    if not (root / curated.DOMAINS_FILE).is_file():
        return {}
    if asks.only_ask(root):
        return {}
    try:
        lines = curated.load(root).lines
    except (curated.NoWiki, OSError):
        return {}
    on, naming = standing(lines, find())
    if not on and not naming:
        return {}
    block: dict[str, object] = {}
    scan = None
    try:
        scan = hidden_scan(root)
    except HiddenKeysUnread as unread:
        block["note"] = str(unread)
    shown = [line for line in (*on, *naming) if not names_hidden(line, scan)]
    block["total"] = len(shown)
    if len(shown) < len(on) + len(naming):
        block["hidden"] = len(on) + len(naming) - len(shown)
    if shown:
        table_only = {id(line) for line in naming}
        block["ids"] = [line.id for line in shown[:IDS]]
        now = _now(replace(config, root=root), shown)
        for state, ids in by_state(shown, now).items():
            block[_key(state)] = ids[:IDS]
            if len(ids) > IDS:  # a cut list must not make the rest look unchanged
                block[f"{_key(state)}_total"] = len(ids)
        block["lines"] = [_row(line, id(line) in table_only, now) for line in shown[:FIRST]]
        block["more"] = MORE
    return {"curated": block}


def sites_of(store: GraphStore, qnames: Sequence[str], limit: int) -> list[Site]:
    """Where the index holds these qualified names."""
    found = store.nodes_by_qualified_names(list(qnames), limit=limit) if qnames else {}
    return [site_of(store, row) for rows in found.values() for row in rows]


def site_of(store: GraphStore, row: Mapping[str, object]) -> Site:
    path, kind = str(row["file_path"]), str(row["kind"])
    if kind == contract.FILE_KIND:
        return Site(path)
    language = str(row.get(ROW_LANGUAGE) or store.language_of_file(path) or "")
    return Site(path, str(row["qualified_name"]), kind, language)


def _now(config: Config, lines: Sequence[Line]) -> dict[str, Print]:
    """The code under each anchor now. What the index does not hold may still stand in the text,
    where only ``rules --on`` looks: it is not compared, unless the file only uses its name."""
    anchors = {found.at: found for line in lines for found, _ in line.anchors}
    now = {at: curated.fingerprint(config.root, found) for at, found in anchors.items()}
    asked = [
        at for at, found in anchors.items()
        if now[at].state == curated.NOT_COMPARED
        and (found.kind == curated.OBJECT or (found.kind == curated.MEMBER and found.path))
    ]  # fmt: skip
    for at, answer in zip(asked, _asked(config, asked), strict=True):
        if answer["state"] == curated_code.FOUND:
            now[at] = Print(curated.UNCHANGED, str(answer["sha"]))
        elif answer["state"] == curated_code.NONE and answer.get("undefined"):
            now[at] = Print(curated.NOT_FOUND)
    return now


def _asked(config: Config, ats: Sequence[str]) -> list[dict[str, object]]:
    try:
        return curated_code.places(config, [{"at": at} for at in ats]) if ats else []
    except Exception:  # noqa: BLE001 — the state must never cost the tool its answer
        return [{"state": curated_code.UNKNOWN} for _ in ats]


def _key(state: str) -> str:
    return state.replace(" ", "_")


def _row(line: Line, table_only: bool, now: Mapping[str, Print]) -> dict[str, object]:
    row: dict[str, object] = {"id": line.id, "kind": line.kind, "topic": line.topic}
    if line.kind == DECISION:
        row["decision"] = cut(line.text("decision"))
    else:
        row["today"] = cut(line.text("today"))
        row["asked"] = cut(line.text("client_requires"))
    if line.texts("region"):
        row["region"] = line.texts("region")
    customers = line.text("customers")
    if customers and customers.casefold() != "all":
        row["customers"] = cut(customers)
    if table_only:
        row["names_table_only"] = True
    return row | {_key(state): ats for state, ats in states(line, now).items()}
