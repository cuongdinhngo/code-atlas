"""Task 527 — a caller that holds the parent type is a caller of the method that overrides it."""

from __future__ import annotations

import shlex
from pathlib import Path

import pytest

from code_atlas.config import Config, load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from code_atlas.tools import find_callers
from tests.php_adapter_cli import ENTRY, PHP, needs_php
from tests.test_worktree_overlay import _commit, _git

pytestmark = needs_php

SOURCE = """<?php
namespace Shop;
interface Mailer { public function send($m); }
abstract class Base implements Mailer {
  public function send($m) { return 1; }
  public static function make() { return 1; }
  private function secret() { return 1; }
  public function run() { $this->secret(); return $this->send(1); }
}
class Mid extends Base {}
class Post extends Mid {
  public function send($m) { return parent::send($m); }
  public static function make() { return 2; }
  public function secret() { return 3; }
}
class Sms extends Base { public function other() { return 1; } }
class Page {
  function byInterface(Mailer $m) { $m->send(1); $m->send(2); }
  function byBase(Base $b) { $b->send(null); }
  function byMid(Mid $b) { $b->send(1); }
  function byPost(Post $b) { $b->send(1); }
  function both(Post $b, Base $c) { $b->send(1); $c->send(1); }
  function bySms(Sms $b) { $b->send(1); Base::make(); }
  function showAction(Post $p) { return $p->run(); }
}
"""
TESTS = """<?php
namespace Shop\\Tests;
class PageTest { function testSend(\\Shop\\Base $b) { $b->send(1); } }
"""
POST = "\\Shop\\Post::send"


@pytest.fixture(scope="module")
def shop(tmp_path_factory: pytest.TempPathFactory) -> Config:
    root = tmp_path_factory.mktemp("shop")
    (root / "src").mkdir()
    (root / "tests").mkdir()
    (root / "src" / "Shop.php").write_text(SOURCE, encoding="utf-8")
    (root / "tests" / "PageTest.php").write_text(TESTS, encoding="utf-8")
    _git(root, "init", "-q")
    _commit(root)
    env = {"CA_WORKERS": "1", "CA_PHP_CMD": shlex.join([str(PHP), str(ENTRY), "--server"])}
    config = load_config(root, env)
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).failed == 0
    return config


def _rows(payload: dict[str, object]) -> dict[str, object]:
    """Caller → the parent method it goes through, or None for a direct call."""
    rows = payload["results"]
    assert isinstance(rows, list)
    return {str(row["qname"]).rsplit("\\", 1)[-1]: row.get("through_parent") for row in rows}


def test_callers_through_a_parent_are_listed_and_marked(shop: Config) -> None:
    payload = find_callers.create(shop)(POST)
    base, mailer = "\\Shop\\Base::send", "\\Shop\\Mailer::send"
    assert _rows(payload) == {
        "Page::byPost": None,
        "Page::both": None,
        "Base::run": base,
        "Page::byBase": base,
        "Page::byMid": base,
        "PageTest::testSend": base,
        "Page::byInterface": mailer,
    }
    assert payload["reason"] == "ok"
    assert (payload["total_count"], payload["through_parent_count"]) == (7, 5)
    assert (payload["production_count"], payload["test_count"]) == (6, 1)


def test_a_static_or_private_member_is_not_replaced(shop: Config) -> None:
    for name in ("make", "secret"):
        payload = find_callers.create(shop)(f"\\Shop\\Post::{name}")
        assert (payload["results"], payload.get("through_parent_count")) == ([], None), name


def test_paging_and_filters_cover_both_groups(shop: Config) -> None:
    ask = find_callers.create(shop)
    seen: list[str] = []
    for offset in range(0, 8, 2):
        page = ask(POST, limit=2, offset=offset)
        seen += _rows(page)
        assert page["truncated"] is (offset < 6), offset
    assert len(seen) == len(set(seen)) == 7
    assert "PageTest::testSend" not in _rows(ask(POST, exclude_tests=True))
    assert set(_rows(ask(POST, arg_position=1, arg_is="null"))) == {"Page::byBase"}


def test_a_deeper_walk_goes_on_from_a_caller_through_a_parent(shop: Config) -> None:
    rows = _rows(find_callers.create(shop)(POST, depth=2))
    assert "Page::showAction" in rows and rows["Base::run"] == "\\Shop\\Base::send"


def test_an_edited_file_keeps_its_caller_through_a_parent(shop: Config, tmp_path: Path) -> None:
    """The worktree's own edges name the receiver's type, never the method it resolves to."""
    worktree = tmp_path / "wt"
    _git(shop.root, "worktree", "add", "-q", "-b", "edit", str(worktree))
    edited = TESTS.replace("Base $b", "Mid $b").replace("testSend", "testMid")
    (worktree / "tests" / "PageTest.php").write_text(edited, encoding="utf-8")
    rows = _rows(find_callers.create(shop)(POST, caller_root=str(worktree)))
    assert rows["PageTest::testMid"] == "\\Shop\\Mid::send"
    assert "PageTest::testSend" not in rows and rows["Base::run"] == "\\Shop\\Base::send"


def test_the_parent_keeps_its_own_answer(shop: Config) -> None:
    payload = find_callers.create(shop)("\\Shop\\Mailer::send")
    assert _rows(payload) == {"Page::byInterface": None}
