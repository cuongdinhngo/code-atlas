"""A made-up repo with a curated wiki, for the ``rules`` tests (540). Every name is synthetic."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

DOMAINS: dict[str, Any] = {
    "format": 1,
    "regions": ["EU", "US"],
    "roles": {"facts": ["client", "product"], "decisions": ["client", "product", "tester"]},
    "source_pattern": r"^(FIELD-[0-9]+ (comment [0-9]+|description)|docs/.+\.md)",
    "forbidden_paths": ["customers/"],
    "domains": {
        "orders": {
            "name": "Orders and refunds",
            "covers": "orders, refunds, vouchers",
            "words": ["refund", "voucher"],
            "code_pattern": "Order|Refund",
        },
        "stock": {"name": "Stock", "covers": "stock levels", "words": ["shelf"]},
    },
}


def fact(id: str = "orders.12.a", **changed: Any) -> dict[str, Any]:
    return {
        "id": id,
        "topic": "refund limit",
        "region": ["EU"],
        "today": "Amount above the limit: the save is refused.",
        "today_source": "code",
        "today_trust": "read in code",
        "client_requires": "A manager can go above the limit.",
        "client_by": "product",
        "client_source": "FIELD-12 comment 345",
        "client_quote": "managers may exceed it",
        "code": [{"at": "src/Refund.php"}],
        "tickets": ["FIELD-12"],
        "date": "2026-01-15",
    } | changed


def decision(id: str = "orders.D1", **changed: Any) -> dict[str, Any]:
    return {
        "id": id,
        "topic": "refund limit",
        "region": ["EU", "US"],
        "customers": "all",
        "decision": "A refund never goes to a different card.",
        "confirmed_by": "product",
        "source": ["FIELD-20 comment 501"],
        "quote": "same card only",
        "tables": [],
        "code": [{"at": "src/Refund.php#CARD_ID"}],
        "tickets": ["FIELD-20"],
    } | changed


def write_lines(root: Path, name: str, *rows: dict[str, Any] | str) -> Path:
    """``wiki/domains/<name>.jsonl``; a string is written as the line it is."""
    path = root / "wiki" / "domains" / f"{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [row if isinstance(row, str) else json.dumps(row) for row in rows]
    path.write_bytes("".join(f"{line}\n" for line in lines).encode())
    return path


def curated(root: Path, **changed: Any) -> Path:
    """The repo: ``domains.json``, one fact, one decision, and the file both stand on."""
    (root / "wiki" / "domains").mkdir(parents=True, exist_ok=True)
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "Refund.php").write_text(
        "<?php\nconst CARD_ID = 1;\nfunction limit() { return 5; }\n", encoding="utf-8"
    )
    (root / "wiki" / "domains.json").write_text(json.dumps(DOMAINS | changed), encoding="utf-8")
    write_lines(root, "orders/facts", fact())
    write_lines(root, "orders/decisions", decision())
    return root


SOURCES = {
    "src/Refund.php": (
        "<?php\nclass Refund {\n    const CARD_ID = 1;\n"
        "    /** What the limit is. */\n"
        "    public function limit() {\n        return 5; // euros\n    }\n"
        "    public function other() {\n        return 1;\n    }\n}\n"
        "class Voucher {\n    public function limit() {\n        return 9;\n    }\n}\n"
    ),
    "src/cart.js": (
        "var Cart = {};\n// Cart.total = function () { old }\n"
        "Cart.total = function (rows) {\n    return rows.length + '}'; // }\n};\n"
        "function plain() {\n    return 1;\n}\nclass Row {\n    size() { return 2; }\n}\n"
    ),
    "src/shop.css": ".refund { color: red; }\n.voucher { color: blue; }\n",
    "docs/refunds.md": "# Refunds\nA manager can go above the limit.\n",
    "db/schema.sql": (
        "CREATE TABLE dbo.Refund (Id INT, Amount INT)\nGO\n"
        "CREATE VIEW dbo.OnlyInSchema AS\nSELECT Id FROM dbo.Refund\nGO\n"
        "CREATE VIEW dbo.Totals AS\nSELECT 1 AS Total\nGO\n"
        "CREATE PROCEDURE NoSchema AS\nBEGIN\n    SELECT 1\nEND\nGO\n"
    ),
    "db/V9__totals.sql": (
        "CREATE OR ALTER VIEW dbo.Totals AS\nSELECT SUM(Amount) AS Total FROM dbo.Refund\nGO\n"
        "ALTER TABLE dbo.Refund ADD Note INT\nGO\n"
        "EXEC('CREATE VIEW dbo.InText AS SELECT Id FROM dbo.Refund')\nGO\n"
    ),
}


def coded(root: Path) -> Path:
    """The curated repo in git, over real PHP, script, style, document and SQL files."""
    curated(root)
    for name, text in SOURCES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
    (root / ".gitignore").write_text(".code-atlas/\n", encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    commit(root)
    return root


def git(root: Path, *argv: str) -> None:
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false")
    subprocess.run(["git", *identity, *argv], cwd=root, check=True, capture_output=True)


def commit(root: Path) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-qm", "change")
