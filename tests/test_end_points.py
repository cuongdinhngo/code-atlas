"""Task 528 — asked for the end points, `find_callers` returns only where each walk ends."""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

import pytest

from code_atlas.config import Config, ConfigError, load_config
from code_atlas.indexer import full_build
from code_atlas.store import GraphStore
from code_atlas.tools import find_callers
from tests.php_adapter_cli import ENTRY, PHP, needs_php

RULE = "\\Shop\\Rule::check"
FILES = {
    "src/Rule.php": """<?php
namespace Shop;
class Rule {
  public function check($v) { return 1; }
  public function lonely() { return 1; }
}
interface Step { public function run(); }
class CheckStep implements Step { public function run() { return (new Rule())->check(1); } }
class Service {
  public function save(Step $s) { return $s->run(); }
  public function each($rows) {
    return array_map(function ($r) { return (new Rule())->check($r); }, $rows);
  }
  public function unused() { return (new Rule())->check(3); }
}
""",
    "src/Pages.php": """<?php
namespace Shop\\Web;
use Shop\\{Service, CheckStep, Rule};
class Order {
  public function saveAction() { return (new Service())->save(new CheckStep()); }
  public function listAction() { return $this->rows(); }
  private function rows() { return (new Service())->each([]); }
  public function guessAction($thing) { return $thing->check(5); }
}
""",
    "src/Api/OrderApi.php": """<?php
namespace Shop\\Api;
class OrderApi { public function post() { return (new \\Shop\\Rule())->check(1); } }
""",
    "cron/nightly.php": "<?php\n$rule = new \\Shop\\Rule();\n$rule->check(1);\n",
    "public/index.php": """<?php
namespace Shop\\Front;
(new \\Shop\\Web\\Order())->saveAction();
""",
    "tests/RuleTest.php": """<?php
namespace Shop\\Tests;
class RuleTest { public function testCheck() { return (new \\Shop\\Rule())->check(1); } }
""",
}
PATTERNS = "action=*Action, api=*\\Api\\*::*, script=cron/*"


@pytest.fixture(scope="module")
def shop(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("shop")
    for rel, body in FILES.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(body, encoding="utf-8")
    for git in (["git", "init", "-q"], ["git", "add", "-A"]):
        subprocess.run(git, cwd=root, check=True, capture_output=True)
    config = _config(root)
    with GraphStore(config.db_path) as store:
        assert full_build(config, store).failed == 0
    return root


def _config(root: Path, patterns: str = PATTERNS) -> Config:
    command = shlex.join([str(PHP), str(ENTRY), "--server"])
    return load_config(root, {"CA_WORKERS": "1", "CA_PHP_CMD": command, "CA_END_POINTS": patterns})


def _rows(payload: dict[str, object], field: str = "results") -> dict[str, dict[str, object]]:
    rows = payload[field]
    assert isinstance(rows, list)
    return {str(row["qname"]).rsplit("\\", 1)[-1]: row for row in rows}


@needs_php
def test_only_the_end_points_come_back_each_with_its_kind_and_path(shop: Path) -> None:
    payload = find_callers.create(_config(shop))(RULE, end_points=True)
    rows = _rows(payload)
    assert {name: row["end_point"] for name, row in rows.items()} == {
        "OrderApi::post": "api",
        "cron/nightly.php": "script",
        "Order::saveAction": "action",
        "Order::listAction": "action",
        "public/index.php": "file",
    }
    assert payload["total_count"] == 5 and payload["truncated"] is False
    save = rows["Order::saveAction"]
    assert save["path"] == [
        "\\Shop\\Web\\Order::saveAction",
        "\\Shop\\Service::save",
        "\\Shop\\CheckStep::run",
        RULE,
    ]
    assert (save["depth"], save["through_parent"]) == (3, ["\\Shop\\Step::run"])


@needs_php
def test_a_closure_leads_to_the_function_that_holds_it(shop: Path) -> None:
    row = _rows(find_callers.create(_config(shop))(RULE, end_points=True))["Order::listAction"]
    path = row["path"]
    assert isinstance(path, list)
    assert path[1:3] == ["\\Shop\\Web\\Order::rows", "\\Shop\\Service::each"]


@needs_php
def test_an_unsure_link_and_a_dead_end_are_named(shop: Path) -> None:
    payload = find_callers.create(_config(shop))(RULE, end_points=True)
    stopped = _rows(payload, "stopped_at")["Order::guessAction"]
    assert (stopped["confidence_tier"], stopped["end_point"]) == ("HEURISTIC", "action")
    assert set(_rows(payload, "without_caller")) == {"Service::unused"}
    assert (payload["stopped_at_count"], payload["without_caller_count"]) == (1, 1)
    assert "testCheck" not in str(payload)


@needs_php
def test_without_patterns_only_files_are_end_points(shop: Path) -> None:
    payload = find_callers.create(_config(shop, ""))(RULE, end_points=True)
    assert set(_rows(payload)) == {"cron/nightly.php", "public/index.php"}
    assert "end_points_hint" in payload


@needs_php
def test_paging_and_an_empty_answer(shop: Path) -> None:
    ask = find_callers.create(_config(shop))
    pages = [ask(RULE, end_points=True, limit=2, offset=o) for o in (0, 2, 4)]
    assert [len(_rows(p)) for p in pages] == [2, 2, 1]
    assert [p["truncated"] for p in pages] == [True, True, False]
    alone = ask("\\Shop\\Rule::lonely", end_points=True)
    assert (alone["results"], alone["reason"]) == ([], "no_matches")


@needs_php
def test_it_refuses_a_filter_it_would_ignore(shop: Path) -> None:
    with pytest.raises(ValueError, match="end_points"):
        find_callers.create(_config(shop))(RULE, end_points=True, depth=3)


@pytest.mark.parametrize("bad", ["action", "=x", "action="])
def test_a_malformed_pattern_is_refused(tmp_path: Path, bad: str) -> None:
    with pytest.raises(ConfigError, match="kind=pattern"):
        load_config(tmp_path, {"CA_END_POINTS": bad})


def test_the_project_file_holds_the_patterns_as_a_list(tmp_path: Path) -> None:
    (tmp_path / ".code-atlas.toml").write_text('end_points = ["page=*.view"]\n', encoding="utf-8")
    assert load_config(tmp_path, {}).end_points == (("page", "*.view"),)
