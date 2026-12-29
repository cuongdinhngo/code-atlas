"""Task 521 — a test double named like a production method must not unlink its callers."""

from __future__ import annotations

import shlex
import shutil
from pathlib import Path

import pytest

from code_atlas.config import Config, load_config
from code_atlas.indexer import full_build, incremental_update
from code_atlas.store import GraphStore
from code_atlas.tools import find_callers

ADAPTER = Path(__file__).resolve().parent.parent / "adapters" / "php"
PHP = shutil.which("php")
needs_php = pytest.mark.skipif(
    PHP is None or not (ADAPTER / "vendor" / "autoload.php").is_file(),
    reason="needs php and the adapter's composer vendor",
)
SUBJECT = "\\Shop\\Account::canSeePrices"
ACCOUNT = """<?php
namespace Shop;
class Account
{
    public static function current() { return new self(); }
    public static function byId($id) { return new self(); }
    public function canSeePrices() { return true; }
}
"""
PRICE_LIST = """<?php
namespace Shop;
class PriceList
{
    public function show()
    {
        return Account::current()->canSeePrices();
    }
    public function export($id)
    {
        $account = Account::byId($id);
        return $account->canSeePrices();
    }
    public function printFor($account)
    {
        return $account->canSeePrices();
    }
}
"""
FAKE = """<?php
namespace ShopTests;
class CartTest
{
    public function testCart()
    {
        return new class {
            public function canSeePrices(): bool { return false; }
        };
    }
}
"""
RIVAL = """<?php
namespace Shop;
class Guest { public function canSeePrices() { return false; } }
"""
SOURCES = {"src/Account.php": ACCOUNT, "src/PriceList.php": PRICE_LIST}
CALLS = {("src/PriceList.php", 7), ("src/PriceList.php", 12), ("src/PriceList.php", 16)}


def _config(root: Path, sources: dict[str, str]) -> Config:
    for path, body in sources.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(body, encoding="utf-8")
    command = shlex.join([str(PHP), str(ADAPTER / "index.php"), "--server"])
    return load_config(root, {"CA_WORKERS": "1", "CA_PHP_CMD": command})


def _full(root: Path, sources: dict[str, str]) -> Config:
    config = _config(root, sources)
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).failed == 0
    return config


def _calls(config: Config) -> list[tuple[object, ...]]:
    with GraphStore(config.db_path) as store:
        return sorted(
            (e["file_path"], e["line"], str(e["target_raw"]), str(e["target_qname"]),
             str(e["confidence_tier"]))
            for e in store.calls_ending_with_target_raw("canSeePrices")
        )


def _sites(answer: dict[str, object]) -> set[tuple[object, object]]:
    rows = answer["results"]
    assert isinstance(rows, list)
    return {(row["file"], row["line"]) for row in rows}


@needs_php
def test_a_test_double_leaves_the_production_calls_linked(tmp_path: Path) -> None:
    config = _full(tmp_path, {**SOURCES, "tests/CartTest.php": FAKE})
    answer = find_callers.create(config)(SUBJECT)
    assert _sites(answer) == CALLS, answer
    assert answer["reason"] == "ok"
    assert answer["tier_census"] == {"HEURISTIC": 3}  # a name match is never certain
    assert "unresolved_receivers" not in answer


@needs_php
def test_two_production_classes_stay_ambiguous_and_every_call_is_counted(tmp_path: Path) -> None:
    config = _full(tmp_path, {**SOURCES, "src/Guest.php": RIVAL})
    assert {row[3] for row in _calls(config)} == {"None"}
    answer = find_callers.create(config)(SUBJECT)
    assert answer["reason"] == "proximity_candidates"
    assert _sites(answer) == CALLS
    assert answer["unresolved_receivers"] == 3


@needs_php
def test_a_test_file_still_sees_its_own_double_as_a_rival(tmp_path: Path) -> None:
    caller = PRICE_LIST.replace("namespace Shop;", "namespace ShopTests;")
    config = _full(tmp_path, {**SOURCES, "tests/CartTest.php": FAKE, "tests/ListTest.php": caller})
    untyped = [row for row in _calls(config) if row[0] == "tests/ListTest.php" and row[1] == 16]
    assert [row[3] for row in untyped] == ["None"]


@needs_php
@pytest.mark.parametrize("path, body", [("tests/CartTest.php", FAKE), ("src/Guest.php", RIVAL)])
def test_an_incremental_build_agrees_with_a_full_one(
    tmp_path: Path, path: str, body: str
) -> None:
    alone = _calls(_full(tmp_path / "alone", SOURCES))
    beside = _calls(_full(tmp_path / "beside", {**SOURCES, path: body}))
    config = _full(tmp_path / "moving", SOURCES)

    _config(tmp_path / "moving", {path: body})
    with GraphStore(config.db_path) as store:
        incremental_update(config, store, [path])
    assert _calls(config) == beside

    (tmp_path / "moving" / path).unlink()
    with GraphStore(config.db_path) as store:
        incremental_update(config, store, [path])
    assert _calls(config) == alone
