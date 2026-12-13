"""Task 482: the one place a test measures elapsed wall-clock time.

A suite run under ``-n auto`` shares the CPU, and contention only ever adds time. ``fastest``
therefore takes the best of a few rounds: a slow code path is slow in every round and still fails,
while a round slowed by a neighbour is discarded. ``tests/test_wall_clock_asserts.py`` holds every
other test file to this module.
"""

from __future__ import annotations

import time
from collections.abc import Callable


def timed[T](call: Callable[[], T]) -> tuple[T, float]:
    """One call, one sample: ``(result, seconds)``, for an assert that keeps one on purpose."""
    started = time.perf_counter()
    result = call()
    return result, time.perf_counter() - started


def fastest[T](
    call: Callable[[], T], *, under: float | None = None, rounds: int = 5, calls: int = 1
) -> tuple[T, float]:
    """The best round's mean seconds per call, as ``(last result, seconds)``.

    Each round makes ``calls`` calls. With ``under`` set, the first round below it ends the
    measurement, so an unloaded host pays one round.
    """
    if rounds < 1 or calls < 1:
        raise ValueError("rounds and calls must be at least 1")
    best = float("inf")
    result: T
    for _ in range(rounds):
        started = time.perf_counter()
        for _ in range(calls):
            result = call()
        best = min(best, (time.perf_counter() - started) / calls)
        if under is not None and best < under:
            break
    return result, best
