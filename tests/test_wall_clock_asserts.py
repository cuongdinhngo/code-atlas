"""Task 482: no test measures elapsed time outside ``tests/timing.py``.

A raw one-sample elapsed assert goes red under ``-n auto`` load (478 shipped five such reds). The
guard reads every test file with ``ast`` (R6.7) and refuses a subtraction whose left side reads a
clock; ``tests/timing.py`` is the one file allowed to hold that shape.
"""

from __future__ import annotations

import ast
import time
from pathlib import Path

import pytest

from tests.timing import fastest, timed

TESTS = Path(__file__).resolve().parent
HELPER = TESTS / "timing.py"
CLOCKS = frozenset({"perf_counter", "perf_counter_ns", "monotonic", "monotonic_ns", "time"})


def _reads_a_clock(node: ast.expr) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
    return name in CLOCKS


def raw_elapsed(source: str) -> list[int]:
    """Line numbers of every ``<clock>() - x`` in ``source``."""
    return [
        node.lineno
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.BinOp)
        and isinstance(node.op, ast.Sub)
        and _reads_a_clock(node.left)
    ]


def _test_sources() -> list[Path]:
    return [
        path
        for path in sorted(TESTS.rglob("*.py"))
        if "fixtures" not in path.relative_to(TESTS).parts and path != HELPER
    ]


def test_no_test_measures_elapsed_time_outside_the_helper() -> None:
    sources = _test_sources()
    assert len(sources) > 100, f"the sweep read only {len(sources)} files (R6.5)"
    hits = [
        f"{path.relative_to(TESTS.parent).as_posix()}:{line}"
        for path in sources
        for line in raw_elapsed(path.read_text(encoding="utf-8"))
    ]
    assert hits == [], "measure through tests/timing.py, not a raw clock:\n" + "\n".join(hits)


def test_the_detector_sees_the_shape_it_forbids() -> None:
    """Positive control: the helper holds the shape; a planted assert in each spelling is caught."""
    assert raw_elapsed(HELPER.read_text(encoding="utf-8")), "the detector missed tests/timing.py"
    planted = (
        "import time\nfrom time import perf_counter\n"
        "s = time.monotonic()\nassert time.monotonic() - s < 1\n"
        "assert (perf_counter() - s) / 5 < 1\n"
    )
    assert raw_elapsed(planted) == [4, 5]


def test_a_polling_deadline_is_not_a_measurement() -> None:
    loop = (
        "import time\nd = time.monotonic() + 5\n"
        "while time.monotonic() < d:\n    left = d - time.monotonic()\n"
    )
    assert raw_elapsed(loop) == []


def test_fastest_stops_at_the_first_round_under_the_budget() -> None:
    seen: list[int] = []

    def call() -> int:
        seen.append(1)
        return len(seen)

    result, seconds = fastest(call, under=10.0, rounds=5, calls=3)
    assert len(seen) == 3 and result == 3 and seconds < 10.0


def test_fastest_keeps_the_best_round() -> None:
    delays = iter([0.05, 0.0, 0.05])
    _, seconds = fastest(lambda: time.sleep(next(delays)), rounds=3)
    assert seconds < 0.04


def test_a_cost_paid_in_every_round_still_fails_the_budget() -> None:
    """The guard keeps its teeth: best-of cannot rescue a path that is slow every time."""
    _, seconds = fastest(lambda: time.sleep(0.02), under=0.01, rounds=3)
    assert seconds >= 0.02


def test_timed_is_one_sample() -> None:
    calls: list[int] = []

    def call() -> str:
        calls.append(1)
        return "done"

    result, seconds = timed(call)
    assert result == "done" and calls == [1] and seconds >= 0


def test_fastest_refuses_no_rounds() -> None:
    with pytest.raises(ValueError):
        fastest(lambda: None, rounds=0)
