"""A made-up library shop: a small git repo and the briefing data that belongs to it (R2.4)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from wiki_kit.briefing import code_words
from wiki_kit.briefing.index import CHANGES, REQUESTS, ROWS, SQL, Index
from wiki_kit.briefing.settings import Settings, settings
from wiki_kit.config import CONFIG_NAME, load_config

DESK, CARD = "app/Loans/LoanDesk.php", "app/Members/MemberCard.php"
OVERDUE = "db/procs/OverdueLoans.sql"
RECORD = "docs/checks/FIELD-11_renewal.md"
FILES = {
    DESK: "<?php\n// FIELD-12 keeps the reservation check\nclass LoanDesk {\n"
    "  function renewLoan() { return 'renewal'; }\n  function closeDesk() {}\n}\n",
    CARD: "<?php\nclass MemberCard {\n  function printCard() { return 'card'; }\n}\n",
    OVERDUE: "CREATE PROCEDURE dbo.OverdueLoans AS SELECT DueOn FROM dbo.Loan\n",
    RECORD: "# Renewal of a reserved book\n\nLoanDesk was checked at the front desk.\n",
    "tests/FIELD13_DeskTest.php": "<?php\nclass LoanDeskTest { /* LoanDesk */ }\n",
}
BRIEFING: dict[str, Any] = {
    "code_dirs": ["app"],
    "test_dirs": ["tests"],
    "record_dirs": ["docs/checks"],
    "since": "2026-01-01T00:00:00Z",
    "requests": "merged.json",
    "sql": {"dirs": ["db/procs"], "schema": "dbo"},
    "class_file_endings": [".php"],
    "confirmed_by": [{"label": "client", "says": "the client"}],
    "limits": {"common_table_share": 1},
}
CONFIG: dict[str, Any] = {
    "schema_version": 3,
    "tracker": {
        "kind": "jira",
        "project": "FIELD",
        "key_pattern": r"FIELD-\d+",
        "base_url": "https://tracker.example.org",
    },
    "briefing": BRIEFING,
}


def run_git(root: Path, *args: str) -> str:
    who = ("-c", "user.name=T", "-c", "user.email=t@example.org", "-c", "core.autocrlf=false")
    done = subprocess.run(
        ["git", *who, *args], cwd=root, check=True, capture_output=True, text=True, encoding="utf-8"
    )
    return done.stdout.strip()


def save(root: Path, files: dict[str, str], message: str) -> str:
    """Commit ``files``; the commit's id."""
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    if not (root / ".git").exists():
        run_git(root, "init", "-q")
    run_git(root, "add", "--", *files)
    run_git(root, "commit", "-qm", message)
    return run_git(root, "rev-parse", "HEAD")


def row(src: str, text: str, ticket: str, **more: Any) -> dict[str, Any]:
    base = {"doc": "", "date": "2026-03-01", "region": "not stated", "title": "", "head": ""}
    return {"src": src, **base, "ticket": ticket, "keys": [ticket], "text": text, **more}


def change(name: str, key: str, files: list[str], **more: Any) -> dict[str, Any]:
    base = {"at": "2026-03-01T10:00:00+00:00", "request": int(key[6:]), "title": "", "tests": []}
    return {"id": name, **base, "keys": [key], "files": files, "methods": [], "tables": [], **more}


def request(number: int, key: str, title: str, summary: str, **more: Any) -> dict[str, Any]:
    base = {"ticket_title": title, "cause": "", "region": "not stated", "broke": []}
    at = "2026-03-01T11:00:00+00:00"
    return {
        "number": number, "at": at, "keys": [key], "title": title, "summary": summary, **base,
        "hidden": False, **more,
    }  # fmt: skip


def data() -> dict[str, Any]:
    """What a build would have written: three tickets on the loan desk, one on the card."""
    renew = [[DESK, "renewLoan"]]
    return {
        ROWS: [
            row("change", "refuse the renewal of a reserved book", "FIELD-11"),
            row(
                "docs",
                "The renewal button stays off while another member holds a reservation.",
                "FIELD-11", doc=RECORD, title="Renewal of a reserved book", head="Expected",
            ),
            row(
                "fact", "A reserved book has no second renewal, on purpose.", "FIELD-12",
                id="FIELD-12/1", proof="client", by_design=True,
            ),
            row("change", "print the member card without its photo", "FIELD-20"),
        ],
        CHANGES: [
            change("c1", "FIELD-11", [DESK], title="refuse a renewal", methods=renew,
                   tables=["loan"], tests=["tests/LoanDeskTest.php"]),
            change("c2", "FIELD-12", [DESK, OVERDUE], title="keep the reservation check",
                   methods=[*renew, [DESK, "goneMethod"]], at="2026-04-02T10:00:00+00:00"),
            change("c3", "FIELD-20", [CARD], title="member card", methods=[[CARD, "printCard"]]),
        ],
        REQUESTS: [
            request(11, "FIELD-11", "Renewal of a reserved book", "The desk refuses the renewal."),
            request(12, "FIELD-12", "Renewal keeps the reservation check", "It checks again.",
                    broke=[11]),
            request(20, "FIELD-20", "Member card without photo", "The card prints."),
        ],
        SQL: {"objects": {"overdueloans": ["OverdueLoans", OVERDUE]},
              "changes": {"c2": ["overdueloans"]}},
    }  # fmt: skip


def write_data(folder: Path, given: dict[str, Any]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, value in given.items():
        rows = (
            [json.dumps(one) for one in value] if isinstance(value, list) else [json.dumps(value)]
        )
        (folder / name).write_text("\n".join(rows) + "\n", encoding="utf-8")


def configured(root: Path, **briefing: Any) -> Settings:
    config = CONFIG | {"briefing": BRIEFING | briefing}
    (root / CONFIG_NAME).write_text(json.dumps(config), encoding="utf-8")
    return settings(load_config(root))


def library(root: Path, given: dict[str, Any] | None = None, **briefing: Any) -> Settings:
    """The repo at one commit, its data and its code words."""
    save(root, FILES, "start")
    made = configured(root, **briefing)
    write_data(made.data, given or data())
    code_words.build(root, made.data, made.searched_dirs, ["HEAD"])
    return made


def opened(made: Settings) -> Index:
    return Index.open(made)
