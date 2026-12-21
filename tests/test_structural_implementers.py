"""503 — ``find_implementations`` lists the classes that satisfy a structural Protocol.

Red on the base: no ``structural`` rows, no ``extra.structural`` mark, no cost script. Unit arms
seed the store; the integration arm runs the Python adapter through ``full_build`` (R6.9).
"""

from __future__ import annotations

import shlex
import subprocess
import sys
from pathlib import Path

from code_atlas import contract
from code_atlas.config import load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from code_atlas.tools import find_implementations
from scripts.structural_match_cost import main as cost_main
from tests.python_adapter_cli import ENTRY, needs_python, parse_file
from tests.test_nav_tools import db_config, edge, node, seed_file

FLAG = {contract.STRUCTURAL_FLAG: True}


def proto(qname: str, path: str = "a.py", *, structural: bool = True) -> dict[str, object]:
    row = node("Interface", qname.rsplit(".", 1)[-1], qname, path)
    if structural:
        row["extra"] = dict(FLAG)
    return row


def member(
    container: str, name: str, path: str = "a.py", kind: str = "Method"
) -> dict[str, object]:
    return node(kind, name, f"{container}::{name}", path)


def cls(qname: str, path: str = "a.py") -> dict[str, object]:
    return node("Class", qname.rsplit(".", 1)[-1], qname, path)


def ask(tmp_path: Path, qname: str, **kwargs: object) -> dict[str, object]:
    return find_implementations.create(db_config(tmp_path))(qname, detail_level="minimal", **kwargs)


def qnames(result: dict[str, object]) -> list[object]:
    return [hit["qname"] for hit in result["results"]]  # type: ignore[index, union-attr]


def _seed_two_method(tmp_path: Path, store: GraphStore, *, structural: bool = True) -> None:
    seed_file(
        store,
        "a.py",
        [
            proto("m.P", structural=structural),
            member("m.P", "open"),
            member("m.P", "close"),
            member("m.P", "__call__"),
            cls("m.Full"),
            member("m.Full", "open"),
            member("m.Full", "close"),
            cls("m.Partial"),
            member("m.Partial", "open"),
        ],
        [],
        root=tmp_path,
    )


def test_full_class_lists_structural_partial_does_not(tmp_path: Path) -> None:
    """AC1 on a seeded store: Full listed as HEURISTIC + structural, Partial not."""
    with GraphStore(tmp_path / "graph.db") as store:
        _seed_two_method(tmp_path, store)
    result = ask(tmp_path, "m.P")
    assert result["results"] == [
        {
            "qname": "m.Full",
            "file": "a.py",
            "line": 1,
            "kind": "IMPLEMENTS",
            "confidence_tier": "HEURISTIC",
            "structural": True,
        }
    ]
    assert result["total_count"] == 1


def test_unmarked_interface_answers_as_today(tmp_path: Path) -> None:
    """An ABC-like Interface without the mark gets no structural rows."""
    with GraphStore(tmp_path / "graph.db") as store:
        _seed_two_method(tmp_path, store, structural=False)
    result = ask(tmp_path, "m.P")
    assert result["results"] == []
    assert result["total_count"] == 0


def test_nominal_subclass_lists_as_today(tmp_path: Path) -> None:
    """AC2 + H3: a declared implementer keeps its one row; its subclass is not structural."""
    with GraphStore(tmp_path / "graph.db") as store:
        seed_file(
            store,
            "a.py",
            [
                proto("m.P"),
                member("m.P", "draw"),
                cls("m.Circle"),
                member("m.Circle", "draw"),
                cls("m.Dot"),
            ],
            [
                edge("IMPLEMENTS", "m.Circle", "m.P", "a.py", target_qname="m.P"),
                edge("EXTENDS", "m.Dot", "m.Circle", "a.py", target_qname="m.Circle"),
            ],
            root=tmp_path,
        )
    result = ask(tmp_path, "m.P")
    assert result["results"] == [
        {
            "qname": "m.Circle",
            "file": "a.py",
            "line": 1,
            "kind": "IMPLEMENTS",
            "confidence_tier": "RESOLVED",
        }
    ]


def test_dunder_only_protocol_matches_nothing(tmp_path: Path) -> None:
    """W4-a: no non-dunder member, no structural rows."""
    with GraphStore(tmp_path / "graph.db") as store:
        seed_file(
            store,
            "a.py",
            [proto("m.P"), member("m.P", "__len__"), cls("m.C"), member("m.C", "__len__")],
            [],
            root=tmp_path,
        )
    assert ask(tmp_path, "m.P")["results"] == []


