"""Retries with a budget, because a retry policy is a load generator.

A naive "retry 3 times" multiplies traffic against a dependency that is
already failing. A budget caps retries as a fraction of recent requests,
so retries shrink exactly when the downstream is least able to take them.
"""

from __future__ import annotations

import random
import time
from collections import deque
from typing import Callable, TypeVar

T = TypeVar("T")


class RetryExhausted(Exception):
    """Raised when attempts or the retry budget run out."""


class RetryBudget:
    """Allow retries up to ``ratio`` of requests in a rolling window."""

    def __init__(self, ratio: float = 0.1, window: int = 100, min_retries: int = 3):
        if not 0 < ratio <= 1:
            raise ValueError("ratio must be in (0, 1]")
        self.ratio = ratio
        self.min_retries = min_retries
        self._events: deque[bool] = deque(maxlen=window)  # True = retry

    def record_request(self) -> None:
        self._events.append(False)

    def allow_retry(self) -> bool:
        retries = sum(self._events)
        allowance = max(self.min_retries, int(len(self._events) * self.ratio))
        if retries >= allowance:
            return False
        self._events.append(True)
        return True


def retry_with_budget(
    fn: Callable[[], T],
    *,
    budget: RetryBudget,
    max_attempts: int = 4,
    base_delay: float = 0.1,
    max_delay: float = 5.0,
    retryable: tuple[type[BaseException], ...] = (Exception,),
    sleep: Callable[[float], None] = time.sleep,
    rand: Callable[[], float] = random.random,
) -> T:
    """Call ``fn`` with exponential backoff, full jitter, and a budget.

    The budget is consulted before every retry. When it says no, the last
    exception propagates instead of adding load to a struggling dependency.
    """
    budget.record_request()
    attempt = 0
    while True:
        attempt += 1
        try:
            return fn()
        except retryable:
            if attempt >= max_attempts or not budget.allow_retry():
                raise
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            sleep(delay * rand())  # full jitter