def test_inherited_members_count_on_both_sides(tmp_path: Path) -> None:
    """W4-b + H5: a derived Protocol needs its base's members; a class may inherit them."""
    with GraphStore(tmp_path / "graph.db") as store:
        seed_file(
            store,
            "a.py",
            [
                proto("m.Base"),
                member("m.Base", "read"),
                proto("m.P"),
                member("m.P", "write"),
                cls("m.Reader"),
                member("m.Reader", "read"),
                cls("m.ReadWrite"),
                member("m.ReadWrite", "write", kind="Property"),
                cls("m.WriteOnly"),
                member("m.WriteOnly", "write"),
            ],
            [
                edge("IMPLEMENTS", "m.P", "m.Base", "a.py", target_qname="m.Base"),
                edge("EXTENDS", "m.ReadWrite", "m.Reader", "a.py", target_qname="m.Reader"),
            ],
            root=tmp_path,
        )
    assert qnames(ask(tmp_path, "m.P")) == ["m.ReadWrite"]


def test_no_cap_and_paging_spans_declared_then_structural(tmp_path: Path) -> None:
    """W4-c + R5.8: every match listed, after the declared rows, one total across both."""
    nodes = [proto("m.P"), member("m.P", "run"), cls("m.Declared"), member("m.Declared", "run")]
    for index in range(5):
        nodes += [cls(f"m.S{index}"), member(f"m.S{index}", "run")]
    with GraphStore(tmp_path / "graph.db") as store:
        seed_file(
            store,
            "a.py",
            nodes,
            [edge("IMPLEMENTS", "m.Declared", "m.P", "a.py", target_qname="m.P")],
            root=tmp_path,
        )
    whole = ask(tmp_path, "m.P")
    assert qnames(whole) == ["m.Declared", "m.S0", "m.S1", "m.S2", "m.S3", "m.S4"]
    assert whole["total_count"] == 6
    page = ask(tmp_path, "m.P", limit=2, offset=2)
    assert qnames(page) == ["m.S1", "m.S2"]
    assert page["total_count"] == 6 and page["truncated"] is True


def test_cost_script_prints_counts(tmp_path: Path, capsys: object) -> None:
    """W1-b: the anchor script reads an index and prints compares and matches beside seconds."""
    with GraphStore(tmp_path / "graph.db") as store:
        _seed_two_method(tmp_path, store)
    assert cost_main([str(tmp_path / "graph.db")]) == 0
    out = capsys.readouterr().out  # type: ignore[attr-defined]
    assert out.startswith("interfaces=1 classes=2 compare_bound=2 matches=1 match_s=")


@needs_python
def test_adapter_marks_protocol_not_abc() -> None:
    """W3-a: the Python adapter marks a PEP 544 Protocol structural; an ABC stays nominal."""
    nodes = {
        n["qualified_name"]: n for n in parse_file("tests/fixtures/python/protocol_abc.py")["nodes"]
    }
    drawable = next(n for q, n in nodes.items() if q.endswith(".Drawable"))
    shape = next(n for q, n in nodes.items() if q.endswith(".Shape"))
    assert (drawable.get("extra") or {}).get(contract.STRUCTURAL_FLAG) is True
    assert contract.STRUCTURAL_FLAG not in (shape.get("extra") or {})


@needs_python
def test_find_implementations_over_a_built_index(tmp_path: Path) -> None:
    """AC1 end to end: adapter mark → full_build → tool."""
    (tmp_path / "ports.py").write_text(
        "from typing import Protocol\n\n\n"
        "class Station(Protocol):\n"
        "    def connect(self) -> None: ...\n"
        "    def send(self, data: bytes) -> None: ...\n\n\n"
        "class HttpStation:\n"
        "    def connect(self) -> None:\n        return None\n\n"
        "    def send(self, data: bytes) -> None:\n        return None\n\n\n"
        "class HalfStation:\n"
        "    def connect(self) -> None:\n        return None\n",
        encoding="utf-8",
    )
    for git in (["git", "init", "-q"], ["git", "add", "-A"]):
        subprocess.run(git, cwd=tmp_path, check=True, capture_output=True)
    db_path = tmp_path / ".code-atlas" / "graph.db"
    config = load_config(
        tmp_path,
        {
            "CA_WORKERS": "1",
            "CA_DB_PATH": str(db_path),
            "CA_PYTHON_CMD": shlex.join([sys.executable, str(ENTRY), "--server"]),
        },
    )
    with GraphStore(db_path) as store:
        assert full_build(config, store).failed == 0
    result = find_implementations.create(config)("ports.Station", detail_level="minimal")
    assert qnames(result) == ["ports.HttpStation"]
    assert result["results"][0]["structural"] is True  # type: ignore[index]
    assert result["results"][0]["confidence_tier"] == "HEURISTIC"  # type: ignore[index]
